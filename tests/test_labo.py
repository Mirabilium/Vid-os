"""Labo : moule choisi sur nos vues, recette essayée puis jugée, état d'un film jamais perdu."""
import datetime as dt, json, subprocess, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from usine import film3d, labo, ville, youtube_direct as Y
from usine.veille import antennes, moules


@pytest.fixture
def L(tmp_path, monkeypatch):
    monkeypatch.setattr(labo, "FICHIER", tmp_path / "labo.json")
    F = []
    monkeypatch.setattr(ville, "faits", lambda: F)
    monkeypatch.setattr(antennes, "_f", lambda n: tmp_path / n)
    def vues(ch, *V):
        d = labo.read_json(labo.FICHIER, {})
        d.setdefault("chaines", {})[ch] = {"ab": 5, "videos": [{"id": str(i), "titre": t, "vues": v, "heures": h, "duree": 50} for i, (t, v, h) in enumerate(V)]}
        labo.write_json(labo.FICHIER, d)
    return F, vues, monkeypatch


def test_moule(L):
    F, vues, mp = L
    assert labo.moule("pompon") is None                              # rien de mesuré : comme avant
    vues("pompon", *[(f"Dans cette ville, {i}", 9, 80) for i in range(5)])
    F += [{"chaine": "pompon", "titre": f"Dans cette ville, {i}"} for i in range(5)]
    assert labo.coule("pompon")
    vus = []
    for k in range(3):                                               # elle coule : jamais deux fois le même moule
        m = labo.moule("pompon"); vus.append(m)
        F.append({"chaine": "pompon", "titre": {"etsi_fr": "Et si x", "regle_fr": "Si tu x", "secret": "Ta x"}[m]})
    assert sorted(vus) == ["etsi_fr", "regle_fr", "secret"]
    assert moules.reglage("pompon")["phrase"]
    vues("pancake", *[(f"In This Town, {i}", 1000, 80) for i in range(5)])
    F += [{"chaine": "pancake", "titre": f"In This Town, {i}"} for i in range(5)]
    assert not labo.coule("pancake") and labo.moule("pancake") == "whatif_en"      # un essai…
    F.append({"chaine": "pancake", "titre": "What if x"}); assert labo.moule("pancake") == "ville_en"      # … puis ce qui marche
    assert "1000 vues" in labo.film_depuis_short("pancake")


def test_recette(L):
    F, vues, mp = L
    A = [{"id": "a", "titre": "Giant blanket", "vues": 10**6, "x": 40, "court": True, "eq": "pancake"}, {"id": "r", "titre": "roblox town", "vues": 10**9, "x": 99}]
    mp.setattr(antennes, "explosions", lambda eq, j: A)
    r = labo.recette("pancake"); assert r["id"] == "a" and "Giant blanket" in labo.consigne(r)
    labo.noter("pancake", r, "In This Town, Share"); assert labo.recette("pancake") is None
    base = [(f"What if {i}", 100, 80) for i in range(4)]
    vues("pancake", *base, ("In This Town, Share", 900, 20)); assert labo.juger() == []      # trop jeune
    vues("pancake", *base, ("In This Town, SHARE!", 900, 60)); dit = []; assert labo.juger(dit.append) and "900 vues" in dit[0]
    assert labo.recette("pancake")["rejoue"]                         # gagnante : rejouée, 3 fois au plus
    for _ in range(2):
        labo.noter("pancake", labo.recette("pancake"), "In This Town, Share"); labo.juger()
    assert labo.recette("pancake") is None and "Labo" in labo.dire()


def test_code_refuse(monkeypatch):
    class R:
        status_code = 400
        def json(self): return {"error": "invalid_grant"}
    monkeypatch.setattr(Y.requests, "post", lambda *a, **k: R())
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET"): monkeypatch.setenv(k, "x")
    for code, mot in (("4/0Axyz", "Authorization code"), ("ya29.zzz", "Access token"), ("abc", "complet"), ("1//0abc", "annulé")):
        Y._vu.clear(); monkeypatch.setenv("YT_REFRESH_PANCAKE", code)
        e = Y.etat("pancake"); assert not e["ok"] and mot in e["dit"] and code not in e["dit"]
    Y._vu.clear()


def test_etat_jamais_perdu(tmp_path, monkeypatch):
    """Le bug du 31/12 : plans.json corrigé (fichier suivi) -> git pull refusé -> état perdu. Et un run parti avant la marque du poller."""
    g = lambda d, *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=d, capture_output=True, text=True)
    def g(d, *a, _g=g):
        r = _g(d, *a); assert r.returncode == 0, (a, r.stderr); return r.stdout
    nu, run, pol = (tmp_path / n for n in ("nu", "run", "pol"))
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(nu)], check=True)
    g(tmp_path, "clone", "-q", str(nu), str(pol))
    (pol / "data").mkdir(); (pol / "films3d/xx").mkdir(parents=True)
    (pol / "data/films3d.json").write_text('{"vieux": {"statut": "prêt"}}'); (pol / "films3d/xx/plans.json").write_text("{}"); (pol / "films3d/xx/film.json").write_text('{"format": "short"}')
    g(pol, "add", "-A"); g(pol, "commit", "-qm", "a"); g(pol, "push", "-q", "origin", "HEAD:main")
    g(tmp_path, "clone", "-q", "-b", "main", str(nu), str(run))
    (pol / "data/films3d.json").write_text(json.dumps({"vieux": {"statut": "prêt"}, "autre": {"statut": "prêt"}, "xx": {"statut": "lancé", "t": "z", "reprises": 1}}, indent=2)); g(pol, "commit", "-qam", "b"); g(pol, "push", "-q", "origin", "HEAD:main")
    monkeypatch.setenv("GITHUB_ACTIONS", "1")
    for k, v in (("ROOT", run), ("FILMS", run / "films3d"), ("ETAT", run / "data/films3d.json")): monkeypatch.setattr(film3d, k, v)
    def fab(n): (run / "films3d/xx/plans.json").write_text('{"corrige": 1}'); return "n'est pas parti, à mettre en ligne le 1"
    monkeypatch.setattr(film3d, "_fabriquer", fab)
    film3d.fabriquer("xx")
    g(run, "add", "data/"); g(run, "commit", "-qm", "c"); g(run, "pull", "-q", "--rebase", "-X", "theirs"); g(run, "push", "-q")
    fin = json.loads(g(nu, "show", "main:data/films3d.json"))
    assert set(fin) == {"vieux", "autre", "xx"} and fin["xx"]["statut"] == "prêt" and fin["xx"]["reprises"] == 1 and fin["xx"]["manuel"]


def test_pas_montree(L):
    """Pompon, 02/01/2027 : 0, 2 et 5 vues. Personne ne l'a vue : aucun format n'est condamné pour ça."""
    F, vues, mp = L
    r = {"id": "z", "titre": "s", "vues": 9, "x": 2, "rejoue": False}
    labo.noter("pompon", r, "Et si je flotte"); vues("pompon", *[(f"Dans cette ville, {i}", 300, 80) for i in range(4)], ("Et si je flotte", 3, 80))
    labo.juger(); d = labo.read_json(labo.FICHIER, {})["recettes"]["z"]
    assert d["verdict"] == "pas montrée" and d["essais"] == 0
