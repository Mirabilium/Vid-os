"""Format CONVERSATION : deux « personnages » qui s'écrivent dans une messagerie (ex. « le foot en 2010 reçoit un
message du foot de 2026 »). Personnages = des époques, des objets, des lieux, des choses : JAMAIS une personne
réelle à qui on prêterait des paroles. Tout ce qui est présenté comme un fait vient des articles Wikipédia lus.

Commandes : CONVERSATION <sujet> (short 9:16, posté sur les 3 plateformes), LONG CONVERSATION <sujet> (16:9,
10 à 20 min, YouTube). Rendu : render3d/chat.html (2D, rapide). Voix : Gemini TTS à 2 voix en un appel, sinon
edge-tts message par message. Chaque message est découpé dans l'audio puis replacé avec un vrai temps de frappe.
"""
from __future__ import annotations

import json
import random
import subprocess
import uuid
import wave
from pathlib import Path

import numpy as np

from . import direction, notify, scriptlint, studio, writer
from . import lang
from .core import CFG, THEMES, Run, Stopped, fingerprint, log, recent_titles, used_topics
from .llm import LLMError, ask
from .qa import black_seconds, loudness, probe

C = CFG.get("conversation", {})
SR = 44100
DR = direction.D["conversation"]


# ------------------------------------------------------------------ éditorial
def plan_concepts(keyword: str, run) -> list[dict]:
    theme = THEMES.get(keyword, {})
    angle = theme.get("angle") or THEMES.get("CONVERSATION", {}).get("angle", "")
    sujet = "" if keyword in THEMES else f"Sujet imposé : {keyword}."
    prompt = f"""Tu es le rédacteur en chef d'une chaîne francophone de vidéos « conversation » : deux personnages
s'écrivent dans une messagerie, la vidéo montre l'écran du téléphone. Format viral : « Et si le foot de 2010 recevait
un message du foot de 2026 ? », « Ton téléphone de 2007 parle à ton téléphone de 2026 », « Paris en 1900 écrit à
Paris aujourd'hui ». Le choc des deux mondes fait rire et apprend des choses vraies.
{sujet} Angle : {angle}
Sujets déjà faits : {json.dumps(recent_titles(), ensure_ascii=False)}
Règles : les personnages sont des époques, des objets, des lieux, des domaines (jamais une personne réelle, vivante
ou morte, qui « parlerait »). L'hypothèse est assumée (« et si… »). Les faits échangés doivent être documentés
par Wikipédia (donne les articles). Choisis des sujets que les gens connaissent (foot, téléphones, jeux vidéo,
Internet, villes, prix, records…) : la reconnaissance fait la viralité.
Propose 5 concepts. JSON : {{"concepts":[{{"titre":"…","histoire":"le principe en 2 phrases",
"A":"personnage de gauche (celui qui reçoit le message, ex. Le foot en 2010)","B":"personnage de droite (ex. Le foot en 2026)",
"recherche_wikipedia":["article 1","article 2","article 3"],"premiere_phrase":"1er message (accroche)",
"potentiel_viral":0-10,"certitude_fait":0-10}}]}}"""
    data = ask(prompt, run=run, temperature=0.9)
    used = used_topics()
    cs = [c for c in data.get("concepts", []) if c.get("titre") and fingerprint(c["titre"]) not in used]
    cs.sort(key=lambda c: -(c.get("potentiel_viral", 0) * 0.6 + c.get("certitude_fait", 0) * 0.4))
    return cs


