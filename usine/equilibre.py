"""Alterner « ce qui marche » et « ce qui est solide pour la monétisation » (demande du propriétaire, 28/12/2026).

YouTube refuse l'argent aux chaînes dont les vidéos semblent sorties d'un même modèle (aide 1311392, « generic or repetitive content »).
vues   : idées absurdes, duels, « tu fais quoi ? » : elles font venir du monde.
solide : vraie histoire ou récit propre à chaque épisode, faits et sources gardés : c'est ce qu'un examinateur doit trouver.
pause  : formats d'IA au même moule et à la même morale (le bosseur contre le frimeur), aussi les moins vus : plus jamais tirés au sort.
Tout se règle dans config.yaml, foot.equilibre."""
from __future__ import annotations

import datetime as dt

from .core import CFG, all_runs


def _r() -> dict:
    return (CFG.get("foot") or {}).get("equilibre") or {}


def role(run: dict) -> str:
    return role_de(run.get("serie") or run.get("keyword") or "")


def role_de(nom: str) -> str:
    return next((k for k in ("vues", "solide", "pause") if nom in (_r().get(k) or [])), "")


def _envoyees(avant: str | None = None) -> list[dict]:
    """Vidéos foot automatiques, dans l'ordre de mise en ligne (une vidéo peut être fabriquée des heures avant)."""
    L = [r for r in all_runs() if r.get("foot") and r.get("heure") and r.get("status") not in ("failed", "stock") and not r.get("test")]
    return sorted((r for r in L if not avant or r["heure"] < avant), key=lambda r: r["heure"])


def attendu(heure: str | None = None) -> str:
    """Le rôle de la vidéo de cette heure (foot.equilibre.heures) ; heure inconnue : l'inverse de la précédente. Vide = pas de contrainte."""
    if not _r():
        return ""
    if heure:
        hm = dt.datetime.fromisoformat(heure).strftime("%H:%M")
        if x := (_r().get("heures") or {}).get(hm):
            return x
    for r in reversed(_envoyees(heure)[-4:]):
        if x := role(r):
            return "vues" if x == "solide" else "solide"        # après un format en pause, on repart sur du solide
    return "solide"


def formats(cands: list[str], heure: str | None = None) -> list[str]:
    """Formats possibles pour ce créneau : jamais ceux en pause, et ceux du bon rôle s'il y en a."""
    libres = [k for k in cands if role_de(k) != "pause"] or cands
    return [k for k in libres if role_de(k) == attendu(heure)] or libres


def bilan(n: int = 10) -> str:
    L = [role(r) for r in _envoyees()[-n:]]
    if len(L) < n:
        return ""
    s, v, p = L.count("solide"), L.count("vues"), L.count("pause")
    return f"Équilibre des {n} dernières : {s} solides, {v} pour les vues" + (f", {p} à risque" if p else "") + (" ⚠️ pas assez de solide pour la monétisation" if s < 0.4 * n else " ✅")
