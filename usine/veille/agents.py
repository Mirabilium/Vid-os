"""Agents de mesure : que des chiffres publics de l'API officielle, aucune IA, aucune statistique devinée."""
from __future__ import annotations

import datetime as dt
import statistics as st
from collections import Counter

from ..core import log, read_json, write_json
from ..niche import AUTRES_SPORTS
from . import antennes, api, methodes, signaux
from .api import DOSSIER, Budget

NICHES, DURABLES, CONCU = DOSSIER / "niches.json", DOSSIER / "durables.json", DOSSIER / "concurrents.json"
JOURS, MIN_VUES = 10, 15_000
# chaîne -> (langue, recherches). Pour ajouter un éclaireur : une ligne de texte ici.
EQUIPES = {
    "pancake": ("en", ("what if you animated story", "what if your mom secretly", "what if everyone except you", "what if you pretended to be", "animated story you wake up")),
    "pompon": ("fr", ("et si tu histoire animée", "et si ta famille histoire animée", "et si tout le monde sauf toi", "imagine que tu te réveilles animation")),
    "mirabilium": ("en", ("football what if animated", "football story explained", "football legend story documentary", "football tactics masterclass explained")),
}
# Shorts à étudier : la recette sert à usine/ville.py (chaînes 3D) et à usine/foot.py (Mirabilium)
COURTS = {"mirabilium_shorts": ("en", ("what if you ronaldo messi", "football story animated", "soccer what would you do")), "pompon_shorts": ("fr", ("dans cette ville animation", "dans ma ville histoire animée", "et si tu animation courte")), "pancake_shorts": ("en", ("in this town animated", "the city where animated story", "what if you animated short"))}
# niches surveillées pour d'autres chaînes : 5 par jour, à tour de rôle
MARCHES = {
    "what if (histoire)": "what if you animated story", "survivre à": "how long would you survive", "chaque X expliqué": "every type explained in minutes", "avions et accidents": "plane crash explained animation", "horreur animée": "animated horror stories",
    "batailles animées": "battle animated history", "sièges et stratégie": "siege explained history", "pays en personnages": "every country animated", "simulation": "simulation experiment evolution", "comparaison de tailles": "size comparison 3d",
    "corps humain": "what happens to your body if", "récits bibliques": "bible story animated", "entreprises": "rise and fall of company documentary", "mystères vrais": "unsolved mystery explained", "escrocs et casses": "greatest heist story explained",
    "insectes et animaux": "ant colony documentary", "océan profond": "deep sea creatures explained", "comment ça marche": "how it works 3d animation", "géographie": "geography explained map", "histoire sombre": "dark history facts explained",
    "argent animé": "animated money explained", "prison et évasion": "prison escape story animated", "mythologie": "mythology explained animated", "nourriture": "history of food explained", "métiers et niveaux": "every level explained animation",
    # autres langues : « code langue | recherche ». On va là où il y a du public et peu de bonnes vidéos.
    "what if (français)": "fr|et si tu histoire animée", "what if (coréen)": "ko|만약에 애니메이션 이야기", "horreur (français)": "fr|histoires d'horreur animées", "foot (anglais)": "football story animated",
    "what if (espagnol)": "es|qué pasaría si historia animada", "what if (portugais)": "pt|e se você história animada", "what if (allemand)": "de|was wäre wenn du animiert", "what if (japonais)": "ja|もしも アニメ 解説", "what if (hindi)": "hi|अगर आप animated story hindi",
    "what if (indonésien)": "id|bagaimana jika kamu animasi", "what if (thaï)": "th|จะเกิดอะไรขึ้นถ้า อนิเมชั่น", "horreur (espagnol)": "es|historias de terror animadas", "horreur (portugais)": "pt|histórias de terror animadas", "histoire (allemand)": "de|geschichte animiert erklärt", "foot (espagnol)": "es|historia de fútbol animada", "foot (portugais)": "pt|história de futebol animada",
}


def _recherche(k: str) -> tuple[str, str]:
    q = MARCHES[k]
    return (q.split("|", 1)[1], q.split("|", 1)[0]) if q[2:3] == "|" else (q, "en")


def _tour(d: dict, noms, n: int) -> list[str]:
    """Les n moins récemment étudiées."""
    return sorted(noms, key=lambda x: d.get(x, {}).get("maj", ""))[:n]


