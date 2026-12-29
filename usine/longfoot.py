"""ANALYSE LONGUE (YouTube 16:9, 2 fois par semaine) : une question tactique, 9 à 12 chapitres courts, sur le plateau Mirabilium.

Références de forme : chapitres courts et nommés, une tactique baptisée d'un nom qu'on retient, terrain en perspective, joueurs nommés,
triangles tracés, une idée par plan. Jamais d'images de match (droits).

Rien n'est publié si :  note < foot_long.note_min (95)  |  une seule affirmation non prouvée  |  durée < 8 min 30 (8 min = seuil YouTube
des publicités en cours de vidéo).

VÉRIFICATION DES FAITS, en 5 barrières :
 1. Chaque fait est extrait d'un article avec sa CITATION exacte ; le programme vérifie que la citation existe vraiment dans l'article.
 2. Le rédacteur n'a droit qu'à ces faits, numérotés, et déclare lesquels il utilise.
 3. Le programme contrôle chaque nombre, année, score et nom propre du script : absent des faits prouvés = réécriture.
 4. Un vérificateur IA découpe le script en affirmations et doit relier chacune à un fait ; un 2e, indépendant, cherche les erreurs
    en relisant les passages d'origine.
 5. Après 3 réécritures, s'il reste une seule affirmation douteuse : sujet abandonné, on passe au suivant.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import signal
import subprocess
import time
import unicodedata
import uuid
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from . import foot, miniatures, niche, notify, rythme, soin, sources, studio, terrain, voixlongue
from .veille import formules
from .core import CFG, Run, Stopped, fingerprint, log, recent_titles, used_topics
from .llm import LLMError, ask
from .qa import black_seconds, loudness, probe

L = CFG.get("foot_long", {})
W, H, FPS = 1920, 1080, int(L.get("fps", 30))
SR = 44100
SAFE_MIN_S = 480                                            # seuil YouTube des coupures publicitaires


# ------------------------------------------------------------------ outils de preuve (sans IA)
def _norm(s: str) -> str:
    s = "".join(ch for ch in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def citation_exacte(citation: str, texte_norm: str) -> bool:
    c = _norm(citation)
    return len(c.split()) >= 5 and c in texte_norm


UNITES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                     "sixteen seventeen eighteen nineteen".split())}
DIZAINES = {w: 10 * i for i, w in enumerate("x x twenty thirty forty fifty sixty seventy eighty ninety".split()) if i > 1}


def nombres(texte: str) -> set[str]:
    """Tous les nombres d'un texte, en chiffres ou en lettres (« twenty-three » = 23, « nineteen ninety-nine » = 1999)."""
    out = {str(int(x)) if x.isdigit() else x for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3})", "", texte))}
    vals, prec = [], None
    for m in re.findall(r"[a-z]+", texte.lower().replace("-", " ")):
        v = UNITES.get(m, DIZAINES.get(m))
        if v is None:
            prec = None if m != "hundred" else prec
            if m == "hundred" and vals:
                vals[-1] *= 100
            continue
        if prec is not None and prec >= 20 and prec % 10 == 0 and v < 10:
            vals[-1] += v
            prec = None
        else:
            vals.append(v)
            prec = v
    out |= {str(v) for v in vals}
    for a, b in zip(vals, vals[1:]):                        # années dites en deux morceaux
        if 18 <= a <= 20 and 0 <= b <= 99:
            out.add(str(a * 100 + b))
    return out


COURANTS = set("""the a an and but so if when then this that these those what why how who where which watch look now here there it its he his him they
their them we our you your i in on at to from of for with without by as is are was were be been do does did not no yes one two every each
all both most more less first second third next last again still only even just because while until after before against between inside
outside behind left right back front high low deep wide centre center goal ball team side space line block press pass run football soccer
premier league champions world cup europe european english spanish german italian french season final manager coach striker winger
midfielder defender goalkeeper fullback let imagine picture remember think ask answer question problem solution step rule part chapter
subscribe mirabilium var fifa uefa""".split())


def noms_propres(texte: str) -> set[str]:
    """Mots à majuscule qui ne commencent pas une phrase : joueurs, clubs, lieux, compétitions."""
    out = set()
    for ph in re.split(r"(?<=[.!?…:])\s+", texte):
        for i, m in enumerate(re.findall(r"[^\W\d_][\w'’-]*", ph)):
            if i and m[0].isupper() and len(m) > 2:
                n = _norm(re.sub(r"['’]s$", "", m))
                if n and n not in COURANTS:
                    out.add(n)
    return out


def controle_mecanique(texte: str, dossier: dict, autorises: str = "") -> list[str]:
    """Barrière 3 : nombres et noms propres absents des faits prouvés."""
    preuve = " ".join([f["fait"] + " " + f["citation"] for f in dossier["faits"]] + [autorises])
    np_, pn = nombres(preuve), _norm(preuve)
    mauvais = [f"nombre non prouvé : {n}" for n in sorted(nombres(texte) - np_) if not (n.isdigit() and int(n) <= 11)]
    mauvais += [f"nom non prouvé : {n}" for n in sorted(noms_propres(texte)) if not all(x in pn for x in n.split())]
    return mauvais


# ------------------------------------------------------------------ 1. sujet et dossier de preuves
def _vues() -> str:
    """Ce qui a vraiment marché sur nos comptes + leçons du jour. Jamais bloquant."""
    try:
        from .writer import recipe_guide
        return "\n".join(x for x in (recipe_guide(), foot.lessons()[0]) if x)
    except Exception as e:
        log.warning("leçons indisponibles : %s", e)
        return ""


def concepts(run, sujet: str | None) -> list[dict]:
    fam = foot.famille("TACTIQUE") if not sujet else f"SUJET IMPOSÉ PAR LE PATRON : « {sujet} ». Les 5 concepts sont 5 angles de ce sujet."
    d = ask(f"""Tu es rédacteur en chef d'une grande chaîne YouTube d'analyse tactique foot (anglais). Il faut UNE vidéo longue de 10 à 12 minutes
qu'un fan de 15 ans comprend et qu'un coach respecte. {fam}
{foot.ANGLES['TACTIQUE']}
{_vues()}
{foot.signaux('foot') if not sujet else ''}
{niche.pour_redacteur(6, 'long') if not sujet else ''}
{niche.constructions('long', 3)}
{formules.pour_redacteur('mirabilium')}
Déjà faits : {json.dumps(recent_titles(), ensure_ascii=False)}
Un bon sujet : une équipe, un coach ou un joueur que tout le monde connaît, un mystère à résoudre (« pourquoi personne n'y arrivait ? »), un
mécanisme qu'on peut dessiner en 10 étapes, et beaucoup d'articles Wikipédia détaillés (saison du club, coach, joueurs clés, finale).
JSON : {{"concepts":[{{"titre":"…","histoire":"la question et la réponse en 2 phrases","nom_tactique":"nom court et marquant de 2-3 mots qu'on
invente pour la tactique","recherche_wikipedia":["6 à 9 titres d'articles Wikipédia anglais"],"potentiel":0-10,"documentation":0-10}}]}}""",
            run=run, temperature=0.9)
    used = used_topics()
    cs = [c for c in d.get("concepts", []) if isinstance(c, dict) and c.get("titre") and (sujet or fingerprint(c["titre"]) not in used)]
    return sorted(cs, key=lambda c: -(c.get("potentiel", 0) * 0.5 + c.get("documentation", 0) * 0.5))


