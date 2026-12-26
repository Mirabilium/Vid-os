"""Hors ligne : bilan, étude de la niche (fausse API), filtre d'accroches."""
import datetime as dt
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from usine import accroche, niche  # noqa: E402


def test_accroche():
    assert accroche.defauts("In this video we look at football")
    assert accroche.defauts("Football is a beautiful game played everywhere")
    assert accroche.defauts("You are leading the Champions League final in injury time, and you take off your best target man.")
    assert accroche.defauts("Nobody ever claps for the shots you take when the gym lights are off.", ["Nobody claps for the shots you take alone."])
    for ok in ("Five England players, one ball, and a genius.", "Bale was pushed off the grass and still scored.", "This is Messi. Watch where he goes.",
               "He never missed a single shot in his entire career.", "You missed the easiest shot of your life and the stadium went completely dead."):
        assert not accroche.defauts(ok, ["Every keeper dives to guess. Leo never moved."]), ok


def test_classement():
    now = dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc)
    v = lambda c, vues, j=10, d=30: {"titre": f"{c}{vues}", "chaine": c, "date": (now - dt.timedelta(days=j)).isoformat(), "vues": vues, "duree": d}  # noqa: E731
    L = [v("petite", 2000) for _ in range(9)] + [v("petite", 50000)] + [v("grosse", 900000) for _ in range(9)] + [v("grosse", 1000000)] + [v("neuve", 99999, j=0)] * 9
    top = niche.classer(L, now)
    assert [x["titre"] for x in top] == ["petite50000"] and top[0]["multiple"] == 25.0
    assert niche.duree("PT1H2M3S") == 3723 and niche.duree("PT58S") == 58 and niche.duree("P0D") == 0


def test_etude(tmp_path, monkeypatch):
    monkeypatch.setattr(niche, "FILE", tmp_path / "n.json")
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    monkeypatch.setattr(niche, "secret", lambda k: None)
    assert niche.etudier() == 0 and niche.pour_redacteur() == ""
    monkeypatch.setattr(niche, "secret", lambda k: "CLE")
    d = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)).strftime("%Y-%m-%dT00:00:00Z")

    def faux(route, **p):
        if route == "search":
            return [{"snippet": {"channelId": "c1"}}]
        if route == "channels":
            return [{"contentDetails": {"relatedPlaylists": {"uploads": "u1"}}}]
        if route == "playlistItems":
            return [{"contentDetails": {"videoId": str(i)}} for i in range(12)]
        return [{"snippet": {"title": f"T{i}", "channelTitle": "C", "publishedAt": d}, "statistics": {"viewCount": 80000 if i == "3" else 1000}, "contentDetails": {"duration": "PT30S"}}
                for i in p["id"].split(",")]
    monkeypatch.setattr(niche, "_get", faux)
    assert niche.etudier() == 1 and "×80" in niche.pour_redacteur() and niche.etudier() == 0 and "T3" in niche.resume()


def test_vues_zernio():
    from usine.stats import lire_zernio
    a = {"views": 84, "likes": 3, "comments": 1, "shares": 2, "saves": 0}
    assert lire_zernio({"postId": "x", "syncStatus": "synced", "analytics": a})["vues"] == 84
    assert lire_zernio({"posts": [{"analytics": a}]})["partages"] == 2
    assert lire_zernio({"postId": "x", "syncStatus": "pending", "analytics": {"views": 0}}) is None
    assert lire_zernio({"error": "x"}) is None


def test_tiktok_sans_lien():
    from usine.publish import sans_lien
    x = sans_lien("Messi walks away.\n\n▶️ Watch the full video on YouTube (@mirabilium-k4t): https://www.youtube.com/watch?v=abc\nSources: https://en.wikipedia.org/x https://a.b\nLike and follow.\n\n#Messi")
    assert "http" not in x and "@mirabilium-k4t)" in x and "Sources" not in x and x.endswith("#Messi")
    assert sans_lien("Which side? \nTag them.") == "Which side?\nTag them."


def test_compteur():
    from usine import foot
    P = lambda *e: {"compteur": 3, "plans": [{"texte": "a b", "type": "scene", **({"etape": x} if x else {})} for x in e]}  # noqa: E731
    assert foot.normalize(P(0, 1, 2, 2, 3), "neon")["compteur"] == 3
    for faux in (P(0, 1, 3, 2), P(0, 1, 2), P(0, 0), {"plans": [{"texte": "a", "type": "scene", "etape": 1}]}):
        d = foot.normalize(faux, "neon")
        assert d["compteur"] == 0 and not any("etape" in p for p in d["plans"])
    n = sum(foot.veut_compteur("TACTIQUE", {"titre": f"Sujet {i}"}) for i in range(400))
    assert 70 < n < 130 and not any(foot.veut_compteur("MOMENT", {"titre": f"Sujet {i}"}) for i in range(50))


