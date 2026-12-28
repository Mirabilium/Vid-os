"""Les vidéos se corrigent toutes seules, vers ce qui marche sur TES comptes.

Chaque vidéo publiée essaie UNE option par réglage (début sur un visage ou sur la scène, vitesse de la voix, musique…).
Deux jours plus tard, ses vues la notent. Le réglage gagnant sort de plus en plus souvent, les autres gardent au moins
10 % des vidéos : une tendance qui change est donc vue. Aucun appel à l'IA, rien à faire à la main.

choisir(plateforme, réglage, clé) -> l'option pour cette vidéo (la même si on relance le même run).
part(réglage, base)               -> la part des vidéos qui portent une option d'écriture (compteur, triple accroche).
classer_series(noms, clé)         -> séries d'un créneau, la plus prometteuse d'abord.
bilan()                           -> data/evolution.json + texte pour AUDIT. Appelé chaque matin par stats.learn().

Garde-fous : jamais de conclusion sous MIN_PAR_OPTION vidéos, l'effet de l'heure est retiré, une note extrême est coupée
(une seule vidéo à 1 500 vues ne décide pas pour toutes), et la QUALITÉ n'est pas un réglage : le seuil de publication ne bouge jamais ici.
"""
from __future__ import annotations

import math
import random
import statistics as st
import zlib
from collections import defaultdict

from .core import CFG, DATA, all_runs, log, now, read_json, write_json

FICHIER = DATA / "evolution.json"
MIN_PAR_OPTION = 5            # avant : on alterne, sans rien conclure
PLANCHER = 0.10               # part minimale d'une option qui perd
LIBELLES = {"bandeau": "bandeau abonnement", "avec": "avec", "question": "question", "lumiere": "lumière", "projecteur": "projecteur", "plate": "plate", "sans": "sans", "ouverture": "première image", "tempo": "vitesse de la voix", "musique": "musique", "serie": "séries", "triple": "triple accroche", "compteur": "compteur",
            "visage": "visage", "rafale": "rafale de 3 images", "scène": "scène", "maison": "la nôtre", "moment": "musique du moment"}


def _reglages() -> dict:
    return (CFG.get("evolution") or {}).get("reglages") or {}


def _actif() -> bool:
    return bool((CFG.get("evolution") or {}).get("actif"))


def _corrige(rows: list[dict]) -> list[dict]:
    """Note coupée à ±1,5 et débarrassée de l'effet de l'heure (18 h fait 3 fois plus de vues que 22 h : sans ça, le créneau gagnerait à la place de l'idée)."""
    rows = [{**x, "net": max(-1.5, min(1.5, x["note"]))} for x in rows if x.get("format") == "short"]
    par_h = defaultdict(list)
    for x in rows:
        par_h[(x["plat"], x.get("heure"))].append(x["net"])
    eff = {k: sum(v) / (len(v) + 4) for k, v in par_h.items() if k[1] is not None}
    for x in rows:
        x["net"] -= eff.get((x["plat"], x.get("heure")), 0.0)
    return rows


def _groupes(rows: list[dict]) -> dict:
    """{(plateforme, réglage): {option: [notes]}}. « toutes » = les réglages d'écriture, communs aux trois plateformes."""
    G = defaultdict(lambda: defaultdict(list))
    for x in _corrige(rows):
        for r, o in (x.get("essais") or {}).items():
            G[(x["plat"], r)][str(o)].append(x["net"])
        if x.get("serie"):
            G[("toutes", "serie")][x["serie"]].append(x["net"])
        for r in ("triple", "compteur"):
            G[("toutes", r)]["non" if str(x.get(r, "")).startswith(("accroche simple", "sans")) else "oui"].append(x["net"])
    return G


def _parts(notes: dict[str, list], options: list[str], tirages: int = 3000) -> dict[str, float]:
    """Part de chaque option = sa chance d'être la meilleure (tirage de Thompson), jamais sous le plancher."""
    if any(len(notes.get(o, [])) < MIN_PAR_OPTION for o in options):
        return {o: 1 / len(options) for o in options}
    tout = [n for o in options for n in notes[o]]
    s = max(0.35, st.pstdev(tout))
    loi = {o: (sum(notes[o]) / (len(notes[o]) + 2), s / math.sqrt(len(notes[o]) + 1)) for o in options}
    rng, g = random.Random(8), dict.fromkeys(options, 0)
    for _ in range(tirages):
        g[max(options, key=lambda o: rng.gauss(*loi[o]))] += 1
    libre = 1 - PLANCHER * len(options)
    return {o: round(PLANCHER + libre * g[o] / tirages, 3) for o in options}


def _tirer(parts: dict[str, float], cle: str) -> str:
    x, cumul = (zlib.crc32(cle.encode()) % 10000) / 10000, 0.0
    for o, p in parts.items():
        cumul += p
        if x < cumul:
            return o
    return list(parts)[-1]


