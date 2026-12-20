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
from .lang import wiki_langs

UA = {"User-Agent": "MirabiliumBot/1.0 (educational videos; contact via GitHub Mirabilium/Vid-os)"}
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
        for lang in wiki_langs():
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


def _infos(params: dict, api: str = "https://commons.wikimedia.org/w/api.php") -> list[dict]:
    d = _get(api, {"action": "query", "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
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


# fichiers d'interface présents dans presque tous les articles (icônes, logos, drapeaux, cartes de situation)
JUNK = re.compile(r"(icon|logo|flag|drapeau|blason|coat.of.arms|symbol|pictogram|commons-|wiki|question.book|"
                  r"edit-|nuvola|crystal|ambox|padlock|location.map|locator|map.of|carte.de.localisation|"
                  r"signature|stub|portal|disambig|button|arrow|red.pog|blank)", re.I)


def article_images(title: str, lang: str = "fr", n: int = 40) -> list[dict]:
    """Toutes les images libres d'un article Wikipédia (portraits, lieux, documents d'époque…), avec leur
    description Commons. C'est la meilleure source d'archives : elles parlent forcément du sujet."""
    out = _infos({"generator": "images", "titles": title, "gimlimit": n, "redirects": 1},
                 api=f"https://{lang}.wikipedia.org/w/api.php")
    return [i for i in out if not JUNK.search(i["fichier"])]


def title_from_url(url: str) -> tuple[str, str] | None:
    """https://fr.wikipedia.org/wiki/Op%C3%A9ration_Mincemeat -> ('Opération Mincemeat', 'fr')."""
    from urllib.parse import unquote
    m = re.match(r"https?://(\w+)\.wikipedia\.org/wiki/(.+)", url or "")
    return (unquote(m.group(2)).replace("_", " "), m.group(1)) if m else None


def archive_pool(facts: dict, max_items: int = 24) -> list[dict]:
    """Banque d'archives d'un sujet, AVANT l'écriture : images des articles lus pour les faits (fr + en),
    puis recherches Commons de la vérification. Le rédacteur choisit dedans plan par plan (« a3 »)."""
    seen, pool = set(), []

    def add(infos, k=99):
        for i in infos[:k]:
            key = i["fichier"].split(":", 1)[-1].casefold()
            if key in seen or i["url"] in seen:
                continue
            seen.update((key, i["url"]))
            pool.append(i)
    titles = [t for t in (title_from_url(s.get("url", "")) for s in facts.get("sources") or []) if t]
    for t, lang in titles:
        add(article_images(t, lang))
        other = "en" if lang == "fr" else "fr"     # l'article dans l'autre langue a souvent d'autres images
        ll_ = _get(f"https://{lang}.wikipedia.org/w/api.php", {"action": "query", "prop": "langlinks", "titles": t,
                                                                "lllang": other, "redirects": 1})
        ll = ((ll_.get("query", {}).get("pages") or [{}])[0].get("langlinks") or [{}])[0].get("title")
        if ll and (other, ll) not in {(lg, x) for x, lg in titles}:
            add(article_images(ll, other))
        if len(pool) >= max_items:
            break
    for q in facts.get("archives") or []:
        if len(pool) >= max_items:
            break
        add(commons_search(q, 6), 4)
    for i, info in enumerate(pool[:max_items]):
        info["id"] = f"a{i + 1}"
    return pool[:max_items]


def pool_for_prompt(pool: list[dict]) -> str:
    """Résumé court de la banque pour le rédacteur (nom de fichier + description + orientation)."""
    lines = []
    for i in pool:
        name = re.sub(r"\.(jpe?g|png|tiff?|webp)$", "", i["fichier"].split(":", 1)[-1], flags=re.I)
        ori = "paysage" if (i.get("w") or 1) > (i.get("h") or 1) * 1.15 else "portrait"
        desc = i.get("description") or ""
        lines.append(f"{i['id']} : {name[:70]}" + (f" — {desc[:110]}" if desc else "") + f" ({ori})")
    return "\n".join(lines)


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
