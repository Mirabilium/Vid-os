"""Signaux de tendances, uniquement par des sources publiques et autorisées.

- Wikipédia FR : articles les plus lus d'hier (API Wikimedia officielle, gratuite).
- Google Trends : flux RSS public des recherches en hausse en France.
- YouTube : vidéos populaires en France (YouTube Data API officielle, clé gratuite, optionnelle).
- TikTok / Instagram : aucune API publique de tendances pour un compte perso -> NON utilisés
  (pas de scraping). On compense avec les statistiques de tes propres vidéos (stats.py).
"""
from __future__ import annotations

import datetime as dt
import xml.etree.ElementTree as ET

import requests

from .lang import LANG
from .core import DATA, log, read_json, secret, write_json

UA = {"User-Agent": "usine-videos/1.0 (outil perso de veille ; contact via le repo GitHub)"}
CACHE = DATA / "trends_cache.json"
SKIP = ("Wikipédia:", "Spécial:", "Fichier:", "Portail:", "Accueil", "Modèle:", "Catégorie:", "Wikipedia:", "Special:",
        "File:", "Portal:", "Main_Page", "Main Page", "Template:", "Category:", "Help:")


def wikipedia_top(n=40):
    d = dt.date.today() - dt.timedelta(days=1)
    url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{LANG}.wikipedia/all-access/"
           f"{d:%Y/%m/%d}")
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    arts = r.json()["items"][0]["articles"]
    return [a["article"].replace("_", " ") for a in arts if not a["article"].startswith(SKIP)][:n]


def google_trends(n=20):
    r = requests.get(f"https://trends.google.com/trending/rss?geo={'US' if LANG == 'en' else 'FR'}", headers=UA, timeout=20)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    return [i.findtext("title") for i in root.iter("item")][:n]


def youtube_popular(n=25):
    key = secret("YOUTUBE_API_KEY")
    if not key:
        return []
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=20, params={
        "part": "snippet,statistics,contentDetails", "chart": "mostPopular", "regionCode": "US" if LANG == "en" else "FR",
        "maxResults": 50, "key": key})
    r.raise_for_status()
    out = []
    for v in r.json().get("items", []):
        out.append({"titre": v["snippet"]["title"], "vues": int(v["statistics"].get("viewCount", 0)),
                    "duree": v["contentDetails"]["duration"]})
    return sorted(out, key=lambda x: -x["vues"])[:n]


def collect(sources: list[str]) -> dict:
    """Renvoie les signaux disponibles + la liste des limites rencontrées. Cache 6 h."""
    cache = read_json(CACHE, {})
    if cache.get("t") and (dt.datetime.now() - dt.datetime.fromisoformat(cache["t"])).total_seconds() < 6 * 3600:
        data = cache["data"]
    else:
        data, limits = {}, []
        for name, fn in (("wikipedia", wikipedia_top), ("google_trends", google_trends), ("youtube", youtube_popular)):
            try:
                data[name] = fn()
                if not data[name]:
                    limits.append(f"{name}: aucune donnée (clé absente ?)")
            except Exception as e:
                data[name] = []
                limits.append(f"{name}: indisponible ({e.__class__.__name__})")
                log.warning("Tendances %s indisponibles: %s", name, e)
        limits.append("tiktok/instagram: pas d'API publique de tendances -> remplacé par tes propres stats")
        data["limites"] = limits
        write_json(CACHE, {"t": dt.datetime.now().isoformat(), "data": data})
    return {k: v for k, v in data.items() if k in sources or k == "limites"}
