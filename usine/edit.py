"""Montage automatique : animation + voix + sons + musique + sous-titres ASS -> MP4 1080x1920."""
from __future__ import annotations

import random
import subprocess
from pathlib import Path

from .core import CFG, ROOT, log
from . import studio
from .compose import PANEL_H, render_composite, render_fullscreen
from .satisfying import synth_sfx

FONTS = ROOT / "assets" / "fonts"
MUSIC = ROOT / "assets" / "music"

STYLES = {
    #        police, taille, couleur mot actif (BGR), contour, ombre, y (centre), car./ligne
    "punchy": ("Archivo Black", 92, "&H0000E5FF", 9, 0, 1290, 14),
    "clean": ("Archivo Black", 84, "&H00C8B4FF", 7, 3, 1290, 15),
}
SUB_Y_FULLSCREEN = 1390   # position si pas d'image (animation plein écran)
SUB_Y_PHOTO = 1235        # rendu plein écran photo : sous le centre, au-dessus de l'interface des applis
HOOK_Y_PHOTO = 760


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _esc(w: str) -> str:
    return w.replace("{", "(").replace("}", ")").replace("\\", "")


# Mots qui ne doivent jamais finir un sous-titre (on les fait passer au bloc suivant).
WEAK = set("""le la les l' un une des du de d' au aux à a en dans sur sous par pour avec sans chez vers entre
et ou mais donc car ni que qu' qui dont où ce cet cette ces se s' ne n' me m' te t' son sa ses ton ta tes mon ma
mes leur leurs notre votre nos vos y est sont plus très si quand comme""".split())


def _weak(w) -> bool:
    t = w["w"].casefold().strip(".,!?;:«»\"()")
    return t in WEAK or (t.endswith("'") or "'" in t and t.split("'")[0] + "'" in WEAK and t.split("'")[1] == "")


def chunk_words(words, max_chars=14, max_words=4):
    """Blocs courts (≤ 2 lignes de max_chars) qui ne mélangent JAMAIS deux phrases
    et ne finissent JAMAIS sur un petit mot (le, une, de, en, dans…).

    Coupe après une fin de phrase ('p' == '.'), après une virgule si le bloc a déjà 2 mots,
    et quand le bloc serait trop long. 'p' vient de voice.align (repli : ponctuation dans le mot)."""
    def punct(w):
        p = w.get("p")
        if p is None:
            p = "." if w["w"][-1:] in ".!?;:" else ("," if w["w"][-1:] == "," else "")
        return p

    def fits(ws):
        txt = " ".join(x["w"] for x in ws)
        l1, l2 = _two_lines([x["w"] for x in ws], max_chars)
        return len(txt) <= max_chars * 2 and not (l2 and len(" ".join(ws[i]["w"] for i in l2)) > max_chars)

    chunks, cur = [], []
    for w in words:
        if cur:
            last = punct(cur[-1])
            if last == "." or (last == "," and len(cur) >= 2):
                chunks.append(cur)
                cur = []
            elif not fits(cur + [w]) or len(cur) >= max_words:
                # on coupe ; les petits mots en fin de bloc partent avec le mot suivant
                carry = []
                while len(cur) > 1 and _weak(cur[-1]) and not punct(cur[-1]):
                    carry.insert(0, cur.pop())
                chunks.append(cur)
                cur = carry
                if cur and not fits(cur + [w]):  # cas extrême : on garde le petit mot seul plutôt que tout casser
                    chunks.append(cur)
                    cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def _two_lines(texts, max_chars):
    """Coupe une liste de mots en 2 lignes ; renvoie les indices de chaque ligne."""
    line1, line2 = [], []
    for i, t in enumerate(texts):
        if not line2 and len(" ".join(texts[j] for j in line1 + [i])) <= max_chars:
            line1.append(i)
        else:
            line2.append(i)
    return line1, line2


def _wrap_hook(text: str, max_chars: int = 13) -> str:
    out, line = [], ""
    for w in text.split():
        if line and len(line) + 1 + len(w) > max_chars:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    out.append(line)
    return "\\N".join(out[:3])


LABEL_COLORS = {"ARCHIVE": "&H00FFFFFF"}      # reconstitution / témoignage = ambre (bien visible)
AMBER = "&H0030C8FF"