# ------------------------------------------------------------------ agent 1 : tendances
def suivre(b: Budget) -> int:
    """Remesure les vidéos déjà repérées : 1 unité pour 50 vidéos, donc presque gratuit."""
    s = api.lire_suivi()
    lim = (api.maintenant() - dt.timedelta(days=21)).date().isoformat()
    ids = [k for k, x in s.items() if x["ne"] >= lim][:500]
    for v in api.videos(b, ids, abonnes=False):
        api.noter(s, {**v, "ab": s[v["id"]]["ab"]}, s[v["id"]]["eq"])
    api.ecrire_suivi(s)
    return len(ids)


def tendances(b: Budget) -> list[dict]:
    s, out = api.lire_suivi(), []
    for eq, (langue, qs) in {**EQUIPES, **COURTS}.items():
        ids = [i for q in qs for d in (("short",) if eq in COURTS else ("medium", "long")) for i in api.chercher(b, q, langue, duree=d, jours=JOURS)]
        ids += [a["id"] for a in antennes.explosions(eq)]            # vues par les sentinelles, parfois avant les recherches
        essai = antennes.recherche_du_jour(eq, qs)
        trouve = set(api.chercher(b, essai, langue, duree="short" if eq in COURTS else "medium", jours=JOURS)) - set(ids) - set(s) if essai else set()
        par, V = {}, api.videos(b, [*ids, *trouve], langue)
        if essai:
            antennes.noter_recherche(eq, essai, sum(v["id"] in trouve and v["vues"] >= MIN_VUES for v in V))
        for v in sorted(V, key=lambda v: -api.viralite(v)):
            if (eq in COURTS and v["duree"] > 180) or (eq.startswith("mirabilium") and AUTRES_SPORTS.search(v["titre"])):
                continue
            if v["vues"] >= MIN_VUES and len(par.setdefault(v["cid"], [])) < 3:      # une seule grosse chaîne ne fait pas une tendance
                par[v["cid"]].append(v)
        top = sorted((v for l in par.values() for v in l), key=lambda v: -api.viralite(v))[:26]
        try:
            signaux.depassement(b, top)
        except RuntimeError as e:                         # quota : la suite marche sans
            log.warning("dépassement : %s", e)
        note = methodes.VERSIONS[methodes.active()][1]
        if methodes.active() == "v2":
            top.sort(key=lambda v: -note(v))
        for v in top:
            api.noter(s, v, eq)
            out.append({**v, "score": round(note(v), 1) if methodes.active() == "v2" else api.viralite(v), "phase": api.phase(s[v["id"]]), "equipe": eq})
    api.ecrire_suivi(s)
    return out


# ------------------------------------------------------------------ agent 2 : ce qui dure
def durable(b: Budget, n: int = 3) -> list[dict]:
    """Vidéos de plus de 6 mois. « Durable » = elle gagne ENCORE des vues entre deux de nos mesures, pas seulement un gros total."""
    d = read_json(DURABLES, {"niches": {}, "videos": {}})
    auj = api.maintenant().date()
    for k in _tour(d["niches"], MARCHES, n):
        q, lg = _recherche(k)
        for v in api.videos(b, api.chercher(b, q, lg, duree="medium", jours=1100, avant=180, n=20), lg):
            d["videos"].setdefault(v["id"], {"niche": k, "titre": v["titre"], "ab": v["ab"], "age": round(v["heures"] / 24), "m": []})
        d["niches"][k] = {"maj": auj.isoformat()}
    d["videos"] = dict(list(d["videos"].items())[-500:])
    out = []
    for v in api.videos(b, list(d["videos"]), abonnes=False):
        x = d["videos"][v["id"]]
        x["m"] = [m for m in x["m"] if m[0] != auj.isoformat()][-6:] + [[auj.isoformat(), v["vues"]]]
        j = (auj - dt.date.fromisoformat(x["m"][0][0])).days
        if j >= 1:
            parjour, moyenne = (v["vues"] - x["m"][0][1]) / j, v["vues"] / max(v["heures"] / 24, 1)
            out.append({"id": v["id"], "niche": x["niche"], "titre": v["titre"], "age": round(v["heures"] / 24), "vues": v["vues"], "parjour": round(parjour), "tient": round(parjour / max(moyenne, 1), 2)})
    write_json(DURABLES, d)
    return sorted((x for x in out if x["parjour"] >= 300 and x["tient"] >= 0.25), key=lambda x: -x["parjour"])[:20]


