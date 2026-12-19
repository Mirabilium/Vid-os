"""Images d'illustration plein écran (9:16) : chaque passage de la narration montre ce qui est dit.

Fournisseurs (config.yaml > images.fournisseurs) :
- pollinations : API gen.pollinations.ai avec POLLINATIONS_KEY (crédit "pollen" gratuit quotidien).
                 Modèles essayés dans l'ordre de images.modeles (z-image-turbo = photoréaliste, peu cher).
- gemini       : payant (~0,04 $/image), seulement si images.gemini_payant: true.
Images en cache (même prompt + modèle = jamais régénérée).
"""
from __future__ import annotations

import base64
import hashlib
import re
import time
import urllib.parse
from pathlib import Path

import requests

from . import sources
from .core import CFG, WORK, can_spend, log, secret, spend

CACHE = WORK / "img_cache"
CACHE.mkdir(parents=True, exist_ok=True)
_last = [0.0]
_blocked = {"pollinations": None}   # raison si le fournisseur est hors service pour ce run (crédit épuisé…)
_pause = [None]                     # écart imposé par Pollinations (ex. 1 image / 45 s en palier gratuit)
GEN_W, GEN_H = 1088, 1920           # vertical natif (multiples de 16, < 2,36 Mpx)

# Ajouté à chaque prompt : vise la photo "réelle", pas le rendu IA lisse et générique.
ANTI_SLOP = ("natural imperfections, realistic textures, true-to-life proportions, no text, no letters, "
             "no watermark, no logo, no frame, no border")


def _cfg():
    return CFG.get("images", {})


def _pollinations(prompt: str, seed: int, out: Path) -> bool:
    if _blocked["pollinations"]:
        return False
    key = secret("POLLINATIONS_KEY")
    q = urllib.parse.quote(prompt[:1500], safe="")
    if key:
        url, headers = f"https://gen.pollinations.ai/image/{q}", {"Authorization": f"Bearer {key}"}
        pause = float(_cfg().get("pause_s", 46))
        params = {"model": _cfg().get("modeles", "tongyi-mai/z-image-turbo,black-forest-labs/flux.1-schnell"),
                  "width": GEN_W, "height": GEN_H, "seed": seed}
    else:  # ancien accès anonyme (lent, filigrane possible) : dépannage seulement
        url, headers, pause = f"https://image.pollinations.ai/prompt/{q}", {}, 16
        params = {"model": "flux", "width": 768, "height": 1344, "seed": seed, "nologo": "true", "private": "true"}
    if _pause[0]:
        pause = max(pause, _pause[0])
    for attempt in range(4):
        wait = pause - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            r = requests.get(url, params=params, headers=headers, timeout=240)
        except requests.RequestException as e:
            log.warning("pollinations: %s", e)
            time.sleep(5 * (attempt + 1))
            continue
        ctype = r.headers.get("content-type", "")
        if r.status_code == 200 and ctype.startswith("image") and len(r.content) > 30000:
            out.write_bytes(r.content)
            spend("pollinations", 0.0)
            return True
        detail = r.text[:300] if not ctype.startswith("image") else "image trop petite"
        log.warning("pollinations %s: %s", r.status_code, detail)
        # 402 FREE_LIMIT = limite de cadence du palier gratuit (pas un crédit épuisé) : on attend et on réessaie
        m = re.search(r"every\s+(\d+)\s*s", detail)
        if r.status_code == 402 and ("FREE_LIMIT" in detail or m):
            pause = max(pause, (int(m.group(1)) if m else 45) + 3)
            _pause[0] = pause
            log.info("pollinations : cadence gratuite, pause %.0f s entre images", pause)
            continue
        if r.status_code in (401, 402, 403):
            _blocked["pollinations"] = (f"Pollinations {r.status_code} : "
                                        + ("crédit pollen épuisé" if r.status_code == 402 else "clé refusée")
                                        + f" ({detail[:120]})")
            return False
        ra = r.headers.get("Retry-After")
        time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else 8 * (attempt + 1))
    return False


