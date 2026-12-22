"""Bilan hebdomadaire (lundi, avec STATS) : vues, abonnés et revenus par plateforme + total, avec l'évolution
sur 7 jours. Commande BILAN à tout moment.

- Vues : somme des stats des vidéos publiées (Zernio / API Meta / YouTube), déjà relevées chaque matin.
- Abonnés : YouTube (API Data, clé YOUTUBE_API_KEY + identite.youtube_handle), Instagram (API Meta,
  followers_count), TikTok (champ abonnés du compte Zernio s'il est fourni).
- Revenus : aucune des 3 plateformes ne les donne par une API accessible à ce projet (YouTube = OAuth
  « monétaire », TikTok/Instagram = rien). Tu les envoies au bot : REVENUS YT 12.40 TT 3.10 IG 0 → enregistrés
  pour la semaine en cours, puis totalisés dans le bilan.
"""
from __future__ import annotations

import datetime as dt

import requests

from .core import CFG, DATA, RUNS, log, read_json, secret, write_json

ETAT = DATA / "bilan.json"
PLATS = ("youtube", "tiktok", "instagram")
NOMS = {"youtube": "YouTube", "tiktok": "TikTok", "instagram": "Instagram"}


def _semaine(d: dt.date | None = None) -> str:
    y, w, _ = (d or dt.date.today()).isocalendar()
    return f"{y}-S{w:02d}"


def vues() -> dict:
    out = {p: 0 for p in PLATS}
    for f in RUNS.glob("*.json"):
        for plat, v in read_json(f, {}).get("videos", {}).items():
            p = "youtube" if plat.startswith("youtube") else plat
            if p in out:
                out[p] += int((v.get("stats") or {}).get("vues", 0) or 0)
    return out


def abonnes() -> dict:
    out = {p: None for p in PLATS}
    key, handle = secret("YOUTUBE_API_KEY"), CFG.get("identite", {}).get("youtube_handle")
    if key and handle:
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=30,
                             params={"part": "statistics", "forHandle": handle, "key": key}).json()
            out["youtube"] = int(r["items"][0]["statistics"]["subscriberCount"])
        except Exception as e:
            log.warning("abonnés YouTube : %s", e)
    tok = secret("IG_ACCESS_TOKEN")
    if tok:
        try:
            r = requests.get("https://graph.instagram.com/v23.0/me", timeout=30,
                             params={"fields": "followers_count", "access_token": tok}).json()
            out["instagram"] = int(r["followers_count"])
        except Exception as e:
            log.warning("abonnés Instagram : %s", e)
    if secret("ZERNIO_API_KEY"):
        try:
            from .publish import _zh, ZERNIO
            items = requests.get(f"{ZERNIO}/accounts", headers=_zh(), timeout=30).json()
            items = items.get("accounts", items if isinstance(items, list) else [])
            for a in items:
                p = a.get("platform")
                for k in ("followersCount", "followers_count", "followers"):
                    if p in out and out[p] is None and isinstance(a.get(k), (int, float)):
                        out[p] = int(a[k])
                for k in ("metadata", "profileData", "stats"):
                    sub = a.get(k) or {}
                    if p in out and out[p] is None and isinstance(sub, dict):
                        for kk in ("followersCount", "followers_count", "followers"):
                            if isinstance(sub.get(kk), (int, float)):
                                out[p] = int(sub[kk])
        except Exception as e:
            log.warning("abonnés Zernio : %s", e)
    return out