# ------------------------------------------------------------------ agent 3 : concurrents
def concurrents(b: Budget, tend: list[dict], n: int = 10) -> list[dict]:
    """Petites chaînes qui dépassent leur taille : leurs 30 dernières vidéos, succès ET ratés."""
    d, choix = read_json(CONCU, {}), {}
    for v in sorted(tend, key=lambda v: -v["score"]):
        if 0 < v.get("ab", 0) < 100_000 and v["cid"] not in choix:
            choix[v["cid"]] = v["equipe"]
    lim = (api.maintenant() - dt.timedelta(days=5)).date().isoformat()
    cids = [c for c in choix if d.get(c, {}).get("maj", "") < lim][:n]
    out = []
    for c in api.chaines(b, cids):
        if not c["envois"]:
            continue
        ids = [x["contentDetails"]["videoId"] for x in b.get("playlistItems", part="contentDetails", playlistId=c["envois"], maxResults=30)]
        V = [v for v in api.videos(b, ids, abonnes=False) if v["heures"] >= 48 and v["duree"] > 180]
        if len(V) < 4:                                    # trop peu de films longs : on ne conclut rien
            continue
        med = st.median(v["vues"] for v in V)
        tri = sorted(V, key=lambda v: -v["vues"])
        jours = max((max(v["heures"] for v in V) - min(v["heures"] for v in V)) / 24, 1)
        r = {"nom": c["nom"], "equipe": choix[c["id"]], "ab": c["ab"], "nee": c["nee"], "n": len(V), "mediane": int(med), "par_semaine": round(7 * (len(V) - 1) / jours, 1), "minutes": round(st.median(v["duree"] for v in V) / 60, 1),
             "regulier": round(sum(v["vues"] > c["ab"] for v in V) / len(V), 2),                  # part des vidéos qui dépassent le nombre d'abonnés : succès répété ou coup de chance ?
             "gagnants": [{"titre": v["titre"], "vues": v["vues"], "x": round(v["vues"] / max(med, 1), 1)} for v in tri[:4]], "rates": [{"titre": v["titre"], "vues": v["vues"]} for v in tri[-3:]], "maj": api.maintenant().date().isoformat()}
        d[c["id"]] = r
        out.append(r)
    write_json(CONCU, dict(sorted(d.items(), key=lambda x: x[1]["maj"], reverse=True)[:120]))
    return sorted(out, key=lambda r: -r["mediane"] / (r["ab"] + 1000))


# ------------------------------------------------------------------ agents 4 et 6 : opportunités et note de niche
PRODUCTION = {"what if (histoire)": 9, "survivre à": 9, "chaque X expliqué": 9, "horreur animée": 7, "simulation": 8, "comparaison de tailles": 9, "métiers et niveaux": 9, "argent animé": 8, "avions et accidents": 6, "batailles animées": 5, "comment ça marche": 5}
ARGENT = {"argent animé": 9, "entreprises": 8, "batailles animées": 7, "sièges et stratégie": 7, "histoire sombre": 6, "horreur animée": 4, "what if (histoire)": 5}
# production et argent sont NOS estimations (sur 10), écrites comme telles dans le rapport : aucune API ne donne ces chiffres


def noter_niche(k: str, m: dict) -> dict:
    """100 points. m : med_top, petits_500k, med_pert, sous_1000, petits_100k, n_petits (vidéos de moins de 60 jours) ; durable (0 à 1 ou None)."""
    import math
    lg = lambda x, bas, haut: max(0.0, min(1.0, (math.log10(max(x, 1)) - bas) / (haut - bas)))
    ch = m.get("petits_100k", 0) / max(m.get("n_petits", 1), 1)
    p = {"demande": 20 * lg(m.get("med_top", 0), 3, 6), "durable": 15 * (0.4 if m.get("durable") is None else min(1, m["durable"])), "croissance": 15 * min(1, m.get("petits_500k", 0) / 12),
         "concurrence": 15 * (1 - m.get("sous_1000", 1)), "différence": 15 * min(1, ch / 0.45), "production": PRODUCTION.get(k, 6), "argent": ARGENT.get(k, 5)}
    p = {a: round(v, 1) for a, v in p.items()}
    raison = f"vidéos les plus vues : {m.get('med_top', 0):,} vues (médiane) ; {m.get('petits_500k', 0)} chaînes de moins de 100 000 abonnés à 500 000 vues ; {round(100 * ch)} % des petites chaînes passent 100 000 vues ; {round(100 * m.get('sous_1000', 1))} % des vidéos sous 1 000 vues".replace(",", " ")
    return {"niche": k, "note": round(sum(p.values())), "points": p, "raison": raison, "confiance": "faible" if m.get("n_petits", 0) < 15 else "moyenne" if m.get("durable") is None else "bonne"}


