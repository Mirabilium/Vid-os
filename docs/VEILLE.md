# Studio de veille et films 3D (29/12/2026)

## Chaque jour à 10 h (commande VEILLE, dossier usine/veille/)
| Agent | Fichier | IA ? | Ce qu'il fait |
|---|---|---|---|
| Suivi | agents.suivre | non | remesure les vidéos repérées : la vraie croissance |
| Tendances | agents.tendances | non | vidéos de moins de 10 jours, notées selon vitesse, taille de la chaîne et réactions |
| Durable | agents.durable | non | vidéos de plus de 6 mois qui gagnent encore des vues |
| Concurrents | agents.concurrents | non | petites chaînes : médiane, rythme, succès et ratés |
| Opportunités et note de niche | agents.opportunites | non | 5 niches par jour à tour de rôle, 9 langues, note sur 100 |
| Analyste, stratège, juge | creation.py | Gemini | mécaniques prouvées, puis idées à nous, puis note |
| Garde monétisation | garde.py | non | refuse une idée qui répète les derniers films, ou déjà sur une autre chaîne |
| Chasseur de clones | creation.chasseur | non | l'idée existe-t-elle déjà ? |
| Dépassement | signaux.depassement | non | vues divisées par la médiane des films récents de la même chaîne |
| Formules | formules.py | 9 vidéos regardées et 1 film relu par jour, Gemini | gagnantes et ratées décrites avec la même fiche ; recette comptée par le programme, donnée au stratège et à l'écriture des films longs de Mirabilium ; nos textes de films relus devant elle (conseils seulement) |
| Sentinelles | antennes.veiller | non | jusqu'à 100 chaînes relues toutes les 6 h ; une vidéo de moins de 48 h qui a déjà 2 fois sa chaîne est signalée (Telegram à partir de 5 fois, un message par jour au plus) |
| Éclaireurs | antennes.recherche_du_jour | non | invente une recherche par équipe et par jour à partir des titres gagnants ; gardée si elle trouve au moins 2 vidéos neuves par essai |
| Shorts de foot | COURTS `mirabilium_shorts` | non | mêmes agents pour les Shorts de Mirabilium ; ce qui bouge est donné au rédacteur (`foot._antennes`) |
| Percer ou rater | percer.mesurer | non | 40 chaînes par jour : chaque Short est classé dans SA chaîne, puis on compare avec et sans 14 traits (tu, crush, géant, suite, grand club…). « Sûr » = écart très au-dessus du hasard et vrai dans 7 chaînes sur 10. Donné à tout ce qui écrit et au juge |
| Moules | moules.relever | non | dit si une tendance qu'on suit (« Dans cette ville », « What if »…) monte, tient, s'essouffle ou s'épuise : récentes contre anciennes, au même âge, dans les mêmes chaînes. Épuisée deux jours de suite : Pompon ou Pancake change de moule tout seul, message Telegram. Revenir en arrière : effacer la chaîne dans « actif » de data/veille/moules.json |
| Demandes du public | antennes.demandes | 1 appel Gemini | commentaires les plus aimés : ce que les gens réclament, preuves recomptées |
| Ailleurs | antennes.ailleurs | non | 2 recherches par jour dans 9 autres langues : la mécanique qui marche là-bas et pas encore ici |
| Curiosité | antennes.curiosite | non | pages Wikipédia dont les lectures bondissent (anglais, français) |
| Signaux faibles | signaux.faibles | non | mot repris par 3 chaînes ou plus, sur plusieurs jours ; « à confirmer » les 14 premiers jours |
| Saturation et contradicteur | signaux.saturation, contredire | non | cherche pourquoi une niche est mauvaise : 5 points de moins par objection |
| Titres, miniatures | signaux.titres, miniatures | miniatures : 1 appel Gemini | traits des vidéos qui dépassent leur chaîne ; pas un taux de clic |
| Calendrier | signaux.calendrier | non | dates sûres des 60 prochains jours |
| Suivi rapide | signaux.rapide | non | signaux forts remesurés au plus toutes les 5 h, pendant les autres passages de l'usine (1 unité) |
| Mémoire | memoire.py | non | journal data/veille/journal/AAAA-MM.jsonl, jamais réécrit ; base SQLite refaite par `python -m usine.veille.memoire veille.sqlite` |
| Prédictions, autopsies | memoire.py | non | fourchette écrite avant, jugée à 7 jours ; se règle seule dès 20 résultats |
| Méthodes de notation | methodes.py | non | v1 à v4 comparées sur le passé (moitié ancienne, puis moitié récente) ; proposition seulement |
| Rapport et tableau | rapport.py, tableau.py | non | rapport.md, tableau.html, Telegram |
Ajouter une niche ou un éclaireur : une ligne dans `MARCHES` ou `EQUIPES` (agents.py).
Limites : 6 500 unités YouTube par jour ; clics et rétention des autres chaînes sont privés ; production et argent sont des estimations ; prédictions contrôlées dès 30 vidéos suivies 5 jours.

