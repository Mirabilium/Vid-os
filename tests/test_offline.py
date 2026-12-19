"""Test hors-ligne de toute la chaîne (IA et voix simulées). Lancer : python tests/test_offline.py"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from usine import writer, trends, pipeline

NAR = ("Ta langue a une empreinte aussi unique que tes doigts. Personne au monde n'a exactement la même. "
       "Des chercheurs ont même étudié l'idée de l'utiliser pour t'identifier. Le souci, c'est qu'elle est "
       "humide, mobile et cachée. Bref, pas idéal pour déverrouiller un téléphone. Et toi, tu savais ça ?")
S = {"accroche_ecran": "Ta langue te trahit", "narration": NAR, "titre": "Ta langue est unique",
     "description": "Un fait étonnant sur ton corps.", "hashtags": ["#corps", "#science"]}
trends.collect = lambda s: {"wikipedia": [], "limites": ["test"]}
writer.plan_concepts = lambda *a: [{"titre": "Empreinte de la langue", "fait_central": "x",
                                    "potentiel_viral": 8, "certitude_fait": 8}]
writer.fact_check = lambda c, r: {"verdict": "vrai", "faits_verifies": ["..."], "sources": []}
writer.write_scripts = lambda *a: {"youtube": S, "tiktok": S, "instagram": S}
writer.judge = lambda *a: {p: {"accroche": 18, "scenario": 18, "originalite": 4, "orthographe_ok": True,
                               "contenu_interdit": False, "critique": ""} for p in ("youtube", "tiktok", "instagram")}
t = time.time()
r = pipeline.run_pipeline("CORPS", test=True)
print("statut:", r.d["status"], "| erreurs:", r.d["errors"], "| %.0fs" % (time.time() - t))
for p, v in r.d["videos"].items():
    print(p, v["sim"], v["qa"]["score"], v["qa"]["decision"], v["qa"]["eliminatoire"], v["qa"]["details"]["mesures"])
