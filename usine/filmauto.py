"""FILMECRIT <chaîne> : écrit seul un film 3D de 8 à 11 minutes, à partir de la meilleure idée de la veille, puis choisit toutes ses images.

idée retenue (veille) -> plan en 9 chapitres -> texte en 3 fois -> relecture sévère et réécriture -> juge -> découpage chapitre par chapitre -> miniature -> films3d/<nom>/ et demande de voix.
Un texte sous la note n'est pas fabriqué : mieux vaut un jour sans film. Un film par jour au plus, une chaîne à la fois (usine/rotation.py)."""
from __future__ import annotations

import datetime as dt
import json
import re
from zoneinfo import ZoneInfo

from . import chaines, ville, labo
from .core import CFG, DATA, ROOT, log, read_json, slug, write_json
from .veille import api, garde
from .veille.formules import _texte, pour_redacteur

ETAT, FILMS = DATA / "films_ecrits.json", ROOT / "films3d"        # {"faits": [...], "essai": jour}
NOTE, MOTS, NB = 84, (1250, 1900), 9
PARTIES = {"p0": [0, 1], "p1": [2, 3], "p2": [4, 5], "p3": [6, 7], "p4": [8]}
MODELES = {"pompon": "vingt", "pancake": "mom"}           # deux films écrits à la main : le niveau visé


def _faits() -> list[dict]:
    return read_json(ETAT, {}).get("faits", [])


def idee(ch: str) -> dict | None:
    """La mieux notée des idées retenues par la veille et jamais utilisée. Contrôlée de nouveau : la chaîne a pu sortir un film proche depuis."""
    pris = {f["titre"] for f in _faits()}
    X = [i for i in read_json(api.DOSSIER / "idees.json", {}).get(ch, {}).get("idees", []) if i.get("retenue") and i["titre"] not in pris and not garde.objections(ch, i)]
    return max(X, key=lambda i: i.get("note", 0), default=None)


def _mots(L) -> int:
    return sum(len(ville._brut(l).split()) for l in L)


def _chapitres(d: dict, T: dict) -> list[dict]:
    out = []
    for c in d.get("chapitres") or []:
        L = [re.sub(r"\s+", " ", str(l)).strip() for l in (c.get("lignes") if isinstance(c, dict) else None) or [] if str(l).strip()]
        if L:
            out.append({"nom": str(c.get("nom") or "").strip()[:34], "lignes": L})
    return out


def defauts(C: list[dict], T: dict) -> list[str]:
    L, out = [l for c in C for l in c["lignes"]], []
    if len(C) != NB:
        out.append(f"{len(C)} chapitres au lieu de {NB}")
    if not MOTS[0] <= _mots(L) <= MOTS[1]:
        out.append(f"{_mots(L)} mots, il en faut {MOTS[0]} à {MOTS[1]}")
    if any(not 5 <= len(c["lignes"]) <= 26 for c in C):
        out.append("un chapitre trop court ou trop long")
    if sum(len(ville._brut(l).split()) > 30 for l in L) > 2:
        out.append("phrases trop longues à dire")
    if set(re.findall(r"\{(\w)\|", " ".join(L))) - set(T["qui"]) or any(l.count("{") != l.count("}") for l in L):
        out.append("répliques mal écrites")
    if re.search(r"\d", " ".join(L)):
        out.append("chiffres à écrire en lettres")
    d = [ville._brut(l).lower() for l in L if len(l) > 25]
    if len(d) - len(set(d)) > 2:
        out.append("phrases répétées")
    if garde.SENSIBLE.search(" ".join(L)):
        out.append("sujet sensible")
    return out