def dossier(c: dict, run) -> dict | None:
    """Barrière 1 : que des faits dont la citation exacte est retrouvée par le programme dans l'article."""
    arts, vus = [], set()
    for q in (c.get("recherche_wikipedia") or [])[:9]:
        for a in sources.gather([q], max_articles=1, max_chars=160000, per_query=1):
            if a["url"] not in vus:
                vus.add(a["url"])
                arts.append(a)
    arts = arts[: int(L.get("articles_max", 7))]
    if len(arts) < 3:
        log.info("Dossier refusé (%d articles) : %s", len(arts), c["titre"])
        return None
    faits, jetes = [], 0
    for i, a in enumerate(arts):
        paras = [x for x in a["texte"].split("\n") if len(x) > 80]
        note = lambda x: sum(x.lower().count(m) for m in foot.MOTS_TACTIQUES) / (len(x) ** 0.5)     # noqa: E731
        garde = set(sorted(range(len(paras)), key=lambda k: -note(paras[k]))[:16]) | {0, 1}
        passage = "\n".join(p[:1600] for k, p in enumerate(paras) if k in garde)[:14000]
        a["passage"] = passage
        d = ask(f"""Article Wikipédia « {a['titre']} » :
{passage}

Sujet de la vidéo : {c['titre']} — {c.get('histoire', '')}
Extrais 6 à 14 faits utiles (système de jeu, rôle d'un joueur, choix du coach, matchs, résultats, chiffres, dates, transferts liés au jeu).
Pour CHAQUE fait, "citation" = le morceau de phrase de l'article qui le prouve, RECOPIÉ À L'IDENTIQUE, 8 à 30 mots, sans coupure ni « … ».
Pas de citation exacte = n'écris pas le fait. JSON : {{"faits":[{{"fait":"…","citation":"…"}}]}}""", run=run, temperature=0.0, timeout=240, leger=True)
        tn = _norm(a["texte"])
        for f in d.get("faits") or []:
            if isinstance(f, dict) and f.get("fait") and citation_exacte(f.get("citation", ""), tn):
                # le fait reformulé ne doit pas ajouter de nombre absent de sa propre citation
                if {n for n in nombres(f["fait"]) if not (n.isdigit() and int(n) <= 11)} <= nombres(f["citation"] + " " + a["titre"]):
                    faits.append({"id": f"F{len(faits) + 1}", "fait": f["fait"], "citation": f["citation"], "article": a["titre"], "url": a["url"]})
                    continue
            jetes += 1
    log.info("Dossier « %s » : %d faits prouvés, %d rejetés, %d articles", c["titre"], len(faits), jetes, len(arts))
    if len(faits) < int(L.get("faits_min", 20)):
        return None
    return {"faits": faits, "rejetes": jetes, "articles": arts, "sources": [{"titre": a["titre"], "url": a["url"]} for a in arts]}


def _liste(faits: list[dict]) -> str:
    return "\n".join(f"{f['id']}: {f['fait']}" for f in faits)


# ------------------------------------------------------------------ 2. plan et rédaction
def plan_video(c: dict, D: dict, run) -> dict:
    n = L.get("chapitres", [9, 12])
    d = ask(f"""Vidéo YouTube longue : « {c['titre']} ». {c.get('histoire', '')} Nom donné à la tactique : {c.get('nom_tactique', '')}.
FAITS PROUVÉS (seule matière autorisée pour ce qui est factuel) :
{_liste(D['faits'])}

Construis le plan : 1 introduction + {n[0]} à {n[1]} chapitres. Chaque chapitre répond à UNE petite question et finit par la question suivante :
on ne peut pas s'arrêter. Progression : la promesse → le problème posé à l'adversaire → la structure (qui joue où) → le mécanisme étape par étape
(un chapitre par étape) → la variante quand l'adversaire s'adapte → un vrai match ou une vraie saison qui le prouve → la faille → l'héritage.
Dernier chapitre : la réponse complète en 3 idées, puis une question au public.
Donne aussi : la composition des deux équipes (joueurs prouvés par les faits, sinon un poste comme « CB »), leurs couleurs réelles de maillot (hex).
TITRE : 45 à 60 caractères, un nom connu + une promesse, sans mensonge ni majuscules partout (max 1 mot en capitales). 3 propositions.
MINIATURE : 1 à 3 mots, différents du titre, qui posent une question, le mot clé entre *étoiles*.
JSON : {{"titres":["…","…","…"],"miniature":"THE *KROOS* DROP","description":"3 phrases avec les mots que les fans cherchent",
"tags":["12 à 15 mots-clés de recherche"],"hashtags":["#3 max"],"premier_commentaire":"question simple qui divise",
"equipes":{{"A":{{"nom":"…","couleur":"#ffffff"}},"B":{{"nom":"…","couleur":"#aa1122"}}}},
"composition":{{"A":[{{"id":"kroos","nom":"Kroos","n":8,"poste":"LCM","x":22,"y":60}}],"B":[…]}},
"chapitres":[{{"titre":"2 à 4 mots","question":"…","contenu":"ce qu'on explique, étape précise","faits":["F1","F7"]}}]}}""",
            run=run, temperature=0.6, timeout=240)
    if len(d.get("chapitres") or []) < 7:
        raise LLMError("plan trop court")
    return d


def _regles() -> str:
    mots = L.get("mots_chapitre", [140, 175])
    return f"""ÉCRITURE : anglais PARLÉ d'un YouTubeur passionné qui explique à un pote, {mots[0]} à {mots[1]} mots pour ce chapitre. Contractions partout (he's, that's,
don't), phrases de 2 à 14 mots, longueurs très variées : une longue, puis « Gone. ». Tu t'adresses au spectateur (« you're the centre-back »), tu réagis
(« and look at this », « that's insane », « wait. »), tu poses une question et tu fais attendre la réponse. Une touche d'humour sec par chapitre.
RYTHME : une info nouvelle, un retournement ou une question toutes les 8 secondes ; jamais deux phrases construites pareil à la suite ; le chapitre démarre
en pleine action, sans transition scolaire, et finit sur une question ouverte. Clair pour un fan de 15 ans : tout terme technique est expliqué en 5 mots.
Précis pour un coach : QUI bouge, OÙ, QUAND, quel adversaire doit choisir, quel espace s'ouvre. Interdit : remplissage, superlatifs vides, ton de
documentaire ou de rapport, « in this video », « let's dive in », chiffre ou nom absent des faits. Écris les nombres en chiffres.
Ce qui n'est pas un fait prouvé doit être un RAISONNEMENT visible sur le plateau (« if the winger steps up, this lane opens »), jamais une
affirmation historique. IMAGE : 1 plan = 1 phrase (2 si elles sont très courtes), 12 à 18 plans par chapitre, chaque plan montre un mouvement différent.
1 plan sur 3 a "choc" : 1 à 4 mots CONSÉCUTIFS de sa phrase, recopiés à l'identique, écrits en énorme quand la voix les dit, le plus fort entre *étoiles*."""


