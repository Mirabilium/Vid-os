"""Chaîne complète : mot-clé -> tendances -> concept vérifié -> 3 scripts -> 3 vidéos -> QA -> publication."""
from __future__ import annotations

import random
from pathlib import Path

from . import notify, stats, trends, visuals, writer
from .core import CFG, THEMES, Run, Stopped, can_spend, fingerprint, log
from .edit import render_video
from .llm import LLMError
from .publish import publish
from .qa import evaluate
from .satisfying import SIMS
from .voice import align, narrate

PLATFORMS = [p for p, c in CFG["plateformes"].items() if c.get("actif")]
EDITORIAL_FAILS = ("contenu interdit", "information non vérifiée")


def choose_keyword(keyword: str) -> str:
    keyword = keyword.upper().strip()
    if keyword == "AUTO":
        return stats.best_theme(list(THEMES))
    return keyword


def _concept(run: Run, keyword: str):
    if run.d.get("facts"):
        return run.d["concept"], run.d["facts"]
    run.step("tendances")
    theme = THEMES.get(keyword, {"sources": ["wikipedia", "google_trends", "youtube"]})
    sig = trends.collect(theme.get("sources", []))
    run.d["trend_limits"] = sig.pop("limites", [])
    run.step("concepts")
    concepts = writer.plan_concepts(keyword, sig, stats.learnings(), run)
    run.step("vérification des faits")
    for c in concepts[:3]:
        facts = writer.fact_check(c, run)
        if facts.get("verdict") in ("vrai", "partiellement_vrai") and facts.get("faits_verifies"):
            c["fingerprint"] = fingerprint(c["titre"])
            run.d["concept"], run.d["facts"] = c, facts
            run.save()
            return c, facts
        log.info("Concept rejeté (%s): %s", facts.get("verdict"), c["titre"])
    raise LLMError("Aucun concept n'a passé la vérification des faits.")


MAX_PLAN_S = 3.4   # au-delà, le plan est coupé en deux (même image, recadrage serré) : rythme sans surcoût


def scene_timeline(voice: dict, script: dict, images: dict) -> list[dict]:
    """Cale chaque scène (et son image) sur les mots réellement prononcés.

    - Image manquante -> on reprend l'image voisine en recadrage serré (jamais de trou noir).
    - Plan trop long -> coupé en deux plans (large puis serré) pour garder le rythme."""
    words = voice["words"]
    starts, pos = [], 0
    for sc in script.get("scenes", []):
        starts.append(pos)
        pos += len(sc["texte"]) + 1
    if not starts or not words:
        return []
    out = []
    for k, sc in enumerate(script["scenes"]):
        c0 = starts[k]
        c1 = starts[k + 1] if k + 1 < len(starts) else 10**9
        ws = [w for w in words if c0 <= w.get("c", -1) < c1]
        if not ws:
            continue
        img = images.get(sc.get("visuel"))
        out.append({"s": ws[0]["s"], "e": ws[-1]["e"], "img": img, "variant": 0, "own": bool(img)})
    if not out:
        return []
    out[0]["s"] = 0.0
    for a, b in zip(out, out[1:]):
        a["e"] = b["s"]
    out[-1]["e"] = voice["duration"] + 1.2
    # trous : image voisine (précédente sinon suivante), en recadrage serré
    avail = [i for i, sc in enumerate(out) if sc["img"]]
    if avail:
        for i, sc in enumerate(out):
            if not sc["img"]:
                j = min(avail, key=lambda a: (abs(a - i), a > i))
                sc["img"], sc["variant"] = out[j]["img"], 1
    # même image deux fois d'affilée -> on alterne large / serré
    for a, b in zip(out, out[1:]):
        if a["img"] == b["img"] and a["variant"] == b["variant"]:
            b["variant"] = 1 - a["variant"]
    # plans trop longs -> deux plans
    res = []
    for sc in out:
        if sc["e"] - sc["s"] > MAX_PLAN_S and sc["img"]:
            mid = sc["s"] + (sc["e"] - sc["s"]) * 0.5
            res.append(dict(sc, e=mid))
            res.append(dict(sc, s=mid, variant=1 - sc["variant"]))
        else:
            res.append(sc)
    return res


def get_images(run: Run, scripts: dict) -> dict:
    """Génère la banque d'images, la fait contrôler par l'IA (pertinence + défauts), régénère les ratées 1 fois."""
    prompts = scripts.get("visuels", {})
    direction = scripts.get("direction_artistique", "")
    images = visuals.fetch_all(prompts, direction)
    info = {"demandees": len(prompts), "obtenues": len(images), "rejetees": [], "controle": "non fait"}
    if images and CFG.get("images", {}).get("controle_ia", True):
        try:
            rev = writer.review_images(direction, prompts, images, scripts, run)
            bad = {v: r for v, r in rev.items() if not r["ok"]}
            info["controle"] = f"{len(rev) - len(bad)}/{len(rev)} validées"
            if bad:
                redo = {v: r["prompt_corrige"] for v, r in bad.items()}
                new = visuals.fetch_all(redo, direction, seed0=5000)
                rev2 = writer.review_images(direction, redo, new, scripts, run) if new else {}
                for v, r in bad.items():
                    if rev2.get(v, {}).get("ok"):
                        images[v] = new[v]
                    else:
                        images.pop(v, None)   # mieux vaut réutiliser une bonne image qu'en montrer une ratée
                        info["rejetees"].append(f"{v}: {r.get('defauts') or ('cliché IA' if r.get('slop') else 'hors sujet')}")
        except LLMError as e:
            info["controle"] = f"impossible ({e})"
            log.warning("Contrôle des images impossible : %s", e)
    info["retenues"] = len(images)
    if visuals.provider_problem():
        info["probleme"] = visuals.provider_problem()
    run.d["images"] = info
    run.save()
    return images


