"""Instagram via Buffer (plan gratuit, API GraphQL officielle). Clé : secret GitHub BUFFER_API_KEY.

- la vidéo est envoyée sur le stockage Buffer (≤ 100 Mo par requête), puis un Reel est créé, tout de suite ou à l'heure exacte ;
- Buffer n'a pas de clé d'idempotence : si la réponse à la création se perd, on ne recrée PAS le post (risque de doublon) ;
- les identifiants de posts sont préfixés « buffer: » pour les distinguer de ceux de Zernio.
"""
from __future__ import annotations

import base64
import datetime as dt
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from .core import CFG, DATA, log, read_json, secret, write_json

API = "https://api.buffer.com"
UPLOAD = "https://uploads.buffer.com/uploads"
PREFIXE = "buffer:"
MAX_OCTETS = 100_000_000


class BufferError(Exception):
    pass


class BufferIncertain(BufferError):
    """La création a peut-être abouti : ne jamais réessayer automatiquement."""


def _h() -> dict:
    cle = secret("BUFFER_API_KEY") or ""
    if not cle.isascii() or any(c.isspace() for c in cle):     # clé masquée « •••• » copiée à la place de la vraie
        raise BufferError("BUFFER_API_KEY invalide : la clé masquée (••••) a été collée, pas la vraie. "
                          "Recrée une clé dans Buffer et remplace le secret GitHub")
    return {"Authorization": f"Bearer {cle}"}


def gql(query: str, variables: dict | None = None) -> dict:
    r = requests.post(API, headers=_h(), json={"query": query, "variables": variables or {}}, timeout=60)
    try:
        d = r.json()
    except ValueError:
        d = {}
    if r.status_code != 200 or d.get("errors"):
        raise BufferError(f"Buffer {r.status_code}: {str(d.get('errors') or r.text)[:300]}")
    return d.get("data") or {}


_CANAL: tuple[str, str] | None = None
_MEMO = DATA / "buffer.json"                    # canal gardé 7 jours : quota gratuit = 1000 appels / 30 jours


def canal() -> tuple[str, str] | None:
    """(organisation, canal Instagram) connecté dans Buffer, ou None."""
    global _CANAL
    m = read_json(_MEMO, {})
    if _CANAL is None and m.get("canal") and time.time() - m.get("t", 0) < 7 * 86400:
        _CANAL = tuple(m["canal"])
    if _CANAL is None:
        orgs = gql("query { account { organizations { id } } }")["account"]["organizations"]
        for o in orgs:
            chans = gql("query($i: ChannelsInput!) { channels(input: $i) { id service isDisconnected isLocked } }",
                        {"i": {"organizationId": o["id"]}})["channels"]
            for c in chans:
                if c["service"] == "instagram" and not c["isDisconnected"] and not c["isLocked"]:
                    _CANAL = (o["id"], c["id"])
                    write_json(_MEMO, {"canal": list(_CANAL), "t": time.time()})
                    return _CANAL
    return _CANAL


def envoyer(path: Path, org: str) -> str:
    size = path.stat().st_size
    if size > MAX_OCTETS:
        raise BufferError(f"vidéo trop lourde pour Buffer ({size // 1_000_000} Mo, 100 max)")
    b64 = lambda s: base64.b64encode(s.encode()).decode()
    with open(path, "rb") as f:
        r = requests.post(UPLOAD, data=f, timeout=600, headers={
            **_h(), "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
            "Upload-Length": str(size), "Content-Length": str(size),
            "Upload-Metadata": f"filename {b64(path.name)},organizationId {b64(org)}"})
    if r.status_code != 201:
        oublier_canal()
        raise BufferError(f"Buffer envoi {r.status_code}: {r.text[:200]}")
    a = r.json()
    if a.get("status") == "failed":
        raise BufferError("Buffer n'a pas pu lire la vidéo")
    return a["id"]


def en_utc(iso: str) -> str:
    """Heure prévue → UTC. Sans décalage dans la chaîne, c'est l'heure locale du projet (Paris)."""
    t = dt.datetime.fromisoformat(iso)
    if t.tzinfo is None:
        t = t.replace(tzinfo=ZoneInfo(CFG["publication"].get("fuseau", "Europe/Paris")))
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def oublier_canal():
    """Après une erreur : le canal a pu être déconnecté ou recréé, on le redemandera à Buffer."""
    global _CANAL
    _CANAL = None
    write_json(_MEMO, {})


def poster(path: Path, texte: str, programmer: str | None = None) -> dict:
    org, chan = canal()
    asset = envoyer(path, org)
    entree = {"channelId": chan, "text": texte[:2200], "schedulingType": "automatic",
              "mode": "customScheduled" if programmer else "shareNow",
              "assets": [{"video": {"id": asset, "metadata": {"thumbnailOffset": 1200}}}],   # couverture = l'accroche
              "metadata": {"instagram": {"type": "reel", "shouldShareToFeed": True}}}
    if programmer:
        entree["dueAt"] = en_utc(programmer)
    try:
        d = gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename "
                "... on PostActionSuccess { post { id status } } ... on MutationError { message } } }", {"i": entree})
    except requests.RequestException as e:
        raise BufferIncertain(f"Buffer : réponse perdue, vérifie la file dans Buffer avant de reposter ({e.__class__.__name__})")
    res = d.get("createPost") or {}
    if not res.get("post"):
        oublier_canal()
        raise BufferError(f"Buffer {res.get('__typename')}: {res.get('message')}")
    pid = PREFIXE + res["post"]["id"]
    if programmer:
        return {"post_id": pid, "statut": "programmée", "pour": programmer}
    for _ in range(12):
        time.sleep(20)
        try:
            e = etat(pid)
        except (BufferError, requests.RequestException) as err:
            log.warning("suivi Buffer : %s", err)
            continue
        if e.get("externalLink"):
            return {"url": e["externalLink"], "post_id": pid}
        if e.get("status") == "error":
            raise BufferIncertain(f"Buffer instagram: {(e.get('error') or {}).get('message')}")
    return {"post_id": pid, "statut": "en cours"}


def etat(pid: str) -> dict:
    return gql("query($i: PostId!) { post(input: {id: $i}) { status externalLink sentAt error { message } } }",
               {"i": pid.removeprefix(PREFIXE)})["post"]


def stats(pid: str) -> dict | None:
    """Statistiques Instagram (rafraîchies une fois par jour par Buffer)."""
    if not secret("BUFFER_API_KEY"):
        return None
    ms = gql("query($i: PostId!) { post(input: {id: $i}) { metrics { type value } } }",
             {"i": pid.removeprefix(PREFIXE)})["post"].get("metrics") or []
    m = {x["type"]: x["value"] for x in ms}
    if not m:
        return None
    return {"vues": int(m.get("views", 0)), "likes": int(m.get("likes", m.get("reactions", 0))),
            "commentaires": int(m.get("comments", 0)), "partages": int(m.get("shares", 0)),
            "enregistrements": int(m.get("saves", 0))}
