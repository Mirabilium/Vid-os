"""Accès à l'API YouTube officielle, avec un plafond d'unités, et mémoire des mesures."""
from __future__ import annotations

import datetime as dt
import math
import re
import unicodedata

from .. import niche
from ..core import DATA, read_json, write_json

DOSSIER = DATA / "veille"
SUIVI = DOSSIER / "suivi.json"                           # {id: {"m": [[jour, vues]…], titre, cid, ab, né, équipe}} : la vraie croissance, mesurée par nous
PLAFOND = 6500                                           # sur 10 000 par jour ; le reste sert aux statistiques de nos vidéos
COUT = {"search": 100}


class Budget:
    def __init__(self, plafond: int = PLAFOND):
        self.pris, self.plafond = 0, plafond

    def get(self, route: str, **p) -> list[dict]:
        c = COUT.get(route, 1)
        if self.pris + c > self.plafond:
            raise RuntimeError("plafond d'unités YouTube du jour atteint")
        self.pris += c
        return niche._get(route, **p)


def maintenant() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def date(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def chercher(b: Budget, q: str, langue: str, *, duree: str = "any", jours: int | None = 10, avant: int | None = None, ordre: str = "viewCount", n: int = 25) -> list[str]:
    p = {}
    if jours:
        p["publishedAfter"] = (maintenant() - dt.timedelta(days=jours)).strftime("%Y-%m-%dT%H:00:00Z")
    if avant:
        p["publishedBefore"] = (maintenant() - dt.timedelta(days=avant)).strftime("%Y-%m-%dT%H:00:00Z")
    return [x["id"]["videoId"] for x in b.get("search", part="snippet", q=q, type="video", order=ordre, videoDuration=duree, relevanceLanguage=langue, maxResults=n, **p) if x.get("id", {}).get("videoId")]


def _fiche(v: dict) -> dict:
    s, st = v["snippet"], v.get("statistics", {})
    return {"id": v["id"], "titre": s["title"][:120], "cid": s["channelId"], "chaine": s.get("channelTitle", "")[:60], "vues": int(st.get("viewCount", 0)), "aimes": int(st.get("likeCount", 0)), "comm": int(st.get("commentCount", 0)),
            "heures": round((maintenant() - date(s["publishedAt"])).total_seconds() / 3600, 1), "duree": niche.duree(v.get("contentDetails", {}).get("duration", ""))}


def garder(v: dict, langue: str | None) -> bool:
    audio = v["snippet"].get("defaultAudioLanguage", "")
    return v["snippet"].get("liveBroadcastContent", "none") == "none" and not (langue and audio and not audio.startswith(langue)) and not v.get("status", {}).get("madeForKids")


def videos(b: Budget, ids: list[str], langue: str | None = None, abonnes: bool = True) -> list[dict]:
    ids, V = list(dict.fromkeys(ids)), []
    for i in range(0, len(ids), 50):
        V += [_fiche(v) for v in b.get("videos", part="snippet,statistics,contentDetails,status", id=",".join(ids[i:i + 50])) if garder(v, langue)]
    if abonnes:
        A = {c["id"]: c for c in chaines(b, [v["cid"] for v in V])}
        for v in V:
            v["ab"], v["nee"] = A.get(v["cid"], {}).get("ab", 0), A.get(v["cid"], {}).get("nee", "")
    return V


def chaines(b: Budget, cids: list[str]) -> list[dict]:
    cids, out = list(dict.fromkeys(cids)), []
    for i in range(0, len(cids), 50):
        for c in b.get("channels", part="snippet,statistics,contentDetails", id=",".join(cids[i:i + 50]), maxResults=50):
            s = c["statistics"]
            out.append({"id": c["id"], "nom": c.get("snippet", {}).get("title", "")[:60], "ab": 0 if s.get("hiddenSubscriberCount") else int(s.get("subscriberCount", 0)), "videos": int(s.get("videoCount", 0)), "vues": int(s.get("viewCount", 0)),
                        "nee": c.get("snippet", {}).get("publishedAt", "")[:10], "envois": c.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", "")})
    return out


# ------------------------------------------------------------------ calculs communs
def viralite(v: dict) -> float:
    """0 à 100. Vitesse (50) + vues rapportées à la taille de la chaîne (35) + réactions du public (15).
    100 000 vues chez 5 000 abonnés dépassent donc largement 100 000 vues chez 5 millions."""
    parjour = v["vues"] / max(v["heures"] / 24, 0.5)
    vitesse = min(50, 10 * math.log10(parjour + 1) - 10) if parjour > 10 else 0            # 1 M par jour = 50
    taille = max(0, min(35, 17.5 + 11 * math.log10((v["vues"] + 1) / (v.get("ab", 0) + 1000))))      # vues = abonnés -> 17,5
    react = min(15, 250 * (v.get("aimes", 0) + 3 * v.get("comm", 0)) / max(v["vues"], 1))
    return round(vitesse + taille + react, 1)


VIDES = set("the a an of to in on for and or is was were your you if what la le les un une des de du et si tu ton ta tes que qui est etait s how why had have every with from by at it its this that dans sur pour avec par au aux ce ces".split())


def mots(t: str) -> set[str]:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return {re.sub(r"(ing|ed|es|s)$", "", m) for m in re.findall(r"[a-z0-9]+", t)} - VIDES - {""}


def proche(a: str, b: str) -> float:
    x, y = mots(a), mots(b)
    return len(x & y) / len(x | y) if x and y else 0.0


# ------------------------------------------------------------------ mémoire
def lire_suivi() -> dict:
    return read_json(SUIVI, {})


def ecrire_suivi(s: dict) -> None:
    """45 jours, 900 vidéos au plus : le dépôt reste léger."""
    lim = (maintenant() - dt.timedelta(days=45)).date().isoformat()
    s = dict(sorted(((k, v) for k, v in s.items() if v["m"][-1][0] >= lim), key=lambda x: (x[1]["m"][-1][0], x[1]["m"][-1][1]), reverse=True)[:900])
    write_json(SUIVI, s)


def noter(s: dict, v: dict, equipe: str) -> None:
    j = maintenant().date().isoformat()
    x = s.setdefault(v["id"], {"m": [], "titre": v["titre"], "cid": v["cid"], "ab": v.get("ab", 0), "ne": (maintenant() - dt.timedelta(hours=v["heures"])).date().isoformat(), "eq": equipe, "score0": viralite(v)})
    if not x["m"] or x["m"][0][0] == j:                   # ce qu'on savait le premier jour, pour comparer les méthodes de notation sans tricher
        x["f0"] = {k: v[k] for k in ("vues", "heures", "ab", "aimes", "comm", "x") if v.get(k) is not None} | ({"x": x["f0"]["x"]} if not v.get("x") and x.get("f0", {}).get("x") else {})
    if v.get("x"):
        x["x"] = v["x"]
    x["m"] = [m for m in x["m"] if m[0] != j][-13:] + [[j, v["vues"]]]


def phase(x: dict) -> str:
    """émergente, installée, en déclin : seulement quand on a au moins 3 mesures sur 2 jours ou plus, sinon « à confirmer »."""
    m = [(dt.date.fromisoformat(j), n) for j, n in x["m"]]
    if len(m) < 3 or (m[-1][0] - m[0][0]).days < 2:
        return "à confirmer"
    v = [(b[1] - a[1]) / max((b[0] - a[0]).days, 1) for a, b in zip(m, m[1:])]
    k = len(v) // 2
    avant, apres = sum(v[:k]) / k, sum(v[k:]) / len(v[k:])
    if apres > 1.25 * max(avant, 1):
        return "émergente"
    return "en déclin" if apres < 0.5 * avant else "installée"
