"""AUTO-AMÉLIORATION ET AUTO-RÉPARATION. Tourne sur GitHub avec Gemini : ne dépend ni de Claude ni de ses limites d'utilisation.

regard()  après chaque vidéo : l'IA REGARDE 9 images de la vidéo finie (texte coupé, joueurs cachés, plan vide…). Défaut grave = vidéo refaite,
          petit défaut = noté pour les leçons du lendemain.
regler()  après chaque vidéo : règle la longueur des textes sur le débit de voix mesuré (la vidéo reste sous la durée maximale).
sante()   à chaque passage du poller : vidéo refusée par une plateforme = renvoyée ; créneau sans vidéo = relancé ; sinon alerte Telegram.
bilan_soin() chaque matin : résumé de ce qui a été réparé et appris.
Tout ce que le système a le droit de changer seul est ici, avec des bornes. Il ne réécrit jamais son propre code.
"""
from __future__ import annotations

import datetime as dt
import statistics as st
import subprocess
from pathlib import Path

from .core import CFG, DATA, all_runs, log, read_json, write_json

REG, SOIN = DATA / "reglages.json", DATA / "soin.json"
BORNES = {"neon": (46, 74), "pixel": (48, 74), "tableau": (52, 80)}   # vidéos de 20 à 34 s
GRAVES = ("texte_illisible", "texte_coupe", "action_cachee", "ecran_vide", "image_cassee")


def _note(evenement: str):
    d = read_json(SOIN, {})
    d["journal"] = (d.get("journal") or [])[-60:] + [{"t": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "e": evenement[:300]}]
    write_json(SOIN, d)
    log.info("[soin] %s", evenement)


# ------------------------------------------------------------------ les 2 premières secondes : c'est là que 60 % des gens balaient (relevé YouTube du 28/12/2026)
def premieres_secondes(video: str, script: dict, run) -> dict:
    """{'reste': 0-100 ou None, 'graves': [...], 'conseils': [...], 'sombre': 0-1, 'bouge': n}. Mesures sans IA, puis un spectateur sévère (Gemini)."""
    import numpy as np
    from PIL import Image
    from .llm import ask
    base, T, ims = Path(video), (0.05, 0.6, 1.2, 2.0), []
    for i, t in enumerate(T):
        p = base.with_suffix(f".s{i}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t}", "-i", video, "-frames:v", "1", "-vf", "scale=300:-2", "-q:v", "3", str(p)], check=True)
        ims.append(Image.open(p).convert("RGB"))
    A = [np.asarray(im.convert("L"), float) for im in ims]
    sombre = float(np.mean([(a < 45).mean() for a in A]))
    bouge = float(np.mean([np.abs(x - y).mean() for x, y in zip(A, A[1:])]))
    out = {"reste": None, "graves": [], "conseils": [], "sombre": round(sombre, 2), "bouge": round(bouge, 1)}
    if sombre > 0.72:
        out["graves"].append(f"debut_noir : {sombre:.0%} de l'image presque noire dans les 2 premières secondes")
    if bouge < 2.0:
        out["graves"].append("debut_fige : rien ne bouge dans les 2 premières secondes")
    w, h = ims[0].size
    pl = Image.new("RGB", (w * 4 + 24, h), "white")
    for i, im in enumerate(ims):
        pl.paste(im, (i * (w + 8), 0))
    f = base.with_suffix(".debut.jpg")
    pl.save(f, quality=88)
    a = script.get("accroche") or {}
    try:
        d = ask(f"""Tu fais défiler TikTok d'un pouce, vite. Voici les images à 0 s, 0,6 s, 1,2 s et 2 s d'une vidéo de sport. Texte à l'écran : « {a.get('petit', '')} / {a.get('grand', '')} ». Voix : « {(script.get('plans') or [{}])[0].get('texte', '')} ».
Sois SÉVÈRE : en moyenne 6 personnes sur 10 balaient avant 2 secondes.
- reste : sur 100 fans de foot, combien restent après 2 secondes (moyenne 40, très bon 70) ;
- sujet_clair : comprend-on en 1 seconde de quoi ça parle ? (true/false)
- texte_ok : les mots affichés sont-ils de l'anglais correct qui veut dire quelque chose ? (true/false)
- raison : la première raison de balayer ;
- conseil : une consigne concrète pour la 1re image.
JSON : {{"reste":0,"sujet_clair":true,"texte_ok":true,"raison":"…","conseil":"…"}}""", run=run, temperature=0.1, images=[str(f)], use_cache=False, leger=True)
        out["reste"] = max(0, min(100, int(d.get("reste", 0))))
        if d.get("texte_ok") is False:
            out["graves"].append(f"accroche_absurde : « {a.get('grand', '')} » ({d.get('raison', '')})")
        out["conseils"] = [f"1re seconde : {c}" for c in (d.get("conseil"), None if d.get("sujet_clair", True) else "le sujet doit se comprendre en 1 seconde") if c]
    except Exception as e:
        log.warning("premières secondes, avis indisponible : %s", e)
    return out


