"""Montage automatique : animation + voix + sons + musique + sous-titres ASS -> MP4 1080x1920."""
from __future__ import annotations

import random
import subprocess
from pathlib import Path

from .core import CFG, ROOT, log
from .satisfying import render_frames, synth_sfx

FONTS = ROOT / "assets" / "fonts"
MUSIC = ROOT / "assets" / "music"

STYLES = {
    #        police, taille, couleur mot actif (BGR), contour, ombre, y
    "punchy": ("Archivo Black", 82, "&H0000E5FF", 8, 0, 1390),
    "clean": ("Archivo Black", 66, "&H00C8B4FF", 5, 3, 1360),
}


def _ass_time(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _esc(w: str) -> str:
    return w.replace("{", "(").replace("}", ")").replace("\\", "")


def chunk_words(words, max_chars=15, max_words=3):
    """Regroupe les mots en blocs courts (≤ 2 lignes à l'écran)."""
    chunks, cur = [], []
    for w in words:
        txt = " ".join(x["w"] for x in cur + [w])
        if cur and (len(txt) > max_chars * 2 or len(cur) >= max_words or cur[-1]["w"][-1:] in ".!?,"):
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


def build_ass(words, hook: str, style: str, W: int, H: int, path: Path):
    font, size, hl, outline, shadow, y = STYLES[style]
    max_chars = 15
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,{outline},{shadow},5,60,60,0,1
Style: Hook,Anton,92,&H00FFFFFF,&H00FFFFFF,&H00141414,&H00141414,0,0,0,0,100,100,1,0,3,18,0,8,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        hook_txt = _esc(hook.upper())
        lines.append(f"Dialogue: 2,{_ass_time(0)},{_ass_time(2.8)},Hook,,0,0,0,,"
                     f"{{\\an8\\pos({W//2},{int(H*0.115)})\\fad(0,250)\\fscx80\\fscy80\\t(0,140,\\fscx100\\fscy100)}}{hook_txt}")
    chunks = chunk_words(words, max_chars)
    for ci, ch in enumerate(chunks):
        end_chunk = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else ch[-1]["e"] + 0.6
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
            pop = "\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)" if wi == 0 else ""
            lines.append(f"Dialogue: 1,{_ass_time(s)},{_ass_time(e)},Sub,,0,0,0,,"
                         f"{{\\an5\\pos({W//2},{y}){pop}}}{txt}")
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    return chunks


def pick_music():
    tracks = [p for p in MUSIC.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
    return random.choice(tracks) if tracks else None


def render_video(*, out: Path, voice: dict, hook: str, style: str, sim: str, seed: int) -> dict:
    vc = CFG["video"]
    W, H, fps = vc["largeur"], vc["hauteur"], vc["fps"]
    duration = round(voice["duration"] + 1.2, 2)
    work = out.parent
    ass = work / f"{out.stem}.ass"
    build_ass(voice["words"], hook, style, W, H, ass)
    sfx = work / f"{out.stem}.sfx.wav"
    music = pick_music()

    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-i", voice["audio"], "-i", str(sfx)]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music)]
    fa = (f"[0:v]ass={ass.as_posix()}:fontsdir={FONTS.as_posix()},format=yuv420p[v];"
          f"[1:a]aresample=44100,apad,atrim=0:{duration},asplit=2[vo][vsc];"
          f"[2:a]aresample=44100,volume={vc['volume_sfx_db']}dB[sf];"
          f"[sf][vsc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[sfd];")
    if music:
        fa += (f"[3:a]aresample=44100,volume={vc['volume_musique_db']}dB,atrim=0:{duration}[mu];"
               f"[vo][sfd][mu]amix=inputs=3:duration=first:normalize=0")
    else:
        fa += "[vo][sfd]amix=inputs=2:duration=first:normalize=0"
    fa += f",afade=t=out:st={duration-0.6}:d=0.6,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    cmd += ["-filter_complex", fa, "-map", "[v]", "-map", "[a]", "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", str(vc["crf"]), "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(out)]

    log.info("Rendu %s (%s, %.1fs)", out.name, sim, duration)
    gen = render_frames(sim, seed, duration, W, H, fps)
    # 1re passe : on a besoin des événements sonores avant l'encodage -> on simule d'abord sans dessin coûteux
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
    return {"path": str(out), "duration": duration, "sim": sim, "seed": seed,
            "music": music.name if music else None}


def _simulate_events(sim_name, seed, duration, W, H, fps):
    import numpy as np

    from .satisfying import SIMS
    sim = SIMS[sim_name](W, H, np.random.default_rng(seed))
    for _ in range(int(round(duration * fps))):
        sim.step(1.0 / fps)
    return sim.events
