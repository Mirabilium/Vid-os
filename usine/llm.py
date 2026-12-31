"""Appels Gemini (niveau gratuit) avec cache disque, réponse JSON, quotas et repli entre modèles."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import time

import requests

from .core import CFG, DATA, log, read_json, secret, spend, write_json

CACHE = DATA / "llm_cache"
CACHE.mkdir(exist_ok=True)
_last_call = [0.0]
# La recherche Google (grounding) n'existe pas sur le niveau gratuit de Gemini :
# si elle est refusée une fois, on la coupe pour tout le run et on vérifie sans.
_grounding_ok = [True]


class LLMError(Exception):
    pass


def _extract_json(text: str):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=0)
    return json.loads(text[start:])


def _objet(data, prompt: str):
    """Les petits modèles renvoient parfois la liste seule au lieu de {"cle": [liste]} : on remet l'objet attendu."""
    if isinstance(data, list):
        m = re.search(r'JSON\s*:?\s*\{\s*"(\w+)"\s*:', prompt)
        cle = m.group(1) if m else None
        if data and isinstance(data[0], dict) and (len(data) == 1 and (cle is None or cle in data[0])):
            return data[0]
        if cle:
            return {cle: data}
    if not isinstance(data, dict):
        raise ValueError(f"objet JSON attendu, reçu {type(data).__name__}")
    return data


def _thumb(path: str, largeur: int = 512) -> bytes:
    """Miniature JPEG (512 px de large par défaut) pour l'envoyer à Gemini sans gaspiller de quota."""
    import subprocess
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", f"scale={largeur}:-2", "-frames:v", "1",
                        "-q:v", "4", "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise LLMError(f"miniature impossible : {path}")
    return r.stdout


