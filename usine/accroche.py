"""Filtre des accroches faibles, sans IA : il écarte les mauvaises premières phrases, il ne prédit pas les bonnes.

Idée reprise (pas le code) de instagram-agent-skill : un score d'accroche repère bien les faibles et presque pas les futurs succès.
Donc ici : aucun bonus, seulement une réécriture demandée, avec le défaut nommé."""
from __future__ import annotations

import re

MOTS = 15                                                 # au-delà, la 1re phrase dure plus de 4 s
MOLLES = re.compile(r"^(did you know|in this (video|short)|welcome|hello|hey guys|hi |today,? (we|i)|let me|let's (talk|take)|have you ever|imagine|once upon|"
                    r"football is|soccer is|there (is|are|was|were)|many people|it is|in the world of|every(one|body) knows)\b", re.I)
VIDES = {"the", "a", "an", "of", "to", "and", "in", "on", "at", "for", "is", "are", "was", "were", "you", "your", "his", "he", "it", "its", "that", "this", "with", "when", "ever"}
TENSION = re.compile(r"\b(but|yet|never|nobody|no one|not|no|without|instead|still|only|wrong|mistake|except|until|\w+n't)\b", re.I)


def _mots(t: str) -> list[str]:
    return re.findall(r"[a-zà-ÿ0-9']+", t.lower().replace("’", "'"))


def _cle(t: str) -> set[str]:
    return {re.sub(r"s$", "", m) for m in _mots(t) if m not in VIDES and len(m) > 2}


def defauts(phrase: str, deja: list[str] = ()) -> list[str]:
    p, out = (phrase or "").strip(), []
    m = _mots(p)
    if not m:
        return ["première phrase vide"]
    if len(m) > MOTS:
        out.append(f"{len(m)} mots, maximum {MOTS}")
    if MOLLES.search(p):
        out.append("début mou : commence par l'action, le nom ou le problème")
    concret = bool(re.search(r"(?<!^)(?<![.!?] )\b[A-Z][a-zà-ÿ]{2,}", p) or re.search(r"\d", p))
    if not (concret or p.endswith("?") or re.search(r"\byou('|’|r|\b)", p, re.I) or TENSION.search(p)):
        out.append("ni nom, ni chiffre, ni question, ni « you », ni contradiction : rien n'oblige à rester")
    k = _cle(p)
    for d in deja:
        c = _cle(d)
        if len(k) >= 2 and c and len(k & c) / min(len(k), len(c)) >= .7:
            out.append(f"presque la même accroche que « {d[:80]} », déjà utilisée")
            break
    return out


def consigne(phrase: str, deja: list[str] = ()) -> str | None:
    d = defauts(phrase, deja)
    return f"ACCROCHE À RÉÉCRIRE (« {phrase[:120]} ») : " + " ; ".join(d) + "." if d else None