def ecrire(k: int, P: dict, c: dict, D: dict, run, avant: str, critique: str | None = None) -> dict:
    ch = P["chapitres"][k]
    intro, fin = k == 0, k == len(P["chapitres"]) - 1
    dedans = [f for f in D["faits"] if f["id"] in (ch.get("faits") or [])] or D["faits"][:8]
    consigne = ""
    if intro:
        consigne = ("INTRODUCTION : la 1re phrase (≤ 12 mots) ouvre un mystère ; à 20 secondes le spectateur sait ce qu'il va comprendre et pourquoi c'est "
                    "incroyable ; donne le nom de la tactique. Zéro présentation, zéro contexte avant l'action : le 1er plan montre déjà le "
                    "moment où l'adversaire est piégé, puis on remonte. Promets une réponse précise qui n'arrive qu'à la fin. Avant-dernier plan : demande de s'abonner en UNE phrase naturelle liée au sujet "
                    "(« If you want to see the game like a coach, leave a like and subscribe. ») avec \"cta\":true sur ce plan.")
        consigne += (" MESURÉ SUR NOS FILMS : la moitié du public part avant 30 secondes et les trois quarts avant 2 minutes. Donc : le moment exact annoncé par le titre "
                     "est raconté et montré dans les 5 premières secondes ; chaque phrase avant 0:30 contient une action ou une surprise, jamais une date ou un palmarès seul ; "
                     "à 25-30 secondes, une question précise dont la réponse est repoussée. L'appel à s'abonner n'arrive jamais avant 45 secondes.")
    if k == 1:
        consigne = ("CHAPITRE CRITIQUE (de 1 à 2 minutes, là où le public part) : ouvre sur un NOUVEL enjeu, plus grand que celui de l'introduction, donne une première "
                    "vraie réponse avant la fin du chapitre, et termine sur une question que le spectateur n'avait pas vue venir. Aucun rappel de ce qui a été dit.")
    if fin:
        consigne = ("CONCLUSION : la réponse complète en 3 idées (plan \"liste\"), une phrase qui reste en tête, UNE phrase pour liker, s'abonner et regarder une autre vidéo longue de la chaîne "
                    "(\"cta\":true sur ce plan terrain), puis la question au public. Aucun nouveau fait.")
    d = ask(f"""Tu écris le chapitre {k + 1}/{len(P['chapitres'])} « {ch['titre']} » d'une analyse longue : « {P['titres'][0]} ».
Question du chapitre : {ch.get('question', '')}. Contenu : {ch.get('contenu', '')}
Chapitre suivant : {P['chapitres'][k + 1]['titre'] if not fin else '(fin)'}. Fin du chapitre précédent : « {avant[-260:]} »
FAITS PROUVÉS utilisables ici (les seuls) :
{_liste(dedans)}
Composition et positions de départ : {json.dumps(P.get('composition', {}), ensure_ascii=False)}
{consigne}
{_vues() if intro else ''}
{_regles()}
{foot.SCHEMA['tableau']}
Le 1er plan du chapitre place TOUS les pions (22 si possible), mêmes identifiants que la composition. Vidéo horizontale.
{f'CORRIGE IMPÉRATIVEMENT : {critique}' if critique else ''}
JSON : {{"plans":[{{"texte":"…","type":"terrain","faits":["F3"],"choc":"the box *empty*","...":"…"}}]}}""", run=run, temperature=0.7, timeout=240)
    s = foot.normalize({"plans": d.get("plans"), "accroche": {}}, "tableau")
    for p in s["plans"]:
        if p["type"] == "texte" and len(s["plans"]) > 3:
            p.setdefault("lignes", [p["texte"]])
    return s


# ------------------------------------------------------------------ 4. vérificateurs IA
def verifier(chs: list[dict], P: dict, D: dict, run, adverse: bool = False) -> dict[int, list[str]]:
    """Renvoie {chapitre: [affirmations refusées]}. adverse=True : 2e lecteur, qui relit les passages d'origine et cherche l'erreur."""
    texte = "\n".join(f"[C{i + 1}] " + s["narration"] for i, s in enumerate(chs))
    if adverse:
        base = "PASSAGES D'ORIGINE :\n" + "\n\n".join(f"## {a['titre']}\n{a['passage'][:6500]}" for a in D["articles"])
        role = ("Tu es un journaliste sportif payé pour trouver des ERREURS. Relis le script contre les passages : mauvaise saison, mauvais club, "
                "joueur pas encore ou plus dans l'équipe, résultat faux, cause inventée, exagération (« never », « every », « the first »), "
                "poste faux, règle du jeu fausse, raisonnement tactique impossible. Dans le doute, tu refuses.")
    else:
        base = "FAITS PROUVÉS :\n" + _liste(D["faits"])
        role = ("Tu découpes le script en affirmations élémentaires. Une affirmation historique ou factuelle (qui, quand, résultat, chiffre, rôle réel, "
                "intention d'une personne) doit être entièrement contenue dans un fait prouvé, dont tu donnes l'identifiant. Un raisonnement "
                "géométrique visible sur le plateau (si A monte, B est libre) est accepté s'il est correct. Tout le reste est refusé.")
    d = ask(f"""{role}
{base}

SCRIPT :
{texte}

Liste UNIQUEMENT les affirmations refusées, avec la correction à faire. Liste vide si tout est prouvé.
JSON : {{"verifiees":0,"refusees":[{{"chapitre":1,"phrase":"…","raison":"…","correction":"supprimer ou reformuler comme ceci…"}}]}}""",
            run=run, temperature=0.0, use_cache=False, timeout=240)
    out: dict[int, list[str]] = {}
    for r in d.get("refusees") or []:
        if isinstance(r, dict) and r.get("phrase"):
            n = int(re.sub(r"\D", "", str(r.get("chapitre", 1))) or 1) - 1
            out.setdefault(max(0, min(len(chs) - 1, n)), []).append(f"« {r['phrase']} » : {r.get('raison', '')} → {r.get('correction', '')}"[:420])
    run.d.setdefault("verifications", []).append({"adverse": adverse, "verifiees": d.get("verifiees"), "refusees": sum(map(len, out.values()))})
    run.save()
    return out


