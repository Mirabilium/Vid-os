"""Formats FOOT et BASKET : la ligne éditoriale de la chaîne depuis le 20/12/2026 (foot, motivation, remise en question,
petites histoires, humour). Six commandes, trois looks animés en 2D par le code (render3d/foot.html) :

  TACTIQUE   tactique expliquée vue du dessus, pions de dame lumineux, flèches, zones      (look tableau)
  MOMENT     un vrai moment de foot décortiqué (vérifié sur Wikipédia), replay en pions + chiffres (tableau)
  MOTIVATION motivation par le foot : silhouette lumineuse, projecteur, gros texte rouge      (look néon)
  REMISE     remise en question : deux attitudes face à face, une gagne, l'autre s'éteint      (look néon)
  FICTION    histoire fictive de joueur (celui qui a raté LE penalty, celui qui revient jouer dans son quartier) (pixel)
  DELIRE     mini histoire absurde et drôle (un attaquant face à Méduse…) avec un joueur inventé    (pixel)

BASKET (30 % des créneaux auto, config foot.part_basket) : mêmes looks, demi-terrain NBA.
  BASKET (analyse de jeu), BDEBAT (débat), BWHATIF (et si…), BMOTIVATION, BREMISE

Vrais joueurs : autorisés partout (comme les chaînes d'animation foot), avec la règle VRAIS_NOMS ci-dessous. On ne
dessine jamais un visage réaliste (pions, silhouettes, pixel art générique aux couleurs du maillot) ni un logo de club.

Commandes Telegram : un format seul (sujet choisi par le système), un format + ton sujet (« TACTIQUE pourquoi les
corners d'Arsenal 25/26 sont si efficaces »), ou IDEE + ton sujet (le système choisit le format). TEST devant = sans publier.
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import zlib
import uuid
import wave
from pathlib import Path

import numpy as np

from . import labo, accroche, croissance, demarrage, equilibre, evolue, francais, lang, niche, notify, radar, scriptlint, soin, sources, statsniche, studio, terrain, writer
from .core import CFG, THEMES, Run, Stopped, all_runs, fingerprint, log, recent_titles, used_topics
from .llm import LLMError, ask
from .qa import black_seconds, loudness, probe

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "render3d" / "foot.html"
SR = 44100
FC = CFG.get("foot", {})

LOOKS = {"TACTIQUE": "tableau", "MOMENT": "tableau", "MOTIVATION": "neon", "REMISE": "neon",
         "FICTION": "pixel", "DELIRE": "pixel", "LEGENDE": "pixel",      # LEGENDE : histoire vraie de légende, écrite et sourcée à la main (scripts_series/true_story.json)
         "BASKET": "tableau", "BDEBAT": "neon", "BWHATIF": "pixel", "BMOTIVATION": "neon", "BREMISE": "neon"}
# format basket -> règles du format foot équivalent (faits vérifiés, fiction, juge…)
BASE = {"BASKET": "TACTIQUE", "BDEBAT": "DEBAT", "BWHATIF": "FICTION", "BMOTIVATION": "MOTIVATION", "BREMISE": "REMISE"}


def base(keyword: str) -> str:
    return BASE.get(keyword, keyword)


def sport(keyword: str) -> str:
    return "basket" if keyword in BASE else "foot"


VOIX = {   # consigne de jeu pour Gemini TTS (en français, la voix lit en anglais)
    "tableau": "Analyste foot passionné mais précis, voix claire et dynamique, comme un coach qui montre un schéma "
               "à un joueur. Rythme vif, petites pauses avant chaque point clé, jamais de ton de pub.",
    "neon": "Voix grave, calme, très proche, presque intime, comme quelqu'un qui dit une vérité dure à un ami à "
            "minuit. Pauses longues avant les phrases fortes. Jamais crié, jamais de coach motivant cliché.",
    "pixel": "Conteur d'histoire, voix chaleureuse et expressive, un peu de sourire dans la voix sur les passages "
             "drôles, du suspense sur les moments clés, rythme vivant comme un bon narrateur de TikTok.",
}
VOIX_BASKET = VOIX["tableau"].replace("Analyste foot", "Analyste basket")
MOOD = {"tableau": "lumineux", "neon": "sombre", "pixel": "lumineux"}
SIGLE = {"TACTIQUE": "Tactics Room", "MOMENT": "Moment Breakdown", "BASKET": "Film Room", "BDEBAT": "The Debate"}

ANGLES = {
    "TACTIQUE": """Une analyse tactique PRÉCISE d'une vraie équipe, d'un vrai entraîneur ou d'un vrai joueur, montrée avec des
pions sur un terrain vu du dessus. Jamais un concept abstrait sans équipe (« le demi-espace expliqué » est INTERDIT).
Deux familles :
- ACTUEL : le système d'un entraîneur en place, pourquoi tel joueur est indispensable à son équipe, une arme précise
  (les corners d'Arsenal 2025/26), un pressing, une relance, une faiblesse que tout le monde exploite.
- LÉGENDE RÉCENTE (environ 2008 à 2022, pas plus vieux) : pourquoi le Real 2016-2018 gagnait tout, le Barça de Guardiola,
  le Leicester 2016, le Liverpool 2019, l'Espagne 2008-2012, l'Atlético 2014, le Bayern 2013 ou 2020, Chelsea 2021…
Tournures qui dépassent 380 000 vues chez d'autres comptes (garde le ressort, jamais le sujet ni le texte) : « la formation la plus
dangereuse, et presque personne n'ose l'utiliser », « pourquoi c'est si pénible de jouer contre [équipe] », « le poste de [n°]
expliqué simplement » (toujours à travers un vrai joueur), « comment battre [ce pressing] ».
Une vidéo = UNE question précise (« Pourquoi personne n'arrivait à presser ce milieu ? ») et sa réponse complète :
1) le problème posé à l'adversaire, 2) la structure exacte (système, qui joue où, numéros et noms), 3) le déclencheur (quand,
qui bouge le premier), 4) la réaction en chaîne : quel défenseur doit choisir, quel espace s'ouvre et où, 5) la conclusion :
passe, centre, tir, 6) la limite ou la parade. Chaque étape dit QUI, OÙ et POURQUOI. Interdit : « they create chaos »,
« pure geometry », « elite football », toute phrase qui irait à n'importe quelle équipe.""",
    "MOMENT": """Un VRAI moment de foot célèbre, décortiqué : pourquoi ce but / cette action / ce penalty / cette remontée
a marché ou raté (le placement, la course, la décision, le chiffre qui surprend). Exemples : la remontée de Barcelone
contre le PSG en 2017, le penalty en panenka de Panenka en 1976, le but de Maradona en 1986, la finale d'Istanbul 2005.
Les faits viennent UNIQUEMENT des articles Wikipédia. Chiffres et noms exacts. Joueurs = pions numérotés.""",
    "MOTIVATION": """Motivation par le foot : une vérité dure et simple, un déclic. Ex. « Personne ne viendra te chercher
au city stade », « Le talent sans travail finit au banc », « Tu sais exactement quoi faire. C'est ça le problème ».
Images symboliques : silhouette qui s'entraîne seule, ballon contre un mur, anneau du temps qui tourne (2026 → 2027),
but vide, trophée. Phrases courtes, rythme qui monte, chute qui frappe. Aucune fausse statistique : si tu cites une étude,
reste vague (« les psychologues l'appellent… ») et n'invente aucun chiffre.""",
    "REMISE": """Remise en question : deux attitudes face à face (ex. « Celui qui attend le moment parfait vs celui qui commence »,
« Le joueur qui accuse l'arbitre vs celui qui revoit son match », « Talentueux vs travailleur »). On montre les deux
côte à côte, l'un construit (mur de briques qui monte), l'autre stagne puis s'éteint (devient gris). Le spectateur doit
se reconnaître et se sentir visé, sans être insulté. Fin : une image ou une phrase qui frappe, jamais une question.""",
    "FICTION": """Histoire FICTIVE de joueur inventé : une situation HUMAINE qu'on comprend en 2 secondes (un échec, un choix, une
promesse, un retour). Exemples de ressort, à ne pas recopier : « Il a refusé un grand club pour rester avec ses potes », « Le
remplaçant qui n'est jamais entré ». Commence PAR le moment du choix, puis un avant et un après, 3 décors au plus (quartier, bus,
vestiaire, stade, chambre), gros plan sur le visage au moment du choix. La dernière image répond à la première : même lieu, autre
homme. Chaque étape est un geste qu'on VOIT, pas une phrase abstraite. Aucun pouvoir magique (règle SANS_MAGIE). Personnage inventé
par défaut (prénom simple) ; un vrai joueur seulement si le sujet imposé le nomme (règle VRAIS_NOMS).""",
    "DELIRE": """Mini histoire drôle de foot du dimanche, racontée très sérieusement, avec la troupe : Big Dave (gardien, trop sûr de lui), son
coach fatigué, l'arbitre, les coéquipiers. Une situation que TOUT joueur amateur a vécue (le mur, le coup franc, la mi-temps à 0-4, le maillot
oublié, le penalty, la photo d'équipe, le covoiturage), poussée un cran trop loin. Mécanique : une promesse sérieuse, deux étapes qui aggravent,
une chute visuelle que personne n'a vue venir et qui change le sens du début. Le spectateur doit penser à UN coéquipier précis.
Une fois sur trois, un seul élément impossible tombe dans cette vie ordinaire (une météorite dans la surface, et il la capte comme un corner), traité comme normal.
INTERDIT : personnages de films ou de jeux, super-héros, stars du cinéma ou de la musique, dieux grecs. Aucun vrai joueur.""",
    "BASKET": """Une analyse de jeu PRÉCISE d'une vraie équipe, d'un vrai coach ou d'un vrai joueur NBA (ou EuroLeague, sélection),
sur un demi-terrain vu du dessus. Jamais un concept abstrait sans équipe.
- ACTUEL : le système d'un coach en place, pourquoi tel joueur change tout, une action qu'on ne sait pas défendre.
- LÉGENDE RÉCENTE (environ 2000 à 2022) : les Warriors 2015-2018 et le jeu sans ballon de Curry, les Spurs 2014, le Heat de LeBron
  2012-2013, les Mavericks 2011, les Lakers de Kobe et du triangle…
Une vidéo = UNE question et sa réponse complète : l'alignement (spacing), le déclencheur (écran, coupe, passe), le défenseur qui
doit choisir (drop, switch, hedge, help), l'espace qui s'ouvre, le tir obtenu, la parade. Chaque étape dit QUI, OÙ et POURQUOI.
Chaque terme (drop coverage, short roll, weak side…) est expliqué en 5 mots.""",
    "BDEBAT": """Un DÉBAT basket qui divise vraiment et remplit les commentaires : deux joueurs, deux équipes, deux époques ou deux
idées face à face (« Prime Shaq ou prime Giannis ? », « Le tir à 3 a-t-il tué le jeu poste bas ? »). Les deux côtés ont droit à leur
MEILLEUR argument, à tour de rôle, avec des chiffres vérifiés. Deux silhouettes face à face avec leur nom en label, gros chiffres.
On ne tranche pas à la place du public : dernière phrase = question simple à deux réponses. Respect total des deux joueurs.""",
    "BWHATIF": """« ET SI… » basket, clairement hypothétique (« What if Curry had been drafted by Minnesota ? »,
« Et si le panier montait de 30 cm par saison ? »). La 1re phrase commence par « What if ». Chaîne de conséquences : une
cause → 3 ou 4 effets de plus en plus gros → un retournement → une chute. Tout ce qui est imaginé est dit au conditionnel (would, could) ;
jamais une fausse info présentée comme vraie.""",
    "BMOTIVATION": """Motivation par le basket : une vérité dure et simple, un déclic (« Nobody claps for the shots you take alone »).
Images symboliques : silhouette seule qui shoote, panier vide, ballon, anneau du temps, escalier, trophée. Phrases courtes, rythme qui
monte, chute qui frappe. Aucune statistique ni citation inventée.""",
    "BREMISE": """Remise en question par le basket : deux attitudes face à face (« Celui qui veut le dernier tir vs celui qui s'entraîne pour »,
« Celui qui accuse le coach vs celui qui demande la vidéo »). Côte à côte, l'un construit (mur de briques), l'autre stagne puis
s'éteint (gris). Le spectateur se reconnaît sans être insulté. Fin : une image ou une phrase qui frappe, jamais une question.""",
}

SANS_MAGIE = """INTERDIT, refusé par le propriétaire : le pouvoir magique déclenché par un geste (« chaque tir arrête le temps », « chaque arrêt
efface un souvenir », « chaque but lui coûte une année », « tous ses tirs rentrent »), la malédiction, le pacte, le prix à payer surnaturel."""
_GESTE = r"(?:every|each)\s+(?:\w+\s+){0,2}(?:shot|save|goal|penalty|kick|strike|touch|dunk|basket|tackle|pass)"
_MAGIE = re.compile(_GESTE + r"[^.!?]{0,90}\b(?:stop\w*|froze|freez\w*|eras\w*|steal\w*|cost\w*|delet\w*|memor\w*|time|years?|goes in|went in)\b"
                    r"|stopp?(?:ed|s|ing)?\s+time|time (?:stops|stood still|freezes)|eras\w+ (?:a|his|her|one|your) memor|never miss(?:es|ed)?\b", re.I)


_VEDETTES = re.compile(r"\b(avengers|doomsday|doctor doom|marvel|thanos|batman|spider-?man|clint eastwood|kanye|zeus|medusa|olympus)\b", re.I)


def idee_magique(c: dict | None) -> bool:
    """Vrai si le concept repose sur un pouvoir déclenché par un geste (idée refusée par le propriétaire le 23/12/2026)."""
    return bool(_MAGIE.search(" . ".join(str((c or {}).get(k, "")) for k in ("titre", "histoire", "premiere_phrase"))))


VRAIS_NOMS = """VRAIS JOUEURS / CLUBS : on peut les nommer (analyse, parodie absurde, « et si… »). Règles strictes :
- Parodie évidente et bon enfant : la situation est clairement impossible (Méduse, Rome antique, extraterrestres),
  on se moque d'un trait de jeu connu (ne fait jamais de passe, célèbre toujours pareil), jamais de la personne.
- Jamais de fausse citation présentée comme vraie, jamais de fausse info crédible (transfert, blessure, déclaration).
- Rien de diffamant ni d'humiliant sur la vie réelle : crime, drogue, dopage, paris, sexe, argent, santé, famille,
  racisme, religion, politique. Aucune guerre, génocide, attentat, catastrophe ou événement politique réel
  (pas d'« envahir la Pologne », pas de dictateurs) : préférer la mythologie, l'Antiquité, la science-fiction.
- Mêmes règles pour les joueurs et franchises de basket.
- On écrit « prime Ronaldo », « 2016 Messi » : pas de logo ni d'écusson, les maillots sont juste des couleurs."""