def opportunites(b: Budget, n: int = 5) -> list[dict]:
    d = read_json(NICHES, {})
    dur = Counter(x["niche"] for x in _durables_connus())
    mesures = Counter(x["niche"] for x in read_json(DURABLES, {"videos": {}})["videos"].values() if len(x["m"]) >= 2)
    for k in _tour(d, MARCHES, n):
        q, lg = _recherche(k)
        T = api.videos(b, api.chercher(b, q, lg, duree="medium", jours=60, avant=4, n=50), lg)
        R = api.videos(b, api.chercher(b, q, lg, duree="medium", jours=60, avant=4, ordre="relevance", n=50), lg)
        if len(T) < 5 or len(R) < 5:
            d[k] = {**d.get(k, {}), "maj": api.maintenant().date().isoformat()}
            continue
        petits = [v for v in R if v["ab"] < 50_000]
        m = {"med_top": int(st.median(v["vues"] for v in T)), "petits_500k": len({v["cid"] for v in T if v["vues"] >= 500_000 and v["ab"] < 100_000}), "med_pert": int(st.median(v["vues"] for v in R)), "sous_1000": round(sum(v["vues"] < 1000 for v in R) / len(R), 2),
             "petits_100k": sum(v["vues"] >= 100_000 for v in petits), "n_petits": len(petits), **signaux.mesurer_concurrence(T, R)}
        avant = d.get(k, {}).get("m", {})
        d[k] = {"m": m, "avant": avant.get("med_top"), "maj": api.maintenant().date().isoformat(), "ex": [{"titre": v["titre"], "vues": v["vues"], "ab": v["ab"]} for v in sorted(T, key=lambda v: -api.viralite(v))[:3]]}
    write_json(NICHES, d)
    out = []
    for k, x in d.items():
        if x.get("m"):
            r = noter_niche(k, {**x["m"], "durable": dur[k] / mesures[k] * 2 if mesures[k] >= 5 else None})
            a = x.get("avant")
            out.append({**r, "maj": x["maj"], "sens": "" if not a else "monte" if x["m"]["med_top"] > 1.3 * a else "baisse" if x["m"]["med_top"] < 0.7 * a else "stable", "ex": x.get("ex", []), "m": x["m"], "med_top": x["m"]["med_top"], "saturation": signaux.saturation(x["m"])})
            out[-1]["contre"] = signaux.contredire(out[-1])
            out[-1]["nette"] = out[-1]["note"] - 5 * len(out[-1]["contre"])
    return sorted(out, key=lambda r: (-r["nette"], -r["note"]))


def _durables_connus() -> list[dict]:
    out = []
    for x in read_json(DURABLES, {"videos": {}})["videos"].values():
        if len(x["m"]) >= 2:
            j = max((dt.date.fromisoformat(x["m"][-1][0]) - dt.date.fromisoformat(x["m"][0][0])).days, 1)
            if (x["m"][-1][1] - x["m"][0][1]) / j >= 300:
                out.append(x)
    return out


# ------------------------------------------------------------------ contrôle : nos scores disaient-ils vrai ?
def controler() -> dict:
    """Le score du premier jour annonçait-il les vues gagnées ensuite ? Corrélation de rang, à partir de 30 vidéos suivies 5 jours ou plus."""
    X = []
    for x in api.lire_suivi().values():
        a, z = x["m"][0], x["m"][-1]
        j = (dt.date.fromisoformat(z[0]) - dt.date.fromisoformat(a[0])).days
        if j >= 5 and "score0" in x:
            X.append((x["score0"], (z[1] - a[1]) / j))
    if len(X) < 30:
        return {"n": len(X)}
    rang = lambda L: {i: r for r, i in enumerate(sorted(range(len(L)), key=L.__getitem__))}
    a, c, n = rang([x[0] for x in X]), rang([x[1] for x in X]), len(X)
    return {"n": n, "rho": round(1 - 6 * sum((a[i] - c[i]) ** 2 for i in range(n)) / (n * (n * n - 1)), 2)}
