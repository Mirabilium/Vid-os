"""VIDÉOS LONGUES : mot-clé -> concept documenté -> épisode en segments -> voix -> plateaux 3D 16:9 rendus en
parallèle -> son (voix, bruitages, nappe) -> MP4 1920x1080 + miniature + sous-titres SRT + texte YouTube prêt.

Commandes : LONG <THÈME ou sujet libre>   /   TEST LONG <...>   (via Telegram ou workflow)
Chaque segment (intro, NIVEAU 1, NIVEAU 2…) = un plateau à part qui s'ouvre sur sa fiche : les segments se rendent
en même temps sur plusieurs cœurs, et une interruption ne fait recommencer que les segments manquants.
"""
from __future__ import annotations

import json
import os
import random
import re
import subprocess
import uuid
import wave
from pathlib import Path

import numpy as np

from . import direction, longwriter, notify, studio, trends
from . import lang
from .core import CFG, THEMES, Run, Stopped, can_spend, fingerprint, log
from .edit import FONTS, _ass_time, _esc, chunk_words, duck_expr, duck_windows, first_appearances, synth_whoosh
from .llm import LLMError
from .music import for_theme
from .pipeline import CODED, build_description, get_images, scene_timeline
from .qa import black_seconds, loudness, probe
from .voice import align, narrate

L = CFG.get("longue", {})
DR: dict = {}
SR = 44100


# ------------------------------------------------------------------ éditorial
def _concept(run: Run, keyword: str):
    if run.d.get("facts"):
        return run.d["concept"], run.d["facts"]
    run.step("tendances")
    theme = THEMES.get(keyword, {"sources": ["wikipedia", "google_trends", "youtube"]})
    sig = trends.collect(theme.get("sources", []))
    run.d["trend_limits"] = sig.pop("limites", [])
    run.step("concepts (long)")
    for c in longwriter.plan_concepts(keyword, sig, run)[:3]:
        run.step("vérification des faits")
        facts = longwriter.fact_check(c, run)
        if facts.get("verdict") in ("vrai", "partiellement_vrai") and facts.get("faits_verifies"):
            c["fingerprint"] = fingerprint(c["titre"])
            run.d["concept"], run.d["facts"] = c, facts
            run.save()
            return c, facts
        log.info("Concept long rejeté (%s): %s", facts.get("verdict"), c.get("titre"))
    raise LLMError("Aucun concept long n'a passé la vérification des faits.")


def _cap_reconstitutions(script: dict):
    """Pas plus de N images IA : au-delà, les scènes réutiliseront un visuel voisin (aucun trou)."""
    vis = script["visuels"]
    reco = [v for v, d in vis.items() if d["type"] == "reconstitution"]
    for v in reco[L.get("max_reconstitutions", 10):]:
        vis.pop(v)
    for sg in script["segments"]:
        for s in sg["scenes"]:
            if s.get("visuel") not in vis:
                s["visuel"] = None


# ------------------------------------------------------------------ sous-titres, incrustations
def _chunks_text(words: list[dict], text: str) -> list[tuple[float, float, str]]:
    """Blocs de sous-titres (≤ 2 lignes de 42 caractères) avec la ponctuation du script."""
    out = []
    for ch in chunk_words(words, max_chars=42, max_words=14):
        c0 = ch[0].get("c")
        c1 = ch[-1].get("c")
        if c0 is None or c1 is None:
            txt = " ".join(w["w"] for w in ch)
        else:
            end = c1 + len(ch[-1]["w"])
            while end < len(text) and not text[end].isspace():
                end += 1
            txt = text[c0:end].strip().lstrip(",.;:!?…—–- ").strip()
        out.append((ch[0]["s"], ch[-1]["e"], txt))
    return out


def _srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _wrap2(txt: str, n: int = 42) -> str:
    if len(txt) <= n:
        return txt
    words, best = txt.split(), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, a, b)
    return f"{best[1]}\n{best[2]}" if best else txt


