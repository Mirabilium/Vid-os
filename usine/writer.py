"""Le cerveau éditorial : histoire vraie -> vérification sur Wikipédia -> storyboard -> 3 scripts -> évaluation.

Principe : l'IA ne raconte QUE ce que disent les articles lus par le code. Chaque image est soit une vraie
archive (Wikimedia Commons, créditée), soit une reconstitution 3D étiquetée comme telle à l'écran.
"""
from __future__ import annotations

import json

from . import direction, scriptlint, sources
from .core import CFG, THEMES, fingerprint, log, recent_titles, used_topics
from .llm import ask

WPS = 2.75  # mots prononcés par seconde (voix FR edge-tts légèrement accélérée)

STYLE_GUIDE = """Règles d'écriture (obligatoires) :
- C'est un DOCUMENTAIRE court : une histoire vraie racontée comme un thriller, pas une liste de faits en vrac.
- Structure : 1) accroche = le moment le plus fort ou la question que pose l'histoire (jamais "Saviez-vous que")
  2) le contexte en une phrase (date + lieu + qui) 3) la montée (les faits, dans l'ordre, concrets)
  4) le retournement 5) une chute qui laisse une image en tête ou une vraie question.
- BOUCLE OUVERTE : l'accroche pose une question (dite ou implicite) dont la réponse n'arrive qu'à la fin.
  Le spectateur reste pour la réponse : ne la donne jamais avant le dernier quart.
- RELANCES : toutes les 6 à 8 secondes, une information nouvelle ou un mini-retournement (« sauf que… »,
  un chiffre, un détail qui cloche). Jamais deux phrases de contexte d'affilée. Chaque phrase doit donner envie
  d'entendre la suivante ; une phrase qu'on peut enlever sans rien perdre doit être enlevée.
- LE DÉTAIL PLUTÔT QUE L'ADJECTIF : un chiffre, un objet, un geste, un son précis tirés des faits valent mieux
  que « terrible » ou « mystérieux ». Montre, ne qualifie pas.
ÉCRITURE DE SÉRIE DOCUMENTAIRE (le niveau visé : un épisode de série Netflix condensé) :
- Cold open : on ouvre AU PRÉSENT sur le moment le plus fort, sans contexte (« La porte est fermée de l'intérieur. »).
  Puis retour en arrière daté (« Trois semaines plus tôt, … ») : le spectateur sait où l'histoire va, il veut savoir comment.
- Le titre à l'écran ("accroche_ecran") est un TITRE D'ÉPISODE : 2 à 5 mots, mystérieux, élégant, jamais un résumé
  (« Le dernier passager », « Ce que la neige cachait »).
- Phrases d'images : chaque phrase doit pouvoir être filmée (un lieu, un objet, un geste). Un rythme de monteur :
  phrases courtes pendant la tension, une phrase plus longue pour respirer.
- Épilogue : une dernière phrase qui résonne (ce que l'histoire dit des gens, un détail qui change tout), pas un résumé.
STORYTELLING (ce qui fait qu'une histoire se suit avec plaisir et se comprend du premier coup) :
- UN héros, présenté par une étiquette qui donne envie : « Elmer McCurdy, un braqueur tellement raté que… ».
  2 à 3 personnages nommés maximum ; chaque nom est présenté AVANT d'être utilisé ; ensuite on garde le même nom.
- Ce que le héros VEUT, ce qui l'en empêche, ce qu'il risque : sans enjeu, pas d'histoire.
- Enchaînement par cause et conséquence (« mais », « alors », « sauf que », « du coup »), jamais « et puis… et
  puis… » : chaque fait découle du précédent ou le contredit.
- Repères clairs : où on est, quand on est (« trois jours plus tard », « au même moment, à Paris… »), qui parle.
  Une idée par phrase. Un nombre difficile → une comparaison concrète (« la taille de deux terrains de foot »),
  seulement si elle est exacte.
- Planter puis récolter : un détail glissé au début revient à la fin et prend tout son sens.
- FUN FACTS : 1 ou 2 anecdotes surprenantes tirées des faits vérifiés (« petit détail : … »), placées comme une
  respiration au milieu de la montée, jamais au moment du retournement. Elles relancent l'attention et donnent
  envie de partager la vidéo.
- Le spectateur doit pouvoir résumer l'histoire en une phrase à la fin. S'il faut réfléchir pour suivre, simplifie.
- Français ORAL : comme on raconte à un pote, phrases de 4 à 18 mots, rythme qui alterne court et plus long,
  tutoiement partout, verbes au présent de narration, zéro remplissage, zéro superlatif creux
  ("incroyable", "fou", "fascinant"), zéro formule de youtubeur ("dans cette vidéo", "sans plus attendre").
- UNIQUEMENT les faits vérifiés fournis. Pas de chiffre, de date, de nom ou de détail qui n'y figure pas.
  Si un point est débattu, dis-le ("selon les témoins", "on pense que"). Jamais d'hypothèse présentée comme un fait.
- Citations : seulement celles de la liste "citations vérifiées", mot pour mot, avec qui l'a dite.
  Jamais de citation inventée, jamais de dialogue imaginé.
- Respect des personnes réelles et des victimes : pas de gore, pas de sensationnalisme sur la souffrance.
- Pas de conseil médical, financier ou juridique.
- Fin : jamais "abonne-toi" ; une question ou une image forte.
HISTOIRE ENTIÈRE ET CLAIRE (obligatoire, même pour la version la plus courte) :
- L'histoire est racontée EN ENTIER : début, milieu ET dénouement. Le dernier quart dit comment ça s'est
  TERMINÉ (le résultat concret, ce qu'il est advenu du héros, ce que ça a changé), puis une phrase d'épilogue.
  Ne jamais s'arrêter sur une étape intermédiaire (« … et les Allemands déplacent leurs troupes » sans dire ce
  que ça a donné = histoire coupée = refusée). Pour tenir la durée, on raccourcit le milieu, jamais la fin.
- Explique comme à quelqu'un qui ne connaît RIEN au sujet : avant le « comment », dis le « pourquoi » (l'enjeu,
  en une phrase simple). Chaque nom d'organisation, opération ou terme technique est expliqué en trois mots la
  première fois (« l'Abwehr, les services secrets allemands ») ou remplacé par sa définition.
- Une étape logique par phrase, dans l'ordre : le spectateur ne doit jamais se demander « attends, pourquoi ? ».
- Citation en langue étrangère : traduite en français (« Churchill l'écrit lui-même : n'importe qui verrait que
  c'est la Sicile »).
- Années en chiffres (1943) ; les autres nombres courts en lettres."""

