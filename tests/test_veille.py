"""Hors ligne : agents de veille (fausse API, fausse IA), garde des chaînes, note de niche contrôlée sur nos vrais relevés du 28/12/2026."""
import datetime as dt
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from usine import chaines, llm, niche  # noqa: E402
from usine import veille  # noqa: E402
from usine.veille import agents, api, creation, garde, rapport  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)
VUES = {}


def fausse(route, **p):
    rnd = random.Random(str(sorted(p.items())))
    if route == "search":
        return [{"id": {"videoId": f"v{rnd.randrange(400)}"}} for _ in range(p["maxResults"])]
    if route == "playlistItems":
        return [{"contentDetails": {"videoId": f"v{i}"}} for i in range(int(p["playlistId"][2:]), 400, 13)][:30]
    if route == "channels":
        return [{"id": i, "snippet": {"title": i, "publishedAt": "2026-01-01T00:00:00Z"}, "statistics": {"subscriberCount": "3000", "videoCount": "30"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + i[1:]}}} for i in p["id"].split(",")]
    out = []
    for i in p["id"].split(","):
        k = int(i[1:])
        VUES[i] = VUES.get(i, 30_000 + 900 * k) + 5000
        out.append({"id": i, "snippet": {"title": f"What If Your Mom Kept Secret {k}", "channelId": f"c{k % 13}", "channelTitle": "x", "publishedAt": (NOW - dt.timedelta(days=3 + k % 5)).isoformat()}, "contentDetails": {"duration": "PT12M"},
                    "statistics": {"viewCount": str(VUES[i]), "likeCount": "900", "commentCount": "40"}, "status": {"madeForKids": k % 50 == 7}})
    return out


def ia(prompt, **k):
    if "MÉCANIQUES qui reviennent" in prompt:
        return {"mecaniques": [{"nom": "Parent secret", "promesse": "p", "preuves": [0, 1, 2, 3, 99, "x", True]}, {"nom": "Une seule chaîne", "preuves": [0]}]}
    if "Tu inventes" in prompt:
        return {"idees": [{"titre": t, "concept": "c"} for t in ("Grandpa Runs the Moon Bakery", "What If Your Mom Kept Secret 12", "The Lawsuit Against Breakfast", "Faible")] + ["cassé"]}
    return {"notes": [{"n": 0, "note": 88}, {"n": 1, "note": 90}, {"n": 2, "note": "79"}, {"n": 3, "note": None}]}


@pytest.fixture
def bac(tmp_path, monkeypatch):
    for m, noms in ((api, ("DOSSIER", "SUIVI")), (agents, ("DOSSIER", "NICHES", "DURABLES", "CONCU")), (creation, ("DOSSIER", "IDEES")), (rapport, ("DOSSIER",)), (garde, ("DOSSIER", "FILMS")), (veille, ("DOSSIER", "ETAT"))):
        for x in noms:
            v = getattr(m, x)
            monkeypatch.setattr(m, x, tmp_path if x == "DOSSIER" else tmp_path / v.name)
    monkeypatch.setattr(niche, "_get", fausse)
    monkeypatch.setattr(llm, "ask", ia)
    VUES.clear()
    return tmp_path


def test_passage_complet(bac):
    msg = veille.tourner()
    e = json.loads((bac / "historique.json").read_text())[-1]
    assert e["pannes"] == {} and 0 < e["unites"] <= api.PLAFOND, e
    for c, t in e["idees"].items():
        assert "Grandpa Runs the Moon Bakery" in t and "The Lawsuit Against Breakfast" in t      # retenues
        assert "What If Your Mom Kept Secret 12" not in t and "Faible" not in t                   # déjà faite / pas de note
    assert "Une seule chaîne" not in (bac / "rapport.md").read_text()
    assert "88/100" in msg and len(msg) < 4000 and "Trop tôt" in (bac / "rapport.md").read_text()
    veille.tourner()                                      # le lendemain : jamais deux fois la même idée
    assert "Grandpa" not in str(json.loads((bac / "historique.json").read_text())[-1]["idees"])


def test_panne_isolee(bac, monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("plus de quota")))
    veille.tourner()
    e = json.loads((bac / "historique.json").read_text())[-1]
    assert set(e["pannes"]) == {f"création {c}" for c in agents.EQUIPES} and e["top"] and e["niches"]


def test_plafond(monkeypatch):
    monkeypatch.setattr(niche, "_get", lambda *a, **k: [])
    b = api.Budget(150)
    b.get("search")
    with pytest.raises(RuntimeError):
        b.get("search")


def test_viralite():
    v = {"vues": 100_000, "heures": 72, "aimes": 2000, "comm": 100}
    petit, gros = api.viralite({**v, "ab": 5000}), api.viralite({**v, "ab": 5_000_000})
    assert petit > gros + 15 and 0 <= gros < petit <= 100
    assert api.viralite({**v, "ab": 5000, "heures": 24}) > petit


def test_phase():
    j = lambda *n: {"m": [[f"2026-12-{10 + i:02d}", x] for i, x in enumerate(n)]}  # noqa: E731
    assert api.phase(j(1, 2)) == "à confirmer"
    assert api.phase(j(0, 100, 300, 900, 2700)) == "émergente"
    assert api.phase(j(0, 1000, 2000, 2100, 2150)) == "en déclin"
    assert api.phase(j(0, 1000, 2000, 3000)) == "installée"


