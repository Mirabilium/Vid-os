"""Les chiffres derrière les vidéos qui explosent : titres ET images (demande du propriétaire, 28/12/2026 : « un maximum de statistiques », « les visuels, pas que les concepts »).

Une fois par semaine : 25 recherches (API YouTube officielle, environ 2 700 unités sur 10 000), gagnants et ratés mélangés, jusqu'à 1 200 vidéos. Pour chacune, une trentaine de
mesures sur le titre, la durée, l'heure et la miniature. Une vidéo est jugée contre ce qu'on attend de son âge et de sa chaîne : une grosse chaîne ne fausse rien.
Ce sont des corrélations : la vidéo qui coche une case fait peut-être aussi autre chose. On garde seulement ce qui résiste à la correction du hasard (30 mesures = 1 ou 2 fausses pistes sinon)."""
from __future__ import annotations

import datetime as dt
import math
import re
from collections import defaultdict

import requests

from . import niche
from .core import DATA, log, read_json, secret, write_json

FILE = DATA / "stats_niche.json"
JOURS, MIN_GROUPE = 7, 25
RECHERCHES = ("football animation", "football story shorts", "football what if", "football quiz", "ronaldo animation", "messi story", "football simulation", "football facts", "sunday league funny", "football tactics",
              "what if animation", "stickman animation", "in this town story", "could you survive", "1 vs 100", "3d animation story", "pixel art animation", "history animation", "simulation satisfying",
              "motivation animation", "funny animation", "mini documentary", "what would you do", "animated story", "explained animation")
