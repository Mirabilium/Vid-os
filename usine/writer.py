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


VISUAL_GUIDE = """Visuels (TRÈS important, c'est ce qui arrête le scroll) :
- La narration est découpée en "scenes" : 1 phrase courte chacune (6 à 14 mots, 2 à 5 secondes).
- Chaque scène pointe vers une image ("visuel") qui MONTRE LITTÉRALEMENT ce qui est dit à ce moment
  (si on parle du nez bouché -> gros plan d'un nez pincé par des doigts ; des cordes vocales -> vue
  en coupe stylisée de la gorge avec les cordes vocales qui vibrent ; de l'air bloqué -> flux d'air lumineux
  qui bute contre une paroi). Jamais d'image décorative ou vague.
- La 1re image est la plus frappante (elle accompagne l'accroche).
- Prompts d'image en ANGLAIS, concrets : sujet + action + cadrage (close-up, cross-section, wide shot…)
  + ambiance. Un seul sujet clair par image, centré. AUCUN texte, chiffre, logo ou lettre dans l'image.
- Pas de personne réelle ni de marque, rien de gore (anatomie = schéma stylisé éducatif).
- Une image peut servir dans plusieurs scènes et sur plusieurs plateformes (économie) ;
  idéalement une image différente toutes les 1 à 2 scènes."""


def write_scripts(concept: dict, facts: dict, run, critique: str | None = None) -> dict:
    p = CFG["plateformes"]
    max_vis = CFG.get("images", {}).get("max_par_sujet", 8)
    def words(rng):
        return f"{int(rng[0]*WPS)}-{int(rng[1]*WPS)} mots"
    fix = f"\nCorrige impérativement ces défauts relevés par le contrôle qualité :\n{critique}\n" if critique else ""
    prompt = f"""Écris 3 versions DIFFÉRENTES d'une vidéo verticale sur : {concept['titre']}.
Faits vérifiés (seule matière autorisée) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}
À ne pas affirmer : {facts.get('nuances', '')}
{STYLE_GUIDE}
{VISUAL_GUIDE}
{fix}
- youtube : narration claire, construite, qui donne envie d'aller jusqu'au bout ; {words(p['youtube']['duree_cible_s'])} au total.
- tiktok : accroche brutale dès le 1er mot, rythme rapide, ton complice, petite tension au milieu ; {words(p['tiktok']['duree_cible_s'])} au total.
- instagram : version la plus courte et la plus "à sauvegarder/partager", formulation élégante ; {words(p['instagram']['duree_cible_s'])} au total.
Chaque version a sa propre accroche, sa propre structure et sa propre fin. Pas de remplissage pour atteindre une durée.

JSON attendu ("visuels" : {max_vis} images MAX, partagées par les 3 versions) :
{{"visuels":{{"v1":"english image prompt…","v2":"…"}},
"youtube":{{"accroche_ecran":"3 à 5 mots percutants (affichés en énorme)","scenes":[{{"texte":"1re phrase","visuel":"v1"}},{{"texte":"…","visuel":"v2"}}],"titre":"titre ≤ 70 caractères, sans clickbait mensonger","description":"2 phrases + source principale","hashtags":["#..."]}},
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