VISUAL_GUIDE = """STORYBOARD = la mise en scène d'un DOCUMENTAIRE ILLUSTRÉ. Pendant la plus grande partie de la vidéo,
l'écran montre EN PLEIN ÉCRAN une image qui illustre EXACTEMENT ce que dit la phrase (on entend « un pêcheur trouve
le corps » -> on voit la plage, la barque, le pêcheur). Les images s'enchaînent en fondus et mouvements doux.
Le BUREAU (plateau 3D : cartes, documents, fils rouges) n'apparaît QUE quand il sert à quelque chose : situer un
lieu ou un trajet sur la carte, montrer un document ou une citation clé, un chiffre marquant, ou RELIER des pièces.
- La narration est découpée en "scenes" : 1 scène = 1 plan = 1 phrase courte (6 à 14 mots, 2 à 3,5 secondes).
  Une phrase longue = 2 scènes. Chaque scène a SON visuel, choisi pour ce qu'elle dit. Jamais le même visuel deux
  scènes de suite (un visuel peut revenir plus tard comme rappel).
- Types de visuels :
  * "archive" (PRIORITÉ ABSOLUE, tout ce qui est réel) : une vraie photo de la « BANQUE D'ARCHIVES » donnée plus haut,
    désignée par son identifiant : "archive":"a3". Lis les descriptions : prends celle qui montre ce que dit la
    phrase (la personne dont on parle, le lieu, l'objet, le document d'époque). Utilise le plus d'archives
    pertinentes possible. Si rien ne convient dans la banque : "recherche" = 2 à 5 mots-clés anglais pour
    Wikimedia Commons (nom propre + objet + année). "montre" = ce que l'image doit montrer (français).
  * "illustration" : image générée quand aucune archive ne montre le moment (une scène d'action, un lieu
    disparu, un objet). "prompt" en anglais, TRÈS concret et simple (sujet + action + lieu + époque + lumière),
    plan cinématographique d'époque, personnages de dos, de loin ou en silhouette, jamais de visage en gros plan,
    jamais de texte ni d'écriture. Ex. "a fisherman pulling a body in a life jacket onto a beach at dawn, Spain
    1943, wide shot, misty". "montre" = ce qu'elle montre (français). {max_illu} maximum.
  * "carte" (bureau) : "lieu", "lat", "lon" (coordonnées réelles), "vers" {"lieu","lat","lon"} pour un trajet.
    Dès qu'un lieu ou un déplacement compte : on comprend où on est.
  * "document" (bureau) : feuille dactylographiée. "entete", "titre" (2 à 4 mots), "texte" (1 phrase factuelle ou
    une citation vérifiée), "date" (tampon, facultatif). Pour un écrit qui compte dans l'histoire.
  * "chiffre" (bureau) : "valeur", "legende". Seulement pour un nombre marquant.
  * "tableau" (bureau) : RELIER LES PREUVES. "pieces" = 2 à 4 identifiants de visuels archive/illustration déjà
    montrés, posés sur le bureau et reliés par un fil rouge ; "titre" court. Pour le moment où l'on comprend le
    lien entre les éléments (le plan, la ruse, la solution d'une enquête).
- Proportions : au moins 70 % des scènes en plein écran (archive / illustration). Bureau : 30 % maximum, jamais
  plus de 2 scènes de bureau à la suite, et chaque passage au bureau doit être justifié par la phrase.
- 12 à 20 visuels au total, partagés par les 3 versions.
- "incrustation" (facultatif, 1 scène sur 3 max) : lieu et/ou date en majuscules, style documentaire,
  ex. "NEW YORK · 1912". Seulement s'ils sont dans les faits vérifiés.
- "temoignage": true quand la scène cite une parole réelle (citation vérifiée) : l'écran affichera
  "TÉMOIGNAGE RECONSTITUÉ · voix de synthèse".
- La 1re scène montre l'image la plus frappante (elle porte l'accroche) ; la dernière, une image qui résonne."""

