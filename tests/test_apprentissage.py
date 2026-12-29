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
    monkeypatch.setattr(niche, "regarder", lambda top: 0)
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
        return [{"id": i, "snippet": {"title": f"T{i}", "channelTitle": "C", "publishedAt": d}, "statistics": {"viewCount": 80000 if i == "3" else 1000}, "contentDetails": {"duration": "PT30S"}}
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


def test_constructions(tmp_path, monkeypatch):
    from usine import llm
    monkeypatch.setattr(niche, "CONSTRUCTIONS", tmp_path / "c.json")
    top = [{"id": f"s{i}", "titre": f"T{i}", "multiple": 9.0 - i, "duree": 30, "format": "short"} for i in range(4)] + [{"id": "L", "titre": "Long", "multiple": 5.0, "duree": 600, "format": "long"},
          {"id": "XL", "titre": "XL", "multiple": 4.0, "duree": 5000, "format": "long"}]
    vu = []

    def faux(p, **k):
        vu.append((k["video"][-3:], k["fps"]))
        if k["video"].endswith("s1"):
            raise llm.LLMError("quota")
        return {"ouverture": "un ballon part", "rythme": "1 s", "relances": ["4 s : question", "9 s"], "fin": "boucle", "mecanisme": "réponse retenue https://spam.x @bob", "limite": ""}
    monkeypatch.setattr(llm, "ask", faux)
    assert niche.regarder(top) == 2 and [v[0] for v in vu] == ["=s0", "=s1", "v=L"] and vu[0][1] == 4 and vu[2][1] == 0.5
    x = niche.constructions("short")
    assert "réponse retenue" in x and "spam" not in x and "bob" not in x and "4 s : question ; 9 s" in x and "×9.0" in x
    assert "600 s" in niche.constructions("long") and niche.constructions("autre") == ""
    vu.clear()
    niche.regarder(top)
    assert "=s0" not in [v[0] for v in vu]                    # jamais deux fois la même


def test_ask_video(monkeypatch, tmp_path):
    from usine import llm
    env = []

    class R:
        status_code, text = 200, ""

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": '{"ok": 1}'}]}}]}
    monkeypatch.setattr(llm, "secret", lambda k: "CLE")
    monkeypatch.setattr(llm, "CACHE", tmp_path)
    monkeypatch.setattr(llm, "spend", lambda *a: None)
    monkeypatch.setattr(llm.requests, "post", lambda u, **k: env.append(k["json"]) or R())
    monkeypatch.setitem(llm.CFG["llm"], "pause_entre_appels_s", 0)
    assert llm.ask("x", video="https://www.youtube.com/watch?v=a", fps=4, use_cache=False) == {"ok": 1}
    assert {"fileData": {"fileUri": "https://www.youtube.com/watch?v=a"}, "videoMetadata": {"fps": 4}} in env[0]["contents"][0]["parts"] and env[0]["generationConfig"]["mediaResolution"] == "MEDIA_RESOLUTION_LOW"
    llm.ask("x", use_cache=False)
    assert "mediaResolution" not in env[1]["generationConfig"] and len(env[1]["contents"][0]["parts"]) == 1


def test_serie_que_fais_tu(monkeypatch):
    """Série écrite à la main : épisodes complets, un seul par jour à son heure, jamais deux fois."""
    from usine import core, foot
    eps = foot._serie("what_do_you_do")["episodes"]
    assert len({e["id"] for e in eps}) == len(eps) >= 10
    for e in eps:
        s = foot.script_episode(e)
        n = len(s["narration"].split())
        assert 6 <= len(s["plans"]) <= 9 and 50 <= n <= 85 and e["sources"] and e["question"], e["id"]
        assert all(x.startswith("seulement") and "pions" in x for x in foot.terrain.controle(s)), e["id"]      # gros plan voulu : pas les 22 joueurs
        assert len(s["youtube"]["titre"]) <= 100 and "http" not in s["tiktok"]["description"] + s["instagram"]["description"]
    monkeypatch.setattr(core, "all_runs", lambda *a: [{"episode": eps[0]["id"], "status": "done"}])
    assert foot.episodes_restants()[0]["id"] == eps[1]["id"]
    assert foot.serie_run("2026-12-28T00:00:00+01:00") is None and foot.serie_run(None) is None


def test_series_histoires(monkeypatch):
    """Big Dave et One Choice : alternance à 20 h, look pixel, textes courts, aucun fait à prouver."""
    from usine import accroche, core, foot
    for nom in ("big_dave", "one_choice", "true_story"):
        S = foot._serie(nom)
        assert len(S["episodes"]) >= 5
        for e in S["episodes"]:
            s = foot.script_episode(e, S)
            assert s["look"] == "pixel" and s["sigle"] == S["nom"] and 30 <= len(s["narration"].split()) <= 85 and len(s["plans"]) == len(e["plans"]), e["id"]
            assert not any(accroche.ecran(a) for a in [s["accroche"], *s["variantes"].values()]) and set(s["variantes"]) == {"tiktok", "instagram"}, e["id"]
            assert S["format"] != "LEGENDE" or (len(e["faits"]) >= 2 and len(e["sources"]) >= 2), e["id"]
    monkeypatch.setattr(core, "all_runs", lambda *a: [])
    assert foot.series_du_creneau("2026-12-29T20:00:00+01:00") == ["big_dave", "one_choice"]
    monkeypatch.setattr(core, "all_runs", lambda *a: [{"episode": "dave-var", "serie": "Big Dave", "status": "done"}])
    assert foot.series_du_creneau("2027-02-20T20:00:00+01:00")[0] == "one_choice"
    assert foot.series_du_creneau("2026-12-30T00:00:00+01:00") == []


def test_pause_basket(monkeypatch):
    from usine import core, foot
    monkeypatch.setitem(foot.FC, "basket_pause_jusqu_au", "2999-01-01")
    monkeypatch.setattr(core, "all_runs", lambda *a: [])
    assert foot.part_basket() == 0 and foot.sport(foot.rotation_pick()) == "foot"
    reel = {"keyword": "TACTIQUE", "foot": True, "auto": True, "status": "done", "videos": {}}
    monkeypatch.setattr(core, "all_runs", lambda *a: [reel])
    assert foot.base(foot.rotation_pick()) not in ("TACTIQUE", "MOMENT")          # jamais deux essais réels de suite
    monkeypatch.setitem(foot.FC, "basket_pause_jusqu_au", "2020-01-01")
    assert foot.part_basket() == 0.3


def test_versions_par_plateforme():
    """TikTok : ni lien, ni YouTube, ni appel au tag. Instagram : jamais « like ». YouTube : sources."""
    from usine import croissance as c
    t = c.legende("tiktok", "He kept the note. Send this to your keeper!", "a", "True Story", ["https://x.y"], "Animated with code.")
    assert "youtube" not in t.lower() and "http" not in t and "send this" not in t.lower()
    assert "https://x.y" in c.legende("youtube", "x", "a", "", ["https://x.y"], "m")
    assert all("like" not in c.legende("instagram", "x", str(i)).lower() for i in range(20))


def test_eclat_tiktok():
    from usine import foot
    P = [{"s": i * 2.0, "e": i * 2.0 + 2, "texte": "x"} for i in range(6)]
    P[3]["gros_plan"] = {"expression": "choc"}
    E = foot._eclat(P)
    assert E[0]["gros_plan"] and E[0]["e"] == E[1]["s"] == 0.9 and len(E) == 7 and foot._eclat([dict(p, gros_plan=None) for p in P])[0]["s"] == 0 


def test_musique_instagram(monkeypatch, tmp_path):
    """Sans page Facebook : aucune musique et pas de nouvel essai pendant 2 jours. Avec : la 1re piste utilisable. Refusée : la vidéo part quand même."""
    from usine import buffer_api as b
    monkeypatch.setattr(b, "_MUSIQUE", tmp_path / "m.json")
    monkeypatch.setattr(b, "secret", lambda k: "x")
    monkeypatch.setattr(b, "canal", lambda: ("o", "c"))
    n = []
    monkeypatch.setattr(b, "gql", lambda q, v=None: n.append(1) or {"instagramAudioCatalog": {"__typename": "ChannelRefreshRequired"}})
    assert b.choisir_musique(20) is None and b.choisir_musique(20) is None and len(n) == 1
    (tmp_path / "m.json").unlink()
    A = [{"id": "1", "title": "Short one", "duration": 5000, "type": "music"}, {"id": "2", "title": "Beat", "duration": 60000, "type": "music"}]
    envois = []

    def faux(q, v=None):
        if "Catalog" in q:
            return {"instagramAudioCatalog": {"__typename": "InstagramAudioCatalogSuccess", "audio": A}}
        envois.append(v["i"]["metadata"]["instagram"])
        return {"createPost": {"__typename": "InvalidInputError", "message": "piste"} if "audio" in envois[-1] else {"post": {"id": "9", "status": "scheduled"}}}
    monkeypatch.setattr(b, "gql", faux)
    monkeypatch.setattr(b, "envoyer", lambda p, o: "v")
    m = b.choisir_musique(20)
    assert m["id"] == "2"
    r = b.poster(tmp_path / "x.mp4", "t", "2027-01-01T10:00:00+01:00", m)
    assert r["statut"] == "programmée" and "audio" in envois[0] and "audio" not in envois[1]


def test_evolution(tmp_path, monkeypatch):
    from usine import evolue
    monkeypatch.setattr(evolue, "FICHIER", tmp_path / "evolution.json")
    monkeypatch.setattr(evolue, "all_runs", lambda: [])
    v = lambda plat, note, h=18, **e: {"plat": plat, "format": "short", "note": note, "heure": h, "essais": e, "serie": "", "triple": "accroche simple", "compteur": "sans compteur"}  # noqa: E731
    # trop peu de vidéos : on alterne, aucune conclusion
    E = evolue.bilan([v("youtube", 1.4, ouverture="visage"), v("youtube", -1, ouverture="rafale")])
    assert set(E["reglages"]["youtube/ouverture"]["parts"].values()) == {.5} and "pas assez" in E["reglages"]["youtube/ouverture"]["avis"]
    # une option nettement meilleure sort beaucoup plus souvent, l'autre jamais sous 10 %
    E = evolue.bilan([v("youtube", .9 + i % 3 * .1, ouverture="visage") for i in range(12)] + [v("youtube", -.8 + i % 3 * .1, ouverture="rafale") for i in range(12)])
    p = E["reglages"]["youtube/ouverture"]["parts"]
    assert p["visage"] >= .85 and p["rafale"] >= .1 and "gagne" in E["reglages"]["youtube/ouverture"]["avis"]
    t = [evolue.choisir("youtube", "ouverture", f"run{i}") for i in range(300)]
    assert 240 < t.count("visage") < 295 and evolue.choisir("youtube", "ouverture", "run1") == t[1] and "YouTube, première image" in evolue.texte()
    # l'heure ne se fait pas passer pour une idée : même écart partout entre 18 h et 22 h, options réparties pareil
    E = evolue.bilan([v("tiktok", 1.0 if h == 18 else -1.0, h, tempo=o) for h in (18, 22) for o in ("1.0", "1.08", "1.15") for _ in range(6)])
    assert "pas de différence" in E["reglages"]["tiktok/tempo"]["avis"] or max(E["reglages"]["tiktok/tempo"]["parts"].values()) < .6
    # sans recul : la moins essayée d'abord
    (tmp_path / "evolution.json").unlink()
    monkeypatch.setattr(evolue, "all_runs", lambda: [{"videos": {"tiktok": {"essais": {"tempo": o}}}} for o in ("1.0", "1.08")])
    assert evolue.choisir("tiktok", "tempo", "x") == "1.15"
    assert evolue.part("triple", 1 / 3) == 1 / 3 and evolue.classer_series(["a", "b"], "h", {"a": "A", "b": "B"}) == ["a", "b"]


def test_tiktok_francais(monkeypatch):
    from usine import core, foot, francais, lang, llm, voice
    R = type("R", (), {"d": {"episode": "vrai-pickles"}})
    S = foot._serie("true_story")
    e = next(x for x in S["episodes"] if x["id"] == "vrai-pickles")
    s = foot.script_episode(e, S)
    f = francais.version(R, s)
    assert f["langue"] == "fr" and len(f["plans"]) == len(s["plans"]) and "chien" in f["narration"] and " ?" not in f["narration"] and s["narration"].startswith("1966. Four")
    assert f["sigle"] == "Histoire vraie" and "http" not in f["tiktok"]["description"]
    with francais.parler():
        assert not lang.en() and voice.LANG == "fr"
    assert lang.en() and voice.LANG == "en"
    # script de l'IA : adapté si propre, sinon None (anglais gardé)
    R2 = type("R", (), {"d": {}})
    n = len(s["plans"])
    ok = {"textes": ["Il court vers le but."] * n, "lignes": [None] * n, "mots": {}, "petit": "Il court", "grand": "Vers le but", "titre": "Il court", "question": "Et toi ?"}
    monkeypatch.setattr(llm, "ask", lambda *a, **k: ok)
    assert francais.version(R2, s)["narration"].startswith("Il court")
    for mauvais in ({**ok, "textes": ok["textes"][:-1]}, {**ok, "textes": ["He runs with the ball."] * n}, {**ok, "grand": ""}):
        monkeypatch.setattr(llm, "ask", lambda *a, _m=mauvais, **k: _m)
        assert francais.version(R2, s) is None
    assert "Histoire vraie" in francais.legende("x", "True Story", False)
    T = core.read_json(francais.TEXTES, {})
    assert len(T) >= 60


def test_voix_off(tmp_path, monkeypatch):
    """Demande lancée une fois, incomplète refaite plus tard, et les sons arrivent sur une branche à part sans toucher au reste."""
    import json as js
    import shutil as sh
    import subprocess as sp
    from usine import voixlongue, voixoff
    if not sh.which("ffmpeg"):
        return
    g = lambda *a, c=None: sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=c, check=True, capture_output=True, text=True).stdout  # noqa: E731
    g("init", "-q", "--bare", str(tmp_path / "o.git"))
    d = tmp_path / "d"
    g("clone", "-q", str(tmp_path / "o.git"), str(d))
    (d / "voix").mkdir()
    (d / "voix/essai.json").write_text(js.dumps({"voix": "Achird", "parties": {"p0": "a", "p1": "b"}}))
    (d / "code.py").write_text("x")
    g("add", "-A", c=d); g("commit", "-qm", "1", c=d); g("push", "-q", "origin", "HEAD:main", c=d)  # noqa: E702
    for k, v in {"ROOT": d, "DEMANDES": d / "voix", "FILE": d / "voix.json"}.items():
        monkeypatch.setattr(voixoff, k, v)
    vrai = voixoff._git
    monkeypatch.setattr(voixoff, "_git", lambda *a, cwd=d, check=True: vrai(*a, cwd=cwd, check=check))
    (d / "voix.json").write_text(js.dumps({"essai": {"statut": "a_lancer"}}))
    assert voixoff.a_lancer() == "essai" and voixoff.a_lancer() is None
    ok = {"a"}

    def faux(texte, modele, voix, style, out):
        if texte not in ok:
            return False
        sp.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1", str(out)], check=True)
        return True
    monkeypatch.setattr(voixlongue, "gemini", faux)
    assert "1/2" in voixoff.enregistrer("essai")
    ok.add("b")
    assert "2/2" in voixoff.enregistrer("essai")
    assert set(g("ls-tree", "--name-only", "voix-essai", c=tmp_path / "o.git").split()) == {"p0.ogg", "p1.ogg", "etat.json"} and (d / "code.py").exists()
    assert "invalide" in voixoff.enregistrer("../x")


