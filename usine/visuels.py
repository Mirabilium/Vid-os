"""Images fixes (posts Instagram 1080x1350, posts YouTube 1080x1080) : même identité que les vidéos, le terrain sert de décor à tout.
Aucune photo, aucun blason : uniquement des dessins faits ici. Entrée = une série en JSON (posts/<serie>.json), sortie = une image JPEG par page.

  python -m usine.visuels posts/2026-12-23.json [id ...]

Une page tactique reprend une scène exacte d'une vidéo longue : "scene": [chapitre, plan, instant]."""
from __future__ import annotations

import html
import json
import re
import sys
import zipfile
from pathlib import Path

from . import dessins, foot, studio
from .core import ROOT

ROUGE, CRAIE, NUIT, OR, BLEU = "#ff2b40", "#f4f1e8", "#07090f", "#ffd21f", "#2f6fff"
TAILLES = {"instagram": (1080, 1350), "youtube": (1080, 1080)}
F = (ROOT / "assets" / "fonts").resolve().as_uri()
CSS = f"""@font-face{{font-family:A;src:url({F}/Anton-Regular.ttf)}}@font-face{{font-family:I;font-weight:600;src:url({F}/Inter_600SemiBold.ttf)}}
@font-face{{font-family:I;font-weight:800;src:url({F}/Inter_800ExtraBold.ttf)}}
*{{box-sizing:border-box;margin:0}}body{{width:var(--w);height:var(--h);background:{NUIT};color:{CRAIE};font:600 38px/1.36 I;overflow:hidden;position:relative}}
.t{{font:400 118px/1.04 A;text-transform:uppercase;letter-spacing:.2px;text-wrap:balance}}.t em,.p em{{font-style:normal;color:var(--e,{ROUGE})}}.p em{{color:{OR}}}
.bas{{position:absolute;left:72px;right:72px;bottom:54px;display:flex;justify-content:space-between;align-items:center;font:600 25px I;color:#aeb4c2}}
.bas b{{font:400 34px A;color:{CRAIE};letter-spacing:1px}}.tag{{font:400 36px/1 A;letter-spacing:1px;text-transform:uppercase;color:#fff;background:var(--c);padding:13px 20px 15px;display:inline-block}}
svg.f{{position:absolute;inset:0;width:100%;height:100%}}"""


