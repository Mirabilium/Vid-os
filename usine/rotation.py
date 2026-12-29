"""Deux films longs par jour, en tournant entre les chaînes (demande du propriétaire, 29/12/2026).

Une place = un jour et une heure (config.yaml, longs.creneaux). Une chaîne n'a jamais deux films le même jour. Mémoire : data/planning_longs.json.
Chaîne reliée (Mirabilium) : programmé tout seul à cette heure. Autres chaînes : l'heure est donnée avec le film, à mettre en ligne à la main."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from . import chaines
from .core import CFG, DATA, ROOT, read_json, write_json

FILE, PARIS = DATA / "planning_longs.json", ZoneInfo("Europe/Paris")
DELAI = dt.timedelta(minutes=90)                          # le temps d'envoyer la vidéo


def _heures() -> list[str]:
    return (CFG.get("longs") or {}).get("creneaux") or ["18:00", "21:00"]


def reserver(nom: str, chaine: str, maintenant: dt.datetime | None = None) -> str:
    """La première place libre pour cette chaîne. Un film déjà placé garde sa place tant qu'elle n'est pas passée."""
    now, P = maintenant or dt.datetime.now(PARIS), read_json(FILE, [])
    lu = lambda x: dt.datetime.fromisoformat(x["quand"])
    for x in P:
        if x["nom"] == nom and lu(x) > now + dt.timedelta(minutes=15):
            return x["quand"]
    P = [x for x in P if x["nom"] != nom]
    for j in range(60):
        jour = (now + dt.timedelta(days=j)).date()
        la = [x for x in P if lu(x).astimezone(PARIS).date() == jour]
        if len(la) >= len(_heures()) or any(x["chaine"] == chaine for x in la):
            continue
        for h in _heures():
            t = dt.datetime.combine(jour, dt.time.fromisoformat(h), PARIS)
            if t > now + DELAI and not any(abs((lu(x) - t).total_seconds()) < 3600 for x in la):
                write_json(FILE, sorted([*P, {"nom": nom, "chaine": chaine, "quand": t.isoformat()}], key=lu)[-120:])
                return t.isoformat()
    raise RuntimeError("aucune place libre dans les 60 jours")


def reserver_short(nom: str, chaine: str, maintenant: dt.datetime | None = None) -> str:
    """Un Short par jour et par chaîne, à l'heure de config.yaml (longs.shorts)."""
    now, f = maintenant or dt.datetime.now(PARIS), DATA / "planning_shorts.json"
    P = read_json(f, [])
    if (x := next((x for x in P if x["nom"] == nom), None)) and dt.datetime.fromisoformat(x["quand"]) > now:
        return x["quand"]
    pris = [{"nom": d.parent.name, "chaine": f.get("chaine"), "quand": f["quand"]} for d in (ROOT / "films3d").glob("*/film.json") if (f := read_json(d, {})).get("quand") and f.get("chaine") != "mirabilium" and d.parent.name != nom]
    P, h = [x for x in P if x["nom"] != nom], ((CFG.get("longs") or {}).get("shorts") or {}).get(chaine, "17:00")
    for j in range(60):
        t = dt.datetime.combine((now + dt.timedelta(days=j)).date(), dt.time.fromisoformat(h), PARIS)
        if t > now + dt.timedelta(minutes=30) and not any(x["chaine"] == chaine and x["quand"][:10] == t.isoformat()[:10] for x in [*P, *pris]):
            write_json(f, [*P, {"nom": nom, "chaine": chaine, "quand": t.isoformat()}][-120:])
            return t.isoformat()
    raise RuntimeError("aucune place libre pour ce Short")


def dire(quand: str) -> str:
    t = dt.datetime.fromisoformat(quand).astimezone(PARIS)
    return f"le {t:%d/%m} à {t:%H h %M}".replace(" h 00", " h")


def bilan(maintenant: dt.datetime | None = None) -> str:
    """Ce qui est placé, ce qui se prépare, et le jour où il n'y aura plus rien. Mieux vaut un trou qu'un film bâclé."""
    now = maintenant or dt.datetime.now(PARIS)
    P = [x for x in read_json(FILE, []) if dt.datetime.fromisoformat(x["quand"]) > now]
    e, places = read_json(DATA / "films3d.json", {}), {x["nom"] for x in read_json(FILE, [])}
    att = [d.parent.name for d in sorted((ROOT / "films3d").glob("*/film.json")) if d.parent.name not in places and e.get(d.parent.name, {}).get("statut") != "raté"]
    noms = {k: v["nom"] for k, v in chaines.toutes().items()}
    n = len(P) + len(att)
    return "\n".join(["🎞 Films longs", *[f"{dire(x['quand'])} : {x['nom']} ({noms.get(x['chaine'], x['chaine'])})" for x in P[:6]], f"En fabrication : {', '.join(att) or 'aucun'}.", f"Réserve : {n / len(_heures()):.1f} jour(s)." + (" ⚠️ Il faut écrire de nouveaux films." if n < 3 * len(_heures()) else "")])
