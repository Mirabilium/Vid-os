"""Mémoire du studio : un journal qu'on ne réécrit jamais (un fichier texte par mois, dans Git) et une base SQLite reconstruite à la demande.

La base n'est pas dans le dépôt : un fichier binaire changé chaque jour le ferait gonfler. Le journal contient tout, `python -m usine.veille.memoire` refait la base."""
from __future__ import annotations

import datetime as dt
import json
import math
import sqlite3
import statistics as st

from ..core import all_runs
from . import api

GENRES = ("observation", "prediction", "resultat", "decision", "methode", "erreur")
HORIZON = 7


def jour() -> str:
    return api.maintenant().date().isoformat()


def _dossier():
    d = api.DOSSIER / "journal"
    d.mkdir(parents=True, exist_ok=True)
    return d


def lire(genre: str | None = None) -> list[dict]:
    out = []
    for f in sorted(_dossier().glob("*.jsonl")):
        for l in f.read_text(encoding="utf-8").splitlines():
            try:
                x = json.loads(l)
            except ValueError:                            # ligne coupée par un arrêt brutal : on garde le reste
                continue
            if genre is None or x.get("genre") == genre:
                out.append(x)
    return out


def noter(genre: str, lignes: list[dict]) -> int:
    """Chaque ligne : cle, source, confiance + ce qu'on veut. La même clé n'est jamais écrite deux fois le même jour."""
    assert genre in GENRES
    vus, j, n = {(x["jour"], x["cle"]) for x in lire(genre)}, jour(), 0
    with open(_dossier() / f"{j[:7]}.jsonl", "a", encoding="utf-8") as f:
        for l in lignes:
            if not l.get("source") or not l.get("confiance"):
                raise ValueError(f"mémoire : source ou confiance absente pour {l.get('cle')}")
            if (j, l["cle"]) not in vus:
                vus.add((j, l["cle"]))
                f.write(json.dumps({"jour": j, "genre": genre, **l}, ensure_ascii=False) + "\n")
                n += 1
    return n


def base(chemin: str = ":memory:") -> sqlite3.Connection:
    c = sqlite3.connect(chemin)
    c.execute("drop table if exists journal")
    c.execute("create table journal(jour text, genre text, cle text, categorie text, mesure text, valeur real, source text, confiance text, detail text)")
    c.executemany("insert into journal values(?,?,?,?,?,?,?,?,?)", [(x["jour"], x["genre"], x["cle"], x.get("categorie"), x.get("mesure"), x.get("valeur"), x.get("source"), x.get("confiance"), json.dumps(x, ensure_ascii=False)) for x in lire()])
    c.commit()
    return c


# ------------------------------------------------------------------ prédictions
def _q(L: list[float], p: float) -> float:
    L = sorted(L)
    return L[min(len(L) - 1, max(0, round(p * (len(L) - 1))))]


def calibrage() -> dict:
    """Combien une vidéo garde de sa vitesse les 7 jours suivants. Départ : notre hypothèse. Dès 20 résultats : ce qu'on a mesuré, et rien d'autre."""
    R = [x["reste"] for x in lire("resultat") if x.get("categorie") == "vidéo repérée" and x.get("reste") is not None]
    if len(R) < 20:
        return {"bas": 0.15, "centre": 0.5, "haut": 1.2, "n": len(R), "origine": "hypothèse de départ"}
    return {"bas": round(_q(R, .1), 3), "centre": round(st.median(R), 3), "haut": round(_q(R, .9), 3), "n": len(R), "origine": "mesuré"}


def _nos_videos() -> list[dict]:
    out = []
    for r in all_runs():
        for p, v in (r.get("videos") or {}).items():
            if v.get("post_url"):
                out.append({"cle": f"nous:{r['id']}:{p}", "pf": p, "cree": r["created"][:10], "vues": (v.get("stats") or {}).get("vues"), "vu_le": v.get("stats_t"), "titre": (v.get("meta") or {}).get("titre") or r.get("sujet") or "", "duree": v.get("duration") or 0,
                            "format": v.get("format") or r.get("keyword"), "accroche": v.get("type_accroche")})
    return out