def _t(s: str) -> str:
    """Texte échappé, *mot* = accent."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", html.escape(s)).replace("\n", "<br>")


def _bas(source: str, page: str = "", rubrique: str = "") -> str:
    return (f'<div class="bas"><b>MIRABILIUM <i style="font-style:normal;color:{OR};margin-left:14px">{html.escape(rubrique)}</i></b>'
            f'<span>{html.escape(source)}</span>{f"<b>{page}</b>" if page else ""}</div>'
            f'<div style="position:absolute;left:0;right:0;bottom:14px;text-align:center;font:400 26px/1 A;letter-spacing:1px;color:{CRAIE}">LIKE + FOLLOW <i style="font-style:normal;color:{ROUGE};margin:0 8px">/</i> FULL FILMS ON YOUTUBE @MIRABILIUM-K4T</div>')


FONDS = {"vert": ("#0f4e2e", "#125a35"), "rouge": ("#b3121f", "#c41a28"), "bleu": ("#1546b8", "#1b51cd"), "nuit": ("#0d1220", "#111829")}


def _decor(fond: str) -> str:
    """Décors hors du terrain, pour varier sans perdre notre patte : tableau à la craie, mur de la rue, tribune de nuit."""
    import random
    r, bas = random.Random(fond), f'<div style="position:absolute;left:0;right:0;bottom:0;height:106px;background:{NUIT}"></div>'
    if fond == "craie":
        s = '<rect width="1080" height="1350" fill="#1d2b2a"/>' + "".join(f'<path d="M{r.randint(-100, 900)} {r.randint(0, 1240)}q{r.randint(100, 300)} {r.randint(-60, 60)} {r.randint(300, 600)} {r.randint(-40, 40)}" stroke="#fff" stroke-width="{r.randint(30, 90)}" opacity=".025" fill="none"/>' for _ in range(16)) \
            + '<g fill="none" stroke="#f4f1e8" stroke-width="7" opacity=".3" stroke-linecap="round" stroke-dasharray="26 14"><path d="M90 1090C260 940 330 1130 500 960M860 640C1010 760 900 900 1000 1050"/></g><g fill="none" stroke="#f4f1e8" stroke-width="8" opacity=".34" stroke-linecap="round"><path d="M90 760l56 56M146 760l-56 56M930 560l56 56M986 560l-56 56M120 1000a34 34 0 1 0 1 0"/></g>'
    elif fond == "rue":
        s = '<rect width="1080" height="1350" fill="#7a3b2e"/>' + "".join(f'<rect x="{x * 180 - (90 if y % 2 else 0)}" y="{y * 62}" width="172" height="54" rx="4" fill="{r.choice(["#8a4535", "#944c3a", "#803f31", "#8f4a3c"])}"/>' for y in range(19) for x in range(7)) \
            + '<rect y="1080" width="1080" height="270" fill="#3b3f47"/><path d="M150 1080V600H930V1080" fill="none" stroke="#f4f1e8" stroke-width="16" opacity=".5"/><rect width="1080" height="1350" fill="url(#o)"/><defs><linearGradient id="o" x2="0" y2="1"><stop stop-color="#07090f" stop-opacity=".72"/><stop offset=".5" stop-color="#07090f" stop-opacity=".12"/></linearGradient></defs>'
    else:                                                   # tribune de nuit
        s = '<rect width="1080" height="1350" fill="#0b1026"/>' + "".join(f'<circle cx="{x * 44 + (22 if y % 2 else 0)}" cy="{470 + y * 40}" r="17" fill="{r.choice(["#26356e", "#1c2857", "#34458a", "#7a2338", "#a88a2c"])}"/>' for y in range(15) for x in range(26)) \
            + '<g fill="#fff"><path d="M0 0L420 1080H120Z" opacity=".07"/><path d="M1080 0L660 1080H960Z" opacity=".07"/></g><rect y="1050" width="1080" height="300" fill="#14613a"/><path d="M0 1064H1080" stroke="#f4f1e8" stroke-width="8" opacity=".6"/>'
    return f'<svg class="f" viewBox="0 0 1080 1350">{s}</svg>{bas}'


def _terrain(sombre: float = .0, fond: str = "vert") -> str:
    if fond not in FONDS:
        return _decor(fond)
    return _pelouse(sombre, fond)


def _pelouse(sombre: float, fond: str) -> str:
    """Pelouse vue du dessus, bandes de tonte et lignes à la craie : le décor commun à tous les posts."""
    b = "".join(f'<rect x="0" y="{k * 150}" width="1080" height="150" fill="{FONDS[fond][k % 2]}"/>' for k in range(9))
    return (f'<svg class="f" viewBox="0 0 1080 1350" preserveAspectRatio="xMidYMid slice">{b}<g fill="none" stroke="{CRAIE}" stroke-width="6" opacity=".5"><path d="M0 675H1080"/><circle cx="540" cy="675" r="190"/>'
            '<path d="M230-30V215H850V-30M390-30V60H690V-30M430 215a130 130 0 0 0 220 0M230 1380V1135H850V1380M430 1135a130 130 0 0 1 220 0"/></g>'
            f'<defs><radialGradient id="v" cx=".5" cy=".5" r=".78"><stop offset=".35" stop-color="{NUIT}" stop-opacity="{sombre}"/><stop offset="1" stop-color="{NUIT}" stop-opacity="{min(.95, sombre + .5)}"/></radialGradient></defs><rect width="1080" height="1350" fill="url(#v)"/></svg>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;height:106px;background:{NUIT}"></div>')


def plan(p: dict, equipes: dict, w: int, h: int, br) -> str:
    """Un moment du jeu dessiné par le même moteur que les vidéos → image en base64.
    `suite` : les scènes précédentes du chapitre, pour que chaque joueur soit là où la vidéo l'a laissé."""
    pl = [*p.get("suite", []), {k: v for k, v in p.items() if k != "suite"}]
    s = foot.normalize({"plans": [{**x, "texte": x.get("texte") or "x"} for x in pl], "accroche": {}}, "tableau")["plans"]
    s = [{**x, "s": 6.0 * i, "e": 6.0 * i + 6, "vues": [0.0]} for i, x in enumerate(s)]   # un seul angle : pas de marqueur « replay »
    pg = br.new_page()
    pg.goto(foot.PAGE.resolve().as_uri())
    pg.wait_for_function("typeof window.init==='function'")
    pg.evaluate("c=>window.init(c)", {"look": "tableau", "style": "nuit", "seed": p.get("seed", 3), "plans": s, "words": [], "accroche": None, "sport": "foot", "equipes": equipes,
                                      "sous_titres": False, "chapitre": "", "titre": "", "W": w, "H": h, "fps": 30})
    d = pg.evaluate(f"window.frame({6 * (len(s) - 1) + p.get('t', 3.0)})")
    pg.close()
    return d


