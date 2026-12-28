"""Ce qui marche sur TES comptes, et ce qu'on en fait.

1. refresh() : récupère les stats de chaque vidéo publiée (Zernio pour TikTok et YouTube : vues, likes,
   commentaires, partages ; Instagram via l'API Meta : vues, temps de visionnage, partages, enregistrements).
2. learn() : chaque vidéo de plus de 48 h reçoit une NOTE DE PERFORMANCE relative à ton compte sur sa plateforme
   (vues comparées à la médiane de tes vidéos + bonus d'engagement : partages, enregistrements, commentaires).
   On agrège par thème, direction (horreur, enquête…), format, durée et type d'accroche.
   Jamais de conclusion sur moins de 3 vidéos : en dessous, la moyenne est « rétrécie » vers zéro.
3. choose_theme() (AUTO) : tirage de Thompson. Un thème qui performe sort plus souvent, un thème peu testé garde
   sa chance (exploration), un thème qui déçoit sort de moins en moins sans jamais disparaître.
4. winner() : un thème nettement au-dessus de ta moyenne (≥ 3 vidéos) → créneau BONUS quotidien sur ce thème.
La qualité (note QA) et la performance (vues) sont mesurées séparément : une bonne vidéo peut ne pas marcher.
"""
from __future__ import annotations

import json
import math
import random
import re
import statistics as st
from collections import defaultdict
from datetime import datetime, timezone

import requests
from zoneinfo import ZoneInfo

from .core import CFG, DATA, RUNS, THEMES, all_runs, log, now, read_json, secret, write_json

LEARN = DATA / "learnings.json"
RECETTE = DATA / "recette.json"        # ce que les gagnantes ont en commun (accroche, look, rythme, sujets)
MIN_VIDEOS = 3
MIN_AGE_H = 30        # les shorts font l'essentiel de leurs vues en 24-48 h
PRIOR_N = 3          # rétrécissement : une moyenne sur n vidéos pèse n / (n + 3)


# ------------------------------------------------------------------ collecte
def _yt_id(url: str):
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def youtube_stats(url):
    key, vid = secret("YOUTUBE_API_KEY"), _yt_id(url)
    if not key or not vid:
        return None
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=20,
                     params={"part": "statistics", "id": vid, "key": key}).json()
    it = (r.get("items") or [{}])[0].get("statistics", {})
    return {"vues": int(it.get("viewCount", 0)), "likes": int(it.get("likeCount", 0)),
            "commentaires": int(it.get("commentCount", 0))}


def instagram_stats(media_id=None):
    token = secret("IG_ACCESS_TOKEN")
    if not token or not media_id:
        return None
    r = requests.get(f"https://graph.instagram.com/v23.0/{media_id}/insights", timeout=20, params={
        "metric": "views,reach,saved,shares,comments,likes,total_interactions,ig_reels_avg_watch_time",
        "access_token": token}).json()
    out = {}
    for m in r.get("data", []):
        out[m["name"]] = m["values"][0]["value"] if m.get("values") else m.get("total_value", {}).get("value")
    if not out:
        return None
    return {"vues": out.get("views", 0), "likes": out.get("likes", 0), "commentaires": out.get("comments", 0),
            "partages": out.get("shares", 0), "enregistrements": out.get("saved", 0),
            "temps_moyen_ms": out.get("ig_reels_avg_watch_time")}


def lire_zernio(d: dict) -> dict | None:
    """Réponse de /v1/analytics. Avec postId, Zernio rend UN post : chiffres dans `analytics` à la racine, pas dans `posts`
    (lu au mauvais endroit jusqu'au 26/12/2026 : aucune vue YouTube ni TikTok n'était relevée)."""
    p = d if isinstance(d.get("analytics"), dict) else (d.get("posts") or [{}])[0]
    a = p.get("analytics") or {}
    if not a or p.get("syncStatus") in ("pending", "unavailable"):
        return None                                        # pas encore synchronisé : ne jamais noter un faux zéro
    n = lambda *k: next((int(a[x]) for x in k if a.get(x)), 0)     # noqa: E731
    out = {"vues": n("views", "totalViews", "impressions"), "likes": n("likes", "totalLikes"), "commentaires": n("comments", "totalComments"),
           "partages": n("shares"), "enregistrements": n("saves")}
    if a.get("completionRate"):
        out["completion"] = a["completionRate"]
    return out


