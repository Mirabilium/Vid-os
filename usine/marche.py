"""Étude de marché hors football (deuxième chaîne) : demande contre offre, niche par niche. API YouTube officielle seulement.

Lancement : data/marche.json = {"statut": "a_lancer"} ; le veilleur démarre MARCHE, le résultat revient dans data/marche_resultat.json.
Deux relevés par niche sur 60 jours, vidéos de 4 à 20 min : les plus vues (la demande) et les plus pertinentes, réussies ou non (l'offre, donc la vraie chance)."""
from __future__ import annotations

import datetime as dt
import re
import statistics as st

from . import niche
from .core import DATA, log, read_json, write_json

DEMANDE, RESULTAT = DATA / "marche.json", DATA / "marche_resultat.json"
NICHES = {
    "what if you (histoire)": "what if you animated story", "survivre à": "how long would you survive", "ta vie à une époque": "your life as a medieval peasant", "histoire pour dormir": "boring history for sleep",
    "argent animé": "animated money explained rich poor", "entreprises": "rise and fall of company documentary", "psychologie": "psychology explained animation", "philosophie": "philosophy animated stickman",
    "animaux préhistoriques": "prehistoric animals explained", "océan profond": "deep sea creatures explained", "espace et si": "what if earth space animation", "comment ça marche 3D": "how it works 3d animation",
    "géographie et cartes": "geography explained map", "histoire militaire": "battle animated history", "mystères vrais": "unsolved mystery explained", "survie vraie": "true survival story lost at sea",
    "corps humain": "what happens to your body if", "mythologie": "mythology explained animated", "récits bibliques": "bible story animated", "futur et IA": "future of ai what happens next",
    "chaque X expliqué": "every type explained in minutes", "escrocs et casses": "greatest heist story explained", "énigmes": "riddles only smart people", "histoire sombre": "dark history facts explained",
    "avions et accidents": "plane crash explained animation", "nourriture": "history of food explained", "comparaison de tailles": "size comparison 3d", "dictateurs et rois": "worst king in history explained",
    "simulation": "simulation experiment evolution", "horreur animée": "animated horror stories", "prison et évasion": "prison escape story animated", "métiers et niveaux": "every level of wealth explained",
}
ANGLAIS = re.compile(r"\b(the|you|your|what|how|why|of|if|in|to|was|every|a|is|this|life|story)\b", re.I)


def a_lancer() -> bool:
    d = read_json(DEMANDE, {})
    if d.get("statut") != "a_lancer":
        return False
    write_json(DEMANDE, {**d, "statut": "lance"})
    return True


def _videos(ids: list[str], voulue: str = "en") -> list[dict]:
    out = []
    for i in range(0, len(ids), 50):
        for v in niche._get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])):
            s, langue = v["snippet"], v["snippet"].get("defaultAudioLanguage", "")
            if (langue and not langue.startswith(voulue)) or voulue == "en" and not s["title"].isascii() and not ANGLAIS.search(s["title"]) or s.get("liveBroadcastContent") != "none":
                continue
            out.append({"id": v["id"], "titre": s["title"][:120], "cid": s["channelId"], "chaine": s["channelTitle"], "vues": int(v["statistics"].get("viewCount", 0)), "comm": int(v["statistics"].get("commentCount", 0)),
                        "duree": niche.duree(v["contentDetails"].get("duration", "")), "date": s["publishedAt"][:10]})
    return out


def etudier() -> str:
    d = read_json(DEMANDE, {})
    niches = d.get("niches") or NICHES
    now = dt.datetime.now(dt.timezone.utc)
    a, b = (now - dt.timedelta(days=int(d.get("jours", 60)))).strftime("%Y-%m-%dT00:00:00Z"), (now - dt.timedelta(days=5)).strftime("%Y-%m-%dT00:00:00Z")
    brut, arret = {n: {} for n in niches}, ""
    for ordre in ("viewCount", "relevance"):
        for n, q in niches.items():
            if arret:
                break
            try:
                brut[n][ordre] = [x["id"]["videoId"] for x in niche._get("search", part="snippet", q=q, type="video", order=ordre, publishedAfter=a, publishedBefore=b, videoDuration=d.get("taille", "medium"),
                                                                         relevanceLanguage=d.get("langue", "en"), maxResults=50) if x.get("id", {}).get("videoId")]
            except Exception as e:                          # quota du jour épuisé : on garde ce qu'on a
                arret = str(e) if isinstance(e, RuntimeError) else type(e).__name__      # une erreur réseau peut contenir l'adresse, donc la clé
                log.warning("marché : %s", arret)
    V = {v["id"]: v for v in _videos(list(dict.fromkeys(i for o in brut.values() for L in o.values() for i in L)), d.get("langue", "en"))}
    C, ids = {}, list(dict.fromkeys(v["cid"] for v in V.values()))
    for i in range(0, len(ids), 50):
        for c in niche._get("channels", part="snippet,statistics", id=",".join(ids[i:i + 50]), maxResults=50):
            C[c["id"]] = {"abonnes": int(c["statistics"].get("subscriberCount", 0)), "videos": int(c["statistics"].get("videoCount", 0)), "vues": int(c["statistics"].get("viewCount", 0)), "creee": c["snippet"]["publishedAt"][:10]}
    out = {}
    for n, o in brut.items():
        T, R = ([V[i] | {"c": C.get(V[i]["cid"], {})} for i in o.get(k, []) if i in V] for k in ("viewCount", "relevance"))
        petits = [v for v in R if v["c"].get("abonnes", 10 ** 9) < 50_000]
        r = {"q": niches[n], "n_top": len(T), "n_pert": len(R)}
        if T:
            r.update(med_top=int(st.median(v["vues"] for v in T)), million=sum(v["vues"] >= 1_000_000 for v in T), petits_500k=len({v["cid"] for v in T if v["vues"] >= 500_000 and v["c"].get("abonnes", 10 ** 9) < 100_000}))
        if R:
            r.update(med_pert=int(st.median(v["vues"] for v in R)), sous_1000=round(sum(v["vues"] < 1000 for v in R) / len(R), 2), n_petits=len(petits), petits_100k=sum(v["vues"] >= 100_000 for v in petits))
        r["gagnants"] = sorted({v["id"]: v for v in T + R if v["c"].get("abonnes", 10 ** 9) < 250_000 and v["vues"] >= 100_000}.values(), key=lambda v: -v["vues"] / (v["c"]["abonnes"] + 5000))[:14]
        r["plus_vues"] = T[:6]
        out[n] = r
    write_json(DATA / f"marche_resultat{d.get('suffixe', '')}.json", {"maj": now.isoformat(timespec="minutes"), "arret": arret, "niches": out})
    write_json(DEMANDE, {**d, "statut": "fini"})
    return arret or "ok"
