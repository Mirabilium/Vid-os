"""Cerveau éditorial des VIDÉOS LONGUES (YouTube 16:9, 10 à 20 min).

Formats repris des longs formats faceless qui marchent (références du propriétaire, 20/12/2026) :
  - escalade : « Toutes les couches de X expliquées », « N choses de plus en plus Y » (chaque élément dépasse le précédent)
  - rangs    : « Ta vie à chaque rang de X » (du débutant au sommet ; scénario typique, appuyé sur des faits réels)
  - liste    : « Les phénomènes les plus étranges de X »
  - et_si    : « Et si X avait reçu un message de 2026 ? » (hypothèse CLAIREMENT présentée comme telle)
  - histoire : une histoire vraie racontée en chapitres
Règle inchangée : tout ce qui est présenté comme un fait vient des articles Wikipédia lus par le code.
"""
from __future__ import annotations

import json

from . import direction, sources
from .core import CFG, THEMES, fingerprint, log, recent_titles, used_topics
from .llm import ask
from .writer import STYLE_GUIDE as _SG

# même charte d'écriture que les shorts, adaptée au long format (épisode, pas un récit de 40 s)
STYLE_GUIDE = (_SG.replace("C'est un DOCUMENTAIRE court : une histoire vraie racontée comme un thriller, pas une liste "
                           "de faits en vrac.", "C'est un ÉPISODE long : chaque segment est une mini-histoire claire, "
                           "l'ensemble monte en intensité jusqu'au dernier.")
              .replace("- Structure : 1) accroche", "- Structure d'un segment « histoire » : 1) accroche"))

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
    lo, hi = L.get("duree_min", [10, 20])
    prompt = f"""Tu es le rédacteur en chef d'une chaîne YouTube francophone de LONGS formats ({lo} à {hi} minutes, 16:9),
dans l'esprit des chaînes « Lenversdudécode », « LeLabodelaCuriosité », « TraceÉcrite », « WaitWhat » :
curiosité, explication claire, montée en intensité, un épisode qu'on regarde jusqu'au bout.
Thème ou sujet demandé : {keyword} — {theme.get('angle', '')}

{FORMATS}

Signaux de tendance réels (à ignorer s'ils ne collent pas ; jamais d'actualité politique ni de drame récent) :
{json.dumps(trends, ensure_ascii=False)[:2500]}
Sujets déjà faits (à NE PAS refaire) : {json.dumps(recent_titles(), ensure_ascii=False)}

Pour chaque concept, demande-toi : quelqu'un taperait-il ce sujet dans la recherche YouTube ? Le titre donne-t-il
envie de cliquer sans mentir ? Le dernier élément est-il assez fort pour qu'on reste jusqu'au bout ?
Propose 5 concepts d'épisodes. Un épisode de {lo} à {hi} min demande BEAUCOUP de matière : 8 à 15 éléments, chacun
riche en faits. Écarte les sujets trop maigres. Chacun doit pouvoir être documenté par des articles Wikipédia
(fr ou en) : donne pour chaque élément prévu l'intitulé probable de l'article qui le documente.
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
    arts = sources.gather(queries[:16], max_articles=L.get("articles_max", 10), max_chars=11000, per_query=1)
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
  escalade/rangs/liste). Pour chacun 4 à 12 faits concrets et frappants (chiffres, dates, noms, détails) avec [Ax],
  et dans "anecdote" le fun fact le plus surprenant lié à cet élément s'il existe dans les articles ("" sinon).
- citations : paroles réelles rapportées MOT POUR MOT dans les articles (traduites si besoin), avec l'auteur. [] sinon.
- nuances : ce qui est débattu, légendaire ou incertain (à ne jamais affirmer).
- archives : 6 à 12 recherches Wikimedia Commons en anglais pour de vraies images du sujet.
JSON : {{"verdict":"…","titre_episode":"…","elements":[{{"nom":"…","faits":["… [A1]"],"anecdote":"… [A2]"}}],
"citations":[{{"texte":"…","auteur":"…","source":"A1"}}],"nuances":"…","archives":["…"]}}"""
    data = ask(prompt, run=run, temperature=0.1, timeout=240)
    els = [e for e in data.get("elements", []) if isinstance(e, dict) and e.get("faits")]
    data["elements"] = els
    data["faits_verifies"] = [f"{e['nom']} : {f}" for e in els for f in e["faits"]]
    data["faits_verifies"] += [f"{e['nom']} (anecdote) : {e['anecdote']}" for e in els if e.get("anecdote")]
    data["sources"] = [{"titre": a["titre"], "url": a["url"]} for a in arts]
    data["articles_images"] = [a["image"] for a in arts if a.get("image")]
    data.setdefault("citations", [])
    if len(els) < L.get("elements_min", 6):     # trop maigre pour 10 min sans remplissage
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