def test_apprendre_des_vrais_gagnants(monkeypatch):
    """28/12/2026 : TikTok (médiane 0 vue) dictait la recette ; et une vidéo relevée 12 h après sa sortie passait pour un échec."""
    from usine import stats
    t0 = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)
    iso = lambda h: (t0 + dt.timedelta(hours=h)).isoformat()  # noqa: E731

    def vid(plat, vues, d, titre, releve=60):
        return {"created": iso(0), "heure": iso(9), "keyword": "FICTION", "script": {}, "videos": {plat: {"post_url": "u", "stats": {"vues": vues}, "stats_t": iso(releve), "duration": d, "meta": {"titre": titre}}}}
    runs = [vid("youtube", 700 + i, 28, "The Keeper Who Sat Down") for i in range(6)] + [vid("youtube", 300 + i, 20, "A vs B") for i in range(6)]
    runs += [vid("tiktok", v, 15, "x") for v in (0, 0, 0, 0, 84)] + [vid("youtube", 5, 15, "trop tôt", releve=20)]
    monkeypatch.setattr(stats, "all_runs", lambda: runs)
    monkeypatch.setattr(stats, "read_json", lambda p, d=None: d)
    rows = stats._samples()
    assert {x["plat"] for x in rows} == {"youtube"} and len(rows) == 12
    F = stats.faits(rows)
    assert F["duree_s"] == [26, 32] and any("« A vs B » = 30" in x for x in F["lignes"])


