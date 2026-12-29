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
| Rapport | rapport.py | non | data/veille/rapport.md et Telegram |
Ajouter une niche ou un éclaireur : une ligne dans `MARCHES` ou `EQUIPES` (agents.py).
Limites : 6 500 unités YouTube par jour ; clics et rétention des autres chaînes sont privés ; production et argent sont des estimations ; prédictions contrôlées dès 30 vidéos suivies 5 jours.

## Une vidéo, une chaîne
`data/chaines.json` + `usine/chaines.py`. Toute fiche doit porter `"chaine"`. Ce dépôt ne publie que pour Mirabilium. Compte Zernio retenu par empreinte (`data/comptes.json`). Contrôle du nom de la chaîne après publication.

## Films 3D sans Claude (commande FILMLONG <nom>)
`films3d/<nom>/` : texte.py, son.py, film.json (chaîne, titre, description, chapitres). La voix arrive (VOIX), le film se fabrique tout seul, Telegram reçoit la planche et le lien.
Mirabilium : publié seulement après `FICHIER <nom>`. Autres chaînes : fichier à télécharger.