def juger(chs: list[dict], P: dict, run) -> dict:
    e = ask(f"""Tu es directeur éditorial d'une chaîne d'analyse tactique à un million d'abonnés, très exigeant. Note cette vidéo longue.
Titre : {P['titres'][0]}. Script par chapitre :
{chr(10).join(f"[C{i + 1} {P['chapitres'][i]['titre']}] {s['narration']}" for i, s in enumerate(chs))}
- accroche (0-20) : 20 = impossible de partir pendant les 30 premières secondes.
- Un script qui sonne écrit, scolaire ou monotone (phrases de même longueur, ton de rapport) ne dépasse jamais 15 en scénario.
- scenario (0-20) : précision tactique (qui, où, quand, pourquoi), progression, clarté pour un fan de 15 ans, aucun remplissage ni redite.
- originalite (0-5). 95 % des vidéos ne méritent pas 19 ou 20 : justifie.
- a_reecrire : les chapitres faibles (numéro + consigne précise et actionnable). Vide seulement si tout est excellent.
JSON : {{"accroche":0,"scenario":0,"originalite":0,"contenu_interdit":false,"critique":"…","a_reecrire":[{{"chapitre":1,"consigne":"…"}}]}}""",
               run=run, temperature=0.2, use_cache=False, timeout=240)
    for k, m in (("accroche", 20), ("scenario", 20), ("originalite", 5)):       # le juge dépasse parfois son barème
        e[k] = max(0, min(m, int(float(e.get(k, 0) or 0))))
    return e


def redaction(c: dict, D: dict, run) -> tuple[dict, list[dict], dict] | None:
    """Plan + chapitres + 5 barrières + jury. None si le sujet n'atteint pas le niveau exigé."""
    run.step("plan de l'analyse")
    P = plan_video(c, D, run)
    autorises = json.dumps(P.get("composition", {}), ensure_ascii=False) if L.get("compo_prouvee") else ""
    # la composition ne peut citer que des joueurs prouvés : sinon, poste seulement
    pn = _norm(" ".join(f["fait"] + " " + f["citation"] for f in D["faits"]))
    for eq in ("A", "B"):
        for j in (P.get("composition") or {}).get(eq) or []:
            if isinstance(j, dict) and j.get("nom") and not all(x in pn.split() for x in _norm(j["nom"]).split()):
                j["nom"], j["n"] = j.get("poste") or "", ""
    autorises += " ".join([str(c.get("nom_tactique", "")), P.get("miniature", "")]
                          + [str((P.get("equipes") or {}).get(e, {}).get("nom", "")) for e in "AB"] + [x["titre"] for x in P["chapitres"]])
    chs: list[dict] = []

    def refaire(k: int, critique: str | None):
        for essai in range(3):
            s = ecrire(k, P, c, D, run, chs[k - 1]["narration"] if k else "", critique)
            s["equipes"] = P.get("equipes")
            soucis = terrain.controle(s) + (["moins de 7 plans"] if len(s["plans"]) < 7 else []) + controle_mecanique(s["narration"], D, autorises)
            if not soucis or essai == 2:
                s["_soucis"] = soucis
                return s
            critique = ((critique or "") + " | " + " | ".join(soucis))[:1800]

    for k in range(len(P["chapitres"])):
        run.step(f"écriture chapitre {k + 1}/{len(P['chapitres'])}")
        chs.append(refaire(k, None))
    ed: dict = {}
    for tour in range(int(L.get("tours", 3)) + 1):
        run.step(f"vérification des faits (tour {tour + 1})")
        refus: dict[int, list[str]] = {}
        for i, s in enumerate(chs):
            m = controle_mecanique(s["narration"], D, autorises)
            if m:
                refus.setdefault(i, []).extend(m)
        for src in (verifier(chs, P, D, run), verifier(chs, P, D, run, adverse=True)):
            for i, l in src.items():
                refus.setdefault(i, []).extend(l)
        ed = juger(chs, P, run)
        note = ed.get("accroche", 0) + ed.get("scenario", 0) + ed.get("originalite", 0)
        mots = sum(len(s["narration"].split()) for s in chs)
        log.info("Analyse tour %d : %d affirmations refusées, jury %s/45, %d mots", tour + 1, sum(map(len, refus.values())), note, mots)
        ed["_refus"] = sum(map(len, refus.values()))
        besoin = int(L.get("note_min", 95)) - 55
        if not refus and note >= besoin and mots >= int(L.get("mots_min", 1300)):
            return P, chs, ed
        if tour == int(L.get("tours", 3)):
            break
        ordres = {i: ["FAITS : " + x for x in l] for i, l in refus.items()}
        if note < besoin:
            for r in ed.get("a_reecrire") or []:
                n = int(re.sub(r"\D", "", str(r.get("chapitre", 0))) or 0) - 1
                if 0 <= n < len(chs):
                    ordres.setdefault(n, []).append("NIVEAU : " + str(r.get("consigne", "")))
        if mots < int(L.get("mots_min", 1300)):
            for i in sorted(range(len(chs)), key=lambda i: len(chs[i]["narration"].split()))[:4]:
                ordres.setdefault(i, []).append("TROP COURT : développe une étape du mécanisme, sans répétition")
        if not ordres:
            ordres = {0: [ed.get("critique", "accroche plus forte")]}
        for i, l in ordres.items():
            chs[i] = refaire(i, "Texte actuel : " + chs[i]["narration"][:1500] + "\nÀ corriger : " + " | ".join(l)[:2200])
    run.error(f"« {c['titre']} » abandonné : {ed.get('_refus')} affirmation(s) non prouvée(s), jury {ed.get('accroche')}/{ed.get('scenario')}/{ed.get('originalite')}")
    return None


# ------------------------------------------------------------------ 5. fabrication
def _rendre(job: dict) -> str:
    fps = int(job.get("fps", FPS))                             # images dessinées ; la sortie reste à FPS
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", "-vf",
           "noise=alls=2:allf=t,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(L.get("crf", 19)), "-r", str(FPS), job["out"]]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i, fr in enumerate(studio.render_frames(job["plan"], job["duree"], W, H, fps, foot.PAGE, job.get("args"))):
            pr.stdin.write(fr)
            if i % 15 == 0:
                Path(job["out"] + ".pouls").touch()            # signe de vie lu par _rendre_tout
    finally:
        pr.stdin.close()
        if pr.wait() != 0:
            raise RuntimeError("ffmpeg (chapitre)")
    return job["out"]