def test_etincelles_et_note_idee():
    import datetime as dt
    from usine import foot, stats
    j = dt.date.today().isoformat()
    base = {"format": "short", "date": j, "theme": "DELIRE", "premiere_phrase": ""}
    rows = [dict(base, plat="youtube", titre=f"v{i}", vues=300) for i in range(20)] + [dict(base, plat="youtube", titre="hit", vues=1000)]
    rows += [dict(base, plat="tiktok", titre=f"t{i}", vues=1) for i in range(12)] + [dict(base, plat="tiktok", titre="faux", vues=80)]
    assert [e["titre"] for e in stats.etincelles(rows)] == ["hit"]          # TikTok presque à zéro : ignoré
    assert "1 sur 11" in stats.frequence_reussites(rows)
    bon = {"potentiel_viral": 7, "clarte": 7, "connu": 9, "inattendu": 8}
    assert foot.note_idee(bon) > foot.note_idee(dict(bon, connu=2)) and foot.note_idee({"potentiel_viral": "x"}) == 0


def test_playlist_serie_sans_doublon_ni_blocage(monkeypatch):
    from usine import publish
    class R:
        def __init__(s, d): s.d = d
        def raise_for_status(s): pass
        def json(s): return s.d
    faites = []
    monkeypatch.setattr(publish, "account_id", lambda *a: "a")
    monkeypatch.setattr(publish, "_zh", lambda: {})
    monkeypatch.setattr(publish.requests, "get", lambda *a, **k: R({"playlists": [{"id": f"PL{i}", "title": t} for i, t in enumerate(faites)]}))
    monkeypatch.setattr(publish.requests, "post", lambda *a, json=None, **k: (faites.append(json["title"]), R({"playlist": {"id": "PL0"}}))[1])
    assert publish.playlist_serie("One Match") == publish.playlist_serie("One Match") == "PL0" and len(faites) == 1
    assert publish.playlist_serie("") is None and publish.playlist_serie("Inconnue") is None
    def panne(*a, **k): raise OSError("coupure")
    monkeypatch.setattr(publish.requests, "get", panne)
    assert publish.playlist_serie("One Match") is None