CHAT_GUIDE = """ÉCRITURE D'UNE CONVERSATION (c'est elle qui fait la vidéo) :
- B (à droite, c'est « nous ») écrit en premier : le 1er message est l'ACCROCHE (6 à 12 mots, intrigue immédiate).
- Messages COURTS comme de vrais SMS : 3 à 16 mots, parfois deux messages d'affilée du même personnage.
  Langage parlé, naturel, un peu de chambrage, des réactions (« attends quoi », « non… »), jamais vulgaire.
- Chaque échange apporte un FAIT vrai et précis (chiffre, nom, date) tiré des faits vérifiés, puis la réaction
  de l'autre (incrédulité, panique, fierté) : fait → réaction → fait plus fort. Ça monte jusqu'au dernier.
- L'hypothèse est assumée dès le début (« c'est toi en 2026 »). Aucune parole prêtée à une personne réelle :
  on parle DES gens, jamais À LEUR PLACE.
- "image" : identifiant d'un visuel (vraie photo Wikimedia Commons) envoyé comme une photo dans la conversation,
  au moment où il frappe (« regarde » + photo). 1 photo tous les 5-8 messages environ.
- "reaction" : un emoji posé sur le message (😂 😳 💀 🔥 😭 👀), sur 1 message sur 4 au plus.
- "systeme" (long format) : séparateur de chapitre centré, ex. « — LES SALAIRES — ».
- Fin : une chute qui fait rire ou réfléchir, puis une question au spectateur dans le dernier message."""


def write(concept: dict, facts: dict, run, fmt: str = "short", critique: str | None = None) -> dict:
    lo, hi = C.get("messages_short", [16, 26]) if fmt == "short" else C.get("messages_long", [170, 280])
    fix = f"\nCorrige impérativement :\n{critique}\n" if critique else ""
    base = f"""Conversation : « {facts.get('titre_histoire') or concept['titre']} »
Principe : {concept.get('histoire', '')}
Personnage A (gauche) : {concept.get('A')} — Personnage B (droite) : {concept.get('B')}
Faits vérifiés (seule matière autorisée pour les faits) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
Fun facts vérifiés : {json.dumps(facts.get('anecdotes', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}
Pistes d'archives (Wikimedia Commons) : {json.dumps(facts.get('archives', []), ensure_ascii=False)}
{CHAT_GUIDE}
{direction.TON}
{fix}"""
    if fmt == "short":
        prompt = base + f"""
Écris la conversation complète : {lo} à {hi} messages (≈ 45 à 70 secondes lus à voix haute).
JSON : {{"titre":"titre ≤ 60 car.","accroche_ecran":"2 à 5 mots en énorme au début",
"A":{{"nom":"…","avatar":"2 à 4 caractères (ex. 2010)","couleur":"#hex"}},"B":{{"nom":"…","avatar":"…","couleur":"#hex"}},
"visuels":{{"v1":{{"type":"archive","recherche":"english keywords","legende":"Lieu, année","montre":"…"}}}},
"messages":[{{"de":"B","texte":"…"}},{{"de":"A","texte":"…","reaction":"😳"}},{{"de":"B","texte":"regarde","image":"v1"}}],
"youtube":{{"titre":"…","description":"2 phrases","hashtags":["#…"]}},"tiktok":{{"description":"…","hashtags":["#…"]}},
"instagram":{{"description":"…","hashtags":["#…"]}}}}"""
        return normalize(ask(prompt, run=run, temperature=0.85, timeout=240))
    # long format : plan en chapitres, puis rédaction chapitre par chapitre (cohérence + longueur réelle)
    plan = ask(base + f"""
Prépare le PLAN d'une conversation YouTube de 10 à 20 minutes ({lo} à {hi} messages au total), en 6 à 10
chapitres qui montent en intensité (le plus fou à la fin). Pour chaque chapitre : titre court, faits utilisés,
nombre de messages.
JSON : {{"titres":["meilleur titre ≤ 60 car.","variante","variante"],"miniature":"2 à 4 mots","description":"3 phrases",
"premier_commentaire":"question au spectateur","tags":["…"],
"A":{{"nom":"…","avatar":"…","couleur":"#hex"}},"B":{{"nom":"…","avatar":"…","couleur":"#hex"}},
"chapitres":[{{"titre":"…","faits":["…"],"messages":25}}]}}""", run=run, temperature=0.7, timeout=240)
    chaps = [c for c in plan.get("chapitres", []) if isinstance(c, dict) and c.get("titre")]
    msgs, vis, tail = [], {}, ""
    for i, ch in enumerate(chaps):
        d = ask(base + f"""
Plan complet : {json.dumps([c['titre'] for c in chaps], ensure_ascii=False)}
Écris UNIQUEMENT le chapitre {i + 1} « {ch['titre']} » : {ch.get('messages', 25)} messages, avec ces faits :
{json.dumps(ch.get('faits', []), ensure_ascii=False)}
{f"Derniers messages du chapitre précédent (enchaîne naturellement) : {tail}" if tail else "C'est le début : 1er message = accroche."}
{"C'est le DERNIER chapitre : chute + question au spectateur." if i == len(chaps) - 1 else ""}
Identifiants de visuels de ce chapitre : c{i}_1, c{i}_2…
JSON : {{"visuels":{{"c{i}_1":{{"type":"archive","recherche":"…","legende":"…","montre":"…"}}}},
"messages":[{{"de":"B","texte":"…"}}]}}""", run=run, temperature=0.85, timeout=300)
        vis.update({k: v for k, v in (d.get("visuels") or {}).items() if isinstance(v, dict)})
        part = [m for m in d.get("messages", []) if isinstance(m, dict)]
        if part:
            msgs.append({"de": "systeme", "texte": f"— {ch['titre'].upper()} —"})
            msgs += part
            tail = json.dumps(part[-3:], ensure_ascii=False)
    titres = [t for t in plan.get("titres") or [] if isinstance(t, str)]
    return normalize({"titre": titres[0] if titres else concept["titre"], "titres": titres,
                      "miniature": plan.get("miniature", ""), "description": plan.get("description", ""),
                      "premier_commentaire": plan.get("premier_commentaire", ""), "tags": plan.get("tags", []),
                      "A": plan.get("A") or {}, "B": plan.get("B") or {}, "visuels": vis, "messages": msgs,
                      "accroche_ecran": ""})


