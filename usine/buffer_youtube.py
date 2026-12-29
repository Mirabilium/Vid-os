"""Shorts YouTube des chaînes secondaires (C'est le Pompon, Pancake Problems) par Buffer, offre gratuite : 3 comptes, 10 posts en attente par compte.

Une vidéo, une chaîne : le compte Buffer doit porter le nom ou l'adresse de la chaîne voulue, sinon rien ne part."""
from __future__ import annotations

from pathlib import Path

import requests

from . import chaines
from .buffer_api import PREFIXE, BufferError, BufferIncertain, en_utc, envoyer, gql
from .core import secret

CATEGORIE = "1"                                           # Films et animation


def _identifiant(poignee: str) -> str:
    """Identifiant YouTube (UC…) de la chaîne, pour la reconnaître dans Buffer même si le nom affiché diffère."""
    try:
        from .niche import _get
        r = _get("channels", part="id", forHandle="@" + poignee.lstrip("@"))
        return r[0]["id"] if r else ""
    except Exception:                                       # noqa: BLE001
        return ""


def _comptes() -> list[tuple[str, dict]]:
    out = []
    for o in gql("query { account { organizations { id } } }")["account"]["organizations"]:
        q = "query($i: ChannelsInput!) { channels(input: $i) { id service name displayName isDisconnected isLocked%s } }"
        try:
            L = gql(q % " serviceId", {"i": {"organizationId": o["id"]}})["channels"]
        except Exception:                                   # noqa: BLE001  (champ refusé : l'ancienne question)
            L = gql(q % "", {"i": {"organizationId": o["id"]}})["channels"]
        out += [(o["id"], c) for c in L]
    return out


def _dire(chaine: str, comptes: list) -> None:
    """Explique au propriétaire, une fois par jour et seulement sur Telegram (dépôt public), ce que Buffer montre."""
    import datetime as dt

    from . import notify
    from .core import DATA, read_json, write_json
    f, j = DATA / "buffer_vu.json", dt.date.today().isoformat()
    if read_json(f, {}).get(chaine) == j:
        return
    write_json(f, {**read_json(f, {}), chaine: j})
    L = [f"• {c['service']} : {c.get('displayName') or c.get('name')}" + (" (à reconnecter)" if c["isDisconnected"] else "") + (" (bloqué : trop de comptes pour l'offre gratuite)" if c["isLocked"] else "") for _, c in comptes]
    notify.send(f"⚠️ Buffer : je ne trouve pas « {chaines.toutes()[chaine]['nom']} ». Voici ce que Buffer me montre :\n" + ("\n".join(L) or "aucun compte") + "\nRelie la bonne chaîne YouTube dans Buffer : ses Shorts partiront alors tout seuls.")


def canal(chaine: str) -> tuple[str, str] | None:
    """(organisation, compte YouTube) de cette chaîne dans Buffer. None = pas reliée. Un doute = rien."""
    if not secret("BUFFER_API_KEY") or chaine == chaines.ICI:                # Mirabilium passe par Zernio
        return None
    f = chaines.toutes()[chaine]
    voulus, comptes = {chaines._net(f["nom"]), chaines._net(f["poignee"])}, _comptes()
    yt = [(o, c) for o, c in comptes if c["service"] == "youtube" and not c["isDisconnected"] and not c["isLocked"]]
    bons = [(o, c["id"]) for o, c in yt if voulus & {chaines._net(c.get("name")), chaines._net(c.get("displayName"))}]
    if not bons and yt and (uc := _identifiant(f["poignee"])):
        bons = [(o, c["id"]) for o, c in yt if c.get("serviceId") == uc]
    if not bons:
        try:
            _dire(chaine, comptes)
        except Exception:                                   # noqa: BLE001
            pass
    return bons[0] if len(bons) == 1 else None


def poster(chaine: str, video: Path, titre: str, texte: str, quand: str, sorte: str = "short") -> dict:
    """sorte : « short » ou « regularVideo » (film, ajouté par Buffer le 24/11/2026 ; sans miniature à nous, 100 Mo au plus)."""
    c = canal(chaine)
    if not c:
        raise BufferError(f"« {chaine} » n'est pas reliée à Buffer")
    e = {"channelId": c[1], "text": texte[:4900], "schedulingType": "automatic", "mode": "customScheduled", "dueAt": en_utc(quand), "assets": [{"video": {"id": envoyer(video, c[0])}}],
         "metadata": {"youtube": {"title": titre[:100], "categoryId": CATEGORIE, "type": sorte, "madeForKids": False, "isAiGenerated": True}}}
    try:
        r = gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }", {"i": e}).get("createPost") or {}
    except requests.RequestException as x:                # la réponse s'est perdue : on ne recommence pas, risque de doublon
        raise BufferIncertain(f"réponse perdue, vérifie la file dans Buffer ({x.__class__.__name__})") from x
    if not r.get("post"):
        raise BufferError(f"{r.get('__typename')} : {r.get('message')}")
    return {"post_id": PREFIXE + r["post"]["id"], "pour": quand}
