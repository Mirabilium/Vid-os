"""Le cerveau éditorial : concepts -> vérification des faits -> 3 scripts adaptés -> auto-évaluation."""
from __future__ import annotations

import json

from .core import CFG, THEMES, fingerprint, recent_titles, used_topics
from .llm import ask

WPS = 2.75  # mots prononcés par seconde (voix FR edge-tts légèrement accélérée)

STYLE_GUIDE = """Règles d'écriture (obligatoires) :
- Français oral, phrases courtes, tutoiement, zéro remplissage, aucune intro du type "Saviez-vous que".
- La 1re phrase doit créer une question dans la tête du spectateur en moins de 2 secondes.
- Uniquement des faits vérifiés fournis ci-dessous ; si un détail n'est pas sûr, ne le dis pas.
- Pas de conseil médical, financier ou juridique ; pas de contenu choquant ou gore.
- Chiffres écrits en toutes lettres quand c'est court (la voix les lit mieux).
- Fin : un retournement ou une question qui donne envie de commenter, jamais "abonne-toi" en boucle."""


def plan_concepts(keyword: str, trends: dict, learnings: dict, run) -> list[dict]:
    theme = THEMES.get(keyword, {"angle": keyword.lower()})
    prompt = f"""Tu es le rédacteur en chef d'une chaîne francophone de vidéos verticales courtes
(niche : {CFG['identite']['niche']}). Thème demandé : {keyword} — {theme['angle']}.

Signaux de tendance réels du jour (peuvent inspirer un angle, à ignorer s'ils ne collent pas au thème ;
jamais d'actualité politique, de drame ou de personne privée) :
{json.dumps(trends, ensure_ascii=False)[:3500]}

Ce qui marche le mieux sur NOS comptes (à exploiter si pertinent) :
{json.dumps(learnings, ensure_ascii=False)[:1500]}

Sujets déjà publiés (à NE PAS refaire) : {json.dumps(recent_titles(), ensure_ascii=False)}

Propose 6 concepts de vidéo, chacun bâti sur UN fait vrai, vérifiable et réellement surprenant.
Réponds en JSON : {{"concepts":[{{"titre":"...","fait_central":"...","pourquoi_ca_accroche":"...",
"potentiel_viral":0-10,"certitude_fait":0-10}}]}}"""
    data = ask(prompt, run=run)
    used = used_topics()
    cs = [c for c in data.get("concepts", []) if fingerprint(c["titre"]) not in used]
    cs.sort(key=lambda c: -(c.get("potentiel_viral", 0) * 0.6 + c.get("certitude_fait", 0) * 0.4))
    return cs


def fact_check(concept: dict, run) -> dict:
    prompt = f"""Vérifie ce fait destiné à une vidéo grand public :
"{concept['fait_central']}" (sujet : {concept['titre']}).
Sois très exigeant : ne garde que ce qui est largement établi et documenté (encyclopédies, institutions
scientifiques, manuels). Au moindre doute, verdict "incertain". N'invente jamais de chiffre ni de source.
Réponds UNIQUEMENT en JSON :
{{"verdict":"vrai|partiellement_vrai|faux|incertain","faits_verifies":["formulation exacte et prudente", "...4 à 8 faits utiles max"],
"nuances":"ce qu'il ne faut surtout pas affirmer","sources":["nom de source reconnue (ex : NASA, Britannica)"]}}"""
    return ask(prompt, run=run, grounded=True, temperature=0.2)