def test_rafale_tiktok():
    """La rafale : 3 coups de 0,55 s, tous différents, jamais la chute, et l'histoire reste entière en durée."""
    from usine import foot
    P = [{"type": "pixel", "s": i * 3.0, "e": i * 3.0 + 3.0, "texte": f"p{i}", "personnages": [{"x": 0.5}]} for i in range(8)]
    P[3].update(personnages=[{"x": 0.4, "action": "tir"}], ballon={"a": "but"})
    P[4]["gros_plan"] = {"expression": "choc"}
    P[7]["gros_plan"] = {"expression": "choc"}
    R = foot._rafale(P)
    c = [p for p in R if p.get("coupe")]
    assert len(c) == 3 and [p["texte"] for p in c[:2]] == ["p3", "p4"] and "p7" not in [p["texte"] for p in c]
    assert R[3]["texte"] == "p0" and R[3]["s"] == 1.65 and R[-1] is P[-1] and all(a["e"] == b["s"] for a, b in zip(R, R[1:]))
    P[0]["e"] = P[1]["s"] = 2.0                             # 1er plan trop court : il devient le premier coup
    R = foot._rafale(P)
    assert R[0]["texte"] == "p0" and R[0]["coupe"] and R[3]["texte"] == "p1" and all(a["e"] == b["s"] for a, b in zip(R, R[1:]))
    assert foot._rafale(P[:4]) == P[:4]


