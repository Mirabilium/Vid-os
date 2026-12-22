"""Narration française naturelle + horodatage mot par mot pour les sous-titres.

Moteurs essayés dans l'ordre (config `voix.moteurs`) :
1. Gemini TTS : voix très naturelle, pilotée par une consigne de jeu (ton documentaire). Pas d'horodatage
   fourni -> on le retrouve avec faster-whisper (gratuit, CPU) puis on recale sur le texte exact du script
   (l'orthographe des sous-titres vient toujours du script, jamais de la transcription).
2. edge-tts (secours gratuit) : phrase par phrase, avec de vraies pauses et un débit/hauteur qui varie
   légèrement d'une phrase à l'autre -> beaucoup moins « robot » qu'un bloc lu d'une traite.
Les deux passent ensuite par un traitement studio (EQ chaleur, de-esser, compresseur, petite pièce).
"""
from __future__ import annotations

import asyncio
import base64
import difflib
import hashlib
import json
import re
import subprocess
import time
import unicodedata
import wave
from pathlib import Path

import requests

from .lang import LANG
from .core import CFG, can_spend, log, secret, spend

SR = 24000


def _vcfg() -> dict:
    return CFG.get("voix", {})


# ------------------------------------------------------------------ utilitaires audio
def _probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])


def _write_wav(path: Path, pcm: bytes, sr: int = SR):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(pcm)


def _decode_pcm(path: Path) -> bytes:
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[:200])
    return r.stdout


def _master(src: Path, dst: Path) -> Path:
    """Traitement « voix studio ». Ne décale pas le minutage (pas de changement de tempo)."""
    if not _vcfg().get("mastering", True):
        return src
    af = ("highpass=f=75,lowpass=f=13000,"
          "equalizer=f=170:t=q:w=0.9:g=2.2,equalizer=f=420:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.4:g=1.6,"
          "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2.5,"
          "aecho=0.85:0.45:24|41:0.10|0.06")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", af, "-ar", "48000", str(dst)],
                       capture_output=True)
    if r.returncode != 0:
        log.warning("Traitement voix ignoré : %s", r.stderr.decode()[:200])
        return src
    return dst


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?…])\s+", text.strip())
    return [p for p in parts if p.strip()]


# ------------------------------------------------------------------ 1. Gemini TTS
_TTS_KO: set[str] = set()   # modèles TTS en échec pendant ce run


def _gemini_tts(text: str, out_wav: Path, seed_key: str, consigne: str | None = None) -> bool:
    g = _vcfg().get("gemini", {})
    key = secret("GEMINI_API_KEY")
    if not key or not g:
        return False
    eur = g.get("eur_par_minute", 0.03) * (len(text.split()) / 2.6) / 60 if g.get("payant") else 0.0
    if eur and not can_spend(eur):
        log.warning("Gemini TTS : budget atteint -> voix de secours")
        return False
    voices = g.get("voix") or ["Charon"]
    voice = voices[int(hashlib.sha1(seed_key.encode()).hexdigest(), 16) % len(voices)]
    jeu = (consigne or "").strip()
    base = g.get("consigne", "").strip()
    if jeu:   # consigne de la catégorie (horreur, enquête…) + la règle « lis exactement le texte »
        base = f"{jeu} Lis exactement le texte suivant, sans rien ajouter ni retirer :"
    from .lang import tts
    prompt = f"{tts(base)}\n\n{text}"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for model in g.get("modeles", []):
        if model.startswith("gemini-3.8"):      # nouvelle API : le texte est lu mot pour mot, le jeu passe à part
            if model not in _TTS_KO:
                from .voixlongue import gemini as g38
                if g38(text, model, voice, g.get("style", ""), out_wav):
                    log.info("Voix Gemini %s (%s)", model, voice)
                    return True
                _TTS_KO.add(model)
            continue
        if model in _TTS_KO:
            continue                       # modèle déjà en échec dans ce run : on ne reperd pas de temps
        for attempt in range(2):
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                                  json=body, timeout=180)
            except requests.RequestException as e:
                log.warning("Gemini TTS %s : %s", model, e)
                _TTS_KO.add(model)
                break
            if r.status_code == 429:
                log.warning("Gemini TTS %s : quota (%s)", model, r.text[:200])
                if "limit: 0" in r.text or "PerDay" in r.text:
                    break
                time.sleep(25)
                continue
            if r.status_code >= 500:
                time.sleep(8)
                continue
            if r.status_code != 200:
                log.warning("Gemini TTS %s : %s %s", model, r.status_code, r.text[:200])
                _TTS_KO.add(model)
                break
            try:
                part = next(p for p in r.json()["candidates"][0]["content"]["parts"] if "inlineData" in p)
                pcm = base64.b64decode(part["inlineData"]["data"])
                m = re.search(r"rate=(\d+)", part["inlineData"].get("mimeType", ""))
                _write_wav(out_wav, pcm, int(m.group(1)) if m else SR)
            except Exception as e:
                try:
                    fin = r.json()["candidates"][0].get("finishReason")
                except Exception:
                    fin = r.text[:200]
                log.warning("Gemini TTS %s : réponse sans audio (%s, fin=%s)", model, e, fin)
                _TTS_KO.add(model)
                break
            if _probe_duration(out_wav) < 1.0:
                continue
            spend("gemini-tts", eur)
            log.info("Voix Gemini %s (%s)", model, voice)
            return True
    return False


