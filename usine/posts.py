"""Posts Instagram en images (hors vidéos) : le poller les programme tout seul dans Buffer, à l'heure exacte.

- séries : posts/<serie>.json (texte, heure de Paris) + images déjà dessinées dans posts/<serie>.zip (<id>/1.jpg, 2.jpg…, faites par usine/visuels.py) ;
- un post part dans Buffer `posts_images.avance_h` heures avant l'heure prévue : la file gratuite (10 max) reste libre pour les Reels ;
- mémoire : data/posts.json, écrite AVANT l'envoi → jamais deux fois le même post, même si le poller est coupé en plein milieu ;
- YouTube n'a pas d'API pour ces posts : ceux de plateforme « youtube » sont ignorés ici."""
from __future__ import annotations

import datetime as dt
import json
import tempfile
import zipfile
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from . import buffer_api, croissance, notify
from .core import CFG, DATA, ROOT, STOP_FILE, log, read_json, secret, write_json

DOSSIER, AUTO, ETAT = ROOT / "posts", DATA / "posts", DATA / "posts.json"      # séries écrites à la main / par posts_auto.py / mémoire
FINIS = ("publiée", "échec", "raté", "incertain")


def series() -> list[tuple[dict, Path]]:
    return [(json.loads(f.read_text(encoding="utf-8")), f) for d in (DOSSIER, AUTO) for f in sorted(d.glob("*.json"))]


def _tous() -> list[dict]:
    tz = ZoneInfo(CFG["publication"].get("fuseau", "Europe/Paris"))
    out = []
    for s, f in series():
        noms = []
        if f.with_suffix(".zip").exists():
            with zipfile.ZipFile(f.with_suffix(".zip")) as z:
                noms = z.namelist()
        for p in s["posts"]:
            if p["plateforme"] == "instagram":
                im = sorted((n for n in noms if n.startswith(p["id"] + "/") and n.endswith(".jpg")), key=lambda n: int(Path(n).stem))
                out.append({**p, "cle": f"{f.stem}/{p['id']}", "t": dt.datetime.fromisoformat(p["quand"]).replace(tzinfo=tz), "images": im, "zip": f.with_suffix(".zip")})
    return sorted(out, key=lambda p: p["t"])


def _envoyer(p: dict) -> str:
    """Crée le post dans Buffer (une image = post simple, plusieurs = carrousel). Rend son identifiant."""
    org, chan = buffer_api.canal()
    assets = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(p["zip"]) as z:
        for x, nom in zip(p["pages"], p["images"]):
            im = Path(z.extract(nom, tmp))
            assets.append({"image": {"id": buffer_api.envoyer(im, org), "metadata": {"altText": x["titre"].replace("*", "")[:400]}}})
    try:
        d = buffer_api.gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename "
                           "... on PostActionSuccess { post { id status } } ... on MutationError { message } } }",
                           {"i": {"channelId": chan, "text": croissance.avec_appel(p["texte"], "instagram", p["cle"])[:2200], "schedulingType": "automatic", "mode": "customScheduled",
                                  "dueAt": buffer_api.en_utc(p["t"].isoformat()), "assets": assets,
                                  "metadata": {"instagram": {"type": "post", "shouldShareToFeed": True}}}})
    except requests.RequestException as e:
        raise buffer_api.BufferIncertain(f"réponse perdue ({e.__class__.__name__}) : vérifie la file dans Buffer")
    r = d.get("createPost") or {}
    if not r.get("post"):
        raise buffer_api.BufferError(f"{r.get('__typename')}: {r.get('message')}")
    return buffer_api.PREFIXE + r["post"]["id"]


def passage(now: dt.datetime | None = None) -> None:
    """Appelé à chaque réveil du poller : programme ce qui approche, puis relève les liens de ce qui est sorti."""
    c = CFG.get("posts_images", {})
    if not c.get("actif", True) or STOP_FILE.exists() or not secret("BUFFER_API_KEY"):
        return
    now = now or dt.datetime.now(dt.timezone.utc)
    st = read_json(ETAT, {})
    relever(st, now)
    for p in _tous():
        e = st.get(p["cle"], {})
        if e.get("statut") in FINIS or (not e and (now - p["t"]).days >= 2):
            continue
        reste = (p["t"] - now).total_seconds()
        if e.get("statut") == "envoi":                       # coupé pendant l'envoi : on ne sait pas, donc on ne recommence pas
            st[p["cle"]] = {**e, "statut": "incertain"}
            write_json(ETAT, st)
            notify.send(f"⚠️ Post Instagram « {p['pages'][0]['titre'].replace('*', '')} » : envoi coupé, regarde dans Buffer s'il est programmé.")
        elif e.get("statut") == "programmée":
            if reste < -300:
                _suivre(p, e, -reste / 3600)
                st[p["cle"]] = e
                write_json(ETAT, st)
        elif reste <= float(c.get("avance_h", 5)) * 3600:
            if reste < 300:                                  # trop tard pour l'heure prévue : sorti dans 10 min, ou abandonné après 3 h
                if reste < -3 * 3600:
                    st[p["cle"]] = {"statut": "raté"}
                    write_json(ETAT, st)
                    notify.send(f"⚠️ Post Instagram « {p['pages'][0]['titre'].replace('*', '')} » abandonné : plus de 3 h de retard.")
                    continue
                p["t"] = now + dt.timedelta(minutes=10)
            _programmer(p, e, st)
            return                                           # un envoi par passage : le poller reste court