def test_commentaires(tmp_path, monkeypatch):
    from usine import commentaires as c, llm, notify
    monkeypatch.setattr(c, "FILE", tmp_path / "c.json")
    monkeypatch.setattr(c, "secret", lambda k: "CLE")
    S = lambda i, t, ch: {"id": {"videoId": i}, "snippet": {"title": t, "channelTitle": ch, "channelId": ch, "description": "d"}}  # noqa: E731
    R = [S("a", "Messi &amp; Yamal <3", "Gros"), S("b", "NFL touchdown", "Gros2"), S("c", "Petit club", "Petit"), S("d", "Autre du même", "Gros"), S("e", "Final talk", "Gros3")]
    monkeypatch.setattr(c.niche, "_get", lambda route, **p: R if route == "search" else [{"id": i, "statistics": {"subscriberCount": 5000 if i == "Petit" else 900000}} for i in p["id"].split(",")])
    monkeypatch.setattr(llm, "ask", lambda *a, **k: {"commentaires": [{"n": 0, "texte": "Yamal at 19 looks calmer than Messi ever did, fight me."}, {"n": 1, "texte": "Check out my channel for more football analysis"}],
                                                      "sujets": [{"recherche": "Lamine Yamal", "commentaire": "Best winger alive right now, or are we rushing it?"}]})
    env = []
    monkeypatch.setattr(notify, "_api", lambda m, **k: env.append(k))
    assert c.du_jour() and len(env) == 1
    x = env[0]["text"]
    assert "youtu.be/a" in x and "youtu.be/e" not in x and "NFL" not in x and "Petit" not in x and "Yamal &lt;3" in x and "q=Lamine%20Yamal" in x
    assert not c.du_jour()                                # une seule fois par jour
    assert not c.valide("see https://x.y for my take on this") and not c.valide("nice")


def test_reponses(tmp_path, monkeypatch):
    from usine import notify, reponses as r
    monkeypatch.setattr(r, "FILE", tmp_path / "r.json")
    monkeypatch.setattr(r, "secret", lambda k: "CLE")
    monkeypatch.setattr(r.time, "sleep", lambda s: None)
    monkeypatch.setattr(notify, "send", lambda t: None)
    T = lambda m: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=m)).isoformat()  # noqa: E731
    K = lambda i, m, age=60, moi=False, rep=(): {"id": i, "message": m, "createdTime": T(age), "from": {"isOwner": moi}, "replies": list(rep), "canReply": True}  # noqa: E731
    coms = [K("a", "Ronaldo clears"), K("b", "are you a bot?"), K("c", "our first comment", moi=True), K("d", "too fresh", age=2), K("e", "old", age=99999),
            K("f", "nah", rep=[K("f1", "why not?", 50, True)]), K("g", "wrong tho", rep=[K("g1", "how so?", 50, True), K("g2", "messi was 21", 40)]), K("h", "nice")]
    P = {"id": "vid", "platform": "youtube", "accountId": "acc", "commentCount": 12, "permalink": "https://youtu.be/vid"}
    monkeypatch.setattr(r, "_get", lambda u, **p: {"comments": coms} if u.endswith("/vid") else {"data": [P], "meta": {}})
    dit = {"Ronaldo clears": "clears who, his own trophy cabinet?", "messi was 21": "fair, 21 it is", "nice": "Thanks for watching!"}
    monkeypatch.setattr(r, "rediger", lambda c, L, t: [{"n": i, "action": "repondre", "texte": dit[x["texte"]]} for i, x in enumerate(L)])
    envois = []
    monkeypatch.setattr(r, "envoyer", lambda p, x, t: envois.append((x["racine"], t)) or True)
    assert r.besoin() and not r.besoin()
    m = r.repondre()
    assert envois == [("a", "clears who, his own trophy cabinet?"), ("g", "fair, 21 it is")] and "are you a bot?" in m.split("À toi")[1]
    r.repondre()
    assert len(envois) == 2                                   # jamais deux fois au même
    for faux in ("As an AI, I love it", "I was at the stadium that night", "I'm not a bot lol", "great point mate", "check my channel", "https://a.b", ""):
        assert r.propre(faux, []) is None
    assert r.propre("clears who, his trophy cabinet?", ["clears who, his own trophy cabinet?"]) is None
    assert r.propre("honestly — yamal does it better", []) == "honestly, yamal does it better"
    assert "coupées" in r.commande("OFF") and not r.besoin() and "coupées" in r.repondre()


def test_triple(monkeypatch):
    from usine import foot
    P = lambda *t, **k: foot.normalize({"triple": True, "plans": [{"texte": x, "type": "scene"} for x in t], **k}, "neon")  # noqa: E731
    bon = ["You're marking Messi.", "One move is forbidden.", "Watch who tries it.", "He drops deep.", "You follow him.", "Goal behind you."]
    d = P(*bon, promesse="who tries it")
    assert d["triple"] and foot.defaut_triple(d, "neon") is None
    assert not P("This one is far too long for a hook", *bon[1:])["triple"] and not P(*bon[:5])["triple"]
    assert "TRIPLE ACCROCHE ABSENTE" in foot.defaut_triple(P(*bon[:5]), "neon")
    S = [{"titre": f"Sujet {i}"} for i in range(600)]
    n = [foot.veut_triple("REMISE", c) for c in S]
    assert 100 < sum(n) < 210 and not any(foot.veut_triple("REMISE", c) and foot.veut_compteur("REMISE", c) for c in S)
    vu = []
    monkeypatch.setattr(foot, "ask", lambda p, **k: vu.append(p) or {"accroche": 18, "scenario": 18, "originalite": 4, "critique": "", "promesse_tenue": False})
    monkeypatch.setattr(foot.scriptlint, "lint", lambda *a, **k: {"graves": []})
    e = foot.judge("REMISE", d, {}, None)
    assert e["scenario"] == 12 and "PROMESSE NON TENUE" in e["critique"] and "who tries it" in vu[0]
