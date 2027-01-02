"""Mise en ligne par l'API officielle de YouTube, 0 € et sans intermédiaire (C'est le Pompon, Pancake Problems). Mirabilium reste chez Zernio.

Depuis le 02/11/2026, Google ne bloque plus en privé les vidéos envoyées par un projet non audité ; 100 envois par jour.
Secrets GitHub : YT_CLIENT_ID, YT_CLIENT_SECRET, puis YT_REFRESH_<CHAINE> (YT_REFRESH_POMPON, YT_REFRESH_PANCAKE).
Une vidéo, une chaîne : l'adresse @ de la chaîne reliée est relue AVANT chaque envoi ; un doute = rien ne part.
Jamais deux fois : les derniers titres de la chaîne (programmés compris) sont relus avant chaque envoi."""
from __future__ import annotations

import re
import time
from pathlib import Path

import requests

from . import chaines
from .core import log, secret

API, ENVOI = "https://www.googleapis.com/youtube/v3", "https://www.googleapis.com/upload/youtube/v3"
CATEGORIE = "1"                                           # Films et animation


class YoutubeError(RuntimeError):
    """Rien n'a été mis en ligne."""


class YoutubeIncertain(YoutubeError):
    """La vidéo est peut-être arrivée : ne jamais la renvoyer sans regarder dans Studio."""


def _cle(chaine: str) -> str:
    return "YT_REFRESH_" + re.sub(r"[^A-Z0-9]", "", chaine.upper())


