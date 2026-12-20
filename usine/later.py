"""PUBLIER [id] : poste plus tard une vidéo restée en « kit manuel » ou en échec (ex. : compte YouTube connecté
après coup, chaîne vérifiée entre-temps), OU les vidéos d'un TEST qu'on a aimées (« PUBLIER » juste après un TEST).
PUBLIER FORCE : publie aussi une version que le contrôle qualité avait refusée (sauf blocage grave : contenu
interdit, affirmation non sourcée, son absent, fichier corrompu…). Les fichiers sont récupérés dans les artefacts GitHub du run d'origine
(7 jours pour les shorts, 14 jours pour la vidéo longue)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import notify
from .core import WORK, Run, all_runs, log

A_REPUBLIER = ("kit manuel", "échec")
# jamais publiés, même avec FORCE
GRAVES = ("contenu interdit", "information non vérifiée", "affirmation non sourcée", "son absent", "voix absente",
          "corromp", "écran noir", "mauvais format")


def eligible(v: dict, r: dict, force: bool = False) -> bool:
    """Vidéo à poster : pas encore en ligne, validée par la QA (ou FORCE sans défaut grave)."""
    if v.get("post_url") or v.get("post_id") or v.get("statut") in ("publiée", "programmée", "en cours"):
        return False
    if r.get("test") or v.get("statut") in A_REPUBLIER:
        if v.get("decision") == "publier":
            return True
        elim = " ".join(v.get("qa", {}).get("eliminatoire", [])).lower()
        return force and not any(g in elim for g in GRAVES)
    return False


def candidates(rid: str | None, force: bool = False) -> list[dict]:
    runs = all_runs()
    if rid:
        runs = [r for r in runs if r["id"] == rid or r["id"].startswith(rid)]
    return [r for r in runs if r.get("status") == "done"
            and any(eligible(v, r, force) for v in r.get("videos", {}).values())]


def _find(path: str) -> Path | None:
    p = Path(path)
    if p.exists():
        return p
    hits = list(WORK.rglob(p.name))
    return hits[0] if hits else None


def _download(r: dict):
    rid = r.get("gh_run_id")
    if not rid:
        return
    for name in ("videos", "video-longue"):
        subprocess.run(["gh", "run", "download", str(rid), "-n", name, "-D", str(WORK / "_artefacts" / name)],
                       capture_output=True, text=True)


def publish_later(rid: str | None = None, force: bool = False) -> str:
    from .long import publish_long
    from .pipeline import record_publication
    from .publish import publish
    from .core import CFG
    todo = candidates(rid, force)
    if not todo:
        if not force and candidates(rid, True):
            return ("Rien de validé par le contrôle qualité dans ce run. Si la vidéo te plaît quand même : "
                    "PUBLIER FORCE")
        return "Rien à publier : aucune vidéo en attente (TEST validé, kit manuel ou échec)."
    r = todo[-1]
    run = Run(r)
    lines = [f"📤 PUBLIER {r['id']}" + (" (FORCE)" if force else "")]
    fixed = CFG["publication"]["hashtags_fixes"]
    for plat, v in r["videos"].items():
        if not eligible(v, r, force):
            continue
        v.setdefault("cle_publication", __import__("uuid").uuid4().hex)   # jamais deux fois le même post
        f = _find(v["path"])
        if not f:
            _download(r)
            f = _find(v["path"])
        if not f:
            lines.append(f"• {plat} : fichier introuvable (artefact GitHub expiré ?)")
            continue
        v["path"] = str(f)
        if plat == "youtube_long":
            th = _find(v.get("miniature", ""))
            if th:
                v["miniature"] = str(th)
            publish_long(v)
        else:
            meta = dict(v["meta"])
            meta["hashtags"] = list(dict.fromkeys(meta.get("hashtags", [])[:5] + fixed))[:6]
            meta["format"] = "short"
            record_publication(v, publish(plat, f, meta, key=v.get("cle_publication")))
        lines.append(f"• {plat} : {v.get('post_url') or v.get('statut')} {v.get('publish_error') or ''}".rstrip())
        run.save()
    log.info("Publication différée %s", r["id"])
    return "\n".join(lines)


def pending_check() -> None:
    """Poller : récupère les liens des posts programmés / en traitement."""
    from .publish import check_pending
    runs = [r for r in all_runs() if any(v.get("statut") in ("programmée", "en cours")
                                         for v in r.get("videos", {}).values())]
    if not runs:
        return
    for msg in check_pending(runs):
        notify.send(msg)
    for r in runs:
        if r.pop("_changed", False):
            Run(r).save()
