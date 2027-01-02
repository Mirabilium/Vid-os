"""Critique de rendu avec un faux moteur et un faux Gemini : correction gardée si mieux, annulée sinon, panne sans effet."""
import copy, json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from usine import critique as C, ville

P = [{"l": f"0.{i}", "decor": "rue", "lumiere": "jour", "cadre": "moyen", "qui": [{"n": "toi", "ou": "centre", "pose": "debout", "e": "neutre"}], "objets": [], "fondu": True} for i in range(4)]
P[1]["apres"] = 2.0
F = {"chaine": "pancake", "rendu": "f=auto.js&v=1", "tl": "tl.json", "titre": "T"}
P = json.loads(json.dumps(P).replace('"toi"', '"you"'))
MIEUX = {"decor": "salon", "cadre": "gros", "qui": [{"n": "you", "ou": "centre", "pose": "tremble", "e": "peur"}, {"n": "inconnu"}], "objets": [{"n": "fusée"}]}


@pytest.fixture
def lieu(tmp_path, monkeypatch):
    m, W = tmp_path / "m", tmp_path / "W"
    (tmp_path / "films/x").mkdir(parents=True); m.mkdir(); W.mkdir()
    (tmp_path / "films/x/plans.json").write_text(json.dumps({"plans": P}))
    (m / "tl.json").write_text(json.dumps({"L": [{"c": 0, "i": i, "x": f"phrase {i}"} for i in range(4)]}))
    monkeypatch.setattr(C, "FILMS", tmp_path / "films"); monkeypatch.setattr(C, "ETAT", tmp_path / "e.json")
    def photos(f, m, d, choix=None):
        from PIL import Image
        d.mkdir(exist_ok=True)
        for i in choix or range(4): Image.new("RGB", (540, 960), "blue").save(d / f"{i}.jpg")
        return [[i, C._cle(p), i, i + 1] for i, p in enumerate(P)]
    monkeypatch.setattr(C, "_photos", photos)
    return m, W, tmp_path / "films/x/plans.json"


def ia(monkeypatch, tours):
    from usine import llm
    vus = []
    def ask(prompt, **k):
        vus.append(k["images"]); r = tours[len(vus) - 1]
        if isinstance(r, Exception): raise r
        return {"plans": r}
    monkeypatch.setattr(llm, "ask", ask)
    return vus


def test_mieux(lieu, monkeypatch):
    v = ia(monkeypatch, [[{"n": i, "note": 2 if i == 1 else 8, "defaut": "vide", "plan": MIEUX if i == 1 else None} for i in range(4)], [{"n": 1, "note": 9}]])
    b = C.verifier("x", F, *lieu[:2]); p = json.loads(lieu[2].read_text())["plans"]
    assert len(v) == 2 and b["corriges"] == 1 and b["avant"] < b["apres"] and not b["rates"] and not C.bloquants(b)
    assert p[1]["decor"] == "salon" and p[1]["apres"] == 2 and p[1]["fondu"] and len(p[1]["qui"]) == 1 and p[1]["objets"] == [] and p[0] == P[0]
    assert json.loads((lieu[0] / "plans_x.json").read_text())["plans"] == p


def test_pas_mieux(lieu, monkeypatch):
    ia(monkeypatch, [[{"n": i, "note": 2, "defaut": "vide", "plan": MIEUX} for i in range(4)], [{"n": i, "note": 1} for i in range(4)]])
    b = C.verifier("x", F, *lieu[:2])
    assert json.loads(lieu[2].read_text())["plans"] == P and b["corriges"] == 0 and C.bloquants(b) and "Reste" in C.dire("T", b)


def test_deux_tours_au_plus(lieu, monkeypatch):
    M2 = {**MIEUX, "decor": "chambre"}; M3 = {**MIEUX, "decor": "couloir"}
    v = ia(monkeypatch, [[{"n": i, "note": 2 if i == 1 else 8, "plan": MIEUX} for i in range(4)], [{"n": 1, "note": 4, "plan": M2}], [{"n": 1, "note": 5, "plan": M3}]])
    b = C.verifier("x", F, *lieu[:2])
    assert len(v) == 3 and json.loads(lieu[2].read_text())["plans"][1]["decor"] == "chambre" and b["rates"] == [[1, 5, ""]]


@pytest.mark.parametrize("quand", [0, 1])
def test_panne(lieu, monkeypatch, quand):
    ia(monkeypatch, [[{"n": i, "note": 2, "plan": MIEUX} for i in range(4)]][:quand] + [RuntimeError("quota")])
    assert C.verifier("x", F, *lieu[:2]) is None and json.loads(lieu[2].read_text())["plans"] == P and C.bloquants(None) == []


def test_concerne(lieu):
    assert C.concerne("x", F) and not C.concerne("x", {**F, "rendu": "f=mz_film.js"}) and not C.concerne("x", {**F, "chaine": "mirabilium"})


def test_nettoyer_identique():
    """Le nettoyage sorti de plans() garde les plans déjà bons tels quels."""
    for p in Path(__file__).resolve().parents[1].glob("films3d/*/plans.json"):
        ch = p.parent.name.split("-")[0]
        if ch in ville.TROUPE and p.parent.name not in ville.MODELES.values():
            for q in json.loads(p.read_text())["plans"]:
                r = ville.nettoyer(ville.TROUPE[ch], copy.deepcopy(q), q["l"], q.get("apres", 0))
                assert r and r["decor"] == q["decor"] and [z["n"] for z in r["qui"]] == [z["n"] for z in q["qui"]][:len(r["qui"])], (p, q, r)


def test_reprise(monkeypatch, tmp_path):
    from usine import film3d as F3, youtube_direct as Y
    import datetime as dt
    h = lambda n: (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=n)).isoformat()
    for n, q in (("a", h(30)), ("b", h(8)), ("c", h(1)), ("d", h(5))):
        (tmp_path / n).mkdir(); (tmp_path / n / "film.json").write_text(json.dumps({"chaine": "pancake", "format": "short", "titre": "In This Town " + {"a": "apple rain", "b": "banana slides", "c": "cold cows", "d": "dust"}[n], "quand": q}))
    monkeypatch.setattr(F3, "FILMS", tmp_path); monkeypatch.setattr(F3, "DATA", tmp_path)
    X = {"statut": "prêt", "manuel": True}
    e = {"a": X, "b": X, "c": X, "d": {**X, "reprises": 4}, "_buffer": {"t": 1}}
    dit = lambda ok, *t: monkeypatch.setattr(Y, "etat", lambda c: {"ok": ok, "titres": [{"id": "i", "titre": k, "court": True} for k in t]})
    dit(True); assert F3.a_reprendre(e, {}) == "b"                              # la plus pressée des heures à venir
    dit(True, "In This Town banana slides #fun", "In This Town apple rain"); assert F3.a_reprendre(e, {}) == "c"      # heure passée : elle sort quand même
    dit(False); assert F3.a_reprendre(e, {}) is None                            # code refusé : on ne fabrique rien pour rien
    dit(True); vieux, neuf = h(-9), h(-1)
    assert F3.a_reprendre({"a": {"statut": "lancé", "t": neuf}}, {}) is None and F3.a_reprendre({"a": {"statut": "lancé", "t": vieux}}, {}) == "a" and F3.a_reprendre({"a": {"statut": "lancé"}}, {}) == "a"
