"""Hors ligne : agents de veille (fausse API, fausse IA), garde des chaînes, note de niche contrôlée sur nos vrais relevés du 28/12/2026."""
import datetime as dt
import json
import random
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from usine import chaines, llm, niche  # noqa: E402
from usine import veille  # noqa: E402
from usine.veille import agents, antennes, api, creation, formules, garde, memoire, methodes, moules, percer, rapport, signaux, tableau  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)
VUES = {}


def fausse(route, **p):
    rnd = random.Random(str(sorted(p.items())))
    if route == "search":
        return [{"id": {"videoId": f"v{rnd.randrange(400)}"}} for _ in range(p["maxResults"])]
    if route == "playlistItems":
        return [{"contentDetails": {"videoId": f"v{i}"}} for i in range(int(p["playlistId"][2:]) if p["playlistId"][2:].isdigit() else 3, 400, 13)][:30]
    if route == "commentThreads":
        return [{"snippet": {"topLevelComment": {"snippet": {"textDisplay": f"please do one about the grandma {i} @quelquun", "likeCount": 40}}}} for i in range(9)]
    if route == "channels":
        return [{"id": i, "snippet": {"title": i, "publishedAt": "2026-01-01T00:00:00Z"}, "statistics": {"subscriberCount": "3000", "videoCount": "30"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + i[1:]}}} for i in (p.get("id") or "c3").split(",")]
    out = []
    for i in p["id"].split(","):
        k = int(i[1:])
        VUES[i] = VUES.get(i, 30_000 + 900 * k) + 5000
        out.append({"id": i, "snippet": {"title": f"What If Your Mom Kept Secret {k}", "channelId": f"c{k % 13}", "channelTitle": "x", "publishedAt": (NOW - dt.timedelta(days=3 + k % 5)).isoformat()}, "contentDetails": {"duration": "PT12M"},
                    "statistics": {"viewCount": str(VUES[i]), "likeCount": "900", "commentCount": "40"}, "status": {"madeForKids": k % 50 == 7}})
    return out


def ia(prompt, **k):
    if "Tu es monteur" in prompt:
        return {**{c: v[0] for c, v in formules.CASES.items()}, "enjeu_s": 8, "relance_s": 25, "plan_s": True, "mots_min": 160, "mecanisme": "m", "accroche": "a"}
    if "ce que le public RÉCLAME" in prompt:
        return {"demandes": [{"equipe": "pancake", "demande": "une suite avec la grand-mère", "preuves": [0, 1, 9, 999, "x"]}, {"equipe": "pancake", "demande": "vu une fois", "preuves": [2]}, "cassé"]}
    if "Compare NOTRE" in prompt:
        return {"note": 70, "suit": ["x"], "corrections": [{"ou": "o", "probleme": "p", "remplacement": "r"}, "cassé"]}
    if "miniatures YouTube" in prompt:
        return {"images": [{"n": i, "personnages": "2", "texte": "aucun", "visage": "choc", "plan": "scène", "fond": "clair"} for i in range(99)] + [{"n": 1, "fond": "violet"}, "cassé"]}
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
    from usine import labo
    monkeypatch.setattr(labo, "FICHIER", tmp_path / "labo.json")
    monkeypatch.setattr(llm, "ask", ia)
    monkeypatch.setattr(requests, "get", lambda *a, **k: type("R", (), {"ok": True, "content": b"x", "raise_for_status": lambda s: None, "json": lambda s: {"items": [{"articles": [{"article": "Main_Page", "views": 9}, {"article": f"Page_{a[0][-2:]}", "views": 900}, {"article": "Stable", "views": 300}]}]}})())
    monkeypatch.setattr(memoire, "all_runs", list)
    monkeypatch.setattr(rapport, "all_runs", list)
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
    assert set(e["pannes"]) - {"formules"} == {f"création {c}" for c in agents.EQUIPES} | {"miniatures", "demandes du public"} and e["top"] and e["niches"]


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


