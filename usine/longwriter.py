"""Cerveau éditorial des VIDÉOS LONGUES (YouTube 16:9, ~10 min).

Formats repris des longs formats faceless qui marchent (références de Phileas, 20/12/2026) :
  - escalade : « Toutes les couches de X expliquées », « N choses de plus en plus Y » (chaque élément dépasse le précédent)
  - rangs    : « Ta vie à chaque rang de X » (du débutant au sommet ; scénario typique, appuyé sur des faits réels)
  - liste    : « Les phénomènes les plus étranges de X »
  - et_si    : « Et si X avait reçu un message de 2026 ? » (hypothèse CLAIREMENT présentée comme telle)
  - histoire : une histoire vraie racontée en chapitres
Règle inchangée : tout ce qui est présenté comme un fait vient des articles Wikipédia lus par le code.
"""
from __future__ import annotations

import json

from . import sources
from .core import CFG, THEMES, fingerprint, log, recent_titles, used_topics
from .llm import ask
from .writer import STYLE_GUIDE

L = CFG.get("longue", {})

FORMATS = """Formats possibles (choisis celui qui sert le mieux le sujet) :
- "escalade" : une liste ordonnée où chaque élément va plus loin que le précédent (plus profond, plus grand, plus
  rare, plus extrême). Titres types : « Toutes les couches de … expliquées », « N … de plus en plus … ».
  Le spectateur reste pour voir le niveau suivant : c'est le moteur de la rétention.
- "rangs" : « Ta vie à chaque rang de … » : du plus bas au plus haut niveau d'un domaine réel (jeu vidéo, sport,
  métier…). Chaque rang = ce qu'on vit vraiment à ce niveau (chiffres, habitudes, revenus, anecdotes réelles).
  C'est un portrait-type assumé (« à ce niveau, tu… »), jamais une fausse histoire présentée comme vraie.
- "liste" : « Les N … les plus étranges / incroyables », du plus surprenant au plus fou.
- "et_si" : une expérience de pensée (« Et si … ? »). Le cadre hypothétique est dit dès l'intro et rappelé ;
  les conséquences s'appuient sur des faits réels ; aucune parole inventée prêtée à une personne réelle.
- "histoire" : une histoire vraie racontée en chapitres (contexte, montée, retournement, épilogue)."""


def plan_concepts(keyword: str, trends: dict, run) -> list[dict]:
    theme = THEMES.get(keyword, {"angle": keyword.lower()})
    prompt = f"""Tu es le rédacteur en chef d'une chaîne YouTube francophone de LONGS formats (9 à 14 minutes, 16:9),
dans l'esprit des chaînes « Lenversdudécode », « LeLabodelaCuriosité », « TraceÉcrite », « WaitWhat » :
curiosité, explication claire, montée en intensité, un épisode qu'on regarde jusqu'au bout.
Thème ou sujet demandé : {keyword} — {theme.get('angle', '')}

{FORMATS}

Signaux de tendance réels (à ignorer s'ils ne collent pas ; jamais d'actualité politique ni de drame récent) :
{json.dumps(trends, ensure_ascii=False)[:2500]}
Sujets déjà faits (à NE PAS refaire) : {json.dumps(recent_titles(), ensure_ascii=False)}

Propose 5 concepts d'épisodes. Chacun doit pouvoir être documenté par des articles Wikipédia (fr ou en) : donne
pour chaque élément prévu l'intitulé probable de l'article qui le documente.
JSON : {{"concepts":[{{"titre":"titre YouTube accrocheur et honnête (≤ 70 car.)","format":"escalade|rangs|liste|et_si|histoire",
"promesse":"ce que le spectateur saura à la fin, 1 phrase","elements":["élément 1","élément 2","…"],
"recherche_wikipedia":["article 1","article 2","…"],"potentiel":0-10,"documentable":0-10}}]}}"""
    data = ask(prompt, run=run, temperature=0.9)
    used = used_topics()
    cs = [c for c in data.get("concepts", []) if fingerprint(c.get("titre", "")) not in used]
    cs.sort(key=lambda c: -(c.get("potentiel", 0) * 0.55 + c.get("documentable", 0) * 0.45))
    return cs


