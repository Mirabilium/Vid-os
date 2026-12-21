# PROJECT_OVERVIEW

**But :** un mot-clé (Telegram) → 3 vidéos verticales différentes (YouTube Shorts, TikTok, Reels) → contrôle qualité /100 → publication auto → stats → apprentissage.

**Décision du 19/12/2026 (propriétaire : « le plus simple, safe et rentable ») :**
- **Un seul jeu de comptes, une seule niche : « Le Saviez-Tu »**, des curiosités / fun facts en français, narrées par-dessus une **animation satisfaisante générée par code** (anneaux, multiplication de balles, pendules, planche de Galton, avec des sons synchronisés).
- Pourquoi : 0 € par vidéo, aucun problème de droits (tout est généré), format éprouvé (le fait retient l'attention, l'animation retient le regard), et il reste compatible avec Zernio gratuit (2 comptes : TikTok + YouTube) + Instagram via l'API Meta.
- Les thèmes (CURIOSITE, SCIENCE, HISTOIRE, ESPACE, ANIMAUX, CORPS, MYSTERE, HORREUR) restent dans la même niche « faits étonnants ». AUTO choisit seul.
- Version TikTok > 1 min (condition du programme de rémunération TikTok).

**Stack :** GitHub Actions (cloud, ordi éteint OK) · Gemini gratuit (concepts, vérification des faits avec recherche Google, scripts, notation) · edge-tts (voix FR gratuite) · Python + cairo (animations) · FFmpeg (montage, sous-titres, mixage) · Zernio (TikTok + YouTube) · Instagram API officielle · Telegram (commandes + rapports).

**Risque principal, assumé :** YouTube démonétise le contenu « inauthentique » (répétitif, issu d'un modèle). Parades intégrées : vérification des faits obligatoire, 4 animations × palettes × 4 voix tirées au hasard, 3 scripts réellement différents, note éditoriale ≥ 90. Ajouter régulièrement de nouvelles animations reste la meilleure protection.
