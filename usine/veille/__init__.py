"""Studio de veille YouTube : des agents qui se passent le relais une fois par jour. Mode d'emploi : docs/VEILLE.md.

mesures (API, sans IA) : tendances -> durable -> concurrents -> opportunites -> validateur
création (Gemini)      : analyste -> stratege -> juge -> chasseur de clones (API) -> rapport

Aucun agent ne publie, ne télécharge une vidéo, ni ne garde le texte de quelqu'un d'autre."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from ..core import log, read_json, write_json
from .api import DOSSIER, Budget

ETAT = DOSSIER / "etat.json"
HEURE = 10                                               # à Paris : les quotas gratuits (YouTube et Gemini) repartent à 9 h


def besoin() -> bool:
    now = dt.datetime.now(ZoneInfo("Europe/Paris"))
    return now.hour >= HEURE and read_json(ETAT, {}).get("lance") != now.date().isoformat()


def noter_lancement() -> None:
    write_json(ETAT, {**read_json(ETAT, {}), "lance": dt.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()})


def tourner() -> str:
    """Un agent qui rate est noté dans le rapport et n'arrête pas les autres."""
    from . import agents, creation, rapport
    b, d, pannes = Budget(), {"jour": dt.date.today().isoformat()}, {}

    def etape(nom, f, vide):
        try:
            return f()
        except Exception as e:                            # jamais l'adresse d'une requête : elle contient la clé
            pannes[nom] = str(e)[:160] if type(e) in (RuntimeError, ValueError) else e.__class__.__name__
            log.warning("veille %s : %s", nom, pannes[nom])
            return vide

    d["suivi"] = etape("suivi", lambda: agents.suivre(b), 0)
    d["tendances"] = etape("tendances", lambda: agents.tendances(b), [])
    d["durable"] = etape("durable", lambda: agents.durable(b), [])
    d["concurrents"] = etape("concurrents", lambda: agents.concurrents(b, d["tendances"]), [])
    d["niches"] = etape("opportunités", lambda: agents.opportunites(b), [])
    d["chaines"] = {}
    from ..quotas import chaine
    for c in agents.EQUIPES:
        with chaine("veille"):                            # la veille a sa part, elle ne mange pas celle des vidéos
            d["chaines"][c] = etape(f"création {c}", lambda: creation.pour(c, b, d), {"mecaniques": [], "idees": [], "ecartees": 0})
    d["precision"] = etape("contrôle", agents.controler, {})
    d["unites"], d["pannes"] = b.pris, pannes
    return rapport.ecrire(d)