def normalize(d: dict) -> dict:
    vis = writer.normalize_scripts({"visuels": d.get("visuels") or {}})["visuels"]
    vis = {k: v for k, v in vis.items() if v["type"] in ("archive", "reconstitution")}
    out = []
    for m in d.get("messages", []):
        if not isinstance(m, dict):
            continue
        de = m.get("de") if m.get("de") in ("A", "B", "systeme") else None
        txt = " ".join(str(m.get("texte") or "").split())
        img = m.get("image") if m.get("image") in vis else None
        if not de or (not txt and not img):
            continue
        out.append({"de": de, "texte": txt[:220], "image": img if de != "systeme" else None,
                    "reaction": str(m.get("reaction") or "")[:4] if de != "systeme" else ""})
    d["messages"], d["visuels"] = out, vis
    for side, default in (("A", "#e0a100"), ("B", "#2f7bff")):
        p = d.get(side) if isinstance(d.get(side), dict) else {}
        p.setdefault("nom", side)
        p["avatar"] = str(p.get("avatar") or p["nom"])[:4]
        p["couleur"] = p.get("couleur") if str(p.get("couleur", "")).startswith("#") else default
        d[side] = p
    d["narration"] = " ".join(m["texte"] for m in out if m["de"] != "systeme" and m["texte"])
    return d


