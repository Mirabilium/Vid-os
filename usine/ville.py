"""VILLE <chaîne> : écrit tout seul un Short 3D « Dans cette ville… » / « In this town… » (étude du 29/12/2026 : 33 des 44 vidéos françaises les plus vues de ce créneau dépassent le million).

règles neuves -> 3 textes -> juge -> plans 3D choisis dans un catalogue -> contrôles -> films3d/<nom>/ et demande de voix.
La suite est celle des films : voix (1 enregistrement), FILMLONG, mise en ligne par Buffer si la chaîne y est reliée, sinon Telegram. Une règle ne sert qu'une fois, toutes chaînes confondues."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from zoneinfo import ZoneInfo

from . import chaines
from .core import CFG, DATA, ROOT, log, read_json, slug, write_json
from .veille import api, garde, moules

ETAT, FILMS = DATA / "villes.json", ROOT / "films3d"      # {"faits": [{chaine, nom, titre, regle, note, jour}], "essais": {chaine: jour}}
NOTE, MOTS, LIGNES = 82, (125, 225), (14, 28)
# personnages : code de réplique -> modèle 3D. Le héros est toujours « tu ».
TROUPE = {
    "pompon": {"langue": "fr", "cast": "/q_cast.js", "debut": r"^dans cette ville", "phrase": "Dans cette ville,", "tag": "#shorts #danscetteville #animation",
               "qui": {"T": ("toi", "le héros, 11 ans, bonnet jaune à pompon"), "B": ("basile", "meilleur ami, sérieux, carnet"), "A": ("achille", "petit frère de 6 ans"), "P": ("papa", "père"), "M": ("maman", "mère"), "G": ("mamie", "grand-mère"), "R": ("prof", "maîtresse"),
                       "D": ("dame", "une voisine"), "V": ("vieux", "un vieux monsieur"), "O": ("ado", "un ado"), "K": ("maire", "le maire"), "N": ("boulangere", "la boulangère")},
               "style": "Jeune conteur français qui raconte une histoire absurde et tendre à son meilleur ami : accent de France, naturel, complice, pince-sans-rire, rythme vif, une toute petite pause juste avant chaque chute, il joue légèrement chaque personnage dans les guillemets, il ralentit et baisse la voix dans les moments tendres, jamais publicitaire, jamais théâtral"},
    "pancake": {"langue": "en", "cast": "/w_cast.js", "debut": r"^in this town", "phrase": "In this town,", "tag": "#shorts #inthistown #animation",
                "qui": {"T": ("you", "the hero, a kid with a stack of pancakes on his head"), "B": ("theo", "best friend, sleepy"), "P": ("dad", "dad, notices nothing"), "M": ("mum", "mom"), "D": ("nurse", "a nurse"), "V": ("man", "a man in a tie"), "O": ("p1", "a neighbor kid"), "K": ("driver", "the bus driver"), "N": ("baker", "the baker")},
                "style": "American English storyteller telling an absurd, funny and tender story to his best friend: natural, close, deadpan, quick rhythm, a tiny pause right before every punchline, lightly plays each voice in quotes, slows down and gets quieter in the tender part, never sounds like an advert, never theatrical"},
}
CAT = {
    "decor": {"rue": "rue de ville", "cuisine": "", "salon": "", "salle": "salle à manger", "couloir": "", "chambre": "", "entree": "entrée de la maison", "classe": "", "cour": "cour d'école", "cantine": "", "infirmerie": "cabinet du docteur", "accueil": "comptoir de mairie ou d'hôtel", "attente": "salle d'attente", "champ": "", "montagne": "sommet enneigé", "bus": "arrêt de bus", "restaurant": "", "stade": "", "gymnase": "", "tribunal": "", "aeroport": ""},
    "lumiere": ("jour", "soir", "nuit"), "cadre": ("large", "moyen", "gros"), "ou": ("gauche", "centre", "droite", "loin_gauche", "loin_droite"),
    "pose": ("debout", "marche", "court", "saute", "assis", "recroqueville", "genoux", "fete", "croise", "hanches", "ecrit", "montre", "montre_haut", "cherche", "gratte", "tremble", "mains_bouche", "bras_ouverts", "salue", "chut", "tient", "porte_haut", "pousse", "dort"),
    "e": ("neutre", "content", "rire", "surpris", "peur", "triste", "colere", "blase", "doute", "dodo", "aie", "tendre", "fier", "pleure", "malin"), "anim": ("vole", "flotte", "tourne", "traverse", "arrive", "part", "tombe", "sursaut"), "tient": ("tel", "papier", "crayon", "tasse", "brosse", "cle"),
    "objet": ("chien", "vache", "pigeon", "ballon", "cadeau", "carton", "panneau", "valise", "gateau", "porte", "argent", "piece", "chaise", "parapluie", "horloge", "etoile", "livre", "coeur", "fleur", "boite", "lettre", "chaussure", "poisson", "nuage", "flocon", "goutte", "verre"), "effet": ("confettis", "rayons", "sombre", "tremble", "boum"), "musique": ("com", "tension", "sombre", "piano", "chaud", "drive", "espoir", "groove", "silence"),
}
MODELES = {"pompon": "pompon-pardon", "pancake": "pancake-saying-i-m-fine-make"}
TEXTES = {"pompon": "pompon-prenom-oublie", "pancake": "pancake-tag-never-ended"}      # nos meilleurs textes (une chose connue + une bizarrerie, un détail du début qui paie à la fin) ; mis en scène à la main, donc sans plans à montrer       # nos deux premiers, écrits et vérifiés image par image : le niveau attendu
PLUIES = ("chaussure", "lettre", "piece", "argent", "flocon", "goutte", "coeur", "fleur", "poisson", "ballon", "livre", "etoile", "cadeau", "gateau")
PAS_EN_ANGLAIS = {"cour"}                                 # enseigne en français dans le décor


def troupe(ch: str) -> dict:
    """La troupe, avec le moule du moment : usine/veille/moules.py en change quand la tendance s'épuise."""
    return {**TROUPE[ch], **moules.reglage(ch)}