HOOK_GUIDE = """ACCROCHE = 80 % du résultat d'un short. Avant d'écrire chaque version, imagine 3 premières phrases
différentes (une contradiction, un moment figé au pire instant, une question impossible), garde la plus forte et
mets les 3 dans "accroches_testees" (la retenue en premier).
- 1re phrase (scène 1) : 6 à 12 mots, compréhensible sans contexte, tension immédiate, VRAIE.
  Bon : « Cet homme a voyagé soixante ans après sa mort. » Mauvais : « En 1911, dans l'Oklahoma, un homme… »
- Accroche écran ("accroche_ecran", affichée en énorme 2 s) : 2 à 5 mots qui créent une TENSION (affirmation choc,
  contradiction, mystère), complémentaire de la 1re phrase (pas la même chose répétée). Jamais un titre descriptif.
  Bon : "Personne n'est revenu", "Il avait tout prévu", "Le bateau était vide". Mauvais : "L'histoire du Titanic".
  Il s'affiche comme un carton-titre de série (serif élégant) : en histoire, horreur et enquête, préfère un titre
  d'épisode mystérieux ; en fun facts, l'affirmation choc."""

META_GUIDE = """Textes de publication (le titre et la légende décident du clic et de la recherche) :
- youtube "titre" : ≤ 60 caractères, curiosité + mot-clé que les gens tapent (nom propre, lieu, objet), vrai.
  Pas de MAJUSCULES partout, pas d'emoji, pas de « (incroyable) ».
- tiktok "description" : 1re ligne = phrase-mystère avec le mot-clé principal (TikTok est un moteur de recherche),
  puis une question qui appelle un avis en commentaire.
- instagram "description" : 1re ligne qui donne envie d'ouvrir, 2 à 3 lignes qui prolongent l'histoire,
  puis une invitation naturelle à sauvegarder ou envoyer à quelqu'un.
- hashtags : 3 à 5 précis (sujet, lieu, époque, thème), jamais #fyp #viral #pourtoi."""


