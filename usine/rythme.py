"""Musique et bruitages des vidéos longues, composés par le code (aucun droit) : un vrai beat, qui respire et relance à chaque chapitre."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
BPM = 96.0
MES = 4 * 60 / BPM                                             # 1 mesure = 2,5 s
ACCORDS = [[45, 57, 60, 64], [41, 53, 57, 60], [48, 55, 60, 64], [43, 55, 59, 62]]      # Am F C G


def _f(x, bande, ordre=2, genre="band"):
    return sosfilt(butter(ordre, bande, btype=genre, fs=SR, output="sos"), x).astype(np.float32)


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _scie(f, n, voix=3):
    t = np.arange(n) / SR
    return sum(2 * ((f * (1 + d) * t + p) % 1) - 1 for d, p in zip(np.linspace(-0.006, 0.006, voix), (0, .37, .71))) / voix


def _boucles(seed: int) -> dict[str, np.ndarray]:
    """4 mesures par couche : basse, nappe pincée, charley, grosse caisse, claque, mélodie."""
    rng, N = np.random.default_rng(seed), int(4 * MES * SR)
    t1 = lambda d: np.arange(int(d * SR)) / SR                  # noqa: E731
    kick = (lambda t: np.sin(2 * np.pi * (46 * t + 70 / 28 * (1 - np.exp(-28 * t)))) * np.exp(-6.5 * t))(t1(0.42))
    clap = _f(rng.standard_normal(int(0.25 * SR)), [900, 5200]) * np.exp(-t1(0.25) * 17) * (1 + 0.6 * (np.modf(t1(0.25) * 85)[0] < 0.5) * (t1(0.25) < 0.035))
    hat = _f(rng.standard_normal(int(0.07 * SR)), 7000, 2, "high") * np.exp(-t1(0.07) * 75)
    C = {k: np.zeros(N + SR, np.float32) for k in ("basse", "pince", "hat", "kick", "clap", "lead", "nappe")}

    def pose(c, x, t, g=1.0):
        a = int(t * SR)
        C[c][a:a + len(x)] += (x * g).astype(np.float32)[: len(C[c]) - a]
    noire = 60 / BPM
    for m, ac in enumerate(ACCORDS):
        o = m * MES
        for b in (0, 1.5, 2.5) if m % 2 == 0 else (0, 1.5, 2.75, 3.5):
            pose("kick", kick, o + b * noire)
        for b in (1, 3):
            pose("clap", clap, o + b * noire)
        for k in range(16):
            pose("hat", hat, o + k * noire / 4, (0.9 if k % 4 == 2 else 0.35 + 0.15 * (k % 2)) if k not in (3, 11) else 0.1)
        for b, d in ((0, 1.3), (1.5, 0.8), (2.5, 1.2)):
            n = int(d * noire * SR)
            pose("basse", _f(_scie(_hz(ac[0] - 12), n, 2), 240, 2, "low") * np.minimum(1, np.arange(n) / 300) * np.exp(-np.arange(n) / SR * 1.6), o + b * noire, 1.0)
        for k, i in enumerate((1, 2, 3, 2, 1, 3, 2, 3)):
            n = int(0.42 * SR)
            pose("pince", _f(_scie(_hz(ac[i]), n), 1900, 2, "low") * np.exp(-np.arange(n) / SR * 9), o + k * noire / 2, 0.55)
        for k, i in ((0, 3), (1.5, 2), (3, 3)):
            n = int(0.9 * SR)
            pose("lead", np.sin(2 * np.pi * _hz(ac[i] + 12) * np.arange(n) / SR + 1.6 * np.sin(2 * np.pi * _hz(ac[i] + 12) * np.arange(n) / SR)) * np.exp(-np.arange(n) / SR * 4), o + k * noire, 0.32)
        n = int(MES * SR)
        pose("nappe", _f(sum(_scie(_hz(x), n) for x in ac[1:]), 700, 2, "low") * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.15 * SR)), o, 0.3)
    out = {}
    for k, x in C.items():                                     # la queue de la boucle revient au début : aucun trou
        x[:SR] += x[N:]
        out[k] = x[:N]
    return out


COUCHES = {"pose": {"nappe": .8, "pince": .5, "basse": .5}, "monte": {"nappe": .5, "pince": .8, "basse": .9, "hat": .28, "kick": .8},
           "plein": {"nappe": .4, "pince": .8, "basse": 1.0, "hat": .35, "kick": 1.0, "clap": .55, "lead": .6}}


def musique(total: float, debuts: list[float], path: Path, seed: int) -> Path:
    B, N = _boucles(seed), int(4 * MES * SR)
    mix = {k: sum(B[c] * g for c, g in v.items()) for k, v in COUCHES.items()}
    x = np.zeros(int((total + 1) * SR), np.float32)
    bornes = list(debuts) + [total]
    for i, (a, b) in enumerate(zip(bornes, bornes[1:])):       # chaque chapitre relance le morceau sur le temps
        ordre = ["plein", "monte", "plein", "pose", "monte", "plein"]
        ordre = ordre[i % 2:] + ordre[: i % 2]
        n0, n1, k = int(a * SR), int(b * SR), 0
        while n0 + k * N < n1:
            c = mix["plein" if k == 0 else ordre[k % len(ordre)]]
            s, e = n0 + k * N, min(n1, n0 + (k + 1) * N)
            x[s:e] += c[: e - s]
            k += 1
        coupe = max(n0, n1 - int(MES * 0.75 * SR))              # respiration avant le chapitre suivant
        x[coupe:n1] *= np.linspace(1, 0.05, n1 - coupe) ** 1.5
    x /= np.abs(x).max() + 1e-6
    x[-int(2 * SR):] *= np.linspace(1, 0, int(2 * SR))
    ecrire(path, np.tanh(x * 1.3) * 0.8)
    return path


def ecrire(path: Path, x: np.ndarray):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype(np.int16).tobytes())


def bruitages(plans: list[dict], duree: float, seed: int) -> np.ndarray:
    """Un son par événement visible : filé, coupe, impact de mot-choc, flèche, compteur."""
    rng, out = np.random.default_rng(seed), np.zeros(int((duree + 1.5) * SR), np.float32)

    def put(x, t, g):
        a = int(max(0, t) * SR)
        out[a:a + len(x)] += (np.asarray(x, np.float32) / (np.abs(x).max() + 1e-6) * g)[: max(0, len(out) - a)]
    T = lambda d: np.arange(int(d * SR)) / SR                    # noqa: E731

    def file_(d=0.34):
        t = T(d)
        n = rng.standard_normal(len(t))
        a, b = _f(n, [400, 1600]), _f(n, [1800, 7000])
        k = t / d
        return (a * (1 - k) + b * k) * np.sin(np.pi * k) ** 2.2
    impact = (lambda t: np.sin(2 * np.pi * (38 * t + 60 / 16 * (1 - np.exp(-16 * t)))) * np.exp(-4.2 * t) + 0.35 * _f(rng.standard_normal(len(t)), 900, 2, "low") * np.exp(-t * 22))(T(0.9))
    clic = (lambda t: _f(rng.standard_normal(len(t)), [1500, 6000]) * np.exp(-t * 90))(T(0.08))
    fleche = (lambda t: np.sin(2 * np.pi * (520 * t + 900 * t * t)) * np.exp(-t * 16) * np.minimum(1, t * 200))(T(0.22))
    for i, p in enumerate(plans):
        s = p["s"]
        if p["type"] == "chapitre":
            put(impact, s + 0.02, 0.9)
            put(file_(0.5), max(0, p["e"] - 0.35), 0.4)
            continue
        if i:
            put(file_(), s - 0.17, 0.34)
        for v in (p.get("vues") or [0])[1:]:
            put(clic, s + v, 0.2)
        if p.get("_tc") is not None:
            put(impact, s + p["_tc"], 0.75)
        elif p.get("titre"):
            put(impact, s + 0.05, 0.32)
        if p["type"] == "liste":
            for t in p.get("_ti") or []:
                put(impact, s + t, 0.55)
        if p.get("stats"):
            for k in range(9):
                put(clic, s + 0.1 + k * 0.075, 0.16)
        for j, f in enumerate((p.get("fleches") or [])[:3]):
            put(fleche, s + 0.1 + j * 0.25, 0.12)
    return out[: int(duree * SR)]