VISUAL_GUIDE = """Visuels plein écran (c'est ce qui arrête le scroll — ZÉRO image "IA générique") :
- La narration est découpée en "scenes" : 1 phrase courte chacune (5 à 12 mots, 2 à 4 secondes).
- Chaque scène a SA propre image, qui MONTRE LITTÉRALEMENT ce qui est dit à ce moment.
  Deux scènes qui se suivent n'ont jamais la même image.
- Choisis UNE direction artistique pour toute la vidéo ("direction_artistique", en anglais), cohérente et
  réaliste, par exemple : "documentary photography, 35mm film, natural light, shallow depth of field",
  "macro photography, studio lighting, black background", "clean scientific illustration, cross-section,
  muted palette, editorial magazine style", "archival-looking photograph, film grain". Pas de "cinematic 3D".
- Prompts d'image en ANGLAIS, très concrets : sujet précis + action/état + cadrage (extreme close-up,
  macro, overhead shot, cross-section, wide shot…) + lumière. Un seul sujet clair. Décris l'objet réel dont
  on parle (l'œil dans un miroir de salle de bain, la pupille en macro, un pendule de laiton…).
- INTERDIT (c'est ça, le "slop" IA) : portrait générique d'une personne qui fixe la caméra, femme/homme
  "mystérieux", cerveau lumineux, galaxie/particules décoratives, néons sans raison, visages en gros plan
  inventés, mains visibles en détail, scènes fantasy, texte/chiffres/logos dans l'image.
  Une personne seulement si l'action l'exige : de dos, en silhouette, ou partie du corps (sans mains en gros plan).
- Pas de personne réelle ni de marque, rien de gore (anatomie = schéma éducatif ou macro propre).
- La 1re image est la plus frappante (elle porte l'accroche).
- Les 3 versions partagent la même banque d'images (économie) mais pas forcément dans le même ordre."""

HOOK_GUIDE = """Accroche écran ("accroche_ecran", affichée en énorme 2 s) : 2 à 5 mots qui créent une TENSION
ou une promesse (affirmation choc, contradiction, défi) — jamais un titre descriptif ou passif.
Bon : "Ton cerveau te ment", "Tu ne l'as jamais vu", "Ce miroir triche". Mauvais : "L'illusion du miroir"."""


def write_scripts(concept: dict, facts: dict, run, critique: str | None = None) -> dict:
    p = CFG["plateformes"]
    max_vis = CFG.get("images", {}).get("max_par_sujet", 12)
    def words(rng):
        return f"{int(rng[0]*WPS)}-{int(rng[1]*WPS)} mots"
    fix = f"\nCorrige impérativement ces défauts relevés par le contrôle qualité :\n{critique}\n" if critique else ""
    prompt = f"""Écris 3 versions DIFFÉRENTES d'une vidéo verticale sur : {concept['titre']}.
Faits vérifiés (seule matière autorisée) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}
{STYLE_GUIDE}
{VISUAL_GUIDE}
{HOOK_GUIDE}
{fix}
- youtube : narration claire, construite, qui donne envie d'aller jusqu'au bout ; {words(p['youtube']['duree_cible_s'])} au total.
- tiktok : accroche brutale dès le 1er mot, rythme rapide, ton complice, petite tension au milieu ; {words(p['tiktok']['duree_cible_s'])} au total.
- instagram : version la plus courte et la plus "à sauvegarder/partager", formulation élégante ; {words(p['instagram']['duree_cible_s'])} au total.
Chaque version a sa propre accroche, sa propre structure et sa propre fin. Pas de remplissage pour atteindre une durée.

JSON attendu ("visuels" : entre 8 et {max_vis} images, partagées par les 3 versions) :
{{"direction_artistique":"english style line for ALL images","visuels":{{"v1":"english image prompt…","v2":"…"}},
"youtube":{{"accroche_ecran":"2 à 5 mots qui créent une tension","scenes":[{{"texte":"1re phrase","visuel":"v1"}},{{"texte":"…","visuel":"v2"}}],"titre":"titre ≤ 70 caractères, sans clickbait mensonger","description":"2 phrases + source principale","hashtags":["#..."]}},
"tiktok":{{"accroche_ecran":"...","scenes":[...],"titre":"...","description":"légende courte + question","hashtags":["#..."]}},
"instagram":{{"accroche_ecran":"...","scenes":[...],"titre":"...","description":"légende soignée + appel à sauvegarder","hashtags":["#..."]}}}}"""
    data = ask(prompt, run=run, temperature=0.85)
    return normalize_scripts(data)