# ------------------------------------------------------------------ mémoire, prédictions, méthodes (29/12/2026)
def avancer(monkeypatch, j):
    monkeypatch.setattr(api, "maintenant", lambda: NOW + dt.timedelta(days=j))


def test_predictions_jugees_une_seule_fois(bac, monkeypatch):
    veille.tourner()
    P = memoire.lire("prediction")
    assert P and all(p["bas"] <= p["valeur"] <= p["haut"] and p["source"] and p["confiance"] for p in P)
    ids = [p["cle"][3:] for p in P if p["cle"].startswith("yt:")]
    avancer(monkeypatch, 3)
    assert memoire.verifier({i: 10**9 for i in ids}, []) == 0      # avant l'échéance : rien
    avancer(monkeypatch, 7)
    vues = {p["cle"][3:]: p["valeur"] for p in P if p["cle"].startswith("yt:")}
    assert memoire.verifier(vues, []) == len(ids)
    avancer(monkeypatch, 8)
    assert memoire.verifier(vues, []) == 0                          # jamais jugée deux fois
    b = {x["categorie"]: x for x in memoire.bilan()}["vidéo repérée"]
    assert b["juste"] == 1 and b["erreur"] == 1.0


def test_calibrage_apprend(bac):
    assert memoire.calibrage()["origine"] == "hypothèse de départ"
    memoire.noter("resultat", [{"cle": str(i), "pred": str(i), "categorie": "vidéo repérée", "reste": .2 + i / 1000, "source": "t", "confiance": "mesuré"} for i in range(20)])
    c = memoire.calibrage()
    assert c["origine"] == "mesuré" and .2 <= c["bas"] <= c["centre"] <= c["haut"] < .23


def test_journal(bac):
    with pytest.raises(ValueError):
        memoire.noter("observation", [{"cle": "a"}])               # sans source : refusé
    l = {"cle": "a", "source": "s", "confiance": "mesuré", "valeur": 3}
    assert memoire.noter("observation", [l, l]) == 1 and memoire.noter("observation", [l]) == 0
    with open(next((bac / "journal").glob("*.jsonl")), "a") as f:
        f.write('{"coupé')                                          # arrêt brutal
    assert memoire.base().execute("select valeur from journal").fetchall() == [(3,)]


def test_depassement_compare_a_la_chaine(bac):
    V = api.videos(api.Budget(), [f"v{i}" for i in (13, 26, 399)])
    signaux.depassement(api.Budget(), V)
    assert V[2]["x"] > V[0]["x"] > 0
    b = api.Budget()
    signaux.depassement(b, V)
    assert b.pris == 0                                              # gardé 7 jours


