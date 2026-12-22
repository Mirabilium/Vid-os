"""Écrit tout seul les posts des jours suivants (Instagram en images, YouTube en texte / sondage / quiz) : POSTSAUTO.

- lancé par le poller dès qu'il reste moins de `reserve` posts Instagram d'avance ; écrit 2 jours d'un coup dans data/posts/<jour>.json + .zip ;
- foot au sens large : avis tranchés, débats, souvenirs, choix impossibles, « compose ton équipe », futur, tactique, histoires, quiz ;
- JAMAIS de news. Un post qui contient un fait (histoire, quiz) vient d'un article Wikipédia, avec une phrase copiée mot pour mot et vérifiée par le code ;
- un juge relit tout ; ce qui est refusé est jeté, jamais réparé à la va-vite."""
from __future__ import annotations

import datetime as dt
import json
import re
import tempfile
import unicodedata
import zipfile
from pathlib import Path

from . import croissance, notify
from .core import CFG, DATA, log, read_json, write_json
from .posts import AUTO, _tous, series

INSTAGRAM, YOUTUBE = "instagram", "youtube"
NEWS = re.compile(r"\b(breaking|today|tonight|yesterday|tomorrow|this (week|weekend|month|season|summer|january)|last (night|week|weekend|season)|next (match|game|week|season)|rumou?rs?|"
                  r"transfer (news|window)|just (won|lost|signed|scored|been)|currently|right now|so far|sacked|injur\w+|signs? for|2026|2027)\b", re.I)
SENSIBLE = re.compile(r"\b(war|died in|death|suicide|rape|racis\w+|religio\w+|politic\w+|israel|palestin\w+|ukrain\w+|russia\w*|gay|nazi|terror\w*|disaster|heysel|hillsborough|munich air|bet|betting|odds|gambl\w+)\b", re.I)
RUB = {"HOT TAKE", "FINISH THE SENTENCE", "YOUR STORY", "THE DEBATE", "THE FUTURE", "WOULD YOU RATHER", "ONE HAS TO GO", "START, BENCH, SELL", "BUILD YOUR TEAM", "YOU'RE THE COACH", "THE STORY", "QUIZ"}

IDEES = """You run the community posts of MIRABILIUM, an English-language football channel (tactics, legends, great stories). Write posts that make people ANSWER.
Voice: a friend who loves football. Short, concrete, warm, sometimes funny. No hype, no emojis, no "what do you think, guys".

Write {n} posts: {ig} for "instagram", {yt} for "youtube". Go WIDE: tactics, legends, positions, fans, childhood memories, stadiums, rules, kits, goalkeepers, coaches, international football, women's football, the future of the game, amateur football, impossible choices.
At most 2 posts on the same player or club in the whole batch. Mix the formats: never two of the same format in a row. At most a third may be A/B/C/D choices; the others ask for an opinion, a memory, a name or an argument.

STRICT RULES
- TIMELESS. No news, no results, no current season, no transfers, no form, no injuries, no "right now". It must still work in a year.
- NO FACTUAL CLAIM: no number, record, date, score, title count or anecdote. Only opinions, choices and questions. (Facts are handled elsewhere.)
- Nothing insulting about a player, a club, a country or a gender. No politics, religion, tragedy, violence or betting.
- A real debate: both sides must be defendable. Not a question with one obvious answer.
- Not a repeat, not even reworded, of these posts already used:
{deja}

Instagram formats (field "type"):
- "ouverte": {{"tag": "HOT TAKE" | "FINISH THE SENTENCE" | "YOUR STORY" | "THE FUTURE", "titre": max 60 characters, "texte": one line that asks for the answer, max 70 characters}}
- "question": {{"rubrique": "THE DEBATE" | "WOULD YOU RATHER" | "ONE HAS TO GO" | "START, BENCH, SELL" | "YOU'RE THE COACH", "titre": max 50 characters, "choix": 2 to 4 answers of max 18 characters each}}
- "budget": {{"titre": "You have *$9*. Build your ...", "colonnes": 3 position names, "lignes": 5 rows [5,name,name,name] to [1,name,name,name], short surnames, all real, famous and in the right position}} (at most one)
In "titre", put *stars* around the one or two words that matter. "legende": the Instagram caption, 1 to 3 short sentences that add something to the image and end with a question, then 3 or 4 hashtags.
YouTube formats: "texte" (an open question, max 180 characters) or "sondage" (question max 140 characters + "choix": 2 to 4 answers of max 40 characters).

Answer in JSON: {{"posts": [{{"plateforme": "instagram", "type": "...", ..., "legende": "..."}}, {{"plateforme": "youtube", "type": "texte" | "sondage", "texte": "...", "choix": [...]}}], "articles": [6 English Wikipedia article titles about timeless football stories: famous old matches, retired legends, tactical inventions, stadiums, odd rules. Not used before: {arts}]}}"""