def _age(j: str) -> int:
    return (api.maintenant().date() - dt.date.fromisoformat(j[:10])).days


def predire(tend: list[dict], niches: list[dict]) -> int:
    """Une fourchette écrite AVANT de connaître la suite. Une vidéo ou une niche n'a qu'une prédiction ouverte à la fois."""
    finies = {x["pred"] for x in lire("resultat")}
    P = lire("prediction")
    ouvertes, connues = {x["cle"] for x in P if f"{x['cle']}@{x['jour']}" not in finies}, {x["cle"] for x in P}
    c, L = calibrage(), []
    for v in sorted(tend, key=lambda v: -v["score"])[:15]:
        if f"yt:{v['id']}" not in connues and v["heures"] >= 24:
            g = v["vues"] / (v["heures"] / 24) * HORIZON
            L.append({"cle": f"yt:{v['id']}", "categorie": "vidéo repérée", "sujet": v["titre"], "depart": v["vues"], "vitesse7": round(g), "bas": round(v["vues"] + c["bas"] * g), "valeur": round(v["vues"] + c["centre"] * g), "haut": round(v["vues"] + c["haut"] * g), "score": v["score"],
                      "raisons": f"garde {c['centre']} de sa vitesse ({c['origine']})", "source": "API YouTube", "confiance": "faible" if c["n"] < 20 else "moyenne"})
    for x in niches:
        if f"niche:{x['niche']}" not in ouvertes and x.get("med_top"):
            L.append({"cle": f"niche:{x['niche']}", "categorie": "niche", "sujet": x["niche"], "bas": round(.7 * x["med_top"]), "valeur": x["med_top"], "haut": round(1.4 * x["med_top"]), "maj": x["maj"], "raisons": "les vidéos les plus vues restent au même niveau", "source": "API YouTube", "confiance": "faible"})
    N = _nos_videos()
    for v in N:
        if v["cle"] in connues or _age(v["cree"]) > 3 or v["vues"]:
            continue
        H = [w["vues"] for w in N if w["pf"] == v["pf"] and w["vues"] is not None and w["cree"] < v["cree"] and _age(w["cree"]) >= HORIZON][-20:]
        if len(H) >= 5:
            L.append({"cle": v["cle"], "categorie": "nos vidéos", "sujet": v["titre"], "bas": round(_q(H, .1)), "valeur": round(st.median(H)), "haut": round(_q(H, .9)), "raisons": f"nos {len(H)} dernières sur {v['pf']}", "source": "nos statistiques", "confiance": "faible" if len(H) < 15 else "moyenne"})
    return noter("prediction", L)


def verifier(mesures: dict[str, int], niches: list[dict]) -> int:
    """mesures : {id: vues du jour}. On compare une seule fois, au premier relevé après l'échéance (au plus 4 jours de retard, sinon on jette)."""
    faits, R = {x["pred"] for x in lire("resultat")}, []
    N, M = {f"niche:{x['niche']}": x for x in niches}, {v["cle"]: v for v in _nos_videos()}
    for p in lire("prediction"):
        k, age = f"{p['cle']}@{p['jour']}", _age(p["jour"])
        if k in faits or age < HORIZON:
            continue
        reel, reste = None, None
        if p["categorie"] == "vidéo repérée" and age <= HORIZON + 4:
            reel = mesures.get(p["cle"][3:])
            if reel is not None:
                reel = round(p["depart"] + (reel - p["depart"]) * HORIZON / age)
                reste = round((reel - p["depart"]) / max(p["vitesse7"], 1), 3)
        elif p["categorie"] == "niche":
            x = N.get(p["cle"])
            reel = x["med_top"] if x and x["maj"] > p["maj"] else None
        elif p["categorie"] == "nos vidéos":
            x = M.get(p["cle"])
            reel = x["vues"] if x and x.get("vu_le") else None
        if reel is not None:
            R.append({"cle": k, "pred": k, "categorie": p["categorie"], "sujet": p["sujet"], "valeur": reel, "prevu": p["valeur"], "bas": p["bas"], "haut": p["haut"], "dedans": p["bas"] <= reel <= p["haut"], "ecart": round(math.log10((reel + 1) / (p["valeur"] + 1)), 3), "reste": reste, "source": p["source"], "confiance": "mesuré"})
    return noter("resultat", R)