STARS = r"ronaldo|messi|mbapp|neymar|cr7|yamal|haaland|zidane|pele|maradona|beckham|zlatan|ronaldinho"
TITRE = {
    "s'adresse à toi": lambda t: bool(re.search(r"\b(you|your|you're)\b", t, re.I)), "question": lambda t: "?" in t, "what if": lambda t: "what if" in t.lower(),
    "duel (vs)": lambda t: bool(re.search(r"\bvs\b|versus|🆚", t, re.I)), "chiffre": lambda t: bool(re.search(r"\d", re.sub(r"#\w+", "", t))), "nom de star": lambda t: bool(re.search(STARS, t, re.I)),
    "émoji": lambda t: bool(re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", t)), "3 hashtags ou plus": lambda t: t.count("#") >= 3, "points de suspension": lambda t: "…" in t or "..." in t,
    "mot de perte": lambda t: bool(re.search(r"\b(lost|lose|never|worst|died?|dead|fail\w*|banned|impossible|broke|alone|forgot|wrong|last)\b", t, re.I)), "mot en capitales": lambda t: bool(re.search(r"\b[A-Z]{4,}\b", t)),
    "titre court (6 mots ou moins)": lambda t: len(re.sub(r"#\w+", "", t).split()) <= 6, "envoie à quelqu'un": lambda t: bool(re.search(r"\b(send|tag) (this|your)\b", t, re.I)),
}


def image(octets: bytes) -> dict:
    """Mesures d'une miniature. Une miniature de Short est une bande verticale au milieu d'un cadre large : on ne mesure que la bande."""
    import cv2
    import numpy as np
    im = cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        return {}
    h, w = im.shape[:2]
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    if g[:max(2, h // 12)].mean() < 6 and g[-max(2, h // 12):].mean() < 6:                 # bandes noires du format 4:3
        im = im[int(h * 0.125):int(h * 0.875)]
        h, w = im.shape[:2]
    bord = np.abs(np.diff(im[:, :w // 3].astype(int), axis=1)).mean()
    milieu = np.abs(np.diff(im[:, w // 3:2 * w // 3].astype(int), axis=1)).mean()
    vertical = w > h and bord < 0.45 * milieu                                             # côtés flous : miniature de Short
    if vertical:
        l = int(h * 9 / 16 / 2)
        im = im[:, w // 2 - l:w // 2 + l]
    im = cv2.resize(im, (180, 320) if vertical else (320, 180), interpolation=cv2.INTER_AREA)
    hsv, gris = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(float), cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(float)
    H, W = gris.shape
    y, x = np.mgrid[0:H, 0:W]
    centre = ((x - W / 2) / (W * 0.28)) ** 2 + ((y - H / 2) / (H * 0.28)) ** 2 < 1
    teinte = hsv[..., 0][(hsv[..., 1] > 70) & (hsv[..., 2] > 50)]
    part = np.histogram(teinte, bins=12, range=(0, 180))[0] / max(1, teinte.size)
    return {"lumineux": gris.mean(), "contraste": gris.std(), "saturation": hsv[..., 1].mean(), "part sombre": (gris < 50).mean(), "centre plus clair que les bords": gris[centre].mean() - gris[~centre].mean(),
            "détails (fouillis)": (cv2.Canny(gris.astype("uint8"), 80, 180) > 0).mean(), "fouillis sur les bords": (cv2.Canny(gris.astype("uint8"), 80, 180) > 0)[~centre].mean(),
            "une couleur domine": float(part.max()) if teinte.size else 0.0, "part de vert": float(part[2:6].sum()) if teinte.size else 0.0, "couleurs chaudes": float(part[0:2].sum() + part[11]) if teinte.size else 0.0}


def _residus(V: list[dict]) -> None:
    """log10(vues) moins ce qu'on attend de l'âge et du nombre d'abonnés, Shorts et longues à part."""
    import numpy as np
    for f in ("short", "long"):
        L = [v for v in V if v["format"] == f]
        if len(L) < 2 * MIN_GROUPE:
            for v in L:
                v["r"] = None
            continue
        X = np.array([[1, math.log10(v["age"]), math.log10(v["abonnes"] + 10)] for v in L])
        Y = np.array([math.log10(v["vues"] + 1) for v in L])
        B = np.linalg.lstsq(X, Y, rcond=None)[0]
        for v, r in zip(L, Y - X @ B):
            v["r"] = float(r)


def comparer(V: list[dict]) -> list[dict]:
    """Pour chaque mesure : combien de fois plus de vues quand elle est là (ou forte) que quand elle est absente (ou faible)."""
    import statistics as st

    from scipy.stats import mannwhitneyu
    _residus(V)
    out = []
    for f in ("short", "long"):
        L = [v for v in V if v["format"] == f and v.get("r") is not None]
        G: dict = {}
        for nom in TITRE:
            G[("titre", nom)] = ([v["r"] for v in L if v["t"][nom]], [v["r"] for v in L if not v["t"][nom]])
        I = [v for v in L if v.get("i")]
        for nom in (I[0]["i"] if I else {}):                                              # image : le tiers le plus fort contre le tiers le plus faible
            S = sorted(I, key=lambda v: v["i"][nom])
            k = len(S) // 3
            G[("image", nom)] = ([v["r"] for v in S[-k:]], [v["r"] for v in S[:k]]) if k else ([], [])
        for nom, a, b in ((("durée", "moins de 20 s"), 0, 20), (("durée", "20 à 35 s"), 20, 35), (("durée", "35 à 60 s"), 35, 60), (("durée", "1 à 3 min"), 60, 181)) if f == "short" else (
                (("durée", "3 à 8 min"), 181, 480), (("durée", "8 à 15 min"), 480, 900), (("durée", "15 min et plus"), 900, 10 ** 6)):
            G[nom] = ([v["r"] for v in L if a <= v["duree"] < b], [v["r"] for v in L if not a <= v["duree"] < b])
        for (famille, nom), (a, b) in G.items():
            if min(len(a), len(b)) >= MIN_GROUPE:
                out.append({"format": f, "famille": famille, "mesure": nom, "fois": round(10 ** (st.median(a) - st.median(b)), 2), "n": len(a), "n_sans": len(b), "p": float(mannwhitneyu(a, b).pvalue)})
    out.sort(key=lambda x: x["p"])                                                        # Benjamini-Hochberg, 10 %
    seuil = max((i for i, x in enumerate(out, 1) if x["p"] <= 0.10 * i / len(out)), default=0)
    for i, x in enumerate(out, 1):
        x.update(sur=i <= seuil, p=round(x["p"], 4))
    return out


def relever() -> list[dict]:
    now = dt.datetime.now(dt.timezone.utc)
    a, b = (now - dt.timedelta(days=28)).strftime("%Y-%m-%dT00:00:00Z"), (now - dt.timedelta(days=3)).strftime("%Y-%m-%dT00:00:00Z")
    ids, sujet = [], {}
    for i, q in enumerate(RECHERCHES):                                                    # par pertinence, pas par vues : il faut aussi des vidéos ratées pour comparer
        for x in niche._get("search", part="snippet", q=q, type="video", order="relevance", publishedAfter=a, publishedBefore=b, videoDuration="medium" if i % 5 == 4 else "short", relevanceLanguage="en", maxResults=50):
            if x.get("id", {}).get("videoId"):
                ids.append(x["id"]["videoId"])
                sujet[ids[-1]] = q
    ids, V, par = list(dict.fromkeys(ids)), [], defaultdict(int)
    for i in range(0, len(ids), 50):
        for v in niche._get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])):
            s, d = v["snippet"], niche.duree(v["contentDetails"].get("duration", ""))
            par[s["channelId"]] += 1
            if par[s["channelId"]] > 5 or d < 4:                                          # 5 par chaîne au plus
                continue
            mini = s.get("thumbnails") or {}
            V.append({"id": v["id"], "titre": s["title"][:110], "cid": s["channelId"], "vues": int(v["statistics"].get("viewCount", 0)), "duree": d, "format": "short" if d <= 180 else "long", "sujet": sujet.get(v["id"], ""),
                      "age": max(1.0, (now - dt.datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 86400),
                      "mini": next((mini[k]["url"] for k in ("standard", "high", "medium") if k in mini), ""), "t": {n: f(s["title"]) for n, f in TITRE.items()}})
    ab, C = {}, list(dict.fromkeys(v["cid"] for v in V))
    for i in range(0, len(C), 50):
        ab.update({c["id"]: int(c["statistics"].get("subscriberCount", 0)) for c in niche._get("channels", part="statistics", id=",".join(C[i:i + 50]), maxResults=50)})
    for v in V:
        v["abonnes"] = ab.get(v["cid"], 0)
        try:
            v["i"] = image(requests.get(v["mini"], timeout=15).content) if v["mini"] else {}      # mesurée puis oubliée : aucune image n'est gardée
        except Exception:
            v["i"] = {}
    return V


def etudier(force: bool = False) -> dict | None:
    if not secret("YOUTUBE_API_KEY"):
        return None
    now, old = dt.datetime.now(dt.timezone.utc), read_json(FILE, {})
    if not force and old.get("maj") and (now - dt.datetime.fromisoformat(old["maj"])).days < JOURS:
        return None
    try:
        V = relever()
        if len(V) < 4 * MIN_GROUPE:
            return None
        R = comparer(V)
    except Exception as e:                                                               # jamais l'adresse (elle contient la clé), jamais bloquant
        log.warning("statistiques de niche : %s", e.__class__.__name__ if isinstance(e, requests.RequestException) else str(e)[:120])
        return None
    par = defaultdict(list)
    for v in V:
        if v.get("r") is not None:
            par[v["sujet"]].append(v)
    S = sorted(({"sujet": q, "n": len(L), "vues_medianes": int(sorted(v["vues"] for v in L)[len(L) // 2]), "part_100k": round(sum(v["vues"] >= 100_000 for v in L) / len(L), 2)} for q, L in par.items() if len(L) >= 15),
               key=lambda x: -x["part_100k"])
    d = {"maj": now.isoformat(), "videos": len(V), "chaines": len({v["cid"] for v in V}), "mesures": R, "sujets": S, "historique": (old.get("historique") or [])[-11:] + [{"jour": now.date().isoformat(), "sur": [x["mesure"] for x in R if x["sur"]]}]}
    write_json(FILE, d)
    return d


def _ligne(x: dict) -> str:
    k = x["fois"] if x["fois"] >= 1 else round(1 / max(x["fois"], 0.01), 2)
    return f"{x['mesure']} : {str(k).replace('.', ',')} fois {'plus' if x['fois'] >= 1 else 'MOINS'} de vues ({x['n']} vidéos)"


def resume(d: dict | None = None) -> str | None:
    d = d or read_json(FILE, {})
    if not d.get("mesures"):
        return None
    L = [f"📊 Statistiques de la semaine : {d['videos']} vidéos, {d['chaines']} chaînes (à âge et taille de chaîne égaux)"]
    for f, nom in (("short", "SHORTS"), ("long", "LONGUES")):
        for fam in ("image", "titre", "durée"):
            S = sorted((x for x in d["mesures"] if x["format"] == f and x["famille"] == fam and x["sur"]), key=lambda x: -abs(math.log(max(x["fois"], 0.01))))[:4]
            if S:
                L.append(f"{nom}, {fam}\n" + "\n".join("  • " + _ligne(x) for x in S))
    if len(L) == 1:
        L.append("Rien de solide cette semaine : aucune mesure ne se détache du hasard.")
    if d.get("sujets"):
        L.append("Sujets où le plus de vidéos passent 100 000 vues : " + " ; ".join(f"{s['sujet']} {round(100 * s['part_100k'])} %" for s in d["sujets"][:5]))
    return "\n\n".join(L)


def pour_redacteur() -> str:
    d = read_json(FILE, {})
    S = [x for x in d.get("mesures") or [] if x["sur"] and x["format"] == "short" and x["famille"] in ("titre", "durée")][:6]
    return ("MESURÉ CETTE SEMAINE sur " + str(d.get("videos")) + " vidéos (corrélations, à suivre seulement si l'histoire s'y prête) : " + " ; ".join(_ligne(x) for x in S)) if S else ""
