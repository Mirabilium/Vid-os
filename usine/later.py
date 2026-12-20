"""PUBLIER [id] : poste plus tard une vidéo restée en « kit manuel » ou en échec (ex. : compte YouTube connecté
après coup, chaîne vérifiée entre-temps). Les fichiers sont récupérés dans les artefacts GitHub du run d'origine
(7 jours pour les shorts, 14 jours pour la vidéo longue)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import notify
from .core import WORK, Run, all_runs, log

A_REPUBLIER = ("kit manuel", "échec")


def candidates(rid: str | None) -> list[dict]:
    runs = [r for r in all_runs() if not r.get("test")]
    if rid:
        runs = [r for r in runs if r["id"] == rid or r["id"].startswith(rid)]
    return [r for r in runs if any(v.get("statut") in A_REPUBLIER and v.get("decision") == "publier"
                                   for v in r.get("videos", {}).values())]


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


def publish_later(rid: str | None = None) -> str:
    from .long import publish_long
    from .pipeline import record_publication
    from .publish import publish
    from .core import CFG
    todo = candidates(rid)
    if not todo:
        return "Rien à publier : aucune vidéo validée en attente (kit manuel / échec)."
    r = todo[-1]
    run = Run(r)
    lines = [f"📤 PUBLIER {r['id']}"]
    fixed = CFG["publication"]["hashtags_fixes"]
    for plat, v in r["videos"].items():
        if v.get("statut") not in A_REPUBLIER or v.get("decision") != "publier":
            continue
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
