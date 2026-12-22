"""Voix des vidéos longues : une seule voix humaine du début à la fin, débit de YouTubeur, silences resserrés.

Ordre : Gemini 3.8 Flash TTS → 3.8 Flash-Lite TTS (gratuits, 10 appels/jour chacun) → Kokoro (libre, Apache 2.0, calculé sur la machine :
ne coupe jamais). Un moteur qui échoue en route est abandonné pour TOUTE la vidéo : jamais deux voix différentes.
Plusieurs chapitres par appel (quota), puis découpe aux silences grâce aux mots horodatés.
"""
from __future__ import annotations

import base64
import json
import re
import time
from pathlib import Path

import numpy as np
import requests

from . import voice
from .core import CFG, log, secret

SR = 24000
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def _cfg() -> dict:
    return CFG.get("foot_long", {}).get("voix_humaine", {})


def _lire(path: Path) -> np.ndarray:
    return np.frombuffer(voice._decode_pcm(path), np.int16)


def gemini(texte: str, modele: str, voix: str, style: str, out: Path) -> bool:
    """API « interactions » : le texte est lu mot pour mot, le jeu passe par speech_metadata.style."""
    key = secret("GEMINI_API_KEY")
    if not key:
        return False
    corps = {"model": modele, "input": [{"type": "user_input", "content": [{"type": "text", "text": texte, "annotations": [{"type": "speech_metadata", "style": style}]}]}],
             "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voix}]}}
    for essai in range(4):
        try:
            r = requests.post("https://generativelanguage.googleapis.com/v1beta/interactions", headers={"x-goog-api-key": key}, json=corps, timeout=420)
        except requests.RequestException as e:
            log.warning("Voix %s : %s", modele, str(e)[:160])
            time.sleep(10)
            continue
        if r.status_code == 429 and "PerDay" not in r.text and "per_day" not in r.text and "limit: 0" not in r.text:
            time.sleep(35)                                   # limite par minute (3 appels, 10 000 jetons) : on patiente
            continue
        if r.status_code >= 500:
            time.sleep(12)
            continue
        if r.status_code != 200:
            log.warning("Voix %s refusée : %s %s", modele, r.status_code, r.text[:300])
            return False
        try:
            blocs = [c for s in r.json().get("steps", []) if s.get("type") == "model_output" for c in s.get("content", []) if c.get("type") == "audio"]
            out.write_bytes(base64.b64decode(blocs[-1]["data"]))
            if voice._probe_duration(out) > 1:
                return True
        except Exception as e:
            log.warning("Voix %s : réponse sans audio (%s)", modele, str(e)[:160])
    return False


_K = [None]


def kokoro(texte: str, voix: str, vitesse: float, out: Path) -> bool:
    from kokoro_onnx import Kokoro
    if _K[0] is None:
        d = Path.home() / ".cache" / "kokoro"
        d.mkdir(parents=True, exist_ok=True)
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            if not (d / f).exists():
                r = requests.get(KOKORO + f, timeout=600)
                r.raise_for_status()
                (d / f).write_bytes(r.content)
        _K[0] = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))
    morceaux, rng, reperes, t = [], np.random.default_rng(len(texte)), [], 0.0
    for ph in voice._sentences(texte):
        a, sr = _K[0].create(ph, voice=voix, speed=vitesse * float(rng.uniform(0.97, 1.05)), lang="en-gb" if voix[0] == "b" else "en-us")
        blanc = 0.30 if ph[-1] in "?!" else 0.20
        plein = np.flatnonzero(np.abs(a) > 0.02)
        d0, d1 = (plein[0] / sr, plein[-1] / sr) if len(plein) else (0.0, len(a) / sr)
        reperes.append({"t": ph, "s": t + d0, "e": t + d1})      # phrase exacte : secours si whisper ne répond pas
        morceaux += [a, np.zeros(int(sr * blanc), np.float32)]
        t += len(a) / sr + blanc
    x = np.concatenate(morceaux)
    voice._write_wav(out, (np.clip(x, -1, 1) * 32000).astype(np.int16).tobytes(), SR)
    out.with_suffix(".json").write_text(json.dumps(reperes))
    return True


def _entendre(raw: Path) -> list[dict]:
    try:
        return voice._whisper_words(raw)
    except Exception as e:
        if not raw.with_suffix(".json").exists():
            raise
        log.warning("whisper indisponible (%s) : repères par phrase", str(e)[:100])
        out = []
        for ph in json.loads(raw.with_suffix(".json").read_text()):
            js = _jetons(ph["t"])
            tot, t = sum(len(j) + 2 for j in js) or 1, ph["s"]
            for j in js:
                d = (ph["e"] - ph["s"]) * (len(j) + 2) / tot
                out.append({"w": j, "s": t, "e": t + d * 0.95})
                t += d
        return out