def choisir(plateforme: str, reglage: str, cle: str, defaut=None):
    """L'option de cette vidéo. Tant qu'on manque de recul : la moins essayée d'abord, pour comparer à armes égales."""
    opts = [str(o) for o in ((_reglages().get(plateforme) or {}).get(reglage) or [])]
    if not _actif() or not opts:
        return defaut
    parts = ((read_json(FICHIER, {}).get("reglages") or {}).get(f"{plateforme}/{reglage}") or {}).get("parts") or {}
    if set(parts) == set(opts) and len(set(parts.values())) > 1:
        return _tirer({o: parts[o] for o in opts}, f"{reglage} {cle}")
    n = dict.fromkeys(opts, 0)
    for r in all_runs():
        o = str((((r.get("videos") or {}).get(plateforme) or {}).get("essais") or {}).get(reglage))
        if o in n and not r.get("test"):
            n[o] += 1
    mini = min(n.values())
    ex = [o for o in opts if n[o] == mini]
    return ex[zlib.crc32(f"{reglage} {cle}".encode()) % len(ex)]


def part(reglage: str, base: float) -> float:
    """Part des vidéos qui portent une option d'écriture : part de base, puis de 0,5 à 2 fois cette part selon les résultats."""
    if not _actif():
        return base
    p = ((read_json(FICHIER, {}).get("reglages") or {}).get(f"toutes/{reglage}") or {}).get("parts") or {}
    return base if p.get("oui") is None else max(base / 2, min(base * 2, base * p["oui"] / 0.5))


def classer_series(noms: list[str], cle: str, noms_publics: dict[str, str]) -> list[str]:
    """Tirage entre les séries d'un même créneau. Pas de recul sur l'une d'elles : ordre inchangé (elles alternent)."""
    p = ((read_json(FICHIER, {}).get("reglages") or {}).get("toutes/serie") or {}).get("parts") or {}
    if not _actif() or len(noms) < 2 or any(noms_publics[n] not in p for n in noms) or len(set(p.values())) < 2:
        return noms
    t = sum(p[noms_publics[n]] for n in noms)
    choix = _tirer({n: p[noms_publics[n]] / t for n in noms}, f"serie {cle}")
    return [choix] + [n for n in noms if n != choix]


def _juge_ia(rows: list[dict]) -> dict | None:
    """L'IA prédit combien restent ; YouTube Studio dit la vérité. Le décalage se corrige, l'absence de lien se dit."""
    q = [(x["reste_prevu"], x["reste"]) for x in rows if x.get("reste_prevu") is not None and x.get("reste") is not None]
    if len(q) < 6:
        return None
    ma, mb = st.mean(a for a, _ in q), st.mean(b for _, b in q)
    den = math.sqrt(sum((a - ma) ** 2 for a, _ in q) * sum((b - mb) ** 2 for _, b in q))
    return {"n": len(q), "ecart": round(ma - mb, 1), "lien": round(sum((a - ma) * (b - mb) for a, b in q) / den, 2) if den else 0.0}


def bilan(rows: list[dict]) -> dict:
    G, out = _groupes(rows), {}
    for (plat, r), notes in sorted(G.items()):
        opts = [str(o) for o in ((_reglages().get(plat) or {}).get(r) or [])] or sorted(notes)
        if len(opts) < 2:
            continue
        if r == "serie":                                   # une série neuve n'a pas à bloquer les autres
            opts = [o for o in opts if len(notes[o]) >= MIN_PAR_OPTION]
            if len(opts) < 2:
                continue
        parts = _parts(notes, opts)
        d = {o: {"n": len(notes.get(o, [])), "note": round(st.mean(notes[o]), 2) if notes.get(o) else None} for o in opts}
        best = max(opts, key=lambda o: parts[o])
        assez = all(d[o]["n"] >= MIN_PAR_OPTION for o in opts)
        out[f"{plat}/{r}"] = {"options": d, "parts": parts, "avis": "pas assez de vidéos" if not assez else f"« {best} » gagne" if parts[best] >= 0.85 - PLANCHER * (len(opts) - 2)
                              else f"« {best} » devant, pas encore sûr" if parts[best] >= 0.6 else "pas de différence nette"}
    res = {"maj": now(), "reglages": out, "juge_ia": _juge_ia(rows)}
    write_json(FICHIER, res)
    return res


def texte() -> str:
    """Pour AUDIT : ce que l'usine a changé d'elle-même."""
    E = read_json(FICHIER, {})
    noms = {"youtube": "YouTube", "tiktok": "TikTok", "instagram": "Instagram", "toutes": "Partout"}
    L = []
    for k, x in (E.get("reglages") or {}).items():
        plat, r = k.split("/")
        o = ", ".join(f"{LIBELLES.get(n, n)} {round(100 * x['parts'][n])} % ({v['n']} vidéos)" for n, v in x["options"].items())
        if r in ("triple", "compteur"):
            o = ", ".join(f"{'avec' if n == 'oui' else 'sans'} {v['n']} vidéos" for n, v in x["options"].items())
            avis = x["avis"].replace("« oui »", "avec").replace("« non »", "sans")
            L.append(f"  Partout, {LIBELLES[r]} : {avis} ({o})")
            continue
        L.append(f"  {noms.get(plat, plat)}, {LIBELLES.get(r, r)} : {x['avis']}. Prochaines vidéos : {o}")
    if j := E.get("juge_ia"):
        L.append(f"  L'IA qui regarde la vidéo avant toi se trompe de {j['ecart']:+.0f} points sur « combien restent »" + (" et ne devine pas mieux que le hasard." if j["lien"] < 0.2 else "."))
    return "🧬 Ce que l'usine règle toute seule\n" + "\n".join(L) if L else ""


def maj(rows: list[dict]) -> None:
    try:
        bilan(rows)
    except Exception as e:                                 # un bilan raté ne bloque jamais les vues ni la publication
        log.warning("évolution : %s", e)
