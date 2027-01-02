"""Un moule s'use : quand une tendance qu'on suit s'essouffle, on en change avant de couler avec elle.

mesure  : percer.py classe déjà chaque Short dans SA chaîne ; ici on compare les vidéos d'un moule aux AUTRES vidéos du même âge dans les mêmes chaînes, récentes (3 à 16 jours)
          contre plus anciennes (17 à 60 jours). Comparer au même âge évite l'erreur classique : une vieille vidéo a toujours plus de vues.
états   : « monte », « tient », « s'essouffle », « épuisé », ou « pas assez de vidéos » (moins de 10 vidéos ou de 3 chaînes d'un côté).
relève  : un moule épuisé deux jours de suite est remplacé par le meilleur moule récent que la chaîne sait faire (usine/ville.py) ; message Telegram, retour possible.
nouveau : un début de titre repris par 3 chaînes au moins dans des vidéos qui explosent, et absent de la liste, est signalé."""
from __future__ import annotations

import datetime as dt
import math
import re
import statistics as st
from collections import Counter, defaultdict

from ..core import read_json, write_json
from . import api

_r = lambda p: re.compile(p, re.I)
MOULES = {
    "ville_fr": ("« Dans cette ville… »", _r(r"\bdans (cette|ma|ce|notre) (ville|village|monde|pays)\b")),
    "ville_en": ("« In this town… »", _r(r"\b(in this|my) (town|city|village|world)\b")),
    "etsi_fr": ("« Et si tu… »", _r(r"^\W*et s(i|['’]il)\b")),
    "whatif_en": ("« What if you… »", _r(r"^\W*what if\b")),
    "regle_fr": ("« Si tu fais ça, il t'arrive ça »", _r(r"^\W*(si (tu|on|le|la|ton|ta)|ne \w+ jamais|n['’]\w+ jamais)\b")),
    "regle_en": ("« Never do this » / « What to do if »", _r(r"^\W*(never|don['’]?t|what to do if|if you)\b")),
    "pov": ("« Imagine » / « POV »", _r(r"^\W*(imagine|pov|tu es)\b")),
    "ne_en": ("« Et si tu étais né… » / « Pourquoi c'est horrible d'être… »", _r(r"\b(n[ée]e? (en|au|aux|dans)|born (in|as)|horrible d)")),
    "secret": ("le secret d'un proche", _r(r"\b(secret|en cachette|had no idea|sans que tu)")),
    "supporters": ("la vie des supporters", _r(r"\bfans?\b|supporter")),
    "peut_il": ("« Ce club peut-il… ? »", _r(r"^\W*(can|could|bisakah|peut)\b|simul")),
}
# les moules qu'usine/ville.py sait écrire : phrase imposée, contrôle de la première phrase, mot-dièse, format expliqué à l'auteur
ECRITS = {
    "pompon": {
        "ville_fr": {"phrase": "Dans cette ville,", "debut": r"^dans cette ville", "tag": "#shorts #danscetteville #animation", "format": "une ville où tout est normal, sauf UNE règle absurde"},
        "etsi_fr": {"phrase": "Et si", "debut": r"^et s(i|['’]il)", "tag": "#shorts #etsi #animation", "format": "la vraie vie de tous les jours, sauf UNE chose absurde qui arrive au héros"},
        "regle_fr": {"phrase": "Si tu", "debut": r"^si (tu|on|ton|ta)", "tag": "#shorts #histoire #animation", "format": "un geste que tout le monde fait, et ce geste a UNE conséquence absurde pour le héros"},
        "secret": {"phrase": "Ta", "debut": r"^(ta|ton|tes) ", "tag": "#shorts #histoire #animation", "format": "un proche du héros cache UN secret énorme ; le public le voit avant le héros"},
    },
    "pancake": {
        "ville_en": {"phrase": "In this town,", "debut": r"^in this town", "tag": "#shorts #inthistown #animation", "format": "a town where everything is normal, except ONE absurd rule"},
        "whatif_en": {"phrase": "What if", "debut": r"^what if", "tag": "#shorts #whatif #animation", "format": "normal everyday life, except ONE absurd thing that happens to the hero"},
        "regle_en": {"phrase": "Never", "debut": r"^never", "tag": "#shorts #story #animation", "format": "one ordinary thing nobody should ever do, because it has ONE absurd consequence for the hero"},
        "secret": {"phrase": "Your", "debut": r"^your ", "tag": "#shorts #story #animation", "format": "someone close to the hero hides ONE huge secret; the audience sees it before the hero does"},
    },
}
DEPART = {"pompon": "ville_fr", "pancake": "ville_en"}
RECENT, ANCIEN, MIN_V, MIN_C = (3, 16), (17, 60), 10, 3