def recipe_guide() -> str:
    """Recette tirée des vidéos gagnantes du compte (stats.study_winners) : appliquée sans la recopier."""
    from .stats import recipe
    r = recipe()
    if not r:
        return ""
    mesures = [f"- MESURÉ (prime sur tout le reste) : {x}" for x in (r.get("faits") or [])[:6]]
    parts = mesures + [f"- {x}" for x in (r.get("ce_qui_marche") or [])[:8]] + [
             f"- Accroche : {r.get('accroche')}" if r.get("accroche") else "",
             f"- Rythme : {r.get('rythme')}" if r.get("rythme") else "",
             f"- À éviter : {', '.join(r.get('a_eviter') or [])}" if r.get("a_eviter") else ""]
    body = "\n".join(p for p in parts if p)
    return f"CE QUI MARCHE SUR NOS COMPTES (étude des vidéos gagnantes, à appliquer sans recopier) :\n{body}" if body else ""


def plan_concepts(keyword: str, trends: dict, learnings: dict, run) -> list[dict]:
    theme = THEMES.get(keyword, {"angle": keyword.lower()})
    prompt = f"""Tu es le rédacteur en chef d'une chaîne francophone de mini-documentaires verticaux
(niche : {CFG['identite']['niche']}). Thème demandé : {keyword} — {theme['angle']}.

Signaux de tendance réels du jour (peuvent inspirer un angle, à ignorer s'ils ne collent pas au thème ;
jamais d'actualité politique, de drame récent ou de personne privée) :
{json.dumps(trends, ensure_ascii=False)[:3000]}

Ce qui marche (et ce qui a échoué) sur NOS comptes, mesuré sur les vues et l'engagement — inspire-toi des
mécanismes (type d'accroche, angle), ne recopie jamais :
{json.dumps(learnings, ensure_ascii=False)[:1200]}

Sujets déjà publiés (à NE PAS refaire) : {json.dumps(recent_titles(), ensure_ascii=False)}
{f"SUJET IMPOSÉ (idée tirée des vidéos gagnantes) : {run.d['idee']['sujet']} — {run.d['idee'].get('pourquoi', '')}. Le 1er concept doit être celui-ci s'il est vérifiable." if run and run.d.get('idee') else ""}

Propose 6 HISTOIRES VRAIES, documentées par un article Wikipédia détaillé (personnages, lieu, date, événements),
avec un retournement réel. Peu connues du grand public francophone, mais vérifiables. Pas de légende urbaine
présentée comme vraie, pas d'affaire criminelle non résolue où un innocent pourrait être accusé, pas de
personne vivante non publique.
"recherche_wikipedia" = 1 à 2 intitulés probables d'articles (fr ou en), ex. "Mary Celeste".
Test décisif : écris la 1re phrase de la vidéo (6 à 12 mots, vraie, compréhensible sans contexte). Si elle ne donne
pas immédiatement envie de connaître la suite, l'histoire ne vaut pas un short : note-la bas.
Réponds en JSON : {{"concepts":[{{"titre":"...","histoire":"résumé en 2 phrases","recherche_wikipedia":["..."],
"premiere_phrase":"...","pourquoi_ca_accroche":"...","potentiel_viral":0-10,"certitude_fait":0-10}}]}}"""
    data = ask(prompt, run=run)
    used = used_topics()
    cs = [c for c in data.get("concepts", []) if fingerprint(c["titre"]) not in used]
    cs.sort(key=lambda c: -(c.get("potentiel_viral", 0) * 0.6 + c.get("certitude_fait", 0) * 0.4))
    return cs