def ecrire(ch: str, i: dict) -> tuple[str, list[dict], int]:
    T, c = ville.TROUPE[ch], chaines.toutes()[ch]
    fr, m = T["langue"] == "fr", _texte(p) if (p := FILMS / MODELES[ch] / "texte.py").exists() else ""
    lang = "français de France, tutoiement, parlé, phrases courtes" if fr else "spoken American English, short sentences, contractions"
    regles = f"""Langue du film : {lang}. Le héros est « {'tu' if fr else 'you'} ». Un conteur raconte ; une réplique s'écrit {{X|texte}} avec le code du personnage : {({k: v[1] for k, v in T['qui'].items()})}.
Une phrase par ligne, dite d'un souffle (3 à 22 mots). Chaque phrase donne une image qu'on peut dessiner. Aucun chiffre écrit en chiffres. Humour pince-sans-rire, jamais méchant. Aucune morale expliquée, aucune vraie personne ni marque.
{pour_redacteur(ch)}
{labo.BOUCLE}
{garde.pour_redacteur(ch)}"""
    plan = ville._ask(f"""Tu es scénariste pour « {c['nom']} » : {c['identite']}
{labo.film_depuis_short(ch)}
IDÉE : {i['titre']} — {i['concept']}
Ouverture proposée : {i.get('ouverture')}. Escalade : {i.get('escalade')}. Fin proposée : {i.get('fin')}. Défaut relevé : {i.get('defaut')}
Construis le plan d'un film de 9 à 10 minutes en {NB} chapitres : 0 = 25 secondes au pire moment de l'histoire, puis retour au début ; 1 = la vie normale et la règle ; 2 à 4 = on en profite, ça grossit, c'est drôle ; 5 = quelqu'un qu'on aime en paie le prix ; 6 = la vraie raison, qui était visible depuis le début ; 7 = le geste concret qui répare, avec un effort ; 8 = nouvelle vie, un détail du début qui revient, dernière image.
Chaque chapitre finit par une phrase qui oblige à rester. Un détail précis et drôle par chapitre. Rien ne se règle par miracle.
JSON (en français) : {{"titre":"titre final dans la langue du film, 60 signes au plus","chapitres":[{{"nom":"2 à 4 mots dans la langue du film","evenements":"3 phrases","relance":"la phrase de fin"}}],"detail_cache":"l'indice visible dès le début","description":"2 phrases dans la langue du film qui donnent envie, sans raconter la fin","question":"une question au public, dans la langue du film"}}""", 0.9)
    if len(plan.get("chapitres") or []) != NB:
        raise ValueError(f"plan en {len(plan.get('chapitres') or [])} chapitres")
    C: list[dict] = []
    for a in (0, 3, 6):
        deja = "\n\n".join(f"[{x['nom']}]\n" + "\n".join(x["lignes"]) for x in C)
        d = ville._ask(f"""Écris les chapitres {a} à {a + 2} de ce film. {regles}
NIVEAU VISÉ, début d'un autre film à nous (garde le rythme et la précision, jamais l'histoire) :
{m[:2600]}
PLAN COMPLET : {json.dumps(plan, ensure_ascii=False)}
DÉJÀ ÉCRIT :
{deja or '(rien)'}
Longueur : {"55 à 75 mots pour le chapitre 0, puis " if a == 0 else ""}170 à 210 mots par chapitre, 11 à 18 lignes.
JSON : {{"chapitres":[{{"nom":"","lignes":["…"]}}]}} (exactement 3 chapitres)""", 0.95)
        C += _chapitres(d, T)[:3]
    tout = lambda C: json.dumps([{"n": k, **x} for k, x in enumerate(C)], ensure_ascii=False)
    r = ville._ask(f"""Tu es le meilleur relecteur de dessins animés drôles et touchants. Relis ce film et RÉÉCRIS seulement les chapitres qui en ont besoin. {regles}
Cherche : une phrase molle ou banale, une blague expliquée, une incohérence, un moment sans surprise pendant plus de 40 secondes, une fin prévisible, un personnage qui parle comme un livre.
Défauts de forme à corriger absolument : {defauts(C, T) or 'aucun'}
{tout(C)}
JSON : {{"chapitres":[{{"n":0,"nom":"","lignes":["tout le chapitre réécrit"]}}]}}""", 0.7)
    for x in r.get("chapitres") or []:
        if isinstance(x, dict) and isinstance(x.get("n"), int) and 0 <= x["n"] < len(C) and (y := _chapitres({"chapitres": [x]}, T)):
            if _mots(y[0]["lignes"]) >= .7 * _mots(C[x["n"]]["lignes"]):                  # une réécriture ne doit pas raccourcir le film
                C[x["n"]] = {"nom": y[0]["nom"] or C[x["n"]]["nom"], "lignes": y[0]["lignes"]}
    if (z := defauts(C, T)):
        raise ValueError(f"texte à revoir : {', '.join(z)}")
    j = ville._ask(f"""Juge sévère, tu n'as rien écrit. Voici un film de dessin animé et, pour te régler, un film à 90/100.
FILM À 90 : {m[:3500]}
FILM À JUGER : {tout(C)}
Note sur 100 : on reste après 30 secondes 20 ; ça grossit et surprend 25 ; drôle 20 ; émotion méritée 20 ; logique et précision 15. 70 = correct. Écris le plus gros défaut.
JSON : {{"note":0,"defaut":""}}""", 0.2)
    n = j.get("note") if isinstance(j.get("note"), (int, float)) else 0
    if n < NOTE:
        raise ValueError(f"film noté {n}/100, il en faut {NOTE} : {str(j.get('defaut'))[:160]}")
    return plan, C, int(n)


