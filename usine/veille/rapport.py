"""Rapport du jour : data/veille/rapport.md (complet, avec sources) + résumé Telegram. Que des mesures datées ; ce qui manque est dit."""
from __future__ import annotations

from ..chaines import toutes
from ..core import all_runs, read_json, write_json
from .api import DOSSIER

URL = "https://www.youtube.com/watch?v="


def n(x) -> str:
    x = int(x or 0)
    return f"{x / 1e6:.1f} M".replace(".", ",") if x >= 1_000_000 else f"{x // 1000} 000" if x >= 10_000 else str(x)


def nos_resultats(k: int = 6) -> list[str]:
    out = []
    for r in reversed(all_runs()):
        for p, v in (r.get("videos") or {}).items():
            s = v.get("stats") or {}
            if v.get("post_url") and s.get("vues") is not None:
                out.append(f"- {(v.get('meta') or {}).get('titre') or r.get('sujet')} ({p}) : {n(s['vues'])} vues")
        if len(out) >= k:
            break
    return out[:k]


def ecrire(d: dict) -> str:
    T = sorted(d["tendances"], key=lambda v: -v["score"])
    noms = {k: v["nom"] for k, v in toutes().items()}
    L = [f"# Veille YouTube du {d['jour']}", "", f"Source : API YouTube officielle, relevé du {d['jour']}. {d['unites']} unités utilisées, {d['suivi']} vidéos remesurées. Taux de clic, rétention et revenus des autres chaînes : privés, donc absents.", ""]
    L += ["## Vidéos qui dépassent leur chaîne", *[f"{i}. [{v['titre']}]({URL}{v['id']}) : {n(v['vues'])} vues en {v['heures'] / 24:.0f} j, {n(v['ab'])} abonnés, score {v['score']}, {v['phase']}" for i, v in enumerate(T[:10], 1)], ""]
    for c, x in d["chaines"].items():
        L.append(f"## {noms.get(c, c)}")
        for m in x["mecaniques"]:
            L.append(f"- **{m['nom']}** : {m['promesse']} Émotion : {m['emotion']} ({n(m['vues'])} vues, {m['chaines']} chaînes, copies : {m['copies']}, confiance {'bonne' if m['chaines'] >= 4 else 'moyenne' if m['chaines'] == 3 else 'faible'})")
        for i in x["idees"]:
            L += ["", f"### {i['note']}/100 : {i['titre']}", i["concept"], "", *[f"- {a} : {i.get(b) or 'non précisé'}" for a, b in (("Public", "public"), ("Pourquoi on clique", "attraction"), ("Notre différence", "difference"), ("Pourquoi on reste", "retention"), ("Première phrase", "ouverture"), ("Fin", "fin"), ("Miniature", "miniature"), ("Réplique", "replique"), ("Difficulté", "difficulte"), ("Risque", "risque"), ("Défaut vu par le juge", "defaut"))],
                  f"- Escalade : {' → '.join(map(str, i.get('escalade') or []))}", f"- Autres vidéos : {' ; '.join(map(str, i.get('suites') or []))}", f"- Déjà fait ? {i['clones']['copies']} vidéo(s) proche(s), la plus vue : {n(i['clones']['plus_vue'])}"]
        L += ["", f"Idées écartées : {x['ecartees']}.", ""]
    L += ["## Niches à surveiller", "Production et argent sont nos estimations ; le reste est mesuré.", "", "| Niche | Note | Confiance | Sens | Pourquoi |", "|---|---|---|---|---|", *[f"| {x['niche']} | {x['note']} | {x['confiance']} | {x['sens'] or 'première mesure'} | {x['raison']} |" for x in d["niches"][:10]], ""]
    sat = [x for x in d["niches"] if x["points"]["concurrence"] < 4][:5]
    L += ["## Saturé ou sans chance pour une petite chaîne", *([f"- {x['niche']} : {x['raison']}" for x in sat] or ["Rien de net pour l'instant."]), ""]
    L += ["## Ce qui dure (plus de 6 mois et toujours des vues)", *([f"- {x['titre']} ({x['niche']}, {x['age']} j) : {n(x['parjour'])} vues par jour en ce moment" for x in d["durable"][:10]] or ["Il faut au moins deux jours de mesures."]), ""]
    L += ["## Petites chaînes étudiées", *([f"- {c['nom']} : {n(c['ab'])} abonnés, médiane {n(c['mediane'])} vues, {c['par_semaine']} films par semaine de {c['minutes']} min, {round(100 * c['regulier'])} % des films dépassent son nombre d'abonnés" for c in d["concurrents"]] or ["Aucune nouvelle."]), ""]
    L += ["## Nos dernières vidéos", *(nos_resultats() or ["Pas de vues relevées."]), ""]
    p = d["precision"]
    L += ["## Nos prédictions valent-elles quelque chose ?", f"Corrélation entre notre score du premier jour et les vues gagnées ensuite : {p['rho']} sur {p['n']} vidéos (1 = parfait, 0 = hasard)." if "rho" in p else f"Trop tôt : {p.get('n', 0)} vidéos suivies au moins 5 jours, il en faut 30.", ""]
    if d["pannes"]:
        L += ["## Ce qui n'a pas marché aujourd'hui", *[f"- {k} : {v}" for k, v in d["pannes"].items()], ""]
    DOSSIER.mkdir(parents=True, exist_ok=True)
    (DOSSIER / "rapport.md").write_text("\n".join(L), encoding="utf-8")
    h = read_json(DOSSIER / "historique.json", [])
    write_json(DOSSIER / "historique.json", ([x for x in h if x["jour"] != d["jour"]] + [{"jour": d["jour"], "unites": d["unites"], "pannes": d["pannes"], "top": [{"titre": v["titre"], "vues": v["vues"], "score": v["score"]} for v in T[:5]],
                "niches": {x["niche"]: x["note"] for x in d["niches"]}, "idees": {c: [i["titre"] for i in x["idees"]] for c, x in d["chaines"].items()}}])[-120:])
    M = [f"🔭 Veille du {d['jour']}"]
    for c, x in d["chaines"].items():
        M.append(f"\n{noms.get(c, c)}")
        if x["mecaniques"]:
            M.append("Ça monte : " + " ; ".join(f"{m['nom']} ({n(m['vues'])} vues)" for m in x["mecaniques"][:2]))
        M += [f"💡 {i['note']}/100 : {i['titre']}\n{i['concept']}" for i in x["idees"][:2]] or ["Aucune idée assez forte aujourd'hui."]
    if d["niches"]:
        M.append("\nNiches : " + ", ".join(f"{x['niche']} {x['note']}/100" for x in d["niches"][:3]))
    if d["pannes"]:
        M.append("⚠️ En panne : " + ", ".join(d["pannes"]))
    M.append("Détail : data/veille/rapport.md sur GitHub.")
    return "\n".join(M)
