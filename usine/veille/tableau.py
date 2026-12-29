"""Tableau de bord : une seule page, sans internet ni programme extérieur. Envoyée chaque jour par Telegram, gardée dans data/veille/tableau.html."""
from __future__ import annotations

from html import escape

from ..chaines import toutes
from ..core import read_json
from . import api, formules, methodes
from .rapport import URL, n

CSS = """:root{--f:#f6f5f1;--c:#fff;--t:#1d1c22;--d:#66636f;--l:#e2dfd6;--a:#1f6f5c;--b:#d9efe8;--r:#a63d2a}@media(prefers-color-scheme:dark){:root{--f:#16161a;--c:#202026;--t:#efeef2;--d:#a3a0ad;--l:#34343d;--a:#6fcdb2;--b:#23443b;--r:#f0917d}}
*{box-sizing:border-box}body{margin:0;background:var(--f);color:var(--t);font:16px/1.5 system-ui,sans-serif}main{max-width:1000px;margin:auto;padding:24px 16px 60px}h1{font-size:26px;margin:0}h2{font-size:19px;margin:36px 0 4px}p{margin:4px 0}small,.d{color:var(--d);font-size:14px}
.trois{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px;margin-top:18px}.k{background:var(--c);border:1px solid var(--l);border-radius:12px;padding:16px}.k b.g{font-size:34px;line-height:1;color:var(--a)}.k h3{margin:6px 0;font-size:18px}.non{color:var(--r)}
.t{overflow-x:auto;background:var(--c);border:1px solid var(--l);border-radius:12px;margin-top:8px}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--l);vertical-align:top}tr:last-child td{border:0}th{color:var(--d);font-weight:600;font-size:13px;white-space:nowrap}td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}a{color:var(--a)}.j{display:block;height:6px;border-radius:3px;background:var(--b);min-width:80px}.j i{display:block;height:6px;border-radius:3px;background:var(--a)}"""
e = lambda x: escape(str(x if x is not None else "?"))


def table(tetes: list[str], lignes: list[list], vide: str = "Rien pour l'instant.") -> str:
    """Une case qui commence par « = » est un nombre, aligné à droite ; une case en tuple est déjà du HTML."""
    if not lignes:
        return f'<p class="d">{e(vide)}</p>'
    case = lambda c: f"<td>{c[0]}</td>" if isinstance(c, tuple) else f'<td class="n">{e(c[1:])}</td>' if isinstance(c, str) and c.startswith("=") else f"<td>{e(c)}</td>"
    return '<div class="t"><table><tr>' + "".join(f"<th>{e(t)}</th>" for t in tetes) + "</tr>" + "".join("<tr>" + "".join(map(case, l)) + "</tr>" for l in lignes) + "</table></div>"


def lien(i: str, t: str) -> tuple:
    return (f'<a href="{URL}{e(i)}">{e(t)}</a>',)


def barre(x) -> tuple:
    return (f'{x}<span class="j"><i style="width:{max(0, min(100, x))}%"></i></span>',) if isinstance(x, (int, float)) else ("?",)


def pistes(d: dict) -> list[dict]:
    """Les 3 premières : bonne note APRÈS objections, et mesurées sur assez de vidéos."""
    return [x for x in d["niches"] if x["confiance"] != "faible"][:3] or d["niches"][:3]


