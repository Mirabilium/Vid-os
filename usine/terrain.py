"""Contrôle de cohérence des schémas vus du dessus (foot et basket), SANS appel IA.

Le rédacteur IA place parfois un attaquant hors-jeu ou fait passer un joueur qui n'a pas le ballon. Ici on rejoue les
plans comme render3d/foot.js (positions gardées d'un plan à l'autre), on corrige ce qui est sûr (hors-jeu, gardien
manquant, joueur hors du terrain, identifiant inconnu) et on renvoie le reste au rédacteur sous forme de critiques.

Foot   : x 0-68, y 0-105 ; l'équipe A attaque vers y = 0, l'équipe B vers y = 105.
Basket : demi-terrain NBA en pieds, x 0-50, y 0-47 ; panier en (25, 5.25), A attaque vers y = 0.
"""
from __future__ import annotations

import math

DIM = {"foot": (68, 105), "basket": (50, 47)}
MARGE = 0.8                                             # l'attaquant est replacé 80 cm derrière la ligne


def _pt(v) -> list[float] | None:
    try:
        return [float(v[0]), float(v[1])] if isinstance(v, (list, tuple)) and len(v) >= 2 else None
    except (TypeError, ValueError):
        return None


def _num(v, d: float) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def ligne_hors_jeu(pos: dict, ballon: list[float], attaque: str) -> float | None:
    """Ordonnée limite pour l'équipe `attaque` : au-delà, hors-jeu (2e dernier défenseur, ballon ou ligne médiane)."""
    dfs = [p for p in pos.values() if p["eq"] != attaque and p["eq"] in "AB"]
    if len(dfs) < 2:
        return None
    if attaque == "A":
        return min(sorted(p["y"] for p in dfs)[1], ballon[1], 52.5)
    return max(sorted((p["y"] for p in dfs), reverse=True)[1], ballon[1], 52.5)


def _hors(y: float, ligne: float, attaque: str) -> bool:
    return y < ligne - 0.05 if attaque == "A" else y > ligne + 0.05


