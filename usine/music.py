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
    # horreur : grappes dissonantes très graves (secondes mineures, triton) qui ne se résolvent jamais
    "horreur": [[33, 34, 40, 46], [32, 33, 39, 45], [34, 35, 41, 47], [33, 34, 39, 46]],
    # enquête : mineur sombre, pulsation régulière (comme une horloge de salle d'interrogatoire)
    "enquete": [[40, 47, 52, 55, 59], [38, 45, 50, 53, 57], [36, 43, 48, 52, 55], [35, 42, 47, 50, 54]],  # Em Dm C Bdim
}
THEME_MOOD = {"HORREUR": "horreur", "TRUECRIME": "enquete", "MYSTERE": "enquete", "SCIENCE": "lumineux",
              "ESPACE": "lumineux", "ANIMAUX": "lumineux", "CURIOSITE": "lumineux", "FUNFACTS": "lumineux",
              "CORPS": "lumineux", "CONVERSATION": "lumineux"}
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
        hb = [0.0]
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
            if mood == "horreur":            # cœur qui accélère vers la fin + grincements métalliques rares
                prog = np.clip(t / max(duration, 1), 0, 1)
                bpm = 52 + 38 * prog ** 2
                ph_b = hb[0] + np.cumsum(bpm / 60.0 / SR)        # phase continue d'un bloc à l'autre
                hb[0] = float(ph_b[-1])
                tb = (ph_b % 1.0) * 60.0 / bpm
                beat = (np.sin(2 * np.pi * 48 * tb) * np.exp(-tb * 16)
                        + 0.6 * np.sin(2 * np.pi * 44 * np.maximum(tb - 0.26, 0)) * np.exp(-np.maximum(tb - 0.26, 0) * 16) * (tb > 0.26))
                L += 1.3 * beat * (0.4 + 0.6 * prog)
                R += 1.3 * beat * (0.4 + 0.6 * prog)
                scrape = np.zeros(len(t), np.float32)
                for c0 in np.arange(np.ceil(t[0] / 11.0) * 11.0, t[-1], 11.0):
                    if rng.random() < 0.55:
                        tt = t - c0 - rng.uniform(0, 5)
                        m = (tt > 0) & (tt < 2.2)
                        f0 = rng.uniform(900, 1700)
                        scrape[m] += (np.sin(2 * np.pi * (f0 + 140 * np.sin(tt[m] * 3.1)) * tt[m])
                                      * np.sin(np.pi * tt[m] / 2.2) ** 2 * 0.18)
                L += scrape
                R += np.roll(scrape, 211)
            if mood == "enquete":            # horloge feutrée (1 coup / s) + pulsation grave toutes les 2 s
                tk = np.mod(t, 1.0)
                tick = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-tk * 160) * 0.22
                tb = np.mod(t, 2.0)
                L += tick + 0.9 * np.sin(2 * np.pi * 55 * tb) * np.exp(-tb * 10)
                R += 0.8 * tick + 0.9 * np.sin(2 * np.pi * 55 * tb) * np.exp(-tb * 10)
            if mood == "lumineux":           # arpège pincé à 112 bpm : vie et rythme pour les fun facts
                step = 60 / 112 / 2
                idx = np.floor(t / step).astype(int)
                tp = t - idx * step
                cur = np.floor(t / BAR).astype(int) % len(chords)
                pl = np.zeros(len(t), np.float32)
                for c, ch in enumerate(chords):
                    m = cur == c
                    if m.any():
                        notes_c = np.array([_hz(x + 12) for x in ch])
                        f = notes_c[idx[m] % len(notes_c)]
                        pl[m] = np.sin(2 * np.pi * f * tp[m]) * np.exp(-tp[m] * 9)
                L += 0.45 * pl
                R += 0.45 * np.roll(pl, 97)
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


# Musiques rythmées des Shorts (28/12/2026) : tout est synthétisé ici, donc aucun droit et aucun risque de blocage.
#   malice : pizzicato et claquements de doigts (histoires vraies, humour) ; elan : basse et caisse claire qui poussent (motivation, exploits) ; doux : guitare pincée lente (émotion)
STYLES = {"malice": (104, [[45, 48, 52, 48], [43, 47, 50, 47], [41, 45, 48, 45], [40, 44, 47, 50]]),
          "elan": (92, [[38, 41, 45, 41], [34, 38, 41, 38], [41, 45, 48, 45], [36, 40, 43, 40]]),
          "doux": (76, [[48, 52, 55, 59], [45, 48, 52, 55], [41, 45, 48, 52], [43, 47, 50, 53]])}


