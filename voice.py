"""Narration française gratuite (edge-tts) + horodatage mot par mot pour les sous-titres."""
from __future__ import annotations

import asyncio
import json
import subprocess
import wave
from pathlib import Path

from .core import log


async def _tts(text: str, voice: str, rate: str, mp3: Path):
    import edge_tts

    com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({"w": chunk["text"], "s": chunk["offset"] / 1e7,
                              "e": (chunk["offset"] + chunk["duration"]) / 1e7})
    return words


def _probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])


def _offline_fallback(text: str, wav: Path):
    """Mode hors-ligne (tests uniquement) : piste silencieuse + minutage estimé. Jamais publié (QA le bloque)."""
    words, t = [], 0.3
    for w in text.split():
        d = 0.12 + 0.055 * len(w)
        words.append({"w": w, "s": t, "e": t + d})
        t += d + (0.25 if w[-1] in ".!?" else 0.05)
    sr = 24000
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(b"\x00\x00" * int((t + 0.4) * sr))
    return words


def narrate(text: str, voice: str, rate: str, out_dir: Path, name: str) -> dict:
    """Renvoie {'audio': chemin, 'words': [...], 'duration': s, 'offline': bool}. Mis en cache."""
    cache = out_dir / f"{name}.voice.json"
    if cache.exists():
        return json.loads(cache.read_text())
    mp3 = out_dir / f"{name}.mp3"
    offline = False
    words = []
    for attempt in range(3):
        try:
            words = asyncio.run(_tts(text, voice, rate, mp3))
            if words and mp3.stat().st_size > 1000:
                break
        except Exception as e:  # réseau, quota…
            log.warning("edge-tts échec (%s/3): %s", attempt + 1, e)
    if not words:
        mp3 = out_dir / f"{name}.wav"
        words = _offline_fallback(text, mp3)
        offline = True
    res = {"audio": str(mp3), "words": words, "duration": _probe_duration(mp3), "offline": offline}
    cache.write_text(json.dumps(res, ensure_ascii=False))
    return res