_WHISPER = [None]


def _whisper_words(wav: Path) -> list[dict]:
    from faster_whisper import WhisperModel  # import tardif : seulement si Gemini a servi

    if _WHISPER[0] is None:
        _WHISPER[0] = WhisperModel(_vcfg().get("whisper_modele", "base"), device="cpu", compute_type="int8")
    import numpy as np
    # décodage par ffmpeg : le décodeur interne (PyAV) casse à chaque changement de version → sous-titres mal calés
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(wav), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True)
    son = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
    segs, _ = _WHISPER[0].transcribe(son, language=LANG, word_timestamps=True, beam_size=1,
                                     vad_filter=False, condition_on_previous_text=False)
    return [{"w": w.word.strip(), "s": w.start, "e": w.end} for sg in segs for w in (sg.words or [])]


def _key(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.casefold())
    return "".join(ch for ch in s if ch.isalnum())


def _pieces(tokens: list[str]) -> tuple[list[str], list[int]]:
    """Découpe aux tirets/apostrophes (sous-marin -> sous, marin) en gardant l'indice du mot d'origine."""
    keys, owner = [], []
    for i, t in enumerate(tokens):
        for p in re.split(r"[-'’]", t):
            k = _key(p)
            if k:
                keys.append(k)
                owner.append(i)
    return keys, owner


def _retime(text: str, heard: list[dict], duration: float) -> tuple[list[dict], float]:
    """Mots du SCRIPT avec les temps entendus. Renvoie (mots, part de mots retrouvés)."""
    toks = [t for t in (re.sub(r"^[^\w]+|[^\w]+$", "", x) for x in text.split()) if t]
    a, ao = _pieces(toks)
    b, bo = _pieces([h["w"] for h in heard])
    words = [{"w": t, "s": None, "e": None} for t in toks]
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            w, h = words[ao[blk.a + k]], heard[bo[blk.b + k]]
            w["s"] = h["s"] if w["s"] is None else min(w["s"], h["s"])
            w["e"] = h["e"] if w["e"] is None else max(w["e"], h["e"])
    hit = sum(1 for w in words if w["s"] is not None)
    # mots non retrouvés : répartis entre les voisins connus, au prorata de leur longueur
    i = 0
    while i < len(words):
        if words[i]["s"] is not None:
            i += 1
            continue
        j = i
        while j < len(words) and words[j]["s"] is None:
            j += 1
        t0 = words[i - 1]["e"] if i > 0 else 0.15
        t1 = words[j]["s"] if j < len(words) else max(t0 + 0.3 * (j - i), duration - 0.2)
        span = [len(w["w"]) + 2 for w in words[i:j]]
        tot, acc = sum(span), t0
        for w, L in zip(words[i:j], span):
            d = (t1 - t0) * L / tot
            w["s"], w["e"] = acc, acc + d * 0.9
            acc += d
        i = j
    return words, hit / max(1, len(words))