def test_moules(monkeypatch):
    """Le même moule de titre ne revient pas sans arrêt (règle YouTube « generic or repetitive content »)."""
    from usine import core, foot
    assert foot.moule("The Bench Press Reality") == "la regle de" and foot.moule("Wall vs Story") == "duel" and foot.moule("The Goalkeeper Who Stopped Time") == "celui qui" and foot.moule("149-0") == ""
    monkeypatch.setattr(core, "all_runs", lambda: [{"script": {"titre": t}} for t in ("A vs B", "The Sulker vs The Spark", "Why Ronaldo left", "3-0 down")])
    assert foot.moules_uses() == {"duel"}


def test_equilibre(monkeypatch):
    """Une vidéo pour les vues, une solide pour la monétisation ; les formats au même moule ne sortent plus."""
    from usine import equilibre, foot
    h = lambda x: f"2027-02-20T{x}:00+01:00"  # noqa: E731
    F = ["REMISE", "MOTIVATION", "DELIRE", "FICTION", "MOMENT", "TACTIQUE"]
    assert equilibre.formats(F, h("14:00")) == ["DELIRE"] and equilibre.formats(F, h("16:00")) == ["FICTION", "MOMENT", "TACTIQUE"]
    assert equilibre.formats(["REMISE"], h("16:00")) == ["REMISE"]                    # jamais un créneau vide
    run = lambda i, k: {"foot": True, "status": "done", "heure": f"2027-01-{i + 1:02d}T14:00:00+01:00", "keyword": k}  # noqa: E731
    monkeypatch.setattr(equilibre, "all_runs", lambda: [run(i, "DELIRE" if i % 2 else "FICTION") for i in range(10)])
    assert equilibre.attendu() == "solide" and "5 solides, 5 pour les vues" in equilibre.bilan() and "✅" in equilibre.bilan()
    monkeypatch.setattr(equilibre, "all_runs", lambda: [run(i, "DELIRE") for i in range(10)])
    assert "⚠️" in equilibre.bilan()
    assert foot.base(foot.rotation_pick(h("14:00"))) == "DELIRE" and foot.base(foot.rotation_pick(h("20:00"))) in ("FICTION", "MOMENT", "TACTIQUE")


