"""Test hors-ligne de la vidéo LONGUE (IA, voix et images simulées). Lancer : python tests/test_long_offline.py
Rend un mini-épisode (intro + 2 niveaux, ~40 s) en 16:9 avec 2 processus de rendu en parallèle."""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from usine import longwriter, trends, visuals, writer, long as longmod  # noqa: E402

SRC = ["mandelbrot=s=1600x1050", "testsrc2=s=1600x1050", "cellauto=s=1600x1050:rule=110", "life=s=1600x1050:mold=10"]


def fake_img(k, tag):
    out = visuals.CACHE / f"testlong{tag}{k}.png"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", SRC[k % 4], "-vf", "hue=s=0.3",
                        "-frames:v", "1", str(out)], check=True)
    return str(out)


visuals.fetch_archives = lambda wanted, pool=None, avoid=None: {
    v: {"path": fake_img(i, "a"), "credit": "Auteur test · Public domain · Wikimedia Commons", "page": q, "fichier": q}
    for i, (v, q) in enumerate(wanted.items())}
visuals.fetch_all = lambda prompts, direction="", seed0=1000: {v: fake_img(i + 2, "r") for i, v in enumerate(prompts)}
writer.review_images = lambda p, paths, kinds, s, r: {v: {"ok": True, "pertinence": 9, "defauts": "", "slop": False,
                                                         "prompt_corrige": p[v]} for v in paths}
trends.collect = lambda s: {"wikipedia": [], "limites": ["test"]}
longwriter.plan_concepts = lambda *a: [{"titre": "Toutes les couches d'internet", "format": "escalade",
                                        "promesse": "x", "elements": ["surface", "deep web"]}]
longwriter.fact_check = lambda c, r: {"verdict": "vrai", "faits_verifies": ["..."], "elements": [],
                                      "sources": [{"titre": "Internet", "url": "https://fr.wikipedia.org/wiki/Internet"}],
                                      "citations": []}
VIS = {"v1": {"type": "archive", "recherche": "arpanet 1969", "legende": "UCLA, 1969"},
       "v2": {"type": "carte", "lieu": "Los Angeles", "lat": 34.05, "lon": -118.24,
              "vers": {"lieu": "Stanford", "lat": 37.43, "lon": -122.17}},
       "v3": {"type": "document", "entete": "Note technique", "titre": "Premier message", "texte": "LO.", "date": "1969"},
       "v4": {"type": "chiffre", "valeur": "5 milliards", "legende": "d'internautes"},
       "v5": {"type": "reconstitution", "prompt": "3D diorama of servers"},
       "v6": {"type": "archive", "recherche": "server room"}}
SEG = [
    {"label": "", "numero": "", "titre": "Introduction", "scenes": [
        {"texte": "Ce que tu vois sur internet, c'est à peine la surface.", "visuel": "v5"},
        {"texte": "Aujourd'hui, on descend couche par couche, jusqu'au fond.", "visuel": "v4"}]},
    {"label": "NIVEAU", "numero": "1", "titre": "Le web de surface", "scenes": [
        {"texte": "Tout commence en mille neuf cent soixante-neuf, entre deux universités.", "visuel": "v2",
         "incrustation": "CALIFORNIE · 1969"},
        {"texte": "Le premier message envoyé ne fait que deux lettres.", "visuel": "v3"},
        {"texte": "Et pourtant, c'est l'ancêtre de tout ce que tu utilises.", "visuel": "v1"}]},
    {"label": "NIVEAU", "numero": "2", "titre": "Le web profond", "scenes": [
        {"texte": "Juste en dessous, il y a tout ce que les moteurs de recherche ne voient pas.", "visuel": "v6"},
        {"texte": "Tes mails, ta banque, tes dossiers médicaux.", "visuel": "v5"},
        {"texte": "Et tu vas voir que la couche suivante est encore plus étrange.", "visuel": "v4"}]}]
longwriter.write_script = lambda *a: longwriter.normalize({"titre": "Toutes les couches d'internet expliquées",
                                                          "miniature": "Le fond d'internet", "description": "Test.",
                                                          "tags": ["internet"], "visuels": VIS, "segments": SEG})
longwriter.judge = lambda *a: {"accroche": 18, "scenario": 18, "originalite": 4, "orthographe_ok": True,
                               "contenu_interdit": False, "affirmations_non_sourcees": [], "critique": ""}
longmod.L["processus"] = 2
t = time.time()
r = longmod.run_long("CURIOSITE", test=True)
print("statut:", r.d["status"], "| erreurs:", r.d["errors"], "| %.0fs" % (time.time() - t))
v = r.d["videos"].get("youtube_long")
if v:
    print(v["qa"]["score"], v["qa"]["decision"], v["qa"]["eliminatoire"], v["qa"]["details"]["mesures"])
    print("\n".join(v["chapitres"]))
    print(v["path"], v["miniature"], v["srt"], v["texte"])
