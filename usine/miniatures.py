"""Miniatures des vidéos longues : 1) ce qui marche sur YouTube pour CE sujet, 2) un brief, 3) trois miniatures au rendu cinéma,
4) un directeur artistique les note à côté des concurrentes, en taille téléphone. Sous 95/100 : on corrige et on recommence.

Les miniatures des autres servent uniquement à comprendre ce qui fonctionne (taille du texte, couleurs, cadrage) : jamais recopiées ni réutilisées.
Pas de visage inventé. Une photo détourée peut être fournie dans miniatures/photos/<nom>.png (fond transparent, droits vérifiés).
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import unicodedata
from pathlib import Path

import cv2
import numpy as np
import requests

from . import foot, studio
from .core import CFG, ROOT, log, secret
from .llm import LLMError, ask

W, H = 1280, 720
L = CFG.get("foot_long", {})
PHOTOS = ROOT / "miniatures" / "photos"
ROUGE, JAUNE = "#ff1f35", "#ffe11a"


# ------------------------------------------------------------------ 1. concurrence
def concurrence(requetes: list[str], d: Path, run=None) -> tuple[list[dict], str | None]:
    """Vidéos longues les plus vues sur le sujet (API YouTube officielle) + planche numérotée de leurs miniatures."""
    key, vus = secret("YOUTUBE_API_KEY"), {}
    if not key:
        return [], None
    depuis = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=900)).strftime("%Y-%m-%dT00:00:00Z")
    for q in requetes[:3]:
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=20, params={"part": "id", "q": q, "type": "video", "order": "viewCount",
                             "videoDuration": "medium", "publishedAfter": depuis, "maxResults": 12, "key": key})
            r.raise_for_status()
            ids = ",".join(x["id"]["videoId"] for x in r.json().get("items", []))
            v = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=20, params={"part": "snippet,statistics", "id": ids, "key": key})
            v.raise_for_status()
            for x in v.json().get("items", []):
                th = x["snippet"]["thumbnails"]
                vus[x["id"]] = {"titre": x["snippet"]["title"], "chaine": x["snippet"]["channelTitle"], "vues": int(x["statistics"].get("viewCount", 0)),
                                "url": (th.get("medium") or th["default"])["url"]}
        except Exception as e:
            log.warning("Miniatures concurrentes « %s » : %s", q, str(e)[:140])
    top, cases = sorted(vus.values(), key=lambda x: -x["vues"])[:9], []
    for i, x in enumerate(top):
        try:
            im = cv2.imdecode(np.frombuffer(requests.get(x["url"], timeout=20).content, np.uint8), cv2.IMREAD_COLOR)
            im = cv2.resize(im, (320, 180))
            cv2.rectangle(im, (0, 0), (40, 34), (0, 0, 0), -1)
            cv2.putText(im, str(i + 1), (8, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.95, (255, 255, 255), 2)
            cases.append(im)
        except Exception:
            cases.append(np.zeros((180, 320, 3), np.uint8))
    if not cases:
        return [], None
    cases += [np.zeros((180, 320, 3), np.uint8)] * (-len(cases) % 3)
    p = d / "concurrence.jpg"
    cv2.imwrite(str(p), np.vstack([np.hstack(cases[i:i + 3]) for i in range(0, len(cases), 3)]))
    return top, str(p)


# ------------------------------------------------------------------ 2. brief
def photos() -> dict[str, Path]:
    return {p.stem.lower().replace("_", "-"): p for p in PHOTOS.glob("*.png")} if PHOTOS.exists() else {}


def briefs(P: dict, titre: str, top: list[dict], planche: str | None, run, retours: str = "") -> list[dict]:
    ph = photos()
    joueurs = [{"nom": j.get("nom"), "n": j.get("n"), "equipe": e} for e in "AB" for j in (P.get("composition") or {}).get(e) or [] if isinstance(j, dict) and j.get("nom")]
    return ask(f"""Tu es le meilleur créateur de miniatures YouTube foot au monde. Vidéo (en anglais) : « {titre} ». {P.get('description', '')}
{'IMAGE JOINTE : miniatures des vidéos les plus vues sur ce sujet, numérotées. ' + json.dumps([{'n': i + 1, 'titre': x['titre'], 'vues': x['vues']} for i, x in enumerate(top)], ensure_ascii=False) if planche else ''}
Regarde ce qui fait cliquer (nombre de mots, contraste, sujet énorme, question posée), puis invente mieux. Interdit de recopier.
Notre atelier sait faire, au rendu cinéma (nuit, fumée, projecteurs) :
- "heros" : une FIGURE géante à droite ou à gauche : {'photo détourée au choix parmi ' + ', '.join(ph) + ' ; sinon ' if ph else ''}maillot géant vu de dos avec "numero" et "nom" ;
- "scene" : le vrai schéma de la vidéo en perspective, joueurs debout reliés en jaune, une ZONE ou un FANTÔME rouge « ? » là où il manque quelqu'un ;
- "texte" : 1 à 3 mots ANGLAIS (12 lettres max par ligne), le mot qui cogne entre *étoiles* (bande rouge). Il ajoute une question au titre, il ne le répète pas.
Une seule idée par miniature, lisible en 0,3 seconde sur un téléphone. Zéro mensonge : la vidéo doit répondre à la promesse.
Joueurs disponibles : {json.dumps(joueurs[:22], ensure_ascii=False)}
{('RETOURS DU DIRECTEUR ARTISTIQUE SUR LES ESSAIS PRÉCÉDENTS, À CORRIGER : ' + retours) if retours else ''}
JSON : {{"lecon":"ce qui marche sur ce sujet, 1 phrase","briefs":[3 briefs vraiment différents : {{"texte":"NO *STRIKER!*","cote_heros":"droite|gauche",
"photo":"nom de la photo ou null","numero":"9","nom":"","equipe":"A|B","fantome":true,"couleur":"rouge|bleu|or","taille_heros":0.8-1.25,"pourquoi":"…"}}]}}""",
               run=run, temperature=1.0, use_cache=False, images=[planche] if planche else None, timeout=120)


# ------------------------------------------------------------------ 3. atelier
TEINTES = {"rouge": ((26, 12, 165), "#ff1f35", "#7d0a1c"), "bleu": ((170, 70, 14), "#2f8bff", "#0b2f7d"), "or": ((20, 105, 165), "#ffb21a", "#6e4207")}


def _decor(teinte: str, seed: int, cote: str) -> tuple[bytes, bytes]:
    rng, yy_xx = np.random.default_rng(seed), np.mgrid[0:H, 0:W].astype(np.float32)
    yy, xx = yy_xx
    col = np.array(TEINTES[teinte][0], np.float32)
    cx = W * (0.75 if cote == "droite" else 0.25)

    def fbm():
        a, amp = np.zeros((H, W), np.float32), 1.0
        for i in range(6):
            n = 2 ** (i + 1)
            a += amp * cv2.resize(rng.random((n * 2 + 2, n * 3 + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
            amp *= .55
        a -= a.min()
        return a / a.max()
    bg = np.exp(-(((xx - cx) / 640) ** 2 + ((yy - 300) / 440) ** 2))[..., None] * col + np.array([10, 6, 12], np.float32)
    foule = np.minimum(cv2.GaussianBlur((rng.random((H, W)) > .985).astype(np.float32), (0, 0), 1.3) * np.clip(1 - np.abs(yy - 235) / 75, 0, 1) * 900, 100)
    bg += foule[..., None] * (col / 165 * .8 + .2)
    lum = np.zeros((H, W), np.float32)
    for i in range(34):
        cv2.circle(lum, (int(i / 33 * W), int(95 + 70 * (1 - ((i / 33 * W - W / 2) / (W / 2)) ** 2))), 4, 1., -1)
    bg += (cv2.GaussianBlur(lum, (0, 0), 3) * 420)[..., None] * .9 + (cv2.GaussianBlur(lum, (0, 0), 22) * 2400)[..., None] * (col / 165)
    bg += (np.clip((fbm() - .42) * 2.1, 0, 1) ** 1.3 * np.clip(1 - np.abs(xx - cx) / 720, 0, 1))[..., None] * col * 1.25
    fum = np.clip((fbm() - .45) * 2.4, 0, 1) * np.clip((yy - 480) / 230, 0, 1) * np.clip(1 - np.abs(xx - cx) / 520, 0, 1)
    f = np.dstack([np.full((H, W), int(c * .9), np.uint8) for c in col] + [(fum * 205).astype(np.uint8)])
    return cv2.imencode(".png", np.clip(bg, 0, 255).astype(np.uint8))[1].tobytes(), cv2.imencode(".png", f)[1].tobytes()


def _scene(P: dict, chs: list[dict], seed: int, d: Path, k: int, sans: bool) -> bytes:
    """Le plan le plus parlant de la vidéo, en vue télé, sans habillage."""
    choix = []
    for s in chs:
        etat: dict = {}
        for p in s["plans"]:
            if p.get("type") != "terrain":
                continue
            if p.get("reset"):
                etat = {}
            for q in p.get("pions") or []:
                etat[q["id"]] = {**etat.get(q["id"], {}), **q}
            deb = [dict(v) for v in etat.values()]
            for m in p.get("mouvements") or []:
                if m["id"] in etat:
                    etat[m["id"]].update(x=m["a"][0], y=m["a"][1])
            n = 3 * bool(p.get("liens")) + 2 * bool(p.get("zones")) + min(2, len(p.get("fleches") or [])) + bool(p.get("focus"))
            if len(deb) >= 12:
                choix.append((n, {"type": "terrain", "vue": "tele", "pions": deb, "mouvements": p.get("mouvements"), "fleches": p.get("fleches"), "liens": p.get("liens"),
                                  "zones": [{**z, "label": ""} for z in p.get("zones") or []], "ballon": p.get("ballon"), "s": 0, "e": 3.4, "_eq": s.get("equipes")}))
    choix.sort(key=lambda x: -x[0])
    plan = choix[min(k, len(choix) - 1)][1]
    for q in plan["pions"]:
        q["nom"] = ""
    cfg = {"look": "tableau", "style": "nuit", "nu": True, "seed": seed, "plans": [plan], "words": [], "accroche": None, "sport": "foot", "equipes": plan.pop("_eq") or P.get("equipes")}
    return list(studio.render_frames(cfg, 2.2, W, H, 2, foot.PAGE, studio.ARGS_2D))[-1]


def _heros(b: dict, P: dict) -> str:
    """Photo détourée fournie par le propriétaire, sinon maillot géant de dos, tête en contre-jour (aucun visage inventé)."""
    te, vif, _ = TEINTES[b["couleur"]]
    ph = photos().get(str(b.get("photo") or "").lower().replace(" ", "-").replace("_", "-"))
    if ph:
        im = cv2.imread(str(ph), cv2.IMREAD_UNCHANGED)
        h, w = im.shape[:2]
        x0 = 0 if b["cote"] == "gauche" else 0
        gx = cv2.Sobel(cv2.GaussianBlur(im[..., 3].astype(np.float32) / 255, (0, 0), w / 34), cv2.CV_32F, 1, 0, ksize=5)
        rim = np.clip((gx if b["cote"] == "gauche" else -gx) / (np.abs(gx).max() + 1e-6) * 1.6, 0, 1) * (im[..., 3] / 255)
        im = im.astype(np.float32)
        im[..., :3] = np.clip(im[..., :3] + (rim * (60 + 1.2 * im[..., :3].mean(2)))[..., None] * np.array(te, np.float32) / 165, 0, 255)
        e = 760 * b["taille"] / h
        dat = base64.b64encode(cv2.imencode(".png", im.astype(np.uint8))[1].tobytes()).decode()
        return f'<image href="data:image/png;base64,{dat}" x="{x0 - w * e / 2:.0f}" y="{720 - h * e:.0f}" width="{w * e:.0f}" height="{h * e:.0f}" filter="url(#ombre)"/>'
    eq = ((P.get("equipes") or {}).get(b["equipe"]) or {})
    c = np.array([int(str(eq.get("couleur") or "#1746d1").lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float)
    if c @ [.299, .587, .114] < 80:
        c = np.minimum(255, c * 1.45 + [14, 26, 62])
    t = lambda k: "rgb(" + ",".join(str(int(v)) for v in (np.clip(c * (1 + k), 0, 255) if k < 0 else c + (255 - c) * k)) + ")"   # noqa: E731
    enc = "#10131b" if c @ [.299, .587, .114] > 160 else "#ffffff"
    corps = "M-86,-250 C-150,-236 -262,-214 -316,-150 C-352,-104 -374,20 -392,150 L-268,196 C-262,120 -252,70 -236,30 C-226,170 -226,320 -236,520 L236,520 C226,320 226,170 236,30 C252,70 262,120 268,196 L392,150 C374,20 352,-104 316,-150 C262,-214 150,-236 86,-250 C50,-214 -50,-214 -86,-250 Z"
    nom = html.escape(str(b.get("nom") or "")[:12].upper())
    s = b["taille"]
    return f'''<defs><linearGradient id="mt" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t(-.72)}"/><stop offset=".28" stop-color="{t(-.18)}"/><stop offset=".5" stop-color="{t(.10)}"/><stop offset=".74" stop-color="{t(-.25)}"/><stop offset="1" stop-color="{t(-.8)}"/></linearGradient>
<linearGradient id="mv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".05"/><stop offset="1" stop-color="#000" stop-opacity=".62"/></linearGradient><clipPath id="cm"><path d="{corps}"/></clipPath>
<filter id="flou"><feGaussianBlur stdDeviation="16"/></filter><filter id="tissu"><feTurbulence type="fractalNoise" baseFrequency=".9 .5" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .5 -.12"/><feComposite in2="SourceGraphic" operator="in"/></filter></defs>
<g transform="translate(0,470) scale({s * .86:.2f})" filter="url(#ombre)"><g><path d="M-84,-238 C-78,-268 -72,-290 -70,-330 L70,-330 C72,-290 78,-268 84,-238 C50,-206 -50,-206 -84,-238 Z" fill="#100c12"/><path d="M0,-520 C62,-522 98,-480 97,-418 C104,-416 108,-402 104,-382 C101,-364 95,-354 88,-354 C78,-318 46,-296 0,-296 C-46,-296 -78,-318 -88,-354 C-95,-354 -101,-364 -104,-382 C-108,-402 -104,-416 -97,-418 C-98,-480 -62,-522 0,-520 Z" fill="#100c12"/>
<path d="M0,-520 C62,-522 98,-480 97,-418 C104,-416 108,-402 104,-382 C101,-364 95,-354 88,-354 C78,-318 46,-296 0,-296" fill="none" stroke="{vif}" stroke-width="9" opacity=".95" filter="url(#lu)"/><path d="M0,-520 C-62,-522 -98,-480 -97,-418 C-104,-416 -108,-402 -104,-382 C-101,-364 -95,-354 -88,-354 C-78,-318 -46,-296 0,-296" fill="none" stroke="#fff" stroke-width="4" opacity=".55"/>
<path d="{corps}" fill="url(#mt)"/><g clip-path="url(#cm)"><g filter="url(#flou)" fill="none" stroke="#000" stroke-width="26" opacity=".42"><path d="M-236,30 C-200,-60 -230,-120 -250,-190"/><path d="M236,30 C200,-60 230,-120 250,-190"/><path d="M-160,520 C-120,400 -170,300 -120,210"/><path d="M150,520 C130,420 180,330 120,230"/><path d="M-20,520 C10,450 -30,420 10,380"/></g><g filter="url(#flou)" fill="none" stroke="#fff" stroke-width="18" opacity=".22"><path d="M-190,480 C-150,360 -200,260 -150,170"/><path d="M90,500 C80,420 130,330 80,250"/><path d="M-280,-140 C-230,-170 -160,-190 -110,-200"/></g><path d="{corps}" fill="#000" filter="url(#tissu)" opacity=".55"/><path d="{corps}" fill="url(#mv)"/></g>
<path d="M86,-250 C150,-236 262,-214 316,-150 C352,-104 374,20 392,150" fill="none" stroke="{vif}" stroke-width="12" filter="url(#lu)"/><path d="M-86,-250 C-150,-236 -262,-214 -316,-150 C-352,-104 -374,20 -392,150" fill="none" stroke="#fff" stroke-width="5" opacity=".6"/><path d="M-86,-250 C-50,-214 50,-214 86,-250" fill="none" stroke="{t(.35)}" stroke-width="10"/>
{f'<text x="0" y="-84" text-anchor="middle" font-family="Anton" font-size="{min(92, 640 / max(4, len(nom)) * 1.15):.0f}" letter-spacing="5" fill="{enc}">{nom}</text>' if nom else ''}<text x="0" y="278" text-anchor="middle" font-family="Anton" font-size="{360 if len(str(b['numero'])) < 2 else 320}" fill="{enc}" stroke="{t(-.6)}" stroke-width="8" paint-order="stroke">{html.escape(str(b['numero'])[:2])}</text></g></g>'''


def _texte(txt: str, x: float, larg: float, ancre: str) -> str:
    mots = [(m.strip(), i % 2 == 1) for i, m in enumerate(str(txt).upper().split("*")) if m.strip()]
    if len(mots) == 1 and not mots[0][1] and " " in mots[0][0]:
        a, b = mots[0][0].rsplit(" ", 1)
        mots = [(a, False), (b, True)]
    larg_c = lambda m, t: sum({"I": .26, "!": .27, " ": .22, "1": .36, "M": .62, "W": .72}.get(c, .455) for c in m) * t     # noqa: E731
    out, y = [], 26
    for m, acc in mots[:3]:
        t = min(190 if len(mots) > 1 else 220, larg / max(.5, larg_c(m, 1)) * (.88 if acc else .97))
        lw, h = larg_c(m, t), t * 1.02
        m = html.escape(m)
        x0 = x if ancre == "start" else x - lw - (t * .3 if acc else 0)
        if acc:
            out.append(f'<rect x="{x0:.0f}" y="{y:.0f}" width="{lw + t * .34:.0f}" height="{h + 8:.0f}" rx="9" fill="#e30a20"/><text x="{x0 + t * .15:.0f}" y="{y + h * .9:.0f}" font-size="{t:.0f}" fill="#fff">{m}</text>')
        else:
            out.append(f'<text x="{x0:.0f}" y="{y + h * .86:.0f}" font-size="{t:.0f}" fill="#fff" stroke="#05060a" stroke-width="{t * .11:.0f}" paint-order="stroke" stroke-linejoin="round">{m}</text>')
        y += h + 20
    return f'<g font-family="Anton" filter="url(#sh)" transform="rotate(-2 {x:.0f} 120)">{"".join(out)}</g>'


def fabriquer(b: dict, P: dict, chs: list[dict], seed: int, out: Path, k: int = 0) -> Path:
    from playwright.sync_api import sync_playwright
    b = {"texte": "", "numero": "10", "nom": "", **{x: y for x, y in b.items() if y is not None}}
    norme = lambda x: "".join(c for c in unicodedata.normalize("NFKD", str(x or "").lower()) if c.isalnum())     # noqa: E731
    effectif = [(j, e) for e in "AB" for j in (P.get("composition") or {}).get(e) or [] if isinstance(j, dict)] + \
               [(j, j.get("equipe") or "A") for s in chs for p in s["plans"] for j in p.get("pions") or []]
    vrai = next(((j, e) for j, e in effectif if norme(b["nom"]) and norme(j.get("nom")) == norme(b["nom"])), None)
    if vrai:                                                    # nom, numéro et équipe viennent toujours de la composition
        b.update(nom=vrai[0]["nom"], numero=vrai[0].get("n") or b["numero"], equipe=vrai[1])
    else:
        b["nom"] = ""
    b["cote"] = "gauche" if "gauche" in str(b.get("cote_heros")) else "droite"
    b["couleur"] = b.get("couleur") if b.get("couleur") in TEINTES else "rouge"
    b["equipe"] = "B" if b.get("equipe") == "B" else "A"
    try:
        b["taille"] = max(.8, min(1.25, float(b.get("taille_heros") or 1)))
    except (TypeError, ValueError):
        b["taille"] = 1.0
    B = lambda x: base64.b64encode(x).decode()                 # noqa: E731
    bg, fum = _decor(b["couleur"], seed + k, b["cote"])
    sc = cv2.imdecode(np.frombuffer(_scene(P, chs, seed, out.parent, k, True), np.uint8), cv2.IMREAD_COLOR)
    vif, rng, d = TEINTES[b["couleur"]][1], np.random.default_rng(seed + k), b["cote"] == "droite"
    hx, tx = (948, 40) if d else (332, 1240)
    masque = "0 .60 #fff, .86 #000" if d else ""
    br = "".join(f'<circle cx="{rng.uniform(0, W):.0f}" cy="{rng.uniform(0, H):.0f}" r="{rng.choice([1, 1.5, 2, 3, 4])}" fill="{rng.choice(["#ff7a3c", "#ffd08a", "#ffffff"])}" opacity="{rng.uniform(.35, 1):.2f}"/>' for _ in range(95))
    fant = ""
    if str(b.get("fantome")).lower() == "true":
        fx = 330 if d else 950
        fant = (f'<polygon points="{fx - 110},400 {fx + 110},400 {fx + 78},664 {fx - 78},664" fill="url(#ray)"/><ellipse cx="{fx}" cy="664" rx="86" ry="26" fill="{ROUGE}" fill-opacity=".45" stroke="#ff5a6a" stroke-width="6" stroke-dasharray="16 9" filter="url(#lu)"/>'
                f'<g transform="translate({fx},660) scale(2.05)" filter="url(#lu)"><path d="M-12,0 L-14,-50 L-19,-82 Q-17,-94 -6,-95 L6,-95 Q17,-94 19,-82 L14,-50 L12,0 L3,0 L0,-36 L-3,0 Z" fill="{ROUGE}" fill-opacity=".25" stroke="#ff7b88" stroke-width="2.8" stroke-dasharray="7 4"/><circle cx="0" cy="-107" r="11" fill="{ROUGE}" fill-opacity=".25" stroke="#ff7b88" stroke-width="2.8" stroke-dasharray="7 4"/></g><text x="{fx}" y="560" text-anchor="middle" font-family="Anton" font-size="96" fill="#fff">?</text>')
    svg = f'''<!doctype html><style>@font-face{{font-family:Anton;src:url(data:font/ttf;base64,{B((ROOT / "assets/fonts/Anton-Regular.ttf").read_bytes())})}}body{{margin:0;background:#000}}</style>
<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><defs>
<filter id="lu" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="ombre" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="{-14 if d else 14}" dy="6" stdDeviation="24" flood-color="#000" flood-opacity=".95"/></filter>
<filter id="sh" x="-20%" y="-30%" width="150%" height="170%"><feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#000" flood-opacity=".95"/></filter>
<linearGradient id="ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ROUGE}" stop-opacity="0"/><stop offset="1" stop-color="{ROUGE}" stop-opacity=".55"/></linearGradient>
<linearGradient id="fo" x1="{0 if d else 1}" y1="0" x2="{1 if d else 0}" y2="0"><stop offset=".50" stop-color="#fff"/><stop offset=".80" stop-color="#000"/></linearGradient><linearGradient id="fh" x1="0" y1="0" x2="0" y2="1"><stop offset=".34" stop-color="#000"/><stop offset=".56" stop-color="#fff"/></linearGradient>
<mask id="mk"><rect width="{W}" height="{H}" fill="url(#fo)"/></mask><mask id="mh"><rect width="{W}" height="{H}" fill="url(#fh)"/></mask><radialGradient id="vg" cx=".5" cy=".5" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".75"/></radialGradient></defs>
<image href="data:image/png;base64,{B(bg)}" width="{W}" height="{H}"/><g mask="url(#mk)"><g mask="url(#mh)"><image href="data:image/png;base64,{B(cv2.imencode(".png", sc)[1].tobytes())}" x="{-170 if d else 170}" y="150" width="{W}" height="{H}"/></g></g>{fant}{br}
<g transform="translate({hx},0)">{_heros(b, P)}</g><image href="data:image/png;base64,{B(fum)}" width="{W}" height="{H}"/><rect width="{W}" height="{H}" fill="url(#vg)"/>{_texte(b["texte"], tx, 620, "start" if d else "end")}</svg>'''
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=studio._chrome(), args=["--disable-gpu"])
        pg = nav.new_page(viewport={"width": W, "height": H})
        pg.set_content(svg)
        pg.evaluate("document.fonts.ready.then(() => 1)")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(out), type="jpeg", quality=93)
        nav.close()
    return out


# ------------------------------------------------------------------ 4. jury
def juger(essais: list[Path], titre: str, planche: str | None, d: Path, run) -> list[dict]:
    """Chaque essai est vu en grand ET en 168 px (téléphone), à côté des concurrentes."""
    pl = []
    for i, p in enumerate(essais):
        im = cv2.imread(str(p))
        g, t = cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA), cv2.resize(im, (168, 94), interpolation=cv2.INTER_AREA)
        c = np.zeros((360, 640 + 188, 3), np.uint8)
        c[:, :640], c[133:227, 650:818] = g, t
        cv2.putText(c, "ABC"[i], (700, 90), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (255, 255, 255), 4)
        q = d / f"jury-{i}.jpg"
        cv2.imwrite(str(q), c)
        pl.append(str(q))
    e = ask(f"""Directeur artistique d'une agence de miniatures YouTube foot, réputé impitoyable. Vidéo : « {titre} ».
{'La 1re image montre les miniatures concurrentes les plus vues. ' if planche else ''}Les images suivantes sont nos essais {', '.join('ABC'[:len(essais)])} (en grand, et à droite en taille réelle de téléphone).
Note chaque essai : arret (0-30 : je m'arrête de scroller), lisible (0-20 : compris en 0,3 s en petit), curiosite (0-20 : je DOIS savoir), finition (0-20 : propre,
lumière, aucun défaut, aucun texte coupé ou caché, rien d'amateur), promesse (0-10 : honnête et complémentaire du titre). 95+ = elle bat toutes les concurrentes ;
la plupart des bonnes miniatures valent 80. "corrections" : 3 consignes concrètes maximum.
JSON : {{"notes":[{{"essai":"A","arret":0,"lisible":0,"curiosite":0,"finition":0,"promesse":0,"defaut_grave":null,"corrections":"…"}}]}}""",
            run=run, temperature=0.2, use_cache=False, images=([planche] if planche else []) + pl, timeout=150)
    out = []
    for i in range(len(essais)):
        n = next((x for x in e.get("notes") or [] if isinstance(x, dict) and str(x.get("essai", "")).strip().upper()[:1] == "ABC"[i]), {})
        tot = 0
        for k, m in (("arret", 30), ("lisible", 20), ("curiosite", 20), ("finition", 20), ("promesse", 10)):
            try:
                tot += max(0, min(m, int(float(n.get(k) or 0))))
            except (TypeError, ValueError):
                pass
        if n.get("defaut_grave") and str(n["defaut_grave"]).lower() not in ("null", "none", "aucun", "non", "no"):
            tot = min(tot, 80)
        out.append({"note": tot, "corrections": str(n.get("corrections", ""))[:500], "defaut": n.get("defaut_grave")})
    return out


def creer(P: dict, chs: list[dict], seed: int, out: Path, run) -> dict:
    """Écrit la meilleure miniature dans `out`. Renvoie {note, historique, lecon}. La note minimale est appliquée par l'appelant."""
    d, titre, mini = out.parent, P["titres"][0], int(L.get("miniature_note_min", 95))
    noms = [str((P.get("equipes") or {}).get(e, {}).get("nom", "")) for e in "A"]
    top, planche = concurrence([titre, f"{noms[0]} tactical analysis", *(P.get("tags") or [])[:1]], d, run)
    best, hist, retours, lecon = {"note": -1}, [], "", ""
    for tour in range(int(L.get("miniature_tours", 5))):
        try:
            r = briefs(P, titre, top, planche, run, retours)
            lecon, B = r.get("lecon", lecon), [b for b in r.get("briefs") or [] if isinstance(b, dict)][:3]
            faits = []
            for i, b in enumerate(B):
                try:
                    faits.append((b, fabriquer(b, P, chs, seed + 10 * tour, d / f"{out.stem}.essai{tour}{'abc'[i]}.png.jpg", i)))
                except Exception as e:
                    log.warning("Miniature %d%s impossible : %s", tour, "abc"[i], str(e)[:200])
            if not faits:
                continue
            notes = juger([p for _, p in faits], titre, planche, d, run)
        except LLMError as e:
            log.warning("Miniature : IA indisponible (%s)", str(e)[:160])
            break
        for (b, p), n in zip(faits, notes):
            hist.append({"tour": tour + 1, "texte": b.get("texte"), **n})
            if n["note"] > best["note"]:
                best = {**n, "brief": b, "fichier": str(p)}
        log.info("Miniatures tour %d : %s", tour + 1, [(h["texte"], h["note"]) for h in hist[-len(faits):]])
        if best["note"] >= mini:
            break
        retours = " | ".join(f"« {h['texte']} » {h['note']}/100 : {h['corrections']}" for h in sorted(hist, key=lambda h: -h["note"])[:4]) + f". Pars de la meilleure (« {best['brief'].get('texte')} ») et améliore-la."
    if best["note"] < 0:                                        # aucune IA : une miniature propre, mais jamais publiée sans note
        nom = str(P.get("miniature") or titre)
        fabriquer({"texte": nom, "equipe": "A"}, P, chs, seed, out)
        return {"note": 0, "historique": hist, "lecon": lecon}
    out.write_bytes(Path(best["fichier"]).read_bytes())
    return {"note": best["note"], "historique": hist, "lecon": lecon, "brief": best["brief"]}