def scene(script: dict, chapitre: int, i: int, t: float = 3.0) -> dict:
    """La scène i d'un chapitre de vidéo longue, sans ses textes d'écran, prête pour un post."""
    pl = [{a: b for a, b in p.items() if a not in ("titre", "choc", "stats", "cta", "effet")} for p in script["chapitres"][chapitre]["plans"][:i + 1]]
    return {**pl[-1], "suite": pl[:-1], "t": t, "vue": "tele"}


def _tag(x):
    return f'<span class="tag" style="--c:{x.get("tag_c", ROUGE)}">{_t(x["tag"])}</span>' if x.get("tag") else ""


def _img(x, h):
    return f'<img src="{x["_img"]}" style="position:absolute;left:0;top:0;width:100%;height:{h}px;object-fit:cover;object-position:top">'


def couverture(x, W, H):                                    # carrousel : première page
    return (_img(x, 850) + f'<div style="position:absolute;inset:0;background:linear-gradient(#07090f00 45%,{NUIT} 64%)"></div>'
            f'<div style="position:absolute;left:72px;right:72px;bottom:150px">{_tag(x)}<div class="t" style="font-size:{x.get("corps", 132)}px;margin-top:22px">{_t(x["titre"])}</div></div>')


def tactique(x, W, H):                                      # carrousel : une idée = un dessin + une phrase
    return (_img(x, 800) + f'<div style="position:absolute;left:72px;right:72px;top:842px"><div class="t" style="font-size:{x.get("corps", 98)}px">{_t(x["titre"])}</div>'
            f'<p class="p" style="margin-top:20px;font-size:47px">{_t(x["texte"])}</p></div>')


def choix(x, W, H):                                         # « tu es le coach » : la vraie situation, puis les réponses
    c = "".join(f'<div style="display:flex;align-items:center;gap:26px;margin-top:14px;height:92px;background:#ffffff14;padding:0 22px;font:400 54px A;text-transform:uppercase"><i style="font-style:normal;width:62px;height:62px;border-radius:50%;background:{[BLEU, ROUGE, "#c98f00"][j]};display:grid;place-items:center;font-size:36px">{"ABC"[j]}</i>{_t(o)}</div>' for j, o in enumerate(x["choix"]))
    h = 720 if len(x["choix"]) < 3 else 600
    return (_img(x, h) + f'<div style="position:absolute;left:0;right:0;top:{h - 30}px;bottom:0;background:{NUIT};padding:40px 72px">{_tag(x)}<div class="t" style="font-size:{x.get("corps", 88)}px;margin-top:20px">{_t(x["titre"])}</div>{c}</div>')


def situation(x, W, H):                                     # carré YouTube : la scène et la question
    return (_img(x, 700) + f'<div style="position:absolute;left:0;right:0;top:680px;bottom:0;background:{NUIT};padding:36px 66px"><div class="t" style="font-size:{x.get("corps", 112)}px">{_t(x["titre"])}</div></div>')


def fin(x, W, H):                                           # dernière page : renvoie vers la vidéo
    return (_terrain(.2) + f'<div style="position:absolute;left:72px;right:72px;top:300px">{_tag(x)}<div class="t" style="font-size:{x.get("corps", 168)}px;margin-top:30px">{_t(x["titre"])}</div><p class="p" style="margin-top:34px;font-size:46px">{_t(x["texte"])}</p></div>')


def nouvelle(x, W, H):                                      # annonce d'une vidéo longue : sa miniature entière + son titre
    return (_terrain(.35) + f'<div style="position:absolute;left:72px;right:72px;top:86px"><span class="tag" style="--c:{ROUGE};font-size:64px;padding:18px 28px 22px">New video</span></div>'
            f'<img src="{x["_img"]}" style="position:absolute;left:36px;top:240px;width:1008px;height:567px;object-fit:cover;border:8px solid {CRAIE};box-shadow:0 24px 60px #000b">'
            f'<div style="position:absolute;left:72px;right:72px;top:860px"><div class="t" style="font-size:{x.get("corps", 96)}px">{_t(x["titre"])}</div><p class="p" style="margin-top:22px;font-size:44px">Watch it now on YouTube. <em>Link in bio.</em></p></div>')


