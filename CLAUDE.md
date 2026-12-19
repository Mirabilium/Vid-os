# CLAUDE.md — à lire en premier

Projet : usine à mini-documentaires verticaux (YouTube Shorts, TikTok, Reels), lancée par un mot-clé envoyé
au bot Telegram (ex. `TEST ANECDOTE`). Repo public `Mirabilium/Vid-os`. Tout tourne sur GitHub Actions.

## Règle n°1 : aucun secret ici
Ce repo est PUBLIC. Jamais de mot de passe, clé API, jeton ou identifiant dans un fichier.
Les clés sont dans *Settings → Secrets and variables → Actions* :
`GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `POLLINATIONS_KEY`, plus tard `ZERNIO_API_KEY`,
`IG_ACCESS_TOKEN`. Claude ne les lit jamais et n'en a pas besoin.

## Accès de Claude au repo
- Lecture : clone public anonyme (`git clone https://github.com/Mirabilium/Vid-os`).
- Écriture : par le navigateur intégré de l'app Claude sur le PC de Phileas, où il est connecté à GitHub
  (la connexion reste dans ce navigateur). Alternative durable : relier GitHub à Claude
  (claude.ai → connecteurs → GitHub) pour pousser directement.
- Toujours vérifier après un envoi : `git fetch` puis comparer les fichiers.

## Où sont les choses
- `main.py` : commandes (thèmes, TEST, STATUS, STATS, BUDGET, STOP, RETRY).
- `usine/pipeline.py` : orchestration. `writer.py` : histoire, vérification, storyboard, juge.
- `usine/sources.py` : Wikipédia (faits) + Wikimedia Commons (archives libres).
- `usine/visuals.py` : reconstitutions 3D (Pollinations, 1 image / 46 s en gratuit) + archives.
- `usine/compose.py` (image), `edit.py` (sous-titres, étiquettes, son), `voice.py` (edge-tts), `qa.py` (note /100).
- `themes.yaml` : un bloc = un mot-clé. `config.yaml` : réglages (aucun secret).
- Suivi du projet : `docs/*.md` (CURRENT_PROGRESS, NEXT_TASKS, …).

## Ligne éditoriale (non négociable)
- Histoires vraies uniquement, faits tirés d'articles Wikipédia lus par le code. Tout ce qui n'y est pas
  est interdit (le juge IA liste les affirmations non sourcées → refus).
- Citations : seulement celles des articles, mot pour mot. À l'écran : « TÉMOIGNAGE RECONSTITUÉ · VOIX DE SYNTHÈSE ».
- Images : vraies archives Commons en priorité (étiquette « ARCHIVE » + crédit) ; sinon reconstitution en
  maquette 3D, jamais une fausse photo, étiquetée « RECONSTITUTION 3D · IMAGE IA ».
- Description : sources + crédits photo + « Reconstitutions 3D et voix générées par IA ».
- Pas de gore, respect des victimes, pas d'affaire non résolue où quelqu'un pourrait être accusé à tort.

## Tester
`python tests/test_offline.py` (IA, voix et images simulées). En réel : `TEST <THÈME>` sur Telegram.