def _jour() -> str:
    """Jour de quota Gemini : remis à zéro à minuit, heure du Pacifique (9 h à Paris)."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()


def _epuises() -> list[str]:
    d = read_json(CACHE.parent / "quota.json", {})
    return d.get("modeles", []) if d.get("jour") == _jour() else []


def _epuiser(model: str):
    """Quota du jour atteint : ce modèle n'est plus appelé jusqu'à demain, par aucun run (fini les minutes d'attente pour rien)."""
    write_json(CACHE.parent / "quota.json", {"jour": _jour(), "modeles": sorted(set(_epuises()) | {model})})


_ko: dict[str, int] = {}   # échecs (délai dépassé / 5xx) par modèle pendant ce run


def ask(prompt: str, *, run=None, grounded: bool = False, temperature: float = 0.9, use_cache=True,
        images: list[str] | None = None, timeout: int = 90, leger: bool = False, langue: bool = True,
        video: str | None = None, fps: float = 1.0, largeur: int = 512) -> dict:
    """Envoie un prompt (+ images éventuelles), renvoie un objet JSON.
    grounded=True active la recherche Google (vérif des faits).
    leger=True : tâche simple, on garde le petit quota des meilleurs modèles pour écrire et juger.
    video : adresse d'une vidéo YouTube PUBLIQUE, regardée par Gemini lui-même (image et son ; rien n'est téléchargé ici). 8 h par jour en gratuit.
    langue=False : n'impose pas l'anglais (réponse dans la langue du commentaire)."""
    from .lang import directive
    prompt = prompt + (directive() if langue else "")          # langue des vidéos (anglais) : règle ajoutée à chaque appel
    key = secret("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY manquante (voir docs/API_CONFIGURATION.md)")
    img_parts = []
    for ip in images or []:
        b = _thumb(ip, largeur)
        img_parts.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(b).decode()}})
    ih = hashlib.sha1("".join(p["inlineData"]["data"] for p in img_parts).encode()).hexdigest()
    if video:
        img_parts.append({"fileData": {"fileUri": video}, "videoMetadata": {"fps": fps}})
        ih += video
    # vidéos courtes : la mémoire ne sert qu'à reprendre LE MÊME essai. Partagée entre essais, elle resservait l'idée déjà refusée
    # (22/12/2026 : 35 refus pour 12 sujets seulement).
    essai = run.id if run is not None and run.d.get("foot") else ""
    h = hashlib.sha1(f"{grounded}|{temperature}|{prompt}|{ih}{essai}".encode()).hexdigest()
    cpath = CACHE / f"{h}.json"
    if use_cache and cpath.exists():
        try:
            return _objet(read_json(cpath, {}), prompt)
        except ValueError:
            pass
    if run is not None:
        if run.d["llm_calls"] >= CFG["llm"]["max_appels_par_video"]:
            raise LLMError("Plafond d'appels IA atteint pour cette vidéo (protection quota).")
    from . import quotas
    try:
        quotas.compter()                                   # chaque chaîne a sa part ; Mirabilium passe d'abord
    except quotas.Plafond as e:
        raise LLMError(str(e)) from e
    def build_body(with_search: bool) -> dict:
        b = {"contents": [{"role": "user", "parts": [{"text": prompt}] + img_parts}],
             "generationConfig": {"temperature": temperature, **({"mediaResolution": "MEDIA_RESOLUTION_LOW"} if video else {})}}
        if with_search:
            b["tools"] = [{"google_search": {}}]
        else:
            b["generationConfig"]["responseMimeType"] = "application/json"
        return b

    use_search = grounded and _grounding_ok[0] and CFG["llm"].get("recherche_web", False)
    body = build_body(use_search)
    last_err = None
    ordre = list(CFG["llm"]["modeles"])
    if leger:
        ordre.sort(key=lambda m: "lite" not in m)
    fini = _epuises()
    for model in ordre:
        if model in fini:
            last_err = last_err or f"{model} : quota du jour atteint"
            continue
        if _ko.get(model, 0) >= 2:
            continue   # modèle en panne (2 échecs d'affilée dans ce run) : on passe directement au suivant
        attempt = 0
        while attempt < 3:
            attempt += 1
            wait = CFG["llm"]["pause_entre_appels_s"] - (time.time() - _last_call[0])
            if wait > 0:
                time.sleep(wait)
            _last_call[0] = time.time()
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                    json=body, timeout=timeout)
            except requests.RequestException as e:
                last_err = str(e)
                _ko[model] = _ko.get(model, 0) + 1
                break    # délai dépassé : inutile de réattendre 2 min sur le même modèle
            if r.status_code != 200 and use_search:
                # recherche refusée (niveau gratuit) -> on la coupe et on réessaie tout de suite sans
                log.warning("Recherche Google refusée (%s) -> vérification sans recherche", r.status_code)
                _grounding_ok[0] = False
                use_search = False
                body = build_body(False)
                attempt -= 1
                continue
            if r.status_code == 429:
                detail = r.text[:400]
                last_err = f"{model} 429: {detail}"
                log.warning("Quota Gemini %s: %s", model, detail)
                if "limit: 0" in r.text or "PerDay" in r.text:
                    _epuiser(model)
                    break  # plus de quota sur ce modèle aujourd'hui -> modèle suivant, tout de suite
                if attempt >= 2:
                    break
                m = re.search(r'"retryDelay":\s*"(\d+)', r.text)
                time.sleep(min(60, int(m.group(1)) + 2) if m else 25)
                continue
            if r.status_code >= 500:
                last_err = f"{model} {r.status_code}"
                if attempt >= 2:
                    _ko[model] = _ko.get(model, 0) + 1
                    break
                time.sleep(8)
                continue
            if r.status_code != 200:
                last_err = f"{model} {r.status_code}: {r.text[:300]}"
                break  # modèle indisponible -> suivant
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts)
                data = _objet(_extract_json(text), prompt)
            except Exception as e:
                last_err = f"réponse illisible: {e}"
                continue
            _ko[model] = 0
            spend("gemini", 0.0)
            if run is not None:
                run.d["llm_calls"] += 1
                run.save()
            write_json(cpath, data)
            return data
        log.warning("Modèle %s indisponible: %s", model, last_err)
    raise LLMError(f"Aucun modèle Gemini n'a répondu: {last_err}")
