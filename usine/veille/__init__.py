"""Studio de veille YouTube : des agents qui se passent le relais une fois par jour. Mode d'emploi : docs/VEILLE.md.

mesures (API, sans IA) : tendances et dépassement -> antennes (sentinelles, éclaireurs, ailleurs, curiosité) -> percer (gagnantes et ratées d'une même chaîne) -> durable -> concurrents -> opportunités et saturation -> contradicteur -> signaux faibles
création (Gemini)      : demandes du public -> analyste -> stratège -> juge -> chasseur de clones (API) ; miniatures
mémoire (sans IA)      : prédictions -> vérification -> autopsies -> comparaison des méthodes -> rapport et tableau de bord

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
    from . import agents, antennes, api, creation, formules, memoire, methodes, moules, percer, rapport, signaux, tableau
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
    d["sentinelles"] = etape("sentinelles", lambda: antennes.recruter(d["tendances"]), 0)
    d["explosions"] = antennes.explosions()
    d["ailleurs"] = etape("ailleurs", lambda: antennes.ailleurs(b), [])
    d["curiosite"] = etape("curiosité", antennes.curiosite, {})
    d["durable"] = etape("durable", lambda: agents.durable(b), [])
    d["concurrents"] = etape("concurrents", lambda: agents.concurrents(b, d["tendances"]), [])
    d["niches"] = etape("opportunités", lambda: agents.opportunites(b), [])
    d["percer"] = etape("percer ou rater", lambda: percer.mesurer(b), 0)
    d["moules"] = etape("moules", lambda: moules.relever(d["explosions"], _prevenir), {})
    from .. import labo
    etape("nos vues", lambda: labo.mesurer(b), 0)
    etape("labo", lambda: labo.juger(_prevenir), [])
    d["chaines"] = {}
    from ..quotas import chaine
    with chaine("veille"):                                # avant la création : les idées du jour profitent de la recette
        d["regardees"] = etape("formules", lambda: formules.regarder(d["tendances"], {**agents.EQUIPES, **agents.COURTS}), 0)
        d["demandes"] = etape("demandes du public", lambda: antennes.demandes(b, d["tendances"], [*agents.EQUIPES, *agents.COURTS]), {})
    d["recherches"] = antennes.recherches()
    for c in agents.EQUIPES:
        with chaine("veille"):                            # la veille a sa part, elle ne mange pas celle des vidéos
            d["chaines"][c] = etape(f"création {c}", lambda: creation.pour(c, b, d), {"mecaniques": [], "idees": [], "ecartees": 0})
    s = api.lire_suivi()
    with chaine("veille"):
        d["relu"] = etape("relecture d'un film", formules.controler_film, None)
        d["miniatures"] = etape("miniatures", lambda: signaux.miniatures(d["tendances"]), [])
    d["recettes"] = {c: etape(f"recette {c}", lambda: formules.recette(c), {"gagnantes": 0, "ratees": 0, "sure": [], "piste": [], "mecanismes": [], "accroches": [], "nombres": {}}) for c in {**agents.EQUIPES, **agents.COURTS}}
    d["faibles"] = etape("signaux faibles", lambda: signaux.faibles(s, [q for _, qs in agents.EQUIPES.values() for q in qs]), [])
    d["titres"] = etape("titres", lambda: signaux.titres(list(s.values())), [])
    d["mecanismes"] = etape("mécaniques", lambda: signaux.mecanismes(d["chaines"]), [])
    d["rapides"] = etape("accélérations", signaux.accelerations, [])
    d["calendrier"] = signaux.calendrier()
    jour = memoire.jour()                                 # d'abord juger les anciennes prédictions, ensuite en écrire de nouvelles
    etape("vérification", lambda: memoire.verifier({k: x["m"][-1][1] for k, x in s.items() if x["m"][-1][0] == jour}, d["niches"]), 0)
    etape("prédictions", lambda: memoire.predire(d["tendances"], d["niches"]), 0)
    d["bilan"], d["autopsies"] = etape("bilan", memoire.bilan, []), etape("autopsies", memoire.autopsies, [])
    d["essais"], d["calibrage"] = etape("essais", memoire.comparaisons, []), etape("calibrage", memoire.calibrage, {})
    d["methodes"] = etape("méthodes", lambda: methodes.comparer(s), {"n": 0, "faut": 80, "active": "v1"})
    d["precision"] = etape("contrôle", agents.controler, {})
    d["unites"], d["pannes"] = b.pris, pannes
    etape("journal", lambda: _journal(memoire, d), 0)
    msg = rapport.ecrire(d)
    etape("tableau", lambda: tableau.ecrire(d), None)
    return msg


def _prevenir(t: str) -> None:
    from .. import notify
    notify.send(t)


def _journal(memoire, d: dict) -> int:
    src = "API YouTube"
    n = memoire.noter("observation", [{"cle": f"yt:{v['id']}", "sujet": v["titre"], "mesure": "vues", "valeur": v["vues"], "x": v.get("x"), "ab": v["ab"], "score": v["score"], "source": src, "confiance": "mesuré"} for v in sorted(d["tendances"], key=lambda v: -v["score"])[:25]]
                      + [{"cle": f"niche:{x['niche']}", "sujet": x["niche"], "mesure": "note nette", "valeur": x["nette"], "note": x["note"], "saturation": x["saturation"], "contre": x["contre"], "source": src, "confiance": x["confiance"]} for x in d["niches"] if x["maj"] == d["jour"]]
                      + [{"cle": f"signal:{x['signal']}", "sujet": x["signal"], "mesure": "chaînes", "valeur": x["chaines"], "source": src, "confiance": "faible"} for x in d["faibles"] if x["etat"] == "émergent"])
    n += memoire.noter("decision", [{"cle": f"idee:{c}:{i['titre']}", "sujet": i["titre"], "categorie": c, "mesure": "note du juge", "valeur": i["note"], "source": "Gemini (avis, pas une mesure)", "confiance": "faible"} for c, x in d["chaines"].items() for i in x["idees"]])
    if d["methodes"].get("notes"):
        n += memoire.noter("methode", [{"cle": "methodes", "source": "nos relevés", "confiance": "mesuré", **d["methodes"]}])
    return n + memoire.noter("erreur", [{"cle": k, "sujet": v, "source": "programme", "confiance": "mesuré"} for k, v in d["pannes"].items()])
