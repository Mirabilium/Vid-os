"""Test hors-ligne de toute la chaîne (IA et voix simulées). Lancer : python tests/test_offline.py"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from usine import writer, trends, pipeline, visuals
import subprocess

NAR = ("Ta langue a une empreinte aussi unique que tes doigts. Personne au monde n'a exactement la même. "
       "Des chercheurs ont même étudié l'idée de l'utiliser pour t'identifier. Le souci, c'est qu'elle est "
       "humide, mobile et cachée. Bref, pas idéal pour déverrouiller un téléphone. Et toi, tu savais ça ?")
phr = [x.strip() + "." for x in NAR.replace("?", ".").split(".") if x.strip()]
S = {"accroche_ecran": "Ta langue te trahit", "titre": "Ta langue est unique",
     "scenes": [{"texte": t, "visuel": f"v{1 + i % 4}"} for i, t in enumerate(phr)],
     "description": "Un fait étonnant sur ton corps.", "hashtags": ["#corps", "#science"]}
VIS = {f"v{i}": f"test {i}" for i in range(1, 5)}
SRC = ["mandelbrot=s=1088x1920", "testsrc2=s=1088x1920", "cellauto=s=1088x1920:rule=110", "life=s=1088x1920:mold=10"]
def fake_image(prompt, seed=0, direction=""):
    k = int(prompt.split()[-1]) - 1
    out = visuals.CACHE / f"testfs{k}.png"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", SRC[k], "-frames:v", "1", str(out)], check=True)
    return out
visuals.image_for = fake_image
writer.review_images = lambda d, p, paths, s, r: {v: {"ok": True, "pertinence": 9, "defauts": "", "slop": False, "prompt_corrige": p[v]} for v in paths}
trends.collect = lambda s: {"wikipedia": [], "limites": ["test"]}
writer.plan_concepts = lambda *a: [{"titre": "Empreinte de la langue", "fait_central": "x",
                                    "potentiel_viral": 8, "certitude_fait": 8}]
writer.fact_check = lambda c, r: {"verdict": "vrai", "faits_verifies": ["..."], "sources": []}
writer.write_scripts = lambda *a: writer.normalize_scripts({"visuels": VIS, "youtube": dict(S), "tiktok": dict(S), "instagram": dict(S)})
writer.judge = lambda *a: {p: {"accroche": 18, "scenario": 18, "originalite": 4, "orthographe_ok": True,
                               "contenu_interdit": False, "critique": ""} for p in ("youtube", "tiktok", "instagram")}
t = time.time()
r = pipeline.run_pipeline("CORPS", test=True)
print("statut:", r.d["status"], "| erreurs:", r.d["errors"], "| %.0fs" % (time.time() - t))
for p, v in r.d["videos"].items():
    print(p, v["sim"], v["qa"]["score"], v["qa"]["decision"], v["qa"]["eliminatoire"], v["qa"]["details"]["mesures"])
