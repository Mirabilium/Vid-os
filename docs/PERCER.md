# Percer ou rater : ce qui fait la différence (29/12/2026)

Méthode : 32 chaînes YouTube ouvertes à la main (28 gardées, 898 Shorts). Chaque Short est comparé **seulement aux autres Shorts de sa chaîne** : même public, même taille, donc la différence vient de la vidéo. Puis 8 Shorts écoutés en entier, gagnants et ratés de la même chaîne.
Limite : c'est un lien observé, pas une preuve de cause. La durée de visionnage des autres chaînes est privée.

## Les chiffres
- 122 Shorts sur 898 (14 %) font au moins 5 fois la médiane de leur chaîne, 42 (5 %) au moins 20 fois. **Environ 1 Short sur 20 perce.**
- Le meilleur Short d'une chaîne fait à lui seul 32 % de ses vues. Des chaînes à 30 millions ont une médiane de 10 000 à 50 000.
- Trait par trait (rang dans sa chaîne, sur 100) :

| Trait du titre | Écart | Chaînes d'accord | Solidité |
|---|---|---|---|
| amour, crush | +26 | 4 sur 4 | forte |
| le prénom | +29 | 4 sur 4 | forte (14 vidéos seulement) |
| parle à « tu » / « you » | +8 | 14 sur 20 | presque sûre |
| un geste du corps, un jeu d'enfant | +8 | 11 sur 17 | piste |
| géant, énorme quantité | +7 | 9 sur 12 | piste |
| suite (« partie 2 ») | -11 | 4 sur 6 | piste |
| mots en MAJUSCULES partout | -13 | 5 sur 6 | piste |
| « jamais », « interdit », points de suspension, hashtags, chiffres | 0 | | aucun effet |

## Même auteur, même talent, résultat opposé
- « Faire la course contre un géant » : 7,1 millions. « Un train sort de la mer, une carte, une plante lit les visages » : 3 000. Les deux textes sont aussi bien écrits. La première idée se comprend en une seconde, l'autre demande quatre explications.
- **Règle : une chose connue de tous + UNE seule bizarrerie.**

## Foot (Bola Kok Gitu?, 65 000 abonnés, histoires vraies animées comme nous)
- Vie des supporters et rivalités de très grands clubs : 5 sur 5 au-dessus de la médiane (16 000), de 61 000 à 1,8 million.
- « Ce club peut-il encore gagner ? » : 5 sur 8 au-dessus, jusqu'à 461 000.
- Anecdotes de joueurs : presque toutes entre 2 000 et 30 000. Exception : Beckham qui cache sa crête à Ferguson, 1,3 million (superstar + secret + peur + limite de temps).

## Comment sont construits les gagnants écoutés
1. Phrase 1 : la règle ou le caractère (« ne discute jamais avec… »).
2. Phrase 2 : ce qu'on risque.
3. Deux ou trois essais ratés, de plus en plus fous.
4. Un détail banal du début devient la solution.
5. La dernière phrase retourne la première, puis on coupe.
Les ratés commencent par la date, la compétition et le lieu, racontent dans l'ordre, et personne n'y veut rien.

## Films longs « et si tu… » (9 chaînes, 215 films)
- **Le secret d'un proche** : « ta grand-mère t'entraînait en secret » 43 millions, « ta mère » 12 millions, « ton papi » 1,8 million, « ta mère, avec les corvées » 1,3 million. Six chaînes différentes, presque toujours leur meilleur film. Le public sait, le héros non.
- **Le très fort qui passe pour normal** : 13 millions deux fois, 1,2 million.
- **La progression qui se compte** (poids pendant 10 ans, gravité, entraînement caché) : 13, 11 et 9 millions.
- Ratés chez presque tous : le pouvoir seul (invisible, se transformer, contrôler les gens), le crush sans secret.
- Notre film « What If Your MOM SECRETLY Had Every Job on Earth? » est pile dans la première famille : à sortir en premier chez Pancake.

## Chez nous : tout se joue à la première seconde (YouTube Studio, 39 Shorts)
| Restent au lieu de balayer | Shorts | Vues (médiane) |
|---|---|---|
| moins de 30 % | 15 | 132 |
| 30 à 40 % | 8 | 662 |
| 40 à 50 % | 12 | 916 |
| plus de 50 % | 4 | 973 |

- Corrélation avec les vues : **0,83**. Pourcentage regardé : 0,32. Durée : 0,1. Notre problème n'est pas la fin des vidéos, c'est la première image et la première phrase.
- Record : « Neymar Outran His Own Ball », 67 % (3D, mis en scène à la main). Une seule vidéo de ce type mesurée : à confirmer avec les suivantes.
- Par dessin : pixel 38 %, scène au néon 32 %, tableau tactique 26 %.
- Retenir : un personnage et son impossible, tout de suite. Fuir : le reproche (« You want… but you… »), le contexte, le décor avant le héros.
- Corrigé : les Shorts 3D commençaient par un flash blanc de 0,16 seconde, donc une première image délavée. Il est enlevé partout.
- Données : `data/veille/rester.json`. À relever une fois par semaine dans YouTube Studio (l'accès gratuit ne donne pas ce chiffre).

## Ce qui a changé chez nous
- `usine/veille/percer.py` refait cette mesure chaque jour sur 40 chaînes et donne le résultat à tout ce qui écrit (idées, scripts de foot, Shorts « ville », films) et au juge.
- Séries : stars et grands clubs d'abord, histoires d'inconnus à la fin.
- Nouveau moule Mirabilium : la vie des supporters (« A Ronaldo Fan Married a Messi Fan », « Never Tell a Real Madrid Fan It's Over »).
