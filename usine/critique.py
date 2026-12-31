"""Critique de rendu : l'IA regarde une image de CHAQUE plan avant la fabrication, note, et corrige les plans ratés (2 fois au plus).

Seulement pour les films du lecteur automatique (auto.js) : les films mis en scène à la main ne sont jamais touchés.
Images regroupées en planches numérotées : 1 demande à Gemini par Short et par tour, 2 à 4 pour un film long. Gemini en panne = le film continue sans critique."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
from pathlib import Path

from . import ville
from .core import DATA, ROOT, log, read_json, write_json

FILMS, ETAT = ROOT / "films3d", DATA / "critiques.json"   # {nom: {jour, chaine, avant, apres, corriges, rates: [[plan, note, défaut]]}}
BON, GRAVE, TOURS, PART = 6, 4, 2, .25                    # sous BON : à refaire ; plus d'un plan sur 4 sous GRAVE après les tours : pas publié
CHAMPS = ("decor", "lumiere", "cadre", "qui", "objets", "pluie", "pluie_sur", "eau", "effet", "bulle", "mot", "mot_couleur")


def concerne(nom: str, f: dict) -> bool:
    return "f=auto.js" in str(f.get("rendu")) and f.get("chaine") in ville.TROUPE and bool(read_json(FILMS / nom / "plans.json", {}).get("plans"))


def _cle(p: dict) -> str:
    return p["l"] + (f"+{p['apres']:g}" if p.get("apres") else "")      # même écriture que dans auto.js


def _photos(f: dict, m: Path, d: Path, choix: list[int] | None = None) -> list:
    """Une image par plan demandé. Renvoie [[numéro, clé, début, fin]] pour tous les plans du moteur."""
    shutil.copy(ROOT / "outils" / "critique.node.js", m / "critique.node.js")
    d.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["node", "critique.node.js", str(d), *([",".join(map(str, choix))] if choix else [])], cwd=m, capture_output=True, text=True, timeout=3000, env={**os.environ, "F": f["rendu"]})
    if r.returncode or "PE " in r.stdout:
        raise RuntimeError(f"images du critique : {(r.stderr or r.stdout)[-300:]}")
    return json.loads((d / "plans.json").read_text())


def _planches(images: list[tuple[int, Path]], d: Path, tour: int) -> list[Path]:
    """Planches de 1 536 px de large, le numéro du plan écrit dans le coin."""
    from PIL import Image, ImageDraw, ImageFont
    with Image.open(images[0][1]) as x:
        haut = x.height > x.width
    nc, nl, w = (4, 2, 384) if haut else (3, 4, 512)
    h = w * 16 // 9 if haut else w * 9 // 16
    police, out = ImageFont.load_default(size=44), []
    for k in range(0, len(images), nc * nl):
        lot = images[k:k + nc * nl]
        pl = Image.new("RGB", (nc * w, -(-len(lot) // nc) * h), "black")
        for i, (n, p) in enumerate(lot):
            with Image.open(p) as im:
                a = im.convert("RGB").resize((w - 6, h - 6))
            g = ImageDraw.Draw(a)
            g.rectangle([0, 0, 90, 54], fill="black")
            g.text((8, 2), str(n), fill="yellow", font=police)
            pl.paste(a, (i % nc * w + 3, i // nc * h + 3))
        out.append(d / f"planche_{tour}_{k}.jpg")
        pl.save(out[-1], quality=88)
    return out


def _juger(T: dict, plans: list[dict], dits: dict, numeros: list[int], planches: list[Path], par: int) -> dict[int, dict]:
    """{numéro: {note, defaut, plan}}. 6 planches au plus par demande."""
    from .llm import ask
    out = {}
    cat = {**ville.CAT, "decor": {k: v for k, v in ville.CAT["decor"].items() if T["langue"] == "fr" or k not in ville.PAS_EN_ANGLAIS}}
    for k in range(0, len(planches), 6):
        N = numeros[k * par:(k + 6) * par]
        L = "\n".join(json.dumps({"n": n, "phrase": dits.get(plans[n]["l"], ""), **{c: plans[n][c] for c in CHAMPS if plans[n].get(c)}}, ensure_ascii=False) for n in N)
        d = ask(f"""Tu es un directeur de dessin animé très exigeant. Chaque planche montre des images d'un film 3D, une par plan, avec le numéro du plan en jaune dans le coin.
