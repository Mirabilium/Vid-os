"""Publication : TikTok + YouTube via Zernio (apps déjà auditées par les plateformes), Instagram via l'API officielle
Meta (gratuite, hors quota Zernio) ou via Zernio (`publication.instagram_via`).

Règles :
- rien n'est déclaré « publié » sans URL renvoyée par la plateforme ;
- un compte non connecté n'est pas une erreur : la vidéo part en « kit manuel » (Telegram) ;
- une nouvelle tentative réutilise la même clé d'idempotence → jamais de doublon côté Zernio ;
- un upload YouTube long peut prendre plusieurs minutes : on suit le post (GET /posts/{id}) ; s'il n'est pas fini,
  il est noté « en cours » et le poller Telegram le termine plus tard (check_pending).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from . import buffer_api
from .core import CFG, log, secret

ZERNIO = "https://zernio.com/api/v1"          # ancienne version : corrigée jusqu'au 07/03/2027, reste en marche ensuite. Sert de secours.
ZERNIO2 = "https://api.zernio.com/v2"        # 28/12/2026 : même clé, mêmes identifiants de comptes et de posts
IG = "https://graph.instagram.com/v23.0"
P = CFG.get("publication", {})
YT = P.get("youtube", {})


class PublishError(Exception):
    pass


class NotConnected(PublishError):
    """Compte absent / clé absente : pas la peine de réessayer, on passe en kit manuel."""


# ------------------------------------------------------------------ Zernio : comptes et médias
def _zh():
    k = secret("ZERNIO_API_KEY")
    if not k:
        raise NotConnected("ZERNIO_API_KEY manquante")
    return {"Authorization": f"Bearer {k}"}


_ACCOUNTS: dict | None = None


def zernio_accounts() -> dict:
    global _ACCOUNTS
    if _ACCOUNTS is None:
        r = requests.get(f"{ZERNIO}/accounts", headers=_zh(), timeout=30)
        r.raise_for_status()
        data = r.json()
        items = data.get("accounts", data if isinstance(data, list) else [])
        _ACCOUNTS = {"": items}
    return _ACCOUNTS


def _v2() -> bool:
    return bool(P.get("zernio_v2", True))


def account_id(platform: str, chaine: str = "mirabilium") -> str:
    env = {"tiktok": "ZERNIO_TIKTOK_ACCOUNT_ID", "youtube": "ZERNIO_YOUTUBE_ACCOUNT_ID",
           "instagram": "ZERNIO_INSTAGRAM_ACCOUNT_ID"}[platform]
    acc = secret(env) if chaine == "mirabilium" else None  # le secret désigne le compte de Mirabilium, jamais celui d'une autre chaîne
    if not acc:                                            # jamais « le premier compte venu » : seulement celui de Mirabilium
        from .chaines import MauvaiseChaine, choisir_compte
        try:
            acc = choisir_compte(platform, zernio_accounts()[""], chaine)
        except MauvaiseChaine as e:
            raise NotConnected(str(e)) from e
    if not acc:
        raise NotConnected(f"Compte {platform} non connecté dans Zernio")
    return acc


def available(platform: str) -> bool:
    """Le compte est-il prêt à publier ? (sert à choisir entre publication auto et kit manuel)"""
    try:
        if platform == "instagram" and P.get("instagram_via") == "buffer":
            return bool(secret("BUFFER_API_KEY") and buffer_api.canal())
        if platform == "instagram" and P.get("instagram_via", "meta") == "meta" and secret("IG_ACCESS_TOKEN"):
            return bool(secret("IG_ACCESS_TOKEN") and secret("IG_USER_ID"))
        account_id(platform)
        return True
    except (PublishError, buffer_api.BufferError, requests.RequestException):
        return False


def _upload_v2(path: Path, content_type: str, size: int) -> str:
    r = requests.post(f"{ZERNIO2}/media/uploads", headers={**_zh(), "Idempotency-Key": str(uuid.uuid4())}, timeout=30,
                      json={"filename": path.name, "contentType": content_type, "size": size})
    if r.status_code != 201:
        raise PublishError(f"{r.status_code} {r.text[:200]}")
    d = r.json()
    with open(path, "rb") as f:
        up = requests.put(d["uploadUrl"], data=f, timeout=max(600, size // 400_000), headers={"Content-Type": content_type, "Content-Length": str(size)})
    if up.status_code not in (200, 201):
        raise PublishError(f"fichier refusé ({up.status_code})")
    r = requests.post(f"{ZERNIO2}/media/uploads/{d['id']}/complete", headers=_zh(), timeout=60)
    if r.status_code != 200:
        raise PublishError(f"fin d'envoi {r.status_code} {r.text[:200]}")
    return r.json()["url"]


def upload_media(path: Path, content_type: str = "video/mp4") -> str:
    """Envoie un fichier sur le stockage Zernio (5 Go max, URL valable 1 h pour l'envoi) → URL publique HTTPS.
    Un upload ne sert qu'à UN post (Zernio le supprime ensuite, ou après 1 jour s'il n'est pas utilisé)."""
    size = path.stat().st_size
    if _v2():
        try:
            return _upload_v2(path, content_type, size)
        except (PublishError, requests.RequestException, KeyError, ValueError) as e:      # un fichier envoyé pour rien ne publie rien : l'ancienne version prend le relais
            log.warning("envoi v2 : %s, on passe par l'ancienne version", str(e)[:200])
    r = requests.post(f"{ZERNIO}/media/presign", headers=_zh(), timeout=30,
                      json={"filename": path.name, "contentType": content_type, "size": size})
    if r.status_code != 200:
        raise PublishError(f"Zernio presign {r.status_code}: {r.text[:200]}")
    d = r.json()
    with open(path, "rb") as f:                       # flux : un fichier de 1 Go n'est jamais chargé en mémoire
        up = requests.put(d["uploadUrl"], data=f, timeout=max(600, size // 400_000),
                          headers={"Content-Type": content_type, "Content-Length": str(size)})
    if up.status_code not in (200, 201):
        raise PublishError(f"Envoi du fichier refusé ({up.status_code})")
    return d["publicUrl"]


def next_slot(hhmm: str, tz: str) -> str | None:
    """Prochain créneau « HH:MM » (heure locale) au moins 20 min dans le futur, en ISO local (sans décalage)."""
    if not hhmm:
        return None
    h, m = (int(x) for x in hhmm.split(":"))
    now = dt.datetime.now(ZoneInfo(tz))
    slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if slot < now + dt.timedelta(minutes=20):
        slot += dt.timedelta(days=1)
    return slot.strftime("%Y-%m-%dT%H:%M:%S")


# ------------------------------------------------------------------ Zernio : posts
def _caption(meta: dict) -> str:
    tags = " ".join(meta.get("hashtags") or [])
    return f"{meta.get('description', '')}\n\n{tags}".strip()


def sans_lien(t: str) -> str:
    """TikTok : aucune adresse web dans la légende (non cliquable, et nos 3 vidéos avec lien y ont fait 0 vue, contre ~80 sans lien, au 26/12/2026)."""
    out = []
    for x in t.split("\n"):
        y = re.sub(r"\s*:?\s*https?://\S+", "", x).rstrip()
        if y != x.rstrip() and re.fullmatch(r"\W*(sources?|liens?|links?)?\W*", y, re.I):
            continue                                       # ligne qui ne servait qu'au lien
        out.append(y)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def playlist_serie(nom: str) -> str | None:
    """Playlist YouTube de la série, créée au premier épisode. Un épisode en appelle un autre, et la playlist deviendra une « série de Shorts »
    (saisons, lecture à la suite, YouTube 23/09/2026) dès que « Nouvelle émission » apparaît dans Studio. Jamais bloquant : None au moindre souci."""
    cfg = (YT.get("playlists_series") or {}).get(nom)
    if not cfg:
        return None
    try:
        url = f"{ZERNIO}/accounts/{account_id('youtube')}/youtube-playlists"
        r = requests.get(url, headers=_zh(), timeout=30)
        r.raise_for_status()
        voulu = cfg["titre"].strip().lower()
        for x in r.json().get("playlists") or []:            # relue à chaque fois : jamais de doublon, jamais une playlist supprimée
            if str(x.get("title", "")).strip().lower() == voulu:
                return x.get("id")
        r = requests.post(url, headers=_zh(), json={"title": cfg["titre"], "description": cfg.get("description", ""), "privacy": "public"}, timeout=60)
        r.raise_for_status()
        return (r.json().get("playlist") or {}).get("id")
    except Exception as e:                                   # une playlist ne vaut pas une vidéo en retard
        log.warning("playlist %s : %s", nom, e)
        return None


def zernio_post(platform: str, video_url: str, meta: dict, key: str) -> dict:
    """Crée le post. Renvoie {"url"} si publié, {"post_id", "statut"} s'il est programmé ou encore en traitement."""
    entry: dict = {"platform": platform, "accountId": account_id(platform, meta.get("chaine") or "mirabilium")}
    media: dict = {"type": "video", "url": video_url}
    texte = sans_lien(_caption(meta)) if platform == "tiktok" else _caption(meta)
    body: dict = {"content": texte[:5000], "mediaItems": [media], "platforms": [entry]}
    if meta.get("programmer"):
        body["scheduledFor"] = meta["programmer"]
        body["timezone"] = P.get("fuseau", "Europe/Paris")
    else:
        body["publishNow"] = True
    if platform == "youtube":
        long = meta.get("format") == "long"
        psd = {"title": meta["titre"][:100], "visibility": YT.get("visibilite", "public"), "madeForKids": False,
               "categoryId": str(YT.get("categorie_long" if long else "categorie_short", "27")),
               # YouTube impose de signaler le contenu réaliste modifié/synthétique (voix IA, reconstitutions)
               "containsSyntheticMedia": bool(YT.get("divulgation_ia", True))}
        ici = (meta.get("chaine") or "mirabilium") == "mirabilium"        # les listes de lecture sont celles de Mirabilium
        pl = (YT.get("playlist_long") or playlist_serie("Longues") if long else playlist_serie(meta.get("serie") or "")) if ici else None
        if pl:
            psd["playlistId"] = pl
        if meta.get("premier_commentaire") and YT.get("premier_commentaire", True):
            psd["firstComment"] = meta["premier_commentaire"][:10000]
        entry["platformSpecificData"] = psd
        if meta.get("tags"):
            body["tags"] = [t.lstrip("#")[:30] for t in meta["tags"]][:15]
        if meta.get("miniature_url"):
            media["thumbnail"] = meta["miniature_url"]   # ignorée par YouTube tant que la chaîne n'est pas vérifiée
    elif platform == "tiktok":
        body["tiktokSettings"] = {"privacy_level": P.get("tiktok_confidentialite", "PUBLIC_TO_EVERYONE"),
                                  "allow_comment": True, "allow_duet": True, "allow_stitch": True,
                                  "video_cover_timestamp_ms": 1200,      # couverture = l'accroche à l'écran
                                  # voix de synthèse réaliste : TikTok impose l'étiquette « généré par IA »
                                  "video_made_with_ai": bool(P.get("tiktok_etiquette_ia", True)),
                                  "content_preview_confirmed": True, "express_consent_given": True}
    elif platform == "instagram":
        if meta.get("premier_commentaire"):
            entry["platformSpecificData"] = {"firstComment": meta["premier_commentaire"][:2000]}
    if _v2():
        post = _poster_v2(platform, body, key)
        if post is not None:
            return _suite(platform, post, meta)
    r = requests.post(f"{ZERNIO}/posts", headers={**_zh(), "Idempotency-Key": key}, json=body, timeout=600)
    if r.status_code not in (200, 201, 202, 207):
        raise PublishError(f"Zernio {platform} {r.status_code}: {r.text[:300]}")
    d = r.json()
    for res in d.get("platformResults", []):
        if res.get("status") == "failed":
            raise PublishError(f"Zernio {platform}: {res.get('error')}")
    return _suite(platform, d.get("post", {}), meta)


def _suite(platform: str, post: dict, meta: dict) -> dict:
    """Post créé (ancienne ou nouvelle version) : adresse, date prévue, ou suivi jusqu'au résultat."""
    url = _post_url(post)
    if url:
        return {"url": url, "post_id": post.get("_id") or post.get("id")}
    pid = post.get("_id") or post.get("id")
    if not pid:
        raise PublishError(f"Zernio {platform}: réponse sans identifiant de post")
    if post.get("status") == "scheduled":
        return {"post_id": pid, "statut": "programmée", "pour": meta.get("programmer")}
    return wait_post(pid, platform, minutes=8 if meta.get("format") != "long" else 25)


TIKTOK_V2 = {"privacy_level": "privacyLevel", "allow_comment": "allowComment", "allow_duet": "allowDuet", "allow_stitch": "allowStitch", "video_cover_timestamp_ms": "videoCoverTimestampMs",
             "video_made_with_ai": "videoMadeWithAi", "content_preview_confirmed": "contentPreviewConfirmed", "express_consent_given": "expressConsentGiven"}
_ENGAGES: set[str] = set()                                  # clés déjà tentées en v2 : jamais retentées en v1, sinon la vidéo pourrait sortir deux fois


def corps_v2(body: dict, key: str) -> dict:
    """Même demande, écrite pour la v2 : réglages dans platformOptions, tout champ inconnu est refusé par Zernio."""
    b = {k: v for k, v in body.items() if k not in ("tiktokSettings", "platforms")}
    b["platforms"] = []
    for e in body["platforms"]:
        o = dict(e.get("platformSpecificData") or {})
        if e["platform"] == "tiktok":
            o.update({TIKTOK_V2[k]: v for k, v in (body.get("tiktokSettings") or {}).items()})
        b["platforms"].append({"platform": e["platform"], "accountId": e["accountId"], **({"platformOptions": o} if o else {})})
    return {**b, "externalId": key}


def _poster_v2(platform: str, body: dict, key: str) -> dict | None:
    """Essai à blanc puis création. None = la v2 refuse la demande AVANT d'avoir rien créé : l'ancienne version peut publier sans risque de doublon."""
    b = corps_v2(body, key)
    if key not in _ENGAGES:
        try:
            r = requests.post(f"{ZERNIO2}/posts/validations", headers=_zh(), json=b, timeout=60)
            d = r.json() if r.status_code == 200 else {}
        except (requests.RequestException, ValueError) as e:
            log.warning("v2 injoignable (%s) : ancienne version", e.__class__.__name__)
            return None
        if not d.get("valid"):
            log.warning("v2 refuse la demande %s (%s) : ancienne version. %s", platform, r.status_code, (json.dumps(d.get("issues")) if d else r.text)[:400])
            return None
    _ENGAGES.add(key)
    r = requests.post(f"{ZERNIO2}/posts", headers={**_zh(), "Idempotency-Key": key}, json=b, timeout=600)
    if r.status_code in (200, 201, 202):
        return r.json()
    if r.status_code == 422 and "idempotency_key_reused" in r.text:       # le 1er essai avait bien créé le post : on le retrouve au lieu d'en refaire un
        L = requests.get(f"{ZERNIO2}/posts", headers=_zh(), params={"externalId": key, "limit": 1}, timeout=30).json().get("data") or []
        if L:
            return L[0]
    raise PublishError(f"Zernio {platform} {r.status_code}: {r.text[:300]}")


def _post_url(post: dict) -> str | None:
    for p in post.get("platforms", []):
        if p.get("platformPostUrl"):
            return p["platformPostUrl"]
    return None


def post_status(pid: str) -> dict:
    if _v2():
        r = requests.get(f"{ZERNIO2}/posts/{pid}", headers=_zh(), timeout=30)
        if r.status_code == 200:
            return r.json()
    r = requests.get(f"{ZERNIO}/posts/{pid}", headers=_zh(), timeout=30)
    r.raise_for_status()
    return r.json().get("post", {})


def annuler(pid: str) -> str | None:
    """Annule un post programmé chez Zernio. None = annulé, sinon la raison."""
    try:
        r = requests.delete(f"{ZERNIO}/posts/{pid}", headers=_zh(), timeout=30)
    except (requests.RequestException, PublishError) as e:
        return str(e)[:200]
    return None if r.status_code in (200, 204) else f"{r.status_code} {r.text[:150]}"


def _err(p: dict) -> str:
    """Texte de l'erreur d'une plateforme : `errorMessage` en v1, `error` (texte ou objet) en v2."""
    e = p.get("errorMessage") or p.get("error") or (p.get("platformError") or {}).get("message")
    return str(e.get("message") or e.get("code") if isinstance(e, dict) else e or "")


def wait_post(pid: str, platform: str, minutes: int) -> dict:
    """Suit un post en cours de traitement (upload YouTube d'une vidéo longue : plusieurs minutes)."""
    end = time.time() + minutes * 60
    while time.time() < end:
        time.sleep(20)
        try:
            post = post_status(pid)
        except requests.RequestException:
            continue
        url = _post_url(post)
        if url:
            return {"url": url, "post_id": pid}
        errs = [_err(p) for p in post.get("platforms", []) if p.get("status") == "failed"]
        if post.get("status") in ("failed", "cancelled") or errs:
            raise PublishError(f"Zernio {platform}: {', '.join(e for e in errs if e) or post.get('status')}")
    return {"post_id": pid, "statut": "en cours"}


# ------------------------------------------------------------------ Instagram (API Meta officielle)
def instagram_post(video_url: str, meta: dict) -> dict:
    token, uid = secret("IG_ACCESS_TOKEN"), secret("IG_USER_ID")
    if not token or not uid:
        raise NotConnected("IG_ACCESS_TOKEN / IG_USER_ID manquants")
    data = {"media_type": "REELS", "video_url": video_url, "caption": _caption(meta)[:2200],
            "share_to_feed": "true", "access_token": token}
    if meta.get("couverture_url"):
        data["cover_url"] = meta["couverture_url"]             # image de couverture du Reel (grille du profil)
    r = requests.post(f"{IG}/{uid}/media", timeout=60, data=data)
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
    if meta.get("premier_commentaire"):
        requests.post(f"{IG}/{mid}/comments", timeout=30,
                      data={"message": meta["premier_commentaire"][:2000], "access_token": token})
    return {"url": link["permalink"], "id": mid}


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
def publish(platform: str, path: Path, meta: dict, key: str | None = None, retries: int = 2) -> dict:
    """Publie une vidéo. Renvoie toujours un dict :
    {"ok": True, "url"} | {"ok": True, "post_id", "statut"} (programmée / en cours) |
    {"ok": False, "manuel": True, "error"} (compte absent → kit manuel) | {"ok": False, "error"}."""
    key = key or str(uuid.uuid4())
    last = None
    for attempt in range(retries + 1):
        try:
            if (meta.get("chaine") or "mirabilium") != "mirabilium" and platform != "youtube":
                raise NotConnected(f"« {meta['chaine']} » n'a pas de compte {platform}")          # TikTok et Instagram sont ceux de Mirabilium
            if platform == "instagram" and P.get("instagram_via") == "buffer":
                if not secret("BUFFER_API_KEY"):
                    raise NotConnected("BUFFER_API_KEY manquante")
                if not buffer_api.canal():
                    raise NotConnected("Instagram non connecté dans Buffer")
                return {"ok": True, **buffer_api.poster(path, _caption(meta), meta.get("programmer"), meta.get("musique"))}
            via_meta = (platform == "instagram" and P.get("instagram_via", "meta") == "meta"
                        and bool(secret("IG_ACCESS_TOKEN") and secret("IG_USER_ID")))   # sinon : Zernio
            if via_meta:
                if not (secret("IG_ACCESS_TOKEN") and secret("IG_USER_ID")):
                    raise NotConnected("Instagram non connecté (IG_ACCESS_TOKEN / IG_USER_ID)")
            else:
                account_id(platform, meta.get("chaine") or "mirabilium")   # vérifie le compte AVANT d'envoyer 1 Go
            m = dict(meta)
            if m.get("miniature") and platform == "youtube" and not m.get("miniature_url"):
                try:
                    m["miniature_url"] = upload_media(Path(m["miniature"]), "image/jpeg")
                except (PublishError, requests.RequestException, OSError) as e:
                    log.warning("Miniature non envoyée : %s", e)
            if m.get("couverture") and platform == "instagram" and not m.get("couverture_url"):
                try:
                    m["couverture_url"] = upload_media(Path(m["couverture"]), "image/jpeg")
                except (PublishError, requests.RequestException, OSError) as e:
                    log.warning("Couverture non envoyée : %s", e)
            url = upload_media(path)
            res = instagram_post(url, m) if via_meta else zernio_post(platform, url, m, key)
            return {"ok": True, **res}
        except NotConnected as e:
            log.info("Publication %s : %s → kit manuel", platform, e)
            return {"ok": False, "manuel": True, "error": str(e)}
        except buffer_api.BufferIncertain as e:             # peut-être déjà créé : jamais de 2e essai
            return {"ok": False, "error": str(e)}
        except (PublishError, buffer_api.BufferError, requests.RequestException, OSError) as e:
            last = str(e)
            log.warning("Publication %s échec %s/%s: %s", platform, attempt + 1, retries + 1, last)
            if "15 minutes" in last or "verif" in last.lower() or "BUFFER_API_KEY invalide" in last:
                break                                       # limite de chaîne non vérifiée : réessayer ne sert à rien
            time.sleep(30 * (attempt + 1))
    return {"ok": False, "error": last}


def _suivi_buffer(plat: str, v: dict, out: list[str]) -> bool:
    age_h = 0.0
    if v.get("programmee_pour"):
        t = dt.datetime.fromisoformat(buffer_api.en_utc(v["programmee_pour"]))
        age_h = (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 3600
        if age_h < 0:
            return False                                    # pas encore l'heure : on économise les appels
    if not secret("BUFFER_API_KEY"):
        return False
    try:
        e = buffer_api.etat(v["post_id"])
    except (buffer_api.BufferError, requests.RequestException) as err:
        log.warning("suivi Buffer : %s", err)
        return False
    if e.get("externalLink"):
        v["post_url"], v["statut"] = e["externalLink"], "publiée"
        out.append(f"✅ En ligne ({plat}) : {e['externalLink']}")
        return True
    if e.get("status") == "error":
        v["statut"], v["publish_error"] = "échec", (e.get("error") or {}).get("message") or "erreur Buffer"
        out.append(f"❌ Publication {plat} échouée : {v['publish_error']}")
        return True
    if e.get("status") == "sent" and age_h > 6:
        v["statut"] = "publiée"
        out.append(f"✅ {plat} : publiée d'après Buffer, mais Buffer ne donne pas le lien")
        return True
    return False


def check_pending(runs: list[dict]) -> list[str]:
    """Appelé par le poller : complète les posts programmés / en cours dont l'URL n'est pas encore connue."""
    out = []
    for d in runs:
        changed = False
        for plat, v in (d.get("videos") or {}).items():
            pid = v.get("post_id")
            if not pid or v.get("post_url") or v.get("statut") not in ("programmée", "en cours"):
                continue
            if pid.startswith(buffer_api.PREFIXE):
                changed = _suivi_buffer(plat, v, out) or changed
                continue
            if not secret("ZERNIO_API_KEY"):
                continue
            try:
                post = post_status(pid)
            except requests.RequestException:
                continue
            url = _post_url(post)
            if url:
                v["post_url"], v["statut"] = url, "publiée"
                out.append(f"✅ En ligne ({plat}) : {url}")
                changed = True
            elif post.get("status") in ("failed", "cancelled"):
                errs = ", ".join(_err(p) for p in post.get("platforms", []))
                v["statut"], v["publish_error"] = "échec", errs or post.get("status")
                out.append(f"❌ Publication {plat} échouée : {v['publish_error']}")
                changed = True
        d["_changed"] = changed
    return out
