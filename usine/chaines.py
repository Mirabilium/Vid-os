"""Une vidéo, une chaîne. Rien ne part si la chaîne écrite sur la fiche n'est pas celle du compte relié.

Fiches des chaînes : data/chaines.json. Ce dépôt ne publie tout seul QUE pour les chaînes « publication: auto » (Mirabilium).
Pour qu'une autre chaîne se publie seule : la relier dans Zernio, puis mettre "publication": "auto" et "comptes" sur sa fiche. Sans ça, elle sort en paquet à mettre en ligne à la main."""
from __future__ import annotations

import hashlib
import re
import unicodedata

from .core import DATA, log, read_json, write_json

COMPTES = DATA / "comptes.json"
ICI = "mirabilium"                                       # la chaîne par défaut : Shorts quotidiens, posts, statistiques


class MauvaiseChaine(ValueError):
    """Toujours bloquant, jamais réessayé."""


def _net(x) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(x or "")).encode("ascii", "ignore").decode().lower())


def toutes() -> dict:
    return read_json(DATA / "chaines.json", {})


def exiger(fiche: dict) -> str:
    """La fiche doit dire sa chaîne, et cette chaîne doit se publier ici."""
    c = _net(fiche.get("chaine"))
    if not c:
        raise MauvaiseChaine("la fiche ne dit pas pour quelle chaîne est la vidéo (champ « chaine »)")
    if toutes().get(c, {}).get("publication") != "auto":
        raise MauvaiseChaine(f"« {c} » n'est pas une chaîne publiée automatiquement : rien n'est publié")
    return c


def choisir_compte(plateforme: str, comptes: list[dict], chaine: str = ICI) -> str | None:
    """Parmi les comptes reliés à Zernio, celui de cette chaîne, et lui seul. Le compte reconnu la première fois est retenu (empreinte, pas l'identifiant) :
    si un autre compte prend un jour sa place, ou s'il y a un doute, rien n'est publié."""
    voulu = _net((toutes().get(chaine, {}).get("comptes") or {}).get(plateforme) or chaine)
    ici = [a for a in comptes if a.get("platform") == plateforme and a.get("isActive", True) and a.get("enabled", a.get("isEnabled", True))]
    if not ici:
        return None
    ident = lambda a: str(a.get("_id") or a.get("id"))
    empreinte = lambda a: hashlib.sha256(ident(a).encode()).hexdigest()[:16]
    connus, cle = read_json(COMPTES, {}), plateforme if chaine == ICI else f"{chaine}:{plateforme}"
    bons = [a for a in ici if any(voulu in _net(a.get(k)) for k in ("username", "displayName", "name", "handle"))]
    if connus.get(cle):
        a = next((a for a in ici if empreinte(a) == connus[cle]), None)
        a = a or (bons[0] if len(bons) == 1 else None)     # compte reconnecté : accepté seulement si son nom est le bon
    else:
        libre = [a for a in ici if empreinte(a) not in connus.values()]
        a = bons[0] if len(bons) == 1 else libre[0] if chaine == ICI and len(ici) == 1 and libre and not bons else None      # premier passage de Mirabilium : un seul compte relié, celui qui publie déjà
    if a is None or empreinte(a) in {v for k, v in connus.items() if k != cle}:       # un compte n'appartient qu'à une chaîne
        raise MauvaiseChaine(f"{plateforme} : {len(ici)} compte(s) relié(s), aucun n'est à coup sûr celui de « {chaine} ». Rien n'est publié.")
    if connus.get(cle) != empreinte(a):
        write_json(COMPTES, {**connus, cle: empreinte(a)})
    return ident(a)


def verifier_youtube(lien: str, chaine: str = ICI) -> str | None:
    """Après coup : la vidéo est-elle sur la bonne chaîne ? None = oui ou pas vérifiable, sinon le nom de la mauvaise chaîne."""
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", lien or "")
    if not m:
        return None
    try:
        from .niche import _get
        v = _get("videos", part="snippet", id=m[1])
    except Exception as e:                                # pas de clé, quota : la vérification d'avant suffit
        log.warning("chaîne non vérifiée : %s", e.__class__.__name__)
        return None
    nom = v[0]["snippet"]["channelTitle"] if v else ""
    voulu = _net((toutes().get(chaine, {}).get("comptes") or {}).get("youtube") or chaine)
    return nom if nom and voulu not in _net(nom) else None