def _suivi(n, bon, jours=20):
    """bon : la chaîne dépassée annonce la suite (x), pas la vitesse."""
    rnd, s = random.Random(1), {}
    for i in range(n):
        d0, x = (NOW - dt.timedelta(days=40 - i * jours // n)).date(), rnd.uniform(.1, 16)
        gain = 1000 * x if bon else rnd.uniform(1, 9999)
        s[str(i)] = {"titre": f"t{i}", "cid": f"c{i}", "ab": 9, "ne": d0.isoformat(), "f0": {"vues": rnd.randint(50_000, 60_000), "heures": 48, "ab": 9000, "aimes": 9, "comm": 1, "x": x}, "m": [[d0.isoformat(), 50_000], [(d0 + dt.timedelta(days=7)).isoformat(), 50_000 + 7 * gain]]}
    return s


def test_methodes(bac):
    assert "notes" not in methodes.comparer(_suivi(30, True))
    r = methodes.comparer(_suivi(200, True))
    assert r["propose"] in ("v2", "v4") and methodes.active() == "v1"      # proposé, jamais adopté tout seul
    assert methodes.comparer(_suivi(200, False))["propose"] is None         # du hasard ne fait pas changer de méthode
    assert methodes.rho([1, 2, 3], [1, 2, 3]) == 1 and methodes.rho([1, 1, 1], [1, 2, 3]) == 0


def test_signal_faible_demande_plusieurs_chaines(bac):
    j = lambda k: (NOW - dt.timedelta(days=k)).date().isoformat()
    f = lambda k, c, t: {"titre": t, "cid": c, "ab": 500, "ne": j(k), "m": [[j(0), 9000]]}
    s = {"vieux": {**f(20, "z", "zzz"), "m": [[j(20), 5]]}, **{f"a{k}": f(k, f"c{k}", "The haunted lighthouse") for k in (1, 2, 3)}, **{f"b{k}": f(k, "seule", "Dragon bakery") for k in (1, 2, 3, 4)}}
    r = signaux.faibles(s, ["the story"])
    assert len(r) == 1 and "lighthou" in r[0]["signal"] + "lighthou" and r[0]["etat"] == "émergent" and r[0]["chaines"] == 3
    s.pop("vieux")
    assert all(x["etat"].startswith("à confirmer") for x in signaux.faibles(s, []))


def test_contradicteur_et_calendrier(bac, monkeypatch):
    bouche = {"sous_1000": .6, "part_max": .5, "redite": .5, "n_petits": 30, "petits_100k": 0, "n_neufs": 9, "neufs_100k": 0}
    libre = {"sous_1000": .1, "part_max": .1, "redite": .05, "n_petits": 30, "petits_100k": 15, "n_neufs": 9, "neufs_100k": 4}
    assert signaux.saturation(bouche) > 70 and signaux.saturation(libre) < 15 and signaux.saturation({}) is None
    p = {"points": {"production": 9}, "sens": ""}
    assert len(signaux.contredire({"m": bouche, **p})) == 4 and signaux.contredire({"m": libre, **p}) == []
    monkeypatch.setattr(api, "maintenant", lambda: dt.datetime(2027, 4, 20, tzinfo=dt.timezone.utc))
    D = {e["quoi"]: e["date"] for e in signaux.calendrier()}
    assert D["Fête des mères aux États-Unis"] == "2027-05-09" and D["Fête des mères en France"] == "2027-05-30"


def test_suivi_rapide(bac, monkeypatch):
    veille.tourner()
    s = api.lire_suivi()
    for x in s.values():
        x["score0"] = 80
    api.ecrire_suivi(s)
    assert 0 < signaux.rapide() <= 50 and signaux.rapide() == 0     # pas deux fois en 5 h
    for h in (24, 48):
        monkeypatch.setattr(api, "maintenant", lambda h=h: NOW + dt.timedelta(hours=h))
        signaux.rapide()
    assert signaux.accelerations()


def test_tableau_protege(bac):
    veille.tourner()
    h = (bac / "tableau.html").read_text()
    assert "Les 3 meilleures pistes" in h and "None" not in h
    assert "<script" not in tableau.table(["a"], [["<script>x"], [tableau.lien("i", "<script>")]])


def _fiches(n, bien, ouv, x):
    return [{"id": f"{bien}{i}", "cid": f"c{i % 5}", "titre": "t", "x": x, "bien": bien, "duree": 600, "jour": "2026-12-29", **{k: None for k in (*formules.CASES, *formules.NOMBRES)}, "ouverture": ouv, "fin": "victoire", "relance_s": 20 if bien else 60, "accroche": "a", "mecanisme": "m", "faiblesse": ""} for i in range(n)]


def test_recette_compare_aux_ratees(bac, tmp_path):
    from usine.core import write_json
    a, b = formules.CASES["ouverture"][:2]
    write_json(bac / "formules.json", {"pancake": _fiches(3, True, a, 5)})
    assert not formules.recette("pancake")["sure"] and not formules.recette("pancake")["piste"]      # trop peu : aucune règle
    write_json(bac / "formules.json", {"pancake": _fiches(6, True, a, 5) + _fiches(4, False, b, .5)})
    r = formules.recette("pancake")
    assert [t["quoi"] for t in r["sure"]] == ["ouverture"] and [t["quoi"] for t in r["piste"]] == ["fin"]      # la même fin partout n'explique pas le succès
    assert r["nombres"]["relance_s"] == {"gagnantes": 20, "ratees": 60} and "RECETTE" in formules.pour_redacteur("pancake")
    f = tmp_path / "f" / "mom"
    f.mkdir(parents=True)
    write_json(f / "film.json", {"chaine": "pancake", "titre": "T"})
    (f / "texte.py").write_text('CH=[("A","""Hello."""),]\nraise SystemExit')
    assert formules._texte(f / "texte.py") == "[A]\nHello."                 # lu, jamais exécuté
    c = formules.controler_film(tmp_path / "f")
    assert c["film"] == "mom" and len(c["corrections"]) == 1 and formules.controler_film(tmp_path / "f") is None


def test_formules_gagnantes_et_ratees(bac):
    V = [{"id": f"i{k}", "cid": f"c{k}", "titre": "t", "x": x, "duree": 700, "equipe": "pancake"} for k, x in enumerate((9, 4, 3.5, 2, .5, .2))] + [{"id": "long", "cid": "z", "titre": "t", "x": 50, "duree": 9000, "equipe": "pancake"}]
    assert [(v["id"], b) for v, b in formules._candidats(V, "pancake", set())] == [("i0", True), ("i1", True), ("i5", False)]
    assert formules.regarder(V, ["pancake"]) == 3 and formules.regarder(V, ["pancake"]) == 2                # jamais deux fois la même


def test_rotation(tmp_path, monkeypatch):
    from usine import rotation as r
    monkeypatch.setattr(r, "FILE", tmp_path / "p.json")
    t = dt.datetime(2026, 12, 30, 10, tzinfo=r.PARIS)
    q = [r.reserver(n, c, t)[:16] for n, c in (("a", "pompon"), ("b", "pompon"), ("c", "pancake"), ("d", "mirabilium"), ("a", "pompon"))]
    assert q == ["2026-12-30T18:00", "2026-12-31T18:00", "2026-12-30T21:00", "2026-12-31T21:00", "2026-12-30T18:00"]
    assert r.reserver("a", "pompon", t + dt.timedelta(days=2))[:10] == "2027-01-01"      # place ratée : la suivante
    assert r.reserver("e", "pancake", dt.datetime(2027, 1, 5, 17, 0, tzinfo=r.PARIS))[11:16] == "21:00"      # 18 h trop proche pour l'envoi
    assert "Réserve" in r.bilan(t) and r.dire("2026-12-30T18:00:00+01:00") == "le 30/12 à 18 h"


# ------------------------------------------------------------------ Shorts « Dans cette ville… »
def _histoire(phrase="Dans cette ville,"):
    return {"regle": "si tu bâilles, tu changes de maison", "titre": f"{phrase} un bâillement te change de MAISON", "lignes": [f"{phrase} si tu bâilles, tu changes de maison."] + ["Et là, ta mère arrive dans le salon avec un très grand gâteau."] * 15 + ["{M|Pardon.}"]}


def test_ville_ecrit_un_film_complet(bac, monkeypatch):
    from usine import film3d, ville
    monkeypatch.setattr(ville, "ETAT", bac / "villes.json")
    monkeypatch.setattr(ville, "FILMS", bac / "films3d")
    monkeypatch.setattr(ville, "ROOT", bac)
    monkeypatch.setattr(ville, "DATA", bac)
    (bac / "voix").mkdir()
    T, x = ville.TROUPE["pompon"], _histoire()
    assert ville.defauts(x, T, []) == []
    assert ville.defauts({**x, "lignes": ["Bonjour.", *x["lignes"]]}, T, []) and ville.defauts({**x, "lignes": x["lignes"] + ["{Z|a}"]}, T, []) and ville.defauts({**x, "lignes": x["lignes"] + ["Il a 3 ans."]}, T, [])
    assert "règle déjà faite" in " ".join(ville.defauts(x, T, [x["titre"] + " " + x["regle"]]))
    plan = lambda i, **k: {"ligne": i, "decor": ("rue", "salon", "pas un décor", "cuisine")[i % 4], "cadre": "énorme", "qui": [{"n": "toi", "ou": "centre", "pose": "danse folle", "taille": 99}, {"n": "maman", "ou": "gauche"}, {"n": "Batman"}], "mot": "null", **k}
    rep = [{"textes": [x, {"lignes": []}, "cassé"]}, {"notes": [{"n": 0, "note": 90}]}, {"plans": [plan(i) for i in range(17)] + [plan(2, apres=2), plan(2, apres=3), plan(99), "cassé"], "musique": [[3, "tension"], ["x"]], "compteur": {"nom": "a", "valeurs": []}}]
    monkeypatch.setattr(ville, "_ask", lambda p, t: rep.pop(0))
    r = ville.fabriquer("pompon")
    assert "est écrit" in r, r
    d = next((bac / "films3d").iterdir())
    P, f = json.loads((d / "plans.json").read_text()), json.loads((d / "film.json").read_text())
    assert len(P["plans"]) == 18 and P["musique"][0] == ["0.0", "com"] and "compteur" not in P
    q = P["plans"][0]["qui"]
    assert [z["n"] for z in q] == ["toi", "maman"] and q[0]["pose"] == "debout" and q[0]["taille"] == 3 and {z["ou"] for z in q} == {"droite", "gauche"}
    assert f["chaine"] == "pompon" and f["format"] == "short" and film3d.NOM.fullmatch(d.name) and "« Pardon. »" in (bac / "voix" / f"{d.name}.json").read_text()
    assert json.loads((bac / "voix.json").read_text())[d.name]["statut"] == "a_lancer"


def test_ville_refuse_un_texte_moyen(bac, monkeypatch):
    from usine import ville
    monkeypatch.setattr(ville, "ETAT", bac / "villes.json")
    monkeypatch.setattr(ville, "_ask", lambda p, t: {"textes": [_histoire()]} if "Tu écris" in p else {"notes": [{"n": 0, "note": 70}]})
    assert ville.fabriquer("pompon").startswith("❌") and not (bac / "villes.json").exists() and ville.fabriquer("mirabilium").startswith("❌")


def test_buffer_youtube_bonne_chaine(monkeypatch):
    from usine import buffer_youtube as by
    comptes = [{"id": "ig", "service": "instagram", "name": "cestlepomponfr"}, {"id": "p", "service": "youtube", "name": "C'est le Pompon"}, {"id": "k", "service": "youtube", "name": "autre", "displayName": "PancakeProblems"}, {"id": "i", "service": "youtube", "name": "Icare"}]
    base = {"isDisconnected": False, "isLocked": False}
    monkeypatch.setattr(by, "secret", lambda n: "x")
    monkeypatch.setattr(by, "gql", lambda q, v=None: {"channels": [{**base, **c} for c in comptes]} if v else {"account": {"organizations": [{"id": "o"}]}})
    assert by.canal("pompon") == ("o", "p") and by.canal("pancake") == ("o", "k") and by.canal("mirabilium") is None
    comptes.append({"id": "p2", "service": "youtube", "name": "CestlePompon-d6k"})
    assert by.canal("pompon") is None                              # deux comptes possibles : rien ne part


def test_film_ecrit_tout_seul(bac, monkeypatch):
    from usine import film3d, filmauto as fa, ville
    for m in (ville, fa):
        monkeypatch.setattr(m, "ETAT", bac / f"{m.__name__}.json")
        monkeypatch.setattr(m, "FILMS", bac / "films3d")
        monkeypatch.setattr(m, "ROOT", bac)
        monkeypatch.setattr(m, "DATA", bac)
    (bac / "voix").mkdir()
    (bac / "films3d").mkdir()
    (bac / "idees.json").write_text(json.dumps({"pancake": {"idees": [{"titre": "Your Dog Is the Mayor", "concept": "the dog runs the town", "retenue": True, "note": 80}, {"titre": "Refusée", "concept": "x", "retenue": False, "note": 99}]}}))
    phrases = [f"The {a} {b} walks into the kitchen and quietly {c} your {e} before breakfast." for a in ("tall", "small", "tired") for b in ("mayor", "nurse", "baker") for c in ("steals", "paints", "sells", "hides") for e in ("sofa", "shoes", "spoon", "lamp")]
    note = {"v": 88}

    def ia(p, t):
        if "Construis le plan" in p:
            return {"titre": "Your Dog Is the Mayor", "chapitres": [{"nom": f"Part {k}", "evenements": "e"} for k in range(9)], "description": "d", "question": "q"}
        if "Écris les chapitres" in p:
            a = int(p.split("Écris les chapitres ")[1].split()[0])
            return {"chapitres": [{"nom": f"Part {k}", "lignes": phrases[k * 14:k * 14 + 13] + ["{M|Sit.}"]} for k in range(a, a + 3)]}
        if "relecteur" in p:
            return {"chapitres": [{"n": 1, "lignes": ["trop court"]}, "cassé"]}
        if "Juge sévère" in p:
            return {"note": note["v"], "defaut": "x"}
        n = p.split("TEXTE\n")[1].split("\nCATALOGUE")[0].count("\n") + 1
        return {"plans": [{"ligne": i, "decor": ("rue", "salon", "cour")[i % 3], "qui": [{"n": "you", "ou": "gauche"}, {"n": "mum", "ou": "droite"}], "bulle": {"n": "mum", "t": "Sit."}} for i in range(n)], "musique": [[0, "com"]]}
    monkeypatch.setattr(ville, "_ask", ia)
    r = fa.fabriquer("pancake")
    assert "est écrit" in r, r
    d = next((bac / "films3d").iterdir())
    P, f = json.loads((d / "plans.json").read_text()), json.loads((d / "film.json").read_text())
    assert len(P["plans"]) == 9 * 14 and P["plans"][-1]["l"] == "8.13" and len(P["musique"]) == 9 and P["mini"]["bulle"]["t"] == "Sit." and {p["decor"] for p in P["plans"]} == {"rue", "salon"}
    v = json.loads((bac / "voix" / f"{d.name}.json").read_text())
    assert list(v["parties"]) == ["p0", "p1", "p2", "p3", "p4"] and film3d.NOM.fullmatch(d.name) and "&v=1" not in f["rendu"] and len(f["chapitres"]) == 9
    assert "aucune bonne idée" in fa.fabriquer("pancake")              # une idée ne sert qu'une fois
    (bac / "usine.filmauto.json").unlink()
    (bac / "films.json").unlink()
    note["v"] = 70
    assert fa.fabriquer("pancake").startswith("❌") and len(list((bac / "films3d").iterdir())) == 1


def test_extrait_du_film(tmp_path, monkeypatch):
    from usine import film3d
    m, vus = tmp_path / "m", []
    m.mkdir()
    (m / "tl.json").write_text(json.dumps({"L": [{"c": 0, "i": 0, "t": .3, "d": 9, "x": "Il pleut  des chats."}, {"c": 0, "i": 1, "t": 10, "d": 9, "x": "b"}, {"c": 1, "i": 0, "t": 19.2, "d": 2, "x": "c"}]}))
    monkeypatch.setattr(film3d, "_sh", lambda c, d, **k: vus.append(([str(x) for x in c], k)))
    monkeypatch.setattr(film3d, "_short", lambda nom, f, ch, s, d: f"{nom}|{f['titre']}|{f['format']}")
    f = {"chaine": "pompon", "tl": "tl.json", "titre": "Film", "description": "a\n\nVoix IA.", "rendu": "f=x.js"}
    r = film3d.extrait("x", f, {}, m, tmp_path, tmp_path / "film.mp4")
    assert r.startswith("x-extrait|Il pleut des chats|short") and vus[0][0][4] == "19.15" and vus[0][1]["env"]["F"] == "f=x.js&v=1"      # jamais un mot du chapitre suivant
    assert "pas d'extrait" in film3d.extrait("x", {**f, "extrait": {"a": "0.0"}}, {}, m, tmp_path, tmp_path / "film.mp4")


def test_antennes(bac, monkeypatch):
    # sentinelles : une chaîne à 1 000 vues par film, un nouveau film à 9 000 en 20 h
    monkeypatch.setattr(niche, "_get", lambda route, **p: [{"contentDetails": {"videoId": f"z{i}"}} for i in range(7)] if route == "playlistItems" else [
        {"id": i, "snippet": {"title": f"T{i}", "channelId": "UCabc", "channelTitle": "Petite", "publishedAt": (NOW - dt.timedelta(hours=20 if i == "z0" else 200)).isoformat()}, "contentDetails": {"duration": "PT9M"}, "statistics": {"viewCount": "9000" if i == "z0" else "1000"}} for i in p["id"].split(",")])
    assert antennes.veiller() == []                        # personne à surveiller
    antennes.recruter([{"cid": "UCabc", "ab": 4000, "x": 5.0, "score": 60, "equipe": "pancake", "chaine": "Petite"}, {"cid": "UCgeant", "ab": 9_000_000, "x": 9.0, "score": 90, "equipe": "pancake"}])
    M = []
    a, = antennes.veiller(M.append)
    assert a["x"] == 9 and len(M) == 1 and "9 000 vues" in M[0] and antennes.veiller(M.append) == []          # pas deux fois en 6 h
    assert antennes.explosions("pancake") and not antennes.explosions("pancake_shorts") and "T" in antennes.pour_redacteur("pancake")
    # éclaireurs : l'expression doit venir de 2 chaînes ; sans trouvaille neuve elle est abandonnée
    api.ecrire_suivi({k: {"m": [[NOW.date().isoformat(), 9]], "titre": t, "cid": c, "ab": 1, "ne": NOW.date().isoformat(), "eq": "pancake", "x": 4} for k, c, t in (("a", "1", "My Evil Landlord Diary"), ("b", "2", "The EVIL landlord Returns"), ("c", "3", "Haunted Lighthouse Keeper"))})
    q = antennes.recherche_du_jour("pancake", ("what if you",))
    assert q == "evil landlord"
    for _ in range(2):
        antennes.noter_recherche("pancake", q, 0)
    assert not antennes.recherches()[0]["garde"] and antennes.recherche_du_jour("pancake", ("what if you",)) is None


def test_demandes_recomptees(bac):
    T = [{"id": f"v{i}", "equipe": "pancake", "comm": 50, "score": 80} for i in range(3)]
    d = antennes.demandes(api.Budget(50), T, ["pancake"])
    assert [q["demande"] for q in d["pancake"]] == ["une suite avec la grand-mère"] and d["pancake"][0]["personnes"] == 3 and d["pancake"][0]["videos"] == 2
    assert "@quelquun" not in (bac / "demandes.json").read_text()


def test_percer_compare_dans_la_meme_chaine(bac, monkeypatch):
    fiche = lambda i, t, v, h=200: {"id": i, "titre": t, "cid": "c", "vues": v, "heures": h, "duree": 60}
    V = [fiche(f"a{i}", f"Race a giant {i}", 100_000 + i) for i in range(6)] + [fiche(f"b{i}", f"Small steps {i}", 100 + i) for i in range(6)] + [fiche("jeune", "Race a giant now", 1, 5)]
    monkeypatch.setattr(api, "videos", lambda b, ids, abonnes=True: V)
    monkeypatch.setattr(percer, "_chaines", lambda: {f"UC{i}": "mirabilium" if i < 2 else "pancake" for i in range(6)})
    assert percer.mesurer(api.Budget()) == 6
    r = percer.bilan()
    g = next(t for t in r["traits"] if t["trait"] == "géant ou énorme quantité")
    assert r["chaines"] == 6 and r["videos"] == 72 and g["ecart"] == 50 and g["sur"]       # la vidéo de 5 h n'est pas comptée
    assert "[sûr]" in percer.pour_redacteur("pancake_shorts") and "FOOT" in percer.pour_redacteur("mirabilium_shorts") and "FOOT" not in percer.pour_redacteur("pompon") and "FILMS LONGS" in percer.pour_redacteur("pompon") and "FILMS LONGS" not in percer.pour_redacteur("pompon_shorts")
    assert "Shorts de 6 chaînes" in percer.en_clair()[0]


def test_percer_vide_ne_bloque_rien(bac):
    assert percer.bilan()["traits"] == [] and percer.pour_redacteur("pompon").startswith("CE QUI SÉPARE") and percer.en_clair() == ["Première mesure au prochain passage."]


def _chaines_moules(bac, recent, ancien, autre=0.5):
    from usine.core import write_json
    write_json(bac / "percer.json", {"chaines": {f"c{i}": {"eq": "pompon", "jour": "2026-12-29", "n": 20, "t": {}, "m": {"ville_fr": {"r": [recent] * 4, "a": [ancien] * 4}, "etsi_fr": {"r": [autre] * 4, "a": [0.2] * 4}}} for i in range(4)}})


def test_moule_epuise_change_au_deuxieme_jour(bac, monkeypatch):
    from usine import ville as _v
    monkeypatch.setattr(_v, "faits", lambda: [])
    from usine import ville
    dits = []
    _chaines_moules(bac, -1.2, 1.0)
    assert moules.etats()[-1]["etat"] == "épuisé" and moules.relever([], dits.append)["actif"] == {} and not dits     # un seul mauvais relevé ne change rien
    d = json.loads((bac / "moules.json").read_text()); d["epuise_depuis"]["pompon"] = "2026-12-01"; (bac / "moules.json").write_text(json.dumps(d))
    assert moules.relever([], dits.append)["actif"] == {"pompon": "etsi_fr"} and "Et si" in dits[0]
    assert ville.troupe("pompon")["phrase"] == "Et si" and ville.troupe("pancake")["phrase"] == "In this town," and "S'USENT" in moules.pour_redacteur()


def test_moule_qui_tient_ne_bouge_pas(bac):
    _chaines_moules(bac, 0.9, 1.0)
    assert moules.relever([])["actif"] == {} and moules.actif("pompon") == "ville_fr"


def test_moule_compare_au_meme_age():
    v = lambda t, j, n: {"titre": t, "heures": j * 24, "vues": n}
    V = [v("Dans cette ville, x", 5, 100), *[v("Autre", 5, 100)] * 3, v("Dans cette ville, y", 30, 9000), *[v("Autre", 30, 9000)] * 3]
    m = moules.reperer(V)["ville_fr"]
    assert m == {"r": [0.0], "a": [0.0]}                    # plus de vues parce que plus vieille : pas une chute


def test_nouveau_moule():
    E = [{"titre": f"My teacher is a dragon {i}", "cid": f"c{i}"} for i in range(3)] + [{"titre": "In this town, x y", "cid": f"d{i}"} for i in range(5)]
    assert moules.nouveaux(E) == [{"debut": "my teacher is", "chaines": 3}]


def test_trois_histoires_puis_un_autre_moule(monkeypatch):
    from usine import ville
    from usine.veille import moules
    F = [{"chaine": "pancake", "titre": f"In This Town, {i}"} for i in range(3)]
    monkeypatch.setattr(ville, "faits", lambda: F)
    monkeypatch.setattr(moules, "actif", lambda ch: moules.DEPART[ch])
    assert moules.reglage("pancake")["phrase"] != "In this town," and moules.reglage("pompon")["phrase"] == "Dans cette ville,"
    F.append({"chaine": "pancake", "titre": "What If your chair left"})
    assert moules.reglage("pancake")["phrase"] == "In this town,"
