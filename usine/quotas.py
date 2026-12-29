"""Partage de l'IA gratuite entre les chaînes. Mirabilium passe d'abord : ses Shorts sortent tous les jours.

Textes : les autres chaînes et la veille ont un plafond d'appels par jour ; Mirabilium garde tout le reste.
Voix : 10 enregistrements par jour (un film = 5). La chaîne la moins servie depuis 7 jours passe avant les autres."""
from __future__ import annotations

import datetime as dt
from contextlib import contextmanager
from zoneinfo import ZoneInfo

from .core import CFG, DATA, ROOT, read_json, write_json

FILE = DATA / "quotas.json"                              # {"jour": ..., "appels": {chaine: n}, "voix": [[jour, chaine, n]]}
PLAFONDS = {"autre": 15, **(CFG.get("quotas_gemini") or {})}      # appels de texte par jour et par chaîne ; Mirabilium n'a pas de plafond ici
_pour = ["mirabilium"]


class Plafond(RuntimeError):
    pass


def jour() -> str:
    """Remise à zéro de Google : minuit en Californie, 9 h à Paris."""
    return dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()


@contextmanager
def chaine(nom: str):
    """Tout appel fait dans ce bloc est compté pour cette chaîne."""
    _pour.append(nom)
    try:
        yield
    finally:
        _pour.pop()


def compter() -> None:
    d, c = read_json(FILE, {}), _pour[-1]
    A = d.get("appels", {}) if d.get("jour") == jour() else {}
    if c != "mirabilium" and A.get(c, 0) >= PLAFONDS.get(c, PLAFONDS["autre"]):
        raise Plafond(f"part de Gemini du jour utilisée pour « {c} » ({A[c]} appels)")
    write_json(FILE, {**d, "jour": jour(), "appels": {**A, c: A.get(c, 0) + 1}})


def noter_voix(nom: str, n: int) -> None:
    if n > 0:
        d = read_json(FILE, {})
        lim = (dt.date.fromisoformat(jour()) - dt.timedelta(days=7)).isoformat()
        write_json(FILE, {**d, "voix": [v for v in d.get("voix", []) if v[0] >= lim] + [[jour(), chaine_du_film(nom), n]]})


def chaine_du_film(nom: str) -> str:
    return read_json(ROOT / "films3d" / nom / "film.json", {}).get("chaine") or read_json(ROOT / "voix" / f"{nom}.json", {}).get("chaine") or "mirabilium"


def ordre_voix(noms: list[str]) -> list[str]:
    """La chaîne qui a eu le moins de voix ces 7 jours d'abord ; à égalité, l'ordre des demandes."""
    lim = (dt.date.fromisoformat(jour()) - dt.timedelta(days=7)).isoformat()
    pris: dict = {}
    for j, c, n in read_json(FILE, {}).get("voix", []):
        if j >= lim:
            pris[c] = pris.get(c, 0) + n
    court = lambda x: "short" not in (read_json(ROOT / "films3d" / x / "film.json", {}).get("format"), read_json(ROOT / "voix" / f"{x}.json", {}).get("format"))        # un Short = 1 seul enregistrement : il passe devant
    return sorted(noms, key=lambda x: (court(x), pris.get(chaine_du_film(x), 0)))