def zernio_stats(post_id):
    """GET /v1/analytics?postId=… (id Zernio du post). Inclus dans l'offre gratuite. 202 = pas encore prêt."""
    k = secret("ZERNIO_API_KEY")
    if not k or not post_id:
        return None
    try:
        r = requests.get("https://zernio.com/api/v1/analytics", headers={"Authorization": f"Bearer {k}"},
                         params={"postId": post_id}, timeout=20)
        if r.status_code != 200:
            log.warning("vues Zernio %s : %s", r.status_code, r.text[:120])       # un refus se voit dans le journal
            return None
        return lire_zernio(r.json())
    except (requests.RequestException, ValueError) as e:
        log.warning("vues Zernio : %s", e.__class__.__name__)
        return None


def refresh():
    n = 0
    for p in RUNS.glob("*.json"):
        run = read_json(p, {})
        changed = False
        for plat, v in run.get("videos", {}).items():
            url = v.get("post_url")
            pid = str(v.get("post_id") or "")
            if pid.startswith("buffer:") and (v.get("stats") or not 72 <= _age_h(run) <= 14 * 24):
                continue                       # Buffer gratuit = 1000 appels / 30 jours : UN seul relevé par Reel, à 3 jours
            if not url:
                continue
            try:
                if plat == "instagram" and v.get("ig_media_id"):
                    s = instagram_stats(v["ig_media_id"])
                elif pid.startswith("buffer:"):
                    from . import buffer_api
                    s = buffer_api.stats(pid)
                else:
                    s = zernio_stats(v.get("post_id")) or (youtube_stats(url) if "youtu" in url else None)
            except Exception as e:
                log.warning("stats %s: %s", plat, e)
                s = None
            if s:
                v["stats"] = s
                v["stats_t"] = now()
                changed = True
                n += 1
        if changed:
            write_json(p, run)
    postes = read_json(DATA / "postes.json", {})             # Shorts 3D déposés tout faits (POSTER) : eux aussi doivent nous apprendre quelque chose
    for k, v in postes.items():
        pid, plat = str(v.get("post_id") or ""), k.rsplit(":", 1)[-1]
        if not v.get("ok") or not pid or not v.get("heure") or (pid.startswith("buffer:") and v.get("stats")):
            continue
        age = _age_releve({"heure": v["heure"]}, {})
        if not (72 if pid.startswith("buffer:") else 6) <= age <= 14 * 24:
            continue
        try:
            if pid.startswith("buffer:"):
                from . import buffer_api
                s = buffer_api.stats(pid)
            else:
                s = zernio_stats(pid) or (youtube_stats(v["url"]) if "youtu" in str(v.get("url")) else None)
        except Exception as e:
            log.warning("stats %s: %s", k, e)
            s = None
        if s:
            v.update(stats=s, stats_t=now())
            n += 1
    if postes:
        write_json(DATA / "postes.json", postes)
    learn()
    return n


# ------------------------------------------------------------------ apprentissage
def _views(v):
    s = v.get("stats") or {}
    return s.get("vues") or s.get("views") or s.get("plays") or 0


def _age_h(r: dict) -> float:
    try:
        t = datetime.fromisoformat(r["created"])
        return (datetime.now(timezone.utc) - t).total_seconds() / 3600
    except Exception:
        return 0.0


def _age_releve(r: dict, v: dict) -> float:
    """Heures entre la MISE EN LIGNE et le relevé des vues. Jusqu'au 28/12/2026 on comptait depuis la fabrication : une vidéo relevée
    12 h après sa sortie était comparée à des vidéos de 3 jours, et passait pour un échec."""
    def lire(x):
        t = datetime.fromisoformat(x)
        return t if t.tzinfo else t.replace(tzinfo=ZoneInfo("Europe/Paris"))
    try:
        return (lire(v.get("stats_t") or now()) - lire(r.get("heure") or r["created"])).total_seconds() / 3600
    except (KeyError, TypeError, ValueError):
        return _age_h(r)


