"""Rapport du jour : data/veille/rapport.md (complet, avec sources) + résumé Telegram. Que des mesures datées ; ce qui manque est dit."""
from __future__ import annotations

from ..chaines import toutes
from ..core import all_runs, read_json, write_json
from . import formules, methodes, moules, percer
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
    noms |= {f"{k}_shorts": f"{v}, Shorts" for k, v in noms.items()}
    L = [f"# Veille YouTube du {d['jour']}", "", f"Source : API YouTube officielle, relevé du {d['jour']}. {d['unites']} unités utilisées, {d['suivi']} vidéos remesurées. Taux de clic, rétention et revenus des autres chaînes : privés, donc absents.", ""]
    L += ["## Vidéos qui dépassent leur chaîne", *[f"{i}. [{v['titre']}]({URL}{v['id']}) : {n(v['vues'])} vues en {v['heures'] / 24:.0f} j, {n(v['ab'])} abonnés, {str(v['x']) + ' fois sa chaîne' if v.get('x') else 'dépassement inconnu'}, score {v['score']}, {v['phase']}" for i, v in enumerate(T[:10], 1)], ""]
    L += ["## Explose en ce moment", f"{d['sentinelles']} chaînes relues toutes les 6 h. Vidéo de moins de 48 h qui a déjà 2 fois les vues habituelles de sa chaîne.", *([f"- [{a['titre']}]({URL}{a['id']}) ({a['chaine']}, {n(a['ab'])} abonnés) : {n(a['vues'])} vues en {a['heures']} h, {a['x']} fois sa chaîne" for a in d["explosions"][:12]] or ["Rien pour l'instant."]), ""]
    L += ["## Ce que le public réclame", "Regroupé par l'IA depuis les commentaires les plus aimés, preuves recomptées.", *([f"- {noms.get(e, e)} : {q['demande']} ({q['personnes']} personnes, {q['aime']} j'aime)" for e, Q in d["demandes"].items() for q in Q] or ["Rien de net."]), ""]
    L += ["## Marche dans une autre langue", *([f"- [{v['titre']}]({URL}{v['id']}) [{v['langue']}{', Short' if v['court'] else ''}] : {n(v['vues'])} vues, {n(v['ab'])} abonnés" for v in d["ailleurs"][:12]] or ["Rien pour l'instant."]), ""]
    L += ["## Ce qui intrigue les gens (Wikipédia)", *([f"- {lg} : " + " ; ".join(f"{s['page']} ({n(s['lectures'])} lectures, {'nouveau' if s['neuf'] else str(s['x']) + ' fois'})" for s in S) for lg, S in d["curiosite"].items() if S] or ["Pas de relevé."]), ""]
    L += ["## Recherches inventées par la veille", *([f"- « {r['recherche']} » ({noms.get(r['equipe'], r['equipe'])}) : {r['neufs']} vidéo(s) neuve(s) en {r['essais']} essai(s), {'gardée' if r['garde'] else 'abandonnée'}" for r in d["recherches"][:15]] or ["Aucune encore."]), ""]
    for c, x in d["chaines"].items():
        L.append(f"## {noms.get(c, c)}")
        for m in x["mecaniques"]:
            L.append(f"- **{m['nom']}** : {m['promesse']} Émotion : {m['emotion']} ({n(m['vues'])} vues, {m['chaines']} chaînes, copies : {m['copies']}, confiance {'bonne' if m['chaines'] >= 4 else 'moyenne' if m['chaines'] == 3 else 'faible'})")
        for i in x["idees"]:
            L += ["", f"### {i['note']}/100 : {i['titre']}", i["concept"], "", *[f"- {a} : {i.get(b) or 'non précisé'}" for a, b in (("Public", "public"), ("Pourquoi on clique", "attraction"), ("Notre différence", "difference"), ("Pourquoi on reste", "retention"), ("Première phrase", "ouverture"), ("Fin", "fin"), ("Miniature", "miniature"), ("Réplique", "replique"), ("Difficulté", "difficulte"), ("Risque", "risque"), ("Défaut vu par le juge", "defaut"))],
                  f"- Escalade : {' → '.join(map(str, i.get('escalade') or []))}", f"- Autres vidéos : {' ; '.join(map(str, i.get('suites') or []))}", f"- Déjà fait ? {i['clones']['copies']} vidéo(s) proche(s), la plus vue : {n(i['clones']['plus_vue'])}"]
        L += ["", f"Idées écartées : {x['ecartees']}.", ""]
    L += ["## Niches à surveiller", "Production et argent sont nos estimations ; le reste est mesuré.", "", "« Nette » = la note moins 5 points par objection du contradicteur.", "", "| Niche | Nette | Note | Bouché (sur 100) | Confiance | Sens | Pour | Contre |", "|---|---|---|---|---|---|---|---|", *[f"| {x['niche']} | {x['nette']} | {x['note']} | {x['saturation'] if x['saturation'] is not None else '?'} | {x['confiance']} | {x['sens'] or 'première mesure'} | {x['raison']} | {' ; '.join(x['contre']) or 'rien de mesuré'} |" for x in d["niches"][:10]], ""]
    sat = [x for x in d["niches"] if x["points"]["concurrence"] < 4][:5]
    L += ["## Saturé ou sans chance pour une petite chaîne", *([f"- {x['niche']} : {x['raison']}" for x in sat] or ["Rien de net pour l'instant."]), ""]
    L += ["## Ce qui dure (plus de 6 mois et toujours des vues)", *([f"- {x['titre']} ({x['niche']}, {x['age']} j) : {n(x['parjour'])} vues par jour en ce moment" for x in d["durable"][:10]] or ["Il faut au moins deux jours de mesures."]), ""]
    L += ["## Petites chaînes étudiées", *([f"- {c['nom']} : {n(c['ab'])} abonnés, médiane {n(c['mediane'])} vues, {c['par_semaine']} films par semaine de {c['minutes']} min, {round(100 * c['regulier'])} % des films dépassent son nombre d'abonnés" for c in d["concurrents"]] or ["Aucune nouvelle."]), ""]
    L += ["## Nos dernières vidéos", *(nos_resultats() or ["Pas de vues relevées."]), ""]
    trait = lambda R: [f"- {r['trait']} : {r['avec']} fois la chaîne avec, {r['sans']} sans ({r['n'][0]} et {r['n'][1]} vidéos)" for r in R[:8]] or ["Pas encore 8 vidéos de chaque côté."]
    L += ["## Percer ou rater : la différence dans une même chaîne", "Rang de chaque Short dans sa propre chaîne. Lien observé, pas une cause.", *percer.en_clair(), ""]
    L += ["## Nos moules : est-ce que la tendance s'épuise ?", "Vidéos du moule comparées aux autres vidéos du même âge dans les mêmes chaînes. 1 = pareil que le reste.", *moules.en_clair(), ""]
    L += ["## La recette de ce qui marche", "Vidéos regardées en entier par Gemini. Une règle demande 4 gagnantes de 3 chaînes ; « différence nette » veut dire que les ratées le font nettement moins.", ""]
    for c, r in d["recettes"].items():
        L += [f"### {noms.get(c, c)} ({r['gagnantes']} gagnantes, {r['ratees']} ratées étudiées)", *(["- " + x for x in formules.lignes(r)] or ["Pas encore assez de vidéos pour une règle."]), *[f"- Mécanique vue : {m}" for m in r["mecanismes"][:4]], ""]
    if f := d["relu"]:
        L += [f"### Notre film « {f['film']} » devant la recette : {f['note'] if f['note'] is not None else '?'}/100", *[f"- Déjà bien : {x}" for x in f["suit"]], *[f"- {x['ou']} : {x['probleme']} Proposition : {x['remplacement']}" for x in f["corrections"]], ""]
    L += ["## Signaux faibles", "Un mot repris par plusieurs chaînes sur plusieurs jours.", *([f"- {s['signal']} : {s['chaines']} chaînes dont {s['petites']} petites, {s['etat']}" for s in d["faibles"]] or ["Aucun."]), ""]
    L += ["## Titres", "Lien observé, pas une cause.", *trait(d["titres"]), "", "## Miniatures", *trait(d["miniatures"]), ""]
    L += ["## Dates à préparer", *([f"- {e['date']} (dans {e['dans']} j) : {e['quoi']} [{e['chaines']}]" for e in d["calendrier"]] or ["Rien dans les 60 jours."]), ""]
    L += ["## Prédictions jugées", f"Réglage actuel : {d['calibrage'].get('origine', '?')}.", *([f"- {b['categorie']} : {round(100 * b['juste'])} % dans la fourchette sur {b['n']}, erreur habituelle {b['erreur']} fois, {b['penchant']}" for b in d["bilan"]] or ["Premiers résultats 7 jours après la première prédiction."]), ""]
    L += ["## Nos vidéos : prévu et réel", *([f"- {a['sujet']} : prévu {n(a['prevu'])}, réel {n(a['valeur'])}, {a['verdict']} ({a['fiche']})" for a in d["autopsies"]] or ["Aucune vidéo jugée pour l'instant."]), ""]
    L += ["## Nos essais", "Comparaisons entre nos vidéos, pas des tests contrôlés.", *([f"- {e['appli']}, {e['trait']} : {n(e['avec'])} vues avec, {n(e['sans'])} sans ({e['n'][0]} et {e['n'][1]}), {e['conclusion']}" for e in d["essais"] if e["conclusion"].startswith("semble")] or ["Aucune différence nette."]), ""]
    m = d["methodes"]
    L += ["## Méthodes de notation", *([f"- {k} ({methodes.VERSIONS[k][0]}) : {v[0]} sur l'ancien, {v[1]} sur le récent" for k, v in m["notes"].items()] + [f"Proposition : passer à {m['propose']}." if m["propose"] else f"On garde {m['active']}."] if m.get("notes") else [f"Comparaison possible à {m['faut']} vidéos suivies, {m['n']} pour l'instant."]), ""]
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
    if d["explosions"]:
        M.append("\n🚨 Explose : " + " ; ".join(f"{a['titre']} ({a['x']} fois sa chaîne)" for a in d["explosions"][:2]))
    if Q := sorted((q for x in d["demandes"].values() for q in x), key=lambda q: -q["aime"])[:2]:
        M.append("🙋 Le public réclame : " + " ; ".join(q["demande"] for q in Q))
    if d["niches"]:
        M.append("\nNiches : " + ", ".join(f"{x['niche']} {x['nette']}/100" for x in d["niches"][:3]))
    for c, r in d["recettes"].items():
        if r["sure"]:
            M.append(f"🧪 Recette {noms.get(c, c)} : " + " ; ".join(f"{t['valeur']}" for t in r["sure"][:3]))
    if d["relu"] and d["relu"]["corrections"]:
        M.append(f"✏️ Film {d['relu']['film']} : {len(d['relu']['corrections'])} correction(s) proposée(s) dans le rapport.")
    if d["methodes"].get("propose"):
        M.append(f"La méthode {d['methodes']['propose']} prédit mieux que {d['methodes']['active']} : à toi de dire si on change.")
    if d["pannes"]:
        M.append("⚠️ En panne : " + ", ".join(d["pannes"]))
    M.append("Détail : data/veille/rapport.md sur GitHub.")
    return "\n".join(M)