# ------------------------------------------------------------------ regard sur la vidéo finie
def planche(video: str, duree: float, out: Path, n: int = 9) -> Path:
    pas = max(0.5, duree / n)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{pas / 2:.2f}", "-i", video, "-vf", f"fps=1/{pas:.3f},scale=340:-2,tile=3x3:padding=8",
                    "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    return out


def regard(video: dict, script: dict, run) -> dict:
    """Regard sur toute la vidéo + les 2 premières secondes, qui bloquent aussi (début noir, figé ou accroche absurde)."""
    r = _regard(video, script, run)
    try:
        r["debut"] = d = premieres_secondes(video["path"], script, run)
        if script.get("accroche"):                          # Shorts seulement : une vidéo longue peut s'ouvrir dans le noir
            r["graves"] = r["graves"] + d["graves"]
        r["conseils"] = (d["conseils"] + r["conseils"])[:4]
    except Exception as e:
        log.warning("premières secondes non mesurées : %s", e)
    return r


def _regard(video: dict, script: dict, run) -> dict:
    """Renvoie {'note':0-10,'graves':[…],'conseils':[…]}. Jamais bloquant si l'IA ne répond pas."""
    from .llm import ask
    try:
        img = planche(video["path"], video["duration"], Path(video["path"]).with_suffix(".planche.jpg"))
        d = ask(f"""Voici 9 images d'une vidéo finie, dans l'ordre (sport, animée par le code). Textes dits : {[p['texte'] for p in script['plans']]}
Regarde-la comme un spectateur sur téléphone et comme un directeur artistique.
- defauts : seulement ceux que tu VOIS vraiment, parmi {', '.join(GRAVES)}, ou "mineur : …". Une image prise en pleine transition n'est pas un défaut.
- note (0-10) : lisibilité, clarté de l'action, composition, envie de rester.
- conseils : 1 à 3 consignes concrètes de mise en scène pour les prochaines vidéos de ce format.
JSON : {{"note":0,"defauts":[{{"type":"…","image":1,"detail":"…"}}],"conseils":["…"]}}""", run=run, temperature=0.1, images=[str(img)], use_cache=False, leger=True)
    except Exception as e:
        log.warning("regard indisponible : %s", e)
        return {"note": None, "graves": [], "conseils": []}
    dfs = [x for x in d.get("defauts") or [] if isinstance(x, dict)]
    graves = [f"{x['type']} (image {x.get('image')}) : {x.get('detail', '')}" for x in dfs if x.get("type") in GRAVES]
    if isinstance(d.get("note"), (int, float)) and d["note"] >= 7:
        graves = []                                        # l'ensemble est bon : la remarque sert aux prochaines vidéos, sans bloquer celle-ci
    return {"note": d.get("note"), "graves": graves, "defauts": dfs[:6], "conseils": [str(c) for c in d.get("conseils") or []][:3]}


# ------------------------------------------------------------------ réglages mesurés
def mots_max(look: str, defaut: int) -> int:
    v = (read_json(REG, {}).get("mots_max") or {}).get(look)
    lo, hi = BORNES[look]
    return int(max(lo, min(hi, v))) if v else defaut


def regler(look: str, mots: int, duree: float):
    d = read_json(REG, {})
    m = d.setdefault("debits", {}).setdefault(look, [])
    m.append(round(mots / max(1.0, duree), 3))
    d["debits"][look] = m[-8:]
    if len(m) >= 3:
        cible = float(CFG["foot"].get("duree_visee", 48))
        lo, hi = BORNES[look]
        # débit prudent (le plus lent des mesures récentes, hors extrême) : on ne dépasse plus la durée
        neuf = int(max(lo, min(hi, sorted(m[-8:])[1 if len(m) > 4 else 0] * cible)))
        if d.setdefault("mots_max", {}).get(look) != neuf:
            d["mots_max"][look] = neuf
            _note(f"réglage : {look} = {neuf} mots max (débit mesuré {st.median(m):.2f} mot/s)")
    write_json(REG, d)


