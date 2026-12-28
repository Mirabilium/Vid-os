"""Démarrage d'un compte TikTok neuf : peu d'envois par outil tant que TikTok ne montre pas les vidéos.

Constat du 21/12/2026 : 6 vidéos publiques, 1 vue en tout, alors que les mêmes font 100 à 1000 vues sur YouTube.
Règle : `par_jour` envoi automatique par jour, jusqu'à ce qu'une vidéo atteigne `vues_ok` ou jusqu'à la date `fin`.
Les autres vidéos sortent normalement sur YouTube et Instagram.
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from .core import CFG, DATA, Run, all_runs, log, read_json, write_json

RETENUE = "retenue TikTok"
MAIN = DATA / "tiktok_main.json"        # {"reste": n} : les n prochaines vidéos TikTok sont postées à la main
TZ = ZoneInfo("Europe/Paris")


def _jour(r: dict) -> str:
    """Journée (Paris, de 5 h à 5 h) de mise en ligne : l'heure du créneau si elle existe, sinon la création."""
    t = dt.datetime.fromisoformat(r.get("heure") or r["created"])
    t = t if t.tzinfo is None else t.astimezone(TZ)
    return (t - dt.timedelta(hours=5)).date().isoformat()          # le créneau de minuit appartient à la veille


def decision(run_d: dict, runs: list[dict] | None = None, aujourdhui: dt.date | None = None) -> str:
    """'publier' | 'kit' (retenue, envoyée sur Telegram pour l'appli) | 'retenir' (retenue, sans message)."""
    if reste() > 0:
        return "kit"
    c = (CFG.get("publication") or {}).get("tiktok_demarrage") or {}
    if not c.get("actif"):
        return "publier"
    if (aujourdhui or dt.datetime.now(TZ).date()) >= dt.date.fromisoformat(str(c["fin"])):
        return "publier"
    # 1 ou 2 envois par jour seulement : on y met les formats que les gens regardent, pas les moins regardés (constat du 28/12/2026)
    bons = c.get("formats")
    if bons and not run_d.get("serie") and run_d.get("keyword") and run_d["keyword"] not in bons:
        return "retenir"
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


def reste() -> int:
    return int(read_json(MAIN, {}).get("reste", 0))


def une_de_moins():
    if reste() > 0:
        write_json(MAIN, {"reste": reste() - 1})


def a_la_main(n: int) -> str:
    """Les n prochaines vidéos TikTok ne partent pas par l'outil : elles arrivent sur Telegram (vidéo + texte).
    Un post TikTok déjà programmé compte dans les n : il est annulé chez Zernio, jamais les autres plateformes."""
    from . import later, notify
    from .publish import annuler
    write_json(MAIN, {"reste": max(0, n)})
    lignes, now = [], dt.datetime.now(dt.timezone.utc)
    prevues = []
    for r in all_runs():
        v = (r.get("videos") or {}).get("tiktok") or {}
        if v.get("statut") == "programmée" and v.get("post_id") and v.get("programmee_pour"):
            t = dt.datetime.fromisoformat(v["programmee_pour"])
            if t.tzinfo and t > now + dt.timedelta(seconds=75):          # Zernio : annulation au plus tard 1 min avant
                prevues.append((t, r, v))
    for t, r, v in sorted(prevues, key=lambda x: x[0]):
        if reste() <= 0:
            break
        titre = (v.get("meta") or {}).get("titre", r["id"])
        err = annuler(v["post_id"])
        if err:
            lignes.append(f"⚠️ « {titre} » : annulation TikTok impossible ({err})")
            continue
        v["statut"], v["kit_appli"], v["post_annule"] = RETENUE, True, v.pop("post_id")
        Run(r).save()
        une_de_moins()
        lignes.append(f"🛑 « {titre} » ({t.astimezone(TZ):%H:%M}) annulée sur TikTok seulement")
        try:
            f = later._find(v["path"])
            if not f:
                later._download(r)
                f = later._find(v["path"])
            if f:
                notify.kit("tiktok", {**v, "path": str(f)})
            else:
                lignes.append("   fichier vidéo introuvable")
        except Exception as e:
            log.exception("kit TikTok")
            lignes.append(f"   envoi de la vidéo raté : {e}")
    if reste():
        lignes.append(f"✋ Encore {reste()} vidéo(s) TikTok à venir pour toi : elles arriveront ici.")
    return "\n".join(["📱 TikTok à la main", *lignes])