def dessin(x, W, H):                                        # titre en haut, personnages dessinés en bas : couverture ou page de carrousel
    f = x.get("fond", "vert")
    sol = f'<ellipse cx="540" cy="1190" rx="640" ry="90" fill="{NUIT}" opacity=".28"/>'
    num = f'<div style="position:absolute;right:56px;top:34px;font:400 190px/1 A;color:{CRAIE};opacity:.2">{x["n"]}</div>' if x.get("n") else ""
    sc = "".join(dessins.but(*o["but"]) for o in x.get("objets", []) if "but" in o) + "".join(dessins.joueur(**{"x": 540, "y": 1180, "k": 1.12, **p}) for p in x.get("persos", [])) \
        + "".join(dessins.maillot(**o["maillot"]) for o in x.get("objets", []) if "maillot" in o) + "".join(dessins.ballon(*o["ballon"]) for o in x.get("objets", []) if "ballon" in o)
    bulle = "".join(f'<div style="position:absolute;left:{b[0]}px;top:{b[1]}px;background:#fff;color:{NUIT};border:8px solid {NUIT};border-radius:30px;padding:14px 26px 18px;font:400 50px/1.05 A;max-width:{b[3] if len(b) > 3 else 380}px;text-transform:uppercase">{_t(b[2])}</div>' for b in x.get("bulles", []))
    return (_terrain(.05 if f != "vert" else .18, f) + num + f'<svg class="f" viewBox="0 0 1080 1350">{sol}{sc}</svg>{bulle}'
            f'<div style="position:absolute;left:72px;right:72px;top:{66 if x.get("tag") else 74}px;--e:{OR if f in ("rouge", "bleu", "rue") else ROUGE}">{_tag({**x, "tag_c": NUIT if f == "rouge" else ROUGE})}<div class="t" data-h style="font-size:{x.get("corps", 128)}px;margin-top:{22 if x.get("tag") else 0}px">{_t(x["titre"])}</div>'
            + (f'<p class="p" data-h2 style="margin-top:18px;font-size:44px;text-shadow:0 2px 12px #0008">{_t(x["texte"])}</p>' if x.get("texte") else "") + "</div>"
            + f'<i data-b style="position:absolute;left:540px;top:{x.get("haut", 520)}px;width:1px;height:1px"></i>')


def chiffre(x, W, H):                                       # deux joueurs, un seul chiffre par page, le score monte en glissant
    (na, va, ca, ta), (nb, vb, cb, tb) = x["a"], x["b"]
    c = lambda nom, v, coul, num, cx, g: (f'<div style="position:absolute;left:{cx - 250}px;width:500px;top:760px;text-align:center"><div class="t" style="font-size:210px;color:{OR if g else CRAIE}">{v}</div><div class="t" style="font-size:62px;margin-top:4px">{_t(nom)}</div></div>')   # noqa: E731
    return (_terrain(.2) + f'<svg class="f" viewBox="0 0 1080 1350">{dessins.maillot(290, 570, 1.18, ca, ta)}{dessins.maillot(790, 570, 1.18, cb, tb)}</svg>'
            f'<div style="position:absolute;left:0;right:0;top:0;background:{NUIT}f0;padding:46px 60px 40px;text-align:center"><div class="t" style="font-size:{x.get("corps", 116)}px">{_t(x["titre"])}</div></div>'
            + c(na, va, ca, ta, 290, va > vb) + c(nb, vb, cb, tb, 790, vb > va)
            + f'<div style="position:absolute;left:290px;right:290px;top:1112px;background:{ROUGE};text-align:center;font:400 70px/1 A;padding:14px 0 20px">{x["score"]}</div>')