# ------------------------------------------------------------------ santé des publications
def sante(lancer) -> None:
    """lancer(commande) -> bool : démarre un run GitHub. Appelé par le poller."""
    from . import notify
    d = read_json(SOIN, {})
    now, fait = dt.datetime.now(dt.timezone.utc), d.setdefault("essais", {})
    runs = all_runs()[-40:]
    for r in runs:
        age = (now - dt.datetime.fromisoformat(r["created"])).total_seconds() / 3600
        if r.get("test") or r.get("status") != "done" or not 0.3 < age < 30:
            continue
        rates = {p: v for p, v in (r.get("videos") or {}).items() if v.get("decision") == "publier" and v.get("statut") == "échec"
                 and "réponse perdue" not in str(v.get("publish_error"))}
        if rates and fait.get(r["id"], 0) < 2:
            fait[r["id"]] = fait.get(r["id"], 0) + 1
            write_json(SOIN, d)
            ok = lancer(f"PUBLIER {r['id']}")
            _note(f"{', '.join(rates)} en échec sur {r['id']} : renvoi {'lancé' if ok else 'impossible'} ({fait[r['id']]}/2)")
            return
        if rates and fait.get(r["id"]) == 2:
            fait[r["id"]] = 3
            write_json(SOIN, d)
            err = " | ".join(f"{p} : {str(v.get('publish_error'))[:160]}" for p, v in rates.items())
            notify.send(f"🩺 2 renvois ratés pour {r['id']}. {err}\nVérifie que le compte est bien connecté, puis envoie PUBLIER {r['id']}")
            return
        manuel = [p for p, v in (r.get("videos") or {}).items() if v.get("statut") == "kit manuel"]
        cle = "deco-" + "-".join(manuel) + now.strftime("-%Y%m%d")
        if manuel and not fait.get(cle):
            fait[cle] = 1
            write_json(SOIN, d)
            notify.send(f"🩺 {', '.join(manuel)} : compte non connecté. Reconnecte-le (Zernio pour TikTok et YouTube, Buffer pour Instagram), puis PUBLIER {r['id']}")
            return
    # créneaux lancés mais restés sans vidéo : jusqu'à 4 relances, même un peu en retard (la vidéo sort alors aussitôt)
    cr = read_json(DATA / "creneaux.json", {})
    for iso, t_l in (cr.get("lances") or {}).items():
        t, tl = dt.datetime.fromisoformat(iso), dt.datetime.fromisoformat(t_l)
        dernier = dt.datetime.fromisoformat(d.get("relances", {}).get(iso, t_l))
        if (now - max(tl, dernier)).total_seconds() < 100 * 60 or now > t + dt.timedelta(hours=4) or fait.get("creneau-" + iso, 0) >= 4:
            continue
        if not any(r.get("heure") == iso and any(v.get("statut") for v in (r.get("videos") or {}).values()) for r in all_runs()):
            fait["creneau-" + iso] = fait.get("creneau-" + iso, 0) + 1
            d["relances"] = dict([*d.get("relances", {}).items(), (iso, now.isoformat())][-30:])
            write_json(SOIN, d)
            ok = lancer(f"AUTOFOOT {iso}")
            _note(f"créneau {iso} sans vidéo : relance {'faite' if ok else 'impossible'}")
            return
    if len(fait) > 300:
        d["essais"] = dict(list(fait.items())[-150:])
    write_json(SOIN, d)


DEBUT, FIN = "<!-- videos-postees:debut -->", "<!-- videos-postees:fin -->"


def memoire():
    """Tient à jour dans CLAUDE.md la liste des vidéos POSTÉES et leur concept (anti-doublons, pour Claude comme pour le système)."""
    from .core import ROOT, videos_postees
    p = ROOT / "CLAUDE.md"
    t = p.read_text(encoding="utf-8")
    if DEBUT not in t or FIN not in t:
        return
    lignes = [f"- {v['date']} · {v['format']} · **{v['titre']}** : {' '.join(str(v['concept']).split())[:260]} ({', '.join(v['ou'])})" for v in videos_postees()]
    neuf = t.split(DEBUT)[0] + DEBUT + "\n" + "\n".join(lignes) + "\n" + FIN + t.split(FIN, 1)[1]
    if neuf != t:
        p.write_text(neuf, encoding="utf-8")
        subprocess.run(["git", "add", "CLAUDE.md"], cwd=ROOT, check=False)      # part avec la sauvegarde d'état du poller


def bilan_soin() -> str | None:
    d = read_json(SOIN, {})
    hier = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).isoformat()
    j = [x["e"] for x in d.get("journal") or [] if x["t"] >= hier]
    lec = (read_json(DATA / "lecons_foot.json", {}).get("lecons") or [])[:3]
    if not j and not lec:
        return None
    return "🩺 Ce que j'ai réparé et appris seul en 24 h\n" + "\n".join("• " + x for x in j[-8:]) + ("\nRègles en cours :\n" + "\n".join("• " + x for x in lec) if lec else "")