def normalize_scripts(data: dict) -> dict:
    """Ajoute 'narration' (texte complet) et vérifie que chaque scène pointe vers un visuel existant."""
    vis = data.get("visuels") or {}
    for plat in ("youtube", "tiktok", "instagram"):
        sc = data.get(plat)
        if not sc:
            continue
        scenes = [s for s in sc.get("scenes", []) if str(s.get("texte", "")).strip()]
        if not scenes and sc.get("narration"):
            scenes = [{"texte": sc["narration"], "visuel": next(iter(vis), None)}]
        for s in scenes:
            s["texte"] = " ".join(str(s["texte"]).split())
            if s.get("visuel") not in vis:
                s["visuel"] = None
        sc["scenes"] = scenes
        sc["narration"] = " ".join(s["texte"] for s in scenes)
    data["visuels"] = vis
    return data


def judge(scripts: dict, run) -> dict:
    """Note éditoriale (accroche /20, scénario /20, originalité+adaptation /5) par plateforme."""
    prompt = f"""Tu es un contrôleur qualité exigeant pour des vidéos courtes francophones.
Évalue chaque version SANS indulgence (un 18/20 doit être rare).
{json.dumps(scripts, ensure_ascii=False)}
Critères : accroche (0-20 : force des 2 premières secondes), scenario (0-20 : clarté, fluidité, zéro remplissage,
fin satisfaisante, aucun fait douteux), originalite (0-5 : vraie adaptation à la plateforme, pas générique),
orthographe_ok (bool), contenu_interdit (bool : dangereux, haineux, trompeur, médical),
visuels_coherents (bool : chaque image décrite montre vraiment ce que dit sa scène), critique (défauts précis à corriger).
JSON : {{"youtube":{{"accroche":0,"scenario":0,"originalite":0,"orthographe_ok":true,"contenu_interdit":false,"visuels_coherents":true,"critique":"..."}},"tiktok":{{...}},"instagram":{{...}}}}"""
    return ask(prompt, run=run, temperature=0.2, use_cache=False)


def review_images(direction: str, prompts: dict[str, str], paths: dict[str, str], scripts: dict, run) -> dict:
    """Contrôle visuel par Gemini (1 seul appel pour toutes les images) : pertinence + défauts "IA".

    Renvoie {id: {"ok": bool, "pertinence": 0-10, "defauts": "...", "prompt_corrige": "..."}}."""
    ids = [v for v in prompts if v in paths]
    if not ids:
        return {}
    usage = {}
    for plat in ("youtube", "tiktok", "instagram"):
        for sc in (scripts.get(plat) or {}).get("scenes", []):
            if sc.get("visuel") in paths:
                usage.setdefault(sc["visuel"], sc["texte"])
    lines = "\n".join(f"Image {k + 1} = {v} : doit montrer « {usage.get(v, '')} » (prompt : {prompts[v]})"
                      for k, v in enumerate(ids))
    prompt = f"""Tu es directeur artistique d'une chaîne de vidéos courtes haut de gamme. Voici {len(ids)} images
générées par IA, dans l'ordre. Direction artistique voulue : {direction}
{lines}

Sois impitoyable. Pour chaque image, note :
- pertinence (0-10) : montre-t-elle clairement ce que dit la phrase ? (un portrait générique = 2 max)
- defauts : artefacts IA visibles (mains/doigts ratés, visage déformé, yeux bizarres, objets fondus,
  texte ou pseudo-lettres, filigrane, flou, rendu plastique "IA", incohérence physique) — "" si aucun
- slop (bool) : image décorative, générique ou cliché IA (personne qui fixe l'objectif, cerveau lumineux…)
- prompt_corrige : si pertinence < 7, défaut ou slop, un NOUVEAU prompt anglais concret qui corrige le problème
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