def _overlays(scenes, W: int, H: int) -> list[str]:
    """Étiquettes honnêtes (ARCHIVE / RECONSTITUTION 3D / TÉMOIGNAGE RECONSTITUÉ), crédits photo,
    incrustations lieu/date. Les étiquettes restent affichées tant que l'image est à l'écran."""
    out = []
    merged = []
    for sc in scenes or []:
        key = (sc.get("label", ""), sc.get("credit", "") if sc.get("kind") == "archive" else "")
        if merged and merged[-1][0] == key and abs(merged[-1][2] - sc["s"]) < 0.05:
            merged[-1][2] = sc["e"]
        else:
            merged.append([key, sc["s"], sc["e"]])
    for (label, cred), s, e in merged:
        s = max(s, 2.3) if s < 2.3 else s          # rien au-dessus de l'accroche géante
        if not label or e - s < 0.3:
            continue
        col = LABEL_COLORS.get(label, AMBER)
        out.append(f"Dialogue: 3,{_ass_time(s)},{_ass_time(e)},Label,,0,0,0,,"
                   f"{{\\an7\\pos(58,150)\\c{col}\\fad(150,0)}}{_esc(label)}")
        if cred:
            out.append(f"Dialogue: 3,{_ass_time(s)},{_ass_time(e)},Credit,,0,0,0,,"
                       f"{{\\an7\\pos(62,214)\\fad(150,0)}}{_esc(cred[:70])}")
    for sc in scenes or []:
        txt = sc.get("incrustation")
        if not txt or sc["s"] < 2.3:
            continue
        e = min(sc["e"], sc["s"] + 3.2)
        out.append(f"Dialogue: 3,{_ass_time(sc['s'] + 0.15)},{_ass_time(e)},Lieu,,0,0,0,,"
                   f"{{\\an1\\move(40,1075,70,1075,0,300)\\fad(200,250)}}{{\\c{AMBER}}}— {{\\c&H00FFFFFF}}{_esc(txt)}")
    return out