SCHEMA = {
    "tableau": """PLANS (look « tableau » : terrain vertical vu du dessus, x = largeur 0-68, y = longueur 0-105,
y = 0 = but ADVERSE en haut, notre équipe A (verte) attaque vers le haut, l'équipe B (violette) défend).
Types de plan :
- {"type":"terrain", "pions":[{"id":"lb","equipe":"A","n":3,"x":8,"y":70}], "mouvements":[{"id":"lb","a":[8,50]}],
   "fleches":[{"de":"cb","a":"lb","style":"passe|course|tir|danger|adverse"}], "zones":[{"x":2,"y":55,"w":16,"h":20,
   "couleur":"rouge|vert","label":"EMPTY"}], "etiquettes":[{"texte":"down the line","sur":"lb"}], "ballon":"lb" ou [x,y],
   "liens":[["cm","lb","dm"]] (triangle ou ligne tracé entre des joueurs), "ligne_hj":true (montre la ligne de hors-jeu),
   "focus":"lb" (joueur entouré), "titre":"PLAY FORWARD" (2 à 4 mots, bandeau du haut : change-le à chaque nouvelle idée), "stats":[{"label":"Top speed",
   "valeur":"33","unite":"km/h"}], "effet":"impact"}
   La caméra cadre seule les joueurs qui agissent : ne mets dans mouvements/flèches/liens que ceux dont parle la phrase.
   Les pions RESTENT d'un plan à l'autre (place-les tous au 1er plan : 6 à 14 pions réalistes, numéros cohérents) ;
   ensuite donne seulement les mouvements, flèches, focus. "de"/"a" d'une flèche = id de pion ou [x,y].
- {"type":"liste","items":["Play forward.","Overlap or underlap.","Cut it back."]} : récapitulatif final.
- {"type":"texte","lignes":["*3* THINGS"]} : carton plein écran (rare). *mot* = couleur.
Ajoute "nom":"Rice" (nom court) aux pions des joueurs cités. À la racine du JSON : "equipes":{"A":{"nom":"Arsenal","couleur":"#e0202b"},"B":{"nom":"Low block","couleur":"#1d3f8f"}}
(vraie couleur principale du maillot, en hexadécimal). Le 1er plan a TOUJOURS un "titre".
COHÉRENCE (contrôlée par un programme, une erreur = plan refusé) :
- 1er plan : 16 à 22 pions, la vraie structure des deux équipes, un gardien n° 1 de chaque côté (A vers y=100, B vers y=4).
  La gauche de notre équipe = x petit. Un latéral gauche est à gauche, un ailier droit à droite, sur tous les plans.
- HORS-JEU : au départ d'une passe, aucun attaquant A n'a un y plus petit que l'avant-dernier défenseur B (gardien compris) ni que le
  ballon. Le receveur part EN JEU (y plus grand que la ligne) et la dépasse APRÈS la passe, dans "mouvements" du même plan.
- Le ballon ne saute jamais : la passe part de celui qui l'a. "ballon" = id de celui qui l'a à la fin du plan.
- Les défenseurs réagissent : quand un attaquant bouge, donne aussi le mouvement du défenseur qui le suit ou hésite.
- Chaque plan bouge (mouvement, flèche ou zone) et montre exactement sa phrase. Zones placées là où est vraiment l'espace.""",
    "neon": """PLANS (look « néon » : fond noir, projecteur, sol lumineux, silhouettes blanches type pictogramme qui
regardent vers la droite, accent rouge ; les sous-titres s'affichent en GROS en haut, mot par mot).
Types de plan :
- {"type":"scene", "figures":[{"x":0.5,"pose":"…","puis":"pose de fin","vers":0.7,"label":"ACTION TAKER",
   "couleur":"blanc|rouge|gris","taille":1}], "objets":[{"type":"…","x":0.7,"de":0,"a":1,"texte":"2027"}],
   "foule":{"n":20,"rouges":[3,11]}, "chiffre":{"valeur":"92","unite":"%","label":"quit before"}, "accent":true,
   "effet":"zoom|impact"}
   poses : debout, tete_basse, bras_leves, celebre, pousse, assis, agenouille, frappe, pointe, allonge, doute,
   pose_brique, marche, court.  "vers" = la silhouette se déplace jusqu'à cette position.
   objets : ballon (option "vers":[x,y] = frappé), but, mur (briques ; "de"/"a" = hauteur 0-1 qui monte ;
   "gris":true = éteint ; place-le à x + 0.12 de la silhouette qui construit), porte, canape, cercle (anneau du temps,
   "de"/"a" = remplissage, "texte" = année), escalier, trophee, table, telephone, chaine (boulet au pied).
   Duel « remise en question » : 2 figures à x 0.27 et 0.72 avec label, l'une finit en "gris".
- {"type":"texte","lignes":["<3 à 5 mots de TON histoire>","<la suite, *mot fort* entre étoiles>"]} : carton (1 ou 2 max par vidéo).""",
    "pixel": """PLANS (look « pixel art » propre et coloré, comme un jeu rétro ; sous-titres en haut sur fond sombre).
Types de plan :
- {"type":"pixel", "decor":"quartier|stade|pluie|vestiaire|chambre|temple|espace|trophees|rue_nuit",
   "personnages":[{"id":"leo","x":0.45,"prof":0.6,"vers":0.6,"action":"debout|court|tir|celebre|triste|garde|tombe|dispute|saute",
   "maillot":"#e6603c","short":"#1b1f2a","peau":"claire|mate|foncee|tres_foncee","cheveux":"noir|brun|blond|roux|gris|chauve",
   "numero":true}], "but":{"x":0.5,"taille":1.2}, "ballon":{"de":[0.45,0.7],"a":"but","t":0.3,"lob":true},
   "effet":"zoom|impact"}
   dispute = proteste avec les bras ; saute = bondit bras levés. Ne laisse JAMAIS deux plans de suite avec seulement "debout" : le 1er plan montre un geste (tir, course, chute,
   dispute). Une foule ou une équipe : 6 à 11 personnages avec "taille":1.4 derrière la vedette. Duel à deux camps en 1er plan : ajoute "duel":true, les 2 vedettes en tête de liste.
   x = 0-1 de gauche à droite ; prof = 0 (fond, près du but) à 1 (devant). Le héros garde TOUJOURS les mêmes
   couleurs (maillot, peau, cheveux) d'un plan à l'autre.
- {"type":"pixel","decor":"stade","gros_plan":{"perso":{"peau":"mate","cheveux":"noir","maillot":"#1d2a6b","barbe":false},
   "expression":"neutre|sourire|triste|pleure|choc|determine|colere"}} : gros plan du visage (émotion).
   Une réplique ENTRE GUILLEMETS sur un gros plan fait bouger la bouche du personnage : c'est là que se jouent les dialogues.
- ACCESSOIRES, dans un plan à personnages : "objets":[{"type":"sandwich|bouteille|ecran|papier|telephone|jaune|rouge|tondeuse|chaussure|banc|trophee|chien|serviette|ketchup|piece|voiture",
   "x":0.7,"prof":0.65,"taille":2}] : si le texte parle d'un de ces objets, on doit le VOIR (taille 1.5 à 2, à au moins 0.3 du personnage, x entre 0.2 et 0.8). Aucun autre type n'existe.
   Gardien qui plonge : "action":"tombe" avec "vers" du côté du ballon.
- {"type":"pixel","decor":"chambre","ecran":{"grand":"416K","petit":"views","legende":"kid scores from halfway"}} :
   carte d'appli (vues, abonnés, likes) qui monte.
- {"type":"cartes","cartes":[{"haut":"Final · 2031","grand":"Won 1-0","coin":"his goal"}]} : fiches empilées (répétition).
- {"type":"texte","lignes":["*2 YEARS*","LATER."]} : carton de transition.""",
}

def _percer() -> str:
    """Ce qui sépare une vidéo qui perce d'une ratée de la même chaîne : sert dès le choix du sujet."""
    try:
        from .veille import percer
        return percer.pour_redacteur("mirabilium_shorts")
    except Exception as e:                                # un fichier cassé n'arrête jamais une vidéo
        log.warning("percer : %s", str(e)[:100])
        return ""


def _antennes() -> str:
    """Ce que la veille voit bouger aujourd'hui dans les Shorts de foot. Un fichier absent ou cassé n'arrête jamais une vidéo."""
    try:
        from .veille import antennes, formules
        return "\n".join(x for x in (antennes.pour_redacteur("mirabilium_shorts"), formules.pour_redacteur("mirabilium_shorts")) if x)
    except Exception:
        return ""


SCHEMA_BASKET = """PLANS (look « tableau » : demi-terrain NBA vu du dessus, unités en PIEDS, x = 0-50 de gauche à droite, y = 0-47,
y = 0 = ligne de fond sous le panier, panier en (25, 5.25), ligne médiane à y = 47. Équipe A (orange) attaque, B (violette) défend).
Repères : raquette x 17-33, y 0-19 ; lancer franc y=19 ; ligne à 3 points : corners x 3 et 47 (y 0-14), sommet (25, 29) ;
ailes (8, 22) et (42, 22) ; poste haut (25, 19) ; coudes (17, 19) et (33, 19).
Types de plan :
- {"type":"terrain", "pions":[{"id":"pg","equipe":"A","n":30,"nom":"Curry","x":25,"y":32}], "mouvements":[{"id":"pg","a":[33,27]}],
   "fleches":[{"de":"pg","a":"c","style":"passe|course|dribble|ecran|tir|danger|adverse"}], "zones":[{"x":36,"y":0,"w":12,"h":14,
   "couleur":"rouge|vert","label":"OPEN CORNER"}], "etiquettes":[{"texte":"drop","sur":"d5"}], "ballon":"pg" ou [x,y],
   "focus":"pg", "titre":"THE SCREEN" (2-3 mots), "stats":[{"label":"3-pointers","valeur":"402","unite":""}],
   "effet":"impact"}
   Un tir vise [25,5.25]. "ecran" : la flèche finit par une barre, là où l'écran est posé.
- {"type":"liste","items":["Set the screen.","Read the big.","Punish the help."]} : récapitulatif final.
- {"type":"texte","lignes":["*3* READS"]} : carton plein écran (rare).
À la racine du JSON : "equipes":{"A":{"nom":"Warriors","couleur":"#1d4fbf"},"B":{"nom":"Drop coverage","couleur":"#7a1030"}}
(vraie couleur du maillot, en hexadécimal). Le 1er plan a TOUJOURS un "titre". "liens":[["pg","sg"]] relie des joueurs.
COHÉRENCE (contrôlée par un programme) :
- 1er plan : les 10 joueurs (5 A, 5 B), chaque défenseur entre son joueur et le panier. Les pions RESTENT d'un plan à l'autre.
- Le ballon ne saute jamais : la passe part de celui qui l'a. "ballon" = id de celui qui l'a à la fin du plan.
- Quand un attaquant bouge, son défenseur bouge aussi (il suit, change ou aide). Spacing réaliste : pas deux attaquants à moins de 8 pieds,
  sauf pour un écran. Chaque plan bouge et montre exactement sa phrase."""

BASKET_VISUEL = {
    "neon": """BASKET : objets en plus : "panier" (à la place de "but"), "ballon" est un ballon de basket. Pose en plus : "shoot".""",
    "pixel": """BASKET : decor = "parquet" (salle NBA), "playground" (terrain de rue), vestiaire, chambre, trophees, rue_nuit, espace.
"but" dessine un panier de basket (x, taille) et "ballon":{"a":"but"} y envoie le ballon en cloche ("lob":true).""",
}

GUIDE = """ÉCRITURE (c'est la voix + les sous-titres qui portent la vidéo) :
- Anglais oral, phrases de 3 à 12 mots. Une phrase forte par plan. 1 plan = 1 à 2 phrases (1,5 à 4 s).
- Accroche : la 1re phrase (≤ 9 mots) se comprend SANS contexte et ouvre une question dans la tête (paradoxe, enjeu, défi,
  chiffre vérifié, erreur que tout le monde fait). Un nom connu ou une situation vécue dès les premiers mots. Jamais « today »,
  « in this video », « have you ever ». Écris 5 premières phrases de types différents, garde la plus forte.
- L'accroche à l'écran COMPLÈTE la phrase dite, elle ne la répète pas. Le 1er plan montre une action déjà en cours, pas une mise en place.
- La promesse de l'accroche est tenue, mais seulement dans le dernier tiers : avant, chaque réponse ouvre une nouvelle question.
- Relance toutes les 6-8 secondes (« But here's the thing. », un chiffre, un retournement).
- Chaque plan montre EXACTEMENT ce que dit sa phrase (le spectateur voit l'idée).
- Fin : la chute, et on coupe. Dès que le spectateur a sa réponse, il part : aucune question, aucun résumé, aucune morale après (la question va dans la légende
  et le 1er commentaire). La dernière phrase s'enchaîne avec la 1re quand la vidéo repart en boucle. Jamais « like and subscribe ».
- Une phrase qui EXPLIQUE sans que rien ne bouge à l'écran fait partir les gens : on la joue (quelqu'un court, tombe, crie) ou on la supprime.
- Une raison de l'envoyer à UN ami précis (le coéquipier qui ne passe jamais, celui qui défend ce joueur, le coach).
- RÉTENTION (5 à 10 % seulement vont au bout aujourd'hui, c'est LE problème à régler) : 24 à 32 secondes au total (mesuré le 28/12/2026 : 26 à 32 s
  fait plus de vues que 18 à 25 s sur YouTube et Instagram, mais seulement si chaque phrase avance). UNE seule situation, un seul retournement, zéro contexte avant l'action : on entre au moment où ça bascule
  (le tir part, le carton sort), l'explication vient après. Interdit : raconter une carrière, une liste d'étapes, une morale en deux phrases.
- Mots 1 à 3 = un sujet concret + un verbe d'action ou un « you ». La question posée doit rester SANS réponse jusqu'aux 4 dernières secondes.
- La dernière phrase s'arrête net et sa suite logique est la 1re phrase : relue en boucle, la vidéo doit sembler sans fin.
- Chaque phrase qu'on peut enlever sans perdre le sens est enlevée."""

# Mots max par look pour rester sous foot.duree (62 s) : mesuré sur les vidéos réelles, pauses comprises
# (neon ≈ 1,65 mot/s, pixel ≈ 2,2, tableau ≈ 2,15 à 2,4). Au-delà : -6 en montage, donc jamais publiée.
MOTS_MAX = {"neon": 60, "pixel": 64, "tableau": 64}   # visé ≈ 28 s (28/12/2026), avant 22 s


def limite_mots(look: str) -> int:
    return soin.mots_max(look, MOTS_MAX[look])                # se règle seul sur le débit de voix mesuré


