"""Appels Gemini (niveau gratuit) avec cache disque, réponse JSON, quotas et repli entre modèles."""
from __future__ import annotations

import hashlib
import json
import re
import time

import requests

from .core import CFG, DATA, log, read_json, secret, spend, write_json

CACHE = DATA / "llm_cache"
CACHE.mkdir(exist_ok=True)
_last_call = [0.0]


class LLMError(Exception):
    pass


def _extract_json(text: str):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=0)
    return json.loads(text[start:])


def ask(prompt: str, *, run=None, grounded: bool = False, temperature: float = 0.9, use_cache=True) -> dict:
    """Envoie un prompt, renvoie un objet JSON. grounded=True active la recherche Google (vérif des faits)."""
    key = secret("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY manquante (voir docs/API_CONFIGURATION.md)")
    h = hashlib.sha1(f"{grounded}|{temperature}|{prompt}".encode()).hexdigest()
    cpath = CACHE / f"{h}.json"
    if use_cache and cpath.exists():
        return read_json(cpath, {})
    if run is not None:
        if run.d["llm_calls"] >= CFG["llm"]["max_appels_par_video"]:
            raise LLMError("Plafond d'appels IA atteint pour cette vidéo (protection quota).")
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature}}
    if grounded:
        body["tools"] = [{"google_search": {}}]
    else:
        body["generationConfig"]["responseMimeType"] = "application/json"
    last_err = None
    for model in CFG["llm"]["modeles"]:
        for attempt in range(3):
            wait = CFG["llm"]["pause_entre_appels_s"] - (time.time() - _last_call[0])
            if wait > 0:
                time.sleep(wait)
            _last_call[0] = time.time()
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                    json=body, timeout=120)
            except requests.RequestException as e:
                last_err = str(e)
                continue
            if r.status_code == 429 or r.status_code >= 500:
                last_err = f"{model} {r.status_code}"
                time.sleep(20 * (attempt + 1))
                continue
            if r.status_code != 200:
                last_err = f"{model} {r.status_code}: {r.text[:300]}"
                break  # modèle indisponible -> suivant
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts)
                data = _extract_json(text)
            except Exception as e:
                last_err = f"réponse illisible: {e}"
                continue
            spend("gemini", 0.0)
            if run is not None:
                run.d["llm_calls"] += 1
                run.save()
            write_json(cpath, data)
            return data
        log.warning("Modèle %s indisponible: %s", model, last_err)
    raise LLMError(f"Aucun modèle Gemini n'a répondu: {last_err}")
