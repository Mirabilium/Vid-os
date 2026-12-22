"""Short (1080x1920) pour YouTube, TikTok et Instagram qui renvoie vers une vidéo longue : même terrain, même voix, sous-titres énormes, carton de fin.
Commande : LONGPROMO <nom> <lien de la vidéo entière> ; TEST LONGPROMO <nom> <lien> = envoyé sur Telegram, rien de publié.
Script : scripts_longs/<nom>.promo.json (phrases reprises de la vidéo longue, donc faits déjà vérifiés)."""
from __future__ import annotations

import json
import re
import subprocess
import uuid
from pathlib import Path

import numpy as np

from . import foot, longfoot, notify, qa, rythme, soin, studio, terrain, voixlongue
from .core import CFG, ROOT, Run, fingerprint, log

SW, SH, Y0 = 1090, 1080, 340                                  # fenêtre de jeu dans l'image verticale ; le bas reste libre pour l'interface de YouTube
SR = rythme.SR


def _ts(t: float) -> str:
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t // 60 % 60):02d}:{t % 60:05.2f}"


def _ass(d: dict, mots: list[dict], fin: float, duree: float, path: Path):
    """Accroche fixe en haut, voix écrite par groupes de 1 à 3 mots, carton final."""
    st = lambda n, t, al, mv, bord=7: (f"Style: {n},Anton,{t},&H00FFFFFF,&H00FFFFFF,&H000A0604,&H96000000,0,-1,0,0,100,100,0,0,1,{bord},3,{al},60,60,{mv},1")   # noqa: E731
    L = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "", "[V4+ Styles]",
         "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,"
         "BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding", st("Haut", 104, 8, 92), st("Mot", 124, 5, 0, 10), st("Fin", 128, 5, 0, 9), "", "[Events]",
         "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    def accent(t: str) -> str:                                # *mot* en rouge
        return re.sub(r"\*(.+?)\*", lambda m: "{\\c&H402BFF&}" + m[1] + "{\\c&HFFFFFF&}", t.upper()).replace("\n", "\\N")
    L.append(f"Dialogue: 1,{_ts(0)},{_ts(duree)},Haut,,0,0,0,," + accent(d["accroche"]))
    t = d.get("_texte") or ""                                 # la voix rend des mots sans ponctuation : on la relit dans le script, pour ne jamais mélanger deux phrases
    mots = [{**w, "w": re.match(r"\S+", t[w["c"]:])[0]} if t and w.get("c") is not None and re.match(r"\S+", t[w["c"]:]) else w for w in mots]
    g, cur = [], []
    for w in mots:
        if cur and (len(cur) >= 3 or len(" ".join(x["w"] for x in cur + [w])) > 17 or re.search(r"[.,!?:]$", cur[-1]["w"])):
            g.append(cur)
            cur = []
        cur.append(w)
    g.append(cur)
    for i, c in enumerate(g):
        a, b = c[0]["s"], min(g[i + 1][0]["s"] if i + 1 < len(g) else c[-1]["e"] + 0.3, c[-1]["e"] + 0.6)
        if a >= fin:
            break
        txt = " ".join(x["w"] for x in c).upper().strip(" .,")
        L.append(f"Dialogue: 2,{_ts(a)},{_ts(min(b, fin))},Mot,,0,0,0,,{{\\pos(540,1505)\\fscx118\\fscy118\\t(0,90,\\fscx100\\fscy100)}}{txt}")
    L.append(f"Dialogue: 3,{_ts(fin)},{_ts(duree)},Fin,,0,0,0,,{{\\pos(540,860)\\fscx130\\fscy130\\t(0,140,\\fscx100\\fscy100)}}"
             + accent(d["carton"]))
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def plan_video(s: dict, d: dict, mots: list[dict], voix_s: float, seed: int) -> tuple[dict, float, float]:
    duree, pl = round(voix_s + 0.9, 3), foot.timeline(s, mots, voix_s)
    longfoot.caler(pl, mots)
    pl[0]["s"], pl[-1]["e"] = 0.0, duree
    return ({"look": "tableau", "style": "nuit", "seed": seed, "plans": pl, "words": [], "accroche": None, "sport": "foot", "equipes": d["equipes"],
             "sous_titres": False, "chapitre": "", "titre": ""}, duree, pl[-1]["s"])


def assembler(scene: Path, son: list[Path], ass: Path, fin: float, duree: float, out: Path):
    fonts = (ROOT / "assets" / "fonts").as_posix()
    v = (f"[0:v]split[a][b];[b]scale=108:192:force_original_aspect_ratio=increase,crop=108:192,boxblur=6:2,scale=1080:1920,eq=brightness=-0.16:saturation=1.2[f];"
         f"[a]crop=1080:1080[a1];[f][a1]overlay=0:{Y0}[s];[s]drawbox=0:{Y0 - 6}:1080:6:0xff2b40:fill,drawbox=0:{Y0 + SH}:1080:6:0xff2b40:fill,"
         f"drawbox=0:0:1080:1920:0x04060a@0.72:fill:enable='gte(t,{fin:.3f})',subtitles={ass.as_posix()}:fontsdir={fonts},format=yuv420p[v];")
    a = (f"[1:a]asplit=2[vo][vs];[3:a]volume=-15dB,atrim=0:{duree}[m0];[m0][vs]sidechaincompress=threshold=0.02:ratio=5:attack=40:release=500[mu];"
         f"[vo][2:a][mu]amix=inputs=3:duration=longest:normalize=0,atrim=0:{duree},loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scene), *sum((["-i", str(x)] for x in son), []), "-filter_complex", v + a, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", str(duree), "-movflags", "+faststart", str(out)], check=True)


