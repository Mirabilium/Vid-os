# ARCHITECTURE

```
Telegram ──(toutes les 10 min)──> poll.yml ──dispatch──> usine.yml (GitHub Actions, ubuntu)
                                                         │
 main.py ─> pipeline.run_pipeline(mot-clé)               │ créneaux AUTO : 2/jour (SCHEDULED, respecte STOP)
   1. trends.collect      Wikipédia top FR, Google Trends RSS FR, YouTube mostPopular FR (+ limites notées)
   2. writer.plan_concepts  Gemini : 6 concepts, filtre des sujets déjà faits (empreinte)
   3. writer.fact_check     Gemini + recherche Google : vrai / partiel / faux / incertain → sinon concept suivant
   4. writer.write_scripts  3 scripts différents (durées : YT 35-55 s, TT 62-80 s, IG 25-40 s)
   5. writer.judge          note éditoriale (accroche /20, scénario /20, originalité /5)
   6. voice.narrate         edge-tts + horodatage mot à mot (cache)
   7. edit.render_video     satisfying.py (cairo) → images ; sons synthétisés ; ASS ; FFmpeg (loudnorm -14 LUFS)
   8. qa.evaluate           note /100 + éliminatoires → publier (≥90) / corriger (80-89, max 2) / refus
   9. publish               Zernio (TikTok, YouTube) ; Instagram : URL Zernio → API Graph REELS
  10. notify.report         rapport Telegram (+ vidéos si TEST)
 hebdo.yml : stats.refresh + learn (min 3 vidéos avant conclusion) + renouvellement du jeton IG
```

**Fichiers**
| Fichier | Rôle |
|---|---|
| config.yaml | réglages (durées, voix, seuils, budget, créneaux) — aucun secret |
| themes.yaml | mots-clés : ajouter un bloc = nouveau mot-clé |
| usine/core.py | config, runs JSON (reprise), STOP, budget |
| usine/llm.py | Gemini REST, cache disque, repli entre modèles, plafond d'appels par vidéo |
| usine/trends.py | sources de tendances légales |
| usine/writer.py | prompts éditoriaux |
| usine/satisfying.py | 4 animations + synthèse des sons |
| usine/voice.py | voix + minutage |
| usine/edit.py | sous-titres ASS + montage FFmpeg |
| usine/qa.py | contrôles techniques + grille /100 |
| usine/publish.py | Zernio + Instagram, URL confirmée obligatoire |
| usine/stats.py | stats + leçons + choix AUTO (70 % du meilleur, 30 % d'exploration) |
| usine/notify.py | Telegram |
| main.py | commandes |
| tests/test_offline.py | test complet sans réseau |

**État persistant :** `data/` est versionné par le bot (runs, budget, cache IA, offset Telegram, learnings). Les vidéos ne sont pas dans git ; elles restent 7 jours dans les artefacts GitHub.

**Anti-doublon :** empreinte du sujet (concepts déjà faits exclus) ; une plateforme avec `post_url` n'est jamais republiée (RETRY sûr) ; Zernio déduplique aussi.
