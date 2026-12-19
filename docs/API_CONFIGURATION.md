# API_CONFIGURATION (aucune valeur de clé ici)

Toutes les clés vont dans **GitHub → repo → Settings → Secrets and variables → Actions → New repository secret**.

| Secret | Où l'obtenir | Obligatoire |
|---|---|---|
| GEMINI_API_KEY | aistudio.google.com → Get API key | oui |
| TELEGRAM_BOT_TOKEN | Telegram → @BotFather → /newbot | oui |
| TELEGRAM_CHAT_ID | envoyer un message au bot, puis ouvrir `https://api.telegram.org/bot<TOKEN>/getUpdates` → `chat.id` | oui |
| ZERNIO_API_KEY | zernio.com → API keys (après avoir connecté TikTok + YouTube) | pour publier |
| ZERNIO_TIKTOK_ACCOUNT_ID / ZERNIO_YOUTUBE_ACCOUNT_ID | facultatif (détectés tout seuls via /v1/accounts) | non |
| IG_USER_ID, IG_ACCESS_TOKEN | Meta for Developers → app → « Instagram API with Instagram Login » → générer un jeton longue durée pour le compte pro | pour Instagram |
| YOUTUBE_API_KEY | console.cloud.google.com → YouTube Data API v3 → clé API | non (tendances + stats YouTube) |
| GH_PAT | GitHub → Settings → Developer settings → token fin, droit « Secrets: write » sur ce repo | non (renouvellement auto du jeton IG ; sinon à refaire tous les 60 j) |

**Supprimés par rapport au plan initial :** Pexels, Azure, Cloudflare (plus nécessaires).

**Comptes créateur** (email dédié, aucune info perso) : TikTok, chaîne YouTube, Instagram pro (Créateur). TikTok + YouTube connectés une fois dans Zernio ; Instagram autorisé une fois dans l'app Meta.

**Repo GitHub :** le créer **public** sous le compte GitHub de l'identité créateur → minutes Actions illimitées. Les secrets restent invisibles. En privé (2 000 min/mois), passer le cron de poll.yml à `*/30 8-22 * * *`.

Statut : aucun compte créé (19/12/2026).