def write_srt(cues: list[tuple[float, float, str]], path: Path):
    lines = []
    for i, (s, e, t) in enumerate(cues, 1):
        lines += [str(i), f"{_srt_time(s)} --> {_srt_time(max(e, s + 0.8))}", _wrap2(t), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def segment_ass(scenes: list[dict], W: int, H: int, path: Path, seg: dict, offset: float):
    """Incrustations documentaires 16:9 (rien n'est écrit par-dessus la voix) : lieu/date en bas à gauche,
    étiquette sur les témoignages reconstitués."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lieu,Inter SemiBold,38,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,7,0,1,0,2,1,0,0,0,1
Style: Label,Archivo Black,26,&H00FFFFFF,&H00FFFFFF,&H8C000000,&H00000000,0,0,0,0,100,100,2,0,3,10,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for sc in scenes:
        if sc.get("incrustation") and sc["s"] >= offset:
            e = min(sc["e"], sc["s"] + 3.6)
            ev.append(f"Dialogue: 1,{_ass_time(sc['s'] + 0.2)},{_ass_time(e)},Lieu,,0,0,0,,"
                      f"{{\\an1\\move(90,{H - 90},120,{H - 90},0,400)\\fad(250,300)}}{{\\c&H0030C8FF}}— "
                      f"{{\\c&H00FFFFFF}}{_esc(sc['incrustation'])}")
        if sc.get("temoignage"):
            ev.append(f"Dialogue: 2,{_ass_time(sc['s'])},{_ass_time(sc['e'])},Label,,0,0,0,,"
                      f"{{\\an7\\pos(70,64)\\c&H0030C8FF\\fad(150,150)}}{lang.t('temoignage')}")
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ audio
def _pcm(path: str) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16)


def _write(path: Path, x: np.ndarray):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(x.astype(np.int16).tobytes())


# ------------------------------------------------------------------ miniature
def thumbnail(frame: Path, words: str, out: Path):
    """1280x720 : image du plateau + 2 à 4 mots énormes (Anton), dégradé sombre côté texte."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    im = Image.open(frame).convert("RGB").resize((1280, 720), Image.LANCZOS)
    grad = Image.new("L", (1280, 720))
    gd = ImageDraw.Draw(grad)
    for x in range(1280):
        gd.line([(x, 0), (x, 720)], fill=int(215 * max(0.0, 1 - x / 820) ** 1.3))
    im = Image.composite(Image.new("RGB", im.size, (8, 6, 4)), im, grad)
    words = (words or "").upper().split()[:5]
    lines, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > 10:
            lines.append(" ".join(cur))
            cur = []
        cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    font_path = str(FONTS / "Anton-Regular.ttf")
    size = 170 if len(lines) <= 2 else 130
    d = ImageDraw.Draw(im)
    while size > 70:
        f = ImageFont.truetype(font_path, size)
        if max(d.textlength(li, font=f) for li in lines or [""]) <= 700:
            break
        size -= 8
    f = ImageFont.truetype(font_path, size)
    y = 360 - len(lines) * size * 0.56
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    for i, li in enumerate(lines):
        sd.text((70, y + i * size * 1.08 + 10), li, font=f, fill=(0, 0, 0, 200))
    im.paste(shadow.filter(ImageFilter.GaussianBlur(9)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(9)))
    for i, li in enumerate(lines):
        col = (255, 200, 48) if i == len(lines) - 1 else (255, 255, 255)
        d.text((64, y + i * size * 1.08), li, font=f, fill=col, stroke_width=5, stroke_fill=(0, 0, 0))
    im.save(out, quality=92)


# ------------------------------------------------------------------ contrôle qualité
def evaluate(video: dict, voices: list[dict], editorial: dict, facts: dict) -> dict:
    det, elim, notes = {}, [], []
    info = probe(video["path"])
    if not info:
        return {"score": 0, "details": {}, "eliminatoire": ["vidéo corrompue"], "decision": "refus", "critique": ""}
    vs = [s for s in info["streams"] if s["codec_type"] == "video"]
    if not vs or vs[0]["width"] != L.get("largeur", 1920) or vs[0]["height"] != L.get("hauteur", 1080):
        elim.append("mauvais format (attendu 1920x1080)")
    if not [s for s in info["streams"] if s["codec_type"] == "audio"]:
        elim.append("son absent")
    dur = float(info["format"]["duration"])
    blk = black_seconds(video["path"])
    v = 15 if blk < 1.5 else max(0, 15 - int(blk * 3))
    if blk > 4:
        elim.append(f"écran noir {blk:.1f}s")
    cov = video.get("couverture_images", 0)
    if cov < 0.6:
        elim.append(f"trop peu d'images ({int(cov * 100)} % des plans ont leur propre image)")
    elif cov < 0.8:
        v -= 3
        notes.append(f"{int(cov * 100)} % des plans ont leur propre image")
    det["visuel"] = max(0, v)
    lufs, sil = loudness(video["path"])
    a = 15
    if any(vo.get("offline") for vo in voices):
        elim.append("voix absente (mode hors-ligne)")
        a = 0
    if not -16 <= lufs <= -12:
        a -= 5
    if sil > 4.5:      # les fiches de segment laissent volontairement ~2,5 s sans voix (musique + bruitages)
        a -= 4
    det["audio"] = max(0, a)
    lo, hi = L.get("duree_min", [10, 20])
    m = 15
    if dur < lo * 60 * 0.6 or dur > hi * 60 * 1.3:
        m -= 6
    elif dur < lo * 60 * 0.85 or dur > hi * 60 * 1.12:
        m -= 2
    nw = sum(len(vo["words"]) for vo in voices)
    wps = nw / max(1.0, sum(vo["duration"] for vo in voices))
    if not 2.0 <= wps <= 3.3:
        m -= 4
    det["montage"] = max(0, m)
    det["sous_titres"] = 10 if video.get("srt_ok") else 4
    det["mesures"] = {"lufs": lufs, "silence_max_s": sil, "noir_s": blk, "duree_s": round(dur, 1),
                      "mots_par_s": round(wps, 2)}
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
    score = sum(det[k] for k in ("accroche", "scenario", "visuel", "audio", "montage", "sous_titres", "originalite"))
    q = CFG["qualite"]
    decision = "refus" if elim or score < q["seuil_correction"] else (
        "corriger" if score < q["seuil_publication"] else "publier")
    return {"score": score, "details": det, "eliminatoire": elim, "decision": decision,
            "critique": " ; ".join([e.get("critique", "")] + notes).strip(" ;")}


# ------------------------------------------------------------------ production
def _fmt_ts(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def produce(run: Run, script: dict, images: dict, seed: int) -> dict:
    global DR
    DR = direction.for_theme(run.d.get("keyword"))
    W, H, fps = L.get("largeur", 1920), L.get("hauteur", 1080), L.get("fps", 24)
    rh = L.get("rendu_hauteur", H)
    # au-delà de N minutes, rendu 1600x900 agrandi (~30 % plus rapide) pour tenir dans la limite de 6 h de GitHub
    if longwriter.minutes(script) > L.get("rendu_reduit_au_dela_min", 17):
        rh = min(rh, 900)
        log.info("Épisode long (%.1f min) : rendu en %dp puis agrandi", longwriter.minutes(script), rh)
    rW, rH = (W * rh // H) // 2 * 2, rh // 2 * 2
    fiche = L.get("fiche_s", 2.6)
    tag = f"long-{fingerprint(script['narration'])}"
    jobs, segs, t0 = [], [], 0.0
    for k, sg in enumerate(script["segments"]):
        run.step(f"voix segment {k + 1}/{len(script['segments'])}")
        voice = narrate(sg["narration"], run.d["voice"], "+0%", run.dir, f"{tag}-s{k}", consigne=DR.get("voix"))
        align(voice["words"], sg["narration"])
        last = k == len(script["segments"]) - 1
        scenes = scene_timeline(voice, sg, images, max_plan=min(L.get("max_plan_s", 5.5), DR.get("max_plan", 5.5)),
                                tail=2.2 if last else 0.7)
        if not scenes:
            raise RuntimeError(f"segment {k} sans scène illustrable")
        off = 0.35 if sg.get("intro") or not sg["label"] else fiche
        for sc in scenes:
            sc["s"] += off
            sc["e"] += off
        scenes[0]["s"] = off
        dur = round(scenes[-1]["e"], 3)
        plan = studio.build_plan(scenes, seed + k, DR)
        # flou de mouvement (+40 % de calcul) : seulement si l'épisode tient largement dans les 6 h de GitHub
        plan["motionBlur"] = plan["motionBlur"] and longwriter.minutes(script) <= L.get("flou_jusqu_a_min", 14)
        if off > 1:
            plan["items"]["fiche"] = {"type": "chapitre", "label": sg["label"], "numero": sg["numero"],
                                      "titre": sg["titre"], "entete": (script.get("titre") or "")[:22]}
            plan["shots"].insert(0, {"s": 0.0, "e": off, "item": "fiche", "variant": 0})
        else:
            plan["shots"][0]["s"] = 0.0
        plan["subs"] = False
        ass = run.dir / f"{tag}-s{k}.ass"
        segment_ass(scenes, W, H, ass, sg, off)
        jobs.append({"plan": plan, "duration": dur, "W": rW, "H": rH, "outW": W, "outH": H, "fps": fps,
                     "crf": L.get("crf", 21), "grain": max(2, DR.get("grain", 5) - 2), "grade": DR.get("grade", ""),
                     "cine": __import__("usine.direction", fromlist=["x"]).cine_filter(DR.get("nom", "documentaire"), W, H),
                     "vignette": DR.get("vignette", "PI/4.6"), "out": str(run.dir / f"{tag}-s{k}.mp4"), "ass": str(ass),
                     "fade_in": 0.0 if k == 0 else 0.25, "fade_out": 1.2 if last else 0.25})
        segs.append({"t0": t0, "dur": dur, "off": off, "voice": voice, "scenes": scenes, "seg": sg})
        t0 += dur
    total = round(t0, 3)
    log.info("Épisode : %d segments, %.1f min de vidéo, %d images 3D à rendre", len(jobs), total / 60,
             int(total * fps))

    run.step("rendu 3D (parallèle)")
    parts = studio.render_segments(jobs, L.get("processus", 3))

    run.step("son")
    voice_track = np.zeros(int(total * SR) + SR, np.int32)
    cues, cuts, drops, chocs, ducks = [], [], [], [], []
    for sgd in segs:
        pcm = _pcm(sgd["voice"]["audio"])
        a = int((sgd["t0"] + sgd["off"]) * SR)
        voice_track[a:a + len(pcm)] += pcm[: max(0, len(voice_track) - a)]
        for s, e, txt in _chunks_text(sgd["voice"]["words"], sgd["seg"]["narration"]):
            cues.append((sgd["t0"] + sgd["off"] + s, sgd["t0"] + sgd["off"] + e, txt))
        cuts += [sgd["t0"] + sc["s"] for sc in sgd["scenes"][1:]] + ([sgd["t0"]] if sgd["t0"] > 0 else [])
        drops += [sgd["t0"] + t for t in first_appearances(sgd["scenes"])]
        chocs += [sgd["t0"] + sc["s"] for sc in sgd["scenes"] if sc.get("effet") == "choc"]
        ducks += [(sgd["t0"] + a, sgd["t0"] + b) for a, b in duck_windows(sgd["scenes"])]
        if sgd["off"] > 1:
            drops.append(sgd["t0"])                       # la fiche du segment tombe sur le bureau
    vpath = run.dir / f"{tag}.voix.wav"
    _write(vpath, np.clip(voice_track[: int(total * SR)], -32767, 32767))
    sfx = run.dir / f"{tag}.sfx.wav"
    synth_whoosh(sorted(cuts), total, str(sfx), seed=seed, drops=sorted(drops), impact=True, whoosh_gain=0.55,
                 style=DR.get("sfx", "papier"), chocs=sorted(chocs))
    mus = (for_theme(run.d["keyword"], total + 1, run.dir, seed % 7, mood=DR.get("musique"))
           if CFG["video"].get("musique_generee", True) else None)
    srt = run.dir / f"{tag}.srt"
    write_srt(cues, srt)

    run.step("assemblage")
    lst = run.dir / f"{tag}.concat.txt"
    lst.write_text("".join(f"file '{Path(p).name}'\n" for p in parts))
    out = run.dir / f"{tag}.mp4"
    vc = CFG["video"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(vpath),
           "-i", str(sfx)]
    fa = (f"[1:a]aresample={SR},asplit=3[vo][vs1][vs2];"
          f"[2:a]aresample={SR},volume={vc['volume_sfx_db'] + 3}dB[sf];"
          f"[sf][vs1]sidechaincompress=threshold=0.03:ratio=4:attack=15:release=350[sfd];")
    if mus:
        cmd += ["-i", str(mus)]
        fa += (f"[3:a]aresample={SR},volume={vc['volume_musique_db'] + 2}dB,atrim=0:{total}{duck_expr(ducks)}[mu0];"
               f"[mu0][vs2]sidechaincompress=threshold=0.02:ratio=5:attack=40:release=700[mu];"
               f"[vo][sfd][mu]amix=inputs=3:duration=first:normalize=0")
    else:
        fa += "[vs2]anullsink;[vo][sfd]amix=inputs=2:duration=first:normalize=0"
    fa += f",afade=t=out:st={max(0, total - 1.5)}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    cmd += ["-filter_complex", fa, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", str(total), "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"assemblage final : {r.stderr[-300:]}")

    # miniature : sur le 1er plan d'archive (sinon le 1er plan après la fiche), en pleine lumière
    pick = None
    for sgd in segs:
        for sc in sgd["scenes"]:
            if sc.get("kind") == "archive" and sc.get("own"):
                pick = sgd["t0"] + (sc["s"] + sc["e"]) / 2
                break
        if pick:
            break
    pick = pick or segs[0]["t0"] + (segs[0]["scenes"][0]["s"] + segs[0]["scenes"][0]["e"]) / 2
    frame = run.dir / f"{tag}.thumbsrc.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{pick:.2f}", "-i", str(out), "-frames:v", "1",
                    "-q:v", "2", str(frame)], check=True)
    thumb = run.dir / f"{tag}.miniature.jpg"
    thumbnail(frame, script.get("miniature") or script.get("titre", ""), thumb)

    chapters = [f"{_fmt_ts(s['t0'])} " + (" — ".join(x for x in (
        f"{s['seg']['label'].capitalize()} {s['seg']['numero']}".strip(), s["seg"]["titre"]) if x)
        if s["seg"]["label"] else (s["seg"]["titre"] or "Introduction")) for s in segs]
    allsc = [sc for s in segs for sc in s["scenes"]]
    return {"path": str(out), "duration": total, "miniature": str(thumb), "srt": str(srt), "srt_ok": len(cues) > 5,
            "chapitres": chapters, "voices": [s["voice"] for s in segs],
            "couverture_images": round(sum(1 for s in allsc if s.get("own")) / max(1, len(allsc)), 2),
            "reconstitution": any(s.get("kind") == "reconstitution" for s in allsc)}


def _youtube_text(script: dict, facts: dict, credits: list[str], video: dict) -> dict:
    desc = build_description({"description": script.get("description", "")}, facts, credits, video["reconstitution"])
    if len(video["chapitres"]) >= 3:
        desc += "\n\n" + lang.t("chapitres") + "\n" + "\n".join(video["chapitres"])
    src = facts.get("sources") or []
    if len(src) > 2:
        desc += "\n\n" + lang.t("toutes_sources") + " ; ".join(lang.t("wiki") + s["titre"] for s in src)
    return {"titre": script.get("titre", "")[:100], "description": desc[:4900],
            "tags": [t.lstrip("#") for t in script.get("tags", [])][:15],
            "titres_possibles": script.get("titres") or [], "premier_commentaire": script.get("premier_commentaire", "")}


def publish_long(v: dict) -> None:
    """YouTube via Zernio si le compte est connecté ; sinon (ou si la chaîne ne peut pas encore accepter la vidéo)
    kit manuel. Programmée au prochain créneau `publication.heure_long` (heure de Paris), si réglé."""
    from .pipeline import record_publication
    from .publish import available, next_slot, publish
    pub = CFG.get("publication", {})
    yt = pub.get("youtube", {})
    if not available("youtube"):
        v.update(statut="kit manuel", publish_error="compte YouTube non connecté dans Zernio")
        return
    if v["duration"] > 15 * 60 and not yt.get("chaine_verifiee", False):
        v.update(statut="kit manuel", publish_error="vidéo de plus de 15 min : la chaîne doit être vérifiée par "
                 "téléphone (youtube.com/verify), puis mettre publication.youtube.chaine_verifiee: true")
        return
    meta = {**v["meta"], "hashtags": [], "format": "long", "miniature": v["miniature"],
            "programmer": next_slot(pub.get("heure_long", ""), pub.get("fuseau", "Europe/Paris"))}
    res = publish("youtube", Path(v["path"]), meta, key=v.setdefault("cle_publication", str(uuid.uuid4())))
    record_publication(v, res)


def run_long(keyword: str, test: bool = False, resume: Run | None = None) -> Run:
    keyword = keyword.upper().strip()
    run = resume or Run.new(f"LONG {keyword}", test)
    run.d.update(status="running", long=True, keyword=keyword)
    notify.send(f"▶️ {'TEST ' if test else ''}LONG {keyword} lancé ({run.id}) — compte 2 h à 4 h")
    CFG["llm"]["max_appels_par_video"] = max(CFG["llm"]["max_appels_par_video"], L.get("max_appels", 40))
    try:
        if not can_spend(0.0):
            raise RuntimeError("Budget mensuel atteint : générations payantes stoppées.")
        concept, facts = _concept(run, keyword)
        run.d.setdefault("voice", random.choice(CFG["voix"]["liste"]))
        critique, script, editorial = None, None, {}
        for round_ in range(L.get("max_corrections", 1) + 1):   # le script est validé AVANT tout rendu coûteux
            run.step(f"script long (tour {round_ + 1})")
            script = longwriter.write_script(concept, facts, run, critique)
            if len(script["segments"]) < 3:
                critique = "L'épisode doit contenir une intro et au moins 3 segments avec des scènes."
                continue
            editorial = longwriter.judge(script, facts, run)
            longwriter.log_summary(script)
            mn, lo = longwriter.minutes(script), L.get("duree_min", [10, 20])[0]
            court = mn < lo * 0.92
            if court:
                editorial["critique"] = (editorial.get("critique", "") + f" ; TROP COURT : {mn:.1f} min pour {lo} min "
                                         "minimum. Développe chaque segment avec les faits non utilisés (comparaisons, "
                                         "détails, conséquences), jamais par répétition.")
            if not court and not editorial.get("affirmations_non_sourcees") and editorial.get("accroche", 0) + editorial.get("scenario", 0) >= 30:
                break
            critique = editorial.get("critique", "")
        _cap_reconstitutions(script)
        run.d["script_long"] = {"titre": script.get("titre"), "segments": [
            {k: s[k] for k in ("label", "numero", "titre", "narration")} for s in script["segments"]]}
        run.step("images")
        images = get_images(run, {"visuels": script["visuels"],
                                  "youtube": {"scenes": [sc for sg in script["segments"] for sc in sg["scenes"]]}},
                            facts, max_illu=L.get("max_reconstitutions", 14))
        seed = random.randint(1, 10**6)
        video = produce(run, script, images, seed)
        q = evaluate(video, video["voices"], editorial, facts)
        yt = _youtube_text(script, facts, run.d.get("credits", []), video)
        txt = Path(video["path"]).with_suffix(".youtube.txt")
        txt.write_text(f"TITRE\n{yt['titre']}\n\nDESCRIPTION\n{yt['description']}\n\nTAGS\n{', '.join(yt['tags'])}\n",
                       encoding="utf-8")
        run.d["videos"]["youtube_long"] = {
            "path": video["path"], "duration": video["duration"], "miniature": video["miniature"],
            "srt": video["srt"], "texte": str(txt), "chapitres": video["chapitres"], "meta": yt, "qa": q,
            "decision": q["decision"], "reconstitution": video["reconstitution"]}
        run.save()
        if not test and q["decision"] == "publier" and L.get("publier_auto", True):
            run.step("publication YouTube")
            publish_long(run.d["videos"]["youtube_long"])
            run.save()
        run.d["status"] = "done"
    except Stopped as e:
        run.d["status"] = "stopped"
        run.error(str(e))
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        log.exception("Vidéo longue en échec")
    run.save()
    report(run)
    return run


def report(run: Run):
    d = run.d
    icon = {"done": "✅", "failed": "❌", "stopped": "⏹"}.get(d["status"], "•")
    lines = [f"{icon} LONG {d['keyword']} — {d['status']} ({d['id']})"]
    v = d.get("videos", {}).get("youtube_long")
    if d.get("concept"):
        lines.append(f"Sujet : {d['concept'].get('titre')} ({d['concept'].get('format')})")
    im = d.get("images")
    if im:
        lines.append(f"🖼 Images : {im.get('retenues', '?')}/{im.get('demandees', '?')} — archives "
                     f"{im.get('archives_retenues', 0)} — contrôle IA : {im.get('controle', '?')}")
    if v:
        q = v["qa"]
        st = v.get("statut")
        etat = (v.get("post_url") or (f"programmée pour {v.get('programmee_pour')}" if st == "programmée" else None)
                or ("envoyée à YouTube, en traitement (le lien arrivera ici)" if st == "en cours" else None)
                or (f"à poster à la main ({v.get('publish_error')})" if st == "kit manuel" else None)
                or (f"échec publication : {v.get('publish_error')}" if st == "échec" else None) or q["decision"])
        lines.append(f"🎬 {v['duration'] / 60:.1f} min — {q['score']}/100 → {etat}")
        if q.get("eliminatoire"):
            lines.append(f"   bloquant : {', '.join(q['eliminatoire'])}")
        lines.append(f"Titre : {v['meta']['titre']}")
        alt = [t for t in v["meta"].get("titres_possibles", [])[1:3] if t]
        if alt:
            lines.append("Autres titres possibles : " + " / ".join(alt))
        lines += ["Chapitres :"] + v["chapitres"][:14]
        repo, rid = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_RUN_ID")
        if repo and rid:
            lines.append(f"📦 Vidéo + miniature + sous-titres + texte YouTube (artefact « video-longue ») :\n"
                         f"https://github.com/{repo}/actions/runs/{rid}")
    if d.get("errors"):
        lines.append(f"Erreur : {d['errors'][-1]['msg']}")
    notify.send("\n".join(lines))
    if v:
        notify.send_photo(v["miniature"], f"Miniature — {v['meta']['titre']}")
        notify.send_document(v["texte"], "Titre, description (chapitres, sources) et tags, prêts à coller")
        notify.send_document(v["srt"], "Sous-titres à ajouter sur YouTube")
        notify.send_video(v["path"], "Vidéo longue")       # seulement si < 49 Mo (limite Telegram)
