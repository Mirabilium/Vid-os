# Usine à vidéos — « Le Saviez-Tu »

Un mot-clé sur Telegram → 3 vidéos (YouTube Shorts, TikTok, Reels) → contrôle qualité /100 → publication automatique → stats.

## Démarrage (une seule fois)
1. Crée un repo GitHub **public** (compte de ton identité créateur) et dépose tout ce dossier dedans.
2. Ajoute les secrets (Settings → Secrets and variables → Actions) : `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (détails : `docs/API_CONFIGURATION.md`).
3. Onglet **Actions** → active les workflows.
4. Envoie `TEST CURIOSITE` à ton bot Telegram : en environ 10 min, tu reçois les 3 vidéos, sans aucune publication.
5. Pour publier : connecte TikTok + YouTube à Zernio, Instagram à l'app Meta, puis ajoute `ZERNIO_API_KEY`, `IG_USER_ID` et `IG_ACCESS_TOKEN`.

## Commandes (Telegram)
`CURIOSITE` `SCIENCE` `HISTOIRE` `ESPACE` `ANIMAUX` `CORPS` `MYSTERE` `HORREUR` `AUTO`
`TEST <THÈME>` (sans publier) · `STATUS` · `STATS` · `BUDGET` · `STOP` (annule et met en pause) · `START` · `RETRY`

Nouveau mot-clé : ajoute un bloc dans `themes.yaml`.
Musique : dépose des pistes **libres de droits pour un usage commercial** dans `assets/music/` (facultatif).

## En local
```
pip install -r requirements.txt   # + ffmpeg
python tests/test_offline.py      # test complet sans réseau
python main.py TEST SCIENCE       # nécessite GEMINI_API_KEY dans l'environnement
```
Docs : `docs/` (architecture, coûts, dépannage, prochaines tâches).