def equipe(x, W, H):                                        # un choix d'équipe : un maillot par joueur, prix, total
    n = len(x["joueurs"])
    cx = [540 + (i - (n - 1) / 2) * 325 for i in range(n)]
    return (_terrain(.15) + '<svg class="f" viewBox="0 0 1080 1350">' + "".join(dessins.maillot(a, 660 if i % 2 else 730, 1.02, j[2], j[3], j[4] if len(j) > 4 else "") for i, (a, j) in enumerate(zip(cx, x["joueurs"]))) + "</svg>"
            f'<div style="position:absolute;left:0;right:0;top:0;background:{NUIT}f0;padding:46px 60px 40px"><div class="t" style="font-size:{x.get("corps", 124)}px">{_t(x["titre"])}</div></div>'
            + "".join(f'<div style="position:absolute;left:{a - 160:.0f}px;width:320px;top:{800 if i % 2 else 870}px;text-align:center"><div class="t" style="font-size:54px">{_t(j[0])}</div><div class="t" style="font-size:74px;color:{OR}">{_t(j[1])}</div></div>' for i, (a, j) in enumerate(zip(cx, x["joueurs"])))
            + f'<p class="p" style="position:absolute;left:72px;right:72px;top:1090px;text-align:center;font-size:48px">{_t(x["texte"])}</p>')


def question(x, W, H):                                      # sondage ou quiz : chaque réponse est un joueur placé sur le terrain
    k, y = H / 1080, lambda v: v * H / 1080                  # noqa: E731
    place = {2: [(290, 660), (790, 660)], 3: [(540, 490), (270, 755), (810, 755)], 4: [(540, 415), (225, 610), (855, 610), (540, 805)]}[len(x["choix"])]
    r = 150 if k > 1.1 else 134
    c = "".join(f'<div style="position:absolute;left:{a - 235}px;width:470px;top:{y(b) - r / 2}px;text-align:center"><span data-b style="width:{r}px;height:{r}px;border-radius:50%;border:8px solid #fff;background:{[BLEU, ROUGE, "#c98f00", "#7a3cff"][i]};display:inline-grid;place-items:center;font:400 {r * .56:.0f}px/1 A;box-shadow:0 14px 30px #0009">{"ABCD"[i]}</span>'
                f'<div style="font:400 {x.get("nom", 58)}px/1.05 A;text-transform:uppercase;margin-top:8px;text-shadow:0 4px 0 #000a,0 0 24px #000">{_t(o)}</div></div>' for i, ((a, b), o) in enumerate(zip(place, x["choix"])))
    return _terrain(.12) + f'<div data-h style="position:absolute;left:0;right:0;top:0;background:{NUIT}f0;padding:42px 60px 38px"><div class="t" style="font-size:{x.get("corps", 104)}px">{_t(x["titre"])}</div></div>{c}'


def duel(x, W, H):                                          # deux joueurs face à face, chaque ligne montre qui mène
    li = "".join(f'<div style="display:grid;grid-template-columns:250px 1fr 250px;align-items:center;height:128px;margin-top:12px"><span style="background:{BLEU if a > b else NUIT + "d9"};height:128px;display:grid;place-items:center;font:400 84px A">{a}</span>'
                 f'<span style="background:{NUIT}d9;height:128px;display:grid;place-items:center;font:400 42px A;text-transform:uppercase">{_t(n)}</span><span style="background:{ROUGE if b > a else NUIT + "d9"};height:128px;display:grid;place-items:center;font:400 84px A">{b}</span></div>' for n, a, b in x["lignes"])
    return (f'<div style="position:absolute;inset:0;background:linear-gradient(100deg,{BLEU} 50%,{ROUGE} 50.2%);height:430px"></div><div style="position:absolute;left:0;right:0;top:430px;bottom:0">{_terrain(.3)}</div>'
            f'<div class="t" style="position:absolute;left:60px;top:60px;font-size:150px">{_t(x["a"])}</div><div class="t" style="position:absolute;right:60px;top:228px;font-size:150px">{_t(x["b"])}</div>'
            f'<div style="position:absolute;left:60px;right:60px;top:452px">{li}</div><div class="t" style="position:absolute;left:0;right:0;bottom:140px;text-align:center;font-size:62px">{_t(x["titre"])}</div>')