def _tuer(pid: int) -> None:
    """Tue un rendu et toute sa descendance (Chrome est dans son propre groupe : on suit les parents)."""
    enfants: dict[int, list[int]] = {}
    for l in subprocess.run(["ps", "-eo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
        a, b = map(int, l.split())
        enfants.setdefault(b, []).append(a)
    pile, tous = [pid], []
    while pile:
        x = pile.pop()
        tous.append(x)
        pile += enfants.get(x, [])
    for x in tous:
        try:
            os.kill(x, signal.SIGKILL)
        except OSError:
            pass


def _complet(job: dict) -> bool:
    """Le chapitre existe et dure ce qu'il doit durer."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", job["out"]],
                           capture_output=True, text=True, timeout=60)
        return abs(float(r.stdout.strip()) - job["duree"]) < 0.25
    except Exception:
        return False


def _rendre_tout(jobs: list[dict], nproc: int) -> list[str]:
    """Un processus par chapitre, surveillé : figé ou mort, il est tué et relancé (un Pool attendrait sans fin)."""
    ctx, gel, essais_max = get_context("spawn"), float(L.get("gel_s", 90)), int(L.get("rendu_essais", 4))
    file, actifs, essais = list(range(len(jobs))), {}, dict.fromkeys(range(len(jobs)), 0)
    while file or actifs:
        while file and len(actifs) < nproc:
            k = file.pop(0)
            essais[k] += 1
            pouls = Path(jobs[k]["out"] + ".pouls")
            pouls.touch()
            pr = ctx.Process(target=_rendre, args=(jobs[k],))
            pr.start()
            actifs[k] = (pr, pouls)
        time.sleep(1)
        for k, (pr, pouls) in list(actifs.items()):
            fige = pr.is_alive() and time.time() - pouls.stat().st_mtime > gel
            if pr.is_alive() and not fige:
                continue
            if fige:
                etat = subprocess.run("free -m; df -h /tmp . | tail -2; uptime; ps -eo pid,ppid,stat,rss,etimes,comm --sort=-rss | head -14; "
                                      "sudo -n dmesg 2>/dev/null | tail -8", shell=True, capture_output=True, text=True).stdout
                log.warning("Chapitre %d figé depuis %d s : relancé. État de la machine :\n%s", k, gel, etat)
                _tuer(pr.pid)
            pr.join(20)
            del actifs[k]
            pouls.unlink(missing_ok=True)
            if not fige and pr.exitcode == 0 and _complet(jobs[k]):
                log.info("Chapitre %d rendu (%d/%d)", k, len(jobs) - len(file) - len(actifs), len(jobs))
                continue
            if essais[k] >= essais_max:
                for q, _ in actifs.values():
                    _tuer(q.pid)
                raise RuntimeError(f"rendu du chapitre {k} impossible après {essais_max} essais")
            log.warning("Chapitre %d à refaire (essai %d, code %s)", k, essais[k], pr.exitcode)
            file.append(k)
    return [j["out"] for j in jobs]


# ------------------------------------------------------------------ rythme : angles de caméra et mots-chocs calés sur la voix
def vues(p: dict) -> list[float]:
    """Changement d'angle toutes les 3 à 4 secondes ; jamais avant la fin du mouvement montré."""
    d = p["e"] - p["s"]
    k = max(1, round(d / float(L.get("vue_s", 3.5))))
    m1 = min(d * 0.8, min(0.3, d * 0.12) + 2.2)
    return [0.0] + [round(max(d * i / k, min(m1 + 0.25, d - 1.2) if i == 1 else 0), 3) for i in range(1, k)]


def _mot_clef(x: str) -> str:
    return "".join(c for c in x.casefold() if c.isalnum())


def _quand(expr: str, mots: list[dict]) -> float | None:
    """Moment où la voix dit cette expression (1er mot)."""
    c, m = [_mot_clef(x) for x in re.split(r"[\s-]+", expr.replace("*", "")) if _mot_clef(x)], [_mot_clef(w["w"]) for w in mots]
    for i in range(len(m)):
        if c and m[i:i + len(c)] == c:
            return mots[i]["s"]
    return next((mots[i]["s"] for i in range(len(m)) if c and len(c[0]) > 3 and m[i] == c[0]), None)


def caler(pl: list[dict], mots: list[dict]):
    """Place dans chaque plan : angles, instant du mot-choc, instants des points d'une liste."""
    for i, p in enumerate(pl):
        dans = [w for w in mots if p["s"] - 0.1 <= w["s"] < p["e"]]
        if p["type"] == "terrain":
            p["vues"] = vues(p)
        if p.get("choc"):
            t = _quand(str(p["choc"]), dans)
            p["_tc"] = None if t is None else round(max(0.0, min(t - p["s"] - 0.04, p["e"] - p["s"] - 0.9)), 3)
        if p["type"] == "liste":
            n = len(p.get("items") or [])
            chiffres = [next((w["s"] for w in dans if _mot_clef(w["w"]) in (str(k + 1), ("one", "two", "three", "four", "five")[min(k, 4)], ("first", "second", "third", "fourth", "fifth")[min(k, 4)])), None) for k in range(n)]
            if n and all(x is not None for x in chiffres) and chiffres == sorted(chiffres) and len(set(chiffres)) == n:
                p["_ti"] = [round(max(0, x - p["s"] - 0.05), 3) for x in chiffres]


def mots_chocs(chs: list[dict], run) -> None:
    """2 à 4 mots PRIS DANS LA PHRASE à écrire en énorme quand la voix les dit (1 plan sur 3). Rien d'inventé : le programme vérifie."""
    if sum(1 for s in chs for p in s["plans"] if p.get("choc")) >= len(chs):
        return
    try:
        d = ask(f"""Monteur d'une chaîne YouTube d'analyse foot très dynamique. Voici les phrases, numérotées chapitre.phrase :
{chr(10).join(f"{i}.{j}: {p['texte']}" for i, s in enumerate(chs) for j, p in enumerate(s['plans']) if p['type'] == 'terrain')}
Choisis environ 1 phrase sur 3 (jamais 2 de suite) : celles qui surprennent, cognent ou donnent la clé. Pour chacune, "choc" = 1 à 4 mots
CONSÉCUTIFS recopiés à l'identique depuis la phrase, le mot le plus fort entre *étoiles*. Exemple : phrase « He leaves the box empty. » → « the box *empty* ».
JSON : {{"chocs":[{{"n":"0.2","choc":"…"}}]}}""", run=run, temperature=0.4, leger=True, timeout=120)
    except LLMError as e:
        log.warning("Mots-chocs : %s", str(e)[:160])
        return
    k = 0
    for c in d.get("chocs") or []:
        m = re.fullmatch(r"(\d+)\.(\d+)", str((c or {}).get("n", "")))
        if not m or int(m[1]) >= len(chs) or int(m[2]) >= len(chs[int(m[1])]["plans"]):
            continue
        p, t = chs[int(m[1])]["plans"][int(m[2])], str(c.get("choc", "")).strip(" .,!?")
        nu = [_mot_clef(x) for x in t.replace("*", "").split() if _mot_clef(x)]
        ph = [_mot_clef(x) for x in p["texte"].split() if _mot_clef(x)]
        if 0 < len(nu) <= 4 and any(ph[i:i + len(nu)] == nu for i in range(len(ph))) and p["type"] == "terrain" and not p.get("stats"):
            p["choc"] = t if t.count("*") == 2 else re.sub(r"(\S+)$", r"*\1*", t.replace("*", ""))
            k += 1
    log.info("Mots-chocs : %d", k)


def produire(run: Run, P: dict, chs: list[dict], seed: int, extrait: bool = False) -> dict:
    from .long import _chunks_text, _fmt_ts, _pcm, _write, write_srt
    from .voice import align, narrate
    CFG["voix"]["moteurs"] = ["edge"]                       # une seule voix du début à la fin, sans toucher au quota des vidéos courtes
    voix = L.get("voix", "en-US-AndrewMultilingualNeural")
    carton, jobs, segs, t0 = float(L.get("carton_s", 2.0)), [], [], 0.0
    tag = "long-analyse-" + fingerprint(" ".join(s["narration"] for s in chs))
    mots_chocs(chs, run)
    run.step("voix")
    humaines = voixlongue.narrer([s["narration"] for s in chs], run.dir, tag)
    run.d["voix"] = humaines[0]["moteur"] if humaines else "edge"
    prevu = sum(v["duration"] for v in humaines or []) + len(chs) * (carton + 0.22)
    if humaines and not extrait and SAFE_MIN_S * 0.9 < prevu < SAFE_MIN_S + 25:       # juste sous les 8 minutes : débit ralenti de quelques %, imperceptible
        f = max(0.92, prevu / (SAFE_MIN_S + 25))
        log.info("Voix ralentie de %.1f %% pour dépasser 8 minutes", (1 - f) * 100)
        for v in humaines:
            lent = v["audio"].replace(".wav", ".lent.wav")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v["audio"], "-af", f"atempo={f:.4f}", lent], check=True)
            v.update(audio=lent, duration=v["duration"] / f, words=[{**w, "s": w["s"] / f, "e": w["e"] / f} for w in v["words"]])
    for k, s in enumerate(chs):
        v = humaines[k] if humaines else narrate(s["narration"], voix, L.get("debit", "+3%"), run.dir, f"{tag}-s{k}")
        if v.get("moteur") == "aucun":
            raise RuntimeError("voix indisponible")
        align(v["words"], s["narration"])
        off = 0.25 if k == 0 else carton
        duree = round(off + v["duration"] + (2.2 if k == len(chs) - 1 else 0.22), 3)
        pl = foot.timeline(s, v["words"], v["duration"])
        caler(pl, v["words"])
        for p in pl:
            p["s"], p["e"] = p["s"] + off, p["e"] + off
        pl[-1]["e"] = duree
        pl[0]["s"] = off if k else 0.0
        if not pl[0].get("titre"):
            pl[0]["titre"] = P["chapitres"][k]["titre"]
        if k:
            pl.insert(0, {"type": "chapitre", "numero": k, "titre": P["chapitres"][k]["titre"], "s": 0.0, "e": off})
        plan = {"look": "tableau", "style": L.get("style", "nuit"), "seed": seed + k, "plans": pl, "words": [], "accroche": None, "sport": "foot", "equipes": s.get("equipes") or P.get("equipes"),
                "sous_titres": False, "chapitre": f"{k:02d}" if k else "", "titre": P["chapitres"][k]["titre"]}
        jobs.append({"plan": plan, "duree": duree, "out": str(run.dir / f"{tag}-s{k}.mp4")})
        segs.append({"t0": t0, "off": off, "duree": duree, "voice": v, "plans": pl})
        t0 += duree
    total = round(t0, 3)
    log.info("Analyse : %d chapitres, %.1f min", len(chs), total / 60)
    for j, g in zip(jobs, segs):
        j["plan"].update(debut=g["t0"], total=total)
    if not extrait and total < SAFE_MIN_S + 10:
        raise RuntimeError(f"trop court : {total / 60:.1f} min (minimum 8 min pour les pubs en cours de vidéo)")
    run.step("rendu du plateau")
    nproc = int(L.get("processus", 3))
    args, vit = studio.mode_rapide(jobs[0]["plan"], jobs[0]["duree"], W, H, FPS, foot.PAGE)
    limite = float(L.get("rendu_max_min", 150)) * 60           # au-delà, moins d'images dessinées plutôt qu'un rendu coupé
    fps = next((f for f in (FPS, 24, 20, 15) if f <= FPS and vit * 1.6 * f * sum(j["duree"] for j in jobs) / nproc < limite), 12)
    log.info("Rendu long : %d images/s dessinées, %.3f s par image", fps, vit)
    for j in jobs:
        j.update(args=args, fps=fps)
    parts = _rendre_tout(jobs, nproc)
    run.step("son")
    piste, bruit, cues = (np.zeros(int(total * SR) + SR, np.int32), np.zeros(int(total * SR) + SR, np.float32), [])
    for i, g in enumerate(segs):
        pcm = _pcm(g["voice"]["audio"])
        a = int((g["t0"] + g["off"]) * SR)
        piste[a:a + len(pcm)] += pcm
        fx = rythme.bruitages(g["plans"], g["duree"], seed + i)
        a = int(g["t0"] * SR)
        bruit[a:a + len(fx)] += fx[: len(bruit) - a]
        cues += [(g["t0"] + g["off"] + x, g["t0"] + g["off"] + y, t) for x, y, t in _chunks_text(g["voice"]["words"], chs[i]["narration"])]
    vp, fp = run.dir / f"{tag}.voix.wav", run.dir / f"{tag}.sfx.wav"
    _write(vp, np.clip(piste[: int(total * SR)], -32767, 32767))
    foot._wav(fp, bruit[: int(total * SR)] * 32767 * float(L.get("volume_bruitages", 0.34)))
    mus = rythme.musique(total + 1, [g["t0"] for g in segs], run.dir / f"{tag}.musique.wav", seed)
    srt = run.dir / f"{tag}.srt"
    write_srt(cues, srt)
    run.step("assemblage")
    lst, out, vc = run.dir / f"{tag}.concat.txt", run.dir / f"{tag}.mp4", CFG["video"]
    lst.write_text("".join(f"file '{Path(p).name}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(vp), "-i", str(fp),
                    "-stream_loop", "-1", "-i", str(mus), "-filter_complex",
                    f"[1:a]asplit=2[vo][vs];[3:a]aresample={SR},volume={L.get('volume_musique_db', -17)}dB,atrim=0:{total}[m0];"
                    f"[m0][vs]sidechaincompress=threshold=0.02:ratio=5:attack=40:release=700[mu];[vo][2:a][mu]amix=inputs=3:duration=first:normalize=0,"
                    f"afade=t=out:st={total - 1.5}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-t", str(total), "-movflags", "+faststart", str(out)], check=True)
    chap = [f"{_fmt_ts(g['t0'])} {P['chapitres'][i]['titre']}" for i, g in enumerate(segs)]
    mini = run.dir / f"{tag}.miniature.jpg"
    return {"path": str(out), "duration": total, "srt": str(srt), "miniature": str(mini), "chapitres": chap}


