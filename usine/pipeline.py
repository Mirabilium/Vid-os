"""Chaîne complète : mot-clé -> tendances -> concept vérifié -> 3 scripts -> 3 vidéos -> QA -> publication."""
from __future__ import annotations

import random
import uuid
from pathlib import Path

from . import direction, lang, notify, sources, stats, trends, visuals, writer
from .core import CFG, THEMES, Run, Stopped, can_spend, fingerprint, log
from .edit import render_video
from .llm import LLMError
from .publish import publish
from .qa import evaluate
from .satisfying import SIMS
from .voice import align, narrate

PLATFORMS = [p for p, c in CFG["plateformes"].items() if c.get("actif")]
EDITORIAL_FAILS = ("contenu interdit", "information non vérifiée", "affirmation non sourcée")


def choose_keyword(keyword: str) -> str:
    keyword = keyword.upper().strip()
    if keyword == "AUTO":
        return stats.choose_theme([t for t in THEMES if THEMES[t].get("direction") != "conversation"
                                   or CFG.get("conversation", {}).get("dans_auto", True)])
    return keyword


def _concept(run: Run, keyword: str):
    if run.d.get("facts"):
        return run.d["concept"], run.d["facts"]
    run.step("tendances")
    theme = THEMES.get(keyword, {"sources": ["wikipedia", "google_trends", "youtube"]})
    sig = trends.collect(theme.get("sources", []))
    run.d["trend_limits"] = sig.pop("limites", [])
    run.step("concepts")
    concepts = writer.plan_concepts(keyword, sig, stats.for_writer(), run)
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
LABELS = {}   # pas d'étiquette sur les images : seulement « TÉMOIGNAGE RECONSTITUÉ » sur les témoignages
CODED = ("document", "carte", "chiffre", "tableau")   # éléments dessinés sur le bureau 3D (pas d'image à générer)


def scene_timeline(voice: dict, script: dict, images: dict, max_plan: float = MAX_PLAN_S, tail: float = 1.2) -> list[dict]:
    """Cale chaque scène (et son image) sur les mots réellement prononcés.

    images = {id: {"path", "kind", "credit"}}. L'étiquette (ARCHIVE / RECONSTITUTION) suit TOUJOURS l'image
    réellement affichée. Image manquante -> image voisine en recadrage serré. Plan trop long -> coupé en deux."""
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
        m = images.get(sc.get("visuel")) or {}
        ok = bool(m.get("path")) or m.get("kind") in CODED
        out.append({"s": ws[0]["s"], "e": ws[-1]["e"], "img": m.get("path"), "kind": m.get("kind"),
                    "vid": sc.get("visuel") if ok else None, "spec": m.get("spec", {}),
                    "credit": m.get("credit", ""), "variant": 0, "own": ok,
                    "incrustation": sc.get("incrustation", ""), "temoignage": bool(sc.get("temoignage")),
                    "effet": sc.get("effet", "")})
    if not out:
        return []
    out[0]["s"] = 0.0
    for a, b in zip(out, out[1:]):
        a["e"] = b["s"]
    out[-1]["e"] = voice["duration"] + tail
    avail = [i for i, sc in enumerate(out) if sc["own"]]
    if avail:
        for i, sc in enumerate(out):
            if not sc["own"]:
                j = min(avail, key=lambda a: (abs(a - i), a > i))
                sc.update(img=out[j]["img"], kind=out[j]["kind"], vid=out[j]["vid"], spec=out[j]["spec"],
                          credit=out[j]["credit"], variant=1)
    for a, b in zip(out, out[1:]):
        if (a["img"], a["vid"]) == (b["img"], b["vid"]) and a["variant"] == b["variant"]:
            b["variant"] = 1 - a["variant"]
    res = []
    for sc in out:
        if sc["e"] - sc["s"] > max_plan and (sc["img"] or sc["vid"]) and sc.get("kind") != "chiffre":
            mid = sc["s"] + (sc["e"] - sc["s"]) * 0.5
            res.append(dict(sc, e=mid))
            res.append(dict(sc, s=mid, variant=1 - sc["variant"], incrustation="", effet=""))
        else:
            res.append(sc)
    for sc in res:
        sc["label"] = LABELS.get(sc.get("kind"), "")
        if sc["temoignage"]:
            sc["label"] = lang.t("temoignage")
    return res