def ecrire(d: dict) -> None:
    H, noms = [], {k: v["nom"] for k, v in toutes().items()}
    noms |= {f"{k}_shorts": f"{v}, Shorts" for k, v in noms.items()}
    s = lambda t, sous, corps: H.append(f"<h2>{e(t)}</h2>" + (f'<p class="d">{e(sous)}</p>' if sous else "") + corps)
    idees = [(c, i) for c, x in d["chaines"].items() for i in x["idees"]]
    cartes = []
    for x in pistes(d):
        q = x["m"].get("petits_q")
        cartes.append(f'<div class="k"><b class="g">{x["nette"]}</b><small> sur 100, confiance {e(x["confiance"])}</small><h3>{e(x["niche"])}</h3><p>{e(x["raison"])}.</p>' + (f"<p>Une petite chaîne visible y fait le plus souvent entre {n(q[0])} et {n(q[2])} vues.</p>" if q else "")
                      + "".join(f'<p class="non">Contre : {e(o)}</p>' for o in x["contre"][:3]) + "</div>")
    H.append('<div class="trois">' + "".join(cartes) + "</div>")
    s("Idées de vidéos à nous", "Note donnée par une IA : un avis, pas une mesure.", table(["Chaîne", "Titre", "Idée", "Note", "Défaut"], [[noms.get(c, c), i["titre"], i["concept"], f"={i['note']}", i.get("defaut", "")] for c, i in idees], "Aucune idée assez forte aujourd'hui."))
    s("La recette de ce qui marche", "Traits qui reviennent dans les vidéos gagnantes, comparées aux ratées de la même niche.", table(["Chaîne", "Étudiées", "Recette", "Mécaniques"], [[noms.get(c, c), f"={r['gagnantes']} + {r['ratees']}", ("<br>".join(e(x) for x in formules.lignes(r)) or "Pas encore assez de vidéos.",), ("<br>".join(e(x) for x in r["mecanismes"][:3]),)] for c, r in d["recettes"].items()]))
    s("Vidéos qui dépassent leur chaîne", "« Fois » = vues divisées par la médiane des films récents de la même chaîne.", table(["Vidéo", "Vues", "Abonnés", "Fois", "Âge", "Phase"], [[lien(v["id"], v["titre"]), f"={n(v['vues'])}", f"={n(v['ab'])}", f"={v.get('x') or '?'}", f"={v['heures'] / 24:.0f} j", v["phase"]] for v in sorted({v["id"]: v for v in d["tendances"]}.values(), key=lambda v: -(v.get("x") or 0))[:15]]))
    s("Explose en ce moment", f"{d['sentinelles']} chaînes relues toutes les 6 h ; moins de 48 h et déjà 2 fois la chaîne.", table(["Vidéo", "Chaîne", "Vues", "Heures", "Fois"], [[lien(a["id"], a["titre"]), a["chaine"], f"={n(a['vues'])}", f"={a['heures']}", f"={a['x']}"] for a in d["explosions"][:12]]))
    s("Ce que le public réclame", "Commentaires les plus aimés, regroupés.", table(["Chaîne", "Demande", "Personnes", "J'aime"], [[noms.get(c, c), q["demande"], f"={q['personnes']}", f"={q['aime']}"] for c, Q in d["demandes"].items() for q in Q]))
    s("Marche dans une autre langue", "", table(["Vidéo", "Langue", "Vues", "Abonnés"], [[lien(v["id"], v["titre"]), v["langue"], f"={n(v['vues'])}", f"={n(v['ab'])}"] for v in d["ailleurs"][:10]]))
    s("Signaux faibles", "Un mot repris par plusieurs chaînes sur plusieurs jours.", table(["Signal", "Chaînes", "Petites", "Vues", "État", "Exemple"], [[x["signal"], f"={x['chaines']}", f"={x['petites']}", f"={n(x['vues'])}", x["etat"], lien(x["ex"][0]["id"], x["ex"][0]["titre"])] for x in d["faibles"]]))
    s("Ce qui bouge vite", "24 dernières heures contre les 24 d'avant.", table(["Vidéo", "Vues par jour", "Fois", "Sens"], [[lien(x["id"], x["titre"]), f"={n(x['parjour'])}", f"={x['x']}", x["sens"]] for x in d["rapides"][:8]], "Il faut 48 h de relevés."))
    s("Niches", "Production et argent sont nos estimations. Bouché : 0 = place libre, 100 = bouché.", table(["Niche", "Nette", "Bouché", "Sens", "Contre"], [[x["niche"], barre(x["nette"]), barre(x["saturation"]), x["sens"] or "1re mesure", " ; ".join(x["contre"]) or "rien de mesuré"] for x in d["niches"]]))
    s("Petites chaînes à surveiller", "", table(["Chaîne", "Abonnés", "Médiane", "Films par semaine", "Dépasse ses abonnés", "Née"], [[c["nom"], f"={n(c['ab'])}", f"={n(c['mediane'])}", f"={c['par_semaine']}", f"={round(100 * c['regulier'])} %", c["nee"]] for c in sorted(read_json(api.DOSSIER / "concurrents.json", {}).values(), key=lambda c: -c["mediane"] / (c["ab"] + 1000))[:15]]))
    s("Mécaniques qui reviennent", "", table(["Mécanique", "Promesse", "Jours vus", "Chaînes à nous", "Copies"], [[m["nom"], m["promesse"], f"={len(m['jours'])}", ", ".join(noms.get(q, q) for q in m["equipes"]), m.get("copies", "")] for m in d["mecanismes"][:12]]))
    tr = lambda R: table(["Trait", "Avec", "Sans", "Vidéos"], [[r["trait"], f"={r['avec']}", f"={r['sans']}", f"={r['n'][0]} / {r['n'][1]}"] for r in R[:10]], "Pas encore 8 vidéos de chaque côté.")
    s("Titres", "Dépassement avec et sans ce trait. Le taux de clic des autres est privé.", tr(d["titres"]))
    s("Miniatures", "", tr(d["miniatures"]))
    s("Dates à préparer", "", table(["Date", "Dans", "Quoi", "Chaînes"], [[x["date"], f"={x['dans']} j", x["quoi"], x["chaines"]] for x in d["calendrier"]]))
    s("Prédictions jugées", f"Réglage : {d['calibrage'].get('origine', '?')}.", table(["Sorte", "Jugées", "Dans la fourchette", "Erreur habituelle", "Penchant"], [[b["categorie"], f"={b['n']}", f"={round(100 * b['juste'])} %", f"={b['erreur']} fois", b["penchant"]] for b in d["bilan"]], "Premiers résultats 7 jours après la première prédiction."))
    s("Nos vidéos : prévu et réel", "", table(["Vidéo", "Prévu", "Réel", "Verdict", "Fiche"], [[a["sujet"], f"={n(a['prevu'])}", f"={n(a['valeur'])}", a["verdict"], a["fiche"]] for a in d["autopsies"]]))
    s("Nos essais", "Comparaisons entre nos vidéos, pas des tests contrôlés.", table(["Appli", "Trait", "Avec", "Sans", "Vidéos", "Conclusion"], [[x["appli"], x["trait"], f"={n(x['avec'])}", f"={n(x['sans'])}", f"={x['n'][0]} / {x['n'][1]}", x["conclusion"]] for x in sorted(d["essais"], key=lambda x: not x["conclusion"].startswith("semble"))[:14]]))
    m = d["methodes"]
    s("Méthodes de notation", f"En service : {m['active']}. 1 = parfait, 0 = hasard.", table(["Méthode", "Ce qu'elle regarde", "Ancien", "Récent"], [[k, methodes.VERSIONS[k][0], f"={v[0]}", f"={v[1]}"] for k, v in (m.get("notes") or {}).items()], f"Comparaison possible à {m['faut'] if 'faut' in m else 80} vidéos suivies, {m['n']} pour l'instant."))
    s("Derniers passages", "Coût : 0 €. YouTube donne 10 000 unités gratuites par jour.", table(["Jour", "Unités", "Pannes", "Vidéo du jour"], [[x["jour"], f"={x['unites']}", ", ".join(x["pannes"]) or "aucune", x["top"][0]["titre"] if x["top"] else ""] for x in read_json(api.DOSSIER / "historique.json", [])[-10:][::-1]]))
    (api.DOSSIER / "tableau.html").write_text(f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Veille YouTube</title><style>{CSS}</style></head><body><main><h1>Les 3 meilleures pistes</h1><p class="d">Relevé du {e(d["jour"])}, API YouTube officielle.</p>{"".join(H)}</main></body></html>', encoding="utf-8")