def fact_check(concept: dict, run) -> dict:
    """Lit jusqu'à N articles (un par élément si possible) et n'en garde que les faits écrits."""
    queries = [q for q in (concept.get("recherche_wikipedia") or []) if q] + [concept["titre"]]
    arts = sources.gather(queries[:10], max_articles=L.get("articles_max", 6), max_chars=11000, per_query=1)
    if not arts:
        return {"verdict": "incertain", "faits_verifies": [], "sources": [], "raison": "aucune source trouvée"}
    docs = "\n\n".join(f"[A{i + 1}] {a['titre']} ({a['url']})\n{a['texte']}" for i, a in enumerate(arts))
    prompt = f"""Articles Wikipédia (seules sources autorisées) pour un épisode long : « {concept['titre']} »
(format {concept.get('format')}, éléments prévus : {json.dumps(concept.get('elements', []), ensure_ascii=False)}).

{docs}

Extrais la matière de l'épisode TELLE QU'ELLE EST ÉCRITE dans ces articles.
- verdict : "vrai" si l'épisode peut être raconté avec ces faits ; "partiellement_vrai" si une partie des éléments
  seulement est documentée (on se limitera à eux) ; "incertain" si trop peu.
- elements : les éléments RETENUS (documentés), dans l'ordre de l'épisode (du moins au plus intense pour
  escalade/rangs/liste). Pour chacun 3 à 8 faits concrets et frappants (chiffres, dates, noms, détails) avec [Ax].
- citations : paroles réelles rapportées MOT POUR MOT dans les articles (traduites si besoin), avec l'auteur. [] sinon.
- nuances : ce qui est débattu, légendaire ou incertain (à ne jamais affirmer).
- archives : 6 à 12 recherches Wikimedia Commons en anglais pour de vraies images du sujet.
JSON : {{"verdict":"…","titre_episode":"…","elements":[{{"nom":"…","faits":["… [A1]"]}}],
"citations":[{{"texte":"…","auteur":"…","source":"A1"}}],"nuances":"…","archives":["…"]}}"""
    data = ask(prompt, run=run, temperature=0.1, timeout=240)
    els = [e for e in data.get("elements", []) if isinstance(e, dict) and e.get("faits")]
    data["elements"] = els
    data["faits_verifies"] = [f"{e['nom']} : {f}" for e in els for f in e["faits"]]
    data["sources"] = [{"titre": a["titre"], "url": a["url"]} for a in arts]
    data["articles_images"] = [a["image"] for a in arts if a.get("image")]
    data.setdefault("citations", [])
    if len(els) < 3:
        data["verdict"] = "incertain"
    return data


VISUALS = """MISE EN SCÈNE : plateau 3D (bureau en bois, lampe chaude) filmé en 16:9, la caméra glisse d'un objet à l'autre.
Chaque segment a SON plateau : il s'ouvre sur sa fiche (« NIVEAU 3 », « RANG DIAMANT », « N°7 », « CHAPITRE II »),
puis la caméra passe d'un élément à l'autre au fil des phrases.
Banque "visuels" partagée par tout l'épisode (types) :
  * "archive" : vraie photo Wikimedia Commons. "recherche" = 2 à 5 mots-clés anglais précis, "legende" = 2 à 4 mots.
    PRIORITAIRE pour tout ce qui est réel (personnes, lieux, objets, machines, captures historiques).
  * "document" : feuille dactylographiée : "entete", "titre" (2 à 4 mots), "texte" (1 phrase factuelle), "date".
  * "carte" : "lieu","lat","lon" (+ "vers" {{lieu,lat,lon}} pour un trajet) — coordonnées réelles.
  * "chiffre" : fiche avec un nombre qui défile : "valeur" (ex. "10^100", "86 milliards"), "legende".
  * "reconstitution" : image 3D générée, pour ce qui n'a pas de photo (concept, scène, objet imaginé) :
    "prompt" anglais très concret, style maquette/diorama 3D, pas de visage réaliste, pas de texte.
Chaque scène = 1 à 2 phrases (8 à 28 mots) et pointe vers UN visuel. Deux scènes de suite ne montrent pas le même
visuel. Un visuel peut revenir dans un autre segment. Varie les types, au moins une archive par segment si possible."""