Pour CHAQUE plan de la liste, regarde son image et note-la sur 10. 10 = on comprend la phrase sans le son. 6 = correct. Sous 6 = à refaire :
- un personnage important caché, coupé, de dos sans raison ou hors de l'image ;
- un objet qui traverse un corps ou un mur, ou qui cache un visage ;
- un plan vide, ou un personnage minuscule perdu dans le décor ;
- une image sans rapport avec la phrase, ou qui dit le contraire ;
- un texte ou une bulle coupés ou illisibles.
Ne baisse pas la note pour le style, le décor simple ou la pose figée : c'est une seule image d'un plan animé. Une chose volontairement absurde dans la phrase n'est pas un défaut.
Pour chaque plan sous 6, donne dans "plan" sa version corrigée COMPLÈTE, avec les mêmes champs que la liste et seulement ce catalogue. Une correction simple marche mieux : moins de choses dans l'image, mieux placées.
PLANS
{L}
CATALOGUE
{json.dumps(cat, ensure_ascii=False)}
personnages : { {v[0]: v[1] for v in T['qui'].values()} }
JSON : {{"plans":[{{"n":0,"note":0,"defaut":"une phrase courte en français, vide si 6 ou plus","plan":null}}]}}""", temperature=0.2, use_cache=False, langue=False, timeout=240, images=[str(p) for p in planches[k:k + 6]], largeur=1536)
        for x in d.get("plans") or []:
            if isinstance(x, dict) and x.get("n") in N and isinstance(x.get("note"), (int, float)) and not isinstance(x["note"], bool):
                out[x["n"]] = {"note": max(0, min(10, x["note"])), "defaut": str(x.get("defaut") or "")[:140], "plan": x.get("plan") if isinstance(x.get("plan"), dict) else None}
    return out


def _corriger(T: dict, p: dict, v: dict) -> dict | None:
    """Le plan corrigé, passé au même filtre que les autres. Le moment, le fondu et l'heure ne changent jamais."""
    if not v.get("plan"):
        return None
    q = ville.nettoyer(T, v["plan"], p["l"], p.get("apres", 0))
    if not q:
        return None
    r = {**{k: x for k, x in p.items() if k not in CHAMPS}, **{k: q[k] for k in CHAMPS if k in q}}
    return r if r != p else None


def verifier(nom: str, f: dict, m: Path, W: Path) -> dict | None:
    """Juge et corrige films3d/<nom>/plans.json sur place, et la copie du moteur. Jamais bloquant en cas de panne : None."""
    from .quotas import chaine
    src, copie, d = FILMS / nom / "plans.json", m / f"plans_{nom}.json", W / "critique"
    J = read_json(src, {})
    base = json.dumps(J, ensure_ascii=False)
    T = ville.TROUPE[f["chaine"]]
    T = {**T, "qui": {**T["qui"], **{k: tuple(v) for k, v in (f.get("roles") or {}).items()}}}
    try:
        shutil.copy(src, copie)
        dits = {f"{l['c']}.{l['i']}": l["x"] for l in json.loads((m / f["tl"]).read_text())["L"]}
        with chaine(f["chaine"]):
            pos = {_cle(p): i for i, p in enumerate(J["plans"])}
            ordre = {pos[c]: i for i, c, *_ in _photos(f, m, d) if c in pos}      # plan du fichier -> plan du moteur
            voir, etat, gardes = sorted(ordre), {}, {}
            avant, corriges = None, set()
            for tour in range(TOURS + 1):
                if not voir:
                    break
                im = [(n, d / f"{ordre[n]}.jpg") for n in voir]
                par = 8 if "v=1" in f["rendu"].split("&") else 12
                N = _juger(T, J["plans"], dits, voir, _planches(im, d, tour), par)
                if tour == 0:
                    if len(N) < .7 * len(voir):
                        raise RuntimeError(f"réponse incomplète ({len(N)} plans sur {len(voir)})")
                    avant = sum(v["note"] for v in N.values()) / len(N)
                for n in voir:
                    v = N.get(n)
                    if tour and (v is None or v["note"] <= etat[n]["note"]):      # pas mieux : on remet la version d'avant, et on s'arrête là pour ce plan
                        J["plans"][n] = gardes[n]
                        etat[n]["plan"] = None
                    elif v:
                        etat[n] = v
                        if tour:
                            corriges.add(n)
                voir = []
                if tour < TOURS:
                    for n, v in etat.items():
                        if v["note"] < BON and (q := _corriger(T, J["plans"][n], v)):
                            gardes[n], J["plans"][n] = J["plans"][n], q
                            voir.append(n)
                    voir.sort()
                write_json(copie, J)
                if voir:
                    _photos(f, m, d, [ordre[n] for n in voir])
    except Exception as e:                                # noqa: BLE001
        log.warning("critique de %s : %s", nom, str(e)[:250])
        src.write_text(base, encoding="utf-8")            # un tour interrompu ne laisse jamais un plan non vérifié
        shutil.copy(src, copie)
        return None
    write_json(src, J)
    b = {"jour": dt.date.today().isoformat(), "chaine": f["chaine"], "plans": len(etat), "avant": round(avant, 1), "apres": round(sum(v["note"] for v in etat.values()) / len(etat), 1), "corriges": len(corriges),
         "graves": sum(v["note"] < GRAVE for v in etat.values()), "rates": [[n, v["note"], v["defaut"]] for n, v in sorted(etat.items()) if v["note"] < BON]}
    write_json(ETAT, dict(list({**read_json(ETAT, {}), nom: b}.items())[-60:]))
    return b


def bloquants(b: dict | None) -> list[str]:
    return [f"{b['graves']} plans ratés sur {b['plans']}"] if b and b["graves"] > PART * b["plans"] else []


def dire(titre: str, b: dict) -> str:
    return f"🔎 « {titre} » : {b['plans']} plans regardés, note {b['avant']:g} → {b['apres']:g}/10, {b['corriges']} corrigé(s)." + ("\nReste à revoir : " + " ; ".join(f"plan {n + 1}, {x}" for n, _, x in b["rates"][:4]) if b["rates"] else "")
