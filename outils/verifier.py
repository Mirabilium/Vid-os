"""Contrôle de tous les épisodes écrits à la main, sans IA ni rendu (2 secondes). À lancer avant CHAQUE envoi.
    python3 outils/verifier.py            -> défauts, puis 16 jours de programme et date de fin du stock
Sortie 1 s'il y a un défaut."""
import datetime as dt
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from usine import accroche, core, foot, francais  # noqa: E402

francais.TEXTES_LUS = core.read_json(francais.TEXTES, {})

ko, vus = [], Counter()
OBJETS = set(re.findall(r'type === "(\w+)"', (core.ROOT / "render3d/foot.js").read_text(encoding="utf8")))
DECORS = {"stade", "stade_nuit", "quartier", "vestiaire", "chambre", "pluie", "rue_nuit", "coucher", "temple", "espace", "parquet"}
mots = lambda t: set(re.findall(r"[a-z0-9]{4,}", t.lower()))  # noqa: E731

for f in sorted(foot.SERIES.glob("*.json")):
    S = foot._serie(f.stem)
    for e in S["episodes"]:
        d = lambda m: ko.append(f"{e['id']} : {m}")  # noqa: B023,E731
        s = foot.script_episode(e, S)
        vus[e["id"]] += 1
        ph = [p["texte"] for p in e["plans"]]
        n = len(" ".join(ph).split())
        lo, hi = S.get("mots") or (30, 85)                       # « One Match » : histoires d'environ une minute
        if not lo <= n <= hi:
            d(f"{n} mots ({lo} à {hi})")
        for nom, a in [("base", s["accroche"]), *s["variantes"].items()]:
            for x in accroche.ecran(a):
                d(f"accroche {nom} : {x}")
        if S.get("format") in ("LEGENDE", "TACTIQUE", "MOMENT") and len(e.get("sources") or []) < (2 if S["format"] == "LEGENDE" else 1):
            d("pas assez de sources")
        for u in e.get("sources") or []:
            if not re.match(r"https?://[\w.-]+/.{4,}", u):
                d(f"source trop vague : {u}")
        fin = mots(ph[-1]) - mots(" ".join(ph[:-1]))              # la chute : ses mots neufs ne doivent pas être sur la 1re image
        for nom, a in s["variantes"].items():
            if S.get("format") != "LEGENDE" and len(fin & mots(f"{a.get('petit')} {a.get('grand')}")) >= 2:
                d(f"accroche {nom} : donne la chute « {ph[-1]} »")
        for p in e["plans"]:
            if len(p["texte"].split()) > 18:
                d(f"plan trop long : « {p['texte'][:60]} »")
            if p.get("type") == "pixel" and p.get("decor") not in DECORS:
                d(f"décor inconnu {p.get('decor')}")
            for o in p.get("objets") or []:
                if o["type"] not in OBJETS:
                    d(f"objet inconnu {o['type']} (rien ne serait dessiné)")
        for t in ("http", "subscribe", "youtube"):
            if t in s["tiktok"]["description"].lower():
                d(f"légende TikTok : « {t} »")
        fr = francais.TEXTES_LUS.get(e["id"])
        if not fr:
            d("pas de version française pour TikTok (scripts_series/fr/textes.json)")
        elif len(fr["textes"]) != len(e["plans"]):
            d(f"français : {len(fr['textes'])} phrases pour {len(e['plans'])} plans")
        else:
            sf = francais._appliquer(s, fr)
            if any(p.get("lignes") and str(i) not in (fr.get("lignes") or {}) for i, p in enumerate(e["plans"])):
                d("français : texte plein écran non traduit")
            if len(sf["narration"].split()) > hi + 10 or len(fr["petit"]) > 26 or len(fr["grand"]) > 24:
                d("français : texte trop long")
ko += [f"{i} : deux épisodes ont ce nom" for i, n in vus.items() if n > 1]
print(f"{sum(vus.values())} épisodes, {len(ko)} défaut(s)", *ko, sep="\n  ")

faits = list(core.all_runs())
core.all_runs = foot.all_runs = lambda *a: faits
j0, vide = dt.date.today() + dt.timedelta(days=1), None
for i in range(16):
    j, L = j0 + dt.timedelta(days=i), []
    for h in foot.FC.get("series") or {}:
        t = f"{j}T{h}:00+01:00"
        n = foot.series_du_creneau(t)
        if n:
            e = foot.episodes_restants(n[0], t)[0]
            faits.append({"serie": foot._serie(n[0])["nom"], "episode": e["id"], "status": "done"})
        else:
            vide = vide or f"{j} {h}"
        L.append(f"{h} {e['id'] if n else '(IA)'}")
    print(j.strftime("%d/%m"), " | ".join(L))
print("Premier créneau de série sans épisode :", vide or "aucun sous 16 jours")
sys.exit(bool(ko))
