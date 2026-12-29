"""POSTER : publie des vidéos déjà prêtes, déposées dans a_publier/<nom>/ (video.mp4, couverture.jpg, meta.json).
meta.json = {"youtube": {...}, "tiktok": {...}, "instagram": {...}} avec titre, description, hashtags, tags,
premier_commentaire. Chaque (vidéo, plateforme) n'est postée qu'une fois (data/postes.json + clé d'idempotence).
Compte non connecté → kit manuel sur Telegram (vidéo + texte prêt à copier)."""
from __future__ import annotations

import json
from pathlib import Path

from . import notify
from .core import CFG, DATA, ROOT, log, now, read_json, write_json
from .chaines import MauvaiseChaine, exiger
from .publish import publish

DOSSIER = ROOT / "a_publier"
ETAT = DATA / "postes.json"


def render(d: Path) -> Path | None:
    """script.json (format foot déjà écrit) -> vidéo avec la vraie voix. Pas de voix = pas de vidéo."""
    import random
    import subprocess
    from . import foot
    from .core import Run
    sc = json.loads((d / "script.json").read_text(encoding="utf-8"))
    kw = sc.get("format", "DELIRE").upper()
    script = foot.normalize(sc, foot.LOOKS[kw])
    run = Run.new(f"POSTER-{d.name}", True)
    v = foot.produce(run, kw, script, random.randint(1, 10**6))
    if v["moteur_voix"] == "aucun":
        return None
    out = Path(v["path"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.2", "-i", str(out), "-frames:v", "1", "-q:v", "2",
                    str(out.with_name("couverture.jpg"))], check=False)
    notify.send_video(str(out), f"🎙 {d.name} rendue avec la voix ({v['moteur_voix']}, {v['duration']:.0f} s)")
    return out


def _duree(video: Path) -> float:
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=False)
    try:
        return round(float(r.stdout.strip()), 1)
    except ValueError:
        return 0.0


def run(seulement: str | None = None) -> str:
    etat = read_json(ETAT, {})
    lignes = []
    for d in sorted(p for p in DOSSIER.iterdir() if p.is_dir()) if DOSSIER.exists() else []:
        if seulement and seulement.lower() not in d.name.lower():
            continue
        video, meta = d / "video.mp4", json.loads((d / "meta.json").read_text(encoding="utf-8"))
        try:
            exiger(meta)                                   # bonne chaîne, sinon rien ne part
        except MauvaiseChaine as e:
            if d.name not in str(etat) or seulement:
                lignes.append(f"⛔ {d.name} : {e}")
            continue
        cover = d / "couverture.jpg"
        if not video.exists() and (d / "script.json").exists():
            video = render(d)
            if video is None:
                lignes.append(f"⛔ {d.name} : voix indisponible, rien publié (renvoie POSTER plus tard)")
                continue
            cover = video.with_name("couverture.jpg")
        for plat in ("youtube", "tiktok", "instagram"):
            if not CFG["plateformes"].get(plat, {}).get("actif", True) or plat not in meta:
                continue
            k = f"{d.name}:{plat}"
            if etat.get(k, {}).get("ok"):
                lignes.append(f"• {d.name} {plat} : déjà en ligne {etat[k].get('url', '')}")
                continue
            m = {**meta[plat], "format": "short"}
            m["titre"] = m.get("titre") or meta.get("youtube", {}).get("titre", d.name)
            if cover.exists():
                m["miniature" if plat == "youtube" else "couverture"] = str(cover)
            res = publish(plat, video, {**m, "chaine": meta["chaine"]}, key=f"poster-{d.name}-{plat}")
            etat[k] = {**res, "titre": m["titre"], "theme": meta.get("theme", "3D"), "duree": _duree(video), "heure": now()}   # pour les statistiques
            write_json(ETAT, etat)
            if res.get("ok"):
                lignes.append(f"✅ {d.name} {plat} : {res.get('url') or res.get('statut', 'envoyée')}")
            elif res.get("manuel"):
                lignes.append(f"📦 {d.name} {plat} : compte non connecté → kit manuel envoyé")
                txt = (m.get("titre", "") + "\n\n" if plat == "youtube" else "") + \
                      f"{m.get('description', '')}\n\n{' '.join(m.get('hashtags') or [])}"
                notify.send_video(str(video), f"[{plat.upper()}] à poster à la main :\n{txt}"[:1000])
            else:
                lignes.append(f"❌ {d.name} {plat} : {res.get('error', '')[:200]}")
            log.info(lignes[-1])
    out = "📤 POSTER\n" + ("\n".join(lignes) if lignes else "Rien à publier dans a_publier/.")
    notify.send(out)
    return out
