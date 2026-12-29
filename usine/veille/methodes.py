"""Plusieurs façons de noter une vidéo, comparées sur le passé. Le programme PROPOSE un changement, il ne se change jamais tout seul.

Adopter une méthode : écrire son nom dans data/veille/methode.json ({"active": "v2"})."""
from __future__ import annotations

import datetime as dt
import math

from ..core import read_json
from . import api

VERSIONS = {
    "v1": ("vitesse, taille de la chaîne, réactions", lambda f: api.viralite(f)),
    "v2": ("v1 + dépassement des vues habituelles de la chaîne", lambda f: 0.7 * api.viralite(f) + 30 * max(0.0, min(1.0, math.log2(max(f.get("x") or 1, .01)) / 4))),
    "v3": ("vitesse seule", lambda f: f["vues"] / max(f["heures"] / 24, .5)),
    "v4": ("dépassement seul", lambda f: f.get("x") or 0),
}
MINI = 40


def active() -> str:
    a = read_json(api.DOSSIER / "methode.json", {}).get("active", "v1")
    return a if a in VERSIONS else "v1"


def rho(a: list[float], b: list[float]) -> float:
    def rang(L):
        o, r, i = sorted(range(len(L)), key=L.__getitem__), [0.0] * len(L), 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and L[o[j + 1]] == L[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2                      # ex aequo : même rang
            i = j + 1
        return r
    x, y = rang(a), rang(b)
    m = (len(a) - 1) / 2
    d = math.sqrt(sum((i - m) ** 2 for i in x) * sum((j - m) ** 2 for j in y))
    return sum((i - m) * (j - m) for i, j in zip(x, y)) / d if d else 0.0


def cas(suivi: dict) -> list[tuple]:
    """(jour, ce qu'on savait le premier jour, vues gagnées ensuite rapportées au départ). Rien d'autre que le premier relevé n'entre dans la note : pas de fuite du futur."""
    out = []
    for x in suivi.values():
        if not x.get("f0"):
            continue
        a = x["m"][0]
        L = [m for m in x["m"] if 5 <= (dt.date.fromisoformat(m[0]) - dt.date.fromisoformat(a[0])).days <= 10]
        if L:
            out.append((a[0], x["f0"], (L[0][1] - a[1]) / (dt.date.fromisoformat(L[0][0]) - dt.date.fromisoformat(a[0])).days))
    return sorted(out, key=lambda c: c[0])


def comparer(suivi: dict) -> dict:
    """On choisit sur la moitié ancienne, on confirme sur la moitié récente."""
    C, act = cas(suivi), active()
    if len(C) < 2 * MINI:
        return {"n": len(C), "faut": 2 * MINI, "active": act}
    k = len(C) // 2
    while k < len(C) and C[k][0] == C[k - 1][0]:          # un même jour ne tombe jamais des deux côtés
        k += 1
    A, B = C[:k], C[k:]
    if len(B) < MINI // 2:
        return {"n": len(C), "faut": 2 * MINI, "active": act}
    R = {v: [round(rho([f(c[1]) for c in P], [c[2] for c in P]), 2) for P in (A, B)] for v, (_, f) in VERSIONS.items()}
    m = max(R, key=lambda v: R[v][0])
    mieux = m != act and all(R[m][i] >= R[act][i] + .05 for i in (0, 1))
    return {"n": len(C), "active": act, "notes": R, "propose": m if mieux else None}
