# CURRENT_PROGRESS

## Session 1 — 19/12/2026 (matin)
- Vérifié les limites des API (TikTok / YouTube non audités = privé ; Instagram OK). Choix : Zernio (TT + YT), Meta (IG).

## Session 2 — 19/12/2026
- Décision : une niche unique « curiosités sur fond satisfaisant généré par code », un seul jeu de comptes. Pexels, Azure et Cloudflare supprimés.
- **Code complet écrit** (repo `usine-videos`) : animations, voix, sous-titres, montage, QA /100, Gemini (concepts, vérification avec recherche, scripts, juge), tendances légales, publication Zernio + Instagram, Telegram, 3 workflows GitHub, stats et apprentissage, budget, STOP / START / RETRY.
- Testé hors-ligne : chaîne complète OK (3 vidéos 1080x1920, -14 LUFS, notées) ; la QA bloque bien sans voix. Rendu ≈ 0,5 s de calcul par seconde de vidéo.
- Non testé (pas d'accès réseau ici) : Gemini, edge-tts, Zernio, Instagram, Telegram → à valider au 1er TEST réel.
- Comptes : aucun créé.