def _f():
    return api.DOSSIER / "moules.json"


def reperer(V: list[dict]) -> dict:
    """Pour percer.mesurer : par moule, [vues rapportées aux AUTRES Shorts de la chaîne au même âge, en puissances de 2], récentes puis anciennes."""
    out = {}
    for cote, (a, b) in (("r", RECENT), ("a", ANCIEN)):
        L = [v for v in V if a <= v["heures"] / 24 <= b]
        for k, (_, r) in MOULES.items():
            dedans, dehors = [v for v in L if r.search(v["titre"])], [v["vues"] for v in L if not r.search(v["titre"])]
            if not dedans:
                continue
            ref = st.median(dehors) if len(dehors) >= 3 else st.median(v["vues"] for v in V)      # chaîne qui ne fait que ça : sa propre médiane
            out.setdefault(k, {"r": [], "a": []})[cote] = [round(math.log2((v["vues"] + 1) / (ref + 1)), 2) for v in dedans][:15]
    return out


def etats() -> list[dict]:
    par = defaultdict(lambda: {"r": [], "a": [], "cr": set(), "ca": set()})
    for c, x in read_json(api.DOSSIER / "percer.json", {}).get("chaines", {}).items():
        for k, m in (x.get("m") or {}).items():
            for s in "ra":
                par[k][s] += m[s]
                if m[s]:
                    par[k]["c" + s].add(c)
    out = []
    for k, p in par.items():
        r, a = (st.median(p[s]) if p[s] else None for s in "ra")
        if min(len(p["r"]), len(p["a"])) < MIN_V or min(len(p["cr"]), len(p["ca"])) < MIN_C:
            e = "pas assez de vidéos"
        else:
            d = r - a
            e = "monte" if d >= .6 else "épuisé" if (d <= -1 and r < 0) or r <= -1 else "s'essouffle" if d <= -.6 else "tient"
        out.append({"moule": k, "nom": MOULES[k][0], "etat": e, "recent": None if r is None else round(2 ** r, 2), "avant": None if a is None else round(2 ** a, 2), "n": [len(p["r"]), len(p["a"])], "chaines": len(p["cr"] | p["ca"])})
    return sorted(out, key=lambda x: -(x["recent"] or 0))


def nouveaux(explosions: list[dict]) -> list[dict]:
    """Débuts de titre (3 mots) repris par 3 chaînes au moins, absents de la liste."""
    C = defaultdict(set)
    for v in explosions:
        t = re.sub(r"[^\w'’ ]", " ", v["titre"].lower()).split()
        if len(t) >= 4 and not any(r.search(v["titre"]) for _, r in MOULES.values()):
            C[" ".join(t[:3])].add(v["cid"])
    return [{"debut": k, "chaines": len(c)} for k, c in sorted(C.items(), key=lambda x: -len(x[1])) if len(c) >= 3][:5]


def actif(ch: str) -> str:
    k = read_json(_f(), {}).get("actif", {}).get(ch)
    return k if k in ECRITS.get(ch, {}) else DEPART.get(ch, "")