def judge(script: dict, facts: dict, run) -> dict:
    light = [f"{m['de']}: {m['texte']}" for m in script["messages"] if m["texte"]]
    e = ask(f"""Tu es le contrôleur qualité ET le vérificateur de faits d'une chaîne de vidéos « conversation ».
Faits vérifiés (seule vérité admise) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
Fun facts vérifiés : {json.dumps(facts.get('anecdotes', []), ensure_ascii=False)}
Conversation : {json.dumps(light[:320], ensure_ascii=False)}
Évalue sans indulgence :
- accroche (0-20) : le 1er message donne-t-il envie de rester ?
- scenario (0-20) : ça monte, chaque échange apporte un fait vrai et une réaction drôle ou forte, rythme de SMS,
  zéro remplissage, chute réussie.
- originalite (0-5).
- affirmations_non_sourcees : messages qui affirment un fait ABSENT des faits vérifiés (hors cadre hypothétique
  annoncé et hors réactions/blagues). [] si tout est sourcé.
- parole_pretee : true si une personne réelle « parle » ou se voit prêter des paroles.
- orthographe_ok, contenu_interdit (bool), critique.
JSON : {{"accroche":0,"scenario":0,"originalite":0,"affirmations_non_sourcees":[],"parole_pretee":false,
"orthographe_ok":true,"contenu_interdit":false,"critique":"…"}}""", run=run, temperature=0.2, use_cache=False,
            timeout=240)
    bad = e.get("affirmations_non_sourcees") or []
    if bad:
        e["critique"] = (e.get("critique", "") + " ; À SUPPRIMER (non sourcé) : " + " | ".join(bad))[:2500]
    if e.get("parole_pretee"):
        e["contenu_interdit"] = True
        e["critique"] = e.get("critique", "") + " ; une personne réelle se voit prêter des paroles : interdit."
    res = scriptlint.lint([m["texte"] for m in script["messages"] if m["texte"] and m["de"] != "systeme"], "short")
    res["conseils"] = [c for c in res["conseils"] if "phrase trop longue" not in c]
    res["graves"] = [g for g in res["graves"] if not g.startswith("accroche trop lente")]   # SMS : autre logique
    if res["graves"] or res["conseils"]:
        e["scenario"] = max(0, int(e.get("scenario", 0) or 0) - scriptlint.penalty(res))
        e["critique"] = (e.get("critique", "") + " ; RELECTURE : " + scriptlint.as_critique(res))[:2500]
    return e


# ------------------------------------------------------------------ voix à deux
def _pcm(path: Path) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32)