def classement(x, W, H):                                    # rang, nom, barre proportionnelle, valeur
    m = max(v for _, v, *_ in x["lignes"])
    li = "".join(f'<div style="position:relative;height:{x.get("haut", 118)}px;margin-top:12px;background:{NUIT}d9"><i style="position:absolute;inset:0 auto 0 0;width:{100 * v / m if x.get("barres", True) else (100 if k else 0)}%;background:{ROUGE if k else "#ffffff24"}"></i>'
                 f'<div style="position:relative;display:flex;align-items:center;height:100%;padding:0 30px;font:400 62px A;text-transform:uppercase"><span style="width:96px;opacity:.75">{r}</span><span style="flex:1">{_t(n)}</span><span style="font-size:84px">{v}</span></div></div>' for n, v, r, k in x["lignes"])
    return (_terrain(.3) + f'<div style="position:absolute;left:72px;right:72px;top:70px"><div class="t" style="font-size:{x.get("corps", 132)}px">{_t(x["titre"])}</div><p style="margin-top:18px;font-size:38px">{_t(x["texte"])}</p></div>'
            f'<div style="position:absolute;left:72px;right:72px;bottom:134px">{li}</div>')


def recit(x, W, H):                                         # histoire : le maillot 14 traverse le terrain de page en page ; brouillard possible
    a, b = x["pos"]
    return (_terrain(.2) + f'<svg class="f" viewBox="0 0 1080 1350"><g transform="translate({a} {b})"><ellipse cx="6" cy="128" rx="120" ry="22" fill="#000" opacity=".45"/><path d="M-62-118C-30-88 30-88 62-118L150-74 116 14 78-4V118H-78V-4L-116 14-150-74Z" fill="{x.get("maillot", CRAIE)}"/>'
            f'<path d="M-40-106V118H40V-106C20-94-20-94-40-106Z" fill="{x.get("bande", ROUGE)}"/><text x="0" y="66" text-anchor="middle" font-family="A" font-size="112" fill="#fff" stroke="{NUIT}" stroke-width="10" paint-order="stroke">{x.get("num", 14)}</text></g></svg>'
            f'<div style="position:absolute;inset:0;background:radial-gradient(circle at 30% 30%,#e9eef0 0,#dfe6e8cc 40%,#dfe6e888);opacity:{x.get("brume", 0)}"></div>'
            f'<div style="position:absolute;left:0;right:0;bottom:0;background:{NUIT}f2;padding:44px 72px 150px"><div class="t" style="font-size:{x.get("corps", 150)}px">{_t(x["titre"])}</div><p class="p" style="margin-top:20px;font-size:41px">{_t(x["texte"])}</p></div>')


def ouverte(x, W, H):                                       # avis tranché, question ouverte, phrase à finir : le texte prend toute la page
    f = x.get("fond", "vert")
    return (_terrain(.05 if f != "vert" else .3, f) + f'<div style="position:absolute;left:72px;right:72px;top:{int(H * .13)}px;--e:{ROUGE if f in ("vert", "nuit") else OR}">'
            f'<span class="tag" style="--c:{NUIT if f == "rouge" else ROUGE}">{_t(x["tag"])}</span><div class="t" style="font-size:{x.get("corps", 168)}px;margin-top:34px">{_t(x["titre"])}</div>'
            f'<p class="p" style="margin-top:40px;font-size:48px">{_t(x["texte"])}</p></div>')


def budget(x, W, H):                                        # « compose ton équipe avec 9 $ » : un prix par ligne, un choix par colonne
    n = len(x["colonnes"])
    g = f"display:grid;grid-template-columns:120px repeat({n},1fr);gap:10px;align-items:center"
    t = "".join(f'<div style="text-align:center;font:400 38px A;text-transform:uppercase;color:{OR}">{_t(c)}</div>' for c in x["colonnes"])
    li = "".join(f'<div style="{g};margin-top:12px"><span style="background:{ROUGE};height:122px;display:grid;place-items:center;font:400 66px A">${p}</span>'
                 + "".join(f'<span style="background:{NUIT}d9;height:122px;display:grid;place-items:center;text-align:center;font:400 {x.get("nom", 44)}px/1.05 A;text-transform:uppercase">{_t(v)}</span>' for v in noms) + "</div>" for p, *noms in x["lignes"])
    return (_terrain(.3) + f'<div data-h style="position:absolute;left:72px;right:72px;top:64px"><div class="t" style="font-size:{x.get("corps", 124)}px">{_t(x["titre"])}</div></div>'
            f'<div data-b style="position:absolute;left:60px;right:60px;bottom:134px"><div style="{g}"><i></i>{t}</div>{li}</div>')


