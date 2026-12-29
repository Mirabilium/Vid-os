"""FICHIER <nom> : publie sur YouTube une vidéo longue montée à part (fichier final déjà validé par le propriétaire).

Dépôt : une branche `envoi-<nom>` avec envois/<nom>/video.mp4.000, .001… (morceaux < 100 Mo), miniature.jpg et fiche.json
{"titre", "description", "tags", "octets", "sha256", "duree", "chaine", "programmer" (facultatif, avec le fuseau)}. La branche est supprimée une fois la vidéo en ligne."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import subprocess
import time
import uuid
from pathlib import Path

from . import notify
from .core import DATA, ROOT, Run, all_runs, log, read_json, write_json

PAUSE_PROMO = 60                                          # minutes entre la vidéo et le Short promo
FILE = DATA / "envois.json"                               # {"messi": {"statut": "a_lancer"}}


def _git(*a: str) -> None:
    subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, timeout=900)


def deja(nom: str) -> dict | None:
    """Un envoi déjà tenté ne repart jamais tout seul : pas de doublon possible."""
    for r in all_runs():
        v = (r.get("videos") or {}).get("youtube_long") or {}
        if r.get("fichier") == nom and v.get("cle_publication"):
            return v
    return None


def a_lancer() -> str | None:
    """Pour le poller : premier envoi en attente, marqué AVANT le lancement."""
    d = read_json(FILE, {})
    for nom, x in d.items():
        if x.get("statut") == "a_lancer":
            x["statut"] = "lancé"
            write_json(FILE, d)
            return nom
    return None


def recuperer(nom: str, dest: Path) -> tuple[Path, Path, dict]:
    br = f"envoi-{nom}"
    _git("fetch", "--depth", "1", "origin", br)
    _git("checkout", "FETCH_HEAD", "--", f"envois/{nom}")
    src = ROOT / "envois" / nom
    fiche = json.loads((src / "fiche.json").read_text(encoding="utf-8"))
    dest.mkdir(parents=True, exist_ok=True)
    video, h = dest / f"long-{nom}.mp4", hashlib.sha256()
    with open(video, "wb") as f:
        for p in sorted(src.glob("video.mp4.*")):
            b = p.read_bytes()
            h.update(b)
            f.write(b)
    if h.hexdigest() != fiche["sha256"]:
        raise ValueError("vidéo incomplète ou abîmée : rien n'est publié")
    mini = dest / f"long-{nom}.miniature.jpg"
    mini.write_bytes((src / "miniature.jpg").read_bytes())
    _git("reset", "-q", "--", f"envois/{nom}")            # la vidéo ne doit jamais entrer dans la branche principale
    subprocess.run(["rm", "-rf", str(ROOT / "envois")], check=True)
    return video, mini, fiche


def _sauver() -> None:
    try:
        _git("config", "user.name", "usine-bot")
        _git("config", "user.email", "usine-bot@users.noreply.github.com")
        _git("add", "data/")
        _git("commit", "-qm", "vidéo longue en ligne")
        _git("pull", "-q", "--rebase", "-X", "theirs")
        _git("push", "-q")
    except subprocess.CalledProcessError as e:
        log.warning("état non poussé : %s", (e.stderr or b"")[-200:])


def promo(nom: str, lien: str) -> str:
    """Short promo YouTube + TikTok + Instagram, tout de suite après la mise en ligne."""
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", lien or "")
    if not m or not (ROOT / "scripts_longs" / f"{nom}.promo.json").exists():
        return "\n(pas de Short promo)"
    from .promo import lancer
    lancer(nom, f"https://www.youtube.com/watch?v={m[1]}")
    return "\n📱 Short promo : résultat dans l'autre message."


def publier(nom: str) -> str:
    from .chaines import exiger, verifier_youtube
    from .pipeline import record_publication
    from .publish import available, publish
    if not re.fullmatch(r"[a-z0-9-]{1,40}", nom):
        return "❌ Nom d'envoi invalide."
    v = deja(nom)
    if v:
        return f"⏭ « {nom} » a déjà été envoyé ({v.get('statut')}) : {v.get('post_url') or 'lien pas encore connu'}. Rien de relancé."
    run = Run.new("LONG ANALYSE", False)
    run.d.update(long=True, keyword="ANALYSE", sujet=nom, fichier=nom)
    try:
        run.step("récupération du fichier")
        video, mini, f = recuperer(nom, run.dir)
        if nom == "mourinho":                             # déposé le 29/12, avant ce champ
            f.setdefault("chaine", "mirabilium")
        chaine = exiger(f)                                 # bonne chaîne, sinon rien ne part
        meta = {"titre": f["titre"], "description": f["description"], "tags": f["tags"], "hashtags": [], "chaine": chaine}
        if not f.get("programmer"):                        # sans heure choisie : la prochaine place de la rotation
            from .rotation import reserver
            f["programmer"] = reserver(nom, chaine)
        if dt.datetime.fromisoformat(f["programmer"]) > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15):      # heure choisie par le propriétaire ; passée, on publie tout de suite
            meta["programmer"] = f["programmer"]
        run.d["concept"] = {"titre": f["titre"], "format": "analyse"}
        x = run.d["videos"]["youtube_long"] = {"path": str(video), "miniature": str(mini), "duration": f["duree"], "meta": meta, "decision": "publier",
                                               "format": "long", "sujet": f["titre"], "reconstitution": True,
                                               "cle_publication": str(uuid.uuid5(uuid.NAMESPACE_URL, f"mirabilium/{nom}/{f['sha256']}"))}
        run.save()
        run.step("publication YouTube")
        if not available("youtube"):
            raise ValueError("YouTube n'est pas connecté dans Zernio")
        record_publication(x, publish("youtube", video, {**meta, "format": "long", "miniature": str(mini)}, key=x["cle_publication"]))
        run.d["status"] = "done"
        run.save()
        if x["statut"] == "publiée":
            subprocess.run(["git", "push", "-q", "origin", "--delete", f"envoi-{nom}"], cwd=ROOT, capture_output=True, timeout=120)
            if (autre := verifier_youtube(x["post_url"], chaine)):
                notify.send(f"🚨 MAUVAISE CHAÎNE : « {f['titre']} » est sur « {autre} ». {x['post_url']}")
            notify.send(f"✅ En ligne : {f['titre']}\n{x['post_url']}\n📱 Le Short promo part dans 1 h environ.")
            _sauver()                                     # l'état est sur GitHub tout de suite, pas seulement à la fin du run
            time.sleep(60 * PAUSE_PROMO)
            pub = promo(nom, x["post_url"]) if chaine == "mirabilium" else ""
            return f"✅ En ligne : {f['titre']}\n{x['post_url']}{pub}"
        return f"⏳ {f['titre']} : {x['statut']} {x.get('publish_error') or ''}".strip()
    except Exception as e:                                # noqa: BLE001
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        run.save()
        return f"❌ Envoi « {nom} » raté : {str(e)[:300]}"