def reglage(ch: str) -> dict:
    """Pour usine/ville.py. Le moule du moment, sauf après 3 histoires de suite dedans : une d'un autre moule.
    YouTube refuse la monétisation aux vidéos « répétitives » (docs/PERCER.md), et ça essaie le format suivant avant que celui-ci s'use."""
    from .. import ville
    E, k = ECRITS[ch], actif(ch)
    from .. import labo
    if m := labo.moule(ch):                               # nos propres vues passent avant la tendance générale
        return E[m]
    T = [str(f.get("titre")) for f in ville.faits() if f.get("chaine") == ch]
    dans = lambda m, t: bool(re.match(E[m]["debut"], t, re.I))                 # noqa: E731
    if len(T) < 3 or not all(dans(k, t) for t in T[-3:]):
        return E[k]
    vu = lambda m: max((i for i, t in enumerate(T) if dans(m, t)), default=-1)  # noqa: E731
    return E[min((m for m in E if m != k), key=vu)]                            # celui qui n'a pas servi depuis le plus longtemps


def relever(explosions: list[dict], prevenir=None) -> dict:
    d, E, jour = read_json(_f(), {}), {x["moule"]: x for x in etats()}, api.maintenant().date()
    A, us, chg = d.setdefault("actif", {}), d.setdefault("epuise_depuis", {}), []
    for ch in ECRITS:
        k = actif(ch)
        if E.get(k, {}).get("etat") != "épuisé":
            us.pop(ch, None)
            continue
        us.setdefault(ch, jour.isoformat())
        if us[ch] == jour.isoformat():                    # un seul mauvais relevé ne suffit pas
            continue
        L = [E[m] for m in ECRITS[ch] if m != k and m in E and E[m]["etat"] in ("monte", "tient") and E[m]["recent"] >= 1.2 * (E[k]["recent"] or 0)]
        if L:
            m = max(L, key=lambda x: x["recent"])
            A[ch] = m["moule"]
            us.pop(ch)
            chg.append({"chaine": ch, "de": k, "vers": m["moule"], "jour": jour.isoformat()})
    d["changements"] = (d.get("changements", []) + chg)[-30:]
    d["nouveaux"] = nouveaux(explosions)
    d["etats"], d["jour"] = list(E.values()), jour.isoformat()
    write_json(_f(), d)
    if chg and prevenir:
        prevenir("🔄 Tendance épuisée, je change de moule :\n" + "\n".join(f"- {c['chaine']} : {MOULES[c['de']][0]} faisait {E[c['de']]['recent']} fois la normale (avant : {E[c['de']]['avant']}). Je passe à {MOULES[c['vers']][0]}, {E[c['vers']]['recent']} fois." for c in chg))
    return d


def pour_redacteur() -> str:
    E = read_json(_f(), {}).get("etats", [])
    bas, haut = [x["nom"] for x in E if x["etat"] in ("épuisé", "s'essouffle")], [x["nom"] for x in E if x["etat"] == "monte"]
    return "\n".join(x for x in ("MOULES QUI MONTENT : " + ", ".join(haut) if haut else "", "MOULES QUI S'USENT (à éviter, ou à tordre franchement) : " + ", ".join(bas) if bas else "") if x)


def en_clair() -> list[str]:
    d = read_json(_f(), {})
    if not d.get("etats"):
        return ["Première mesure au prochain passage."]
    L = [f"- {x['nom']} : **{x['etat']}**" + (f", {x['recent']} fois la normale ces deux dernières semaines, {x['avant']} avant ({x['n'][0]} et {x['n'][1]} vidéos, {x['chaines']} chaînes)" if x["etat"] != "pas assez de vidéos" else f" ({sum(x['n'])})") for x in d["etats"]]
    L += [f"- Chez nous : {c} écrit en ce moment avec {MOULES[actif(c)][0]}." for c in ECRITS]
    L += [f"- 🔄 {c['jour']} : {c['chaine']} est passé de {MOULES[c['de']][0]} à {MOULES[c['vers']][0]}." for c in d.get("changements", [])[-5:]]
    return L + [f"- Nouveau moule possible : « {n['debut']}… », {n['chaines']} chaînes." for n in d.get("nouveaux", [])]
