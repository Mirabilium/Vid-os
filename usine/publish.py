"""Publication : TikTok + YouTube via Zernio (app déjà auditée), Instagram via l'API officielle Meta.

Rien n'est déclaré "publié" sans URL renvoyée par la plateforme.
"""
from __future__ import annotations

import time
from pathlib import Path

import requests

from .core import log, secret

ZERNIO = "https://zernio.com/api/v1"
IG = "https://graph.instagram.com/v23.0"


class PublishError(Exception):
    pass


# ------------------------------------------------------------------ Zernio
def _zh():
    k = secret("ZERNIO_API_KEY")
    if not k:
        raise PublishError("ZERNIO_API_KEY manquante")
    return {"Authorization": f"Bearer {k}"}


def zernio_accounts() -> dict:
    r = requests.get(f"{ZERNIO}/accounts", headers=_zh(), timeout=30)
    r.raise_for_status()
    data = r.json()
    items = data.get("accounts", data if isinstance(data, list) else [])
    return {a.get("platform"): a.get("_id") or a.get("id") for a in items if a.get("isActive", True)}


def upload_media(path: Path) -> str:
    """Envoie la vidéo sur le stockage Zernio et renvoie une URL publique HTTPS (réutilisée pour Instagram)."""
    r = requests.post(f"{ZERNIO}/media/presign", headers=_zh(), timeout=30,
                      json={"filename": path.name, "contentType": "video/mp4"})
    r.raise_for_status()
    d = r.json()
    with open(path, "rb") as f:
        up = requests.put(d["uploadUrl"], data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    up.raise_for_status()
    return d["publicUrl"]


def zernio_post(platform: str, video_url: str, meta: dict) -> str:
    acc_env = {"tiktok": "ZERNIO_TIKTOK_ACCOUNT_ID", "youtube": "ZERNIO_YOUTUBE_ACCOUNT_ID"}[platform]
    account = secret(acc_env) or zernio_accounts().get(platform)
    if not account:
        raise PublishError(f"Compte {platform} non connecté dans Zernio")
    caption = f"{meta['description']}\n\n{' '.join(meta['hashtags'])}".strip()
    entry = {"platform": platform, "accountId": account}
    body = {"content": caption, "mediaItems": [{"type": "video", "url": video_url}],
            "platforms": [entry], "publishNow": True}
    if platform == "youtube":
        entry["platformSpecificData"] = {"title": meta["titre"][:100], "visibility": "public",
                                         "madeForKids": False}
    else:
        body["tiktokSettings"] = {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True,
                                  "allow_duet": True, "allow_stitch": True,
                                  "content_preview_confirmed": True, "express_consent_given": True}
    r = requests.post(f"{ZERNIO}/posts", headers=_zh(), json=body, timeout=300)
    if r.status_code not in (200, 201, 207):
        raise PublishError(f"Zernio {platform} {r.status_code}: {r.text[:300]}")
    d = r.json()
    for res in d.get("platformResults", []):
        if res.get("status") == "failed":
            raise PublishError(f"Zernio {platform}: {res.get('error')}")
    post = d.get("post", {})
    for p in post.get("platforms", []):
        if p.get("platformPostUrl"):
            return p["platformPostUrl"]
    raise PublishError(f"Zernio {platform}: pas d'URL confirmée (statut {post.get('status')})")


# ------------------------------------------------------------------ Instagram
def instagram_post(video_url: str, meta: dict) -> str:
    token, uid = secret("IG_ACCESS_TOKEN"), secret("IG_USER_ID")
    if not token or not uid:
        raise PublishError("IG_ACCESS_TOKEN / IG_USER_ID manquants")
    caption = f"{meta['description']}\n\n{' '.join(meta['hashtags'])}".strip()[:2200]
    r = requests.post(f"{IG}/{uid}/media", timeout=60, data={
        "media_type": "REELS", "video_url": video_url, "caption": caption,
        "share_to_feed": "true", "access_token": token})
    if r.status_code != 200:
        raise PublishError(f"Instagram création {r.status_code}: {r.text[:300]}")
    cid = r.json()["id"]
    for _ in range(60):  # jusqu'à 10 min de traitement
        time.sleep(10)
        st = requests.get(f"{IG}/{cid}", params={"fields": "status_code,status", "access_token": token},
                          timeout=30).json()
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise PublishError(f"Instagram traitement: {st}")
    else:
        raise PublishError("Instagram: traitement trop long")
    r = requests.post(f"{IG}/{uid}/media_publish", timeout=60,
                      data={"creation_id": cid, "access_token": token})
    if r.status_code != 200:
        raise PublishError(f"Instagram publication {r.status_code}: {r.text[:300]}")
    mid = r.json()["id"]
    link = requests.get(f"{IG}/{mid}", params={"fields": "permalink", "access_token": token}, timeout=30).json()
    if not link.get("permalink"):
        raise PublishError("Instagram: publication non confirmée")
    return link["permalink"], mid


def refresh_instagram_token() -> str | None:
    """Renouvelle le jeton longue durée (60 j). Appelé chaque semaine par le workflow."""
    token = secret("IG_ACCESS_TOKEN")
    if not token:
        return None
    r = requests.get(f"{IG.rsplit('/', 1)[0]}/refresh_access_token", timeout=30,
                     params={"grant_type": "ig_refresh_token", "access_token": token})
    r.raise_for_status()
    return r.json()["access_token"]


# ------------------------------------------------------------------ orchestration
def publish(platform: str, path: Path, meta: dict, public_url: str | None = None, retries: int = 2) -> dict:
    last = None
    for attempt in range(retries + 1):
        try:
            url = public_url or upload_media(path)
            pid = None
            if platform == "instagram":
                post_url, pid = instagram_post(url, meta)
            else:
                post_url = zernio_post(platform, url, meta)
            return {"ok": True, "url": post_url, "media_url": url, "id": pid}
        except (PublishError, requests.RequestException) as e:
            last = str(e)
            log.warning("Publication %s échec %s/%s: %s", platform, attempt + 1, retries + 1, last)
            if "manquant" in last or "non connecté" in last:
                break  # inutile de réessayer
            time.sleep(30 * (attempt + 1))
    return {"ok": False, "error": last}
