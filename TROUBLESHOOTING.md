# TROUBLESHOOTING

| Symptôme | Cause | Solution |
|---|---|---|
| QA « voix absente (mode hors-ligne) » | edge-tts injoignable | réessayer (RETRY) ; si ça dure : changer la voix dans config.yaml ou passer à une voix payante |
| « Aucun modèle Gemini n'a répondu » | noms de modèles changés ou quota | mettre à jour `llm.modeles` (noms visibles dans AI Studio) ; attendre le reset du quota |
| « Aucun concept n'a passé la vérification » | faits douteux | normal, rien n'est publié ; relancer ou changer de thème |
| Zernio 400 sur YouTube | nom de champ `visibility`/`madeForKids` différent | vérifier la page « YouTube » de docs.zernio.com et ajuster `zernio_post` |
| TikTok refusé | réglages `tiktokSettings` | tester avec `dryRun: true` (docs Zernio) |
| Container Instagram `ERROR` | format ou URL inaccessible | vérifier que l'URL Zernio est publique ; H.264/AAC 9:16 |
| Instagram : jeton expiré | GH_PAT absent → pas de renouvellement | régénérer le jeton, ajouter GH_PAT |
| Stats TikTok vides | format de l'endpoint analytics Zernio non confirmé | adapter `zernio_stats` au 1er run réel |
| Telegram ne répond pas | poll toutes les 10 min, GitHub retarde parfois | attendre ; vérifier l'onglet Actions |
| Workflows planifiés désactivés | repo sans activité pendant 60 j | les commits du bot l'évitent ; sinon les réactiver dans Actions |
| Note < 90 après 2 corrections | — | rien n'est publié, rapport Telegram |
| TikTok 403 `unaudited_client…` / YouTube verrouillé en privé | publication via sa propre app non auditée | toujours passer par Zernio |
