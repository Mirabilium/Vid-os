"""Garde monétisation : aucune idée ne passe si elle rend la chaîne répétitive. Compare avec les derniers films prévus ou sortis (data/veille/films.json).

Règle de YouTube (aide 1311392, relue le 29/12/2026) : ne sont pas payées les chaînes dont les vidéos semblent sorties d'un moule (mêmes personnages, même situation, même fin), les vidéos
qui choquent ou manipulent, les faux experts IA (santé, droit, argent, politique). Une série avec les mêmes personnages est acceptée si chaque histoire est vraiment différente. L'IA est acceptée comme outil.
C'est la chaîne ENTIÈRE qui est jugée. Ces contrôles réduisent le risque ; ils ne garantissent rien."""
from __future__ import annotations

import datetime as dt
import re

from ..core import read_json
from . import api
from .api import DOSSIER

FILMS = DOSSIER / "films.json"                           # {chaine: [{titre, mecanique, resume, fin, prevu}]} du plus ancien au plus récent
PAR_SEMAINE = 2                                          # films longs par chaîne : au-delà, ça ressemble à une chaîne de production
FENETRE = 6
SENSIBLE = re.compile(r"\b(cure|cancer|diagnos\w+|medication|vaccin\w*|invest(?:ing|ment)s?|crypto|bitcoin|lawsuit advice|élection|election|guérir|médicament|placement)\b", re.I)


def moule(titre: str) -> str:
    """La forme du titre, sans son sujet."""
    t = api.unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode().lower()
    for nom, r in (("et si", r"^(what if|et si)\b"), ("tu", r"^(you|tu|your|ton|ta|tes)\b"), ("pourquoi", r"^(why|pourquoi)\b"), ("comment", r"^(how|comment)\b"), ("duel", r"\b(vs|versus|contre)\b"), ("jours", r"\b\d+ (days|jours|hours|heures|years|ans)\b"), ("le", r"^(the|le|la|les|l)\b")):
        if re.search(r, t):
            return nom
    return "libre"


def objections(chaine: str, idee: dict, films: dict | None = None) -> list[str]:
    F = films if films is not None else read_json(FILMS, {})
    recents, out = F.get(chaine, [])[-FENETRE:], []
    t, texte = idee.get("titre", ""), f"{idee.get('titre', '')} {idee.get('concept', '')}"
    if sum(moule(f["titre"]) == moule(t) for f in recents) >= FENETRE // 2 and moule(t) != "libre":
        out.append(f"même forme de titre (« {moule(t)} ») que la moitié des derniers films")
    if idee.get("mecanique") and sum(f.get("mecanique") == idee["mecanique"] for f in recents[-4:]) >= 2:
        out.append("même mécanique que 2 des 4 derniers films")
    for c, L in F.items():
        for f in L:
            p = max(api.proche(t, f["titre"]), api.proche(texte, f"{f['titre']} {f.get('resume', '')}"))
            if p >= 0.5:
                out.append(f"trop proche de « {f['titre']} »" + (f" ({c} : jamais la même histoire sur deux chaînes)" if c != chaine else ""))
    if SENSIBLE.search(texte):
        out.append("sujet où YouTube refuse les faux experts (santé, argent, droit, politique)")
    return out


def cadence(chaine: str, jour: dt.date, films: dict | None = None) -> bool:
    """Encore de la place cette semaine-là ?"""
    F = films if films is not None else read_json(FILMS, {})
    return sum(bool(f.get("prevu")) and abs((dt.date.fromisoformat(f["prevu"]) - jour).days) < 7 for f in F.get(chaine, [])) < PAR_SEMAINE


def pour_redacteur(chaine: str) -> str:
    L = read_json(FILMS, {}).get(chaine, [])[-FENETRE:]
    if not L:
        return ""
    trop = {m for m in (moule(f["titre"]) for f in L) if m != "libre" and sum(moule(f["titre"]) == m for f in L) >= FENETRE // 2}
    return ("DERNIERS FILMS DE LA CHAÎNE. Une chaîne répétitive n'est pas payée par YouTube : change la situation, le lieu, l'escalade ET la fin.\n" + "\n".join(f"- {f['titre']} ; fin : {f.get('fin', '?')}" for f in L)
            + (f"\nForme de titre à éviter cette fois : {', '.join(sorted(trop))}." if trop else "") + "\nVarie la forme des titres : pas toujours « What If » ou « Et si ».")