def build_ass(words, hook: str, style: str, W: int, H: int, path: Path, with_images: bool = True,
              layout: str = "split", scenes=None):
    font, size, hl, outline, shadow, y, max_chars = STYLES[style]
    if layout == "photo":
        y = SUB_Y_PHOTO
    elif not with_images:
        y = SUB_Y_FULLSCREEN
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,{outline},{shadow},5,60,60,0,1
Style: Label,Archivo Black,34,&H00FFFFFF,&H00FFFFFF,&H8C000000,&H00000000,0,0,0,0,100,100,2,0,3,12,0,7,0,0,0,1
Style: Credit,DejaVu Sans,23,&H30FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,7,0,0,0,1
Style: Lieu,Anton,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,3,0,1,4,0,1,0,0,0,1
Style: Hook,Anton,{215 if layout == "photo" else 138},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,12,7,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        hook_txt = _wrap_hook(_esc(hook.upper()), 10 if layout == "photo" else 13)
        hy = HOOK_Y_PHOTO if layout == "photo" else (PANEL_H // 2 if with_images else int(H * 0.40))
        # énorme, plein centre, 2,3 s : "pop" à l'entrée puis légère respiration
        lines.append(f"Dialogue: 2,{_ass_time(0)},{_ass_time(2.3)},Hook,,0,0,0,,"
                     f"{{\\an5\\pos({W//2},{hy})\\fad(0,200)\\fscx60\\fscy60"
                     f"\\t(0,120,\\fscx108\\fscy108)\\t(120,220,\\fscx100\\fscy100)}}{hook_txt}")
    chunks = chunk_words(words, max_chars)
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else ch[-1]["e"] + 0.6
        end_chunk = min(nxt, ch[-1]["e"] + 0.45)  # pas de sous-titre figé pendant un silence
        for wi, w in enumerate(ch):
            s = w["s"]
            e = ch[wi + 1]["s"] if wi + 1 < len(ch) else end_chunk
            parts = []
            for k, x in enumerate(ch):
                t = _esc(x["w"])
                parts.append(f"{{\\c{hl}}}{t}{{\\c&H00FFFFFF}}" if k == wi else t)
            l1, l2 = _two_lines([x["w"] for x in ch], max_chars)
            txt = " ".join(parts[i] for i in l1)
            if l2:
                txt += "\\N" + " ".join(parts[i] for i in l2)
            pop = "\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)" if wi == 0 else ""
            lines.append(f"Dialogue: 1,{_ass_time(s)},{_ass_time(e)},Sub,,0,0,0,,"
                         f"{{\\an5\\pos({W//2},{y}){pop}}}{txt}")
    lines += _overlays(scenes, W, H)
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    return chunks


def first_appearances(scenes) -> list[float]:
    """Instants où un objet apparaît pour la 1re fois sur le plateau (il tombe -> bruit de papier)."""
    seen, out = set(), []
    for sc in scenes or []:
        v = sc.get("vid")
        if v and v not in seen:
            seen.add(v)
            out.append(sc["s"])
    return out


def _generated_music(duration: float, work: Path, seed: int):
    if not CFG["video"].get("musique_generee", True):
        return None
    try:
        from .music import for_theme
        return for_theme(work.name.split("-")[-1].upper(), duration + 1, work, seed % 7)
    except Exception as e:   # la musique est un plus : jamais bloquante
        log.warning("Musique générée indisponible : %s", e)
        return None


def pick_music():
    tracks = [p for p in MUSIC.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
    return random.choice(tracks) if tracks else None


def render_video(*, out: Path, voice: dict, hook: str, style: str, sim: str, seed: int,
                 scenes: list[dict] | None = None) -> dict:
    """scenes = [{'s': début, 'e': fin, 'img': chemin|None}] calées sur la voix."""
    vc = CFG["video"]
    W, H, fps = vc["largeur"], vc["hauteur"], vc["fps"]
    duration = round(voice["duration"] + 1.2, 2)
    work = out.parent
    scenes = scenes or []
    n_img = sum(1 for sc in scenes if sc.get("img") or sc.get("vid"))
    mode = CFG.get("images", {}).get("rendu", "studio")
    use_studio = mode == "studio" and bool(scenes) and all(sc.get("vid") for sc in scenes) and studio.available()
    if use_studio:
        fps = vc.get("fps_studio", 24)
    photo = use_studio or (mode in ("plein_ecran", "studio") and scenes and all(sc.get("img") for sc in scenes))
    ass = work / f"{out.stem}.ass"
    build_ass(voice["words"], hook, style, W, H, ass, with_images=n_img > 0, layout="photo" if photo else "split",
              scenes=scenes if photo else None)
    sfx = work / f"{out.stem}.sfx.wav"
    music = pick_music() or _generated_music(duration, work, seed)

    if use_studio:   # images JPEG du plateau 3D
        vin = ["-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-"]
        grade = ",noise=alls=5:allf=t,vignette=angle=PI/4.6"     # grain pellicule + vignette légère
    else:
        vin = ["-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
        grade = ""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *vin, "-i", voice["audio"], "-i", str(sfx)]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music)]
    fa = (f"[0:v]scale={W}:{H}{grade},ass={ass.as_posix()}:fontsdir={FONTS.as_posix()},format=yuv420p[v];"
          f"[1:a]aresample=44100,apad,atrim=0:{duration},asplit=3[vo][vsc][vsm];"
          f"[2:a]aresample=44100,volume={vc['volume_sfx_db']}dB[sf];"
          f"[sf][vsc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[sfd];")
    if music:
        fa += (f"[3:a]aresample=44100,volume={vc['volume_musique_db']}dB,atrim=0:{duration}[mu0];"
               f"[mu0][vsm]sidechaincompress=threshold=0.02:ratio=4:attack=40:release=600[mu];"
               f"[vo][sfd][mu]amix=inputs=3:duration=first:normalize=0")
    else:
        fa += "[vsm]anullsink;[vo][sfd]amix=inputs=2:duration=first:normalize=0"
    fa += f",afade=t=out:st={duration-0.6}:d=0.6,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    cmd += ["-filter_complex", fa, "-map", "[v]", "-map", "[a]", "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", str(vc["crf"]), "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(out)]

    log.info("Rendu %s (%s, %.1fs, %d scènes illustrées)", out.name, "studio 3D" if use_studio else sim,
             duration, n_img)
    if use_studio:
        gen = studio.render_frames(studio.build_plan(scenes, seed), duration, W, H, fps)
        synth_whoosh([sc["s"] for sc in scenes[1:]], duration, str(sfx), seed=seed, drops=first_appearances(scenes))
    elif photo:
        gen = render_fullscreen(duration, W, H, fps, scenes, work)
        synth_whoosh([sc["s"] for sc in scenes[1:]], duration, str(sfx), seed=seed)
    else:
        gen = render_composite(sim, seed, duration, W, H, fps, scenes, work)
        events = _simulate_events(sim, seed, duration, W, H, fps)
        synth_sfx(events, duration, str(sfx), seed=seed)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fr in gen:
            proc.stdin.write(fr)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg a échoué (code {rc})")
    return {"path": str(out), "duration": duration, "sim": "studio" if use_studio else ("photo" if photo else sim),
            "seed": seed,
            "music": music.name if music else None,
            "scenes": len(scenes), "scenes_illustrees": n_img}