FAITS = """You write for MIRABILIUM, an English-language football channel. Below are Wikipedia articles. Use ONLY what they say.

1) {h} stories for Instagram ("histoire"): a carousel of 4 pages that a 15-year-old follows easily. Page 1 hooks without giving the end; pages 2 and 3 move the story; page 4 is the ending. Each page: "titre" (max 34 characters, *stars* around the key word), "texte" (one or two short sentences, max 130 characters), "preuve" (a passage copied WORD FOR WORD from the article, 6 to 30 words, that proves what the page says). Each story from a different article.
2) {q} quizzes: "question" (max 120 characters), "choix" (4 answers of max 18 characters, only one right), "bonne" (the right answer, identical to one of the choices), "explication" (max 80 characters), "preuve" (WORD FOR WORD from the article, containing the right answer). Fun to guess, not a date to memorise.
No tragedy, politics, violence or scandal. No current season. Explain who people are. "legende": Instagram caption, 1 or 2 short sentences ending with a question, then 3 or 4 hashtags.

{articles}

Answer in JSON: {{"histoires": [{{"article": "exact title", "legende": "...", "pages": [4 pages]}}], "quiz": [{{"article": "exact title", "question": "...", "choix": [...], "bonne": "...", "explication": "...", "preuve": "...", "legende": "..."}}]}}"""

JUGE = """You are the strict editor of an English-language football channel. For each numbered post, answer false in "ok" if ANY of these is true:
- it states something factual that is wrong, doubtful or tied to the present moment (news, form, current club or season);
- a player is listed in a clearly wrong position, or a name is misspelled;
- it insults or mocks someone, or touches politics, religion, tragedy or betting;
- the answer is obvious, the question is dull or confusing, or the English sounds translated;
- it repeats another post of the list (keep the better one).
Posts:
{posts}

Answer in JSON: {{"notes": [{{"n": 1, "ok": true, "interet": 0 to 10, "raison": "short"}}]}}"""


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _prouve(preuve: str, article: str) -> bool:
    p = _norm(preuve)
    return len(p.split()) >= 5 and p in _norm(article)


def _nombres_ok(texte: str, preuve: str) -> bool:
    """Chaque nombre affiché doit être dans la phrase source."""
    dispo = set(re.findall(r"\d+", preuve))
    return all(n in dispo for n in re.findall(r"\d+", texte))


def _court(s, n) -> bool:
    return isinstance(s, str) and 2 <= len(s.replace("*", "").strip()) <= n


def _texte_de(p: dict) -> str:
    return " ".join([croissance.sans_appel(p.get("texte", ""))] + [str(v) for x in p.get("pages", []) for v in (x.get("titre"), x.get("texte"), *(x.get("choix") or [])) if v] + (p.get("sondage", {}).get("choix") or []))


def _legende(s) -> str | None:
    s = (s or "").strip()
    tags = re.findall(r"#\w+", s)[:4]
    corps = re.sub(r"\s*#\w+", "", s).strip()
    return f"{corps}\n\n{' '.join(tags)}" if 20 <= len(corps) <= 400 and tags else None