def fabriquer(s: dict, d: dict, v: dict, dossier: Path, tag: str, seed: int = 7) -> dict:
    plan, duree, fin = plan_video(s, d, v["words"], v["duration"], seed)
    scene, out = dossier / f"{tag}.scene.mp4", dossier / f"{tag}.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                           "-crf", "16", "-pix_fmt", "yuv420p", str(scene)], stdin=subprocess.PIPE)
    try:
        for fr in studio.render_frames(plan, duree, SW, SH, 30, foot.PAGE, studio.ARGS_2D):
            pr.stdin.write(fr)
    finally:
        pr.stdin.close()
        if pr.wait() != 0:
            raise RuntimeError("ffmpeg (scène)")
    fx, mus, ass = dossier / f"{tag}.sfx.wav", dossier / f"{tag}.musique.wav", dossier / f"{tag}.ass"
    foot._wav(fx, rythme.bruitages(plan["plans"], duree, seed) * 32767 * 0.34)
    rythme.musique(duree + 1, [0.0], mus, seed)
    _ass({**d, "_texte": s["narration"]}, v["words"], fin, duree, ass)
    assembler(scene, [Path(v["audio"]), fx, mus], ass, fin, duree, out)
    return {"path": str(out), "duration": duree, "fin": fin}


def controle(v: dict) -> list[str]:
    """Défauts éliminatoires mesurés sur le fichier final."""
    i, err = qa.probe(v["path"]), []
    if not i:
        return ["fichier illisible"]
    x = [s for s in i["streams"] if s["codec_type"] == "video"]
    if not x or (x[0]["width"], x[0]["height"]) != (1080, 1920):
        err.append("mauvais format")
    if not any(s["codec_type"] == "audio" for s in i["streams"]):
        err.append("son absent")
    lufs, silence = qa.loudness(v["path"])
    noir = qa.black_seconds(v["path"])
    v["mesures"] = {"duree_s": round(v["duration"], 1), "lufs": lufs, "silence_s": silence, "noir_s": noir}
    if not -18 < lufs < -11:
        err.append(f"volume {lufs} LUFS")
    if silence > 1.5:
        err.append(f"silence de {silence:.1f} s")
    if noir > 0.5:
        err.append(f"écran noir {noir:.1f} s")
    if not 12 < v["duration"] < 58:
        err.append(f"durée {v['duration']:.0f} s")
    return err


def lancer(nom: str, lien: str, test: bool = False) -> None:
    from .pipeline import record_publication
    from .publish import publish
    from .voice import align
    run = Run.new("PROMO", test)
    run.d["keyword"] = "PROMO"
    try:
        if not re.fullmatch(r"https://(www\.youtube\.com/watch\?v=|youtu\.be/)[\w-]{11}", lien):
            raise ValueError("lien YouTube attendu")
        d = json.loads((ROOT / "scripts_longs" / f"{re.sub(r'[^a-z0-9_-]', '', nom.lower())}.promo.json").read_text(encoding="utf-8"))
        s = foot.normalize({"plans": d["plans"], "accroche": {}}, "tableau")
        terrain.controle(s)
        tag = "promo-" + fingerprint(s["narration"])
        run.step("voix")
        v = voixlongue.narrer([s["narration"]], run.dir, tag)
        if not v:
            raise RuntimeError("voix humaine indisponible")
        align(v[0]["words"], s["narration"])
        run.d["voix"] = v[0]["moteur"]
        run.step("rendu")
        x = fabriquer(s, d, v[0], run.dir, tag)
        graves = controle(x)
        run.d["regard"] = vu = soin.regard(x, {"plans": s["plans"]}, run)
        graves += vu["graves"]
        x.update(sujet=d["titre"], format="promo", decision="refus" if graves else "publier", qa={"eliminatoire": graves, "details": x.get("mesures")}, reconstitution=False)
        run.d["concept"] = {"titre": d["titre"], "histoire": f"Bande-annonce de {lien}", "format": "promo"}
        for plat in ("youtube", "tiktok", "instagram"):       # lien cliquable seulement via « Vidéo similaire » (YouTube) et la bio (TikTok, Instagram)
            bio = "" if plat == "youtube" else " (@mirabilium-k4t)"
            meta = {"titre": d["titre"], "description": f"{d['titre'] + chr(10) if bio else ''}{d['description']}\n\n▶️ Watch the full video on YouTube{bio}: {lien}\n\n{"Like and subscribe" if plat == "youtube" else "Like and follow"} for the next one.",
                    "hashtags": (d.get("hashtags") or {}).get(plat, []), "tags": d["tags"], "premier_commentaire": f"Watch the full video here 👉 {lien}", "format": "short"}
            run.d["videos"][plat] = {**x, "meta": meta}
        run.save()
        if test or graves:
            notify.send_video(x["path"], f"📱 Short promo {'(TEST)' if test else 'NON publié : ' + ' ; '.join(graves)}"[:900])
        else:
            for plat, y in run.d["videos"].items():
                run.step(f"publication {plat}")
                record_publication(y, publish(plat, Path(y["path"]), y["meta"], key=y.setdefault("cle_publication", str(uuid.uuid4()))))
                run.save()
            notify.send("📱 Short promo\n" + "\n".join(f"{p} : {y.get('post_url') or y.get('statut')} {y.get('publish_error') or ''}" for p, y in run.d["videos"].items()))
        run.d["status"] = "done"
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        log.exception("Short promo en échec")
        notify.send(f"❌ Short promo raté : {str(e)[:300]}")
    run.save()