RECETTES = {   # ce qui doit revenir chez chaque chaîne (l'ADN), et ce qui doit changer à chaque fois (docs/PERCER.md)
    "pompon": "La famille française d'abord : maman, papa, mamie, le petit frère. La bizarrerie touche une phrase que tous les parents disent. On rit, puis une réplique courte serre la gorge, puis on rit encore.",
    "pancake": "School, friends, crush (innocent, same age), mom, dad, phones and texts. Deadpan narrator, quick examples that escalate, and a small object shown early that comes back at the end.",
}


def fins(ch: str, n: int = 4) -> list[str]:
    """Les dernières fins de la chaîne : la suivante doit finir autrement (YouTube refuse la monétisation des histoires interchangeables)."""
    out = []
    for f in [f for f in faits() if f.get("chaine") == ch][-n:]:
        try:
            L = [x for x in (FILMS / f["nom"] / "texte.py").read_text(encoding="utf-8").split("PARTIES")[0].split("\\n") if x.strip()]
            out.append(re.sub(r"\{\w\|([^}]*)\}", r"\1", " ".join(L[-3:]).split("')]")[0].split('")]')[0])[:260])
        except Exception:                                 # noqa: BLE001
            continue
    return out


def faits() -> list[dict]:
    return read_json(ETAT, {}).get("faits", [])


def _ask(p: str, t: float) -> dict:
    from .llm import ask
    return ask(p, temperature=t, use_cache=False, langue=False, timeout=240)


def _brut(s: str) -> str:
    return re.sub(r"\{\w\||\}", "", s)


