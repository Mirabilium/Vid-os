"""Nappe musicale générée par code (aucun droit d'auteur, aucun service) : accords lents, sous-basse,
souffle d'air, et pour les thèmes sombres une pulsation grave discrète. Utilisée quand assets/music est vide.

Tout est calculé en numpy par blocs de 20 s (mémoire constante, même pour 15 min), puis une petite réverbération
FFmpeg donne l'espace. ~1 s de calcul par minute de musique.
"""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi

from .core import log

SR = 44100
# Accords en notes MIDI. 8 s par accord, fondu enchaîné de 2,5 s.
MOODS = {
    "sombre": [[45, 52, 57, 60, 64], [41, 48, 53, 57, 60], [43, 48, 55, 60, 64], [43, 50, 55, 59, 62]],   # Am F C G
    "tension": [[45, 52, 57, 60], [46, 53, 58, 61], [45, 52, 57, 60], [44, 51, 56, 59]],                 # Am Bbm Am G#
    "lumineux": [[48, 55, 60, 64, 67], [45, 52, 57, 60, 64], [41, 48, 53, 57, 65], [43, 50, 55, 59, 62]],  # C Am F G
}
THEME_MOOD = {"HORREUR": "tension", "TRUECRIME": "tension", "MYSTERE": "tension", "SCIENCE": "lumineux",
              "ESPACE": "lumineux", "ANIMAUX": "lumineux", "CURIOSITE": "lumineux"}
BAR = 8.0
XF = 2.5


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _chord_weights(t: np.ndarray, n_chords: int) -> np.ndarray:
    """Poids (n_chords, len(t)) : chaque accord monte/descend en cosinus, fondu de XF secondes."""
    idx = np.floor(t / BAR).astype(int)
    pos = t - idx * BAR
    w = np.zeros((n_chords, len(t)), np.float32)
    cur = idx % n_chords
    prev = (idx - 1) % n_chords
    fade_in = np.clip(pos / XF, 0, 1)
    fade_in = np.where(idx == 0, 1.0, 0.5 - 0.5 * np.cos(np.pi * fade_in))
    for c in range(n_chords):
        w[c] += np.where(cur == c, fade_in, 0)
        w[c] += np.where((prev == c) & (pos < XF) & (idx > 0), 1 - fade_in, 0)
    return w


def generate(duration: float, path: Path, mood: str = "sombre", seed: int = 0) -> Path:
    chords = MOODS.get(mood, MOODS["sombre"])
    rng = np.random.default_rng(seed)
    notes = sorted({m for c in chords for m in c})
    phase = {m: rng.uniform(0, 6.28, 4) for m in notes}
    trem = {m: (rng.uniform(0.05, 0.16), rng.uniform(0, 6.28)) for m in notes}
    n = int(duration * SR)
    raw = path.with_suffix(".dry.wav")
    block = 20 * SR
    sos = butter(2, [160, 1100], btype="band", fs=SR, output="sos")
    zi = sosfilt_zi(sos) * 0.0
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        peak_guess = 0.0
        for b0 in range(0, n, block):
            t = np.arange(b0, min(n, b0 + block)) / SR
            w = _chord_weights(t, len(chords))
            L = np.zeros(len(t), np.float32)
            R = np.zeros(len(t), np.float32)
            for m in notes:
                amp = np.zeros(len(t), np.float32)
                for c, ch in enumerate(chords):
                    if m in ch:
                        amp += w[c]
                if not amp.any():
                    continue
                f = _hz(m)
                tf, tp = trem[m]
                a = amp * (0.75 + 0.25 * np.sin(2 * np.pi * tf * t + tp)) * (1.0 if m < 55 else 0.6)
                ph = phase[m]
                for det, pan, p0 in ((-0.0018, 0.8, ph[0]), (0.0018, 0.2, ph[1])):   # 2 voix désaccordées = largeur
                    ff = f * (1 + det)
                    s = (np.sin(2 * np.pi * ff * t + p0) + 0.28 * np.sin(4 * np.pi * ff * t + ph[2])
                         + 0.10 * np.sin(6 * np.pi * ff * t + ph[3])) * a
                    L += s * pan
                    R += s * (1 - pan)
            # sous-basse : fondamentale de l'accord, une octave plus bas
            sub = np.zeros(len(t), np.float32)
            for c, ch in enumerate(chords):
                sub += w[c] * np.sin(2 * np.pi * _hz(ch[0] - 12) * t)
            L += 0.55 * sub
            R += 0.55 * sub
            # souffle d'air (bruit doux, passe-bas par moyenne glissante)
            air, zi = sosfilt(sos, rng.standard_normal(len(t)), zi=zi)
            air = air.astype(np.float32) * 0.35
            air *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.03 * t)
            L += 0.9 * air
            R += 0.9 * np.roll(air, 331)
            if mood == "tension":            # pulsation grave toutes les 4 s (« cœur »), très discrète
                beat = np.zeros(len(t), np.float32)
                for off in (0.0, 0.32):
                    tb = np.mod(t - off, 4.0)
                    beat += np.sin(2 * np.pi * 52 * tb) * np.exp(-tb * 14) * (1.0 if off == 0 else 0.6)
                L += 1.1 * beat
                R += 1.1 * beat
            env = np.minimum(1, np.minimum(t / 4.0, (duration - t) / 4.0)).clip(0, 1)
            st = np.stack([L * env, R * env], 1) * 0.11
            peak_guess = max(peak_guess, float(np.abs(st).max()))
            wf.writeframes((np.tanh(st) * 32767).astype(np.int16).tobytes())
    # espace : réverbération légère + égalisation (la nappe reste sous la voix : on creuse 1-4 kHz)
    af = ("aecho=0.8:0.75:140|260|410:0.32|0.22|0.14,equalizer=f=2500:t=q:w=1.2:g=-6,"
          "lowpass=f=6000,highpass=f=35,loudnorm=I=-20:TP=-3")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af, "-ar", str(SR), str(path)],
                       capture_output=True)
    raw.unlink(missing_ok=True) if r.returncode == 0 else None
    if r.returncode != 0:
        log.warning("Musique : réverbération ignorée (%s)", r.stderr.decode()[:150])
        raw.replace(path)
    return path


def for_theme(keyword: str, duration: float, out_dir: Path, seed: int = 0) -> Path:
    mood = THEME_MOOD.get((keyword or "").upper(), "sombre")
    p = out_dir / f"musique-{mood}-{int(duration)}-{seed}.wav"
    if not p.exists():
        generate(duration, p, mood, seed)
    return p
