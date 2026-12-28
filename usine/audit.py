"""Bilan de MES posts : chaque vidéo comparée à la médiane du compte, plateforme par plateforme, et taux d'envoi (partages pour 1 000 vues).

Lecture seule, sans IA. Pas de conclusion sous MIN vidéos. Commande AUDIT, et chaque lundi avec les stats."""
from __future__ import annotations

import statistics as st
from collections import defaultdict

from .core import all_runs
from .stats import _age_h, _platform, _samples

MIN, MIN_GROUPE = 6, 3
NOMS = {"youtube": "YouTube", "instagram": "Instagram", "tiktok": "TikTok"}


def lignes() -> list[dict]:
    gr = defaultdict(list)
    for x in _samples():
        gr[(x["plat"], x["format"])].append(x)
    out = []
    for xs in gr.values():
        med = max(st.median(x["vues"] for x in xs), 1)
        for x in xs:
            s = x["stats"] or {}
            out.append({**x, "n_groupe": len(xs), "mediane": med, "multiple": round(x["vues"] / med, 1),
                        "envois": round(1000 * (s.get("partages") or 0) / x["vues"], 1) if x["vues"] else 0.0})
    return out


def manquantes() -> dict[str, int]:
    """Vidéos en ligne depuis plus de 4 jours sans aucune vue relevée, par plateforme : un trou à dire, pas à cacher."""
    d = defaultdict(int)
    for r in all_runs():
        if _age_h(r) < 96:                                  # Instagram n'est relevé qu'une fois, à 3 jours
            continue
        for p, v in (r.get("videos") or {}).items():
            if v.get("post_url") and not v.get("stats"):
                d[_platform(p)] += 1
    return dict(d)


def rapport() -> str:
    L, out = lignes(), ["🔬 Bilan de tes vidéos (×1 = ta vidéo habituelle)"]
    gr = defaultdict(list)
    for x in L:
        gr[(x["plat"], x["format"])].append(x)
    for (plat, f), xs in sorted(gr.items()):
        nom = f"{NOMS.get(plat, plat)} {'longues' if f == 'long' else 'courtes'}"
        if len(xs) < MIN:
            out.append(f"\n{nom} : {len(xs)} vidéo(s) avec des vues, il en faut {MIN} pour comparer.")
            continue
        xs.sort(key=lambda x: -x["multiple"])
        out.append(f"\n{nom} : {len(xs)} vidéos, {xs[0]['mediane']:.0f} vues d'habitude")
        out += [f"  🔼 ×{x['multiple']} {x['titre'] or x['sujet']} ({x['vues']} vues)" for x in xs[:3] if x["multiple"] >= 1.3]
        out += [f"  🔽 ×{x['multiple']} {x['titre'] or x['sujet']} ({x['vues']} vues)" for x in xs[-2:] if x["multiple"] <= .7]
        env = max(xs, key=lambda x: x["envois"])
        out.append(f"  📤 Plus partagée : {env['titre'] or env['sujet']} ({env['envois']} envois pour 1 000 vues)" if env["envois"] else "  📤 Aucun partage pour l'instant : c'est le point à travailler.")
        for cle, lab in (("theme", "formats"), ("type_accroche", "accroches"), ("triple", "triple accroche"), ("ouverture", "première image"), ("musique", "musique"), ("compteur", "compteur")):
            g = defaultdict(list)
            for x in xs:
                if x.get(cle):
                    g[x[cle]].append(x["multiple"])
            ok = sorted(((st.median(v), k, len(v)) for k, v in g.items() if len(v) >= MIN_GROUPE), reverse=True)
            if len(ok) >= 2:
                out.append(f"  Par {lab} : " + ", ".join(f"{k} ×{m:.1f} ({n})" for m, k, n in ok[:4]))
    m = manquantes()
    if m:
        out.append("\n⚠️ Plus de 4 jours en ligne et aucune vue relevée : " + ", ".join(f"{NOMS.get(k, k)} {n}" for k, n in sorted(m.items())) + ".")
    return "\n".join(out)