def premieres_phrases(n: int = 25) -> list[str]:
    """Premières phrases des dernières vidéos en ligne (pour ne pas rejouer la même accroche)."""
    out = [str(((r.get("script") or {}).get("plans") or [{}])[0].get("texte") or "") for r in all_runs()
           if any(v.get("post_url") for v in (r.get("videos") or {}).values())]
    return [x for x in out if x][-n:]


def trop_long(keyword: str, script: dict) -> str | None:
    n, maxi = sum(len(str(p.get("texte") or "").split()) for p in script["plans"]), limite_mots(LOOKS[keyword])
    if n <= maxi:
        return None
    return (f"TROP LONG : {n} mots, maximum {maxi}. Raccourcis le milieu (garde l'accroche et la chute), "
            f"vise {maxi - 5} mots au total.")


# ------------------------------------------------------------------ éditorial
SOURCES_REQUISES = ("MOMENT", "TACTIQUE", "DEBAT")          # sujets réels : pas d'article Wikipédia = pas de vidéo


def signaux(sp: str) -> str:
    """Ce que les gens cherchent en ce moment (Google Trends US, pages Wikipédia les plus lues). Jamais bloquant."""
    from . import trends
    try:
        d = trends.collect(["google_trends", "wikipedia"])
        d = {k: d.get(k) for k in ("google_trends", "wikipedia") if d.get(k)}
        if not d:
            return ""
    except Exception as e:
        log.warning("tendances indisponibles : %s", e)
        return ""
    return (f"CE QUE LES GENS CHERCHENT AUJOURD'HUI (tous sujets) : {json.dumps(d, ensure_ascii=False)[:2500]}\n"
            f"Si un joueur, club ou match de {'basket' if sp == 'basket' else 'football (soccer)'} y figure ET colle au format, donne-lui la priorité. "
            f"Sinon ignore cette liste. Jamais de drame, de blessure grave, de décès ni de vie privée.")


def famille(keyword: str) -> str:
    """Date du jour + famille de sujets tirée au sort (6 fois sur 10 : actuel) pour les analyses."""
    import datetime as dt
    if base(keyword) != "TACTIQUE":
        return ""
    d = dt.date.today()
    a = d.year if d.month >= 8 else d.year - 1
    if random.random() < float(FC.get("part_actuel", 0.6)):
        return (f"Nous sommes le {d.isoformat()} : saison {a}/{(a + 1) % 100:02d} en cours, la précédente est {a - 1}/{a % 100:02d}. FAMILLE IMPOSÉE : "
                f"ACTUEL (ces deux saisons). Date toujours la saison à l'écran. Tes connaissances peuvent être en retard : préfère un "
                f"sujet de {a - 1}/{a % 100:02d} bien documenté à une rumeur, et donne dans recherche_wikipedia l'article de la saison du club "
                f"ou de la franchise, puis celui du coach ou du joueur.")
    return ("FAMILLE IMPOSÉE : LÉGENDE RÉCENTE. 6 équipes ou joueurs différents, une question tactique précise chacun, avec l'article "
            "de la saison ou de la finale dans recherche_wikipedia.")


MOTS_TACTIQUES = ("tactic", "formation", "press", "midfield", "defen", "attack", "corner", "set piece", "set-piece", "possession", "counter",
                  "winger", "full-back", "fullback", "striker", "playmak", "style of play", "position", "role", "system", "offen",
                  "screen", "pick", "three-point", "rebound", "assist", "spacing", "triangle", "motion", "coach", "manager", "goals", "points")


DEBAT_FAITS = """C'EST UN DÉBAT : faits_verifies doit contenir AUTANT de faits et de chiffres comparables pour CHACUN des deux camps (au moins 4 chacun),
sinon verdict "incertain". mecanisme = les arguments, en alternance : camp 1, camp 2, camp 1, camp 2… (6 au total). composition = []."""


def analyse_facts(concept: dict, run, sp: str, b: str = "TACTIQUE") -> dict:
    """Vérification propre aux analyses de jeu : dans des articles entiers, on garde surtout les paragraphes qui parlent de jeu
    (« Style of play », « Tactics »…), souvent absents du début de l'article."""
    qs = [q for q in (concept.get("recherche_wikipedia") or []) if q] + [concept["titre"]]
    arts = sources.gather(qs[:4], max_articles=4, max_chars=120000, per_query=1)
    if not arts:
        return {"verdict": "incertain", "faits_verifies": [], "sources": []}
    docs = []
    for i, a in enumerate(arts):
        paras = [x for x in a["texte"].split("\n") if len(x) > 80]
        note = lambda x: sum(x.lower().count(m) for m in MOTS_TACTIQUES) / (len(x) ** 0.5)     # noqa: E731
        garde = set(sorted(range(len(paras)), key=lambda k: -note(paras[k]))[:14]) | {0, 1}
        docs.append(f"[A{i + 1}] {a['titre']} ({a['url']})\n" + "\n".join(p[:1400] for k, p in enumerate(paras) if k in garde)[:11000])
    d = ask(f"""Tu es analyste vidéo {'NBA' if sp == 'basket' else 'foot'} diplômé. Sujet : {concept['titre']} ({concept.get('histoire', '')}).
Articles Wikipédia :
{chr(10).join(docs)}

- verdict : "vrai" si les articles confirment l'équipe, la période et l'idée centrale ; "partiellement_vrai" si une partie seulement ;
  "faux" s'ils contredisent ; "incertain" s'ils n'en parlent pas.
- faits_verifies : 6 à 14 faits ÉCRITS dans les articles (saison, coach, joueurs, système, rôle, résultats, chiffres), avec leur source.
- mecanisme : 5 à 8 étapes concrètes du mécanisme de jeu, dans l'ordre (qui, où sur le terrain, quand, quel adversaire doit choisir, quel espace).
  Uniquement ce qui est écrit OU largement documenté et dont tu es CERTAIN pour cette équipe à cette période. Un doute = tu n'écris pas.
  AUCUN chiffre ici. Règle absolue : on n'attribue une action à un JOUEUR NOMMÉ que si un article l'écrit ; tu recopies alors la phrase exacte
  (8 mots minimum) dans "citation". Sinon tu écris son rôle, sans nom (« the corner taker », « the screener », « the far-post runner »).
{DEBAT_FAITS if b == "DEBAT" else ""}
- composition : les joueurs réellement titulaires à cette période, avec poste et numéro si tu en es certain (numéro null sinon).
- nuances : ce qui ne doit pas être affirmé.
JSON : {{"verdict":"…","faits_verifies":[{{"fait":"…","source":"A1"}}],"mecanisme":[{{"etape":"…","citation":"" ou "phrase exacte de l'article"}}],"composition":[{{"nom":"…","poste":"…","numero":null}}],
"nuances":"…"}}""", run=run, temperature=0.1, timeout=240)
    # contrôle par le programme : une étape qui nomme un joueur sans phrase retrouvée dans un article est jetée
    from .longfoot import _norm, citation_exacte, noms_propres
    tout, gardees = _norm(" ".join(a["texte"] for a in arts)), []
    joueurs = {n for j in d.get("composition") or [] if isinstance(j, dict) for n in _norm(j.get("nom") or "").split() if len(n) > 2}
    for m in d.get("mecanisme") or []:
        m = m if isinstance(m, dict) else {"etape": str(m)}
        nomme = joueurs & {x for n in noms_propres("x " + str(m.get("etape", ""))) for x in n.split()}
        if b == "TACTIQUE" and nomme and not citation_exacte(m.get("citation", ""), tout):
            log.info("Étape jetée (joueur sans preuve %s) : %s", nomme, m.get("etape"))
            continue
        gardees.append(str(m.get("etape", "")))
    d["mecanisme"] = gardees
    d["faits_verifies"] = [f"{f['fait']} [{f.get('source', '')}]" if isinstance(f, dict) and f.get("fait") else str(f)
                           for f in d.get("faits_verifies") or []]
    d["sources"] = [{"titre": a["titre"], "url": a["url"]} for a in arts]
    return d


def sujets_rates(jours: int = 3) -> list[str]:
    """Titres refusés ces derniers jours : ni la même idée, ni la même vedette en boucle."""
    import datetime as dt
    from .core import all_runs
    lim = (dt.date.today() - dt.timedelta(days=jours)).strftime("%Y%m%d")
    return list(dict.fromkeys(r["concept"]["titre"] for r in all_runs() if r.get("refus") and r.get("concept") and str(r.get("id", ""))[:8] >= lim))[-40:]


def mots_uses(titres: list[str]) -> set[str]:
    """Mots (noms surtout) déjà présents dans 2 titres ratés ou plus : « Tevez » revenait dans 6 idées sur 12."""
    from collections import Counter
    c = Counter(m for t in titres for m in {x.lower() for x in re.findall(r"[^\W\d_]{5,}", t)})
    return {m for m, n in c.items() if n >= 2}


def note_idee(c: dict) -> float:
    def n(k, d=0.0):
        try:
            return float(c.get(k, d))
        except (TypeError, ValueError):
            return d
    base_ = n("potentiel_viral") * 0.6 + n("clarte") * 0.4
    return (base_ + min(n("connu"), n("inattendu"))) / 2 if "connu" in c and "inattendu" in c else base_


def prolonger(keyword: str) -> str:
    """Une vidéo à 2 fois la normale ou plus vaut mieux qu'une idée au hasard : 2 fois sur 3, trois des six concepts en reprennent le ressort."""
    if sport(keyword) == "basket" or random.random() > float(FC.get("part_etincelle", 0.66)):
        return ""
    from . import stats
    E = [e for e in stats.etincelles() if base(e["theme"]) == base(keyword)]
    if not E:
        return ""
    e = random.choice(E[:3])
    return (f"NOTRE PUBLIC A DÉJÀ DIT OUI À : « {e['titre']} » ({e['vues']} vues sur {e['plat']}, {e['fois']} fois notre normale ; 1re phrase : « {e['premiere_phrase']} »). "
            "Trouve en une phrase POURQUOI ça a marché, puis fais 3 des 6 concepts sur ce MÊME ressort, chacun avec son propre twist : une autre question, un autre "
            "personnage ou lieu, ou la même chose en plus grand. Jamais la même histoire, le même joueur ni le même titre.")


def plan_concepts(keyword: str, run, sujet: str | None = None) -> list[dict]:
    look, sp = LOOKS[keyword], sport(keyword)
    impose = (f"\nSUJET IMPOSÉ PAR LE PATRON (obligatoire) : « {sujet} ». Les 6 concepts sont 6 angles de CE sujet "
              f"(garde son idée, rends-la la plus virale possible). Si le sujet mélange un vrai joueur et une situation "
              f"interdite par la règle ci-dessous, garde le joueur et remplace la situation par une équivalente autorisée.\n"
              f"{VRAIS_NOMS}") if sujet else ""
    rates = [] if sujet else sujets_rates()
    prompt = f"""Tu es le rédacteur en chef d'une chaîne {"foot et basket (vidéo BASKET aujourd'hui)" if sp == "basket" else "foot"} anglophone (TikTok, Reels, Shorts) au style animé propre
et reconnaissable. Format du jour : {keyword}.
{ANGLES[keyword]}{impose}
{SANS_MAGIE if look != "tableau" else ""}
{famille(keyword) if not sujet else ""}
{writer.recipe_guide()}
{labo.BOUCLE if look != "tableau" else ""}
{prolonger(keyword) if not sujet else ""}
{signaux(sp) if not sujet else ""}
{niche.pour_redacteur() if not sujet and sp != "basket" else ""}
{radar.pour_redacteur() if not sujet and look != "tableau" else ""}
{statsniche.pour_redacteur() if not sujet else ""}
{_percer() if not sujet and sp != "basket" else ""}
Sujets déjà faits (ne pas refaire) : {json.dumps(recent_titles(), ensure_ascii=False)}
{"Idées refusées ces derniers jours (interdit de les reprendre, et change de joueur ET d'équipe) : " + json.dumps(rates, ensure_ascii=False) if rates else ""}
{"Pour un débat : recherche_wikipedia = 1 article par camp (les 2 joueurs ou les 2 équipes)." if base(keyword) == "DEBAT" else ""}
CE QUI MARCHE VRAIMENT (30 chaînes foot relevées le 27/12/2026 et nos propres vidéos) : un NOM CONNU et une situation précise. Ce qui échoue chez nous : les
portraits « X vs Y » d'inconnus (« The Quiet Grinder vs The Highlight Hunter »), les leçons de morale, les titres abstraits (Mindset, Rule, Habit, Illusion, Echo).
TITRE = une phrase que quelqu'un dirait à un ami (« The Goalkeeper Who Scored a Hat-Trick », « Your Brother Plays for Them »), jamais un nom de concept.
Propose 6 concepts originaux (jamais la copie d'une vidéo existante) qui peuvent exploser sur TikTok : une idée qu'on
comprend en 2 secondes, une émotion (rire, frisson, déclic, « c'est moi ça »), une raison de l'envoyer à un ami, un débat possible
en commentaire. Quand le format le permet, pars d'un joueur, club ou match que le grand public connaît et cherche.
DEUX QUESTIONS avant de garder un concept : tout le monde CONNAÎT déjà la chose (joueur, match, règle, objet, situation vécue) ? Et y montre-t-on un
côté INATTENDU qui fait dire « attends, quoi ? » ? Un non à l'une des deux = change l'idée. Note les deux honnêtement (connu, inattendu).
{"Pour chaque concept, donne les articles Wikipédia (anglais) qui contiennent les faits (saison du club, match, joueur)." if base(keyword) in SOURCES_REQUISES else ""}
JSON : {{"concepts":[{{"titre":"…","histoire":"le principe en 2 phrases","premiere_phrase":"1re phrase de la voix",
"recherche_wikipedia":["…"],"potentiel_viral":0-10,"clarte":0-10,"connu":0-10,"inattendu":0-10}}]}}"""
    if m := moules_uses():
        prompt += "\nMOULES DÉJÀ USÉS, interdits cette fois : " + ", ".join({"duel": "« X vs Y »", "celui qui": "« The X Who Y »", "tu fais quoi": "« What do you do? »", "la regle de": "« The X Rule / Habit / Mindset »", "pourquoi": "« Why X »"}[x] for x in sorted(m)) + "."
    prompt += "\nJamais le bosseur discret contre le frimeur : déjà fait vingt fois, même morale. Chaque vidéo a sa propre situation, son propre déroulé et sa propre fin."
    data = ask(prompt, run=run, temperature=0.95)
    used = used_topics()
    cs = [c for c in data.get("concepts", []) if isinstance(c, dict) and c.get("titre")
          and (sujet or (fingerprint(c["titre"]) not in used and not _VEDETTES.search(c["titre"]) and not (look != "tableau" and idee_magique(c))))]
    if rates:
        rf, uses = {fingerprint(t) for t in rates}, mots_uses(rates)
        neufs = [c for c in cs if fingerprint(c["titre"]) not in rf and not uses & {x.lower() for x in re.findall(r"[^\W\d_]{5,}", c["titre"])}]
        cs = neufs or [c for c in cs if fingerprint(c["titre"]) not in rf]
    uses = moules_uses()                                       # même moule que des vidéos récentes : YouTube coupe la monétisation des chaînes « faites avec un modèle »
    neufs = [c for c in cs if moule(c["titre"]) not in uses]
    if not sujet and neufs:
        cs = neufs
    # la plus faible des deux réponses compte autant que tout le reste : connu mais banal, ou surprenant mais inconnu, ne marche pas
    cs.sort(key=lambda c: -(note_idee(c)))
    log.info("Concepts %s (%s) : %s", keyword, look, [c["titre"] for c in cs])
    return cs