def controle(script: dict, sport: str = "foot") -> list[str]:
    """Corrige `script` sur place. Renvoie les incohérences que seul le rédacteur peut corriger."""
    W, L = DIM[sport]
    plans = [p for p in script.get("plans") or [] if p.get("type") == "terrain"]
    if not plans:
        return []
    soucis: list[str] = []
    cx = lambda v: max(1.0, min(W - 1.0, _num(v, W / 2)))     # noqa: E731
    cy = lambda v: max(1.0, min(L - 1.0, _num(v, L / 2)))     # noqa: E731

    # nettoyage de forme
    for p in plans:
        for k in ("pions", "mouvements", "fleches", "zones", "etiquettes"):
            p[k] = [x for x in (p.get(k) or []) if isinstance(x, dict)]
        p["pions"] = [q for q in p["pions"] if q.get("id")]
        for q in p["pions"]:
            q["id"], q["x"], q["y"] = str(q["id"]), cx(q.get("x")), cy(q.get("y"))
        p["mouvements"] = [m for m in p["mouvements"] if _pt(m.get("a"))]
        for m in p["mouvements"]:
            a = _pt(m["a"])
            m["a"] = [cx(a[0]), cy(a[1])]
        if isinstance(p.get("ballon"), list):
            b = _pt(p["ballon"])
            p["ballon"] = [max(0.0, min(W, b[0])), max(0.0, min(L, b[1]))] if b else None

    if sport == "foot":                                      # deux gardiens : sinon la ligne de hors-jeu est fausse
        tous = [q for p in plans for q in p["pions"]]
        for eq, y in (("A", 100), ("B", 4)):
            if any(q.get("equipe", "A") == eq for q in tous) and not any(
                    q.get("equipe", "A") == eq and (str(q.get("n")) == "1" or str(q["id"]).startswith("gk")) for q in tous):
                plans[0]["pions"].append({"id": f"gk_{eq.lower()}_auto", "equipe": eq, "n": 1, "x": 34, "y": y})

    pos: dict[str, dict] = {}
    ballon, tenu, coup_pied, actifs = [W / 2, L * 0.57], None, False, 0
    for i, p in enumerate(plans):
        no = f"plan {i + 1}"
        if p.get("reset"):
            pos = {}
        for q in p["pions"]:
            old = pos.get(q["id"], {})
            pos[q["id"]] = {"x": q["x"], "y": q["y"], "eq": str(q.get("equipe") or old.get("eq") or "A")}
        for rid in p.get("retirer") or []:
            pos.pop(rid, None)
        for eq in "AB":
            n = sum(v["eq"] == eq for v in pos.values())
            if n > (11 if sport == "foot" else 5):
                soucis.append(f"{no} : {n} joueurs dans l'équipe {eq}, c'est trop")
        # identifiants inconnus : retirés (ils ne seraient pas dessinés)
        p["mouvements"] = [m for m in p["mouvements"] if m.get("id") in pos]
        p["fleches"] = [f for f in p["fleches"] if all((isinstance(f.get(k), str) and f[k] in pos) or _pt(f.get(k))
                                                       for k in ("de", "a"))]
        if isinstance(p.get("ballon"), str) and p["ballon"] not in pos:
            p.pop("ballon")
        passes = [f for f in p["fleches"] if (f.get("style") or "passe") == "passe"]
        tirs = [f for f in p["fleches"] if f.get("style") == "tir"]
        if p.get("ballon") is None and passes:               # la passe arrive : le ballon suit
            p["ballon"] = passes[-1]["a"]
        if p["mouvements"] or p["fleches"] or p["zones"] or p["pions"]:
            actifs += 1

        if i == 0 or p.get("reset"):                         # (nouvelle scène) point de départ du ballon = le premier passeur ou porteur
            src = passes[0]["de"] if passes else p.get("ballon")
            if isinstance(src, str):
                ballon, tenu = [pos[src]["x"], pos[src]["y"]], src
            elif _pt(src):
                ballon = _pt(src)
        proche = min(pos, key=lambda k: math.dist((pos[k]["x"], pos[k]["y"]), ballon), default=None)
        porteur = tenu if tenu in pos else proche
        att = pos[porteur]["eq"] if porteur else "A"
        if passes and isinstance(passes[0]["de"], str):
            att = pos[passes[0]["de"]]["eq"]
        if sport == "foot":
            if (ballon[1] < 2 or ballon[1] > L - 2) and (ballon[0] < 4 or ballon[0] > W - 4):
                coup_pied = True                             # corner : pas de hors-jeu direct
            elif 20 < ballon[1] < L - 20:
                coup_pied = False

        # continuité du ballon
        dernier = None
        for f in passes:
            de = f["de"]
            if isinstance(de, str):
                if dernier is None and math.dist((pos[de]["x"], pos[de]["y"]), ballon) > (7 if sport == "foot" else 6):
                    soucis.append(f"{no} : « {de} » fait une passe mais le ballon est ailleurs")
                elif isinstance(dernier, str) and dernier != de:
                    soucis.append(f"{no} : passe vers « {dernier} » puis passe de « {de} » : le ballon saute")
            if isinstance(f["a"], str) and isinstance(de, str) and pos[f["a"]]["eq"] != pos[de]["eq"]:
                soucis.append(f"{no} : passe de « {de} » vers un adversaire (« {f['a']} »)")
            dernier = f["a"]
        for f in tirs:
            o = [pos[f["de"]]["x"], pos[f["de"]]["y"]] if isinstance(f["de"], str) else _pt(f["de"])
            but = (W / 2, 0) if sport == "foot" else (25, 5.25)
            if sport == "foot" and isinstance(f["de"], str) and pos[f["de"]]["eq"] == "B":
                but = (W / 2, L)
            if math.dist(o, but) > (40 if sport == "foot" else 36) and isinstance(f["de"], str) \
                    and not any(m["id"] == f["de"] for m in p["mouvements"]):
                soucis.append(f"{no} : tir de trop loin ({math.dist(o, but):.0f}), rapproche le tireur")

        # positions en fin de plan
        fin = {k: dict(v) for k, v in pos.items()}
        for m in p["mouvements"]:
            d = math.dist((fin[m["id"]]["x"], fin[m["id"]]["y"]), m["a"])
            if d > (55 if sport == "foot" else 45):
                soucis.append(f"{no} : « {m['id']} » se déplace de {d:.0f} d'un coup, irréaliste")
            fin[m["id"]]["x"], fin[m["id"]]["y"] = m["a"]
        b1 = p.get("ballon")
        cible = b1 if isinstance(b1, str) else None
        b_fin = [fin[b1]["x"], fin[b1]["y"]] if cible else (_pt(b1) or list(ballon))
        receveurs = {cible} if cible else set()
        for f in passes:                                     # receveur = la cible, ou celui qui court vers le point visé
            if isinstance(f["a"], str):
                receveurs.add(f["a"])
            else:
                a = _pt(f["a"])
                k = min((k for k in fin if fin[k]["eq"] == att), default=None,
                        key=lambda k: math.dist((fin[k]["x"], fin[k]["y"]), a))
                if k and math.dist((fin[k]["x"], fin[k]["y"]), a) < 6:
                    receveurs.add(k)

        if sport == "foot" and not coup_pied:
            s = 1 if att == "A" else -1
            # 1) départ : personne n'est hors-jeu au moment où le ballon part
            lim = ligne_hors_jeu(pos, ballon, att)
            if lim is not None:
                ecrits = {q["id"]: q for q in p["pions"]}
                for k, v in pos.items():
                    if v["eq"] == att and k != porteur and _hors(v["y"], lim, att):
                        y = max(1.0, min(L - 1.0, lim + s * MARGE))
                        if fin[k]["y"] == v["y"]:
                            fin[k]["y"] = y
                        v["y"] = y
                        if k in ecrits:
                            ecrits[k]["y"] = y
                        else:
                            q = {"id": k, "equipe": v["eq"], "x": v["x"], "y": y}
                            p["pions"].append(q)
            # 2) arrivée : seuls le receveur (parti en jeu) et le porteur peuvent dépasser la ligne
            lim = ligne_hors_jeu(fin, b_fin, att)
            if lim is not None:
                mv = {m["id"]: m for m in p["mouvements"]}
                for k, v in fin.items():
                    if v["eq"] == att and k not in receveurs and k != porteur and _hors(v["y"], lim, att):
                        v["y"] = max(1.0, min(L - 1.0, lim + s * MARGE))
                        if k in mv:
                            mv[k]["a"] = [v["x"], v["y"]]
                        else:
                            p["mouvements"].append({"id": k, "a": [v["x"], v["y"]]})
        pos, ballon, tenu = fin, b_fin, cible
    if actifs < 0.7 * len(plans):
        soucis.append(f"seulement {actifs} plans sur {len(plans)} montrent une action : chaque plan doit bouger "
                      "(mouvement, flèche ou zone) et illustrer sa phrase")
    if len(pos) < (10 if sport == "foot" else 6):
        soucis.append(f"seulement {len(pos)} pions : montre les vraies structures des deux équipes")
    return soucis[:8]