DEFAUT = {"couverture": 132, "tactique": 98, "choix": 88, "situation": 112, "fin": 168, "question": 104, "classement": 132, "recit": 150, "ouverte": 168, "budget": 124, "nouvelle": 96, "dessin": 128, "chiffre": 116, "equipe": 124}
HORS = """()=>{const T=e=>e.getBoundingClientRect(),bas=T(document.querySelector('.bas')).top,h=document.querySelector('[data-h]');
const o=[...document.querySelectorAll('.t,p,span,.tag')].filter(e=>{const r=T(e);return r.right>innerWidth-20||e.scrollWidth>e.clientWidth+4&&e.clientWidth>0||(!e.closest('.bas')&&r.bottom>bas)}).map(e=>e.textContent.slice(0,40));
const h2=document.querySelector('[data-h2]');if(h2&&T(h2).bottom>T(document.querySelector('[data-b]')).top)o.push('texte sur le dessin');
if(h)for(const b of document.querySelectorAll('[data-b]'))if(T(b).top<T(h).bottom+8)o.push('titre trop haut');return o}"""
MODELES = {f.__name__: f for f in (ouverte, dessin, chiffre, equipe, nouvelle, budget, couverture, tactique, choix, situation, fin, question, duel, classement, recit)}


def rendre(post: dict, dossier: Path, br, script: dict | None = None) -> list[Path]:
    """Dessine toutes les pages d'un post dans dossier/<id>/1.jpg, 2.jpg… et signale tout texte qui déborde."""
    W, H = TAILLES[post["plateforme"]]
    out, d = [], dossier / post["id"]
    d.mkdir(parents=True, exist_ok=True)
    for i, x in enumerate(post["pages"]):
        x = dict(x)
        if x.get("scene"):
            eq = script["chapitres"][x["scene"][0]].get("equipes") or script["plan"]["equipes"]
            hs = {"couverture": 880, "choix": 750 if len(x.get("choix", [])) < 3 else 640, "situation": 730}.get(x["type"], 830)
            x["_img"] = plan(scene(script, *x["scene"]), eq, 1090, hs, br)
        page = "" if len(post["pages"]) < 2 else "SWIPE →" if i == 0 else f"{i + 1}/{len(post['pages'])}"
        f = d / f"{i + 1}.html"
        q = f.with_suffix(".jpg")
        pg = br.new_page(viewport={"width": W, "height": H})
        for essai in range(8):                               # texte trop long : le titre rétrécit jusqu'à tenir dans sa zone
            f.write_text(f'<!doctype html><meta charset=utf-8><style>:root{{--w:{W}px;--h:{H}px}}{CSS}</style><body>{MODELES[x["type"]](x, W, H)}{_bas(post["source"], page, post.get("rubrique", ""))}', encoding="utf-8")
            pg.goto(f.resolve().as_uri())
            pg.evaluate("document.fonts.ready.then(()=>1)")
            hors = pg.evaluate(HORS) if x["type"] in DEFAUT else []
            if not hors:
                break
            x["corps"] = int(x.get("corps", DEFAUT[x["type"]]) * .92)
        pg.screenshot(path=str(q), type="jpeg", quality=88)
        if hors:
            print("DÉBORDE", post["id"], i + 1, hors)
            post["deborde"] = True
        pg.close()
        f.unlink()
        out.append(q)
    return out


def main(argv):
    from playwright.sync_api import sync_playwright
    fic = Path(argv[0])
    serie = json.loads(fic.read_text(encoding="utf-8"))
    script = json.loads((ROOT / "scripts_longs" / f"{serie['video']}.json").read_text(encoding="utf-8")) if serie.get("video") else None
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=studio._chrome(), args=studio.ARGS_2D)
        for x in serie["posts"]:
            if x.get("pages") and (len(argv) < 2 or x["id"] in argv[1:]):
                print(x["id"], len(rendre(x, fic.with_suffix(""), b, script)), flush=True)
    with zipfile.ZipFile(fic.with_suffix(".zip"), "w", zipfile.ZIP_STORED) as z:      # une série = un seul fichier d'images
        for q in sorted(fic.with_suffix("").rglob("*.jpg")):
            z.write(q, q.relative_to(fic.with_suffix("")).as_posix())


if __name__ == "__main__":
    main(sys.argv[1:])