def fact_check(concept: dict, run) -> dict:
    """Lit les articles Wikipédia du sujet et n'en garde que les faits qui y sont écrits."""
    queries = [q for q in (concept.get("recherche_wikipedia") or []) if q] + [concept["titre"]]
    arts = sources.gather(queries[:3], max_articles=3)
    if not arts:
        log.info("Aucun article Wikipédia trouvé pour %s", concept["titre"])
        return {"verdict": "incertain", "faits_verifies": [], "sources": [], "raison": "aucune source trouvée"}
    docs = "\n\n".join(f"[A{i + 1}] {a['titre']} ({a['url']})\n{a['texte']}" for i, a in enumerate(arts))
    prompt = f"""Voici des articles Wikipédia (seules sources autorisées). Sujet visé : {concept['titre']}
({concept.get('histoire', '')}).

{docs}

Ta mission : extraire l'histoire vraie TELLE QU'ELLE EST ÉCRITE dans ces articles.
- verdict : "vrai" si le cœur de l'histoire visée est clairement raconté par les articles ; "partiellement_vrai"
  si une partie seulement est confirmée (alors l'histoire se limitera à cette partie) ; "faux" si les articles
  contredisent le sujet ; "incertain" s'ils n'en parlent pas assez.
- faits_verifies : 8 à 14 faits concrets, dans l'ordre chronologique, formulés prudemment, chacun présent
  dans un article (dates, lieux, noms, chiffres, actions, retournement). Indique la source (A1, A2…).
- citations : paroles réelles rapportées MOT POUR MOT dans les articles, avec leur auteur (traduites en
  français si besoin). [] s'il n'y en a pas. N'invente rien.
- nuances : ce qui est débattu, incertain ou légendaire, à ne surtout pas affirmer.
- archives : 3 à 6 recherches Wikimedia Commons (anglais) pour trouver de vraies images du sujet.
- anecdotes : 2 à 4 détails surprenants, drôles ou étranges, liés à l'histoire mais à côté de l'intrigue
  (« fun facts »), écrits dans les articles. [] s'il n'y en a pas.
- personnages : les 1 à 3 personnes clés, chacune avec une étiquette courte et vraie (« braqueur raté »).
JSON : {{"verdict":"…","titre_histoire":"…","faits_verifies":[{{"fait":"…","source":"A1"}}],
"anecdotes":[{{"fait":"…","source":"A1"}}],"personnages":[{{"nom":"…","etiquette":"…"}}],
"citations":[{{"texte":"…","auteur":"…","source":"A1"}}],"nuances":"…","archives":["…"]}}"""
    data = ask(prompt, run=run, temperature=0.1, leger=True)
    facts = data.get("faits_verifies") or []
    data["faits_verifies"] = [f"{f['fait']} [{f.get('source', '')}]" if isinstance(f, dict) else str(f) for f in facts]
    anec = [f"{a['fait']} [{a.get('source', '')}]" if isinstance(a, dict) else str(a) for a in data.get("anecdotes") or []]
    data["anecdotes"] = anec
    data["faits_verifies"] += [f"(anecdote) {a}" for a in anec]     # le juge les accepte comme sourcées
    data["sources"] = [{"titre": a["titre"], "url": a["url"]} for a in arts]
    data["articles_images"] = [a["image"] for a in arts if a.get("image")]
    data.setdefault("citations", [])
    return data