def get_pool(run: Run, facts: dict) -> list[dict]:
    """Banque d'archives du sujet (images des articles Wikipédia + recherches Commons), connue du rédacteur."""
    if "archives_pool" not in run.d:
        try:
            run.d["archives_pool"] = sources.archive_pool(facts, CFG.get("images", {}).get("banque_archives", 24))
        except Exception as e:  # noqa: BLE001 - jamais bloquant : le rédacteur passera par « recherche »
            log.warning("Banque d'archives indisponible : %s", e)
            run.d["archives_pool"] = []
        run.save()
        log.info("Banque d'archives : %d images libres", len(run.d["archives_pool"]))
    return run.d["archives_pool"]


def get_images(run: Run, scripts: dict, facts: dict, max_illu: int | None = None) -> dict:
    """Banque d'images : vraies archives (banque du sujet puis Commons) en priorité, illustrations générées sinon.
    Tout passe par le contrôle visuel de l'IA ; les ratées sont remplacées une fois."""
    vis = scripts.get("visuels", {})
    ic = CFG.get("images", {})
    reco_style = ic.get("style_illustration") or ic.get("style_reconstitution", "")
    pool = {i["id"]: i for i in run.d.get("archives_pool") or []}
    arch = {v: d for v, d in vis.items() if d["type"] == "archive"}
    coded = {v: d for v, d in vis.items() if d["type"] in CODED}
    reco_p = {v: d["prompt"] for v, d in vis.items() if d["type"] == "reconstitution"}
    # plafond d'illustrations générées (Pollinations gratuit = 1 image / 45 s) : par ordre d'apparition
    order = []
    for plat in PLATFORMS:
        for sc in (scripts.get(plat) or {}).get("scenes", []):
            if sc.get("visuel") and sc["visuel"] not in order:
                order.append(sc["visuel"])
    order += [v for v in vis if v not in order]          # vidéos longues / conversation : ordre de la banque
    max_illu = max_illu or ic.get("max_illustrations", 8)
    keep = [v for v in order if v in reco_p][:max_illu]
    reco_p = {v: reco_p[v] for v in keep}
    bank, used = {}, set()
    for v, d in arch.items():                      # 1) archive choisie dans la banque du sujet
        info = pool.get(str(d.get("archive", "")).strip())
        if info and info["url"] not in used:
            path = sources.download(info)
            if path:
                used.update((info["url"], info["page"]))
                bank[v] = {"path": str(path), "credit": sources.credit(info), "page": info["page"],
                           "fichier": info["fichier"], "kind": "archive", "spec": {"legende": d.get("legende", "")}}
    arch_q = {v: d.get("recherche") or d.get("montre") or "" for v, d in arch.items() if v not in bank}
    arch_q = {v: q for v, q in arch_q.items() if q}
    pool_files = [i["fichier"] for i in pool.values()] or facts.get("articles_images", [])
    for v, m in visuals.fetch_archives(arch_q, pool_files[:6], avoid=used).items():   # 2) recherche Commons
        bank[v] = {**m, "kind": "archive", "spec": {"legende": arch[v].get("legende", "")}}
    for v in arch:                                  # 3) introuvable -> illustration de ce qu'elle devait montrer
        if v not in bank and len(reco_p) < max_illu + 2:
            reco_p[v] = arch[v].get("montre") or arch_q.get(v, "")
    for v, path in visuals.fetch_all(reco_p, reco_style).items():
        bank[v] = {"path": path, "kind": "reconstitution", "credit": "Illustration générée par IA"}
    info = {"demandees": len(vis), "obtenues": len(bank), "archives": sum(1 for m in bank.values()
                                                                          if m["kind"] == "archive"),
            "banque_sujet": len(pool), "rejetees": [], "controle": "non fait"}
    if bank and ic.get("controle_ia", True):
        expect = {v: (vis[v].get("montre") or arch_q.get(v) or reco_p.get(v, "")) for v in bank}
        try:
            rev = writer.review_images(expect, {v: m["path"] for v, m in bank.items()},
                                       {v: m["kind"] for v, m in bank.items()}, scripts, run)
            bad = {v: r for v, r in rev.items() if not r["ok"]}
            info["controle"] = f"{len(rev) - len(bad)}/{len(rev)} validées"
            if bad:
                used = {m.get("page") for m in bank.values()} | {m.get("url") for m in bank.values()}
                new = {}
                arch_redo = {v: r["prompt_corrige"] for v, r in bad.items() if bank[v]["kind"] == "archive"}
                for v, m in visuals.fetch_archives(arch_redo, [], avoid=used).items():
                    new[v] = {**m, "kind": "archive"}
                reco_redo = {v: r["prompt_corrige"] for v, r in bad.items() if v not in new and bank[v]["kind"] != "archive"}
                for v, path in visuals.fetch_all(reco_redo, reco_style, seed0=5000).items():
                    new[v] = {"path": path, "kind": "reconstitution", "credit": "Illustration générée par IA"}
                rev2 = writer.review_images({v: bad[v]["prompt_corrige"] for v in new},
                                            {v: m["path"] for v, m in new.items()},
                                            {v: m["kind"] for v, m in new.items()}, scripts, run) if new else {}
                for v, r in bad.items():
                    if rev2.get(v, {}).get("ok"):
                        bank[v] = {**new[v], "spec": bank[v].get("spec", {})}
                    elif r.get("pertinence", 0) >= 5 and not r.get("slop"):
                        pass                       # moyenne mais liée au sujet : mieux qu'un plan répété
                    else:
                        bank.pop(v, None)          # mieux vaut réutiliser une bonne image qu'en montrer une ratée
                        info["rejetees"].append(f"{v}: {r.get('defauts') or ('cliché' if r.get('slop') else 'hors sujet')}")
        except LLMError as e:
            info["controle"] = f"impossible ({e})"
            log.warning("Contrôle des images impossible : %s", e)
    for v, d in coded.items():   # documents, cartes, chiffres, tableaux : dessinés sur le bureau, toujours disponibles
        spec = {k: x for k, x in d.items() if k != "type"}
        if d["type"] == "tableau":                 # pièces posées sur le bureau : les images déjà obtenues
            spec["pieces"] = [{"id": p, "src": bank[p]["path"], "archive": bank[p]["kind"] == "archive",
                               "legende": (vis[p].get("legende") or "")} for p in d["pieces"] if p in bank]
            if len(spec["pieces"]) < 2:
                continue
        bank[v] = {"kind": d["type"], "spec": spec, "credit": ""}
    info["elements_dessines"] = len(coded)
    info["retenues"] = len(bank)
    info["archives_retenues"] = sum(1 for m in bank.values() if m.get("kind") == "archive")
    if visuals.provider_problem():
        info["probleme"] = visuals.provider_problem()
    run.d["images"] = info
    run.d["credits"] = sorted({m["credit"] for m in bank.values() if m.get("kind") == "archive"})
    run.save()
    for v, m in bank.items():                      # fil rouge (tableau d'enquête) : suit le visuel quel que soit son type
        if vis.get(v, {}).get("lien"):
            m.setdefault("spec", {})["lien"] = vis[v]["lien"]
    return bank


