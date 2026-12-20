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
     "scenes": [{"texte": t, "visuel": ["v1", "v5", "v2", "v6", "v3", "v7", "v4"][i % 7]} for i, t in enumerate(phr)],
     "description": "Un fait étonnant sur ton corps.", "hashtags": ["#corps", "#science"]}
VIS = {"v1": {"type": "archive", "recherche": "test 1", "montre": "x", "legende": "Paris, 1911"},
       "v2": {"type": "carte", "lieu": "Paris", "lat": 48.85, "lon": 2.35, "vers": {"lieu": "Lyon", "lat": 45.76, "lon": 4.84}},
       "v3": {"type": "document", "entete": "Rapport", "titre": "Empreinte unique", "texte": "Aucune langue n'est identique.", "date": "2014"},
       "v4": {"type": "chiffre", "valeur": "8 milliards", "legende": "de langues toutes différentes"},
       "v5": {"type": "illustration", "prompt": "test 2"}, "v6": {"type": "archive", "recherche": "test 3"},
       "v7": {"type": "tableau", "pieces": ["v1", "v5"], "titre": "Le lien"}}
S["scenes"][1]["incrustation"] = "NEW YORK · 1912"
S["scenes"][2]["temoignage"] = True
SRC = ["mandelbrot=s=1088x1920", "testsrc2=s=1088x1920", "cellauto=s=1088x1920:rule=110", "life=s=1088x1920:mold=10"]
def fake_image(prompt, seed=0, direction=""):
    k = int(prompt.split()[-1]) - 1
    out = visuals.CACHE / f"testfs{k}.png"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", SRC[k], "-frames:v", "1", str(out)], check=True)
    return out
visuals.image_for = fake_image
def fake_archive(q):  # archive "paysage" (comme une vraie photo ancienne) pour tester le rendu tirage
    k = int(q.split()[-1]) - 1
    out = visuals.CACHE / f"testarch{k}.png"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", SRC[k].replace("1088x1920", "1600x1050"),
                        "-vf", "hue=s=0.2", "-frames:v", "1", str(out)], check=True)
    return out
visuals.fetch_archives = lambda wanted, pool=None, avoid=None: {v: {"path": str(fake_archive(q)), "credit": "Auteur test · Public domain · Wikimedia Commons", "page": q, "fichier": q} for v, q in wanted.items()}
visuals.fetch_all = lambda prompts, direction="", seed0=1000: {v: str(fake_image(p)) for v, p in prompts.items()}
writer.review_images = lambda p, paths, kinds, s, r: {v: {"ok": True, "pertinence": 9, "defauts": "", "slop": False, "prompt_corrige": p[v]} for v in paths}
trends.collect = lambda s: {"wikipedia": [], "limites": ["test"]}
writer.plan_concepts = lambda *a: [{"titre": "Empreinte de la langue", "fait_central": "x",
                                    "potentiel_viral": 8, "certitude_fait": 8}]
writer.fact_check = lambda c, r: {"verdict": "vrai", "faits_verifies": ["..."], "sources": [{"titre": "Test", "url": "https://fr.wikipedia.org/wiki/Test"}], "citations": []}
import os
from usine import sources
sources.archive_pool = lambda facts, n=24: []
if os.environ.get("TEST_PLAT"):
    pipeline.PLATFORMS[:] = os.environ["TEST_PLAT"].split(",")
writer.write_scripts = lambda *a, **k: writer.normalize_scripts({"visuels": VIS, "youtube": dict(S), "tiktok": dict(S), "instagram": dict(S)})
writer.judge = lambda *a: {p: {"accroche": 18, "scenario": 18, "originalite": 4, "orthographe_ok": True,
                               "contenu_interdit": False, "affirmations_non_sourcees": [], "critique": ""} for p in ("youtube", "tiktok", "instagram")}
t = time.time()
r = pipeline.run_pipeline("ANECDOTE", test=True)
print("statut:", r.d["status"], "| erreurs:", r.d["errors"], "| %.0fs" % (time.time() - t))
for p, v in r.d["videos"].items():
    print(p, v["sim"], v["qa"]["score"], v["qa"]["decision"], v["qa"]["eliminatoire"], v["qa"]["details"]["mesures"])
print("description:", r.d["videos"]["youtube"]["meta"]["description"])