def serrer(x: np.ndarray, mots: list[dict], maxi: float) -> tuple[np.ndarray, list[dict]]:
    """Montage « jump cut » : tout silence plus long que `maxi` est raccourci (seulement là où c'est vraiment silencieux)."""
    if not mots:
        return x, mots
    coupes, niveau = [], np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1
    for a, b in zip(mots, mots[1:]):
        trop = (b["s"] - a["e"]) - maxi
        if trop < 0.08:
            continue
        m = (a["e"] + b["s"]) / 2
        i, j = int((m - trop / 2) * SR), int((m + trop / 2) * SR)
        if j > i and np.sqrt(np.mean(x[i:j].astype(np.float64) ** 2)) < 0.16 * niveau:
            coupes.append((i, j))
    if not coupes:
        return x, mots
    bouts, k, dec, sortie, c = [], 0, 0.0, [], 0
    f = int(0.006 * SR)
    for i, j in coupes:
        seg = x[k:i].astype(np.float32).copy()
        if len(seg) > 2 * f:
            seg[-f:] *= np.linspace(1, 0, f)
            seg[:f] *= np.linspace(0, 1, f) if k else 1
        bouts.append(seg)
        k = j
    seg = x[k:].astype(np.float32).copy()
    seg[:f] *= np.linspace(0, 1, f)
    bouts.append(seg)
    for w in mots:
        while c < len(coupes) and coupes[c][1] / SR <= w["s"] + 0.02:
            dec += (coupes[c][1] - coupes[c][0]) / SR
            c += 1
        sortie.append({**w, "s": round(w["s"] - dec, 3), "e": round(w["e"] - dec, 3)})
    return np.concatenate(bouts).astype(np.int16), sortie


def _jetons(t: str) -> list[str]:
    return [x for x in (re.sub(r"^[^\w]+|[^\w]+$", "", y) for y in t.split()) if x]


def _decouper(raw: Path, textes: list[str], maxi: float) -> list[tuple[np.ndarray, list[dict]]] | None:
    x, dur = _lire(raw), voice._probe_duration(raw)
    entendus = _entendre(raw)
    mots, ok = voice._retime(" ".join(textes), entendus, dur)
    debit = len(mots) / max(1.0, dur)
    log.info("Voix : %.0f s, %.2f mots/s, %.0f %% du texte reconnu", dur, debit, ok * 100)
    if ok < 0.8 or not 1.5 < debit < 4.6 or len(entendus) > len(mots) * 1.2 + 8:     # texte sauté, consigne lue à voix haute…
        return None
    out, k, a = [], 0, 0.0
    for i, t in enumerate(textes):
        n = len(_jetons(t))
        m = mots[k:k + n]
        k += n
        fin = dur if i == len(textes) - 1 else (m[-1]["e"] + mots[k]["s"]) / 2
        i0, i1 = int(max(a, m[0]["s"] - 0.12) * SR), int(min(fin, m[-1]["e"] + 0.30) * SR)
        out.append(serrer(x[i0:i1], [{**w, "s": max(0.0, w["s"] - i0 / SR), "e": w["e"] - i0 / SR} for w in m], maxi))
        a = fin
    return out


def narrer(textes: list[str], d: Path, tag: str) -> list[dict] | None:
    """Une entrée par chapitre : {'audio','words','duration','moteur'}. None si aucun moteur humain ne répond (edge-tts prendra le relais)."""
    c, maxi = _cfg(), float(_cfg().get("silence_max_s", 0.34))
    groupes, cur = [], []
    for i, t in enumerate(textes):
        if cur and sum(len(textes[j].split()) for j in cur) + len(t.split()) > int(c.get("mots_par_appel", 480)):
            groupes.append(cur)
            cur = []
        cur.append(i)
    groupes.append(cur)
    moteurs = [("gemini", m) for m in c.get("modeles", [])] + [("kokoro", c.get("kokoro_voix", "am_michael"))]
    for genre, nom in moteurs:
        res: dict[int, tuple] = {}
        try:
            for g, ids in enumerate(groupes):
                for essai in range(2):
                    raw = d / f"{tag}.{genre}.{re.sub(r'[^a-z0-9]', '', nom)}.{g}.{essai}.wav"
                    if genre == "gemini":
                        ok = gemini("\n\n".join(textes[i] for i in ids), nom, c.get("voix", "Puck"), c.get("style", ""), raw)
                    else:
                        ok = kokoro(" ".join(textes[i] for i in ids), nom, float(c.get("kokoro_vitesse", 1.1)), raw)
                    p = _decouper(raw, [textes[i] for i in ids], maxi) if ok else None
                    if p:
                        res.update(zip(ids, p))
                        break
                    if not ok:
                        break
                else:
                    p = None
                if not p:
                    raise RuntimeError(f"groupe {g + 1}/{len(groupes)} raté")
        except Exception as e:
            log.warning("Voix %s abandonnée pour toute la vidéo : %s", nom, str(e)[:200])
            continue
        out = []
        for i in range(len(textes)):
            x, mots = res[i]
            brut = d / f"{tag}-s{i}.brut.wav"
            voice._write_wav(brut, x.tobytes(), SR)
            a = voice._master(brut, d / f"{tag}-s{i}.voix.wav")
            out.append({"audio": str(a), "words": mots, "duration": voice._probe_duration(a), "offline": False, "moteur": f"{genre}:{nom}"})
        log.info("Voix de la vidéo : %s (%s)", nom, genre)
        return out
    return None