def moule(titre: str) -> str:
    """La forme d'un titre sans son sujet : « The X vs The Y », « The X Who Y »… Deux vidéos du même moule se ressemblent, même sur deux joueurs différents."""
    t = " " + re.sub(r"[^\w' ]", " ", str(titre).lower()) + " "
    for nom, r in (("duel", r" (vs|versus) "), ("celui qui", r"^ the .* who "), ("tu fais quoi", r" what (do|would) you do "), ("la regle de", r" (rule|habit|mindset|reality|reality check|debt|lesson) "), ("pourquoi", r"^ why ")):
        if re.search(r, t):
            return nom
    return ""


def moules_uses(n: int = 15, maxi: int = 2) -> set[str]:
    """Moules déjà pris au moins « maxi » fois par les « n » dernières vidéos : à éviter pour la prochaine."""
    from collections import Counter
    from .core import all_runs
    T = [(r.get("script") or {}).get("titre") or (r.get("concept") or {}).get("titre", "") for r in all_runs() if r.get("status") != "failed" and not r.get("test")][-n:]
    return {m for m, k in Counter(moule(t) for t in T).items() if m and k >= maxi}


def schema(keyword: str) -> str:
    look = LOOKS[keyword]
    if sport(keyword) != "basket":
        return SCHEMA[look]
    return SCHEMA_BASKET if look == "tableau" else SCHEMA[look] + "\n" + BASKET_VISUEL[look]


# ------------------------------------------------------------------ compteur : une vidéo sur quatre est une montée en 3 cas, repérée à l'écran
AVEC_COMPTEUR = ("TACTIQUE", "MOTIVATION", "REMISE", "DELIRE")
COMPTEUR = """COMPTEUR (obligatoire pour CETTE vidéo, remplace la règle « une seule situation ») : 3 cas très courts du même problème, du plus banal au
plus fort. La 1re phrase annonce le dernier sans le décrire (« The third one ends careers. »). Le n° 3 arrive dans le dernier tiers et bat vraiment les 2 autres.
À la racine du JSON : "compteur":3. Sur chaque plan qui montre un cas : "etape":1, 2 ou 3 (dans l'ordre, aucun oublié ; pas d'etape sur le plan d'accroche)."""


def veut_compteur(keyword: str, concept: dict) -> bool:
    """Tirage fixe par sujet (le même à chaque réécriture) : 1 vidéo sur 4, pour comparer avec et sans dans le bilan."""
    return base(keyword) in AVEC_COMPTEUR and (zlib.crc32(str(concept.get("titre", "")).encode()) % 1000) / 1000 < evolue.part("compteur", 0.25)


# ------------------------------------------------------------------ triple accroche DITE (3 phrases très courtes) : une vidéo sur trois, à l'essai (les 4 Shorts qui s'en approchaient : 185 vues contre 577).
# La triple accroche À L'ÉCRAN (situation, choc, raison de rester), elle, est sur toutes les vidéos depuis le 28/12/2026 : voir produce().
def triple_max(look: str) -> int:
    """Mots par accroche : les trois tiennent en 5 s environ (le débit du néon est plus lent)."""
    return 5 if look == "neon" else 7


def veut_triple(keyword: str, concept: dict) -> bool:
    return not veut_compteur(keyword, concept) and (zlib.crc32(("triple " + str(concept.get("titre", ""))).encode()) % 1000) / 1000 < evolue.part("triple", 1 / 3)


def consigne_triple(look: str) -> str:
    n = triple_max(look)
    return f"""TRIPLE ACCROCHE (obligatoire pour CETTE vidéo) : les 3 PREMIERS plans sont 3 accroches, une phrase chacune, {n} mots MAXIMUM par phrase.
1. ARRÊT : le spectateur se reconnaît ou reconnaît le joueur, en pleine action (« You're marking Messi. »).
2. QUESTION : une phrase qui fait naître LA question sans y répondre (« One move is forbidden. »).
3. RAISON DE RESTER : ce qu'il verra s'il reste (« Watch who tries it. »). C'est une PROMESSE : les 2 derniers plans doivent la montrer vraiment, sinon n'en fais pas.
Les 3 s'enchaînent comme une seule idée, chacune avec sa propre image. Les exemples montrent la forme : n'en reprends ni les mots ni les faits.
Après, on entre directement dans l'histoire, sans répéter. À la racine du JSON : "triple":true, "promesse":"ce que promet la 3e accroche"."""


def triple_valide(d: dict, look: str) -> bool:
    p = d.get("plans") or []
    return bool(d.get("triple")) and len(p) >= 6 and all(0 < len(x["texte"].split()) <= triple_max(look) for x in p[:3])


def defaut_triple(script: dict, look: str) -> str | None:
    if script.get("triple"):
        return None
    m = [len(p["texte"].split()) for p in script["plans"][:3]]
    return f"TRIPLE ACCROCHE ABSENTE : les 3 premiers plans doivent faire {triple_max(look)} mots maximum chacun (ici {m}), 6 plans au moins, et \"triple\":true à la racine."


def compteur_valide(d: dict) -> int:
    """Nombre de cas si le compteur est cohérent (1, 2, 3… dans l'ordre, tous présents), sinon 0 : jamais un compteur faux à l'écran."""
    try:
        n, vus = int(d.get("compteur") or 0), [int(p["etape"]) for p in d["plans"] if p.get("etape")]
    except (TypeError, ValueError):
        return 0
    return n if 3 <= n <= 5 and vus == sorted(vus) and set(vus) == set(range(1, n + 1)) else 0


def write(keyword: str, concept: dict, facts: dict, run, critique: str | None = None) -> dict:
    look = LOOKS[keyword]
    fix = f"\nCorrige impérativement :\n{critique}\n" if critique else ""
    fix += f"\nLONGUEUR : {limite_mots(look)} mots MAXIMUM au total (toutes les phrases additionnées).\n"
    faits = ""
    if base(keyword) in ("MOMENT", "DEBAT"):
        faits = (f"Faits vérifiés (SEULE matière autorisée pour les faits, chiffres et noms) : "
                 f"{json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}\n"
                 f"À ne pas affirmer : {facts.get('nuances', '')}")
    elif base(keyword) == "TACTIQUE" and facts.get("faits_verifies"):
        faits = (f"Faits vérifiés (les SEULS chiffres, scores et dates autorisés) : "
                 f"{json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}\n"
                 f"Mécanisme à expliquer, étape par étape (ne rien ajouter de contradictoire) : "
                 f"{json.dumps(facts.get('mecanisme', []), ensure_ascii=False)}\n"
                 f"Joueurs réels à placer sur le terrain, au bon poste (ne montre un numéro que s'il est donné ici) : "
                 f"{json.dumps(facts.get('composition', []), ensure_ascii=False)}\n"
                 f"Un joueur nommé ne fait QUE ce que ces faits et ce mécanisme disent de lui. Pour toute autre action, écris le rôle sans nom.\n"
                 f"À ne pas affirmer : {facts.get('nuances', '')}")
    if base(keyword) in ("FICTION", "DELIRE"):
        faits = "C'est une FICTION / PARODIE assumée.\n" + VRAIS_NOMS
    else:
        faits += "\n" + VRAIS_NOMS
    prompt = f"""Vidéo verticale « {concept['titre']} » ({keyword}). Principe : {concept.get('histoire', '')}
1re phrase proposée : {concept.get('premiere_phrase', '')}
{ANGLES[keyword]}
{faits}
{GUIDE}
{lessons()[0]}
{chr(10).join("- " + x for x in lessons()[1].get(keyword, []))}
{writer.recipe_guide()}
{niche.constructions() if sport(keyword) != "basket" else ""}
{_antennes() if sport(keyword) != "basket" else ""}
{schema(keyword)}
{COMPTEUR if veut_compteur(keyword, concept) else ""}
{consigne_triple(look) if veut_triple(keyword, concept) else ""}
{fix}
Écris la vidéo complète : 6 à 11 plans, chacun avec "texte" (la phrase dite par la voix pendant ce plan).
TEXTE À L'ÉCRAN (accroche et variantes) : "petit" puis "grand" se lisent SEULS, sans le son, et disent de quoi parle la vidéo. "petit" = la situation complète
(« 90th minute »), "grand" = ce qui cloche (« He's your brother »). Interdit : une phrase coupée en deux (« You want / THE HIGHLIGHT »), un mot vague (THIS, IT), une faute.
LÉGENDES : 1re ligne = les mots que les gens tapent dans la recherche (joueur, équipe, idée), en phrase naturelle. Puis une question.
TikTok ≤ 90 caractères : les mots de recherche puis une question à laquelle on répond en 3 mots. Instagram : une phrase drôle ou vraie où on reconnaît un coéquipier, sans demander de like ni de tag. YouTube : titre ≤ 50 caractères, mot-clé
au début, sans dévoiler la réponse. Hashtags : 3 ou 4, précis (joueur, équipe, sujet), jamais #fyp ni #viral. Rien de trompeur.
JSON : {{"accroches_testees":["5 premières phrases essayées"],"type_accroche":"question|paradoxe|chiffre|defi|erreur|enjeu",
"titre":"titre ≤ 60 car.","accroche":{{"petit":"2-4 mots","grand":"2-4 mots chocs","rester":"2-4 mots : la raison de regarder jusqu'au bout, tenue à la fin, sans la raconter"}},
"variantes":{{"tiktok":{{"petit":"2-4 mots","grand":"2-4 mots : le moment le plus fou, vu de l'intérieur"}},"instagram":{{"petit":"2-4 mots","grand":"2-4 mots : une situation où on reconnaît un ami"}}}},
"plans":[{{"texte":"…","type":"…", "...":"champs du plan"}}],
"youtube":{{"titre":"…","description":"2 phrases","hashtags":["#…"]}},"tiktok":{{"description":"…","hashtags":["#…"]}},
"instagram":{{"description":"…","hashtags":["#…"]}}}}"""
    return normalize(ask(prompt, run=run, temperature=0.85, timeout=240), look)


def normalize(d: dict, look: str) -> dict:
    ok_types = {"tableau": {"terrain", "liste", "texte"}, "neon": {"scene", "texte", "cartes"},
                "pixel": {"pixel", "cartes", "texte"}}[look]
    plans = []
    for p in d.get("plans") or []:
        if not isinstance(p, dict):
            continue
        txt = " ".join(str(p.get("texte") or "").split())
        if not txt:
            continue
        p["texte"] = txt[:240]
        if p.get("type") not in ok_types:
            p["type"] = {"tableau": "terrain", "neon": "scene", "pixel": "pixel"}[look]
        plans.append(p)
    d["plans"] = plans
    a = d.get("accroche") if isinstance(d.get("accroche"), dict) else {}
    d["accroche"] = {"petit": str(a.get("petit", ""))[:40], "grand": str(a.get("grand", ""))[:40], "rester": str(a.get("rester", ""))[:32]}
    d["narration"] = " ".join(p["texte"] for p in plans)
    d["compteur"], d["triple"] = compteur_valide(d), triple_valide(d, look)
    if not d["compteur"]:
        for p in plans:
            p.pop("etape", None)
    d["look"] = look
    return d


# ------------------------------------------------------------------ amélioration continue (sans intervention)


def _crit_path():
    from .core import DATA
    return DATA / "critiques_foot.json", DATA / "lecons_foot.json"


def remember_critique(keyword: str, script: dict, ed: dict, q: dict | None):
    """Chaque vidéo laisse une trace : critiques du juge, défauts de la QA. Sert aux leçons du lendemain."""
    from .core import read_json, write_json
    p, _ = _crit_path()
    L = read_json(p, [])
    L.append({"format": keyword, "titre": script.get("titre", ""), "accroche": (script.get("plans") or [{}])[0].get("texte", ""),
              "critique": (ed or {}).get("critique", "")[:600], "score": (q or {}).get("score"),
              "eliminatoire": (q or {}).get("eliminatoire", [])})
    write_json(p, L[-80:])


def lessons() -> str:
    from .core import read_json
    _, lp = _crit_path()
    d = read_json(lp, {})
    out = []
    if d.get("lecons"):
        out.append("LEÇONS APPRISES DES VIDÉOS PRÉCÉDENTES (à appliquer) :\n- " + "\n- ".join(d["lecons"][:12]))
    fmt = d.get("par_format") or {}
    return "\n".join(out), fmt


def lessons_update() -> str | None:
    """Chaque matin : 1 appel Gemini relit les critiques récentes + ce qui a marché (vues) et réécrit 8 à 12 règles
    concrètes d'écriture et de mise en scène, données ensuite au rédacteur. Les vidéos s'améliorent seules."""
    from .core import read_json, write_json
    from . import stats
    cp, lp = _crit_path()
    crit = read_json(cp, [])
    if len(crit) < 3:
        return None
    rec = stats.recipe() or {}
    d = ask(f"""Tu es le directeur artistique d'une chaîne foot et basket animée (formats : {', '.join(LOOKS)}).
Critiques du contrôle qualité sur les dernières vidéos : {json.dumps(crit[-40:], ensure_ascii=False)[:9000]}
Ce qui marche sur NOS comptes (vues, partages, commentaires) : {json.dumps(rec, ensure_ascii=False)[:3000]}
Écris 8 à 12 règles COURTES, concrètes et vérifiables pour que les prochaines vidéos soient meilleures (accroche,
rythme, clarté, chute, mise en scène des plans, choix de sujets). Garde ce qui marche, corrige ce qui revient
dans les critiques. Ajoute 1 à 3 conseils précis par format si utile.
JSON : {{"lecons":["…"],"par_format":{{"DELIRE":["…"]}}}}""", temperature=0.3, use_cache=False)
    if d.get("lecons"):
        write_json(lp, {"lecons": [str(x) for x in d["lecons"]][:12],
                        "par_format": {k: v for k, v in (d.get("par_format") or {}).items() if k in LOOKS}})
        return "ok"
    return None