Changer de méthode de notation : `data/veille/methode.json` → `{"active": "v2"}`.
Tendances officielles de YouTube (`mostPopular`) : depuis juillet 2025, musique, films et jeux seulement, donc inutiles pour nous.
Pas branchés : Google Trends (pas d'accès officiel ouvert à tous), Reddit (clé et accord nécessaires), historique d'abonnés des autres chaînes (YouTube ne donne que le total du jour).

## Une vidéo, une chaîne
`data/chaines.json` + `usine/chaines.py`. Toute fiche doit porter `"chaine"`. Ce dépôt ne publie que pour Mirabilium. Compte Zernio retenu par empreinte (`data/comptes.json`). Contrôle du nom de la chaîne après publication.

## Films 3D sans Claude (commande FILMLONG <nom>)
`films3d/<nom>/` : texte.py, son.py, film.json (chaîne, titre, description, chapitres). La voix arrive (VOIX), le film se fabrique tout seul, Telegram reçoit la planche et le lien.
Mirabilium : publié seulement après `FICHIER <nom>`. Autres chaînes : fichier à télécharger.

## Labo : les recettes essayées chez nous (02/01/2027, `usine/labo.py`)
Chaque jour la veille relève les vues de Pompon et Pancake, même des vidéos mises à la main. Une recette qui explose ailleurs est essayée : un Short sur deux chez Pompon et Pancake (tous si la chaîne coule : médiane sous 200 vues après 4 Shorts), et le créneau de 16 h de Mirabilium (`foot.labo_heure`). Verdict 48 h après, contre la médiane de la chaîne : 1,5 fois ou plus = refaite avec une autre histoire (3 fois au plus), 0,6 ou moins = abandonnée.
Commandes Telegram : `LABO` (où en sont les essais), `YOUTUBE` (les codes de Pompon et Pancake marchent-ils vraiment). État : `data/labo.json`, `data/youtube_direct.json`.
Films longs : le rédacteur reçoit les 3 Shorts les plus vus de la chaîne et doit rester dans ce monde.

## Films et Shorts écrits par l'usine (29/12/2026)
| Commande | Fichier | Rôle |
|---|---|---|
| VILLE pompon / pancake | usine/ville.py | Short « Dans cette ville… » : 3 textes, juge (82 minimum), découpage dans un catalogue, voix demandée. Un par jour et par chaîne (`villes` dans config.yaml) |
| FILMECRIT pompon / pancake | usine/filmauto.py | film de 8 à 11 min depuis la meilleure idée de la veille : plan, texte, relecture, juge (84 minimum), découpage, miniature. Un par jour au plus, si moins de 4 films d'avance |
| FILMLONG nom | usine/film3d.py | voix prête -> film ou Short fini. `"decoupe": true` dans film.json : texte écrit à la main, images choisies par l'IA |
Lecteur : `auto.js` dans films3d/atelier.zip lit `plans.json` (décors, poses, objets, eau, pluie, bulles). Vertical : `&v=1`, cadrage automatique sur les personnages et objets, mots à l'écran. Miniature : `&mini=1`.
Son : `outils/son_auto.py`. Rotation : `usine/rotation.py`, 18 h et 21 h. Mise en ligne des Shorts : `usine/buffer_youtube.py`, seulement si le nom du compte Buffer est celui de la chaîne.
Ajouter un objet : une ligne dans `OB` (auto.js) et son nom dans `CAT` (ville.py).