def write_scripts(concept: dict, facts: dict, run, critique: str | None = None, pool: list | None = None) -> dict:
    p = CFG["plateformes"]
    max_vis = CFG.get("images", {}).get("max_par_sujet", 20)
    max_illu = CFG.get("images", {}).get("max_illustrations", 8)
    vguide = VISUAL_GUIDE.replace("{max_illu}", str(max_illu))
    banque = sources.pool_for_prompt(pool or []) or "(vide : utilise \"recherche\" et des illustrations)"

    def words(rng):
        return f"{int(rng[0] * WPS)}-{int(rng[1] * WPS)} mots"
    fix = f"\nCorrige impérativement ces défauts relevés par le contrôle qualité :\n{critique}\n" if critique else ""
    src = facts.get("sources") or []
    prompt = f"""Écris 3 versions DIFFÉRENTES d'un mini-documentaire vertical sur : {facts.get('titre_histoire') or concept['titre']}.
Faits vérifiés (seule matière autorisée, [Ax] = source) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
Citations vérifiées (les seules autorisées) : {json.dumps(facts.get('citations', []), ensure_ascii=False)}
Personnages (étiquettes vraies) : {json.dumps(facts.get('personnages', []), ensure_ascii=False)}
Fun facts vérifiés à placer (1 ou 2 par version) : {json.dumps(facts.get('anecdotes', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}
BANQUE D'ARCHIVES (vraies photos libres, trouvées dans les articles du sujet ; à utiliser en priorité) :
{banque}
Source principale : {src[0]['titre'] if src else 'Wikipédia'}
Piste d'accroche du rédacteur en chef (à battre, pas à recopier ; à jeter si elle contredit les faits) : {concept.get('premiere_phrase', '')}
{STYLE_GUIDE}
{direction.writing_guide(run.d.get("keyword") if run else None)}
{recipe_guide()}
{vguide}
{HOOK_GUIDE}
{META_GUIDE}
{fix}
- youtube : récit le plus complet et construit, qui donne envie d'aller jusqu'au bout ; {words(p['youtube']['duree_cible_s'])}.
  La dernière phrase peut faire écho à la première pour qu'on relance la vidéo sans s'en rendre compte (boucle).
- tiktok : on ouvre sur le moment le plus fort, rythme rapide, ton complice ; {words(p['tiktok']['duree_cible_s'])}.
  Fin sur une question qui divise ou un détail qui fait réagir (les commentaires font la portée sur TikTok).
- instagram : la version la plus courte et la plus élégante, à sauvegarder ; {words(p['instagram']['duree_cible_s'])}.
  Phrases plus posées, une image finale forte : on doit avoir envie de l'envoyer à quelqu'un.
Chaque version a sa propre accroche, sa propre structure et sa propre fin. Pas de remplissage pour atteindre une durée.

JSON attendu ("visuels" : entre 12 et {max_vis}, partagés par les 3 versions) :
{{"visuels":{{"v1":{{"type":"archive","archive":"a3","legende":"Lieu, année","montre":"…"}},
             "v2":{{"type":"archive","recherche":"english keywords","legende":"Lieu, année","montre":"…"}},
             "v3":{{"type":"illustration","prompt":"concrete english prompt: subject, action, place, era, light","montre":"…"}},
             "v4":{{"type":"carte","lieu":"Ville, Pays","lat":0.0,"lon":0.0,"vers":{{"lieu":"…","lat":0.0,"lon":0.0}}}},
             "v5":{{"type":"document","entete":"…","titre":"…","texte":"…","date":"…"}},
             "v6":{{"type":"chiffre","valeur":"…","legende":"…"}},
             "v7":{{"type":"tableau","pieces":["v1","v3"],"titre":"…"}}}},
"youtube":{{"type_accroche":"question|contradiction|chiffre|moment_fige|mystere|defi","accroches_testees":["1re phrase retenue","variante 2","variante 3"],"accroche_ecran":"2 à 5 mots","scenes":[{{"texte":"1re phrase","visuel":"v1","incrustation":"","temoignage":false,"effet":""}}],
  "titre":"≤ 70 caractères, sans clickbait mensonger","description":"2 phrases","hashtags":["#..."]}},
"tiktok":{{…même forme…, "description":"légende courte + question"}},
"instagram":{{…même forme…, "description":"légende soignée + appel à sauvegarder"}}}}"""
    data = ask(prompt, run=run, temperature=0.8)
    return normalize_scripts(data)


def normalize_scripts(data: dict) -> dict:
    """Banque de visuels typée + chaque scène pointe vers un visuel existant + 'narration' (texte complet)."""
    raw = data.get("visuels") or {}
    vis = {}
    for k, v in raw.items():
        if isinstance(v, str):
            v = {"type": "reconstitution", "prompt": v}
        if not isinstance(v, dict):
            continue
        t = v.get("type")
        if t == "carte":
            try:
                v["lat"], v["lon"] = float(v["lat"]), float(v["lon"])
                if isinstance(v.get("vers"), dict):
                    v["vers"] = {"lieu": v["vers"].get("lieu", ""), "lat": float(v["vers"]["lat"]),
                                 "lon": float(v["vers"]["lon"])}
                else:
                    v.pop("vers", None)
            except (KeyError, TypeError, ValueError):
                continue
            vis[k] = v
            continue
        if t == "document" and (v.get("titre") or v.get("texte")):
            vis[k] = v
            continue
        if t == "chiffre" and v.get("valeur"):
            vis[k] = v
            continue
        if t == "tableau":
            if isinstance(v.get("pieces"), list) and len(v["pieces"]) >= 2:
                vis[k] = v
            continue
        if t == "archive" and (v.get("archive") or v.get("recherche")):
            vis[k] = v
            continue
        t = "reconstitution"        # illustration générée (« reconstitution » = ancien nom, même traitement)
        if t == "reconstitution" and not v.get("prompt"):
            if not v.get("montre") and not v.get("recherche"):
                continue
            v["prompt"] = v.get("montre") or v.get("recherche")
        vis[k] = {**v, "type": t}
    for plat in ("youtube", "tiktok", "instagram"):
        sc = data.get(plat)
        if not sc:
            continue
        scenes = [s for s in sc.get("scenes", []) if isinstance(s, dict) and str(s.get("texte", "")).strip()]
        if not scenes and sc.get("narration"):
            scenes = [{"texte": sc["narration"], "visuel": next(iter(vis), None)}]
        for s in scenes:
            s["texte"] = " ".join(str(s["texte"]).split())
            if s.get("visuel") not in vis:
                s["visuel"] = None
            s["incrustation"] = str(s.get("incrustation") or "").upper()[:34]
            s["temoignage"] = bool(s.get("temoignage"))
            s["effet"] = s.get("effet") if s.get("effet") in ("choc", "silence") else ""
        sc["scenes"] = scenes
        sc["narration"] = " ".join(s["texte"] for s in scenes)
    for k, v in vis.items():                       # fil rouge : seulement vers un visuel qui existe
        if v.get("lien") not in vis or v.get("lien") == k:
            v.pop("lien", None)
        if v["type"] == "tableau":                 # pièces du tableau : des images (archive / illustration) existantes
            v["pieces"] = [x for x in v["pieces"] if vis.get(x, {}).get("type") in ("archive", "reconstitution")][:4]
    for k in [k for k, v in vis.items() if v["type"] == "tableau" and len(v["pieces"]) < 2]:
        vis.pop(k)
    for plat in ("youtube", "tiktok", "instagram"):
        for sc_ in (data.get(plat) or {}).get("scenes", []):
            if sc_.get("visuel") not in vis:
                sc_["visuel"] = None
    data["visuels"] = vis
    return data