def _simulate_events(sim_name, seed, duration, W, H, fps):
    import numpy as np

    from .satisfying import SIMS
    sim = SIMS[sim_name](W, H, np.random.default_rng(seed))
    for _ in range(int(round(duration * fps))):
        sim.step(1.0 / fps)
    return sim.events


def paper_drop(rng, sr: int = 44100):
    """Feuille / photo qui tombe sur le bois : froissement aigu bref + petit choc sourd (synthèse, aucun droit)."""
    import numpy as np
    from scipy.signal import butter, sosfilt
    L = int(0.32 * sr)
    t = np.arange(L) / sr
    sos = butter(2, [1400, 7000], btype="band", fs=sr, output="sos")
    swish = sosfilt(sos, rng.standard_normal(L)) * np.clip(t / 0.012, 0, 1) * np.exp(-t * 26)
    tap = sosfilt(butter(2, [2500, 9000], btype="band", fs=sr, output="sos"), rng.standard_normal(L))
    tap *= np.exp(-np.maximum(0, t - 0.035) * 90) * (t > 0.035)
    thud = np.sin(2 * np.pi * (95 + 40 * np.exp(-t * 30)) * t) * np.exp(-t * 32) * (t > 0.03)
    y = 0.55 * swish + 0.35 * tap + 0.5 * thud
    return (y / (np.abs(y).max() or 1)).astype(np.float32)


def synth_whoosh(cuts, duration: float, path: str, sr: int = 44100, seed: int = 0, drops=(), impact: bool = True,
                 whoosh_gain: float = 1.0):
    """Souffle discret à chaque coupe + bruit de papier quand un objet tombe sur le bureau + impact grave au début
    (synthèse maison, aucun droit). Les souffles sont mis en cache (calcul lent en Python pur)."""
    import wave

    import numpy as np
    rng = np.random.default_rng(seed)
    out = np.zeros(int(duration * sr) + sr, np.float32)
    L = int(0.42 * sr)
    tt = np.arange(L) / sr
    for k, t in enumerate(cuts):
        noise = rng.standard_normal(L).astype(np.float32)
        # bruit filtré dont la "couleur" monte puis redescend (passe-bas glissant simple)
        cutoff = 0.04 + 0.22 * np.sin(np.pi * tt / tt[-1]) ** 2
        y = np.zeros(L, np.float32)
        acc = 0.0
        for i in range(L):
            acc += cutoff[i] * (noise[i] - acc)
            y[i] = acc
        env = np.sin(np.pi * np.clip(tt / (0.42 * 0.9), 0, 1)) ** 2
        s = max(0, int((t - 0.22) * sr))          # le souffle culmine sur la coupe
        e = min(len(out), s + L)
        out[s:e] += (y * env * (0.9 if k % 2 else 0.75) * whoosh_gain)[: e - s]
    for t in drops:                               # l'objet touche le bureau ~0,38 s après son apparition
        d = paper_drop(rng, sr) * (0.8 + 0.3 * rng.random())
        s = int(max(0.0, t + 0.30) * sr)
        e = min(len(out), s + len(d))
        if e > s:
            out[s:e] += d[: e - s] * 0.9
    if impact:                                    # impact d'ouverture (accompagne l'accroche)
        Li = int(0.6 * sr)
        ti = np.arange(Li) / sr
        boom = np.sin(2 * np.pi * (55 + 40 * np.exp(-ti * 18)) * ti) * np.exp(-ti * 6)
        out[:Li] += 1.4 * boom.astype(np.float32)
    out = out[: int(duration * sr)]
    peak = float(np.max(np.abs(out))) or 1.0
    out = np.tanh(out / peak * 1.1) * 0.8
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
