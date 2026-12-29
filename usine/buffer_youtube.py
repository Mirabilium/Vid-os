"""Shorts YouTube des chaînes secondaires (C'est le Pompon, Pancake Problems) par Buffer, offre gratuite : 3 comptes, 10 posts en attente par compte.

Une vidéo, une chaîne : le compte Buffer doit porter le nom ou l'adresse de la chaîne voulue, sinon rien ne part."""
from __future__ import annotations

from pathlib import Path

import requests

from . import chaines
from .buffer_api import PREFIXE, BufferError, BufferIncertain, en_utc, envoyer, gql
from .core import secret

CATEGORIE = "1"                                           # Films et animation


def canal(chaine: str) -> tuple[str, str] | None:
    """(organisation, compte YouTube) de cette chaîne dans Buffer. None = pas reliée. Un doute = rien."""
    if not secret("BUFFER_API_KEY") or chaine == chaines.ICI:                # Mirabilium passe par Zernio
        return None
    f = chaines.toutes()[chaine]
    voulus, bons = {chaines._net(f["nom"]), chaines._net(f["poignee"])}, []
    for o in gql("query { account { organizations { id } } }")["account"]["organizations"]:
        for c in gql("query($i: ChannelsInput!) { channels(input: $i) { id service name displayName isDisconnected isLocked } }", {"i": {"organizationId": o["id"]}})["channels"]:
            if c["service"] == "youtube" and not c["isDisconnected"] and not c["isLocked"] and voulus & {chaines._net(c.get("name")), chaines._net(c.get("displayName"))}:
                bons.append((o["id"], c["id"]))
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