def pret(chaine: str) -> bool:
    return chaine != chaines.ICI and all(secret(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", _cle(chaine)))


def _raison(r: requests.Response) -> str:
    """Le motif, jamais la réponse entière (dépôt public)."""
    try:
        e = r.json().get("error")
        return f"{r.status_code} {(e.get('errors') or [{}])[0].get('reason') or e.get('message', '')}"[:160] if isinstance(e, dict) else f"{r.status_code} {e}"[:160]
    except Exception:                                       # noqa: BLE001
        return str(r.status_code)


def _indice(chaine: str, motif: str) -> str:
    """Pourquoi Google refuse, d'après la FORME du code. Le code lui-même n'est jamais écrit nulle part."""
    k, t = _cle(chaine), secret(_cle(chaine)) or ""
    if "unauthorized_client" in motif or "invalid_client" in motif:
        return f"{k} n'a pas été créé avec le même YT_CLIENT_ID et YT_CLIENT_SECRET (case « Use your own OAuth credentials » de l'OAuth Playground)"
    if t.startswith("4/") or t.startswith("4%2F"):
        return f"{k} contient l'« Authorization code » (il commence par 4/). Il faut le « Refresh token », qui commence par 1//"
    if t.startswith("ya29"):
        return f"{k} contient l'« Access token » (ya29…). Il faut le « Refresh token », qui commence par 1//"
    if not t.startswith("1//"):
        return f"{k} n'est pas un « Refresh token » complet : il doit commencer par 1//"
    return f"{k} a la bonne forme mais Google l'a annulé : refais l'autorisation et remplace-le"


def _jeton(chaine: str) -> str:
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={"client_id": secret("YT_CLIENT_ID"), "client_secret": secret("YT_CLIENT_SECRET"), "refresh_token": secret(_cle(chaine)), "grant_type": "refresh_token"})
    if r.status_code != 200:
        m = _raison(r)
        raise YoutubeError(f"autorisation refusée ({m}) : {_indice(chaine, m)}")
    return r.json()["access_token"]


def _verifier(chaine: str, h: dict) -> tuple[str, str]:
    """(identifiant de la chaîne, liste de ses envois)."""
    r = requests.get(f"{API}/channels", params={"part": "snippet,contentDetails", "mine": "true"}, headers=h, timeout=30)
    if r.status_code != 200:
        raise YoutubeError(f"chaîne illisible ({_raison(r)})")
    L = r.json().get("items") or []
    voulue = chaines._net(chaines.toutes()[chaine]["poignee"])
    if len(L) != 1 or not voulue or chaines._net(L[0]["snippet"].get("customUrl")) != voulue:
        raise chaines.MauvaiseChaine(f"{_cle(chaine)} n'ouvre pas la chaîne {chaines.toutes()[chaine]['poignee']}. Rien n'est publié.")
    return L[0]["id"], ((L[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads", "")


def titres(envois: str, h: dict) -> list[dict]:
    """Les 50 dernières vidéos de la chaîne, programmées comprises : {"id", "titre", "court"}. court = None si la durée est inconnue."""
    r = requests.get(f"{API}/playlistItems", params={"part": "snippet", "playlistId": envois, "maxResults": 50}, headers=h, timeout=30)
    if r.status_code == 404:                                # chaîne encore vide : la liste n'existe pas
        return []
    if r.status_code != 200:
        raise YoutubeError(f"liste des vidéos illisible ({_raison(r)})")
    L = [{"id": x["snippet"]["resourceId"]["videoId"], "titre": x["snippet"]["title"], "court": None} for x in r.json().get("items") or []]
    if L:
        from .niche import duree
        r = requests.get(f"{API}/videos", params={"part": "contentDetails", "id": ",".join(x["id"] for x in L)}, headers=h, timeout=30)
        D = {x["id"]: duree(x.get("contentDetails", {}).get("duration", "")) for x in (r.json().get("items") or [] if r.status_code == 200 else []) if x.get("id")}
        for x in L:
            x["court"] = D[x["id"]] <= 180 if D.get(x["id"]) else None
    return L


def deja(titre: str, court: bool, L: list[dict]) -> str | None:
    """Déjà sur la chaîne ? Le propriétaire ajoute des #mots et change un peu les titres. Un film et son extrait peuvent porter le même titre : on compare court avec court."""
    from .veille.api import proche
    net = lambda t: re.sub(r"#\S+", " ", t)
    return next((x["id"] for x in L if x["court"] in (None, court) and (chaines._net(net(x["titre"])) == chaines._net(net(titre[:100])) or proche(net(x["titre"]), net(titre)) >= .6)), None)


_vu: dict = {}


def etat(chaine: str) -> dict:
    """{"ok", "dit", "titres"} : la chaîne répond-elle VRAIMENT ? Un secret présent ne prouve rien (31/12/2026 : code refusé, 9 Shorts refabriqués pour rien)."""
    if chaine not in _vu:
        try:
            if not pret(chaine):
                raise YoutubeError("il manque " + ", ".join(k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", _cle(chaine)) if not secret(k)))
            h = {"Authorization": f"Bearer {_jeton(chaine)}"}
            _, envois = _verifier(chaine, h)
            _vu[chaine] = {"ok": True, "dit": "reliée, elle publie toute seule", "titres": titres(envois, h)}
        except requests.RequestException as e:
            _vu[chaine] = {"ok": False, "dit": f"Google ne répond pas ({e.__class__.__name__})", "titres": [], "panne": True}
        except (YoutubeError, chaines.MauvaiseChaine) as e:
            _vu[chaine] = {"ok": False, "dit": str(e)[:300], "titres": []}
    return _vu[chaine]


def autres() -> list[str]:
    return [c for c, x in chaines.toutes().items() if c != chaines.ICI and (x.get("comptes") or {}).get("youtube")]


def bilan() -> str:
    """Commande Telegram YOUTUBE."""
    return "📺 Publication automatique\n" + "\n".join(f"{'✅' if (e := etat(c))['ok'] else '❌'} {chaines.toutes()[c]['nom']} : {e['dit']}" for c in autres())


def surveiller(prevenir) -> None:
    """Poller : un message quand une chaîne se relie ou se coupe, puis un rappel par jour au plus tant qu'elle est coupée."""
    import datetime as dt
    from .core import DATA, read_json, write_json
    f, j = DATA / "youtube_direct.json", dt.date.today().isoformat()
    d = read_json(f, {})
    for c in autres():
        e, a = etat(c), d.get(c, {})
        if e.get("panne"):
            continue
        if e["ok"] and not a.get("ok"):
            prevenir(f"✅ {chaines.toutes()[c]['nom']} est reliée : les vidéos en attente partent toutes seules, une par jour.")
        elif not e["ok"] and a.get("jour") != j:
            prevenir(f"❌ {chaines.toutes()[c]['nom']} ne publie pas seule : {e['dit']}.\nQuand c'est changé, envoie YOUTUBE pour vérifier tout de suite.")
        d[c] = {"ok": e["ok"], "jour": j}
    write_json(f, d)


def _envoyer(url: str, video: Path, h: dict) -> dict:
    """Envoi repris là où il s'est arrêté : une coupure ne crée jamais de doublon."""
    n, debut = video.stat().st_size, 0
    for essai in range(6):
        r = None
        try:
            with open(video, "rb") as f:
                f.seek(debut)
                r = requests.put(url, data=f, headers={**h, "Content-Length": str(n - debut), "Content-Range": f"bytes {debut}-{n - 1}/{n}"}, timeout=(30, 1800))
        except requests.RequestException as e:
            log.warning("envoi YouTube coupé : %s", e.__class__.__name__)
        for _ in range(2):
            if r is not None and r.status_code in (200, 201):
                return r.json()
            if r is not None and 400 <= r.status_code < 500 and r.status_code != 429:
                raise YoutubeError(f"vidéo refusée ({_raison(r)})")
            if r is not None and r.status_code == 308:
                break
            time.sleep(2 ** essai)
            try:                                            # où en est l'envoi ?
                r = requests.put(url, headers={**h, "Content-Length": "0", "Content-Range": f"bytes */{n}"}, timeout=60)
            except requests.RequestException:
                r = None
        if r is not None and r.status_code == 308:
            debut = int(r.headers["Range"].rsplit("-", 1)[1]) + 1 if r.headers.get("Range") else 0
    raise YoutubeIncertain("envoi interrompu : regarde dans YouTube Studio avant de la remettre")


def poster(chaine: str, video: Path, titre: str, texte: str, quand: str, tags: list | None = None, miniature: Path | None = None, court: bool = True) -> dict:
    """Envoie en privé avec une heure de sortie : YouTube la rend publique tout seul à « quand » (ISO avec fuseau)."""
    from .buffer_api import en_utc
    if not pret(chaine):
        raise YoutubeError(f"« {chaine} » n'est pas reliée à YouTube")
    h = {"Authorization": f"Bearer {_jeton(chaine)}"}
    (uc, envois), video = _verifier(chaine, h), Path(video)
    if v := deja(titre, court, titres(envois, h)):
        raise YoutubeError(f"déjà sur la chaîne, pas renvoyée : https://www.youtube.com/watch?v={v}")
    langue = chaines.toutes()[chaine]["langue"]
    corps = {"snippet": {"title": titre[:100], "description": texte[:4900], "tags": list(tags or []), "categoryId": CATEGORIE, "defaultLanguage": langue, "defaultAudioLanguage": langue},
             "status": {"privacyStatus": "private", "publishAt": en_utc(quand), "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
             "paidProductPlacementDetails": {"hasPaidProductPlacement": False}}
    r = requests.post(f"{ENVOI}/videos", params={"uploadType": "resumable", "part": ",".join(corps)}, json=corps, timeout=60,
                      headers={**h, "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(video.stat().st_size)})
    if r.status_code != 200 or not r.headers.get("Location"):
        raise YoutubeError(f"YouTube refuse la fiche ({_raison(r)})")
    v = _envoyer(r.headers["Location"], video, h)
    if v.get("snippet", {}).get("channelId") not in (None, uc):
        raise YoutubeIncertain(f"vidéo {v.get('id')} arrivée sur une autre chaîne : à retirer dans Studio")
    out = {"id": v["id"], "url": f"https://www.youtube.com/watch?v={v['id']}", "pour": quand, "miniature": None}
    if miniature and Path(miniature).exists():              # demande une chaîne vérifiée par téléphone ; jamais bloquant
        try:
            m = requests.post(f"{ENVOI}/thumbnails/set", params={"videoId": v["id"]}, headers={**h, "Content-Type": "image/jpeg"}, data=Path(miniature).read_bytes(), timeout=120)
            out["miniature"] = m.status_code == 200
        except requests.RequestException:
            out["miniature"] = False
    return out