def modele(ch: str) -> tuple[str, str]:
    """(texte, 7 premiers plans) du Short modèle de la chaîne."""
    d = FILMS / MODELES[ch]
    if not (d / "plans.json").exists():
        return "", ""
    from .veille.formules import _texte
    vide = {"objets": []}
    t = FILMS / TEXTES.get(ch, "") / "texte.py"
    return _texte(t if TEXTES.get(ch) and t.exists() else d / "texte.py").replace("[VILLE]\n", ""), json.dumps([{"ligne": int(p["l"][2:]), **{k: v for k, v in p.items() if k not in ("l", "fondu") and vide.get(k) != v}} for p in read_json(d / "plans.json", {})["plans"][:7]], ensure_ascii=False)


def defauts(x: dict, T: dict, deja: list[str]) -> list[str]:
    """Contrôles sans IA : ce qui ne passe pas n'est jamais jugé."""
    L, out = [str(l).strip() for l in x.get("lignes") or [] if str(l).strip()], []
    n = sum(len(_brut(l).split()) for l in L)
    if not LIGNES[0] <= len(L) <= LIGNES[1]:
        out.append(f"{len(L)} lignes")
    if not MOTS[0] <= n <= MOTS[1]:
        out.append(f"{n} mots")
    if not L or not re.match(T["debut"], _brut(L[0]), re.I):
        out.append("la première phrase ne donne pas la règle")
    if any(len(_brut(l).split()) > 24 for l in L):
        out.append("phrase trop longue")
    if set(re.findall(r"\{(\w)\|", " ".join(L))) - set(T["qui"]) or any(l.count("{") != l.count("}") for l in L):
        out.append("répliques mal écrites")
    if re.search(r"\d", " ".join(L)):
        out.append("chiffres : à écrire en lettres pour la voix")
    if not 8 <= len(str(x.get("titre") or "")) <= 90 or any(api.proche(str(x.get("titre")) + " " + str(x.get("regle")), d) >= .5 for d in deja):
        out.append("titre absent ou règle déjà faite")
    if garde.SENSIBLE.search(" ".join(L)):
        out.append("sujet sensible")
    return out