def _heure(r: dict) -> int | None:
    """Heure de Paris prévue pour la vidéo (créneau auto)."""
    try:
        return datetime.fromisoformat(r["heure"]).hour
    except (KeyError, TypeError, ValueError):
        return None


def _platform(plat: str) -> str:
    return "youtube" if plat.startswith("youtube") else plat


def _cle_titre(t: str) -> str:
    import re
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())[:40]


def _samples() -> list[dict]:
    rows = []
    for r in all_runs():
        if r.get("test") or _age_h(r) < MIN_AGE_H:
            continue
        theme = r.get("keyword", "?")
        direction = (THEMES.get(theme) or {}).get("direction", "documentaire")
        for plat, v in r.get("videos", {}).items():
            if not v.get("post_url") or not v.get("stats"):
                continue
            if _age_releve(r, v) < MIN_AGE_H:
                continue
            s = v["stats"]
            vu = _views(v)
            inter = (s.get("partages", 0) * 3 + s.get("enregistrements", 0) * 3 + s.get("commentaires", 0) * 2
                     + s.get("likes", 0))
            rows.append({"plat": _platform(plat), "format": "long" if plat == "youtube_long" else "short",
                         "theme": theme, "direction": direction, "vues": vu, "engagement": inter / max(vu, 1),
                         "look": (r.get("script") or {}).get("look") or v.get("format_video") or r.get("format_video") or ("conversation" if r.get("conversation") else "studio"),
                         "musique": ("musique du moment" if v["musique"] != "maison" else "musique maison") if v.get("musique") else "",
                         "ouverture": f"début sur {v['ouverture']}" if v.get("ouverture") else "",
                         "triple": "triple accroche" if (r.get("script") or {}).get("triple") else "accroche simple",
                         "compteur": "avec compteur" if (r.get("script") or {}).get("compteur") else "sans compteur",
                         "premiere_phrase": str((((r.get("script") or {}).get("plans") or [{}])[0] or {}).get("texte", ""))[:160],
                         "essais": v.get("essais") or {}, "serie": r.get("serie") or "", "heure": _heure(r), "reste_prevu": (r.get("regard") or {}).get("reste"),
                         "type_accroche": v.get("type_accroche", ""), "rythme": v.get("rythme"),
                         "sujet": v.get("sujet") or (r.get("concept") or {}).get("titre", ""),
                         "date": r.get("created", "")[:10], "stats": v.get("stats"),
                         "duree": int(v.get("duration", 0) // 15 * 15), "duree_exacte": v.get("duration") or 0, "accroche": v.get("accroche", ""),
                         "titre": (v.get("meta") or {}).get("titre", ""), "qa": (v.get("qa") or {}).get("score")})
    # vidéos postées à la main (hors système) : vues relevées sur la page publique, voir data/externes.json
    for x in read_json(DATA / "externes.json", []):
        rows.append({"plat": x["plat"], "format": "short", "theme": x["theme"],
                     "direction": (THEMES.get(x["theme"]) or {}).get("direction", "documentaire"),
                     "vues": x["vues"], "engagement": 0.0, "look": x.get("look", ""), "type_accroche": x.get("type_accroche", ""),
                     "rythme": None, "sujet": x["titre"], "date": x["date"], "stats": {"vues": x["vues"]},
                     "duree": int(x["duree"] // 15 * 15), "duree_exacte": x["duree"], "accroche": x.get("accroche", ""), "titre": x["titre"], "qa": None})
    for k, v in read_json(DATA / "postes.json", {}).items():
        if not v.get("stats") or not v.get("heure") or _age_releve({"heure": v["heure"]}, v) < MIN_AGE_H:
            continue
        x, vu = v["stats"], _views(v)
        rows.append({"plat": k.rsplit(":", 1)[-1], "format": "short", "theme": v.get("theme", "3D"), "direction": "documentaire", "vues": vu,
                     "engagement": (x.get("partages", 0) * 3 + x.get("enregistrements", 0) * 3 + x.get("commentaires", 0) * 2 + x.get("likes", 0)) / max(vu, 1),
                     "look": "3d", "type_accroche": "", "rythme": None, "sujet": v.get("titre", ""), "date": v["heure"][:10], "stats": x,
                     "duree": int((v.get("duree") or 0) // 15 * 15), "duree_exacte": v.get("duree") or 0, "accroche": "", "titre": v.get("titre", ""), "qa": None})
    # relevé YouTube Studio (data/studio.json, écrit par Claude) : la part qui reste et la part regardée complètent les vues
    rel = {_cle_titre(x["titre"]): x for x in read_json(DATA / "studio.json", {}).get("videos", [])}
    for x in rows:
        if x["plat"] == "youtube" and x["format"] == "short" and (s := rel.get(_cle_titre(x["titre"]))):
            x.update(vues=max(x["vues"], s["vues"]), pct=s.get("pct"), reste=s.get("reste"))
    # une plateforme qui ne montre pas encore nos vidéos n'apprend rien : on l'ignore. On juge la MÉDIANE (28/12/2026) : avec le
    # maximum, TikTok (médiane 0 vue) passait, et une vidéo à 84 vues y valait « +3,9 », loin devant une vidéo à 1 163 vues sur YouTube.
    for pl in {x["plat"] for x in rows}:
        if st.median(x["vues"] for x in rows if x["plat"] == pl) < 20:
            rows = [x for x in rows if x["plat"] != pl]
    # note relative au compte : log des vues vs médiane de la plateforme, + engagement relatif
    by = defaultdict(list)
    for x in rows:
        by[(x["plat"], x["format"])].append(x)
    for grp in by.values():
        med = st.median(math.log1p(x["vues"]) for x in grp)
        emed = st.median(x["engagement"] for x in grp) or 1e-6
        for x in grp:
            poids = x["vues"] / (x["vues"] + 150)              # 2 j'aime sur 4 vues ne prouvent rien
            x["note"] = max(-2.5, min(2.5, math.log1p(x["vues"]) - med)) + 0.4 * poids * math.tanh(math.log((x["engagement"] + 1e-6) / emed))
            if x.get("reste"):                               # 40 % restent = notre moyenne ; +0,5 à 60 %, -0,5 à 20 %
                x["note"] += max(-0.6, min(0.8, (x["reste"] - 40) / 40))
            if x.get("pct"):                                 # regardée jusqu'au bout ou revue
                x["note"] += max(-0.4, min(0.4, (x["pct"] - 65) / 100))
    return rows


def _agg(rows: list[dict], key: str) -> dict:
    d = defaultdict(list)
    for x in rows:
        d[x[key]].append(x["note"])
    out = {}
    for k, xs in d.items():
        n = len(xs)
        mean = sum(xs) / n
        out[k] = {"n": n, "note": round(mean * n / (n + PRIOR_N), 3),
                  "ecart": round(st.pstdev(xs) if n > 1 else 1.0, 3), "fiable": n >= MIN_VIDEOS}
    return out


def learn() -> dict:
    rows = _samples()
    out = {"maj": now(), "nb_videos": len(rows)}
    for key in ("theme", "direction", "plat", "format", "duree", "look", "type_accroche"):
        out[key] = _agg(rows, key)
    top = sorted(rows, key=lambda x: -x["note"])
    out["accroches_top"] = [x["accroche"] for x in top[:6] if x["accroche"]] if len(rows) >= MIN_VIDEOS else []
    out["titres_top"] = [x["titre"] for x in top[:6] if x["titre"]] if len(rows) >= MIN_VIDEOS else []
    out["accroches_flop"] = [x["accroche"] for x in top[-4:] if x["accroche"]] if len(rows) >= 8 else []
    # qualité ≠ performance : corrélation note QA / note de perf (info, pas une règle)
    q = [(x["qa"], x["note"]) for x in rows if x.get("qa") is not None]
    if len(q) >= 6:
        mq, mn = st.mean(a for a, _ in q), st.mean(b for _, b in q)
        cov = sum((a - mq) * (b - mn) for a, b in q)
        den = math.sqrt(sum((a - mq) ** 2 for a, _ in q) * sum((b - mn) ** 2 for _, b in q)) or 1
        out["correlation_qualite_perf"] = round(cov / den, 2)
    write_json(LEARN, out)
    from . import evolue
    evolue.maj(rows)                                       # les réglages des prochaines vidéos suivent les résultats
    return out


def learnings() -> dict:
    return read_json(LEARN, {})


def for_writer() -> dict:
    """Ce que l'IA rédactrice doit savoir (court, pour ne pas gaspiller de contexte)."""
    L = learnings()
    if not L.get("nb_videos"):
        return {}
    themes = {k: v["note"] for k, v in (L.get("theme") or {}).items() if v["fiable"]}
    r = recipe()
    return {"themes_qui_marchent": sorted(themes, key=lambda k: -themes[k])[:3],
            "familles_de_sujets_gagnantes": r.get("sujets", []), "a_eviter": r.get("a_eviter", []),
            "accroches_qui_ont_marche": L.get("accroches_top", [])[:4],
            "accroches_qui_ont_echoue": L.get("accroches_flop", [])[:3],
            "titres_qui_ont_marche": L.get("titres_top", [])[:3]}


# ------------------------------------------------------------------ décisions
def choose_theme(candidates: list[str], rng: random.Random | None = None) -> str:
    """Tirage de Thompson sur la note moyenne de chaque thème (thème jamais testé = a priori neutre, incertain)."""
    rng = rng or random.Random()
    T = learnings().get("theme") or {}
    expl = CFG.get("apprentissage", {}).get("exploration", 1.0)      # < 1 : on exploite davantage ce qui marche
    best, best_v = None, -1e9
    for t in candidates:
        s = T.get(t, {"n": 0, "note": -0.05, "ecart": 0.45})          # jamais testé : un peu sous la moyenne, incertain
        sd = expl * max(0.25, s["ecart"]) / math.sqrt(s["n"] + 1)
        v = rng.gauss(s["note"], sd)
        if v > best_v:
            best, best_v = t, v
    return best or rng.choice(candidates)


def best_theme(candidates: list[str]) -> str:          # compatibilité
    return choose_theme(candidates)


# ------------------------------------------------------------------ faits mesurés : comptés par le code, jamais devinés par l'IA
def _type_titre(t: str) -> str:
    import re
    t = (t or "").lower()
    if re.search(r"\bvs\.?\b", t):
        return "« A vs B »"
    if re.search(r"\bwho\b", t) and not t.startswith("who"):
        return "« The Keeper Who… » (un rôle + l'acte impossible)"
    return "autre titre"


def _tranche(d: float) -> str:
    return "moins de 18 s" if d < 17.5 else "18 à 25 s" if d < 25.5 else "26 à 32 s" if d < 32.5 else "plus de 32 s"


def faits(rows: list[dict] | None = None) -> dict:
    """Médianes de vues par titre, durée et thème, plateforme par plateforme. 4 vidéos minimum par ligne : en dessous, rien n'est dit."""
    rows = [x for x in (_samples() if rows is None else rows) if x["format"] == "short"]
    out = {"n": len(rows), "lignes": [], "duree_s": None}
    G = {"titre": lambda x: _type_titre(x["titre"]), "durée": lambda x: _tranche(x.get("duree_exacte") or x["duree"]), "thème": lambda x: x["theme"]}
    for pl in ("youtube", "instagram", "tiktok"):
        P = [x for x in rows if x["plat"] == pl]
        if len(P) < 12:
            continue
        for nom, f in G.items():
            d = defaultdict(list)
            for x in P:
                d[f(x)].append(x["vues"])
            m = sorted(((round(st.median(v)), len(v), k) for k, v in d.items() if len(v) >= 4), reverse=True)
            if len(m) >= 2:
                out["lignes"].append(f"{pl}, {nom} : " + " ; ".join(f"{k} = {a} vues ({n} vidéos)" for a, n, k in m))
                if pl == "youtube" and nom == "durée" and m[0][0] >= 1.3 * m[-1][0]:
                    out["duree_s"] = {"moins de 18 s": [12, 17], "18 à 25 s": [18, 25], "26 à 32 s": [26, 32], "plus de 32 s": [33, 42]}[m[0][2]]
    return out


def etincelles(rows: list[dict] | None = None, fois: float = 2.0, jours: int = 21) -> list[dict]:
    """Shorts qui ont fait au moins 2 fois la médiane de leur plateforme : le public dit ce qu'il veut, on le prolonge au lieu de repartir
    d'un sujet au hasard (relevé sur 45 chaînes sorties du plafond des 1 000 vues, Tested for Creators, 12/2026)."""
    from datetime import timedelta
    rows = [x for x in (_samples() if rows is None else rows) if x["format"] == "short"]
    lim = (datetime.now(timezone.utc).date() - timedelta(days=jours)).isoformat()
    out: dict[str, dict] = {}
    for pl in ("youtube", "instagram", "tiktok"):
        P = [x for x in rows if x["plat"] == pl]
        med = st.median(x["vues"] for x in P) if len(P) >= 12 else 0
        if med < 20:                                         # compte presque sans vues : tout paraît énorme, on n'en tire rien
            continue
        for x in P:
            r = x["vues"] / med
            if r >= fois and x["date"] >= lim and r > out.get(_cle_titre(x["titre"]), {}).get("fois", 0):
                out[_cle_titre(x["titre"])] = {"titre": x["titre"], "theme": x["theme"], "plat": pl, "vues": x["vues"], "fois": round(r, 1),
                                               "premiere_phrase": x.get("premiere_phrase") or ""}
    return sorted(out.values(), key=lambda x: -x["fois"])


def frequence_reussites(rows: list[dict] | None = None, seuil: int = 800) -> str:
    """La moyenne reste basse longtemps ; ce qui compte est la part de Shorts réussis, et si elle monte."""
    P = sorted((x for x in (_samples() if rows is None else rows) if x["plat"] == "youtube" and x["format"] == "short"), key=lambda x: x["date"])
    if len(P) < 20:
        return ""
    m = len(P) // 2
    a, b = (sum(x["vues"] >= seuil for x in q) for q in (P[:m], P[m:]))
    return f"Shorts YouTube à {seuil} vues ou plus : {b} sur {len(P) - m} récemment, {a} sur {m} avant"


MARCHES = [(1000, 3), (2000, 7), (5000, 17), (10000, 34), (float("inf"), 71)]   # meilleur des 10 derniers Shorts -> % de chaînes qui passent 10 000 avec les 10 suivants (1 359 chaînes, 12/2026)


def marche(rows: list[dict] | None = None) -> str:
    """Où on en est, en un chiffre : le meilleur des 10 derniers Shorts de plus de 3 jours. En bas de l'escalier on change d'idée, en haut on répète."""
    lim = (datetime.now(timezone.utc).date() - __import__("datetime").timedelta(days=3)).isoformat()
    P = sorted((x for x in (_samples() if rows is None else rows) if x["plat"] == "youtube" and x["format"] == "short" and x["date"] <= lim), key=lambda x: x["date"])[-10:]
    if len(P) < 10:
        return ""
    m = max(P, key=lambda x: x["vues"])
    n, pct = next((i, p) for i, (s, p) in enumerate(MARCHES, 1) if m["vues"] < s)
    quoi = "changer d'idées (connu, court, duel, règle bizarre)" if n <= 2 else "moitié suites du meilleur, moitié neuf" if n <= 4 else "répéter la recette du meilleur"
    return f"Marche {n} sur 5 : meilleur des 10 derniers = {m['vues']} vues ({m['titre'][:45]}) -> {quoi}"


# ------------------------------------------------------------------ étude des gagnantes (chaque jour)
def study_winners(force: bool = False) -> str | None:
    """Comme un monteur qui revoit ses vidéos du matin : on prend les vidéos des 7 derniers jours qui ont assez de
    recul, on sépare le haut (25 % meilleures notes) et le bas (25 % moins bonnes), et l'IA en tire une RECETTE :
    type d'accroche, look, rythme, durée, familles de sujets, ce qu'il faut éviter, et 8 idées de vidéos « comme
    les gagnantes ». La recette est donnée au rédacteur et au choix du thème / du look jusqu'à la suivante.
    Renvoie un résumé pour Telegram (None si rien de nouveau)."""
    from .llm import ask
    from datetime import timedelta
    cutoff = (datetime.now(timezone.utc).date() - timedelta(days=7)).isoformat()
    rows = [x for x in _samples() if x["date"] >= cutoff]
    old = read_json(RECETTE, {})
    if len(rows) < CFG.get("apprentissage", {}).get("min_videos_etude", 6):
        return None
    sig = f"{len(rows)}-{max(x['date'] for x in rows)}"
    if old.get("signature") == sig and not force:
        return None
    F = faits()
    rows.sort(key=lambda x: -x["note"])
    q = max(2, len(rows) // 4)
    top, bottom = rows[:q], rows[-q:]
    keep = ("plat", "theme", "look", "type_accroche", "premiere_phrase", "accroche", "titre", "sujet", "duree", "rythme", "vues", "note")
    fmt = lambda xs: [{k: x.get(k) for k in keep} for x in xs]   # noqa: E731
    try:
        rec = ask(f"""Tu es l'analyste d'une chaîne de vidéos courtes (YouTube Shorts, TikTok, Reels) et de vidéos longues.
Voici les vidéos des 7 derniers jours, notées par rapport à la moyenne du compte (note > 0 = mieux que d'habitude).
GAGNANTES : {json.dumps(fmt(top), ensure_ascii=False)}
PERDANTES : {json.dumps(fmt(bottom), ensure_ascii=False)}
FAITS COMPTÉS SUR TOUTES NOS VIDÉOS (médiane des vues ; ils font foi, ta réponse ne doit JAMAIS les contredire) :
{chr(10).join("- " + x for x in F["lignes"]) or "- pas encore assez de vidéos"}
Trouve ce que les gagnantes ont EN COMMUN et que les perdantes n'ont pas. Ne conclus que ce que les données
montrent ; si c'est flou, dis-le. Pas de règle sur 1 seule vidéo.
JSON : {{"ce_qui_marche":["liste concrète de 4 à 8 points observés chez les gagnantes (sujet, angle, accroche, durée, rythme, plateforme…), chacun avec la preuve (titres, vues)"],
"accroche":"le type d'accroche qui marche + 2 exemples tirés des gagnantes","look":"format qui marche (studio, conversation, long…) ou « pas de différence nette »",
"rythme":"ce qui marche en durée et en vitesse de montage","duree_plan_s":3.5,"duree_s":[35,50],
"sujets":["familles de sujets à creuser (3 à 5)"],"a_eviter":["…"],
"idees":[{{"theme":"un thème parmi {list(THEMES)}","sujet":"histoire vraie précise à raconter, dans la même veine que les gagnantes","pourquoi":"…"}}],
"resume":"2 phrases pour le créateur"}} (8 idées)""", temperature=0.4, use_cache=False, timeout=180)
    except Exception as e:
        log.warning("Étude des gagnantes impossible : %s", e)
        return None
    if F["duree_s"]:
        rec["duree_s"] = F["duree_s"]
    rec.update(signature=sig, date=now(), nb=len(rows), faits=F["lignes"],
               gagnantes=[x["titre"] or x["accroche"] for x in top][:6])
    write_json(RECETTE, rec)
    ideas = read_json(DATA / "idees.json", [])
    ideas = [i for i in ideas if not i.get("fait")][-12:] + [dict(i, fait=False) for i in rec.get("idees", [])
                                                             if isinstance(i, dict) and i.get("sujet")]
    write_json(DATA / "idees.json", ideas[-20:])
    top_txt = "\n".join(f"  {i + 1}. {x['titre'] or x['accroche']} ({x['plat']}, {x['vues']} vues, {x['look']})"
                        for i, x in enumerate(top[:3]))
    liste = "\n".join(f"  • {x}" for x in (rec.get("ce_qui_marche") or [])[:8])
    return (f"🔎 Étude des gagnantes ({len(rows)} vidéos sur 7 jours)\nTop :\n{top_txt}\n"
            f"Ce qui marche :\n{liste}\n"
            f"Accroche : {rec.get('accroche', '?')}\nLook : {rec.get('look', '?')}\nRythme : {rec.get('rythme', '?')}\n"
            f"→ {len(rec.get('idees', []))} nouvelles vidéos « comme les gagnantes » en file d'attente.\n{rec.get('resume', '')}")


def recipe() -> dict:
    """Recette en cours (si elle a moins de 10 jours)."""
    r = read_json(RECETTE, {})
    try:
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(r["date"])).days
    except Exception:
        return {}
    return r if age <= 10 else {}


def next_idea(theme: str | None = None) -> dict | None:
    """Prochaine idée « comme les gagnantes » (pour ce thème si donné), marquée comme faite."""
    ideas = read_json(DATA / "idees.json", [])
    for i in ideas:
        if not i.get("fait") and (theme is None or i.get("theme") == theme) and i.get("theme") in THEMES:
            i["fait"] = True
            write_json(DATA / "idees.json", ideas)
            return i
    return None


def winner() -> str | None:
    """Thème nettement au-dessus de la moyenne du compte (≥ 3 vidéos, note ≥ seuil) → créneau bonus."""
    seuil = CFG.get("apprentissage", {}).get("seuil_gagnant", 0.35)
    T = learnings().get("theme") or {}
    ok = [(v["note"], t) for t, v in T.items() if v["fiable"] and v["note"] >= seuil and t in THEMES]
    return max(ok)[1] if ok else None


def report() -> str:
    L = learn()
    if not L.get("nb_videos"):
        return "Pas encore de stats exploitables (il faut des vidéos publiées depuis plus de 48 h)."
    lines = [f"📊 {L['nb_videos']} vidéos analysées (note relative à ton compte : 0 = ta moyenne)"]
    for key, lab in (("theme", "Thèmes"), ("direction", "Styles"), ("format", "Formats"), ("duree", "Durées (s)")):
        d = L.get(key) or {}
        if d:
            items = sorted(d.items(), key=lambda kv: -kv[1]["note"])
            lines.append(f"{lab} : " + ", ".join(f"{k} {v['note']:+.2f} ({v['n']}{'' if v['fiable'] else ', peu de données'})"
                                               for k, v in items[:6]))
    w = winner()
    lines.append(f"🏆 Thème gagnant : {w} → 1 vidéo bonus par jour sur ce thème." if w
                 else "Pas encore de thème clairement gagnant (il faut ≥ 3 vidéos nettement au-dessus de ta moyenne).")
    E = etincelles()
    if E:
        lines.append("✨ À prolonger (2 fois la normale ou plus) : " + " | ".join(f"{e['titre']} ({e['vues']} vues {e['plat']}, x{e['fois']})" for e in E[:4]))
    if f := marche():
        lines.append(f"🪜 {f}")
    if f := frequence_reussites():
        lines.append(f"🎯 {f}")
    from . import equilibre
    if f := equilibre.bilan():
        lines.append(f"⚖️ {f}")
    if L.get("accroches_top"):
        lines.append("Accroches qui marchent : " + " | ".join(L["accroches_top"][:3]))
    if "correlation_qualite_perf" in L:
        lines.append(f"Lien note qualité ↔ vues : {L['correlation_qualite_perf']:+.2f}")
    return "\n".join(lines)