def bilan() -> list[dict]:
    """Par sorte de prédiction : part de bonnes fourchettes, erreur habituelle et penchant (trop optimiste ou trop pessimiste)."""
    out = []
    for cat, n, ok in base().execute("select categorie, count(*), sum(json_extract(detail,'$.dedans')) from journal where genre='resultat' group by categorie").fetchall():
        E = [x["ecart"] for x in lire("resultat") if x["categorie"] == cat]
        m = st.median(E)
        out.append({"categorie": cat, "n": n, "juste": round(ok / n, 2), "erreur": round(10 ** st.median(abs(e) for e in E), 1), "penchant": "trop peu de cas" if n < 10 else "trop optimiste" if m < -.1 else "trop pessimiste" if m > .1 else "équilibré"})
    return out


def autopsies(n: int = 5) -> list[dict]:
    """Nos vidéos jugées : prévu, réel, et ce qui les distingue. Une différence n'est pas une cause : on le dit."""
    M, out = {v["cle"]: v for v in _nos_videos()}, []
    for r in [x for x in lire("resultat") if x["categorie"] == "nos vidéos"][-n:]:
        v = M.get(r["pred"].split("@")[0], {})
        out.append({**r, "verdict": "au-dessus" if r["valeur"] > r["haut"] else "en dessous" if r["valeur"] < r["bas"] else "comme prévu", "fiche": f"{v.get('pf', '?')}, {v.get('format', '?')}, {v.get('duree', 0):.0f} s, accroche {v.get('accroche') or 'non notée'}"})
    return out


def comparaisons() -> list[dict]:
    """Nos propres essais : même appli, un seul trait qui change. Conclusion seulement à 8 vidéos de chaque côté et un écart de 1,5 fois."""
    V, out = [v for v in _nos_videos() if v["vues"] is not None and _age(v["cree"]) >= 3], []
    T = {"moins de 25 s": lambda v: v["duree"] < 25, "titre avec une question": lambda v: "?" in v["titre"], "titre avec un chiffre": lambda v: any(c.isdigit() for c in v["titre"]), "titre court (40 signes)": lambda v: len(v["titre"]) <= 40}
    for f in {v["format"] for v in V if v["format"]}:
        T[f"format {f}"] = lambda v, f=f: v["format"] == f
    for pf in sorted({v["pf"] for v in V}):
        for nom, t in T.items():
            a, b = [v["vues"] for v in V if v["pf"] == pf and t(v)], [v["vues"] for v in V if v["pf"] == pf and not t(v)]
            if len(a) >= 5 and len(b) >= 5:
                x = (st.median(a) + 1) / (st.median(b) + 1)
                out.append({"appli": pf, "trait": nom, "avec": round(st.median(a)), "sans": round(st.median(b)), "n": [len(a), len(b)], "conclusion": "trop peu de vidéos" if min(len(a), len(b)) < 8 else "semble aider" if x >= 1.5 else "semble gêner" if x <= 1 / 1.5 else "pas de différence nette"})
    return out


if __name__ == "__main__":
    import sys
    chemin = sys.argv[1] if len(sys.argv) > 1 else "veille.sqlite"
    print(chemin, base(chemin).execute("select genre, count(*) from journal group by genre").fetchall())