def record_publication(v: dict, res: dict):
    """Enregistre le résultat d'une publication dans la fiche de la vidéo (jamais « publiée » sans URL)."""
    if res.get("ok"):
        v["post_url"], v["post_id"], v["ig_media_id"] = res.get("url"), res.get("post_id"), res.get("id")
        v["statut"] = "publiée" if res.get("url") else res.get("statut", "en cours")
        if res.get("pour"):
            v["programmee_pour"] = res["pour"]
        v.pop("publish_error", None)
    else:
        v["statut"] = "kit manuel" if res.get("manuel") else "échec"
        v["publish_error"] = res.get("error")


def build_description(meta: dict, facts: dict, credits: list[str], has_reco: bool) -> str:
    """Description honnête : sources + crédits photo + mention des reconstitutions IA."""
    parts = [meta.get("description", "").strip()]
    src = facts.get("sources") or []
    if src:
        parts.append(lang.t("sources") + " ; ".join(lang.t("wiki") + s["titre"] for s in src[:2]))
    if credits:
        parts.append(lang.t("archives") + " ; ".join(credits[:4]))
    if has_reco:
        parts.append(lang.t("ia"))
    return "\n".join(p for p in parts if p)


def _produce(run: Run, plat: str, script: dict, sim: str, seed: int, editorial: dict, facts: dict,
             images: dict) -> dict:
    pc = CFG["plateformes"][plat]
    tag = f"{plat}-{fingerprint(script['narration'])}"
    dr = direction.for_theme(run.d.get("keyword"))
    voice = narrate(script["narration"], run.d["voice"], pc["debit_voix"], run.dir, tag, consigne=dr.get("voix"))
    scenes_max = dr.get("max_plan", MAX_PLAN_S)
    rp = stats.recipe().get("duree_plan_s")                # rythme des vidéos gagnantes, dans des bornes sûres
    if isinstance(rp, (int, float)):
        scenes_max = min(scenes_max, max(2.5, min(6.0, float(rp))))
    align(voice["words"], script["narration"])
    scenes = scene_timeline(voice, script, images, max_plan=min(MAX_PLAN_S, scenes_max))
    out = run.dir / f"{tag}-{seed}.mp4"
    if not out.exists():
        video = render_video(out=out, voice=voice, hook=script["accroche_ecran"],
                             style=dr.get("sous_titres") or pc["style_sous_titres"], sim=sim, seed=seed, scenes=scenes,
                             direction=direction.for_theme(run.d.get("keyword")))
    else:
        video = {"path": str(out), "duration": voice["duration"] + 1.2, "sim": sim, "seed": seed,
                 "scenes": len(scenes), "scenes_illustrees": sum(1 for s in scenes if s.get("img"))}
    # couverture réelle : part des phrases qui ont LEUR propre image (pas une image voisine réutilisée)
    video["couverture_images"] = round(sum(1 for s in scenes if s.get("own")) / max(1, len(scenes)), 2)
    video["etiquettes_ok"] = all(s.get("label") for s in scenes if s.get("temoignage"))
    video["reconstitution"] = any(s.get("kind") == "reconstitution" for s in scenes)
    from .montage import blocks_from_scenes, coverage
    if scenes:
        video["part_plein_ecran"] = round(coverage(scenes), 2)
        video["duree_moy_plan"] = round(video["duration"] / max(1, len(blocks_from_scenes(scenes))), 2)
    q = evaluate(plat, video, voice, editorial, facts)
    return {"video": video, "qa": q, "voice_offline": voice.get("offline", False)}


