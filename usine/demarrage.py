"""Démarrage d'un compte TikTok neuf : peu d'envois par outil tant que TikTok ne montre pas les vidéos.

Constat du 21/12/2026 : 6 vidéos publiques, 1 vue en tout, alors que les mêmes font 100 à 1000 vues sur YouTube.
Règle : `par_jour` envoi automatique par jour, jusqu'à ce qu'une vidéo atteigne `vues_ok` ou jusqu'à la date `fin`.
Les autres vidéos sortent normalement sur YouTube et Instagram.
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from .core import CFG, all_runs

RETENUE = "retenue TikTok"
TZ = ZoneInfo("Europe/Paris")


def _jour(r: dict) -> str:
    """Journée (Paris, de 5 h à 5 h) de mise en ligne : l'heure du créneau si elle existe, sinon la création."""
    t = dt.datetime.fromisoformat(r.get("heure") or r["created"])
    t = t if t.tzinfo is None else t.astimezone(TZ)
    return (t - dt.timedelta(hours=5)).date().isoformat()          # le créneau de minuit appartient à la veille


def decision(run_d: dict, runs: list[dict] | None = None, aujourdhui: dt.date | None = None) -> str:
    """'publier' | 'kit' (retenue, envoyée sur Telegram pour l'appli) | 'retenir' (retenue, sans message)."""
    c = (CFG.get("publication") or {}).get("tiktok_demarrage") or {}
    if not c.get("actif"):
        return "publier"
    if (aujourdhui or dt.datetime.now(TZ).date()) >= dt.date.fromisoformat(str(c["fin"])):
        return "publier"
    jour, envois, kits = _jour(run_d), 0, 0
    for r in all_runs() if runs is None else runs:
        v = (r.get("videos") or {}).get("tiktok") or {}
        if ((v.get("stats") or {}).get("vues") or 0) >= int(c["vues_ok"]):
            return "publier"
        if r.get("id") == run_d.get("id") or _jour(r) != jour:
            continue
        envois += bool(v.get("post_url") or v.get("post_id"))
        kits += bool(v.get("kit_appli"))
    if envois < int(c["par_jour"]):
        return "publier"
    return "kit" if c.get("kit_appli") and not kits else "retenir"