def ecrire(ch: str) -> dict:
    T, F = troupe(ch), faits()
    c = chaines.toutes()[ch]
    deja = [f"{f['titre']} {f['regle']}" for f in F] + [x["titre"] for L in read_json(garde.FILMS, {}).values() for x in L]
    from . import labo
    from .veille import antennes, formules
    n_ch = sum(f.get("chaine") == ch for f in F)
    essai = labo.recette(ch) if labo.coule(ch) or n_ch % 2 == 0 else None      # un Short sur deux ; tous, si la chaîne coule
    d = _ask(f"""Tu écris des Shorts en dessin animé 3D pour « {c['nom']} ». Identité : {c['identite']}
Langue du texte et du titre : {'français de France, tutoiement, parlé' if T['langue'] == 'fr' else 'spoken American English'}. Tout le reste de ta réponse en français.
FORMAT : {T['format']}. Le héros, c'est « {'tu' if T['langue'] == 'fr' else 'you'} ».
Personnages disponibles : {({k: v[1] for k, v in T['qui'].items()})}
{formules.pour_redacteur(ch + '_shorts')}
{antennes.pour_redacteur(ch + '_shorts')}
{labo.consigne(essai) + ' Les 3 textes sont 3 réponses différentes à cet essai.' if essai else ''}
{labo.BOUCLE}

Invente 6 règles très différentes, puis écris un texte complet pour les 3 meilleures.
Une bonne règle : se comprend en une seconde ; se VOIT (quelqu'un s'envole, une maison s'en va, les gens rétrécissent) ; part d'une chose que tout le monde a vécue (un jeu de cour de récré, son prénom, son crush, sa mère, sa chaise, un câlin) et y ajoute UNE seule bizarrerie ; a un prix cruel mais doux. S'il faut expliquer une deuxième règle, l'idée est mauvaise.
Structure de 60 à 80 secondes ({MOTS[0] + 15} à {MOTS[1] - 25} mots, {LIGNES[0] + 2} à {LIGNES[1] - 4} lignes, une phrase courte par ligne) :
1. Ligne 1 : « {T['phrase']} … » + la règle. Ligne 2 : ce qui arrive si on l'oublie, en image, tout de suite.
2. Deux ou trois exemples drôles de la vie avec cette règle, de plus en plus fous.
3. Au tiers : le problème du héros avec QUELQU'UN qu'il aime. Une vraie envie, un vrai risque.
4. Il désobéit ou il triche. Ça tourne mal, en grand.
5. Une idée maligne qui utilise la règle elle-même ET un détail banal déjà montré dans les cinq premières lignes (jamais un miracle, jamais un discours).
6. Dernière ligne : une petite phrase qui retourne la règle, drôle ou tendre, et qui donne envie de revoir le début.
RECETTE DE CETTE CHAÎNE : {RECETTES.get(ch, '')}
VARIER : les 3 textes ont 3 ressorts différents (une farce, une revanche, une tendresse, un secret découvert). Nos dernières fins, à ne pas refaire, ni l'idée ni le ressort : {fins(ch) or 'aucune'}
Interdits : question au public, « abonne-toi », morale expliquée, vraie personne, marque, violence, un chiffre écrit en chiffres, une idée déjà vue ailleurs (« 3 mots par jour », « tenir la main contre le vent », « celui qui te manque t'attire », « portail ouvert »).
Déjà faits, à ne pas refaire : {[f['regle'] for f in F][-60:] or 'aucun'}
NIVEAU ATTENDU (un de nos Shorts ; garde le rythme et la justesse, jamais l'idée ni la fin) :
{modele(ch)[0]}

Une réplique s'écrit {{X|texte}} avec le code du personnage, le reste est dit par le conteur. Exemple : {{M|Tes chaussures !}} crie ta mère.
JSON : {{"textes":[{{"regle":"la règle en une phrase","titre":"60 signes au plus, commence par {T['phrase']}","lignes":["…"]}}]}}""", 1.0)
    X = [x for x in d.get("textes", []) if isinstance(x, dict)]
    for x in X:
        x["defauts"] = defauts(x, T, deja)
    bons = [x for x in X if not x["defauts"]]
    if not bons:
        raise ValueError(f"aucun texte valable : {[x['defauts'] for x in X]}")
    n = _ask(f"""Juge sévère, tu n'as rien écrit. {len(bons)} textes de Shorts animés :
{json.dumps([{'n': k, 'regle': x['regle'], 'lignes': x['lignes']} for k, x in enumerate(bons)], ensure_ascii=False)}
Note sur 100 : une chose connue de tous + une seule bizarrerie, comprise en 1 seconde 25 ; chaque phrase donne une image 20 ; on veut savoir la suite 20 ; humour ou émotion vraie 20 ; fin surprenante, qui sert d'un détail du début 15. Un texte correct vaut 65. Enlève 20 si la règle se contredit.
JSON : {{"notes":[{{"n":0,"note":0,"defaut":"une phrase"}}]}}""", 0.2)
    N = {z.get("n"): z for z in n.get("notes", []) if isinstance(z, dict)}
    for k, x in enumerate(bons):
        v = N.get(k, {}).get("note")
        x["note"], x["critique"] = v if isinstance(v, (int, float)) else 0, str(N.get(k, {}).get("defaut", ""))[:200]
    m = max(bons, key=lambda x: x["note"])
    if m["note"] < NOTE:
        raise ValueError(f"meilleur texte à {m['note']}/100, il en faut {NOTE} : {m['critique']}")
    m["essai"] = essai
    return m