def run_pipeline(keyword: str, test: bool = False, resume: Run | None = None) -> Run:
    auto = keyword.upper().strip() == "AUTO"
    pre_idee = None
    if auto and resume is None and CFG.get("apprentissage", {}).get("part_idees", 0.6) > random.random():
        pre_idee = stats.next_idea(None)                     # « refais-en comme les gagnantes » : le thème suit l'idée
        if pre_idee and THEMES.get(pre_idee["theme"], {}).get("direction") != "conversation":
            keyword = pre_idee["theme"]
        else:
            pre_idee = None
    keyword = choose_keyword(keyword)
    if THEMES.get(keyword, {}).get("format") == "foot":                 # ligne foot / motivation / histoires
        from .foot import run_foot
        return run_foot(keyword, test, resume)
    if THEMES.get(keyword, {}).get("direction") == "conversation":       # format messagerie : son propre pipeline
        from .conversation import run_conversation
        return run_conversation(keyword, test, "short", resume)
    if resume is None:
        idee = pre_idee or (stats.next_idea(keyword) if CFG.get("apprentissage", {}).get("idees_sur_commande", True) else None)
        if idee:
            resume = Run.new(keyword, test)
            resume.d["idee"] = idee
    run = resume or Run.new(keyword, test)
    run.d["status"] = "running"
    run.d["format_video"] = "studio"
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
            scripts = writer.write_scripts(concept, facts, run, critique, pool=get_pool(run, facts))
            editorial = writer.judge(scripts, facts, run)
            run.step("images")
            images = get_images(run, scripts, facts)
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
                    "qa": q, "decision": q["decision"], "reconstitution": res["video"]["reconstitution"],
                    "format_video": "studio", "type_accroche": scripts[plat].get("type_accroche", ""),
                    "rythme": round(res["video"].get("scenes", 0) / max(1, res["video"]["duration"]) * 10, 1),
                    "sujet": concept.get("titre", "")}
                run.d["videos"][plat]["meta"]["description"] = build_description(
                    scripts[plat], facts, run.d.get("credits", []), res["video"]["reconstitution"])
                run.save()
                if q["decision"] == "corriger" or (q["decision"] == "refus"
                                                    and set(q["eliminatoire"]) <= {"affirmation non sourcée"}):
                    to_fix.append(f"[{plat}] {q['critique']}")
            if not to_fix:
                break
            critique = "\n".join(to_fix)

        if not test:
            run.step("publication")
            fixed = CFG["publication"]["hashtags_fixes"]
            for plat, v in run.d["videos"].items():
                if v.get("post_url") or v.get("post_id") or v["decision"] != "publier":
                    continue
                meta = dict(v["meta"])
                meta["hashtags"] = list(dict.fromkeys(meta.get("hashtags", [])[:5] + fixed))[:6]
                meta["contenu_ia"] = bool(v.get("reconstitution"))
                meta["format"] = "short"
                res = publish(plat, Path(v["path"]), meta, key=v.setdefault("cle_publication", str(uuid.uuid4())))
                record_publication(v, res)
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
