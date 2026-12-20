"""Relecture automatique des scripts, SANS IA (0 appel, 0 €) : les défauts que les juges IA laissent passer.

Chaque défaut est une phrase précise, réinjectée telle quelle dans la critique du tour de correction.
Les défauts « graves » coûtent des points au scénario (formule creuse, appel à s'abonner, accroche lente,
redites) ; les autres ne servent qu'à guider la réécriture.
"""
from __future__ import annotations

import re
from collections import Counter

# formules creuses ou « YouTube 2015 » : la rétention chute dès qu'on les entend
CREUX = [
    r"saviez[- ]vous", r"savais[- ]tu", r"le saviez", r"dans cette vid[ée]o", r"aujourd'hui,? on va",
    r"aujourd'hui,? je", r"abonne", r"n'oublie pas de", r"mets? un like", r"lâche un like", r"active la cloche",
    r"reste[sz]? jusqu'à la fin", r"tu ne vas pas (le )?croire", r"vous ne devinerez", r"sans plus attendre",
    r"il était une fois", r"accroche[- ]toi", r"accrochez[- ]vous", r"\bincroyable", r"\bhallucinant",
    r"\bde fou\b", r"\bdingue\b", r"\blittéralement\b", r"\bfascinant", r"\bépoustouflant", r"\bmindblowing",
    r"et ça,? c'est (vraiment )?fou", r"commençons", r"c'est parti", r"sans transition", r"plongeons",
    r"dans les méandres", r"au cœur de", r"un voyage (fascinant|incroyable)",
]
FIN_INTERDITE = [r"abonne", r"\blike\b", r"cloche", r"commentaire.{0,20}(dis|écris)", r"partage (cette|la) vid"]
# équivalents anglais (identite.langue: en)
CREUX_EN = [r"did you know", r"in this video", r"today we", r"today i", r"subscribe", r"don't forget to",
            r"smash (that|the) like", r"hit the bell", r"stay (until|till) the end", r"you won'?t believe",
            r"without further ado", r"once upon a time", r"buckle up", r"\bincredible\b", r"\bmind[- ]?blowing",
            r"\bliterally\b", r"\bfascinating\b", r"\bjaw[- ]dropping", r"let'?s dive", r"let'?s get started",
            r"\bdelve\b", r"journey through"]
FIN_INTERDITE_EN = [r"subscribe", r"\blike\b.{0,20}(video|button)", r"\bbell\b", r"comment below", r"share this video"]
NOTATIONS = [r"\^", r"≈", r"~", r"\d\s*[x×]\s*10", r"\be\d+\b"]
DEBUTS = ("et là", "mais", "imagine", "en fait", "du coup", "alors", "sauf que", "et pourtant", "or")
MOTS_OUTILS = set("""about after again against because before being between could didn't doesn't during
everyone everything nobody nothing people should something themselves there these thing things those through
would which while years without""".split()) | set("""alors aussi autre avant avec avoir cette celle celui comme comment dans depuis devant
donc elle elles encore entre était étaient être faire fait leur leurs mais même moins notre nous parce
pendant peut plus pour pourquoi quand quelque sans selon sont sous tous tout toute toutes très vers voilà
votre vous avait avaient aurait après encore entre jamais toujours personne quelqu chose choses""".split())


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if s.strip()]


def _words(s: str) -> list[str]:
    return re.findall(r"[\wÀ-ÿ'-]+", s.lower())