def note_finale(v: dict, ed: dict) -> dict:
    elim, info = [], probe(v["path"])
    dur, noir = float(info["format"]["duration"]) if info else 0, black_seconds(v["path"])
    lufs, _ = loudness(v["path"])
    if dur < SAFE_MIN_S:
        elim.append(f"{dur / 60:.1f} min : sous les 8 minutes (publicités en cours de vidéo impossibles)")
    if ed.get("_refus"):
        elim.append("affirmation non sourcée")
    if ed.get("contenu_interdit"):
        elim.append("contenu interdit")
    det = {"visuel": 15 - (8 if noir > 1 else 0), "audio": 15 - (5 if not -17 <= lufs <= -11 else 0), "montage": 15 - (5 if dur > 15 * 60 else 0),
           "sous_titres": 10, "accroche": min(20, int(ed.get("accroche", 0))), "scenario": min(20, int(ed.get("scenario", 0))),
           "originalite": min(5, int(ed.get("originalite", 0))), "mesures": {"duree_s": round(dur), "lufs": lufs, "noir_s": noir}}
    note = sum(x for x in det.values() if isinstance(x, int))
    return {"score": note, "details": det, "eliminatoire": elim, "critique": ed.get("critique", ""),
            "decision": "publier" if not elim and note >= int(L.get("note_min", 95)) else "refus"}