def test_radar(tmp_path, monkeypatch):
    """Une petite chaîne à 1 M passe devant une grosse ; les vidéos pour enfants et les trop grosses chaînes sont écartées ; un seul message par relevé."""
    from usine import llm, niche, radar
    now = dt.datetime.now(dt.timezone.utc)
    j = (now - dt.timedelta(days=4)).isoformat().replace("+00:00", "Z")
    v = lambda t, c, vues, ab, d=40: {"titre": t, "chaine": c, "vues": vues, "abonnes": ab, "date": j, "duree": d}  # noqa: E731
    T = radar.classer([v("What if you", "petite", 1_000_000, 6000), v("Autre", "moyenne", 1_000_000, 200_000), v("Baby song", "bebe", 9_000_000, 100), v("Star", "geante", 9_000_000, 5_000_000), v("Bide", "x", 900, 10)], now)
    assert [x["chaine"] for x in T] == ["petite", "moyenne"]
    monkeypatch.setattr(radar, "FILE", tmp_path / "radar.json")
    monkeypatch.setattr(radar, "secret", lambda k: "x")

    def faux(route, **p):
        if route == "search":
            return [{"id": {"videoId": "a"}}]
        if route == "videos":
            return [{"id": "a", "snippet": {"title": "What if you", "channelTitle": "petite", "channelId": "c", "publishedAt": j}, "statistics": {"viewCount": "1000000"}, "contentDetails": {"duration": "PT10M"}}]
        return [{"id": "c", "statistics": {"subscriberCount": "6000"}}]
    monkeypatch.setattr(niche, "_get", faux)
    monkeypatch.setattr(llm, "ask", lambda *a, **k: {"mecaniques": [{"mecanique": "tu es dans l'histoire", "numeros": [0, 9], "format": "long", "idee": "Called up by mistake", "histoire": "h", "pourquoi": "p"}]})
    assert radar.etudier() == 1 and radar.etudier() == 0                     # une fois par semaine
    assert "Called up by mistake" in radar.pour_redacteur("long") and radar.pour_redacteur("short") == ""
    assert "6 000 abonnés" in radar.resume() and radar.resume() is None