def judge(scripts: dict, facts: dict, run) -> dict:
    """Note éditoriale + contrôle de fidélité aux sources, par plateforme."""
    light = {p: {k: scripts[p].get(k) for k in ("accroche_ecran", "narration", "titre", "description")}
             for p in ("youtube", "tiktok", "instagram") if scripts.get(p)}
    for p in light:
        light[p]["temoignages"] = [s["texte"] for s in scripts[p]["scenes"] if s.get("temoignage")]
    prompt = f"""Tu es le contrôleur qualité ET le vérificateur de faits d'une chaîne de mini-documentaires.
Faits vérifiés (seule vérité admise) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
Citations vérifiées : {json.dumps(facts.get('citations', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}

Scripts : {json.dumps(light, ensure_ascii=False)}

Évalue chaque version SANS indulgence (18/20 doit être rare) :
- accroche (0-20) : la 1re phrase seule donne-t-elle envie de rester ? Tension réelle, compréhensible sans
  contexte, vraie. Commencer par une date ou un lieu = 10 max. Formule creuse = 8 max.
- scenario (0-20) : vraie histoire (héros présenté, enjeu, montée par causes et conséquences, retournement,
  chute), boucle ouverte tenue jusqu'au bout, une relance toutes les 6-8 s, au moins un fun fact bien placé,
  zéro remplissage. CLARTÉ : un spectateur qui ne connaît rien au sujet comprend-il tout du premier coup (qui,
  où, quand, pourquoi) ? Nom utilisé sans être présenté, saut dans le temps non signalé ou histoire difficile
  à résumer = 13 max. Fin plate = 14 max.
- fin_complete (bool) : l'histoire est-elle racontée JUSQU'AU BOUT (on sait comment ça s'est terminé, ce que
  c'est devenu) ? Une version qui s'arrête sur une étape intermédiaire = false = scenario 12 max.
- jargon (liste) : noms d'organisations, d'opérations ou termes techniques utilisés sans être expliqués.
- originalite (0-5) : vraie adaptation à la plateforme.
- affirmations_non_sourcees : liste des phrases qui affirment quelque chose ABSENT des faits vérifiés
  (chiffre, date, nom, détail, citation). [] si tout est sourcé. Sois strict.
- orthographe_ok (bool), contenu_interdit (bool : dangereux, haineux, gore, manque de respect envers des victimes).
- critique : défauts précis à corriger (dont les phrases non sourcées à supprimer).
JSON : {{"youtube":{{"accroche":0,"scenario":0,"originalite":0,"affirmations_non_sourcees":[],"orthographe_ok":true,
"contenu_interdit":false,"fin_complete":true,"jargon":[],"critique":"..."}},"tiktok":{{...}},"instagram":{{...}}}}"""
    data = ask(prompt, run=run, temperature=0.2, use_cache=False)
    for p, e in data.items():
        if isinstance(e, dict):
            bad = e.get("affirmations_non_sourcees") or []
            e["visuels_coherents"] = True
            if e.get("fin_complete") is False:
                e["scenario"] = min(int(e.get("scenario", 0) or 0), 12)
                e["critique"] = (e.get("critique", "") + " ; HISTOIRE COUPÉE : raconte le dénouement (comment ça "
                                 "s'est terminé, ce que c'est devenu) puis l'épilogue ; raccourcis le milieu.")
            if e.get("jargon"):
                e["scenario"] = max(0, int(e.get("scenario", 0) or 0) - 2)
                e["critique"] = (e.get("critique", "") + " ; À EXPLIQUER en 3 mots ou remplacer : "
                                 + ", ".join(map(str, e["jargon"][:6])))
            if bad:
                e["critique"] = (e.get("critique", "") + " ; À SUPPRIMER (non sourcé) : " + " | ".join(bad))[:1500]
            if scripts.get(p):
                apply_lint(e, [s["texte"] for s in scripts[p]["scenes"]], "short")
    return data