def _context(concept: dict, facts: dict) -> str:
    return f"""Épisode : « {facts.get('titre_episode') or concept['titre']} » — format {concept.get('format')}
Promesse : {concept.get('promesse', '')}
Matière vérifiée, par élément (seule matière autorisée pour les faits) :
{json.dumps(facts.get('elements', []), ensure_ascii=False)}
Citations vérifiées (les seules autorisées) : {json.dumps(facts.get('citations', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}"""


def plan_episode(concept: dict, facts: dict, run) -> dict:
    """1er temps : le plan (segments, durée de chacun, faits utilisés, transitions) + titre, miniature, tags."""
    lo, hi = L.get("duree_min", [10, 20])
    s_lo, s_hi = L.get("segments", [8, 15])
    prompt = f"""{_context(concept, facts)}

{FORMATS}
Tu prépares le PLAN d'un épisode YouTube de {lo} à {hi} minutes. La durée vient de la matière, jamais du remplissage :
vise le haut de la fourchette si la matière est riche, le bas sinon.
- Segment 0 = intro (sans fiche, 30 à 60 s) : teasing du moment le plus fou, promesse, règle du jeu.
- Puis {s_lo} à {s_hi} segments (un élément / rang / chapitre chacun, 50 à 120 s). Pour escalade/rangs/liste,
  l'intensité MONTE et le dernier est le plus fort. Toutes les 3-4 minutes, une relance (« et là, ça devient
  vraiment bizarre… ») pour tenir la rétention.
- Pour chaque segment : les faits à utiliser (recopiés de la matière), l'idée forte, la transition vers le suivant,
  et "secondes" (durée parlée visée). Un fait n'est utilisé que dans UN segment.
- Vers le milieu de l'épisode, rappelle la promesse (« et le pire reste à venir… ») : c'est là que les gens partent.
- Titre : propose 3 titres (≤ 60 caractères, curiosité + mot-clé que les gens cherchent, vrais, sans MAJUSCULES
  partout ni emoji) dans "titres", le meilleur en premier. "miniature" = 2 à 4 mots qui COMPLÈTENT le titre
  (jamais les mêmes mots) : une émotion, un chiffre, une question.
- "premier_commentaire" : une question au spectateur liée au sujet, qui donne envie de répondre (pas « abonne-toi »).
JSON : {{"titres":["meilleur titre","variante","variante"],"miniature":"2 à 4 mots choc","description":"3 phrases",
"premier_commentaire":"…","tags":["…"],"segments":[{{"label":"","numero":"","titre":"Introduction","secondes":45,"idee":"…","faits":["…"],
"transition":"…"}},{{"label":"NIVEAU","numero":"1","titre":"…","secondes":80,"idee":"…","faits":["…"],"transition":"…"}}]}}
("label" = CHAPITRE, NIVEAU, RANG, N°, COUCHE… selon le format ; "numero" = 1, 2… ou un nom de rang ; vide pour l'intro.)"""
    data = ask(prompt, run=run, temperature=0.7, timeout=240)
    data["segments"] = [sg for sg in data.get("segments", []) if isinstance(sg, dict) and sg.get("titre")]
    titres = [t for t in (data.get("titres") or []) if isinstance(t, str) and t.strip()]
    data["titre"] = (titres[0] if titres else data.get("titre") or concept["titre"]).strip()[:100]
    return data