def _opinion(x: dict, k: int) -> dict | None:
    """Une idée de l'IA → un post, ou None si elle ne respecte pas le format."""
    t = x.get("type")
    if x.get("plateforme") == YOUTUBE:
        if t == "texte" and _court(x.get("texte"), 200):
            return {"plateforme": YOUTUBE, "texte": x["texte"].replace("*", ""), "sondage": {"type": "texte"}}
        ch = x.get("choix") or []
        if t == "sondage" and _court(x.get("texte"), 160) and 2 <= len(ch) <= 4 and all(_court(str(c), 60) for c in ch) and len(set(ch)) == len(ch):
            return {"plateforme": YOUTUBE, "texte": x["texte"].replace("*", ""), "sondage": {"type": "sondage", "choix": [str(c) for c in ch]}}
        return None
    leg = _legende(x.get("legende"))
    if not leg or not _court(x.get("titre"), 75):
        return None
    base = {"plateforme": INSTAGRAM, "texte": leg, "source": "Our question to you", "rubrique": ""}
    if t == "ouverte" and x.get("tag") in RUB and _court(x.get("texte"), 90):
        return {**base, "pages": [{"type": "ouverte", "tag": x["tag"].capitalize(), "titre": x["titre"], "texte": x["texte"], "fond": {"HOT TAKE": "rouge", "YOUR STORY": "bleu", "THE FUTURE": "nuit"}.get(x["tag"], "vert")}]}
    ch = [str(c) for c in x.get("choix") or []]
    if t == "question" and x.get("rubrique") in RUB and 2 <= len(ch) <= 4 and all(_court(c, 22) or c.isdigit() for c in ch) and len(set(ch)) == len(ch):
        return {**base, "rubrique": x["rubrique"], "pages": [{"type": "question", "titre": x["titre"], "choix": ch, "nom": 60, "corps": 140}]}
    li = x.get("lignes") or []
    if t == "budget" and len(x.get("colonnes") or []) == 3 and [r[0] for r in li if r] == [5, 4, 3, 2, 1] and all(len(r) == 4 and all(_court(n, 14) for n in r[1:]) for r in li):
        return {**base, "rubrique": "BUILD YOUR TEAM", "source": "All-time picks", "pages": [{"type": "budget", "titre": x["titre"], "colonnes": x["colonnes"], "lignes": li}]}
    return None


POS = [[540, 400], [300, 500], [780, 420], [540, 330]]


def _histoire(x: dict, arts: dict) -> dict | None:
    a, pg, leg = arts.get(x.get("article")), x.get("pages") or [], _legende(x.get("legende"))
    if not a or len(pg) != 4 or not leg:
        return None
    for p in pg:
        if not (_court(p.get("titre"), 44) and _court(p.get("texte"), 165) and _prouve(p.get("preuve"), a["texte"]) and _nombres_ok(p["titre"] + " " + p["texte"], p["preuve"])):
            log.info("histoire refusée (%s) : %s", x["article"], p)
            return None
    return {"plateforme": INSTAGRAM, "texte": leg, "rubrique": "THE STORY", "source": f"Wikipedia: {a['titre'][:34]}", "preuves": [p["preuve"] for p in pg], "article": a["titre"],
            "pages": [{"type": "recit", "pos": POS[i], "titre": p["titre"], "texte": p["texte"], "num": "", "corps": 128} for i, p in enumerate(pg)]}


def _quiz(x: dict, arts: dict, ou: str) -> dict | None:
    a, ch, b = arts.get(x.get("article")), [str(c) for c in x.get("choix") or []], str(x.get("bonne"))
    if not a or len(set(ch)) != 4 or b not in ch or not _court(x.get("question"), 140) or not _prouve(x.get("preuve"), a["texte"]) or _norm(b) not in _norm(x["preuve"]):
        return None
    if not _nombres_ok(x["question"] + " " + (x.get("explication") or ""), x["preuve"]) or not all(len(c) <= 24 for c in ch):
        return None
    base = {"plateforme": ou, "article": a["titre"], "preuves": [x["preuve"]]}
    if ou == YOUTUBE:
        return {**base, "texte": x["question"].replace("*", ""), "sondage": {"type": "quiz", "choix": ch, "bonne": b, "explication": (x.get("explication") or "")[:100]}}
    leg = _legende(x.get("legende"))
    return {**base, "texte": leg, "rubrique": "QUIZ", "source": f"Wikipedia: {a['titre'][:34]}",
            "pages": [{"type": "question", "titre": x["question"], "choix": ch, "corps": 112, "nom": 58},
                      {"type": "ouverte", "tag": "The answer", "titre": f"*{b}*", "texte": x.get("explication") or "", "fond": "vert"}]} if leg else None