def judge(keyword: str, script: dict, facts: dict, run) -> dict:
    b, sp = base(keyword), sport(keyword)
    regle = {
        "MOMENT": f"Faits vérifiés (seule vérité admise) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}\n"
                  "- affirmations_non_sourcees : phrases qui affirment un fait ABSENT des faits vérifiés.",
        "TACTIQUE": "- affirmations_non_sourcees : erreurs de tactique, de règle ou de vocabulaire (ce qu'un coach diplômé corrigerait), "
                    "joueur à un poste ou dans une équipe qui n'est pas la sienne à cette période, schéma qui contredit la phrase.\n"
                    f"Mécanisme vérifié : {json.dumps(facts.get('mecanisme', []), ensure_ascii=False)}\n"
                    "Un joueur NOMMÉ à qui le script prête une action absente des faits et du mécanisme = affirmation non sourcée.\n"
                    "Repère : l'équipe A attaque vers y=0, son gardien est donc normalement vers y=100 (foot).\n"
                    "- precision : scenario 13 MAXIMUM si une phrase clé pourrait décrire n'importe quelle équipe, ou si le spectateur "
                    "ne sait pas QUI bouge, OÙ est l'espace et POURQUOI le défenseur est piégé.",
        "DEBAT": f"Faits vérifiés (seule vérité admise) : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}\n"
                 "- affirmations_non_sourcees : chiffre ou fait ABSENT de ces faits. scenario 13 MAXIMUM si un camp est avantagé.",
        "MOTIVATION": "- affirmations_non_sourcees : statistiques ou études chiffrées inventées présentées comme vraies.",
        "REMISE": "- affirmations_non_sourcees : statistiques ou études chiffrées inventées présentées comme vraies.",
    }.get(b, "- affirmations_non_sourcees : [] (fiction).")
    if b == "TACTIQUE" and facts.get("faits_verifies"):
        regle += (f"\nFaits vérifiés : {json.dumps(facts.get('faits_verifies', []), ensure_ascii=False)}\n"
                  "  -> ajoute aux affirmations_non_sourcees tout chiffre, score ou date absent de ces faits.")
    e = ask(f"""Tu es le contrôleur qualité sans indulgence d'une chaîne {sp} ({keyword}).
Vidéo : {json.dumps([p['texte'] for p in script['plans']], ensure_ascii=False)}
Plans (ce qu'on voit) : {json.dumps([{k: v for k, v in p.items() if k != 'texte'} for p in script['plans']], ensure_ascii=False)[:16000]}
Évalue :
- accroche (0-20) : la 1re phrase et le visuel d'ouverture obligent-ils à rester ? Juge comme un inconnu qui fait défiler son fil sans le son :
  14 MAXIMUM si elle demande un contexte, si elle pourrait ouvrir n'importe quelle vidéo, si le texte à l'écran répète la voix ou s'il ne se passe rien au 1er plan.
- scenario (0-20) : clair, ça monte, relances, zéro remplissage, chute réussie, chaque plan montre ce qui est dit.
- originalite (0-5).
{regle}
{("- promesse_tenue (bool) : la 3e phrase promet « " + str(script.get("promesse") or script["plans"][2]["texte"])[:160] + " ». Les 2 derniers plans le montrent-ils vraiment ? Sinon false.") if script.get("triple") else ""}
- atteinte_personne_reelle (bool) : true si une vraie personne est diffamée, humiliée sur sa vie réelle, associée à
  un crime/drogue/dopage/paris/sexe/politique/guerre réelle, ou si on lui prête une fausse citation crédible.
  Une parodie absurde évidente (prime Ronaldo contre Méduse) n'est PAS une atteinte.
- orthographe_ok, contenu_interdit (bool), critique (précise, actionnable).
JSON : {{"accroche":0,"scenario":0,"originalite":0,"affirmations_non_sourcees":[],"atteinte_personne_reelle":false,
"orthographe_ok":true,"contenu_interdit":false,"critique":"…"}}""", run=run, temperature=0.2, use_cache=False, timeout=240)
    bad = e.get("affirmations_non_sourcees") or []
    if bad:
        e["critique"] = (e.get("critique", "") + " ; À CORRIGER : " + " | ".join(map(str, bad)))[:2500]
    if script.get("triple") and e.get("promesse_tenue") is False:       # une promesse trahie fait fuir : la vidéo ne passe pas ainsi
        e["scenario"] = max(0, int(e.get("scenario", 0) or 0) - 6)
        e["critique"] = (e.get("critique", "") + " ; PROMESSE NON TENUE : la fin doit montrer ce qu'annonce la 3e accroche, ou change la 3e accroche.")[:2500]
    if e.get("atteinte_personne_reelle"):
        e["contenu_interdit"] = True
        e["critique"] = e.get("critique", "") + " ; atteinte à une vraie personne : garde la parodie absurde, retire le reste."
    res = scriptlint.lint([p["texte"] for p in script["plans"]], "short")
    if res["graves"]:
        e["scenario"] = max(0, int(e.get("scenario", 0) or 0) - scriptlint.penalty(res))
        e["critique"] = (e.get("critique", "") + " ; RELECTURE : " + scriptlint.as_critique(res))[:2500]
    return e


# ------------------------------------------------------------------ minutage
def timeline(script: dict, words: list[dict], total: float) -> list[dict]:
    """Chaque plan commence quand la voix dit son premier mot."""
    counts = [len(p["texte"].split()) for p in script["plans"]]
    tot = max(1, sum(counts))
    ratio = len(words) / tot if words else 0
    out, cum = [], 0
    for i, (p, n) in enumerate(zip(script["plans"], counts)):
        k = min(len(words) - 1, int(round(cum * ratio))) if words else 0
        s = 0.0 if i == 0 else max(0.0, words[k]["s"] - 0.08) if words else total * cum / tot
        out.append({**p, "s": round(s, 3)})
        cum += n
    for a, b in zip(out, out[1:]):
        a["e"] = b["s"]
    if out:
        out[-1]["e"] = total
    return out


# ------------------------------------------------------------------ sons (générés : aucun droit)
def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _noise(n, rng):
    return rng.standard_normal(n).astype(np.float32)


def _lp(x, k):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, k, btype="low", fs=SR, output="sos"), x)


def _bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)


def sfx(plans: list[dict], look: str, total: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros(int((total + 1) * SR), np.float32)

    def put(sig, t, g):
        a = int(max(0, t) * SR)
        out[a:a + len(sig)] += (np.asarray(sig, np.float32) * g)[: max(0, len(out) - a)]

    def whoosh(d=0.32):
        n = int(d * SR)
        x = _bp(_noise(n, rng), 300, 3000) * np.sin(np.linspace(0, np.pi, n)) ** 2
        return x / (np.abs(x).max() + 1e-6)

    def boom():
        n = int(0.9 * SR)
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * (55 * np.exp(-t * 3) + 30) * t) * np.exp(-t * 4) + 0.3 * _lp(_noise(n, rng), 400) * np.exp(-t * 9)
        return x / (np.abs(x).max() + 1e-6)

    def kick():
        n = int(0.15 * SR)
        x = _lp(_noise(n, rng), 1200) * _env(n, 0.001, 0.03) + np.sin(2 * np.pi * 110 * np.arange(n) / SR) * _env(n, 0.001, 0.04)
        return x / (np.abs(x).max() + 1e-6)

    def crowd(d=2.2):
        n = int(d * SR)
        x = _bp(_noise(n, rng), 250, 2500) * np.minimum(1, np.arange(n) / (0.25 * SR)) * np.exp(-np.arange(n) / (1.4 * SR))
        return x / (np.abs(x).max() + 1e-6)

    def tick():
        n = int(0.06 * SR)
        return np.sin(2 * np.pi * 1800 * np.arange(n) / SR) * _env(n, 0.001, 0.012)

    def pop():
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * (400 + 900 * t / 0.12) * t) * _env(n, 0.002, 0.03)

    def sifflet():                                         # coup de sifflet d'arbitre : deux notes proches qui roulent
        n = int(0.42 * SR)
        t = np.arange(n) / SR
        x = (np.sin(2 * np.pi * 2350 * t) + np.sin(2 * np.pi * 2520 * t)) * (0.65 + 0.35 * np.sin(2 * np.pi * 38 * t)) + 0.15 * _bp(_noise(n, rng), 1800, 5000)
        x *= np.minimum(1, t / 0.012) * np.minimum(1, (0.42 - t) / 0.05)
        return x / (np.abs(x).max() + 1e-6)

    def sonnerie():
        n = int(0.9 * SR)
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * np.where((t * 12).astype(int) % 2 == 0, 880, 1108) * t) * ((t % 0.5) < 0.36) * 0.8

    def piece():
        n = int(0.7 * SR)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 3150 * t) + 0.6 * np.sin(2 * np.pi * 4720 * t)) * np.exp(-t * 7) * 0.6

    def fond(d, bas, haut):                                # ambiance d'un lieu, avec entrée et sortie douces
        n = int(d * SR)
        t = np.arange(n) / SR
        x = _bp(_noise(n, rng), bas, haut) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.45 * t + seed % 6))
        return x / (np.abs(x).max() + 1e-6) * np.minimum(1, t / 0.18) * np.minimum(1, np.maximum(0, d - t) / 0.18)

    siffle = -9.0
    for i, p in enumerate(plans):
        s, d = p["s"], max(0.3, p["e"] - p["s"])
        if look == "pixel" and p["type"] == "pixel" and s + d <= total + 0.5:
            dec, txt = str(p.get("decor") or ""), str(p.get("texte") or "").lower()
            if dec.startswith("stade"):
                put(fond(d, 250, 1600), s, 0.07)
            elif dec == "pluie":
                put(fond(d, 1500, 7000), s, 0.06)
            objets = {o.get("type") for o in p.get("objets") or [] if isinstance(o, dict)}
            if "telephone" in objets:
                put(sonnerie(), s + 0.1, 0.10)
            if "piece" in objets:
                put(piece(), s + 0.05, 0.16)
            if re.search(r"\b(whistle|penalty|free kick|full-time|half-time|kick-off)\b", txt) and dec.startswith(("stade", "pluie")) and s - siffle > 6:
                put(sifflet(), s + 0.05, 0.12)
                siffle = s
            for c in p.get("personnages") or []:
                if c.get("action") == "tombe" and c.get("vers") is not None:      # plongeon : souffle, puis le choc au sol
                    put(whoosh(0.4), s + 0.15 * d, 0.2)
                    put(kick(), s + 0.78 * d, 0.3)
                if c.get("action") == "celebre" and dec.startswith("stade") and not p.get("ballon"):
                    put(crowd(1.8), s + 0.05, 0.12)
                    break
        if i:
            put(whoosh(0.28 if look != "neon" else 0.45), s - 0.16, 0.16 if look == "tableau" else 0.22)
        if p.get("effet") == "impact":
            put(boom(), s, 0.5)
        if p["type"] == "texte":
            put(boom(), s, 0.32)
        if look == "tableau":
            for j, f in enumerate(p.get("fleches") or []):
                put(tick(), s + 0.12 + (f.get("delai") if isinstance(f.get("delai"), (int, float)) else j * 0.12) * d * 0.5, 0.25)
            if p.get("titre"):
                put(pop(), s + 0.05, 0.2)
        if look == "pixel":
            b = p.get("ballon") if isinstance(p.get("ballon"), dict) else None
            if b:
                tb = float(b.get("t", 0.35) or 0.35)
                t0 = s + (0.03 if p.get("coupe") else min(tb, 0.05) if i == 0 else tb) * d       # même règle que drawPixel : le son part avec le ballon
                put(kick(), t0, 0.55)
                if b.get("a") == "but" and not p.get("coupe"):       # rafale : coupé avant le but, on ne dit pas s'il rentre
                    put(crowd(), t0 + float(b.get("duree", 0.6) or 0.6), 0.35 if p.get("decor") == "stade" else 0.15)
            if p.get("ecran") or p["type"] == "cartes":
                put(pop(), s + 0.05, 0.3)
        if look == "neon":
            for o in p.get("objets") or []:
                if o.get("type") == "ballon" and o.get("vers"):
                    put(kick(), s + float(o.get("t", 0.3) or 0.3) * d, 0.5)
    return out[: int(total * SR)]


