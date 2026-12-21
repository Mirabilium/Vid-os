"""Langue des vidéos (config.yaml > identite.langue : "en" ou "fr").

Les consignes internes de l'usine restent en français (c'est la langue du propriétaire, et les rapports Telegram
restent en français), mais TOUT ce que voit ou entend le spectateur suit cette langue : narration, voix,
sous-titres, accroche, incrustations, étiquettes, titres, descriptions, hashtags, miniatures, cartes, documents,
messages du format conversation. Un seul endroit : la règle de langue est ajoutée à chaque appel à l'IA (llm.ask).
"""
from __future__ import annotations

import re

from .core import CFG

LANG = (CFG.get("identite", {}).get("langue") or "fr").lower()[:2]


def en() -> bool:
    return LANG == "en"


STRINGS = {
    "temoignage": ("TÉMOIGNAGE RECONSTITUÉ · VOIX DE SYNTHÈSE", "RECONSTRUCTED TESTIMONY · SYNTHETIC VOICE"),
    "sources": ("Sources : ", "Sources: "),
    "toutes_sources": ("Toutes les sources : ", "All sources: "),
    "wiki": ("Wikipédia – ", "Wikipedia – "),
    "archives": ("Archives : ", "Archive photos: "),
    "ia": ("Illustrations et voix générées par IA.", "Illustrations and voice generated with AI."),
    "chapitres": ("Chapitres :", "Chapters:"),
    "fictif": ("Conversation imaginaire entre deux époques : les faits sont réels, le dialogue est fictif.",
               "Imaginary conversation between two eras: the facts are real, the dialogue is fictional."),
    "ecrit": ("écrit…", "typing…"),
    "en_ligne": ("en ligne", "online"),
    "chapitre": ("CHAPITRE", "CHAPTER"),
    "intro": ("INTRODUCTION", "INTRODUCTION"),
}


def t(key: str) -> str:
    fr, eng = STRINGS[key]
    return eng if en() else fr


DIRECTIVE_EN = """
=== LANGUAGE RULE (overrides every language instruction above) ===
This channel publishes in ENGLISH for an international audience. Every piece of text the viewer will see or hear
(narration, scenes, first line, on-screen hook, overlays/incrustations, labels such as CHAPTER / LEVEL / RANK,
document and map texts, photo captions, figures, chat messages, titles, descriptions, hashtags, thumbnail text,
first comment, facts, characters' labels, quotes) must be written in natural, spoken, contemporary American English.
- Every writing rule given above in French applies to its English equivalent: oral rhythm, short sentences,
  address the viewer as "you", present tense storytelling, no hollow YouTuber phrases ("in this video",
  "you won't believe", "let's dive in", "smash that like button", "incredible", "mind-blowing").
- Quotes in another language are translated into English. Years in digits (1943); other small numbers in words.
- Hashtags in English. Search keywords for Wikimedia Commons stay in English.
- Keep the JSON structure and keys EXACTLY as specified (they are French identifiers: "texte", "scenes",
  "accroche_ecran"…). Internal evaluation notes ("critique", "defauts", "raison") may be written in French."""


def directive() -> str:
    return DIRECTIVE_EN if en() else ""


def tts(consigne: str) -> str:
    """Consigne de jeu pour Gemini TTS dans la langue des vidéos."""
    if not en():
        return consigne
    c = re.sub(r",?\s*en français", "", consigne or "", flags=re.I)
    c = c.replace("Lis exactement le texte suivant, sans rien ajouter ni retirer :", "")
    return ("Read the following text in ENGLISH, with a natural American accent, exactly as written, adding and "
            "removing nothing. Performance direction (given in French): " + c.strip())


def wiki_langs() -> tuple[str, str]:
    """Ordre de lecture de Wikipédia : la langue des vidéos d'abord."""
    return ("en", "fr") if en() else ("fr", "en")


WEAK_EN = set("""a an the of to in on at by for with from into onto over under about as and or but nor so
than that this these those its his her their our your my is are was were be been very just""".split())