def decouper(ch: str, titre: str, C: list[dict]) -> dict:
    """Un appel par chapitre. Un chapitre raté est redemandé une fois ; sinon le film n'est pas fabriqué."""
    out = None
    for k, c in enumerate(C):
        resume = f"Film « {titre} ». Chapitre {k} sur {NB - 1}. " + ("Chapitre d'avant, dernière ligne : " + C[k - 1]["lignes"][-1] if k else "C'est l'ouverture : le premier plan doit intriguer tout de suite.")
        for essai in (0, 1):
            try:
                p = ville.plans(ch, {"lignes": c["lignes"]}, k, True, resume)
                break
            except ValueError:
                if essai:
                    raise
        if out is None:
            out = {**p, "plans": [], "musique": []}
            out.pop("compteur", None)
        if p["plans"]:
            p["plans"][0]["fondu"] = True
        out["plans"] += p["plans"]
        out["musique"] += p["musique"]
        if p.get("compteur"):
            z = out.setdefault("compteur", {"nom": p["compteur"]["nom"], "valeurs": []})
            if z["nom"] == p["compteur"]["nom"]:
                z["valeurs"] += p["compteur"]["valeurs"]
    return out


def decouper_film(nom: str, f: dict) -> None:
    """Un texte écrit à la main, sans images ("decoupe": true dans film.json) : l'IA choisit les plans, une fois pour toutes. "roles" : {code: [modèle 3D, description]}."""
    from .quotas import chaine
    ch, d = f["chaine"], FILMS / nom
    C = [{"nom": n, "lignes": [l for l in t.split("\n") if l.strip()]} for n, t in ((b.split("]\n", 1)[0][1:], b.split("]\n", 1)[1]) for b in re.split(r"\n\n(?=\[[^\]\n]+\]\n)", _texte(d / "texte.py")))]
    avant = ville.TROUPE[ch]
    try:
        ville.TROUPE[ch] = {**avant, "qui": {**avant["qui"], **{k: tuple(v) for k, v in (f.get("roles") or {}).items()}}}
        with chaine(ch):
            P = decouper(ch, f["titre"], C)
            if not (d / "miniature.jpg").exists():
                P["mini"] = miniature(ch, f["titre"], f["description"].split("\n")[0])
    finally:
        ville.TROUPE[ch] = avant
    write_json(d / "plans.json", P)


def miniature(ch: str, titre: str, concept: str) -> dict:
    d = ville.plans(ch, {"lignes": [f"MINIATURE YouTube du film « {titre} » : {concept}. Un seul plan : le héros blasé ou choqué d'un côté, l'autre personnage et l'objet absurde de l'autre, et une bulle de 3 mots au plus, drôle, qui donne envie de cliquer."]}, 0, True)
    p = next(p for p in d["plans"] if len(p["qui"]) >= 2)
    return {k: v for k, v in p.items() if k in ("decor", "qui", "objets", "bulle", "pluie", "pluie_sur", "eau")} | {"lumiere": "jour", "cadre": "moyen"}