def _programmer(p: dict, e: dict, st: dict) -> None:
    n, titre = e.get("essais", 0) + 1, p["pages"][0]["titre"].replace("*", "")
    st[p["cle"]] = {"statut": "envoi", "essais": n}
    write_json(ETAT, st)
    try:
        if not p["images"] or len(p["images"]) != len(p["pages"]):
            raise buffer_api.BufferError(f"{len(p['images'])} images au lieu de {len(p['pages'])}")
        if not buffer_api.canal():
            raise buffer_api.BufferError("Instagram n'est pas connecté dans Buffer")
        pid = _envoyer(p)
        st[p["cle"]] = {"statut": "programmée", "post_id": pid, "pour": p["t"].isoformat()}
        log.info("post Instagram %s programmé pour %s", p["cle"], p["t"])
    except buffer_api.BufferIncertain as err:
        st[p["cle"]] = {"statut": "incertain", "essais": n, "erreur": str(err)}
        notify.send(f"⚠️ Post Instagram « {titre} » : {err}")
    except (buffer_api.BufferError, requests.RequestException, OSError) as err:
        fini = n >= 3
        st[p["cle"]] = {"statut": "échec" if fini else "à refaire", "essais": n, "erreur": str(err)[:300]}
        log.warning("post Instagram %s : %s", p["cle"], err)
        if fini:
            notify.send(f"❌ Post Instagram « {titre} » abandonné après 3 essais : {str(err)[:300]}")
    write_json(ETAT, st)


def _suivre(p: dict, e: dict, age_h: float) -> None:
    try:
        b = buffer_api.etat(e["post_id"])
    except (buffer_api.BufferError, requests.RequestException) as err:
        log.warning("suivi du post %s : %s", p["cle"], err)
        return
    titre = p["pages"][0]["titre"].replace("*", "")
    if b.get("externalLink"):
        e.update(statut="publiée", url=b["externalLink"])
        notify.send(f"🖼 Post Instagram en ligne : {titre}\n{e['url']}")
    elif b.get("status") == "error":
        e.update(statut="échec", erreur=(b.get("error") or {}).get("message") or "erreur Buffer")
        notify.send(f"❌ Post Instagram « {titre} » refusé : {e['erreur']}")
    elif b.get("status") == "sent" and age_h > 6:
        e.update(statut="publiée")


def relever(st: dict, now: dt.datetime) -> bool:
    """Un relevé par post, 3 jours après sa sortie (Buffer gratuit : appels comptés). Un seul par passage."""
    for p in _tous():
        e = st.get(p["cle"], {})
        if e.get("statut") == "publiée" and not e.get("vu") and 72 <= (now - p["t"]).total_seconds() / 3600 < 14 * 24:
            e["vu"] = True
            try:
                e["stats"] = buffer_api.stats(e["post_id"])
            except (buffer_api.BufferError, requests.RequestException) as err:
                log.warning("vues du post %s : %s", p["cle"], err)
            st[p["cle"]] = e
            write_json(ETAT, st)
            return True
    return False


def lecons() -> str:
    """Nos propres résultats Instagram, pour orienter les prochains posts (à partir de 6 relevés)."""
    st = read_json(ETAT, {})
    l = [(int(s.get("partages", 0)) * 5 + int(s.get("enregistrements", 0)) * 3 + int(s.get("likes", 0)) + int(s.get("commentaires", 0)), int(s.get("vues", 0)), p["pages"][0]["titre"].replace("*", ""))
         for p in _tous() if (s := st.get(p["cle"], {}).get("stats")) and s.get("vues")]
    if len(l) < 6:
        return ""
    l.sort(key=lambda x: (-x[0], -x[1]))
    f = lambda x: f"“{x[2]}” ({x[1]} views)"   # noqa: E731
    return "OUR OWN INSTAGRAM RESULTS. Worked best: " + "; ".join(map(f, l[:3])) + ". Worked worst: " + "; ".join(map(f, l[-3:])) + ". Do more of the first kind, never copy a title.\n"


def resume() -> str:
    st, tous = read_json(ETAT, {}), _tous()
    n = lambda *s: sum(1 for p in tous if st.get(p["cle"], {}).get("statut") in s)   # noqa: E731
    now = dt.datetime.now(dt.timezone.utc)
    suite = [p for p in tous if p["t"] > now and st.get(p["cle"], {}).get("statut") not in FINIS][:4]
    return (f"Posts Instagram : {n('publiée')} en ligne, {n('programmée')} programmés dans Buffer, {n('échec', 'raté', 'incertain')} à problème, {len(tous)} au total.\n"
            + ("\n".join(f"• {p['t']:%d/%m %H:%M} : {p['pages'][0]['titre'].replace('*', '')}" for p in suite) or "Plus rien de prévu : il faut une nouvelle série."))