def note_revenus(texte: str) -> str:
    """REVENUS YT 12.40 TT 3 IG 0 (en €, pour la semaine en cours ; remplace la saisie précédente)."""
    alias = {"YT": "youtube", "YOUTUBE": "youtube", "TT": "tiktok", "TIKTOK": "tiktok", "IG": "instagram",
             "INSTA": "instagram", "INSTAGRAM": "instagram"}
    toks = texte.upper().replace(",", ".").replace("€", "").split()[1:]
    st = read_json(ETAT, {"semaines": {}})
    sem = st["semaines"].setdefault(_semaine(), {})
    rev = sem.setdefault("revenus", {})
    for a, b in zip(toks, toks[1:]):
        if a in alias:
            try:
                rev[alias[a]] = round(float(b), 2)
            except ValueError:
                pass
    write_json(ETAT, st)
    if not rev:
        return "Format : REVENUS YT 12.40 TT 3.10 IG 0 (en euros, pour cette semaine)"
    return "💶 Revenus notés pour " + _semaine() + " : " + ", ".join(f"{NOMS[p]} {v:.2f} €" for p, v in rev.items())


def _fmt(n) -> str:
    return "n/d" if n is None else f"{n:,}".replace(",", " ")


def _delta(a, b) -> str:
    if a is None or b is None:
        return ""
    d = a - b
    return f" ({'+' if d >= 0 else ''}{_fmt(d)})"


def rapport() -> str:
    st = read_json(ETAT, {"semaines": {}})
    sem = _semaine()
    prev = st["semaines"].get(_semaine(dt.date.today() - dt.timedelta(days=7)), {})
    cur = st["semaines"].setdefault(sem, {})
    cur["vues"], cur["abonnes"] = vues(), abonnes()
    write_json(ETAT, st)
    lignes = [f"📅 BILAN DE LA SEMAINE {sem} (évolution sur 7 jours entre parenthèses)"]
    tv = sum(cur["vues"].values())
    lignes.append(f"👀 Vues : total {_fmt(tv)}{_delta(tv, sum((prev.get('vues') or {}).values()) if prev.get('vues') else None)}")
    for p in PLATS:
        lignes.append(f"   • {NOMS[p]} : {_fmt(cur['vues'][p])}{_delta(cur['vues'][p], (prev.get('vues') or {}).get(p))}")
    ab = cur["abonnes"]
    ta = sum(v for v in ab.values() if v is not None) if any(v is not None for v in ab.values()) else None
    pa = prev.get("abonnes") or {}
    tpa = sum(v for v in pa.values() if v is not None) if any(v is not None for v in pa.values()) else None
    lignes.append(f"👥 Abonnés : total {_fmt(ta)}{_delta(ta, tpa)}")
    for p in PLATS:
        lignes.append(f"   • {NOMS[p]} : {_fmt(ab[p])}{_delta(ab[p], pa.get(p))}")
    from .croissance import jauges
    lignes += jauges(ab)
    rev, prev_rev = cur.get("revenus") or {}, prev.get("revenus") or {}
    if rev or prev_rev:
        src = rev or prev_rev
        lignes.append(f"💶 Revenus{'' if rev else ' (semaine dernière, rien noté cette semaine)'} : total "
                      f"{sum(src.values()):.2f} €")
        for p in PLATS:
            lignes.append(f"   • {NOMS[p]} : {src[p]:.2f} €" if p in src else f"   • {NOMS[p]} : non noté")
        cumul = sum(sum((s.get('revenus') or {}).values()) for s in st["semaines"].values())
        lignes.append(f"   Cumul depuis le début : {cumul:.2f} €")
    else:
        lignes.append("💶 Revenus : les plateformes ne les donnent pas par API. Envoie au bot chaque semaine : "
                      "REVENUS YT 0 TT 0 IG 0 (montants en €, lus dans YouTube Studio / TikTok Studio / Instagram).")
    nb = sum(1 for f in RUNS.glob("*.json") for v in read_json(f, {}).get("videos", {}).values()
             if v.get("post_url") and str(v.get("publie_le", v.get("stats_t", "")))[:10] >= str(dt.date.today() - dt.timedelta(days=7)))
    lignes.append(f"🎬 Vidéos en ligne suivies : {nb} sur 7 jours" if nb else "")
    return "\n".join(l for l in lignes if l)