def _wav(path: Path, x: np.ndarray):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(x, -32767, 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ production
def humeur(keyword: str, look: str, variante: str = "") -> str:
    """Musique selon l'histoire et la plateforme : malicieuse pour l'humour et les anecdotes, plus émotive sur Instagram pour les histoires, qui pousse pour la motivation."""
    k = base(keyword)
    if k == "DELIRE":
        return "malice"
    if k == "LEGENDE":
        return "elan" if variante == "instagram" else "malice"
    if k == "FICTION":
        return "doux" if variante != "tiktok" else "elan"
    return "elan" if look == "neon" else MOOD[look]


def _voix_rapide(voice: dict, tempo: float, d: Path, tag: str) -> dict:
    """La même voix, un peu plus vite (hauteur inchangée) : aucune nouvelle synthèse à payer."""
    out = d / f"{tag}.voix.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice["audio"]), "-af", f"atempo={tempo}", str(out)], check=True)
    return {**voice, "audio": str(out), "duration": float(voice["duration"]) / tempo, "words": [{**w, "s": w["s"] / tempo, "e": w["e"] / tempo} for w in voice["words"]]}


def _eclat(plans: list[dict], duree: float = 0.9) -> list[dict]:
    """TikTok : la vidéo s'ouvre sur un visage du milieu de l'histoire (surprise, colère…) avant de revenir au début. Jamais le dernier plan : la chute reste cachée."""
    if len(plans) < 5 or plans[0].get("gros_plan") or plans[0]["e"] - plans[0]["s"] < duree + 0.8:
        return plans
    forts = [p for p in plans[1:] if p.get("gros_plan") and p.get("eclat")] or [p for p in plans[2:-1] if p.get("gros_plan")]      # « eclat » : choisi à la main
    if not forts:
        return plans
    p = max(forts, key=lambda x: (x["gros_plan"].get("expression") or "neutre") != "neutre")
    return [{**p, "s": 0.0, "e": duree, "effet": "impact"}, {**plans[0], "s": duree}] + plans[1:]


def declinaisons(run: Run, keyword: str, script: dict, seed: int, base_: dict) -> dict:
    """Une vidéo par plateforme à partir d'une seule voix : accroche, rythme, ouverture, musique et mouvements de caméra changent. Un raté = la version de base, jamais un créneau perdu."""
    out = {}
    for i, (p, v) in enumerate((FC.get("declinaisons") or {}).items(), 1):
        try:
            v = dict(v or {})
            if t := evolue.choisir(p, "tempo", run.id):           # vitesse de la voix : réglée par les résultats (usine/evolue.py)
                v["tempo"] = float(t)
            if o := evolue.choisir(p, "ouverture", run.id):
                v["eclat"] = o if o in ("visage", "rafale") else ""
            if p == "instagram" and evolue.choisir(p, "musique", run.id, "maison") == "moment":      # une musique qui monte sur Instagram, au lieu de la nôtre
                from .buffer_api import choisir_musique
                v["musique"] = choisir_musique(base_["duration"])
            s_, vx = script, base_["voix"]
            if v.get("langue") == "fr" and (sf := francais.version(run, script)):
                look = LOOKS[keyword]
                try:
                    vx, s_ = francais.voix(run, sf, VOIX[look], FC.get("debit", {}).get(look, "+4%")), sf
                except Exception as e:
                    log.warning("Voix française impossible, anglais gardé : %s", e)
            x = produce(run, keyword, s_, seed + 101 * i, vx, variante=p, reglage=v)
            x["script"] = s_
            x["musique"] = v.get("musique")
            q = evaluate(x, {"accroche": 20, "scenario": 20, "originalite": 5}, keyword, run.d.get("facts") or {})
            if q["score"] < 95 or [e for e in q["eliminatoire"] if "vérifiée" not in e]:
                raise RuntimeError(f"contrôle {q['score']} {q['eliminatoire']} {q['details']}")
            out[p] = x
        except Exception as e:
            log.warning("Version %s ratée, version de base gardée : %s", p, e)
    return out


def _force(p: dict) -> tuple[float, str]:
    """À quel point un plan pixel accroche sans un mot : (points, famille)."""
    if p.get("type", "pixel") != "pixel":
        return 0, ""
    if g := p.get("gros_plan"):
        return {"choc": 3, "colere": 2.8, "pleure": 2.4, "triste": 1.6, "sourire": 1.6}.get(g.get("expression"), 1), "visage"
    acts = [c.get("action") for c in p.get("personnages") or []]
    if "tir" in acts and p.get("ballon"):
        return 3 + 0.4 * ("tombe" in acts), "tir"
    if any(o.get("type") in ("rouge", "trophee", "voiture", "chien") for o in p.get("objets") or []):
        return 2.6, "objet"
    if "tombe" in acts:
        return 2.5, "chute"
    if {"saute", "dispute", "celebre"} & set(acts):
        return 2.2 + 0.05 * min(12, len(acts)), "fete"
    return (1.2 if any(c.get("vers") is not None for c in p.get("personnages") or []) else 0.3), "autre"


def _rafale(plans: list[dict], coup: float = 0.55) -> list[dict]:
    """TikTok : les 3 images les plus fortes de l'histoire en 1,7 s, puis le début. La chute (2 derniers plans) reste cachée. La voix, elle, démarre tout de suite."""
    fin = round(3 * coup, 3)
    if len(plans) < 6:
        return plans
    # 1er plan trop court pour survivre à la rafale : il en devient le premier coup, et l'histoire reprend au 2e
    court = plans[0]["e"] - fin < 0.6
    suite = plans[1:] if court else plans
    if suite[0]["e"] - fin < 0.6:
        return plans
    note = sorted(((*_force(p), -i, p) for i, p in enumerate(plans[2:-2] if court else plans[1:-2], 1)), key=lambda x: (-x[0], -x[2]))
    pris, vus = ([plans[0]] if court else []), set()
    for f, fam, _, p in note:                              # d'abord trois images de familles différentes…
        if f >= 1.5 and fam not in vus and len(pris) < 3:
            pris.append(p)
            vus.add(fam)
    for f, _, _, p in note:                                # …puis on complète avec les suivantes
        if f >= 0.25 and len(pris) < 3 and not any(p is q for q in pris):
            pris.append(p)
    if len(pris) == 2 and not court:
        pris.insert(0, plans[0])
    if len(pris) < 3:
        return plans
    pris = [{**p, "ballon": {**p["ballon"], "duree": max(0.7, float(p["ballon"].get("duree", 0.6) or 0.6))}} if isinstance(p.get("ballon"), dict) else p for p in pris]
    out = [{**p, "s": round(i * coup, 3), "e": round((i + 1) * coup, 3), "effet": "impact", "coupe": True, "etape": None} for i, p in enumerate(pris)]
    return out + [{**suite[0], "s": fin}] + suite[1:]


def essais_faits(p: str, v: dict) -> dict:
    """Ce que la vidéo contient VRAIMENT (un visage demandé mais absent de l'histoire compte comme un début sur la scène)."""
    faits = {"ouverture": "rafale" if v.get("rafale") else "visage" if v.get("ouverture_visage") else "scène", "bandeau": v.get("bandeau") or "avec", "lumiere": "projecteur" if v.get("lumiere") else "plate", "tempo": str(v.get("tempo", 1.0)), "musique": "moment" if v.get("musique") else "maison"}
    return {k: faits[k] for k in evolue._reglages().get(p) or {} if k in faits}


def produce(run: Run, keyword: str, script: dict, seed: int, voice: dict | None = None, variante: str = "", reglage: dict | None = None) -> dict:
    from .voice import narrate
    look = LOOKS[keyword]
    W, H, fps = CFG["video"]["largeur"], CFG["video"]["hauteur"], FC.get("fps", 30)
    tag = f"foot-{keyword.lower()}-{fingerprint(script['narration'])}"
    if voice is None:
        run.step("voix")
        voix = FC.get("voix_edge", {}).get(look) or CFG["voix"]["liste"][0]
        voice = narrate(script["narration"], voix, FC.get("debit", {}).get(look, "+4%"), run.dir, tag, consigne=VOIX_BASKET if look == "tableau" and sport(keyword) == "basket" else VOIX[look])
    origine, reglage = voice, dict(reglage or {})
    if variante:
        tag += f"-{variante}"
        if (tempo := float(reglage.get("tempo", 1))) != 1 and float(voice["duration"]) / tempo >= 14:      # déjà très court : on n'accélère pas
            voice = _voix_rapide(voice, tempo, run.dir, tag)
            reglage["tempo_fait"] = tempo
        script = {**script, "accroche": {**script["accroche"], **{k: v for k, v in ((script.get("variantes") or {}).get(variante) or {}).items() if k in ("petit", "grand", "rester") and v}}}
    total = float(voice["duration"]) + 0.45                # fin sèche : la vidéo repart en boucle sans blanc
    words = [dict(w) for w in voice["words"]]
    toks = script["narration"].split()
    if len(toks) == len(words):                      # remet la ponctuation (coupe des sous-titres en fin de phrase)
        for w, tk in zip(words, toks):
            w["w"] = tk
    plans = timeline(script, words, total)
    if reglage.get("eclat"):
        n0 = len(plans)
        if reglage["eclat"] == "rafale" and look == "pixel":
            plans = _rafale(plans)
        rafale = len(plans) > n0
        plans = plans if rafale else _eclat(plans)
        reglage = {**reglage, "fait": len(plans) > n0, "rafale": rafale}
    # triple accroche à l'écran : la situation, le choc, la raison de rester. TikTok : un coup par image de la rafale.
    a, coupes = script["accroche"], [p for p in plans if p.get("coupe")]
    hook_d = 1.5 if a.get("grand") else 0
    if hook_d and a.get("rester"):
        if len(coupes) == 3:
            hook_d = round(plans[3]["s"], 3)
            a = {**a, "coups": [[coupes[0]["s"], a.get("petit") or a["grand"]], [coupes[1]["s"], a["grand"]], [coupes[2]["s"], a["rester"]]]}
        elif reglage.get("nerveux"):                       # pas de rafale possible (tableau, histoire très courte) : les trois textes frappent quand même
            a, hook_d = {**a, "coups": [[0, a.get("petit") or a["grand"]], [0.6, a["grand"]], [1.2, a["rester"]]]}, 1.9
        else:
            a, hook_d = {**a, "relance": 1.45}, 2.55
    plan = {"look": look, "seed": seed, "plans": plans, "words": words, "ambiance": reglage.get("ambiance", ""), "nerveux": bool(reglage.get("nerveux")), "lumiere": bool(reglage.get("lumiere")),
            "accroche": {**a, "duree": hook_d} if hook_d else None, "sigle": script.get("sigle") or SIGLE.get(keyword, ""), "titre": script["accroche"].get("grand") or script.get("titre", ""),
            "compteur": script.get("compteur") or 0, "sport": sport(keyword), "equipes": script.get("equipes") if isinstance(script.get("equipes"), dict) else None}
    spath = run.dir / f"{tag}.sfx.wav"
    _wav(spath, sfx(plans, look, total, seed) * 32767 * 0.5)
    from .music import for_theme
    mus = for_theme(keyword, total + 1, run.dir, seed % 7, mood=humeur(keyword, look, variante))
    out = run.dir / f"{tag}.mp4"
    vc = CFG["video"]
    if reglage.get("musique"):                              # la piste est ajoutée par Instagram à la publication : pas deux musiques à la fois
        _wav(run.dir / "silence.wav", np.zeros(SR * 2, np.float32))
        mus = run.dir / "silence.wav"
    run.step(f"rendu {look}")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
           "-i", voice["audio"], "-i", str(spath), "-stream_loop", "-1", "-i", str(mus),
           "-filter_complex",
           f"[0:v]noise=alls=3:allf=t,format=yuv420p[v];"
           f"[1:a]aresample={SR},apad=pad_dur=1,asplit=2[vo][vs];"
           f"[3:a]aresample={SR},volume={vc['volume_musique_db'] + (0 if look == 'tableau' else 3)}dB,atrim=0:{total}[mu0];"
           f"[mu0][vs]sidechaincompress=threshold=0.02:ratio=5:attack=30:release=500[mu];"
           f"[vo][2:a][mu]amix=inputs=3:duration=first:normalize=0,afade=t=out:st={total - 0.25}:d=0.25,"
           f"loudnorm=I=-14:TP=-1.5:LRA=11[a]",
           "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", str(vc["crf"]), "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fr in studio.render_frames(plan, total, W, H, fps, PAGE):
            proc.stdin.write(fr)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg foot code {rc}")
    return {"path": str(out), "duration": total, "moteur_voix": voice.get("moteur", "aucun"), "plans": len(plans),
            "look": look, "ouverture_visage": bool(reglage.get("fait")) and not reglage.get("rafale"), "rafale": bool(reglage.get("rafale")), "lumiere": bool(reglage.get("lumiere")) and look == "pixel", "tempo": reglage.get("tempo_fait", 1.0), "voix": origine, "accroche": script["accroche"].get("grand", "")}


def evaluate(video: dict, editorial: dict, keyword: str, facts: dict) -> dict:
    det, elim = {}, []
    info = probe(video["path"])
    if not info:
        return {"score": 0, "details": {}, "eliminatoire": ["vidéo corrompue"], "decision": "refus", "critique": ""}
    if video["moteur_voix"] == "aucun":
        elim.append("voix absente (mode hors-ligne)")
    dur = float(info["format"]["duration"])
    blk = black_seconds(video["path"])
    det["visuel"] = 15 - (6 if blk > 0.5 and video["look"] != "neon" else 0) - (4 if video["plans"] < 5 else 0)
    lufs, _ = loudness(video["path"])
    det["audio"] = 15 - (5 if not -17 <= lufs <= -11 else 0) - (15 if video["moteur_voix"] == "aucun" else 0)
    lo, hi = (facts or {}).get("duree") or FC.get("duree", [30, 62])                # série « One Match » : environ une minute
    det["montage"] = 15 - (6 if not lo <= dur <= hi else 0) - (3 if dur / max(1, video["plans"]) > 4.5 else 0)
    det["sous_titres"] = 10
    e = editorial or {}
    det["accroche"] = int(min(20, max(0, e.get("accroche", 0))))
    det["scenario"] = int(min(20, max(0, e.get("scenario", 0))))
    det["originalite"] = int(min(5, max(0, e.get("originalite", 0))))
    if e.get("contenu_interdit"):
        elim.append("contenu interdit")
    if e.get("affirmations_non_sourcees") and base(keyword) in SOURCES_REQUISES:
        elim.append("affirmation non vérifiée")
    if base(keyword) in ("MOMENT", "DEBAT", "LEGENDE") and not facts.get("sources"):
        elim.append("information non vérifiée")
    det["mesures"] = {"duree_s": round(dur, 1), "lufs": lufs, "noir_s": blk}
    score = sum(det[k] for k in ("accroche", "scenario", "visuel", "audio", "montage", "sous_titres", "originalite"))
    q = CFG["qualite"]
    decision = "refus" if elim or score < q["seuil_correction"] else ("corriger" if score < q["seuil_publication"] else "publier")
    return {"score": score, "details": det, "eliminatoire": elim, "decision": decision, "critique": e.get("critique", "")}


# ------------------------------------------------------------------ orchestration
def choose_format() -> str:
    from . import stats
    cands = [k for k in THEMES if k in LOOKS]
    try:
        return stats.choose_theme(cands)
    except Exception:
        return random.choice(cands)


def format_for(sujet: str, run) -> str:
    """IDEE <sujet> : le système choisit le meilleur format pour l'idée."""
    d = ask(f"""Idée de vidéo foot ou basket : « {sujet} ». Choisis LE format qui la rendra la plus virale :
TACTIQUE (explication tactique en pions), MOMENT (vrai moment/match décortiqué), MOTIVATION, REMISE (remise en
question), FICTION (histoire émouvante de joueur), DELIRE (histoire absurde et drôle).
Si l'idée parle de BASKET, choisis parmi : BASKET (analyse de jeu), BDEBAT (débat, comparaison), BWHATIF (et si…), BMOTIVATION,
BREMISE (remise en question).
JSON : {{"format":"…","raison":"…"}}""", run=run, temperature=0.2, leger=True)
    f = str(d.get("format", "")).upper()
    return f if f in LOOKS else "DELIRE"


def part_basket() -> float:
    """Part du basket, à 0 pendant la pause (`basket_pause_jusqu_au`)."""
    import datetime as dt
    if dt.date.today().isoformat() < str(FC.get("basket_pause_jusqu_au") or ""):
        return 0.0
    return float(FC.get("part_basket", 0.3))


def rotation_pick(heure: str | None = None) -> str:
    """Créneau automatique. Sur une fenêtre glissante de 10 vidéos auto (2 jours), chaque format passe au moins une
    fois : un format absent des 9 dernières est prioritaire (le plus ancien d'abord). Sinon, tirage de Thompson sur
    les notes réelles (vues relatives + partages/enregistrements/commentaires) : ce qui marche revient plus souvent,
    le reste continue d'être testé (personne n'est perdu, on peut gagner un nouveau public)."""
    from .core import all_runs
    from . import stats
    fen = int(FC.get("rotation_fenetre", 10))
    auto = [r for r in all_runs() if r.get("foot") and r.get("auto") and r.get("keyword") in LOOKS]
    # part du basket (30 %) comptée sur les vidéos réellement envoyées, jamais deux basket trop proches
    postees = [sport(r["keyword"]) for r in auto if r.get("status") == "stock" or any(v.get("statut") for v in (r.get("videos") or {}).values())]
    quota = round(fen * part_basket())
    sp = "basket" if postees[-(fen - 1):].count("basket") < quota and "basket" not in postees[-2:] else "foot"
    cands = equilibre.formats([k for k in THEMES if k in LOOKS and sport(k) == sp], heure)       # une vidéo pour les vues, une solide
    if sp == "foot":                                     # vrai football (joueurs et matchs réels) : part visée sur les vidéos envoyées, jamais deux essais réels de suite
        reels = [k for k in cands if base(k) in ("TACTIQUE", "MOMENT")]
        envoyees = [r["keyword"] in reels for r in auto if r.get("status") == "stock" or any(v.get("statut") for v in (r.get("videos") or {}).values())][-8:]
        dernier = next((r for r in reversed(auto) if not r.get("serie")), None)
        if reels and sum(envoyees) < 8 * float(FC.get("part_reel", 0)) and not (dernier and dernier["keyword"] in reels):
            vus = [r["keyword"] for r in auto if r["keyword"] in reels and not r.get("serie")]
            return min(reels, key=lambda k: max([i for i, x in enumerate(vus) if x == k], default=-1))
        if dernier and dernier["keyword"] in reels and FC.get("part_reel"):
            cands = [k for k in cands if k not in reels] or cands
    recent = [r["keyword"] for r in auto if sport(r["keyword"]) == sp][-(fen - 1 if sp == "foot" else 7):]
    # formats que le public balaie (relevé YouTube Studio) : une fois sur deux fenêtres au lieu d'une, sans jamais disparaître
    rares = set(FC.get("formats_rares") or [])
    longs = [r["keyword"] for r in auto][-2 * fen:]
    missing = [k for k in cands if k not in (longs if k in rares else recent)]
    if missing:
        last = {k: max([i for i, r in enumerate(auto) if r["keyword"] == k], default=-1) for k in missing}
        return min(missing, key=lambda k: last[k])
    return stats.choose_theme(cands)


def run_foot(keyword: str, test: bool = False, resume: Run | None = None, sujet: str | None = None,
             auto: bool = False, heure: str | None = None, ecrire: bool = False) -> Run:
    """ecrire=True : s'arrête une fois le script validé (statut « stock ») ; la vidéo sera fabriquée au moment du créneau."""
    from .pipeline import record_publication
    from .publish import publish
    sujet = sujet or (resume.d.get("sujet") if resume else None)
    run = resume or Run.new(keyword if keyword in LOOKS else "IDEE", test)
    if keyword not in LOOKS:
        keyword = format_for(sujet, run) if sujet else choose_format()
    run.d.update(status="running", keyword=keyword, foot=True, sujet=sujet, auto=auto or run.d.get("auto", False), heure=heure or run.d.get("heure"))
    if not ecrire:
        notify.send(f"▶️ {'TEST ' if test else ''}{keyword}{f' « {sujet} »' if sujet else ''} lancé ({run.id})")
    CFG["llm"]["max_appels_par_video"] = max(CFG["llm"]["max_appels_par_video"], 16)
    try:
        if not run.d.get("concept"):
            run.step("concepts")
            b = base(keyword)
            for c in plan_concepts(keyword, run, sujet)[:4]:
                f = {}
                if b in SOURCES_REQUISES:
                    run.step("vérification des faits")
                    f = analyse_facts(c, run, sport(keyword), b) if b in ("TACTIQUE", "DEBAT") else writer.fact_check(c, run)
                    ok = f.get("verdict") in ("vrai", "partiellement_vrai") and f.get("faits_verifies") \
                        and (b not in ("TACTIQUE", "DEBAT") or len(f.get("mecanisme") or []) >= 3)
                    if not ok and not (sujet and b == "TACTIQUE"):
                        continue
                    if not ok:                   # ton sujet : le mécanisme reste expliquable, sans aucun chiffre
                        f = {**f, "faits_verifies": [], "sources": []}
                c["fingerprint"] = fingerprint(c["titre"])
                run.d["concept"], run.d["facts"] = c, f
                run.save()
                break
            else:
                raise LLMError("Aucun concept n'a passé la vérification.")
        concept, facts = run.d["concept"], run.d.get("facts") or {}
        critique, script, ed, reprises = None, None, {}, 0
        tours = int(FC.get("tours", 4))
        pret = run.d.get("pret")                           # script déjà écrit et jugé à 9 h : aucun appel à l'IA ici
        if pret:
            script, ed = run.d["script"], pret["ed"]
        for r in range(0 if pret else tours):
            run.step(f"script (tour {r + 1})")
            script = write(keyword, concept, facts, run, critique)
            if len(script["plans"]) < 5:
                critique = "Il faut 6 à 11 plans, chacun avec sa phrase."
                continue
            long = trop_long(keyword, script)
            if long and r < tours - 1:
                critique = "\n".join(x for x in (critique, long) if x)
                continue
            molle = accroche.consigne(script["plans"][0].get("texte", ""), premieres_phrases()) if reprises < 2 else None
            if (e_ := accroche.ecran(script.get("accroche"))) and reprises < 2:
                molle = "\n".join(x for x in (molle, "TEXTE À L'ÉCRAN À RÉÉCRIRE : " + " ; ".join(e_)) if x)
            if not molle and reprises < 2 and veut_triple(keyword, concept):
                molle = defaut_triple(script, LOOKS[keyword])
            if molle and r < tours - 1:                    # accroche faible ou déjà vue : réécrite avant de payer le juge, 2 fois au plus
                reprises += 1
                critique = "\n".join(x for x in (critique, molle) if x)
                continue
            soucis = terrain.controle(script, sport(keyword)) if LOOKS[keyword] == "tableau" else []
            if base(keyword) in SOURCES_REQUISES and facts.get("faits_verifies"):       # chiffres absents des faits : repérés sans IA
                from .longfoot import nombres
                preuve = nombres(json.dumps([facts.get("faits_verifies"), facts.get("composition"), concept.get("titre")], ensure_ascii=False))
                faux = [n for n in sorted(nombres(script["narration"]) - preuve) if not (n.isdigit() and int(n) <= 11)]
                if faux:
                    soucis = soucis + [f"nombre absent des faits vérifiés, à supprimer : {n}" for n in faux[:5]]
            if soucis and r < tours - 1:      # corrigé avant de payer un appel au juge
                critique = "\n".join([critique or "", "INCOHÉRENCES : " + " | ".join(soucis)]).strip()
                continue
            ed = judge(keyword, script, facts, run)
            if soucis:
                ed["scenario"] = max(0, int(ed.get("scenario", 0) or 0) - min(3, len(soucis)))
            if not ed.get("contenu_interdit") and not (ed.get("affirmations_non_sourcees") and base(keyword) in SOURCES_REQUISES) \
                    and ed.get("accroche", 0) + ed.get("scenario", 0) + ed.get("originalite", 0) >= 36:
                break
            critique = ed.get("critique", "")
        run.d["script"] = script
        # déjà condamnée par les faits ou la note : inutile de fabriquer 10 min de vidéo, on passe à un autre sujet
        plafond = 55 + sum(int(ed.get(k, 0) or 0) for k in ("accroche", "scenario", "originalite"))
        non_source = ed.get("affirmations_non_sourcees") if base(keyword) in SOURCES_REQUISES else None
        if run.d.get("auto") and not sujet and (non_source or ed.get("contenu_interdit") or plafond < (run.d.get("secours") or CFG["qualite"]["seuil_publication"])):
            remember_critique(keyword, script, ed, {"score": plafond, "eliminatoire": ["affirmation non vérifiée"] if non_source else []})
            run.d["status"] = "done"
            run.d["essai"] = {"ed": ed, "note": plafond, "sain": not non_source and not ed.get("contenu_interdit")}
            run.d["refus"] = f"{plafond}/100 au mieux" + (f", non prouvé : {non_source}" if non_source else "")
            run.save()
            log.info("Refusée avant rendu : %s", run.d["refus"])
            return run
        if ecrire:
            run.d["pret"], run.d["status"] = {"ed": ed, "note": plafond}, "stock"
            run.step("script prêt")
            return run
        graine = random.randint(1, 10**6)
        # YouTube : début sur un visage ou sur trois images fortes, réglé par les résultats (usine/evolue.py)
        ouv = evolue.choisir("youtube", "ouverture", run.id)
        video = produce(run, keyword, script, graine, reglage={"eclat": ouv if ouv in ("visage", "rafale") else "", "lumiere": evolue.choisir("youtube", "lumiere", run.id, "projecteur") == "projecteur"})
        q = evaluate(video, ed, keyword, facts)
        if run.d.get("secours") and q["decision"] == "corriger" and not q["eliminatoire"] and q["score"] >= run.d["secours"]:
            q["decision"] = "publier"                          # filet : créneau sinon vide (voir _filet)
        vu = soin.regard(video, script, run)                # l'IA regarde la vidéo finie, comme un spectateur
        run.d["regard"] = vu
        if vu["graves"]:
            q["decision"] = "corriger" if q["decision"] == "publier" else q["decision"]
            q["critique"] = (q.get("critique") or "") + " ; IMAGE : " + " | ".join(vu["graves"])
        elif vu["conseils"]:
            ed["critique"] = (ed.get("critique") or "")[:420] + " ; IMAGE : " + " | ".join(vu["conseils"])
        try:
            soin.regler(LOOKS[keyword], len(script["narration"].split()), video["duration"])
        except Exception as e:
            log.warning("réglage : %s", e)
        try:
            remember_critique(keyword, script, ed, q)
        except Exception as e:
            log.warning("critique non enregistrée : %s", e)
        mention = "Fictional story, animated with code. Voice generated with AI." if keyword in ("FICTION", "DELIRE") \
            else "Hypothetical story, animated with code. Voice generated with AI." if keyword == "BWHATIF" \
            else "Animated with code. Voice generated with AI."
        versions = declinaisons(run, keyword, script, graine, video) if q["decision"] == "publier" else {}
        src = facts.get("sources") or []
        for p in [p for p in ("youtube", "tiktok", "instagram") if CFG["plateformes"][p].get("actif", True)]:
            vp = versions.get(p) or video
            sp = vp.get("script") or script                    # TikTok peut avoir son propre texte, en français
            fr = sp.get("langue") == "fr"
            pm = sp.get(p) or {}
            meta = {"titre": pm.get("titre") or sp.get("titre", ""), "langue": "fr" if fr else "en",
                    "description": francais.legende(pm.get("description") or "", run.d.get("serie") or "", mention.startswith(("Fictional", "Hypothetical"))) if fr
                    else croissance.legende(p, pm.get("description") or "", run.id, run.d.get("serie") or "", [x["url"] for x in src], mention),
                    "hashtags": pm.get("hashtags") or [], "serie": run.d.get("serie") or "",
                    "premier_commentaire": croissance.pub_film(croissance.commentaire(run.id, sport(keyword), script.get("question") or "")) if p == "youtube" else "",
                    **({"musique": vp["musique"]} if vp.get("musique") else {})}
            if p == "youtube":
                vp = {**vp, "bandeau": evolue.choisir("youtube", "bandeau", run.id, "question")}
            run.d["videos"][p] = {"path": vp["path"] if vp.get("bandeau") == "sans" else croissance.badge(vp["path"], p, vp["duration"], run.id, sp.get("question") or "", LOOKS[keyword], "fr" if fr else "en"), "duration": vp["duration"], "qa": q, "decision": q["decision"],
                                  "meta": meta, "accroche": vp.get("accroche") or sp["accroche"].get("grand", ""), "format": "short", "version": p if p in versions else "base", "langue": "fr" if fr else "en",
                                  "musique": (vp.get("musique") or {}).get("title") or "maison",
                                  "ouverture": "rafale" if vp.get("rafale") else "visage" if (vp.get("ouverture_visage")) else "scène",
                                  "essais": essais_faits(p, vp),
                                  "type_accroche": script.get("type_accroche") or keyword, "sujet": concept["titre"]}
        run.save()
        if not test and q["decision"] == "publier":
            run.step("publication")
            for p, v in run.d["videos"].items():
                if p == "tiktok" and auto and (d_tt := demarrage.decision(run.d)) != "publier":
                    v["statut"], v["kit_appli"] = demarrage.RETENUE, d_tt == "kit"
                    demarrage.une_de_moins()
                    run.save()
                    continue
                meta = {**v["meta"], "format": "short",
                        "hashtags": list(dict.fromkeys(v["meta"]["hashtags"][:3]
                                                      + (["#foot", "#footballtiktok"] if v.get("langue") == "fr" else ["#basketball", "#nba"] if sport(keyword) == "basket"
                                                         else CFG["publication"]["hashtags_fixes"])))[:5]}   # Instagram : 5 maximum
                if heure:                                 # créneau auto : en ligne pile à l'heure prévue
                    import datetime as _dt
                    try:
                        t = _dt.datetime.fromisoformat(heure)
                        if t > _dt.datetime.now(t.tzinfo) + _dt.timedelta(minutes=3):
                            meta["programmer"] = t.isoformat()
                    except ValueError:
                        pass
                record_publication(v, publish(p, Path(v["path"]), meta, key=v.setdefault("cle_publication", str(uuid.uuid4()))))
                run.save()
        run.d["status"] = "done"
    except Stopped as e:
        run.d["status"] = "stopped"
        run.error(str(e))
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
        log.exception("FOOT en échec")
    run.save()
    if not ecrire:
        notify.report(run)
    return run


def creneaux_a_ecrire() -> list[str]:
    """Créneaux des 24 h à venir, pas encore lancés et sans script en réserve (mêmes heures ISO que auto_slots)."""
    import datetime as dt
    from zoneinfo import ZoneInfo
    from .core import DATA, all_runs, read_json
    tz = ZoneInfo(CFG["publication"].get("fuseau", "Europe/Paris"))
    now = dt.datetime.now(tz)
    faits = set(read_json(DATA / "creneaux.json", {}).get("faits", []))
    pris = {r.get("heure") for r in all_runs() if r.get("status") == "stock"}
    out = []
    for j in (now.date(), now.date() + dt.timedelta(days=1)):
        for hm in FC.get("creneaux") or []:
            h, m = (int(x) for x in hm.split(":"))
            t = dt.datetime(j.year, j.month, j.day, h, m, tzinfo=tz)
            if now + dt.timedelta(minutes=40) < t < now + dt.timedelta(hours=24) and t.strftime("%Y-%m-%d %H:%M") not in faits and t.isoformat() not in pris:
                out.append(t.isoformat())
    return sorted(out)


SERIES = ROOT / "scripts_series"


def _serie(nom: str) -> dict:
    from .core import read_json
    return read_json(SERIES / f"{nom}.json", {})


def episodes_restants(nom: str = "what_do_you_do", jour: str | None = None) -> list[dict]:
    """Épisodes d'une série jamais envoyés ni refusés après montage. Écrits et vérifiés à la main.
    Un épisode lié à l'actualité a une fenêtre (« de », « a ») : il passe devant les autres pendant ces jours-là, et jamais en dehors."""
    import datetime as dt
    from .core import all_runs
    vus = {r.get("episode") for r in all_runs() if r.get("episode") and r.get("status") != "failed"}
    j = (jour or dt.date.today().isoformat())[:10]
    L = [e for e in _serie(nom).get("episodes", []) if e["id"] not in vus and (not e.get("de") or e["de"] <= j <= e.get("a", "9999"))]
    return sorted(L, key=lambda e: e.get("a") or "9999")                       # la fenêtre qui se ferme en premier d'abord ; sinon l'ordre écrit


def series_du_creneau(heure: str | None) -> list[str]:
    """Séries prévues à cette heure, la moins avancée d'abord : elles alternent d'un jour à l'autre."""
    import datetime as dt
    hm = dt.datetime.fromisoformat(heure).strftime("%H:%M") if heure else ""
    noms = (FC.get("series") or {}).get(hm) or []
    from .core import all_runs
    dernier = {}
    for i, r in enumerate(all_runs()):
        if r.get("serie") and r.get("status") != "failed":
            dernier[r["serie"]] = i
    # alternance : après une vidéo « pour les vues », une vidéo solide pour la monétisation, et inversement
    if noms and (veut := equilibre.attendu(heure)):
        bon = [n for n in noms if equilibre.role_de(_serie(n).get("nom", "")) == veut and episodes_restants(n, heure)]
        if not bon and veut == "solide":
            bon = [n for n in (FC.get("equilibre") or {}).get("secours") or [] if episodes_restants(n, heure)][:1]
        noms = bon or noms
    # la moins récente d'abord ; un épisode d'actualité passe devant
    L = sorted((n for n in noms if episodes_restants(n, heure)),
               key=lambda n: (not episodes_restants(n, heure)[0].get("de"), dernier.get(_serie(n).get("nom"), -1), noms.index(n)))
    if L and not episodes_restants(L[0], heure)[0].get("de"):              # rien d'actualité : la série qui marche le mieux sort plus souvent
        L = evolue.classer_series(L, heure or "", {n: _serie(n).get("nom", n) for n in L})
    return L


def essai_labo(heure: str | None, ecrire: bool = False) -> Run | None:
    """Créneau du labo : la recette qui explose ailleurs, essayée chez nous avec une histoire inventée (usine/labo.py). None = rien à essayer."""
    from . import labo
    r = labo.recette("mirabilium") if labo.heure_foot(heure) else None
    if not r:
        return None
    run = run_foot("DELIRE", False, sujet=labo.consigne(r), auto=True, heure=heure, ecrire=ecrire)
    if run.d["status"] == "stock" or any(v.get("statut") or v.get("post_id") for v in run.d["videos"].values()):
        labo.noter("mirabilium", r, run.d["concept"]["titre"])
    return run


def serie_run(heure: str | None) -> Run | None:
    """Le prochain épisode, prêt à fabriquer, pour un créneau de série. Aucun appel à l'IA pour l'écrire."""
    noms = series_du_creneau(heure)
    if not noms:
        return None
    S, reste = _serie(noms[0]), episodes_restants(noms[0], heure)
    e, kw = reste[0], S.get("format", "MOMENT")
    script = script_episode(e, S)
    if len(reste) <= 3:
        notify.send(f"🎬 Série « {S['nom']} » : il reste {len(reste) - 1} épisode(s) après celui-ci. Demande-en d'autres à Claude.")
    run = Run.new(kw, False)
    run.d.update(keyword=kw, foot=True, auto=True, heure=heure, serie=S["nom"], episode=e["id"], script=script,
                 concept={"titre": e["titre"], "histoire": " ".join(e.get("faits") or [e["description"]]), "fingerprint": fingerprint(e["titre"])},
                 facts={"verdict": "vrai", "faits_verifies": e["faits"], "sources": [{"url": u} for u in e["sources"]], **({"duree": S["duree"]} if S.get("duree") else {})} if e.get("faits") else {},
                 pret={"ed": {"accroche": 18, "scenario": 18, "originalite": 4, "critique": ""}, "note": 95}, status="stock")
    run.save()
    return run


def script_episode(e: dict, S: dict | None = None) -> dict:
    """Épisode écrit à la main → script au format des autres vidéos (look donné par le format de la série)."""
    d, S = json.loads(json.dumps(e)), S or {}
    look, sigle = LOOKS[S.get("format", "MOMENT")], S.get("sigle", "What do you do?")
    texte = f"{d['description']}\n\n{d['question']}"
    s = normalize({"titre": d["titre"], "plans": d["plans"], "equipes": d.get("equipes"), "accroche": {"petit": d["petit"], "grand": d.get("grand", "What do you do?"), "rester": d.get("rester", "")}, "variantes": d.get("variantes") or {},
                   "youtube": {"titre": d["titre"], "description": texte, "hashtags": d["hashtags"]},
                   "tiktok": {"titre": d["titre"], "description": f"{d['titre']}\n{d['question']}", "hashtags": d["hashtags"]},
                   "instagram": {"titre": d["titre"], "description": f"{d['titre']}\n{re.sub(r'https?://[^ ]+', '', texte).strip()}", "hashtags": d["hashtags"]}}, look)
    s.update(sigle=sigle, question=d["question"].replace("👇", "").strip(), type_accroche=S.get("type_accroche", "serie_que_fais_tu"))
    if look == "tableau":
        terrain.controle(s)
    return s


def ecrire_stock() -> None:
    """SCRIPTS, chaque matin après 9 h (quota Gemini rechargé) : un script validé par créneau du jour.
    S'arrête dès que les deux bons modèles sont épuisés : les petits modèles écrivent sous le seuil et gâchent les essais."""
    import time
    from . import llm
    bons, debut, ok, essais = set(CFG["llm"]["modeles"][:2]), time.time(), 0, 0
    a_faire = creneaux_a_ecrire()
    total = len(a_faire)
    for h in list(a_faire):
        if (e := essai_labo(h, True)) and e.d["status"] == "stock":
            a_faire.remove(h)
            ok += 1
        elif serie_run(h):
            a_faire.remove(h)
            ok += 1
    while a_faire and essais < total * 3 and time.time() - debut < 75 * 60:
        if bons <= set(llm._epuises()):
            log.info("Bons modèles épuisés : arrêt de l'écriture (%s/%s)", ok, total)
            break
        essais += 1
        llm._ko.clear()
        run = run_foot(rotation_pick(a_faire[0]), False, auto=True, heure=a_faire[0], ecrire=True)
        if run.d["status"] == "stopped":
            break
        if run.d["status"] == "stock":
            ok += 1
            a_faire.pop(0)
    but, extra = int(FC.get("reserve_scripts", 0)), 0
    while len(reserve()) < but and extra < 14 and time.time() - debut < 82 * 60:      # scripts d'avance : aucun créneau vide même si Gemini lâche
        libres = [k for k in LIBRES if k in LOOKS and (part_basket() or sport(k) == "foot")]
        llm._ko.clear()
        run = run_foot(libres[(extra + int(time.time() // 86400)) % len(libres)], False, auto=True, ecrire=True)
        extra += 1
        if run.d["status"] in ("stopped", "failed"):
            break
    notify.send(f"✍️ {ok}/{total} scripts du jour prêts ({essais} essais). Réserve : {len(reserve())}." + (" Les autres créneaux seront écrits au dernier moment." if ok < total else ""))


def _en_stock(heure: str | None) -> Run | None:
    """Le script écrit le matin pour CE créneau précis (jamais partagé : deux runs parallèles ne peuvent pas prendre le même)."""
    from .core import all_runs
    d = next((r for r in all_runs() if r.get("status") == "stock" and heure and r.get("heure") == heure), None)
    return Run(d) if d else None


LIBRES = ("MOTIVATION", "REMISE", "FICTION", "DELIRE", "BMOTIVATION", "BREMISE", "BWHATIF")      # formats sans fait à prouver : la réserve


def _note_script(r: dict) -> int:
    """Note du script d'un run non publié (0 = inutilisable : fait non prouvé, contenu interdit, déjà raté au montage)."""
    if r.get("reserve_ko") or not r.get("script") or not r.get("concept") or r.get("test") or r.get("sujet") or r.get("keyword") not in LOOKS:
        return 0
    if any(v.get("statut") or v.get("post_id") for v in (r.get("videos") or {}).values()):
        return 0
    if base(r["keyword"]) in ("FICTION", "DELIRE", "MOTIVATION", "REMISE") and idee_magique(r["concept"]):
        return 0
    if r.get("status") == "stock":
        return int((r.get("pret") or {}).get("note", 0)) if not r.get("heure") else 0          # un script du matin reste à son créneau
    if r.get("essai"):
        return int(r["essai"]["note"]) if r["essai"].get("sain") else 0
    qas = [v["qa"] for v in (r.get("videos") or {}).values() if v.get("qa")]                       # runs d'avant la réserve
    if qas:
        return 0 if qas[0].get("eliminatoire") or (r.get("regard") or {}).get("graves") else int(qas[0].get("score", 0))
    m = re.match(r"(\d+)/100", str(r.get("refus") or ""))
    return int(m[1]) if m and "non prouvé" not in r["refus"] else 0


def reserve() -> list[dict]:
    """Scripts d'avance, du meilleur au moins bon : note ≥ `qualite.seuil_secours`, un seul par sujet, jamais un sujet déjà posté."""
    import datetime as dt
    from .core import all_runs
    mini, lim = int(CFG["qualite"].get("seuil_secours", 0) or 0), (dt.date.today() - dt.timedelta(days=21)).strftime("%Y%m%d")
    if not mini:
        return []
    deja, out = {fingerprint(v) for v in _titres_postes()}, {}
    for r in all_runs():
        n = _note_script(r) if r.get("foot") and str(r.get("id", ""))[:8] >= lim else 0
        fp = fingerprint((r.get("concept") or {}).get("titre", ""))
        if n and not part_basket() and sport(r.get("keyword") or "") == "basket":
            continue                                       # basket en pause : la réserve aussi (un Short basket est sorti le 28/12 pendant la pause)
        if n and _VEDETTES.search((r.get("concept") or {}).get("titre", "")):
            continue                                       # personnage protégé ou star hors foot : ni droits, ni public foot
        if n and accroche.ecran((r.get("script") or {}).get("accroche")):
            continue                                       # ancien script dont le texte à l'écran ne veut rien dire
        if n >= mini and fp not in deja and n >= out.get(fp, (0, None))[0]:
            out[fp] = (n, r)
    # les anciens scripts trop longs (écrits avant la règle des 22 s) ne servent qu'en dernier recours
    def trop(r):
        sc, k = r.get("script") or {}, r.get("keyword") or r.get("theme") or ""
        n = sum(len(str(p.get("texte") or "").split()) for p in sc.get("plans") or [])
        return n > 1.3 * limite_mots(LOOKS.get(k, "tableau"))
    return [r for n, r in sorted(out.values(), key=lambda x: (trop(x[1]), -x[0], x[1]["id"]))]


def _titres_postes() -> list[str]:
    from .core import all_runs, postee
    return [r["concept"]["titre"] for r in all_runs() if (postee(r) or any(v.get("statut") for v in (r.get("videos") or {}).values())) and r.get("concept")]


def _rang(heure: str) -> int:
    """Place du créneau dans la journée : deux fabrications en parallèle ne prennent pas le même script de réserve."""
    hs = FC.get("creneaux") or []
    return hs.index(heure[11:16]) if heure[11:16] in hs else 0


def _filet(heure: str | None, exclus: set[str]) -> Run | None:
    """Créneau sinon vide : un script de la réserve."""
    pool = [r for r in reserve() if r["id"] not in exclus]
    if not part_basket():                                  # pause basket : seulement s'il ne reste rien d'autre
        pool = [r for r in pool if sport(r.get("keyword") or "") == "foot"] or pool
    if not pool or not heure:
        return None
    d = pool[_rang(heure) % len(pool)]
    n = _note_script(d)
    reste = max(0, n - 55 - 4)
    ed = (d.get("pret") or {}).get("ed") or (d.get("essai") or {}).get("ed") or {"accroche": (reste + 1) // 2, "scenario": reste // 2, "originalite": 4, "critique": ""}
    d.update(pret={"ed": ed, "note": n}, secours=int(CFG["qualite"]["seuil_secours"]), refus=None, videos={}, heure=heure)
    return Run(d)


def run_slot(heure: str | None) -> Run | None:
    """Créneau automatique : si la vidéo est refusée ou plante AVANT toute publication, on en refait une autre
    (autre format), sans jamais baisser le seuil de qualité. Dès qu'un envoi a été tenté, on s'arrête (pas de doublon)."""
    import time
    from . import llm
    debut, run, essais = time.time(), None, int(FC.get("essais_creneau", 3))
    bons = set(CFG["llm"]["modeles"][:2])
    for n in range(1, essais + 1):
        stock = _en_stock(heure)
        if not stock and n == 1 and (run := essai_labo(heure)):
            if any(v.get("statut") or v.get("post_id") for v in run.d["videos"].values()) or run.d["status"] == "stopped" or run.d.get("step") == "publication":
                return run
        stock = stock or (serie_run(heure) if n == 1 else None)
        if not stock and bons <= set(llm._epuises()) and reserve():
            log.info("Bons modèles épuisés : réserve directement")
            break
        llm._ko.clear()                                    # un modèle en panne tout à l'heure peut être revenu
        run = run_foot(stock.d["keyword"], False, resume=stock, auto=True, heure=heure) if stock else run_foot(rotation_pick(heure), False, auto=True, heure=heure)
        envoye = any(v.get("statut") or v.get("post_id") for v in run.d["videos"].values())
        if envoye or run.d["status"] == "stopped" or run.d.get("step") == "publication":
            return run
        if n == essais or time.time() - debut > 55 * 60:   # le garde-fou coupe le run à 95 min
            break
        notify.send(f"🔁 Créneau {heure or ''} : vidéo non publiable, j'en refais une autre ({n + 1}/{essais}).")
        if run.d["status"] == "failed":
            time.sleep(300)                                # panne passagère (Gemini 503…)
    vus: set[str] = set()
    while len(vus) < 4 and time.time() - debut < 75 * 60 and (r := _filet(heure, vus)):
        vus.add(r.id)
        notify.send(f"🛟 Créneau {heure} : script de réserve, {r.d['pret']['note']}/100.")
        run = run_foot(r.d["keyword"], False, resume=r, auto=True, heure=heure)
        if any(v.get("statut") or v.get("post_id") for v in run.d["videos"].values()) or run.d["status"] == "stopped" or run.d.get("step") == "publication":
            return run
        if run.d["status"] == "done":                      # montage ou image pas au niveau : ce script ne resservira pas
            run.d["reserve_ko"] = True
            run.save()
    notify.send(f"⚠️ Créneau {heure or ''} : aucune vidéo au niveau, rien n'est publié.")
    return run