def write_script(concept: dict, facts: dict, run, critique: str | None = None) -> dict:
    lo, hi = L.get("duree_min", [9, 14])
    wps = L.get("mots_par_s", 2.55)
    s_lo, s_hi = L.get("segments", [7, 12])
    fix = f"\nCorrige impérativement ces défauts relevés par le contrôle qualité :\n{critique}\n" if critique else ""
    prompt = f"""Écris l'épisode YouTube complet (narration voix off en français) : « {facts.get('titre_episode') or concept['titre']} »
Format : {concept.get('format')} — promesse : {concept.get('promesse', '')}
Matière vérifiée, par élément (seule matière autorisée pour les faits) :
{json.dumps(facts.get('elements', []), ensure_ascii=False)}
Citations vérifiées (les seules autorisées) : {json.dumps(facts.get('citations', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}
Pistes d'archives : {json.dumps(facts.get('archives', []), ensure_ascii=False)}

{FORMATS}
{STYLE_GUIDE}
Spécifique au long format :
- Intro (segment 0, sans fiche, 20 à 45 s) : on ouvre sur le moment ou l'élément le plus fou de l'épisode (teasing),
  on pose la promesse et la règle du jeu (« on va descendre couche par couche… »), sans « abonne-toi ».
- {s_lo} à {s_hi} segments ensuite ; chacun = un élément / rang / chapitre, 45 à 110 s, avec sa mini-accroche,
  ses faits les plus frappants, une image mentale, et une phrase de transition qui donne envie du suivant.
  Pour escalade/rangs/liste : l'intensité MONTE à chaque segment, le dernier est le plus fort.
- Fin (dernier segment) : chute marquante ou question au spectateur ; pas de remplissage.
- Ton : un ami passionné qui explique, phrases orales, tutoiement, humour léger permis, zéro jargon non expliqué.
- Longueur totale : {int(lo * 60 * wps)} à {int(hi * 60 * wps)} mots. Pas un mot de remplissage : si la matière
  manque, fais plus court.
{VISUALS}
{fix}
JSON attendu ("visuels" : 20 à {L.get('max_visuels', 40)}, dont {L.get('max_reconstitutions', 10)} reconstitutions maximum) :
{{"titre":"titre YouTube ≤ 70 car., accrocheur et vrai","miniature":"2 à 4 mots choc pour la miniature",
"description":"3 phrases","tags":["…"],
"visuels":{{"v1":{{"type":"archive","recherche":"…","legende":"…","montre":"…"}}, "v2":{{"type":"chiffre","valeur":"…","legende":"…"}}}},
"segments":[{{"label":"","numero":"","titre":"Introduction","scenes":[{{"texte":"…","visuel":"v1","incrustation":"","temoignage":false}}]}},
            {{"label":"NIVEAU","numero":"1","titre":"Le web de surface","scenes":[…]}}]}}
("label" = CHAPITRE, NIVEAU, RANG, N°, COUCHE… selon le format ; "numero" = 1, 2… ou un nom de rang ; vide pour l'intro.)"""
    data = ask(prompt, run=run, temperature=0.8, timeout=300)
    return normalize(data)


def normalize(data: dict) -> dict:
    from .writer import normalize_scripts
    segs = [s for s in data.get("segments", []) if isinstance(s, dict) and s.get("scenes")]
    # même nettoyage des visuels que les shorts (types, coordonnées, champs manquants)
    vis = normalize_scripts({"visuels": data.get("visuels") or {}})["visuels"]
    out = []
    for i, sg in enumerate(segs):
        scenes = [s for s in sg["scenes"] if isinstance(s, dict) and str(s.get("texte", "")).strip()]
        for s in scenes:
            s["texte"] = " ".join(str(s["texte"]).split())
            s["visuel"] = s.get("visuel") if s.get("visuel") in vis else None
            s["incrustation"] = str(s.get("incrustation") or "").upper()[:34]
            s["temoignage"] = bool(s.get("temoignage"))
        if not scenes:
            continue
        out.append({"label": str(sg.get("label") or "").upper()[:20], "numero": str(sg.get("numero") or "")[:14],
                    "titre": str(sg.get("titre") or "")[:60], "scenes": scenes,
                    "narration": " ".join(s["texte"] for s in scenes)})
    if out and not out[0]["label"] and len(out) > 1:
        out[0]["intro"] = True
    data["visuels"], data["segments"] = vis, out
    data["narration"] = " ".join(sg["narration"] for sg in out)
    return data


def judge(script: dict, facts: dict, run) -> dict:
    light = {"titre": script.get("titre"),
             "segments": [{"titre": s["titre"], "narration": s["narration"]} for s in script["segments"]]}
    prompt = f"""Tu es le contrôleur qualité ET le vérificateur de faits d'une chaîne YouTube de longs formats.
Faits vérifiés (seule vérité admise) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
Citations vérifiées : {json.dumps(facts.get('citations', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}
Épisode : {json.dumps(light, ensure_ascii=False)}

Évalue SANS indulgence (18/20 doit être rare) :
- accroche (0-20) : les 30 premières secondes donnent-elles une raison forte de rester ?
- scenario (0-20) : progression réelle (ça monte), clarté, transitions, zéro remplissage, fin satisfaisante.
- originalite (0-5).
- affirmations_non_sourcees : phrases présentées comme des faits mais ABSENTES des faits vérifiés (hors cadre
  hypothétique clairement annoncé). [] si tout est sourcé. Sois strict.
- orthographe_ok (bool), contenu_interdit (bool).
- critique : défauts précis à corriger.
JSON : {{"accroche":0,"scenario":0,"originalite":0,"affirmations_non_sourcees":[],"orthographe_ok":true,
"contenu_interdit":false,"critique":"…"}}"""
    e = ask(prompt, run=run, temperature=0.2, use_cache=False, timeout=240)
    bad = e.get("affirmations_non_sourcees") or []
    if bad:
        e["critique"] = (e.get("critique", "") + " ; À SUPPRIMER (non sourcé) : " + " | ".join(bad))[:2500]
    e["visuels_coherents"] = True
    return e


def log_summary(script: dict):
    n = sum(len(s["narration"].split()) for s in script["segments"])
    log.info("Épisode : %d segments, %d mots (~%.1f min), %d visuels", len(script["segments"]), n,
             n / L.get("mots_par_s", 2.55) / 60, len(script.get("visuels", {})))
