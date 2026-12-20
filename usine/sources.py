"""Sources réelles : Wikipédia (faits) + Wikimedia Commons (photos d'archives sous licence libre).

- Les faits d'une vidéo viennent d'articles Wikipédia lus par le code (pas de la "mémoire" de l'IA).
- Les photos d'archives viennent de Commons, filtrées sur domaine public / CC0 / CC BY / CC BY-SA,
  avec l'auteur et la licence gardés pour le crédit à l'écran et dans la description.
"""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path

import requests

from .core import WORK, log

UA = {"User-Agent": "LeSaviezTuBot/1.0 (videos educatives; contact via GitHub Mirabilium/Vid-os)"}
CACHE = WORK / "archives"
CACHE.mkdir(parents=True, exist_ok=True)
OK_LICENSES = ("public domain", "domaine public", "pd", "cc0", "cc by", "cc-by", "cc by-sa", "cc-by-sa")
NO_LICENSES = ("nc", "nd", "fair use", "non-free")


def _get(url: str, params: dict, timeout=25) -> dict:
    try:
        r = requests.get(url, params={**params, "format": "json", "formatversion": 2}, headers=UA, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("wikimedia %s : %s", url.split("/")[2], e)
        return {}


# ------------------------------------------------------------------ Wikipédia
def wiki_search(query: str, lang: str = "fr", n: int = 3) -> list[str]:
    d = _get(f"https://{lang}.wikipedia.org/w/api.php",
             {"action": "query", "list": "search", "srsearch": query, "srlimit": n})
    return [s["title"] for s in d.get("query", {}).get("search", [])]


def wiki_article(title: str, lang: str = "fr", max_chars: int = 9000) -> dict | None:
    """{'titre','url','texte','image'} ou None. Texte brut de l'article (début, le plus factuel)."""
    d = _get(f"https://{lang}.wikipedia.org/w/api.php",
             {"action": "query", "prop": "extracts|pageimages|info", "explaintext": 1, "redirects": 1,
              "titles": title, "piprop": "name", "inprop": "url"})
    pages = d.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") or not pages[0].get("extract"):
        return None
    p = pages[0]
    txt = re.sub(r"\n{2,}", "\n", p["extract"])
    txt = re.split(r"\n== (Notes et références|Références|Voir aussi|References|See also|Notes) ==", txt)[0]
    return {"titre": p["title"], "url": p.get("fullurl", f"https://{lang}.wikipedia.org/wiki/{title}"),
            "texte": txt[:max_chars], "image": p.get("pageimage"), "lang": lang}


def gather(queries: list[str], max_articles: int = 3, max_chars: int = 9000, per_query: int = 2) -> list[dict]:
    """Articles Wikipédia (fr puis en) pour un sujet. Dédoublonnés, les plus longs d'abord."""
    seen, out = set(), []
    for q in queries:
        for lang in ("fr", "en"):
            for t in wiki_search(q, lang, per_query):
                if (lang, t) in seen:
                    continue
                seen.add((lang, t))
                a = wiki_article(t, lang, max_chars)
                if a and len(a["texte"]) > 600:
                    out.append(a)
            if len(out) >= max_articles:
                break
        if len(out) >= max_articles:
            break
    return out[:max_articles]


# ------------------------------------------------------------------ Commons
def _clean(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _license_ok(lic: str) -> bool:
    low = lic.lower()
    return any(k in low for k in OK_LICENSES) and not any(re.search(rf"\b{k}\b", low) for k in NO_LICENSES)


def _infos(params: dict) -> list[dict]:
    d = _get("https://commons.wikimedia.org/w/api.php",
             {"action": "query", "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
              "iiurlwidth": 1600, **params})
    out = []
    for p in d.get("query", {}).get("pages", []):
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii or ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp"):
            continue
        meta = ii.get("extmetadata", {})
        lic = _clean(meta.get("LicenseShortName", {}).get("value", ""))
        if not _license_ok(lic):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < 500:
            continue
        out.append({"fichier": p["title"], "url": ii.get("thumburl") or ii["url"],
                    "page": ii.get("descriptionurl", ""), "licence": lic,
                    "auteur": _clean(meta.get("Artist", {}).get("value", ""))[:60] or "auteur inconnu",
                    "description": _clean(meta.get("ImageDescription", {}).get("value", ""))[:200],
                    "w": ii.get("width"), "h": ii.get("height")})
    return out


def commons_search(query: str, n: int = 8) -> list[dict]:
    return _infos({"generator": "search", "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": 6,
                   "gsrlimit": n})


def commons_file(name: str) -> list[dict]:
    name = name if name.startswith("File:") else f"File:{name}"
    return _infos({"titles": name})


def download(info: dict) -> Path | None:
    h = hashlib.sha1(info["url"].encode()).hexdigest()[:16]
    out = CACHE / f"{h}.img"
    if out.exists() and out.stat().st_size > 20000:
        return out
    try:
        r = requests.get(info["url"], headers=UA, timeout=60)
        if r.status_code == 200 and len(r.content) > 20000:
            out.write_bytes(r.content)
            return out
        log.warning("commons %s : %s", r.status_code, info["url"][:90])
    except requests.RequestException as e:
        log.warning("commons : %s", e)
    return None


def credit(info: dict) -> str:
    return f"{info['auteur']} · {info['licence']} · Wikimedia Commons"