def _estimate_words(text: str, duration: float) -> list[dict]:
    """Dernier recours (whisper indisponible) : minutage au prorata des lettres et des pauses."""
    toks = text.split()
    w8 = [len(t) + 2 + (6 if t[-1] in ".!?" else 3 if t[-1] in ",;:" else 0) for t in toks]
    tot, t, out = sum(w8), 0.2, []
    for tok, w in zip(toks, w8):
        d = (duration - 0.4) * w / tot
        out.append({"w": re.sub(r"^[^\w]+|[^\w]+$", "", tok), "s": t, "e": t + d * 0.8})
        t += d
    return [w for w in out if w["w"]]


# ------------------------------------------------------------------ 2. edge-tts (secours)
async def _edge_chunk(text: str, voice: str, rate: str, pitch: str, mp3: Path):
    import edge_tts

    com = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({"w": chunk["text"], "s": chunk["offset"] / 1e7,
                              "e": (chunk["offset"] + chunk["duration"]) / 1e7})
    return words


def _pct(rate: str) -> int:
    m = re.match(r"([+-]?\d+)%", rate or "+0%")
    return int(m.group(1)) if m else 0


def _edge(text: str, voice: str, rate: str, out_dir: Path, name: str) -> tuple[Path, list[dict]] | None:
    base = _pct(rate)
    pcm, words, t = bytearray(), [], 0.0
    sents = _sentences(text)
    for k, sent in enumerate(sents):
        # accroche un peu plus posée, questions un peu plus hautes, petites variations sinon
        r = base - 4 if k == 0 else base + (2 if k % 3 == 1 else -1 if k % 3 == 2 else 0)
        pitch = "+3Hz" if sent.rstrip().endswith("?") else ("-3Hz" if k == 0 else "-1Hz")
        mp3 = out_dir / f"{name}.e{k}.mp3"
        ws = None
        essais = int(_vcfg().get("edge_essais", 12))
        for attempt in range(essais):               # service gratuit qui coupe souvent : on insiste, de plus en plus espacé
            if attempt:
                time.sleep(min(60, 2 * 2 ** min(attempt, 5)))
            if attempt == 6:                        # toujours refusée : réglages neutres, au cas où le débit gêne
                r, pitch = base, "+0Hz"
            try:
                ws = asyncio.run(asyncio.wait_for(_edge_chunk(sent, voice, f"{r:+d}%", pitch, mp3),
                                                  timeout=_vcfg().get("edge_timeout_s", 45)))
                if ws and mp3.stat().st_size > 500:
                    break
            except Exception as e:
                log.warning("edge-tts échec (%s/%s) « %s » : %s", attempt + 1, essais, sent[:40], str(e)[:120])
            ws = None
        if not ws:
            return None
        chunk = _decode_pcm(mp3)
        words += [{"w": w["w"], "s": w["s"] + t, "e": w["e"] + t} for w in ws]
        pause = 0.0 if k == len(sents) - 1 else (0.38 if sent.rstrip()[-1:] in "?!" else 0.30)
        pcm += chunk + b"\x00\x00" * int(pause * SR)
        t += len(chunk) / 2 / SR + pause
    raw = out_dir / f"{name}.edge.wav"
    _write_wav(raw, bytes(pcm))
    return raw, words


def _offline_fallback(text: str, wav: Path):
    """Mode hors-ligne (tests uniquement) : piste silencieuse + minutage estimé. Jamais publié (QA le bloque)."""
    words, t = [], 0.3
    for w in text.split():
        d = 0.12 + 0.055 * len(w)
        words.append({"w": w, "s": t, "e": t + d})
        t += d + (0.25 if w[-1] in ".!?" else 0.05)
    _write_wav(wav, b"\x00\x00" * int((t + 0.4) * SR))
    return words