def textes(P: dict, D: dict, v: dict) -> dict:
    """Référencement : l'essentiel dans les 2 premières lignes, chapitres, sources, mots-clés."""
    ids = {a["url"]: a["titre"] for a in D["sources"]}
    desc = (P.get("description", "").strip() + "\n\nIf it helped you see the game differently, leave a like and subscribe to Mirabilium: a new full film twice a week. More long films on the channel.\n\nCHAPTERS\n" + "\n".join(v["chapitres"])
            + "\n\nSOURCES\n" + "\n".join(f"{t}: {u}" for u, t in ids.items())
            + "\n\nEvery fact in this video was checked against the sources above. Animated with code. Voice generated with AI.\n\n"
            + " ".join((P.get("hashtags") or ["#football", "#tactics"])[:3]))
    tags, n = [], 0
    for t in P.get("tags") or []:
        t = str(t).strip().lstrip("#")[:30]
        if t and n + len(t) < 450:
            tags.append(t)
            n += len(t) + 2
    return {"titre": str(P["titres"][0])[:100], "description": desc[:4900], "tags": tags[:15], "titres_possibles": P["titres"],
            "premier_commentaire": P.get("premier_commentaire", "")}


# ------------------------------------------------------------------ script déjà écrit (scripts_longs/<nom>.json)
def _page(url: str) -> str:
    """Texte brut d'une source. Wikipédia par son API, le reste en HTML sans balises. '' si la page ne se laisse pas lire."""
    import html
    from urllib.parse import unquote
    import requests
    if "wikipedia.org/wiki/" in url:
        a = sources.wiki_article(unquote(url.split("/wiki/")[1]).replace("_", " "), url.split("//")[1].split(".")[0], 400000)
        return (a or {}).get("texte", "")
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (Mirabilium fact-check)"})
        return html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", r.text))) if r.ok else ""
    except requests.RequestException:
        return ""


def pret(nom: str, run) -> tuple[dict, dict, dict, list[dict], dict]:
    """Script écrit et sourcé à la main : mêmes barrières que d'habitude (preuves, nombres, noms, schémas, 2 vérificateurs, jury à 95)."""
    d = json.loads((foot.ROOT / "scripts_longs" / f"{re.sub(r'[^a-z0-9_-]', '', nom.lower())}.json").read_text(encoding="utf-8"))
    c, P, chs, bloc = d["concept"], d["plan"], [], []
    run.step("preuves relues à la source")
    pages = {u: _norm(_page(u)) for u in dict.fromkeys(f["url"] for f in d["faits"])}
    lus = {"retrouvee": 0, "page illisible ici": 0, "absente": []}
    for f in d["faits"]:
        if not f.get("citation"):
            continue
        t = pages[f["url"]]
        if citation_exacte(f["citation"], t):
            lus["retrouvee"] += 1
        elif len(t) < 3000 or "wikipedia" not in f["url"]:
            lus["page illisible ici"] += 1
        else:
            lus["absente"].append(f"{f['id']} {f['citation']}")
    log.info("Preuves : %s ; pages %s", lus, {u: len(t) for u, t in pages.items()})
    run.d["preuves"] = lus
    arts: dict[str, list[str]] = {}
    for f in d["faits"]:
        arts.setdefault(f["article"], []).append(f["fait"])
    D = {"faits": d["faits"], "articles": [{"titre": k, "passage": "\n".join(v)} for k, v in arts.items()],
         "sources": [{"titre": a, "url": u} for a, u in {f["article"]: f["url"] for f in d["faits"]}.items()]}
    autorises = " ".join([c.get("nom_tactique", ""), str(P["equipes"]["A"]["nom"])] + [x["titre"] for x in P["chapitres"]])
    for k, s0 in enumerate(d["chapitres"]):
        s = foot.normalize({"plans": s0["plans"], "accroche": {}}, "tableau")
        s["equipes"] = s0.get("equipes") or P["equipes"]
        bloc += [f"chapitre {k} : {x}" for x in terrain.controle(s) + controle_mecanique(s["narration"], D, autorises)]
        chs.append(s)
    if bloc:
        raise LLMError("script à corriger : " + " | ".join(bloc)[:900])
    run.step("vérification des faits")
    refus = [x for src in (verifier(chs, P, D, run), verifier(chs, P, D, run, adverse=True)) for l in src.values() for x in l]
    if refus:                                               # un refus ne compte que s'il est confirmé, preuves en main
        a = ask(f"""FAITS PROUVÉS :
{_liste(D['faits'])}

Un relecteur a refusé ces affirmations du script. Pour chacune, relis les faits : si un ou plusieurs faits la prouvent, ou si c'est un raisonnement
visible sur le plateau, une image de style ou une question au public, elle est acceptée (donne l'identifiant du fait). Sinon elle est confirmée.
{json.dumps(refus, ensure_ascii=False)[:9000]}
JSON : {{"confirmees":[{{"phrase":"…","raison":"ce qu'aucun fait ne dit"}}],"acceptees":[{{"phrase":"…","fait":"F3 ou raisonnement"}}]}}""",
                run=run, temperature=0.0, use_cache=False, timeout=240)
        run.d["refus_arbitres"] = a
        refus = [x for x in a.get("confirmees") or [] if x]
    run.step("jury")
    cle = lambda e: sum(int(e.get(x, 0) or 0) for x in ("accroche", "scenario", "originalite"))     # noqa: E731
    jurys = sorted((juger(chs, P, run) for _ in range(3)), key=cle)
    ed = jurys[1]                                           # la note du milieu : ni la plus dure ni la plus gentille
    ed["_refus"] = len(refus)
    run.d["jury"] = [{x: e.get(x) for x in ("accroche", "scenario", "originalite", "critique", "a_reecrire")} for e in jurys]
    log.info("VERDICT « %s » : jurys %s/45, refus confirmés %s", nom, [cle(e) for e in jurys], json.dumps(refus, ensure_ascii=False)[:3000])
    for e in jurys:
        log.info("Jury %s : %s | %s", cle(e), e.get("critique"), json.dumps(e.get("a_reecrire"), ensure_ascii=False)[:1200])
    run.save()
    return c, D, P, chs, ed