ok = lambda k, v, defaut=None: v if v in CAT[k] else defaut
num = lambda v, a, b, e: min(b, max(a, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else e
court = lambda s, m: str(s).strip()[:m] if s and str(s).strip().lower() not in ("null", "none") else None


def nettoyer(T: dict, p: dict, l: str, a: float = 0) -> dict | None:
    """Un plan proposé par l'IA -> un plan que le moteur sait jouer. Hors catalogue = jeté ou réparé. None = plan vide."""
    noms = {v[0]: v[1] for v in T["qui"].values()}
    qui = []
    for q in (p.get("qui") or [])[:3]:
        if isinstance(q, dict) and q.get("n") in noms and q["n"] not in [z["n"] for z in qui]:
            libre = [o for o in ("centre", "gauche", "droite", "loin_droite", "loin_gauche") if o not in [z["ou"] for z in qui]]
            o = ok("ou", q.get("ou"), libre[0])
            qui.append({"n": q["n"], "ou": o if o in libre else libre[0], "pose": ok("pose", q.get("pose"), "debout"), "e": ok("e", q.get("e"), "neutre"), **({"anim": q["anim"]} if q.get("anim") in CAT["anim"] else {}), **({"tient": q["tient"]} if q.get("tient") in CAT["tient"] else {}),
                        **({"taille": t} if (t := num(q.get("taille"), .3, 3, 1)) != 1 else {}), **({"dos": True} if q.get("dos") is True else {}), **({"fige": True} if q.get("fige") is True else {})})
    if len(qui) == 2 and {z["ou"] for z in qui} == {"centre", "gauche"}:          # deux personnages : jamais collés
        qui[[z["ou"] for z in qui].index("centre")]["ou"] = "droite"
    if len(qui) == 2 and {z["ou"] for z in qui} == {"centre", "droite"}:
        qui[[z["ou"] for z in qui].index("centre")]["ou"] = "gauche"
    obj = [{"n": o["n"], "ou": ok("ou", o.get("ou"), "droite"), **({"texte": t} if (t := court(o.get("texte"), 40)) else {}), **({"taille": t} if (t := num(o.get("taille"), .3, 3, 1)) != 1 else {}), **({"haut": h} if (h := num(o.get("haut"), 0, 2.5, 0)) else {}), **({"anim": o["anim"]} if o.get("anim") in ("flotte", "tombe", "tourne", "part", "vient") else {})}
           for o in (p.get("objets") or [])[:3] if isinstance(o, dict) and o.get("n") in CAT["objet"]]
    dec = ok("decor", p.get("decor"), "rue")
    b = p.get("bulle") if isinstance(p.get("bulle"), dict) else None
    r = {"l": l, **({"apres": a} if a else {}), "decor": "rue" if T["langue"] == "en" and dec in PAS_EN_ANGLAIS else dec, "lumiere": ok("lumiere", p.get("lumiere"), "jour"), "cadre": ok("cadre", p.get("cadre"), "moyen"), "qui": qui, "objets": obj,
         **({"pluie": p["pluie"], **({"pluie_sur": p["pluie_sur"]} if p.get("pluie_sur") in [z["n"] for z in qui] else {})} if p.get("pluie") in CAT["objet"] else {}), **({"effet": p["effet"]} if p.get("effet") in CAT["effet"] else {}), **({"mot": m.upper(), "mot_couleur": "rouge" if p.get("mot_couleur") == "rouge" else "jaune"} if (m := court(p.get("mot"), 24)) else {}),
         **({"eau": w} if (w := num(p.get("eau"), 0, 1.6, 0)) >= .15 else {}),
         **({"bulle": {"n": b["n"], "t": t}} if b and b.get("n") in [z["n"] for z in qui] and (t := court(b.get("t"), 30)) else {}), **({"heure": h} if (h := court(p.get("heure"), 12)) else {})}
    if r.get("pluie") not in (None, *PLUIES):          # des portes ou des vaches qui tombent cachent tout
        r.pop("pluie")
        r.pop("pluie_sur", None)
    if any(q.get("taille", 1) > 1.5 or q.get("anim") in ("vole", "traverse") for q in r["qui"]):
        r["cadre"] = "large"
    elif r["cadre"] == "gros":                        # en gros plan, personne ne sort du cadre
        r["qui"] = [{k: v for k, v in q.items() if k != "anim" or v == "sursaut"} for q in r["qui"][:1]]
    return r if r["qui"] or r["objets"] or r.get("pluie") else None


def plans(ch: str, x: dict, c: int = 0, long: bool = False, avant: str = "") -> dict:
    """Le découpage d'un Short, ou d'un chapitre de film (c = son numéro) : l'IA choisit dans le catalogue, tout le reste est jeté ou réparé ici."""
    T = TROUPE[ch]
    noms = {v[0]: v[1] for v in T["qui"].values()}
    d = _ask(f"""Tu es réalisateur de dessins animés 3D. Choisis les images de ce texte, une par ligne au moins, uniquement avec ce catalogue.
{avant}
TEXTE
{chr(10).join(f'{i}: {l}' for i, l in enumerate(x['lignes']))}
CATALOGUE
{json.dumps({**CAT, 'decor': {k: v for k, v in CAT['decor'].items() if T['langue'] == 'fr' or k not in PAS_EN_ANGLAIS}}, ensure_ascii=False)}
personnages : {noms}
RÈGLES
- L'image MONTRE la phrase. Le premier plan montre tout de suite la catastrophe ou la bizarrerie, avec un personnage en mouvement.
- {'Image large (16:9) : 1 à 3 personnages par plan.' if long else 'Vertical : 1 ou 2 personnages par plan, 3 au plus en « large ».'} « gros » pour une émotion ou une réplique. Change de cadre ou de décor à chaque plan.
- Une ligne de plus de 10 mots a 2 plans : le second avec "apres" (secondes, 1.5 à 3).
- "fige":true immobilise un personnage comme une statue. "taille" (0.3 à 3) pour un personnage ou un objet minuscule ou géant. "pluie" fait tomber un objet partout ({', '.join(PLUIES)} seulement ; "flocon" = neige, "goutte" = eau) ; avec "pluie_sur":"nom" il ne tombe que sur ce personnage. "eau" (0.2 à 1.6) inonde la pièce à cette hauteur. "parapluie" ou "nuage" au-dessus d'une tête : "haut" 1.3 pour le parapluie, 2.35 pour le nuage, même "ou" que le personnage. Un objet peut avoir "anim" : flotte, tombe, tourne, part (il s'en va en sautillant) ou vient. "haut" (0 à 2.5) place un objet en l'air. "panneau" et "boite" ont un "texte" de 5 mots au plus.
- "mot" : 1 à 3 mots à l'écran, seulement {'3 à 5 fois dans ce chapitre' if long else '4 à 6 fois en tout'}, pas une copie de la phrase. "bulle" : une réplique de 4 mots au plus.
- "compteur" : seulement si quelque chose se compte vraiment ; sinon null.
- "musique" : de 3 à 6 changements, [numéro de ligne, ambiance].
EXEMPLE de bon découpage (début d'un autre Short) : {modele(ch)[1]}
JSON : {{"compteur":null ou {{"nom":"2 mots","valeurs":[[ligne, valeur]]}},"musique":[[0,"com"]],"plans":[{{"ligne":0,"apres":null,"decor":"rue","lumiere":"jour","cadre":"moyen","qui":[{{"n":"toi","ou":"centre","pose":"tremble","e":"peur","anim":null,"tient":null,"taille":1,"dos":false}}],"objets":[{{"n":"panneau","ou":"droite","texte":"","taille":1,"haut":0,"anim":null}}],"pluie":null,"mot":null,"mot_couleur":"jaune ou rouge","bulle":null,"effet":null,"heure":null}}]}}""", 0.6)
    n = len(x["lignes"])
    P, vus = [], set()
    for p in d.get("plans") or []:
        if not isinstance(p, dict) or not isinstance(p.get("ligne"), int) or not 0 <= p["ligne"] < n:
            continue
        a = round(num(p.get("apres"), 0, 5, 0), 1)
        a = a if a >= .8 else 0
        if (p["ligne"], a) in vus or len([v for v in vus if v[0] == p["ligne"]]) >= 2:
            continue
        vus.add((p["ligne"], a))
        if r := nettoyer(T, p, f"{c}.{p['ligne']}", a):
            P.append(r)
    ordre = lambda p: (int(p["l"].split(".")[1]), p.get("apres", 0))
    P.sort(key=ordre)
    premiers = {ordre(p)[0] for p in P if not p.get("apres")}
    if len(premiers) < .8 * n or 0 not in premiers:
        raise ValueError(f"découpage incomplet : {len(premiers)} lignes sur {n}")
    if not long and len({p["decor"] for p in P}) < 3:
        raise ValueError("moins de 3 décors")
    for a, b in zip(P, P[1:]):                            # deux plans presque pareils à la suite : on change le cadre
        if (a["decor"], a["cadre"], [q["n"] for q in a["qui"]]) == (b["decor"], b["cadre"], [q["n"] for q in b["qui"]]):
            b["cadre"] = {"gros": "moyen", "moyen": "gros", "large": "moyen"}[a["cadre"]]
    for i, p in enumerate(P):
        if i and p["decor"] != P[i - 1]["decor"] and i % 3 == 0:
            p["fondu"] = True
    M = [[f"{c}.{m[0]}", m[1]] for m in d.get("musique") or [] if isinstance(m, list) and len(m) == 2 and isinstance(m[0], int) and 0 <= m[0] < n and m[1] in CAT["musique"]]
    M = sorted({m[0]: m for m in M}.values(), key=lambda m: int(m[0].split(".")[1]))
    if not M or M[0][0] != f"{c}.0":
        M = [[f"{c}.0", "com"], *M]
    k, compt = d.get("compteur"), None
    if isinstance(k, dict) and court(k.get("nom"), 16):
        V = [[f"{c}.{v[0]}", str(v[1])[:9]] for v in k.get("valeurs") or [] if isinstance(v, list) and len(v) == 2 and isinstance(v[0], int) and 0 <= v[0] < n]
        if len(V) >= 3:
            compt = {"nom": court(k["nom"], 16).upper(), "valeurs": sorted(V, key=lambda v: int(v[0].split(".")[1]))}
    return {"langue": T["langue"], "voix": {k: v[0] for k, v in T["qui"].items()}, **({"compteur": compt} if compt else {}), "musique": M, "plans": P}


def deposer(ch: str, x: dict, p: dict) -> str:
    T, c = troupe(ch), chaines.toutes()[ch]
    sujet = slug(re.sub(T["debut"][1:], "", re.sub(r"[^\w\s'-]", " ", x["titre"]), flags=re.I).strip())[:20].strip("-") or "ville"
    nom = next(n for n in (f"{ch}-{sujet}", *(f"{ch}-{sujet}-{k}" for k in range(2, 50))) if not (FILMS / n).exists())
    d = FILMS / nom
    d.mkdir(parents=True)
    texte = "\n".join(str(l).strip() for l in x["lignes"])
    (d / "texte.py").write_text(f"CH = [('VILLE', {texte!r})]\nLANGUE = {T['langue']!r}\nPARTIES = {{'p0': [0]}}\n", encoding="utf-8")
    write_json(d / "plans.json", p)
    ia = "Histoire inventée. Voix générée par IA, animation 3D réalisée avec l'aide de l'IA." if T["langue"] == "fr" else "A made-up story. AI-generated voice, 3D animation made with the help of AI."
    write_json(d / "film.json", {"chaine": ch, "format": "short", "titre": x["titre"], "description": f"{x['regle']}\n\n{ia}\n\n{T['tag']}", "tags": [], "rendu": f"f=auto.js&dec=/w_decors.js&cast={T['cast']}&tl=/tl_{nom}.json&pl=/plans_{nom}.json&v=1", "tl": f"tl_{nom}.json", "voix": nom, "ips": 24})
    g = ("« ", " »") if T["langue"] == "fr" else ('"', '"')
    write_json(ROOT / "voix" / f"{nom}.json", {"voix": "Achird", "style": T["style"], "chaine": ch, "mots": T["langue"], "parties": {"p0": re.sub(r"\{\w\|([^}]*)\}", lambda m: g[0] + m[1] + g[1], texte)}})
    V = read_json(DATA / "voix.json", {})
    write_json(DATA / "voix.json", {**V, nom: {"statut": "a_lancer"}})
    e = read_json(ETAT, {})
    write_json(ETAT, {**e, "faits": e.get("faits", []) + [{"chaine": ch, "nom": nom, "titre": x["titre"], "regle": x["regle"], "note": x["note"], "jour": dt.date.today().isoformat(), **({"essai": x["essai"]["id"]} if x.get("essai") else {})}]})
    if x.get("essai"):
        from . import labo
        labo.noter(ch, x["essai"], x["titre"])
    return nom


def _pousser(nom: str) -> None:
    """Le workflow n'enregistre que data/ : le film et sa demande de voix sont poussés ici. Sans ça, la voix ne partirait jamais."""
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    from .fichier import _git
    _git("config", "user.name", "usine-bot")
    _git("config", "user.email", "usine-bot@users.noreply.github.com")
    _git("add", f"films3d/{nom}", f"voix/{nom}.json", "data/")
    _git("commit", "-qm", f"Short écrit : {nom}")
    _git("pull", "-q", "--rebase", "-X", "theirs")
    _git("push", "-q")


def fabriquer(ch: str) -> str:
    if ch not in TROUPE:
        return f"❌ Pas de Short « ville » pour « {ch} »."
    from .quotas import chaine
    err = None
    with chaine(ch):
        for _ in range(3):
            try:
                x = ecrire(ch)
                p = plans(ch, x)
            except Exception as e:                        # noqa: BLE001
                err = e
                log.warning("ville %s : %s", ch, str(e)[:200])
                continue
            try:
                _pousser(deposer(ch, x, p))
                return f"🏙 {chaines.toutes()[ch]['nom']} : « {x['titre']} » est écrit ({x['note']}/100). Voix, puis images : tout seul."
            except Exception as e:                        # noqa: BLE001
                err = e                                   # écrit mais pas enregistré : inutile d'en écrire un autre
                log.warning("ville %s : %s", ch, str(e)[:200])
                break
    return f"❌ Short « ville » pour {ch} : {str(err)[:250]}"


def a_lancer() -> str | None:
    """Pour le poller : une chaîne dont la réserve de Shorts est vide, un essai par jour et par chaîne."""
    now, e = dt.datetime.now(ZoneInfo("Europe/Paris")), read_json(ETAT, {})
    if now.hour < 10:                                     # les quotas gratuits repartent à 9 h
        return None
    for ch in CFG.get("villes") or []:
        fini = read_json(DATA / "films3d.json", {})       # assez d'avance : on garde les voix gratuites pour les films
        avance = sum(read_json(p, {}).get("chaine") == ch and read_json(p, {}).get("format") == "short" and not fini.get(p.parent.name, {}).get("statut") for p in FILMS.glob("*/film.json"))
        if ch in TROUPE and avance < 2 and e.get("essais", {}).get(ch) != now.date().isoformat():
            write_json(ETAT, {**e, "essais": {**e.get("essais", {}), ch: now.date().isoformat()}})
            return ch
    return None