def rythmee(duration: float, path: Path, style: str, seed: int = 0) -> Path:
    bpm, acc = STYLES[style]
    bpm += (seed % 3) * 2
    dec, rng = [0, 2, -3, 5, -2, 3, 0][seed % 7], np.random.default_rng(seed)
    n, b = int((duration + 0.5) * SR), 60 / bpm
    L, R = np.zeros(n, np.float32), np.zeros(n, np.float32)

    def pose(x, t, g, pan=0.5):
        i = int(t * SR)
        if 0 <= i < n:
            y = x[: n - i]
            L[i:i + len(y)] += y * g * (1 - pan) * 2
            R[i:i + len(y)] += y * g * pan * 2

    def corde(f, d, brillant):                              # corde pincée (Karplus-Strong)
        p = max(2, int(SR / f))
        buf, out = rng.uniform(-1, 1, p), np.zeros(int(d * SR), np.float32)
        for i in range(0, len(out), p):
            m = min(p, len(out) - i)
            out[i:i + m] = buf[:m]
            buf = brillant * (0.5 * buf + 0.5 * np.roll(buf, 1))
        return out * np.minimum(1, np.arange(len(out))[::-1] / (0.02 * SR))

    q = lambda d: np.arange(int(d * SR)) / SR               # noqa: E731
    kick = np.sin(2 * np.pi * (46 * q(.35) + 60 * (1 - np.exp(-q(.35) * 30)) / 30)) * np.exp(-q(.35) * 11)
    bruit = rng.standard_normal(int(.18 * SR))
    clap = sosfilt(butter(2, [1100, 4200], btype="band", fs=SR, output="sos"), bruit) * np.exp(-q(.18) * 34)
    hat = sosfilt(butter(2, 7000, btype="high", fs=SR, output="sos"), bruit[: int(.05 * SR)]) * np.exp(-q(.05) * 90)
    cache = {}
    pas, k = b / 2, 0
    while k * pas < duration:
        t, mes = k * pas, (k // 8) % len(acc)
        c, h = acc[mes], k % 8
        note = c[(h // 2 + (k // 32)) % len(c)] + dec
        joue = {"malice": h in (0, 3, 4, 6, 7), "elan": True, "doux": True}[style]
        if joue:
            m = note + (24 if style != "elan" else 24) + (12 if h in (3, 7) and style == "malice" else 0)
            if m not in cache:
                cache[m] = corde(_hz(m), {"malice": .22, "elan": .4, "doux": 1.3}[style], {"malice": .975, "elan": .985, "doux": .996}[style])
            pose(cache[m], t, 0.30 if h % 4 else 0.42, 0.35 + 0.3 * ((k * 7) % 5) / 4)
        if h in (0, 4) or (style == "elan" and h == 3):      # basse
            f, d = _hz(c[0] + dec - (0 if style != "doux" else 12)), {"malice": .28, "elan": .5, "doux": 1.2}[style]
            pose((np.sin(2 * np.pi * f * q(d)) + .3 * np.sin(4 * np.pi * f * q(d))) * np.exp(-q(d) * (7 if style == "malice" else 3)), t, .5)
        if style != "doux" and t > b * 4 * (style == "elan") - 0.01:
            if h in (0, 4) or (style == "elan" and h == 5):
                pose(kick, t, .75)
            if h in (2, 6):
                pose(clap, t, .30 if style == "malice" else .5, .55)
            pose(hat, t, .10 if h % 2 else .05, .62)
        k += 1
    env = np.minimum(1, (duration + .4 - np.arange(n) / SR) / .5).clip(0, 1)
    st = np.tanh(np.stack([L * env, R * env], 1) * .8)
    raw = path.with_suffix(".dry.wav")
    with wave.open(str(raw), "wb") as wf:
        wf.setnchannels(2), wf.setsampwidth(2), wf.setframerate(SR)
        wf.writeframes((st * 30000).astype(np.int16).tobytes())
    af = "aecho=0.85:0.6:60|130:0.16|0.09,equalizer=f=2600:t=q:w=1.2:g=-5,highpass=f=38,loudnorm=I=-20:TP=-3"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af, "-ar", str(SR), str(path)], capture_output=True)
    if r.returncode:
        raw.replace(path)
    raw.unlink(missing_ok=True)
    return path


def for_theme(keyword: str, duration: float, out_dir: Path, seed: int = 0, mood: str | None = None) -> Path:
    mood = mood or THEME_MOOD.get((keyword or "").upper(), "sombre")
    p = out_dir / f"musique-{mood}-{int(duration)}-{seed}.wav"
    if not p.exists():
        (rythmee if mood in STYLES else generate)(duration, p, mood, seed)
    return p