def _creneaux(plateforme: str, n: int) -> list[str]:
    """Les n prochains créneaux libres après le dernier post prévu. YouTube : 3 posts les jours impairs, 4 les pairs (7 par 48 h, sa limite)."""
    hs = CFG["posts_images"]["creneaux"]
    prev = [p["quand"] for s, _ in series() for p in s["posts"] if p["plateforme"] == plateforme]
    fin = max(prev + [(dt.datetime.now() + dt.timedelta(hours=8)).isoformat(timespec="minutes")])
    j, out = dt.date.fromisoformat(fin[:10]), []
    while len(out) < n:
        for i, h in enumerate(hs):
            q = f"{j.isoformat()}T{h}"
            if q > fin and len(out) < n and not (plateforme == YOUTUBE and j.day % 2 and i == 2):
                out.append(q)
        j += dt.timedelta(days=1)
    return out


def _melanger(ops: list[dict], faits: list[dict], n: int) -> list[dict]:
    """Un post à faits tous les 4 environs, en 2e position ; le reste = opinions, sans deux formats identiques de suite."""
    ops, faits, out = list(ops), list(faits), []
    genre = lambda p: p["pages"][0]["type"] + p.get("rubrique", "") + p["pages"][0].get("tag", "") if p.get("pages") else p["sondage"]["type"]   # noqa: E731
    while len(out) < n and (ops or faits):
        if faits and (len(out) % 4 == 1 or not ops):
            out.append(faits.pop(0))
            continue
        k = next((i for i, p in enumerate(ops) if not out or genre(p) != genre(out[-1])), 0)
        out.append(ops.pop(k))
    return out


def besoin() -> bool:
    """Le poller demande : faut-il écrire la suite ? (réserve Instagram basse, et pas de tentative depuis 10 h)"""
    c = CFG.get("posts_images", {})
    if not c.get("actif", True) or not c.get("ecriture_auto", True):
        return False
    now = dt.datetime.now(dt.timezone.utc)
    if sum(1 for p in _tous() if p["t"] > now) >= int(c.get("reserve", 14)):
        return False
    vu = read_json(DATA / "posts_auto.json", {}).get("lance")
    return not vu or now - dt.datetime.fromisoformat(vu) > dt.timedelta(hours=10)


def noter_lancement():
    write_json(DATA / "posts_auto.json", {"lance": dt.datetime.now(dt.timezone.utc).isoformat()})