def _gemini(prompt: str, out: Path) -> bool:
    ic = _cfg()
    key = secret("GEMINI_API_KEY")
    cost = ic.get("gemini_eur_par_image", 0.04)
    if not (ic.get("gemini_payant") and key and can_spend(cost)):
        return False
    body = {"contents": [{"role": "user", "parts": [{"text": f"{prompt}. Vertical 9:16 photo. Absolutely no text."}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16"}}}
    try:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/"
                          f"{ic.get('gemini_modele', 'gemini-2.5-flash-image')}:generateContent",
                          headers={"x-goog-api-key": key}, json=body, timeout=180)
        parts = r.json()["candidates"][0]["content"]["parts"]
        data = next(p["inlineData"]["data"] for p in parts if "inlineData" in p)
    except Exception as e:  # noqa: BLE001
        log.warning("gemini image: %s", e)
        return False
    out.write_bytes(base64.b64decode(data))
    spend("gemini_image", cost)
    return True


PROVIDERS = {"pollinations": lambda p, s, o: _pollinations(p, s, o), "gemini": lambda p, s, o: _gemini(p, o)}


def full_prompt(prompt: str, direction: str = "") -> str:
    style = direction or _cfg().get("style", "")
    return f"{prompt}. {style}. {ANTI_SLOP}"


def image_for(prompt: str, seed: int = 7, direction: str = "") -> Path | None:
    """Renvoie le chemin d'une image pour ce prompt, ou None."""
    full = full_prompt(prompt, direction)
    h = hashlib.sha1(f"{full}|{seed}|{_cfg().get('modeles', '')}|{GEN_W}x{GEN_H}".encode()).hexdigest()[:16]
    out = CACHE / f"{h}.img"
    if out.exists() and out.stat().st_size > 30000:
        return out
    for name in _cfg().get("fournisseurs", ["pollinations", "gemini"]):
        fn = PROVIDERS.get(name)
        if fn and fn(full, seed, out):
            return out
    return None


def fetch_all(visuals: dict[str, str], direction: str = "", seed0: int = 1000) -> dict[str, str]:
    """{id: prompt} -> {id: chemin}. Les images manquantes sont absentes du résultat."""
    res = {}
    for i, (vid, prompt) in enumerate(visuals.items()):
        p = image_for(prompt, seed=seed0 + i, direction=direction)
        if p:
            res[vid] = str(p)
        else:
            log.warning("Aucune image pour %s (%s)", vid, prompt[:60])
    return res


def provider_problem() -> str | None:
    return _blocked["pollinations"]


def watermark_risk() -> bool:
    """Vrai si les images viennent de Pollinations anonyme (filigrane possible)."""
    return not secret("POLLINATIONS_KEY") and "pollinations" in _cfg().get("fournisseurs", [])


# ------------------------------------------------------------------ archives réelles (Wikimedia Commons)
def fetch_archives(wanted: dict[str, str], pool_files: list[str] | None = None,
                   avoid: set[str] | None = None) -> dict[str, dict]:
    """{id: recherche Commons} -> {id: {"path", "credit", "page", "fichier"}}.

    Chaque id reçoit une photo différente (jamais deux fois la même). Les images principales des articles
    Wikipédia du sujet (pool_files) servent de candidates en plus de la recherche."""
    avoid = set(avoid or ())
    pool = []
    for f in pool_files or []:
        pool += sources.commons_file(f)
    out = {}
    for vid, query in wanted.items():
        cands = sources.commons_search(query, 8)
        # la recherche d'abord (plus précise), puis les images des articles
        for info in cands + pool:
            if info["url"] in avoid or info["page"] in avoid:
                continue
            path = sources.download(info)
            if path:
                avoid.update((info["url"], info["page"]))
                out[vid] = {"path": str(path), "credit": sources.credit(info), "page": info["page"],
                            "fichier": info["fichier"]}
                break
        else:
            log.warning("Aucune archive libre pour %s (%s)", vid, query)
    return out
