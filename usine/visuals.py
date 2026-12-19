"""Images d'illustration : chaque passage de la narration montre ce qui est dit.

Fournisseurs (dans l'ordre de config.yaml > images.fournisseurs) :
- pollinations : gratuit. Avec POLLINATIONS_KEY (compte gratuit) = pas de filigrane + limites plus larges.
                 Sans clé : 1 image / 15 s et filigrane possible -> on recadre fort, mais mieux vaut la clé.
- gemini       : payant (~0,04 $/image), seulement si images.gemini_payant: true (facturation Google activée).
Images en cache (même prompt = jamais régénérée). Si tout échoue, la vidéo garde l'animation seule
et la QA retire des points (la vidéo ne sera alors pas publiée).
"""
from __future__ import annotations

import base64
import hashlib
import time
import urllib.parse
from pathlib import Path

import requests

from .core import CFG, WORK, can_spend, log, secret, spend

CACHE = WORK / "img_cache"
CACHE.mkdir(parents=True, exist_ok=True)
_last = [0.0]

NEGATIVE = ("text, letters, words, caption, watermark, logo, signature, subtitles, blurry, deformed, "
            "extra fingers, low quality, gore, blood")


def _style() -> str:
    return CFG.get("images", {}).get(
        "style", "cinematic semi-realistic 3D illustration, soft volumetric light, rich colors, "
                 "dark moody background, sharp focus, subject centered, high detail")


def _pollinations(prompt: str, seed: int, out: Path) -> bool:
    key = secret("POLLINATIONS_KEY")
    W, H = 1024, 1120
    q = urllib.parse.quote(prompt[:900])
    params = {"model": "flux", "width": W, "height": H, "seed": seed, "nologo": "true",
              "private": "true", "enhance": "false", "negative_prompt": NEGATIVE}
    if key:
        url, headers = f"https://gen.pollinations.ai/image/{q}", {"Authorization": f"Bearer {key}"}
        pause = 3
    else:
        url, headers = f"https://image.pollinations.ai/prompt/{q}", {}
        pause = 16  # niveau anonyme : 1 requête / 15 s
    for attempt in range(3):
        wait = pause - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            r = requests.get(url, params=params, headers=headers, timeout=180)
        except requests.RequestException as e:
            log.warning("pollinations: %s", e)
            continue
        if r.status_code == 200 and r.headers.get("content-type", "").startswith("image") and len(r.content) > 20000:
            out.write_bytes(r.content)
            spend("pollinations", 0.0)
            return True
        log.warning("pollinations %s: %s", r.status_code, r.text[:200] if not r.headers.get(
            "content-type", "").startswith("image") else "image trop petite")
        time.sleep(10 * (attempt + 1))
    return False


def _gemini(prompt: str, out: Path) -> bool:
    ic = CFG.get("images", {})
    key = secret("GEMINI_API_KEY")
    cost = ic.get("gemini_eur_par_image", 0.04)
    if not (ic.get("gemini_payant") and key and can_spend(cost)):
        return False
    body = {"contents": [{"role": "user", "parts": [{"text": f"{prompt}. Vertical 4:5 image. Absolutely no text."}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "4:5"}}}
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


def image_for(prompt: str, seed: int = 7) -> Path | None:
    """Renvoie le chemin d'une image (PNG/JPG) pour ce prompt, ou None."""
    full = f"{prompt}, {_style()}, no text"
    h = hashlib.sha1(full.encode()).hexdigest()[:16]
    for ext in (".img",):
        p = CACHE / f"{h}{ext}"
        if p.exists() and p.stat().st_size > 20000:
            return p
    out = CACHE / f"{h}.img"
    for name in CFG.get("images", {}).get("fournisseurs", ["pollinations", "gemini"]):
        fn = PROVIDERS.get(name)
        if fn and fn(full, seed, out):
            return out
    return None


def fetch_all(visuals: dict[str, str]) -> dict[str, str]:
    """{id: prompt} -> {id: chemin}. Les images manquantes sont simplement absentes du résultat."""
    res = {}
    for i, (vid, prompt) in enumerate(visuals.items()):
        p = image_for(prompt, seed=1000 + i)
        if p:
            res[vid] = str(p)
        else:
            log.warning("Aucune image pour %s (%s)", vid, prompt[:60])
    return res


def watermark_risk() -> bool:
    """Vrai si les images viennent de Pollinations anonyme (filigrane possible)."""
    return not secret("POLLINATIONS_KEY") and "pollinations" in CFG.get("images", {}).get("fournisseurs", [])