def lint(scenes: list[str], kind: str = "short") -> dict:
    """scenes = textes des scènes dans l'ordre. kind = short | long. Renvoie {"graves": [...], "conseils": [...]}."""
    text = " ".join(scenes)
    low = text.lower()
    graves, conseils = [], []
    sents = _sentences(text)
    max_w = 24 if kind == "short" else 30

    from .lang import en
    for pat in (CREUX_EN if en() else CREUX):
        m = re.search(pat, low)
        if m:
            graves.append(f"formule creuse à supprimer : « {m.group(0)} »")
    if scenes:
        last = scenes[-1].lower()
        if any(re.search(p, last) for p in (FIN_INTERDITE_EN if en() else FIN_INTERDITE)):
            graves.append("la fin demande d'interagir (abonnement, like, partage) : finir sur une image ou une vraie question")
        first = scenes[0]
        nw = len(_words(first))
        if kind == "short" and nw > 14:
            graves.append(f"accroche trop lente ({nw} mots) : la 1re phrase doit tenir en 6 à 12 mots et créer la tension")
        if en() and re.match(r"^(in|on|back in|during)\s+(the\s+)?(\d{3,4}|january|february|march|april|may|june|"
                             r"july|august|september|october|november|december|\w+ century)", first.lower()):
            graves.append("ça commence par le contexte (date/lieu) : ouvrir sur le moment fort, le contexte vient après")
        elif re.match(r"^(en|au|le|la|dans les?)\s+(\d{3,4}|janvier|février|mars|avril|mai|juin|juillet|août|"
                    r"septembre|octobre|novembre|décembre|\w+ siècle)", first.lower()):
            graves.append("ça commence par le contexte (date/lieu) : ouvrir sur le moment fort, le contexte vient après")
    long_s = [s for s in sents if len(_words(s)) > max_w]
    for s in long_s[:3]:
        conseils.append(f"phrase trop longue pour l'oral ({len(_words(s))} mots), à couper : « {s[:90]}… »")
    for pat in NOTATIONS:
        m = re.search(pat, text)
        if m:
            conseils.append(f"notation illisible à voix haute « {m.group(0)} » : l'écrire comme on la dit")
    # tutoiement / vouvoiement mélangés
    tu = len(re.findall(r"\b(tu|toi|ton|ta|tes|t')\b", low))
    vous = len(re.findall(r"\b(vous|votre|vos)\b", low))
    if tu >= 2 and vous >= 2 and not en():
        conseils.append(f"tutoiement et vouvoiement mélangés ({tu} « tu » / {vous} « vous ») : tutoyer partout")
    # tics de début de phrase
    debuts = ("and then", "but", "imagine", "actually", "so", "except", "and yet", "now") if en() else DEBUTS
    starts = Counter(next((d for d in debuts if s.lower().startswith(d + " ") or s.lower().startswith(d + ",")), None)
                     for s in sents)
    starts.pop(None, None)
    lim = 2 if kind == "short" else max(4, len(sents) // 25)
    for d, n in starts.items():
        if n > lim:
            conseils.append(f"tic d'écriture : {n} phrases commencent par « {d} »")
    # mots pleins répétés
    cw = Counter(w for w in _words(text) if len(w) >= 6 and w not in MOTS_OUTILS)
    lim_w = 3 if kind == "short" else max(9, len(sents) // 8)
    rep = [f"« {w} » ×{n}" for w, n in cw.most_common(6) if n > lim_w]
    if rep:
        (graves if kind == "short" and len(rep) >= 2 else conseils).append(
            "mots répétés à varier : " + ", ".join(rep[:4]))
    # redites : même suite de 5 mots à deux endroits (typique des coutures entre blocs d'un long format)
    w = _words(text)
    n = 5 if kind == "short" else 6
    seen, dup, skip = {}, [], -1
    for i in range(len(w) - n + 1):
        gram = w[i:i + n]
        g = " ".join(gram)
        pleins = sum(1 for x in gram if len(x) >= 5 and x not in MOTS_OUTILS)
        if i > skip and pleins >= 2 and g in seen and i - seen[g] > 12:
            dup.append(g)
            skip = i + n                     # une redite = un seul signalement, pas un par mot décalé
        seen.setdefault(g, i)
    if dup:
        graves.append("redite (même formulation deux fois) : " + " | ".join(f"« {d} »" for d in dup[:3]))
    return {"graves": graves, "conseils": conseils}


def as_critique(res: dict) -> str:
    items = res["graves"] + res["conseils"]
    return " ; ".join(items)


def penalty(res: dict) -> int:
    """Points retirés au scénario (/20) : 1 par défaut grave, 4 maximum."""
    return min(4, len(res["graves"]))