def write_script(concept: dict, facts: dict, run, critique: str | None = None) -> dict:
    """2e temps : rédaction par blocs de segments (un long texte d'un seul coup sort toujours trop court ou coupé).
    Le plan est en cache : une correction ne refait que la rédaction."""
    wps = L.get("mots_par_s", 2.55)
    plan = plan_episode(concept, facts, run)
    segs = plan["segments"]
    if len(segs) < 4:
        return normalize({"segments": []})
    fix = f"\nCorrige impérativement ces défauts relevés par le contrôle qualité :\n{critique}\n" if critique else ""
    per = max(2, int(L.get("segments_par_appel", 4)))
    blocks = [list(range(i, min(i + per, len(segs)))) for i in range(0, len(segs), per)]
    n_vis = max(4, L.get("max_visuels", 60) // len(blocks))
    n_reco = max(1, L.get("max_reconstitutions", 14) // len(blocks))
    sommaire = [{"n": i, "label": sg.get("label", ""), "numero": sg.get("numero", ""), "titre": sg["titre"]}
                for i, sg in enumerate(segs)]
    out_segs, out_vis, prev_tail = [], {}, ""
    for b, idx in enumerate(blocks):
        todo = [{**segs[i], "n": i, "mots": int(float(segs[i].get("secondes") or 70) * wps)} for i in idx]
        prompt = f"""{_context(concept, facts)}

Sommaire complet de l'épisode : {json.dumps(sommaire, ensure_ascii=False)}
{STYLE_GUIDE}
{direction.writing_guide(run.d.get("keyword") if run else None)}
Tu écris maintenant UNIQUEMENT les segments {idx[0]} à {idx[-1]} (narration voix off en français), selon le plan :
{json.dumps(todo, ensure_ascii=False)}
{f"Fin du segment précédent (enchaîne naturellement, sans répéter) : « {prev_tail} »" if prev_tail else ""}
- Respecte "mots" pour chaque segment (± 15 %) : c'est la durée de l'épisode. Développe avec les faits, des
  comparaisons concrètes, des images mentales, des questions au spectateur. Jamais de répétition ni de remplissage.
- Chaque segment est une mini-histoire : une situation concrète (« imagine : tu es… », un cas réel, une personne),
  ce qui la rend étonnante, puis l'explication claire, puis l'anecdote de l'élément (« petit fun fact : … ») si elle
  existe, puis la transition. Explique comme à un ami curieux de 15 ans : tout terme technique est expliqué en une
  phrase avec une image du quotidien.
- Ton : un ami passionné qui explique, phrases orales, tutoiement, humour léger permis, zéro jargon non expliqué.
- Chaque segment s'ouvre sur une mini-accroche et finit sur sa transition.
{"- Le dernier segment de l'épisode finit sur une chute marquante ou une question, sans « abonne-toi »." if idx[-1] == len(segs) - 1 else ""}
{VISUALS}
Identifiants de visuels de ce bloc : b{b}_1, b{b}_2… ({n_vis} maximum, dont {n_reco} reconstitutions maximum).
{fix}
JSON : {{"visuels":{{"b{b}_1":{{"type":"archive","recherche":"…","legende":"…","montre":"…"}}}},
"segments":[{{"n":{idx[0]},"scenes":[{{"texte":"…","visuel":"b{b}_1","incrustation":"","temoignage":false,"effet":""}}]}}]}}
(un visuel peut avoir "lien": identifiant d'un visuel déjà montré, pour un fil rouge sur le tableau d'enquête)"""
        data = ask(prompt, run=run, temperature=0.8, timeout=300)
        out_vis.update({k: v for k, v in (data.get("visuels") or {}).items() if isinstance(v, dict)})
        got = {int(sg.get("n", -1)): sg for sg in data.get("segments", []) if isinstance(sg, dict)}
        for i in idx:
            sg = got.get(i) or {}
            out_segs.append({"label": segs[i].get("label", ""), "numero": segs[i].get("numero", ""),
                             "titre": segs[i]["titre"], "scenes": sg.get("scenes") or []})
        last = next((sg for sg in reversed(out_segs) if sg["scenes"]), None)
        if last:
            prev_tail = " ".join(str(sc.get("texte", "")) for sc in last["scenes"][-2:])[-300:]
    script = normalize({"titre": plan.get("titre"), "titres": plan.get("titres") or [],
                        "miniature": plan.get("miniature"), "description": plan.get("description"),
                        "premier_commentaire": plan.get("premier_commentaire", ""), "tags": plan.get("tags") or [],
                        "visuels": out_vis, "segments": out_segs})
    if L.get("relecture_ensemble", True) and len(script["segments"]) >= 3:
        script = polish(script, facts, run)
    return script


def polish(script: dict, facts: dict, run) -> dict:
    """Relecture d'ensemble (1 appel) : l'épisode a été écrit par blocs, on le relit d'un bout à l'autre comme un
    monteur : coutures entre blocs, redites, tics, transitions plates, intro et fin. Ne touche qu'aux phrases
    à améliorer, ne change ni l'ordre, ni les visuels, ni les faits."""
    from . import scriptlint
    lines = {f"s{i}.{j}": sc["texte"] for i, sg in enumerate(script["segments"]) for j, sc in enumerate(sg["scenes"])}
    res = scriptlint.lint(list(lines.values()), "long")
    prompt = f"""Tu es le script-doctor d'une chaîne YouTube de longs formats. Voici l'épisode complet, phrase par phrase
(identifiant → texte). Il a été écrit en plusieurs morceaux : relis-le d'une traite, à voix haute dans ta tête.
Faits vérifiés (seule vérité admise, n'ajoute AUCUN fait) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
Défauts déjà repérés automatiquement : {scriptlint.as_critique(res) or "aucun"}

Épisode : {json.dumps(lines, ensure_ascii=False)}

Corrige UNIQUEMENT ce qui le mérite :
- coutures entre morceaux (une transition qui annonce ce qui a déjà été dit, une info répétée, un changement de ton) ;
- redites et mots répétés, tics de début de phrase, phrases trop longues pour l'oral (> 28 mots) ;
- intro : la 1re phrase doit accrocher seule, sans contexte ; fin : chute nette, pas de résumé, pas d'« abonne-toi » ;
- transitions plates (« passons maintenant à… ») → une vraie relance qui donne envie du segment suivant.
Ne change pas le sens, ne supprime pas d'information sourcée, garde le tutoiement, le texte reste à dire à voix haute.
Une phrase modifiée garde son identifiant ; "supprimer" seulement pour une redite pure.
JSON : {{"modifs":{{"s0.0":"nouveau texte"}},"supprimer":["s4.6"],"note":"ce que tu as amélioré, 1 phrase"}}"""
    try:
        data = ask(prompt, run=run, temperature=0.4, timeout=300)
    except Exception as e:                      # la relecture est un bonus : jamais bloquante
        log.warning("Relecture d'ensemble ignorée : %s", e)
        return script
    mods = {k: " ".join(str(v).split()) for k, v in (data.get("modifs") or {}).items() if k in lines and str(v).strip()}
    drop = {k for k in (data.get("supprimer") or []) if k in lines}
    for i, sg in enumerate(script["segments"]):
        keep = []
        for j, sc in enumerate(sg["scenes"]):
            k = f"s{i}.{j}"
            if k in drop and len(sg["scenes"]) - len([x for x in drop if x.startswith(f"s{i}.")]) >= 2:
                continue
            if k in mods:
                sc["texte"] = mods[k]
            keep.append(sc)
        sg["scenes"] = keep
        sg["narration"] = " ".join(sc["texte"] for sc in keep)
    script["narration"] = " ".join(sg["narration"] for sg in script["segments"])
    log.info("Relecture d'ensemble : %d phrases retouchées, %d supprimées — %s", len(mods), len(drop),
             str(data.get("note", ""))[:160])
    return script


def minutes(script: dict) -> float:
    return sum(len(s["narration"].split()) for s in script.get("segments", [])) / L.get("mots_par_s", 2.55) / 60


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
            s["effet"] = s.get("effet") if s.get("effet") in ("choc", "silence") else ""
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
- scenario (0-20) : progression réelle (ça monte), clarté (un débutant comprend tout, termes expliqués, repères),
  segments racontés comme des mini-histoires avec des fun facts, transitions entre segments, relances régulières,
  zéro remplissage ni répétition (c'est un épisode de {minutes(script):.0f} min : la moindre redite se sent), fin satisfaisante.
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
    from .writer import apply_lint
    apply_lint(e, [sc["texte"] for sg in script["segments"] for sc in sg["scenes"]], "long")
    return e


def log_summary(script: dict):
    n = sum(len(s["narration"].split()) for s in script["segments"])
    log.info("Épisode : %d segments, %d mots (~%.1f min), %d visuels", len(script["segments"]), n,
             n / L.get("mots_par_s", 2.55) / 60, len(script.get("visuels", {})))