def generer(n_ig: int = 8, n_yt: int = 7) -> str:
    from .llm import ask
    from .sources import wiki_article
    vieux = [p for s, _ in series() for p in s["posts"]]
    deja = [_texte_de(p).split("\n")[0][:110] for p in vieux][-90:]
    art_deja = sorted({p["article"] for p in vieux if p.get("article")})[-40:]
    jour = dt.date.today().isoformat()
    ops, faits_ig, faits_yt = [], [], []
    for tour in range(2):                                     # 2e tour seulement s'il manque des posts
        r = ask(IDEES.format(n=n_ig + n_yt + 6, ig=n_ig + 3, yt=n_yt + 3, deja="\n".join("- " + d for d in deja) or "- none", arts=", ".join(art_deja) or "none"), temperature=1.0, use_cache=False)
        cand = [p for i, x in enumerate(r.get("posts") or []) if isinstance(x, dict) and (p := _opinion(x, i))]
        arts = {}
        for titre in (r.get("articles") or [])[:6]:
            a = wiki_article(str(titre), "en", 7000) if str(titre) not in art_deja else None
            if a and len(a["texte"]) > 1500 and len(arts) < 4:
                arts[a["titre"]] = a
        if arts and not faits_ig:
            try:
                f = ask(FAITS.format(h=2, q=4, articles="\n\n".join(f"### {t}\n{a['texte']}" for t, a in arts.items())), temperature=.6, use_cache=False)
                hs = [p for x in f.get("histoires") or [] if isinstance(x, dict) and (p := _histoire(x, arts))]
                qs = [x for x in f.get("quiz") or [] if isinstance(x, dict)]
                cand += hs + [p for x in qs[:1] if (p := _quiz(x, arts, INSTAGRAM))] + [p for x in qs[1:] if (p := _quiz(x, arts, YOUTUBE))]
            except Exception as e:                            # pas de faits ce tour-ci : que des débats, rien d'inventé
                log.warning("posts à faits : %s", e)
        vus = {_norm(d) for d in deja}
        cand = [p for p in cand if not SENSIBLE.search(_texte_de(p)) and (p.get("article") or not NEWS.search(_texte_de(p))) and _norm(_texte_de(p).split("\n")[0][:110]) not in vus]
        if not cand:
            continue
        notes = ask(JUGE.format(posts="\n".join(f"{i}. [{p['plateforme']}] {_texte_de(p)}" + (f" | lines: {p['pages'][0]['lignes']} columns: {p['pages'][0]['colonnes']}" if p.get("pages") and p["pages"][0]["type"] == "budget" else "")
                                                + (f" | proved by: {' / '.join(p['preuves'])}" if p.get("preuves") else "") for i, p in enumerate(cand, 1))), temperature=.2, use_cache=False)
        bon = {int(x["n"]): float(x.get("interet", 0)) for x in notes.get("notes") or [] if x.get("ok") is True and float(x.get("interet", 0)) >= 6}
        ok = sorted(((bon[i], i, p) for i, p in enumerate(cand, 1) if i in bon), key=lambda z: -z[0])
        for _, _, p in ok:
            (ops if not p.get("article") else faits_ig if p["plateforme"] == INSTAGRAM else faits_yt).append(p)
            deja.append(_texte_de(p).split("\n")[0][:110])
        if sum(p["plateforme"] == INSTAGRAM for p in ops) + len(faits_ig) >= n_ig and sum(p["plateforme"] == YOUTUBE for p in ops) + len(faits_yt) >= n_yt:
            break
    ig = _melanger([p for p in ops if p["plateforme"] == INSTAGRAM], faits_ig, n_ig + 3)
    yt = _melanger([p for p in ops if p["plateforme"] == YOUTUBE], faits_yt[:2], n_yt)
    if not ig and not yt:
        raise RuntimeError("aucun post n'a passé les contrôles")
    nom = jour + "-auto"
    k = 2
    while (AUTO / f"{nom}.json").exists():
        nom, k = f"{jour}-auto{k}", k + 1
    ig = [{**p, "id": f"ig-{i:02d}"} for i, p in enumerate(ig, 1)]
    AUTO.mkdir(parents=True, exist_ok=True)
    if ig:
        from playwright.sync_api import sync_playwright

        from . import studio, visuels
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=studio._chrome(), args=studio.ARGS_2D)
            for p in ig:
                visuels.rendre(p, Path(tmp), br)
            br.close()
            ig = [p for p in ig if not p.pop("deborde", False)][:n_ig]     # un texte qui ne tient pas = post jeté
            with zipfile.ZipFile(AUTO / f"{nom}.zip", "w", zipfile.ZIP_STORED) as z:
                for p in ig:
                    for f in sorted((Path(tmp) / p["id"]).glob("*.jpg")):
                        z.write(f, f"{p['id']}/{f.name}")
    for p, q in zip(ig, _creneaux(INSTAGRAM, len(ig))):
        p["quand"] = q
    yt = [{**p, "texte": croissance.avec_appel(p["texte"], YOUTUBE, nom + str(i)), "id": f"yt-{i:02d}", "quand": q} for i, (p, q) in enumerate(zip(yt, _creneaux(YOUTUBE, len(yt))), 1)]
    (AUTO / f"{nom}.json").write_text(json.dumps({"serie": nom, "posts": ig + yt}, ensure_ascii=False, indent=1), encoding="utf-8")
    vieux_zip = (dt.date.today() - dt.timedelta(days=21)).isoformat()
    for z in AUTO.glob("*.zip"):                              # images déjà publiées : on ne garde que les textes (anti-doublons)
        if z.name[:10] < vieux_zip:
            z.unlink()
    lignes = [f"• {p['quand'][8:10]}/{p['quand'][5:7]} {p['quand'][11:]} : {p['pages'][0]['titre'].replace('*', '')}" for p in ig]
    return f"🗓 {len(ig)} posts Instagram et {len(yt)} posts YouTube écrits.\n" + "\n".join(lignes)


def lancer() -> None:
    try:
        notify.send(generer())
    except Exception as e:
        log.exception("posts auto")
        notify.send(f"⚠️ Posts automatiques : rien d'écrit cette fois ({str(e)[:200]}). Nouvel essai dans 10 h environ.")
        raise