def test_note_sur_vrais_chiffres():
    """Nos vrais relevés : une niche où les petites chaînes percent doit passer devant une niche morte."""
    d = json.loads((ROOT / "data" / "marche_resultat.json").read_text())["niches"]
    N = {k: agents.noter_niche(k, v)["note"] for k, v in d.items()}
    assert N["what if you (histoire)"] == max(N.values())
    assert min(N["what if you (histoire)"], N["chaque X expliqué"], N["avions et accidents"], N["horreur animée"]) > max(N["philosophie"], N["histoire pour dormir"], N["énigmes"], N["survie vraie"]) + 20
    assert all(0 <= x <= 100 for x in N.values())


def test_une_video_une_chaine(tmp_path, monkeypatch):
    monkeypatch.setattr(chaines, "COMPTES", tmp_path / "comptes.json")
    a, c = {"platform": "youtube", "_id": "1", "username": "mirabilium-k4t"}, {"platform": "youtube", "_id": "2", "displayName": "C'est le Pompon"}
    assert chaines.choisir_compte("youtube", [c, a]) == chaines.choisir_compte("youtube", [a, c]) == "1"
    assert chaines.choisir_compte("tiktok", [a, c]) is None
    for L in ([c], [c, {**c, "_id": "3"}]):               # Mirabilium a disparu : jamais l'autre à sa place
        with pytest.raises(chaines.MauvaiseChaine):
            chaines.choisir_compte("youtube", L)
    assert chaines.choisir_compte("youtube", [c, {**a, "_id": "9"}]) == "9"                # reconnecté, bon nom
    t = {"platform": "tiktok", "id": "7"}                 # sans nom : retenu au premier passage, puis lui seul
    assert chaines.choisir_compte("tiktok", [t]) == chaines.choisir_compte("tiktok", [{"platform": "tiktok", "id": "8"}, t]) == "7"
    assert "\"7\"" not in (tmp_path / "comptes.json").read_text()
    assert chaines.exiger({"chaine": "mirabilium"})
    for f in ({}, {"chaine": "pompon"}, {"chaine": "inconnue"}):
        with pytest.raises(chaines.MauvaiseChaine):
            chaines.exiger(f)


def test_garde_monetisation():
    F = {"pancake": [{"titre": f"What If {x}?", "mecanique": m} for x, m in (("Dogs Voted", "a"), ("Rain Was Soup", "b"), ("Chairs Could Sue", "b"))], "pompon": [{"titre": "Ton chat devient maire du village", "resume": ""}]}
    o = lambda t, **k: garde.objections("pancake", {"titre": t, **k}, F)  # noqa: E731
    assert any("forme de titre" in x for x in o("What If Lamps Slept?"))
    assert not o("Your Neighbour Rents Out Silence", mecanique="c")
    assert any("mécanique" in x for x in o("Your Neighbour Rents Out Silence", mecanique="b"))
    assert any("deux chaînes" in x for x in o("Ton chat devient maire"))
    assert any("experts" in x for x in o("The Bitcoin Teacher"))
    F["pancake"][0]["prevu"] = F["pancake"][1]["prevu"] = "2027-01-04"
    assert not garde.cadence("pancake", dt.date(2027, 1, 6), F) and garde.cadence("pancake", dt.date(2027, 1, 12), F)


def test_repetitif_ecarte(bac, monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda p, **k: {"notes": [{"n": i, "note": 95, "repetitif": 8} for i in range(8)]} if "juge sévère" in p else ia(p))
    veille.tourner()
    assert not any(json.loads((bac / "historique.json").read_text())[-1]["idees"].values())


def test_langues():
    assert agents._recherche("what if (thaï)")[1] == "th" and agents._recherche("horreur animée") == ("animated horror stories", "en")
    assert all("|" not in agents._recherche(k)[0] for k in agents.MARCHES)


def test_deux_chaines_dans_zernio(tmp_path, monkeypatch):
    monkeypatch.setattr(chaines, "COMPTES", tmp_path / "comptes.json")
    a, c = {"platform": "youtube", "_id": "1", "displayName": "Mirabilium"}, {"platform": "youtube", "_id": "2", "displayName": "C'est le Pompon"}
    assert chaines.choisir_compte("youtube", [c, a], "pompon") == "2" and chaines.choisir_compte("youtube", [c, a]) == "1"
    with pytest.raises(chaines.MauvaiseChaine):           # Pancake pas encore reliée : ne prend jamais la place d'une autre
        chaines.choisir_compte("youtube", [c, a], "pancake")


def test_quotas(tmp_path, monkeypatch):
    from usine import quotas
    monkeypatch.setattr(quotas, "FILE", tmp_path / "q.json")
    monkeypatch.setitem(quotas.PLAFONDS, "pancake", 2)
    for _ in range(50):
        quotas.compter()
    with quotas.chaine("pancake"):
        quotas.compter(), quotas.compter()
        with pytest.raises(quotas.Plafond):
            quotas.compter()
    quotas.compter()                                      # Mirabilium continue
    monkeypatch.setattr(quotas, "chaine_du_film", lambda n: n[0])
    quotas.noter_voix("a1", 5)
    assert quotas.ordre_voix(["a2", "b1", "a3"]) == ["b1", "a2", "a3"]