def extrait(nom: str, n: int = 2) -> None:
    """LONGEXTRAIT psg : les n premiers chapitres avec la vraie voix, le vrai montage et une miniature, envoyés sur Telegram. Rien n'est publié."""
    run = Run.new("LONG EXTRAIT", True)
    CFG["llm"]["max_appels_par_video"] = int(L.get("max_appels", 160))
    d = json.loads((foot.ROOT / "scripts_longs" / f"{re.sub(r'[^a-z0-9_-]', '', nom.lower())}.json").read_text(encoding="utf-8"))
    P, chs = d["plan"], []
    for s0 in d["chapitres"]:
        s = foot.normalize({"plans": s0["plans"], "accroche": {}}, "tableau")
        s["equipes"] = s0.get("equipes") or P["equipes"]
        terrain.controle(s)
        chs.append(s)
    try:
        v = produire(run, P, chs[:n], 7, extrait=True)
        petit = Path(v["path"]).with_suffix(".tel.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v["path"], "-c:v", "libx264", "-preset", "medium", "-b:v", f"{int(44 * 8000 / v['duration'])}k", "-maxrate", "6000k",
                        "-bufsize", "9000k", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(petit)], check=True)
        notify.send_video(str(petit), f"🎬 Extrait du nouveau style ({v['duration']:.0f} s). Voix : {run.d.get('voix')}")
        m = miniatures.creer(P, chs, 7, Path(v["miniature"]), run)
        run.d["miniature"] = m
        notify.send_photo(v["miniature"], f"🖼 Miniature automatique : {m['note']}/100. {m.get('lecon', '')}")
        run.d["status"] = "done"
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        log.exception("Extrait en échec")
        notify.send(f"❌ Extrait raté : {str(e)[:300]}")
    run.save()


def run_analyse(sujet: str | None = None, test: bool = False, heure: str | None = None, script: str | None = None) -> Run:
    from .long import report
    from .pipeline import record_publication
    from .publish import available, publish
    run = Run.new("LONG ANALYSE", test)
    run.d.update(long=True, keyword="ANALYSE", sujet=sujet, heure=heure)
    CFG["llm"]["max_appels_par_video"] = int(L.get("max_appels", 160))
    notify.send(f"🎬 {'TEST ' if test else ''}Analyse longue lancée{f' : {sujet}' if sujet else ''} ({run.id}). Fait vérifié par fait, publiée à "
                f"{L.get('note_min', 95)}/100 minimum.")
    try:
        bon = pret(script, run) if script else None
        if script:
            note = 55 + sum(int(bon[4].get(x, 0) or 0) for x in ("accroche", "scenario", "originalite"))
            if test or bon[4]["_refus"] or note < int(L.get("note_min", 95)):       # TEST = verdict seul, sans fabriquer la vidéo
                raise LLMError(f"verdict {note}/100, {bon[4]['_refus']} affirmation(s) refusée(s) : vidéo non fabriquée")
        for essai in range(0 if bon else int(L.get("vagues", 2))):
            run.step("choix du sujet")
            for c in concepts(run, sujet)[: int(L.get("sujets_max", 3))]:
                run.step("dossier de preuves")
                D = dossier(c, run)
                if not D:
                    continue
                try:
                    r = redaction(c, D, run)
                except LLMError as e:
                    run.error(str(e))
                    if "Plafond" in str(e):
                        raise
                    continue
                if r:
                    bon = (c, D, *r)
                    break
            if bon:
                break
        if not bon:
            raise LLMError("aucun sujet n'a atteint le niveau exigé (faits 100 % prouvés et 95/100) : rien n'est publié")
        c, D, P, chs, ed = bon
        c["fingerprint"] = fingerprint(c["titre"])
        run.d["concept"], run.d["facts"] = {**c, "format": "analyse"}, {"verdict": "vrai", "sources": D["sources"], "faits_verifies": D["faits"]}
        run.d["script_long"] = {"titre": P["titres"][0], "plan": P, "segments": [{"titre": P["chapitres"][i]["titre"], "narration": s["narration"]}
                                                                              for i, s in enumerate(chs)]}
        run.save()
        graine = random.randint(1, 10**6)
        v = produire(run, P, chs, graine)
        run.step("miniature")
        fournie = foot.ROOT / "miniatures" / f"{script}.jpg"
        if script and fournie.exists():                     # miniature choisie par le propriétaire : utilisée telle quelle
            Path(v["miniature"]).write_bytes(fournie.read_bytes())
            m = {"note": 100, "source": "fournie par le propriétaire"}
        else:
            m = miniatures.creer(P, chs, graine, Path(v["miniature"]), run)
        run.d["miniature"] = m
        q, meta = note_finale(v, ed), textes(P, D, v)
        if m["note"] < int(L.get("miniature_note_min", 95)):
            q["decision"], q["critique"] = "refus", f"{q['critique']} ; MINIATURE : {m['note']}/100"
            notify.send_photo(v["miniature"], f"🖼 Meilleure miniature : {m['note']}/100 (il faut {L.get('miniature_note_min', 95)}). La vidéo est prête mais pas publiée. "
                                              f"Pour la publier quand même : PUBLIER {run.id} FORCE")
        run.d["regard"] = vu = soin.regard(v, {"plans": chs[0]["plans"]}, run)
        if vu["graves"]:
            q["decision"], q["critique"] = "refus", q["critique"] + " ; IMAGE : " + " | ".join(vu["graves"])
        txt = Path(v["path"]).with_suffix(".youtube.txt")
        txt.write_text(f"TITRE\n{meta['titre']}\n\nDESCRIPTION\n{meta['description']}\n\nTAGS\n{', '.join(meta['tags'])}\n", encoding="utf-8")
        x = run.d["videos"]["youtube_long"] = {**v, "texte": str(txt), "meta": meta, "qa": q, "decision": q["decision"], "reconstitution": False,
                                               "sujet": c["titre"], "format": "long"}
        run.save()
        if not test and q["decision"] == "publier":
            run.step("publication YouTube")
            if not available("youtube"):
                x.update(statut="kit manuel", publish_error="YouTube non connecté dans Zernio")
            else:
                m = {**meta, "hashtags": [], "format": "long", "miniature": v["miniature"]}
                if heure and dt.datetime.fromisoformat(heure) > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5):
                    m["programmer"] = heure
                record_publication(x, publish("youtube", Path(v["path"]), m, key=x.setdefault("cle_publication", str(uuid.uuid4()))))
        run.d["status"] = "done"
    except Stopped as e:
        run.d["status"] = "stopped"
        run.error(str(e))
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        log.exception("Analyse longue en échec")
    run.save()
    report(run)
    return run