def _produce(run: Run, plat: str, script: dict, sim: str, seed: int, editorial: dict, facts: dict,
             images: dict) -> dict:
    pc = CFG["plateformes"][plat]
    tag = f"{plat}-{fingerprint(script['narration'])}"
    voice = narrate(script["narration"], run.d["voice"], pc["debit_voix"], run.dir, tag)
    align(voice["words"], script["narration"])
    scenes = scene_timeline(voice, script, images)
    out = run.dir / f"{tag}-{seed}.mp4"
    if not out.exists():
        video = render_video(out=out, voice=voice, hook=script["accroche_ecran"],
                             style=pc["style_sous_titres"], sim=sim, seed=seed, scenes=scenes)
    else:
        video = {"path": str(out), "duration": voice["duration"] + 1.2, "sim": sim, "seed": seed,
                 "scenes": len(scenes), "scenes_illustrees": sum(1 for s in scenes if s.get("img"))}
    # couverture réelle : part des phrases qui ont LEUR propre image (pas une image voisine réutilisée)
    video["couverture_images"] = round(sum(1 for s in scenes if s.get("own")) / max(1, len(scenes)), 2)
    q = evaluate(plat, video, voice, editorial, facts)
    return {"video": video, "qa": q, "voice_offline": voice.get("offline", False)}


def run_pipeline(keyword: str, test: bool = False, resume: Run | None = None) -> Run:
    keyword = choose_keyword(keyword)
    run = resume or Run.new(keyword, test)
    run.d["status"] = "running"
    notify.send(f"▶️ {'TEST ' if test else ''}{keyword} lancé ({run.id})")
    try:
        if not can_spend(0.0):
            raise RuntimeError("Budget mensuel atteint : générations payantes stoppées.")
        concept, facts = _concept(run, keyword)
        run.d.setdefault("voice", random.choice(CFG["voix"]["liste"]))
        sims = list(SIMS)
        random.shuffle(sims)

        critique = None
        for round_ in range(CFG["qualite"]["max_corrections"] + 1):
            run.step(f"scripts (tour {round_ + 1})")
            scripts = writer.write_scripts(concept, facts, run, critique)
            editorial = writer.judge(scripts, run)
            run.step("images")
            images = get_images(run, scripts)
            to_fix = []
            for i, plat in enumerate(PLATFORMS):
                if run.d["videos"].get(plat, {}).get("decision") == "publier":
                    continue
                run.step(f"production {plat}")
                seed = random.randint(1, 10**6)
                res = _produce(run, plat, scripts[plat], sims[i % len(sims)], seed, editorial.get(plat, {}), facts,
                               images)
                q = res["qa"]
                tech_elim = [e for e in q["eliminatoire"] if e not in EDITORIAL_FAILS]
                if tech_elim and not res["voice_offline"] and "son absent" not in tech_elim:
                    log.info("Erreur technique %s -> nouveau rendu", tech_elim)
                    res = _produce(run, plat, scripts[plat], sims[(i + 1) % len(sims)], seed + 1,
                                   editorial.get(plat, {}), facts, images)
                    q = res["qa"]
                run.d["videos"][plat] = {
                    "path": res["video"]["path"], "duration": res["video"]["duration"], "sim": res["video"]["sim"],
                    "accroche": scripts[plat]["accroche_ecran"], "meta": {k: scripts[plat][k] for k in
                                                                          ("titre", "description", "hashtags")},
                    "qa": q, "decision": q["decision"]}
                run.save()
                if q["decision"] == "corriger" or (q["decision"] == "refus" and not q["eliminatoire"]):
                    to_fix.append(f"[{plat}] {q['critique']}")
            if not to_fix:
                break
            critique = "\n".join(to_fix)

        if not test:
            run.step("publication")
            fixed = CFG["publication"]["hashtags_fixes"]
            for plat, v in run.d["videos"].items():
                if v.get("post_url") or v["decision"] != "publier":
                    continue
                meta = dict(v["meta"])
                meta["hashtags"] = list(dict.fromkeys(meta.get("hashtags", [])[:5] + fixed))
                res = publish(plat, Path(v["path"]), meta)
                if res["ok"]:
                    v["post_url"], v["media_url"], v["ig_media_id"] = res["url"], res["media_url"], res.get("id")
                else:
                    v["publish_error"] = res["error"]
                run.save()
        run.d["status"] = "done"
    except Stopped as e:
        run.d["status"] = "stopped"
        run.error(str(e))
    except Exception as e:
        run.d["status"] = "failed"
        run.error(f"{e.__class__.__name__}: {e}")
    run.save()
    notify.report(run)
    return run
