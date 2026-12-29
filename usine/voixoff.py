"""VOIX <nom> : enregistre une voix off longue avec la clé Gemini gratuite de l'usine (plus besoin de passer par AI Studio à la main).

Demande : voix/<nom>.json = {"voix": "Achird", "style": "…", "parties": {"p0": "texte", "p1": "texte"}} et data/voix.json = {"<nom>": {"statut": "a_lancer"}}.
Le poller la voit, lance ce travail, et les sons arrivent sur la branche `voix-<nom>` (p0.ogg, p1.ogg…, etat.json). Rien n'est publié.
Quota gratuit : 10 enregistrements par jour. Une partie qui manque est refaite au passage suivant (4 essais en tout), les autres sont gardées."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .core import DATA, ROOT, log, now, read_json, write_json

FILE, DEMANDES, MODELE = DATA / "voix.json", ROOT / "voix", "gemini-3.8-flash-tts"
ESSAIS, ATTENTE_H = 4, 5
NOM = re.compile(r"[a-z0-9_-]{2,40}")


def _git(*a: str, cwd=ROOT, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, text=True, timeout=600)


def rattraper(d: dict) -> bool:
    """Deux voix faites en même temps : l'état de l'une peut se perdre alors que le son est là. Après 20 min, on relit etat.json sur sa branche."""
    change = False
    for nom, x in d.items():
        if x.get("statut") != "lancé" or time.time() - float(x.get("t") or 0) < 1200 or not NOM.fullmatch(nom):
            continue
        try:
            if _git("fetch", "--depth", "1", "origin", f"voix-{nom}", check=False).returncode:
                continue
            e = json.loads(_git("show", "FETCH_HEAD:etat.json").stdout)
        except Exception:                                   # pas de branche ou réseau absent : le réessai habituel suffit
            continue
        if e.get("faits") and not e.get("manque"):
            x.update(statut="fini", faits=len(e["faits"]), t=time.time())
            change = True
    return change


def a_lancer() -> str | None:
    """Pour le poller : une demande en attente, ou un travail resté incomplet depuis ATTENTE_H heures. Marquée AVANT le lancement."""
    d = read_json(FILE, {})
    if rattraper(d):
        write_json(FILE, d)
    from .quotas import ordre_voix
    for nom in ordre_voix(list(d)):                        # partage entre les chaînes
        x = d[nom]
        if x.get("essais") and time.strftime("%j", time.gmtime(float(x.get("t") or 0))) != time.strftime("%j", time.gmtime()):
            x["essais"] = 0                                # quota neuf chaque jour : une voix en attente n'est jamais abandonnée
        repos = time.time() - float(x.get("t") or 0) > ATTENTE_H * 3600
        if NOM.fullmatch(nom) and (x.get("statut") == "a_lancer" or (x.get("statut") in ("lancé", "incomplet") and repos and x.get("essais", 0) < ESSAIS)):
            x.update(statut="lancé", essais=x.get("essais", 0) + 1, t=time.time())
            write_json(FILE, d)
            return nom
    return None


def _horodater(son: Path, langue: str) -> None:
    """Instant de chaque mot (Whisper « small »), pour caler les images : pN.mots.json à côté du son."""
    f = son.with_suffix(".mots.json")
    if f.exists():
        return
    try:
        import numpy as np
        from faster_whisper import WhisperModel
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(son), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True)
        x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
        segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(x, language=langue, word_timestamps=True, beam_size=5, vad_filter=False, condition_on_previous_text=False)
        f.write_text(json.dumps([[w.word.strip(), round(w.start, 3), round(w.end, 3)] for g in segs for w in (g.words or [])], ensure_ascii=False), encoding="utf-8")
    except Exception as e:                                  # le son reste utilisable sans
        log.warning("horodatage de %s : %s", son.name, type(e).__name__)


def enregistrer(nom: str) -> str:
    from .voixlongue import gemini
    if not NOM.fullmatch(nom):
        return "❌ Nom de voix invalide."
    D = json.loads((DEMANDES / f"{nom}.json").read_text(encoding="utf-8"))
    br, tmp = f"voix-{nom}", Path(tempfile.mkdtemp())
    arbre = tmp / "b"
    _git("worktree", "add", "--detach", str(arbre))
    try:
        deja = _git("fetch", "--depth", "1", "origin", br, cwd=arbre, check=False).returncode == 0
        if deja:
            _git("checkout", "-B", br, "FETCH_HEAD", cwd=arbre)
        else:
            _git("checkout", "--orphan", br, cwd=arbre)
            _git("rm", "-rfq", ".", cwd=arbre)
        faits, manque = [], []
        for k, texte in D["parties"].items():
            son = arbre / f"{re.sub(r'[^a-z0-9_]', '', k.lower())}.ogg"
            if son.exists():
                faits.append(k)
                if D.get("mots"):
                    _horodater(son, D["mots"])
                continue
            wav = tmp / f"{son.stem}.wav"
            if not gemini(texte, MODELE, D.get("voix", "Achird"), D.get("style", ""), wav):
                manque.append(k)
                continue
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-c:a", "libopus", "-b:a", "128k", str(son)], check=True)
            if D.get("mots"):
                _horodater(son, D["mots"])
            faits.append(k)
            from .quotas import noter_voix
            noter_voix(nom, 1)
        (arbre / "etat.json").write_text(json.dumps({"nom": nom, "modele": MODELE, "voix": D.get("voix"), "faits": faits, "manque": manque, "maj": now()}, ensure_ascii=False, indent=1), encoding="utf-8")
        _git("add", "-A", cwd=arbre)
        _git("-c", "user.name=usine-bot", "-c", "user.email=usine-bot@users.noreply.github.com", "commit", "-qm", f"voix {nom} : {len(faits)}/{len(D['parties'])}", cwd=arbre)
        _git("push", "-q", "--force", "origin", f"HEAD:refs/heads/{br}", cwd=arbre)
    finally:
        _git("worktree", "remove", "--force", str(arbre), check=False)
        shutil.rmtree(tmp, ignore_errors=True)
    d = read_json(FILE, {})
    d.setdefault(nom, {}).update(statut="fini" if not manque else "incomplet", faits=len(faits), t=time.time())
    write_json(FILE, d)
    log.info("Voix %s : %s faites, manque %s", nom, len(faits), manque)
    return f"🎙️ Voix « {nom} » : {len(faits)}/{len(D['parties'])} parties enregistrées." + (" Le reste sera refait tout seul." if manque else "")