def apply_lint(e: dict, scenes: list[str], kind: str):
    """Relecture sans IA : retire des points au scénario pour les défauts graves et complète la critique."""
    res = scriptlint.lint(scenes, kind)
    e["relecture"] = res
    if res["graves"] or res["conseils"]:
        e["scenario"] = max(0, int(e.get("scenario", 0) or 0) - scriptlint.penalty(res))
        e["critique"] = (e.get("critique", "") + " ; RELECTURE : " + scriptlint.as_critique(res))[:2500]


def review_images(prompts: dict[str, str], paths: dict[str, str], kinds: dict[str, str], scripts: dict, run) -> dict:
    """Contrôle visuel (1 seul appel pour toutes les images) : pertinence + défauts.

    Renvoie {id: {"ok", "pertinence", "defauts", "slop", "prompt_corrige"}}."""
    ids = [v for v in prompts if v in paths]
    if not ids:
        return {}
    usage = {}
    for plat in ("youtube", "tiktok", "instagram"):
        for sc in (scripts.get(plat) or {}).get("scenes", []):
            if sc.get("visuel") in paths:
                usage.setdefault(sc["visuel"], sc["texte"])
    lines = "\n".join(
        f"Image {k + 1} = {v} ({'VRAIE ARCHIVE' if kinds.get(v) == 'archive' else 'ILLUSTRATION GÉNÉRÉE'}) : doit montrer "
        f"« {usage.get(v, '')} » (attendu : {prompts[v]})" for k, v in enumerate(ids))
    prompt = f"""Tu es directeur artistique d'une chaîne de mini-documentaires haut de gamme. Voici {len(ids)} images,
dans l'ordre. Les archives viennent de Wikimedia Commons ; les illustrations sont des images générées, montrées
en plein écran pendant la phrase.
{lines}

Sois impitoyable. Pour chaque image :
- pertinence (0-10) : montre-t-elle vraiment ce que dit la phrase ? Une archive d'un AUTRE sujet (autre bateau,
  autre personne, autre lieu) = 0. Un logo ou un schéma illisible = 2 max. Un document d'époque de l'affaire
  elle-même (pièce d'identité, lettre, journal) EST pertinent s'il correspond à la phrase.
- defauts : pour les illustrations, artefacts IA (mains/visages ratés, objets fondus, pseudo-texte, rendu
  plastique, incohérence) ; pour les archives, image trop abîmée, minuscule ou illisible. "" si aucun.
- slop (bool) : image décorative, générique ou cliché (portrait qui fixe l'objectif, néons, fantasy…).
- prompt_corrige : pour une illustration ratée, un NOUVEAU prompt anglais concret et simple (pas de visage
  en gros plan, pas de texte) ;
  pour une archive hors sujet, de meilleurs mots-clés Commons en anglais.
JSON : {{"v1":{{"pertinence":8,"defauts":"","slop":false,"prompt_corrige":""}}, ...}} (clés = identifiants v…)"""
    data = ask(prompt, run=run, temperature=0.2, images=[paths[v] for v in ids])
    out = {}
    for v in ids:
        r = data.get(v) or {}
        pert = int(r.get("pertinence", 0) or 0)
        out[v] = {"ok": pert >= 7 and not r.get("defauts") and not r.get("slop"), "pertinence": pert,
                  "defauts": r.get("defauts", ""), "slop": bool(r.get("slop")),
                  "prompt_corrige": r.get("prompt_corrige") or prompts[v]}
    return out