# ------------------------------------------------------------------ point d'entrée
def narrate(text: str, voice: str, rate: str, out_dir: Path, name: str, consigne: str | None = None) -> dict:
    """Renvoie {'audio', 'words', 'duration', 'offline', 'moteur'}. Mis en cache."""
    cache = out_dir / f"{name}.voice.json"
    if cache.exists():
        return json.loads(cache.read_text())
    res = None
    for engine in _vcfg().get("moteurs", ["gemini", "edge"]):
        try:
            if engine == "gemini":
                raw = out_dir / f"{name}.gemini.wav"
                if not _gemini_tts(text, raw, out_dir.name, consigne):
                    continue
                dur = _probe_duration(raw)
                try:
                    words, ok = _retime(text, _whisper_words(raw), dur)
                except Exception as e:
                    log.warning("Horodatage whisper indisponible (%s) -> estimation", e)
                    words, ok = _estimate_words(text, dur), 1.0
                if ok < 0.5:   # la voix a ajouté/sauté du texte (ex. a lu la consigne) -> on n'utilise pas
                    log.warning("Voix Gemini rejetée : seulement %.0f %% du texte reconnu", ok * 100)
                    continue
                res = {"raw": raw, "words": words, "moteur": "gemini"}
            elif engine == "edge":
                got = _edge(text, voice, rate, out_dir, name)
                if not got:
                    continue
                res = {"raw": got[0], "words": got[1], "moteur": "edge"}
            if res:
                break
        except Exception as e:
            log.warning("Moteur voix %s en échec : %s", engine, e)
    if not res:
        wav = out_dir / f"{name}.wav"
        words = _offline_fallback(text, wav)
        out = {"audio": str(wav), "words": words, "duration": _probe_duration(wav), "offline": True, "moteur": "aucun"}
    else:
        audio = _master(res["raw"], out_dir / f"{name}.voice.wav")
        out = {"audio": str(audio), "words": res["words"], "duration": _probe_duration(audio), "offline": False,
               "moteur": res["moteur"]}
    cache.write_text(json.dumps(out, ensure_ascii=False))
    return out


def _norm(s: str) -> str:
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def align(words: list[dict], text: str) -> list[dict]:
    """Recolle la ponctuation du texte sur les mots horodatés (edge-tts la supprime).

    Ajoute à chaque mot : 'c' = position (caractère) dans le texte, 'p' = '.' (fin de phrase),
    ',' (pause courte) ou ''. Sert à couper les sous-titres et à caler les images.
    """
    low = text.casefold()
    i, n = 0, len(text)
    for w in words:
        target = _norm(w["w"])
        if not target:
            w["c"], w["p"] = i, ""
            continue
        # resynchronisation : chercher le début du mot dans les 60 caractères suivants
        j, start = i, None
        probe = i
        while probe < min(n, i + 60) and start is None:
            jj, kk = probe, 0
            while jj < n and kk < len(target):
                ch = low[jj]
                if ch.isalnum():
                    if ch != target[kk]:
                        break
                    kk += 1
                jj += 1
            if kk == len(target):
                start, j = probe, jj
            else:
                probe += 1
                while probe < n and not low[probe].isalnum():
                    probe += 1
        if start is None:  # mot introuvable (nombre lu autrement…) : on avance sans ponctuation
            w["c"], w["p"] = i, ""
            continue
        # ponctuation entre la fin de ce mot et le prochain caractère alphanumérique
        q = j
        while q < n and not text[q].isalnum():
            q += 1
        gap = text[j:q]
        w["c"] = start
        w["p"] = "." if any(ch in gap for ch in ".!?;:…") else ("," if any(ch in gap for ch in ",—–") else "")
        i = j
    return words