def test_statistiques_niche():
    """Un vrai effet est trouvé, à taille de chaîne égale ; le hasard ne l'est pas. Les mesures d'image voient un projecteur."""
    import random

    import cv2
    import numpy as np
    from usine import statsniche as s
    rng, V = random.Random(4), []
    for i in range(500):
        toi, lum, ab = rng.random() < .5, rng.gauss(0, 1), 10 ** rng.uniform(1, 6)
        V.append({"format": "short", "duree": rng.randint(10, 100), "age": rng.uniform(3, 28), "abonnes": ab, "vues": int(10 ** (1 + .5 * np.log10(ab + 10) + .5 * toi + .35 * lum + rng.gauss(0, .6))), "sujet": "a",
                  "t": {n: (toi if n == "s'adresse à toi" else rng.random() < .4) for n in s.TITRE}, "i": {"centre plus clair que les bords": lum, "bruit": rng.random()}})
    R = {x["mesure"]: x for x in s.comparer(V)}
    assert R["s'adresse à toi"]["sur"] and 2 < R["s'adresse à toi"]["fois"] < 5 and R["centre plus clair que les bords"]["fois"] > 2
    assert sum(x["sur"] for x in R.values()) <= 4 and not R["bruit"]["sur"]
    noir = np.full((360, 640, 3), 15, np.uint8)
    spot = noir.copy()
    cv2.circle(spot, (320, 180), 80, (90, 220, 250), -1)
    octets = lambda im: cv2.imencode(".png", im)[1].tobytes()  # noqa: E731
    a, b = s.image(octets(spot)), s.image(octets(np.full((360, 640, 3), (60, 200, 60), np.uint8)))
    assert a["centre plus clair que les bords"] > 40 and abs(b["centre plus clair que les bords"]) < 2 and b["part de vert"] > .9 and s.image(b"x") == {}
    t = s.resume({"videos": 500, "chaines": 400, "mesures": list(R.values()), "sujets": []})
    assert "fois plus de vues" in t and "s'adresse à toi" in t


def _faux_zernio(monkeypatch, valide=True, creation=202, corps=None):
    """Zernio simulé : rend la liste des appels."""
    from usine import publish as P
    appels = []

    class R:
        def __init__(self, c, j): self.status_code, self._j, self.text = c, j, str(j)
        def json(self): return self._j
        def raise_for_status(self): assert self.status_code < 400

    def post(url, **k):
        appels.append((url, k.get("json")))
        if url.endswith("/validations"):
            return R(200, {"valid": valide, "issues": []})
        if url.startswith(P.ZERNIO2):
            return R(creation, corps or {"id": "p1", "status": "publishing", "platforms": [{"platformPostUrl": "https://x/1"}]})
        return R(201, {"post": {"_id": "p0", "platforms": [{"platformPostUrl": "https://x/0"}]}})
    monkeypatch.setattr(P.requests, "post", post)
    monkeypatch.setattr(P.requests, "get", lambda url, **k: R(200, {"data": [{"id": "p9", "status": "scheduled", "platforms": []}]}))
    monkeypatch.setattr(P, "_zh", lambda: {})
    monkeypatch.setattr(P, "account_id", lambda *a: "acc")
    P._ENGAGES.clear()
    return P, appels


META = {"titre": "T", "description": "d", "hashtags": ["#foot"], "tags": ["#a"]}


def test_zernio_v2_tiktok(monkeypatch):
    P, A = _faux_zernio(monkeypatch)
    assert P.zernio_post("tiktok", "https://v", META, "k1")["url"] == "https://x/1"
    b = A[-1][1]
    o = b["platforms"][0]["platformOptions"]
    assert o["privacyLevel"] == "PUBLIC_TO_EVERYONE" and o["videoMadeWithAi"] is not None and o["expressConsentGiven"]
    assert "tiktokSettings" not in b and "platformSpecificData" not in b["platforms"][0] and len(A) == 2


def test_zernio_v2_refus_passe_en_v1(monkeypatch):
    P, A = _faux_zernio(monkeypatch, valide=False)
    assert P.zernio_post("youtube", "https://v", META, "k2")["url"] == "https://x/0"
    assert not any(u == f"{P.ZERNIO2}/posts" for u, _ in A)          # rien n'a été créé en v2 : pas de doublon possible


def test_zernio_v2_jamais_deux_fois(monkeypatch):
    P, A = _faux_zernio(monkeypatch, creation=503, corps={"error": {"code": "temporarily_unavailable"}})
    for _ in range(2):
        try:
            P.zernio_post("youtube", "https://v", META, "k3")
            raise AssertionError
        except P.PublishError:
            pass
    assert not any(u.startswith(P.ZERNIO) for u, _ in A)              # création incertaine : l'ancienne version ne repasse jamais derrière


def test_zernio_v2_cle_deja_vue(monkeypatch):
    P, A = _faux_zernio(monkeypatch, creation=422, corps={"error": {"code": "idempotency_key_reused"}})
    assert P.zernio_post("youtube", "https://v", META, "k4")["post_id"] == "p9"