def deposer(ch: str, i: dict, plan: dict, C: list[dict], P: dict, note: int) -> str:
    T = ville.TROUPE[ch]
    titre = str(plan.get("titre") or i["titre"])[:90]
    base = f"{ch}-{slug(titre)[:20].strip('-')}"
    nom = next(n for n in (base, *(f"{base}-{k}" for k in range(2, 50))) if not (FILMS / n).exists())
    d = FILMS / nom
    d.mkdir(parents=True)
    textes = ["\n".join(c["lignes"]) for c in C]
    (d / "texte.py").write_text("CH = [\n" + "".join(f"({c['nom'].upper()!r}, {t!r}),\n" for c, t in zip(C, textes)) + f"]\nLANGUE = {T['langue']!r}\nPARTIES = {PARTIES!r}\n", encoding="utf-8")
    write_json(d / "plans.json", P)
    ia = "Une histoire inventée, sans aucune personne réelle. Voix générée par IA, animation 3D réalisée avec l'aide de l'IA." if T["langue"] == "fr" else "This is a made-up story. The voice is AI-generated. The 3D animation is made with the help of AI."
    desc = f"{str(plan.get('description') or i['concept'])[:400]}\n\n{str(plan.get('question') or '')[:200]}\n\n{{chapitres}}\n\n{ia}"
    tags = ["et si", "histoire animée", "dessin animé 3D", "humour", "animation française", "famille"] if T["langue"] == "fr" else ["what if", "animated story", "3d animation", "funny animation", "family story"]
    write_json(d / "film.json", {"chaine": ch, "titre": titre, "description": desc, "tags": tags, "rendu": f"f=auto.js&dec=/w_decors.js&cast={T['cast']}&tl=/tl_{nom}.json&pl=/plans_{nom}.json", "tl": f"tl_{nom}.json", "voix": nom, "ips": 24, "chapitres": [c["nom"] for c in C], "auto": True})
    g = ("« ", " »") if T["langue"] == "fr" else ('"', '"')
    dit = lambda t: re.sub(r"\{\w\|([^}]*)\}", lambda m: g[0] + m[1] + g[1], t)
    write_json(ROOT / "voix" / f"{nom}.json", {"voix": "Achird", "style": T["style"], "chaine": ch, "mots": T["langue"], "parties": {k: "\n\n".join(dit(textes[c]) for c in L) for k, L in PARTIES.items()}})
    write_json(DATA / "voix.json", {**read_json(DATA / "voix.json", {}), nom: {"statut": "a_lancer"}})
    F = read_json(garde.FILMS, {})
    F.setdefault(ch, []).append({"titre": titre, "mecanique": i.get("mecanique", ""), "resume": i["concept"], "fin": str((plan["chapitres"][-1] or {}).get("evenements", ""))[:160]})
    write_json(garde.FILMS, F)
    e = read_json(ETAT, {})
    write_json(ETAT, {**e, "faits": e.get("faits", []) + [{"chaine": ch, "nom": nom, "titre": i["titre"], "final": titre, "note": note, "jour": dt.date.today().isoformat()}]})
    return nom


def fabriquer(ch: str) -> str:
    if ch not in ville.TROUPE:
        return f"❌ Pas de film écrit tout seul pour « {ch} »."
    from .quotas import chaine
    i, nomc = idee(ch), chaines.toutes()[ch]["nom"]
    if not i:
        return f"✍️ {nomc} : aucune bonne idée en réserve. La veille en cherche chaque matin."
    err = None
    with chaine(ch):
        for _ in range(2):
            try:
                plan, C, note = ecrire(ch, i)
                P = decouper(ch, i["titre"], C)
                P["mini"] = miniature(ch, str(plan.get("titre") or i["titre"]), i["concept"])
            except Exception as e:                        # noqa: BLE001
                err = e
                log.warning("film %s : %s", ch, str(e)[:240])
                continue
            nom = deposer(ch, i, plan, C, P, note)
            ville._pousser(nom)
            return f"🎬 {nomc} : le film « {plan.get('titre') or i['titre']} » est écrit ({note}/100, {len(P['plans'])} plans). Voix, puis images : tout seul."
    return f"❌ Film pour {nomc} (« {i['titre']} ») : {str(err)[:260]}"


def a_lancer() -> str | None:
    """Pour le poller : une fois par jour après 11 h, si la réserve descend sous longs.reserve films. La chaîne la moins fournie d'abord."""
    now, e, V = dt.datetime.now(ZoneInfo("Europe/Paris")), read_json(ETAT, {}), CFG.get("longs") or {}
    if now.hour < 11 or e.get("essai") == now.date().isoformat() or not V.get("ecriture"):
        return None
    fini, stock = read_json(DATA / "films3d.json", {}), {c: 0 for c in V["ecriture"] if c in ville.TROUPE}
    for p in FILMS.glob("*/film.json"):
        f = read_json(p, {})
        if f.get("format") != "short" and f.get("chaine") in stock and not fini.get(p.parent.name, {}).get("statut"):
            stock[f["chaine"]] += 1
    if not stock or sum(stock.values()) >= V.get("reserve", 4):
        return None
    write_json(ETAT, {**e, "essai": now.date().isoformat()})
    return min(stock, key=lambda c: (stock[c], sum(f["chaine"] == c for f in e.get("faits", []))))