def _gemini_dialogue(lines: list[tuple[str, str]], out: Path, voix=None, consigne=None) -> bool:
    """Un seul appel Gemini TTS pour un bloc de répliques (2 voix)."""
    import base64
    import re
    import requests
    from .core import secret
    g = CFG["voix"].get("gemini", {})
    key = secret("GEMINI_API_KEY")
    if not key:
        return False
    names = {"A": "Alex", "B": "Sam"}
    va, vb = voix or C.get("voix_gemini", ["Puck", "Charon"])
    text = "\n".join(f"{names[s]}: {t}" for s, t in lines)
    if lang.en():
        prompt = (f"Alex and Sam read the following messages in ENGLISH with natural American accents, exactly as "
                  f"written, adding and removing nothing, with short pauses between messages. Performance direction "
                  f"(in French): {consigne or DR['voix']}\n\n{text}")
    else:
        prompt = (f"{consigne or DR['voix']} Alex et Sam lisent exactement les messages suivants, sans rien ajouter ni retirer, "
                  f"avec de courtes pauses entre les messages :\n\n{text}")
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {
                "speakerVoiceConfigs": [
                    {"speaker": "Alex", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": va}}},
                    {"speaker": "Sam", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": vb}}}]}}}}
    for model in g.get("modeles", []):
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body,
                              timeout=300)
        except requests.RequestException as e:
            log.warning("Gemini TTS dialogue %s : %s", model, e)
            continue
        if r.status_code != 200:
            log.warning("Gemini TTS dialogue %s : %s %s", model, r.status_code, r.text[:160])
            continue
        try:
            part = next(p for p in r.json()["candidates"][0]["content"]["parts"] if "inlineData" in p)
            pcm = base64.b64decode(part["inlineData"]["data"])
            m = re.search(r"rate=(\d+)", part["inlineData"].get("mimeType", ""))
            with wave.open(str(out), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(int(m.group(1)) if m else 24000)
                w.writeframes(pcm)
            return True
        except Exception as e:
            log.warning("Gemini TTS dialogue : réponse illisible (%s)", e)
    return False


def _split_gemini(lines, wav: Path) -> list[np.ndarray] | None:
    """Découpe l'audio Gemini en un morceau par réplique (horodatage whisper recalé sur le texte)."""
    from .voice import _retime, _whisper_words
    text = " ".join(t for _, t in lines)
    audio = _pcm(wav)
    words, ok = _retime(text, _whisper_words(wav), len(audio) / SR)
    if ok < 0.6:
        log.warning("Dialogue Gemini rejeté (%.0f %% reconnu)", ok * 100)
        return None
    bounds, pos = [], 0
    for _, t in lines:
        bounds.append((pos, pos + len(t)))
        pos += len(t) + 1
    spans = []
    for c0, c1 in bounds:
        ws = [w for w in words if c0 <= w.get("c", -1) < c1]
        if not ws:
            return None
        spans.append([ws[0]["s"], ws[-1]["e"]])
    cuts = [0.0] + [(a[1] + b[0]) / 2 for a, b in zip(spans, spans[1:])] + [len(audio) / SR]
    clips = [audio[int(cuts[i] * SR):int(cuts[i + 1] * SR)] for i in range(len(lines))]
    per = []                                       # mots de chaque réplique, minutés depuis le début du morceau
    for i, (c0, c1) in enumerate(bounds):
        per.append([{"w": w["w"], "s": w["s"] - cuts[i], "e": w["e"] - cuts[i]} for w in words if c0 <= w.get("c", -1) < c1])
    _split_gemini.words = per
    return clips


def voices(script: dict, out_dir: Path, tag: str, voix_gemini=None, voix_edge=None, consigne=None):
    """Un morceau audio par message (None pour les messages sans texte / système). Les mots minutés de chaque
    morceau sont dans voices.words (sous-titres mot à mot du format DUO)."""
    from .voice import _edge, _master
    idx = [i for i, m in enumerate(script["messages"]) if m["de"] in ("A", "B") and m["texte"]]
    clips: list[np.ndarray | None] = [None] * len(script["messages"])
    voices.words = [[] for _ in script["messages"]]
    engine = "aucun"
    if "gemini" in CFG["voix"].get("moteurs", []):
        ok = True
        for b0 in range(0, len(idx), C.get("repliques_par_appel", 24)):
            grp = idx[b0:b0 + C.get("repliques_par_appel", 24)]
            lines = [(script["messages"][i]["de"], script["messages"][i]["texte"]) for i in grp]
            raw = out_dir / f"{tag}-dlg{b0}.wav"
            try:
                parts = _split_gemini(lines, raw) if (raw.exists() or _gemini_dialogue(lines, raw, voix_gemini, consigne)) else None
            except Exception as e:
                log.warning("Dialogue Gemini : %s", e)
                parts = None
            if not parts:
                ok = False
                break
            for i, p, ws in zip(grp, parts, _split_gemini.words):
                clips[i] = p
                voices.words[i] = ws
        if ok and idx:
            engine = "gemini"
    if engine != "gemini":
        va, vb = voix_edge or C.get("voix_edge", ["en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural"])
        for i in idx:
            m = script["messages"][i]
            got = _edge(m["texte"], va if m["de"] == "A" else vb, "+4%", out_dir, f"{tag}-m{i}")
            if not got:
                return [None] * len(script["messages"]), "aucun"
            clips[i] = _pcm(_master(got[0], out_dir / f"{tag}-m{i}.master.wav"))
            voices.words[i] = [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in got[1]]
        engine = "edge"
    return clips, engine


# ------------------------------------------------------------------ montage
def timeline(script: dict, clips: list, start: float) -> tuple[list[dict], np.ndarray, list[tuple[float, str]]]:
    """Place chaque message : temps de frappe (bulle « écrit… » ou texte tapé), puis la voix. Renvoie les messages
    minutés, la piste voix et les événements sonores (envoi / réception / frappe)."""
    t = start
    msgs, events, track = [], [], []
    prev = None
    for m, clip in zip(script["messages"], clips):
        if m["de"] == "systeme":
            t += 0.5
            msgs.append({**m, "s": t, "e": t + 1.2, "tape": 0.0})
            events.append((t, "systeme"))
            t += 1.3
            continue
        same = prev == m["de"]
        tape = 0.0 if m["image"] and not m["texte"] else (0.3 if same else min(1.1, 0.45 + len(m["texte"]) / 70))
        if t == start:
            tape = 0.0                                   # 1er message : la voix part tout de suite (accroche)
        t += tape
        dur = len(clip) / SR if clip is not None else 1.0
        msgs.append({**m, "s": t, "e": t + dur, "tape": tape})
        events.append((t, "envoi" if m["de"] == "B" else "recu"))
        if clip is not None:
            track.append((t, clip))
        t += dur + (0.22 if clip is not None else 0.25)
        prev = m["de"]
    total = t + 1.4
    voice = np.zeros(int(total * SR) + SR, np.float32)
    for t0, clip in track:
        a = int(t0 * SR)
        voice[a:a + len(clip)] += clip[: max(0, len(voice) - a)]
    return msgs, voice[: int(total * SR)], events


def _blip(f0, f1, dur, sr=SR):
    t = np.arange(int(dur * sr)) / sr
    return np.sin(2 * np.pi * (f0 + (f1 - f0) * t / dur) * t) * np.exp(-t * 30)


def sfx(events, msgs, total: float) -> np.ndarray:
    rng = np.random.default_rng(1)
    out = np.zeros(int(total * SR) + SR, np.float32)

    def put(sig, t, g):
        a = int(max(0, t) * SR)
        out[a:a + len(sig)] += (sig * g)[: max(0, len(out) - a)]
    for t, kind in events:
        if kind == "envoi":
            put(_blip(700, 1500, 0.12), t, 0.35)
        elif kind == "recu":
            put(_blip(1100, 820, 0.16) + 0.5 * _blip(1650, 1240, 0.16), t, 0.3)
        else:
            put(_blip(500, 500, 0.08), t, 0.15)
    for m in msgs:                                     # cliquetis de clavier pendant que B tape
        if m["de"] == "B" and m["tape"] > 0.25:
            for k in np.arange(m["s"] - m["tape"], m["s"] - 0.05, 0.085):
                put(rng.standard_normal(int(0.012 * SR)) * np.exp(-np.arange(int(0.012 * SR)) / SR * 400), k, 0.08)
        if m.get("reaction"):
            put(_blip(900, 1300, 0.09), m["s"] + 0.95, 0.25)
    return out[: int(total * SR)]


def _wav(path: Path, x: np.ndarray):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(x, -32767, 32767).astype(np.int16).tobytes())


def produce(run: Run, script: dict, images: dict, fmt: str, seed: int) -> dict:
    land = fmt == "long"
    W, H = (1920, 1080) if land else (CFG["video"]["largeur"], CFG["video"]["hauteur"])
    fps = 30
    tag = f"conv-{fmt}-{fingerprint(script['narration'])}"
    run.step("voix (2 voix)")
    clips, engine = voices(script, run.dir, tag)
    msgs, voice, events = timeline(script, clips, 0.3)
    total = len(voice) / SR
    for m in msgs:
        im = images.get(m.get("image") or "", {})
        m["image"] = Path(im["path"]).resolve().as_uri() if im.get("path") else None
    for m, src in zip(msgs, script["messages"]):
        if src.get("image"):
            m["legende"] = script["visuels"].get(src["image"], {}).get("legende", "")
    plan = {"titre": script.get("titre", ""), "accroche": "" if land else script.get("accroche_ecran", ""),
            "participants": {"A": script["A"], "B": script["B"]}, "messages": msgs, "seed": seed,
            "txt_ecrit": lang.t("ecrit"), "txt_en_ligne": lang.t("en_ligne")}
    vpath, spath = run.dir / f"{tag}.voix.wav", run.dir / f"{tag}.sfx.wav"
    _wav(vpath, voice)
    _wav(spath, sfx(events, msgs, total) * 32767 * 0.5)
    from .music import for_theme
    mus = for_theme("CONVERSATION", total + 1, run.dir, seed % 7, mood=DR["musique"])
    out = run.dir / f"{tag}.mp4"
    vc = CFG["video"]
    run.step("rendu conversation")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
           "-i", str(vpath), "-i", str(spath), "-stream_loop", "-1", "-i", str(mus),
           "-filter_complex",
           f"[0:v]noise=alls=2:allf=t,format=yuv420p[v];"
           f"[1:a]aresample={SR},asplit=2[vo][vs];"
           f"[3:a]aresample={SR},volume={vc['volume_musique_db'] - 2}dB,atrim=0:{total}[mu0];"
           f"[mu0][vs]sidechaincompress=threshold=0.02:ratio=5:attack=30:release=500[mu];"
           f"[vo][2:a][mu]amix=inputs=3:duration=first:normalize=0,afade=t=out:st={total - 0.8}:d=0.8,"
           f"loudnorm=I=-14:TP=-1.5:LRA=11[a]",
           "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", str(vc["crf"]), "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fr in studio.render_frames(plan, total, W, H, fps, studio.CHAT):
            proc.stdin.write(fr)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg conversation code {rc}")
    thumb = None
    if land:
        from .long import thumbnail
        frame = run.dir / f"{tag}.frame.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{min(total * 0.4, 60):.1f}", "-i", str(out),
                        "-frames:v", "1", str(frame)], check=True)
        thumb = run.dir / f"{tag}.miniature.jpg"
        thumbnail(frame, script.get("miniature") or script.get("titre", ""), thumb)
    return {"path": str(out), "duration": total, "moteur_voix": engine, "messages": len(msgs),
            "miniature": str(thumb) if thumb else None, "images": sum(1 for m in msgs if m.get("image"))}


def evaluate(video: dict, editorial: dict, facts: dict, fmt: str) -> dict:
    det, elim = {}, []
    info = probe(video["path"])
    if not info:
        return {"score": 0, "details": {}, "eliminatoire": ["vidéo corrompue"], "decision": "refus", "critique": ""}
    if video["moteur_voix"] == "aucun":
        elim.append("voix absente (mode hors-ligne)")
    dur = float(info["format"]["duration"])
    blk = black_seconds(video["path"])
    det["visuel"] = 15 - (4 if video["images"] == 0 else 0) - (6 if blk > 0.5 else 0)
    lufs, _ = loudness(video["path"])
    det["audio"] = 15 - (5 if not -17 <= lufs <= -11 else 0) - (15 if video["moteur_voix"] == "aucun" else 0)
    lo, hi = (C.get("duree_short", [40, 75]) if fmt == "short" else [L * 60 for L in CFG["longue"]["duree_min"]])
    det["montage"] = 15 - (6 if not lo * 0.85 <= dur <= hi * 1.15 else 0)
    det["sous_titres"] = 10                             # le texte est dans les bulles : toujours lisible
    e = editorial or {}
    det["accroche"] = int(min(20, max(0, e.get("accroche", 0))))
    det["scenario"] = int(min(20, max(0, e.get("scenario", 0))))
    det["originalite"] = int(min(5, max(0, e.get("originalite", 0))))
    if e.get("contenu_interdit"):
        elim.append("contenu interdit")
    if e.get("affirmations_non_sourcees"):
        elim.append("affirmation non sourcée")
    if not facts.get("sources"):
        elim.append("information non vérifiée")
    det["mesures"] = {"duree_s": round(dur, 1), "lufs": lufs, "noir_s": blk}
    score = sum(det[k] for k in ("accroche", "scenario", "visuel", "audio", "montage", "sous_titres", "originalite"))
    q = CFG["qualite"]
    decision = "refus" if elim or score < q["seuil_correction"] else ("corriger" if score < q["seuil_publication"]
                                                                       else "publier")
    return {"score": score, "details": det, "eliminatoire": elim, "decision": decision,
            "critique": e.get("critique", "")}


# ------------------------------------------------------------------ orchestration
def run_conversation(keyword: str, test: bool = False, fmt: str = "short", resume: Run | None = None) -> Run:
    from .pipeline import build_description, get_images, record_publication
    from .publish import publish
    run = resume or Run.new(f"CONV-{keyword}" if keyword not in THEMES else keyword, test)
    run.d.update(status="running", keyword=keyword if keyword in THEMES else "CONVERSATION", conversation=fmt)
    notify.send(f"▶️ {'TEST ' if test else ''}CONVERSATION {fmt} {keyword} lancé ({run.id})")
    CFG["llm"]["max_appels_par_video"] = max(CFG["llm"]["max_appels_par_video"], 40 if fmt == "long" else 24)
    try:
        if not run.d.get("facts"):
            run.step("concepts (conversation)")
            for c in plan_concepts(keyword, run)[:3]:
                run.step("vérification des faits")
                f = writer.fact_check(c, run)
                if f.get("verdict") in ("vrai", "partiellement_vrai") and f.get("faits_verifies"):
                    c["fingerprint"] = fingerprint(c["titre"])
                    run.d["concept"], run.d["facts"] = c, f
                    run.save()
                    break
            else:
                raise LLMError("Aucun sujet de conversation n'a passé la vérification des faits.")
        concept, facts = run.d["concept"], run.d["facts"]
        critique, script, ed = None, None, {}
        for r in range(CFG["qualite"].get("max_corrections", 2) + 1):
            run.step(f"conversation (tour {r + 1})")
            script = write(concept, facts, run, fmt, critique)
            if len(script["messages"]) < 8:
                critique = "La conversation doit compter assez de messages avec des faits."
                continue
            ed = judge(script, facts, run)
            if not ed.get("affirmations_non_sourcees") and not ed.get("contenu_interdit") and \
                    ed.get("accroche", 0) + ed.get("scenario", 0) >= 32:
                break
            critique = ed.get("critique", "")
        run.step("images")
        fake = {"visuels": script["visuels"], "youtube": {"scenes": [
            {"texte": m["texte"] or "photo", "visuel": m["image"]} for m in script["messages"] if m["image"]]}}
        images = get_images(run, fake, facts) if script["visuels"] else {}
        video = produce(run, script, images, fmt, random.randint(1, 10**6))
        q = evaluate(video, ed, facts, fmt)
        plats = ["youtube_long"] if fmt == "long" else [p for p in ("youtube", "tiktok", "instagram")
                                                       if CFG["plateformes"][p].get("actif", True)]
        credits = run.d.get("credits", [])
        for p in plats:
            pm = script.get(p.replace("_long", "")) or {}
            meta = {"titre": pm.get("titre") or script.get("titre", ""),
                    "description": build_description({"description": pm.get("description") or script.get("description", "")},
                                                      facts, credits, False)
                    + "\n" + lang.t("fictif"),
                    "hashtags": pm.get("hashtags") or [], "tags": script.get("tags", []),
                    "premier_commentaire": script.get("premier_commentaire", ""),
                    "titres_possibles": script.get("titres", [])}
            run.d["videos"][p] = {"path": video["path"], "duration": video["duration"], "qa": q,
                                  "decision": q["decision"], "meta": meta, "accroche": script.get("accroche_ecran", ""),
                                  "miniature": video.get("miniature"), "format": fmt}
        run.save()
        if not test and q["decision"] == "publier":
            run.step("publication")
            for p in plats:
                v = run.d["videos"][p]
                if fmt == "long":
                    from .long import publish_long
                    v.setdefault("chapitres", [])
                    publish_long(v)
                else:
                    meta = {**v["meta"], "format": "short",
                            "hashtags": list(dict.fromkeys(v["meta"]["hashtags"][:5]
                                                           + CFG["publication"]["hashtags_fixes"]))[:6]}
                    record_publication(v, publish(p, Path(v["path"]), meta,
                                                  key=v.setdefault("cle_publication", str(uuid.uuid4()))))
                run.save()
        run.d["status"] = "done"
    except Stopped as e:
        run.d["status"] = "stopped"
        run.error(str(e))
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        log.exception("Conversation en échec")
    run.save()
    notify.report(run)
    return run
