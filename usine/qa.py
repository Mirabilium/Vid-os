"""Contrôle qualité automatique + note /100 (grille du cahier des charges)."""
from __future__ import annotations

import json
import re
import subprocess

from .core import CFG
from .edit import STYLES, chunk_words
from .visuals import watermark_risk


def _run(args):
    return subprocess.run(args, capture_output=True, text=True)


def probe(path: str) -> dict | None:
    r = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def black_seconds(path: str) -> float:
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "blackdetect=d=0.3:pix_th=0.06", "-an", "-f", "null", "-"])
    return sum(float(m) for m in re.findall(r"black_duration:([\d.]+)", r.stderr))


def loudness(path: str) -> tuple[float, float]:
    """(LUFS intégrés, plus long silence en s hors dernière seconde)."""
    r = _run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128,silencedetect=n=-45dB:d=0.8", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lufs = float(m[-1]) if m else -99.0
    sil = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr)]
    return lufs, max(sil[:-1] if len(sil) > 1 else sil, default=0.0)


def evaluate(platform: str, video: dict, voice: dict, editorial: dict, facts: dict) -> dict:
    """Renvoie {'score', 'details', 'eliminatoire': [..], 'decision'}"""
    pc = CFG["plateformes"][platform]
    vc = CFG["video"]
    det, elim = {}, []
    info = probe(video["path"])
    if not info:
        return {"score": 0, "details": {}, "eliminatoire": ["vidéo corrompue"], "decision": "refus"}
    vs = [s for s in info["streams"] if s["codec_type"] == "video"]
    aus = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if not vs or vs[0]["width"] != vc["largeur"] or vs[0]["height"] != vc["hauteur"]:
        elim.append("mauvais format (attendu 1080x1920)")
    if not aus:
        elim.append("son absent")
    dur = float(info["format"]["duration"])

    # Qualité visuelle /15 (pas d'écran noir + images qui illustrent le propos)
    blk = black_seconds(video["path"])
    v = 15 if blk < 0.3 else max(0, 15 - int(blk * 5))
    if blk > 2:
        elim.append(f"écran noir {blk:.1f}s")
    n_sc, n_img = video.get("scenes", 0), video.get("scenes_illustrees", 0)
    cov = video.get("couverture_images", n_img / n_sc if n_sc else 0)
    notes = []
    if n_img == 0:
        v -= 9
        elim.append("aucune image d'illustration")
    elif cov < 0.6:
        elim.append(f"trop peu d'images ({int(cov * 100)} % des plans ont leur propre image)")
    elif cov < 0.85:
        v -= 3
        notes.append(f"{int(cov * 100)} % des plans ont leur propre image (images voisines réutilisées)")
    if n_img and watermark_risk():
        v -= 3
        notes.append("images Pollinations sans clé : filigrane possible (ajouter POLLINATIONS_KEY)")
    if editorial and editorial.get("visuels_coherents") is False:
        v -= 4
        notes.append("images décrites sans rapport avec la narration")
    det["visuel"] = max(0, v)

    # Qualité audio /15
    lufs, sil = loudness(video["path"])
    a = 15
    if voice.get("offline"):
        elim.append("voix absente (mode hors-ligne)")
        a = 0
    if not -17 <= lufs <= -11:
        a -= 5
    if sil > 1.5:
        a -= 5
    det["audio"] = max(0, a)
    det["mesures"] = {"lufs": lufs, "silence_max_s": sil, "noir_s": blk, "duree_s": round(dur, 1)}

    # Montage & rythme /15 (durée dans la cible, débit de parole)
    lo, hi = pc["duree_cible_s"]
    m = 15
    if dur < lo * 0.85 or dur > hi * 1.15:
        m -= 6
    elif dur < lo or dur > hi:
        m -= 2
    wps = len(voice["words"]) / max(1.0, voice["duration"])
    if not 1.9 <= wps <= 3.6:                 # voix posée de documentaire (respirations comprises)
        m -= 4
    plan = video.get("duree_moy_plan")
    if plan and plan > 4.2:                   # montage monotone : un plan qui dure trop
        m -= 3
    pe = video.get("part_plein_ecran")
    if pe is not None and video.get("sim") == "hybride" and pe < 0.55:
        m -= 3                                # le bureau doit rester un appui, pas le décor principal
    det["montage"] = max(0, m)
    det["mesures"]["mots_par_s"] = round(wps, 2)
    if plan:
        det["mesures"]["plan_moyen_s"] = round(plan, 2)
    if pe is not None:
        det["mesures"]["plein_ecran"] = round(pe, 2)

    # Sous-titres /10 (≤ 2 lignes, largeur dans la zone sûre)
    st = STYLES[pc["style_sous_titres"]]
    font_size, max_chars = st[1], st[6]
    s = 10
    for ch in chunk_words(voice["words"], max_chars):
        longest = max(len(w["w"]) for w in ch)
        if longest * font_size * 0.62 > vc["largeur"] - 160:
            s -= 2
    det["sous_titres"] = max(0, s)
    if det["sous_titres"] <= 4:
        elim.append("sous-titres illisibles")

    # Éditorial (juge IA)
    e = editorial or {}
    det["accroche"] = int(min(20, max(0, e.get("accroche", 0))))
    det["scenario"] = int(min(20, max(0, e.get("scenario", 0))))
    det["originalite"] = int(min(5, max(0, e.get("originalite", 0))))
    if not e.get("orthographe_ok", True):
        det["scenario"] = max(0, det["scenario"] - 4)
    if e.get("contenu_interdit"):
        elim.append("contenu interdit")
    if facts.get("verdict") in ("faux", "incertain") or not facts.get("sources"):
        elim.append("information non vérifiée")
    if e.get("affirmations_non_sourcees"):
        elim.append("affirmation non sourcée")
    if video.get("etiquettes_ok") is False:
        elim.append("image sans étiquette archive/reconstitution")

    score = sum(det[k] for k in ("accroche", "scenario", "visuel", "audio", "montage", "sous_titres", "originalite"))
    q = CFG["qualite"]
    if elim or score < q["seuil_correction"]:
        decision = "refus"
    elif score < q["seuil_publication"]:
        decision = "corriger"
    else:
        decision = "publier"
    critique = " ; ".join([e.get("critique", "")] + notes).strip(" ;")
    return {"score": score, "details": det, "eliminatoire": elim, "decision": decision,
            "critique": critique}
