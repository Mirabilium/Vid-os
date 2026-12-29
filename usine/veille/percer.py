"""Ce qui sépare une vidéo qui perce d'une vidéo ratée DE LA MÊME CHAÎNE : même public, même taille, donc la différence vient de la vidéo.

mesurer        : chaque jour, 40 petites chaînes à tour de rôle (2 unités chacune, sans IA). Chaque Short reçoit son rang dans sa chaîne, puis on compare le rang avec et sans chaque trait.
SOCLE          : lu à la main le 29/12/2026 sur 28 chaînes et 898 Shorts, puis 8 vidéos écoutées en entier (gagnantes et ratées des mêmes chaînes).
pour_redacteur : donné à tout ce qui écrit chez nous (par formules.pour_redacteur) et au juge des idées.

Un lien n'est pas une cause : une règle n'est dite « sûre » que si le trait gagne dans la plupart des chaînes ET que l'écart dépasse largement le hasard."""
from __future__ import annotations

import math
import re
import statistics as st
from collections import defaultdict

from ..core import log, read_json, write_json
from . import api, moules
from .api import Budget

PAR_JOUR, MINI, SUR, GARDE = 40, 8, 3.0, 45                 # chaînes par jour, Shorts au moins, écart au hasard exigé, jours gardés
FOOT = {"UCfzFatDLoCXyfPgwN-3LJag": "Bola Kok Gitu?", "UC4eo9Q5Z6e7x69umVbgxVBQ": "Football Comics", "UC16phVCXcrxszELFtukTiRw": "UFYT786", "UCBQYPJex4RAxI1cKvccN26w": "Histoire2foot"}
# chaînes de Shorts ouvertes à la main le 29/12/2026 : le vivier de départ, les sentinelles s'y ajoutent
SHORTS = {
    "pompon": "UCZ2u9KxS6_ly5oEJVLL7O0g UCMt_nIC81EXXozHzTySbvqg UC5tknHd-PFrqipQNrxnByIg UCG1EmTMT-iFAcKo79p2S0jA UCVMgCkEZ4m86zqXdxxI3rEQ UCsrJrNbhAUZEGt2hxv5Ax9g UC4a7muVtwrb6tx7cBy6aHCw UCTqFR7s8wQ_wHsjz6FIl8tw UCr4oRDuKQG5tVoGryb5we0w UCKAYTf8rWkFb3K5wZq83D6g UC68iOZwyTIqWWxwyRXXYGcw UC8p02uDbCnE4KJayOwu5sEg UCAraH5idpl74Qa0uMFMIZSg UCso5BlOB0VRTlfcAZwQhbmQ UCk828kGYVDFUIB6k9bLdsVQ",
    "pancake": "UCZJG6bfHt4r-chuEw-ZzBhw UCl_AkYU6TZlKtI1yxMKVliw UC95UMwwBaJnfEN12AHoKQ1Q UChnjd1yKgHv9LCXi9f3oDvw UCfGlacn0UsjpfVImQ2udZXg UC2gmHgSnxQHHbQROWIJjqHw UC6xq9M-oji4uMbZ44c4inAA UCk-MuAd0p2_AodurTibsXeg UCRebdHSR0v4fLqEz9PkbIAw",
}
_r = lambda p: re.compile(p, re.I)
TRAITS = {
    "parle à « tu »": _r(r"\b(tu|te|toi|ton|ta|tes|you|your|youre)\b|\bt['’]"),
    "amour ou crush": _r(r"crush|amour|amoureu|\baim|\blove|copine|copain|c[âa]lin|girlfriend|boyfriend"),
    "prénom": _r(r"pr[ée]nom|first name|\byour name"),
    "famille": _r(r"\b(maman|m[èe]re|papa|p[èe]re|mamie|papi|grand-?m[èe]re|grand-?p[èe]re|fr[èe]re|s(œ|oe)ur|mom|mum|dad|grandma|grandpa|brother|sister)\b"),
    "geste du corps ou jeu d'enfant": _r(r"\b(race|swing|seesaw|jump|trip|fall|fart|chair|breath|dodge|tag|cour(s|t|ir)|saut|tomb|cri(e|er|es)|laver|mang|bouche|t[êe]te|cheveux|pieds?|mains?)"),
    "géant ou énorme quantité": _r(r"g[ée]ant|giant|million|\d[ ,.]?000|plan[èe]te|\bhuge\b|\benorme"),
    "danger de mort ou monstre": _r(r"\bmort|monst|zomb|\bdie|surviv|statue|dead|kill"),
    "suite (partie 2 et plus)": _r(r"(partie|part|ep\.?|[ée]pisode) ?[2-9]\b|\bfin\b"),
    "leçon de vie": _r(r"discipline|dream|comfort|better|success|never give|obsession|habit|r[ée]ussite|motivation"),
    "question": _r(r"\?"),
    "supporters ou rivalité": _r(r"\bfans?\b|supporter|debate|debat|\bargue|rival"),
    "grand club dans le titre": _r(r"madrid|bar[çc]a|barcelona|\bmu\b|man(chester)? ?(utd|united)|liverpool|arsenal|chelsea|\bpsg\b|juventus"),
    "superstar dans le titre": _r(r"ronaldo|messi|mbapp|neymar|haaland|beckham|zidane|maradona|pel[ée]\b|ronaldinho|vinicius|zlatan|salah|lewandowski|keane"),
    "et si / simulation": _r(r"^(et si|what if|apa jadinya|bisakah|can )|simul"),
}
SOCLE = """CE QUI SÉPARE UNE VIDÉO QUI PERCE D'UNE RATÉE DE LA MÊME CHAÎNE (mesuré le 29/12/2026, 28 chaînes, 898 Shorts) :
- UNE CHOSE CONNUE + UNE SEULE BIZARRERIE. Le même auteur, avec la même qualité d'écriture, fait 7,1 millions avec « faire la course contre un géant » et 3 000 avec un train sorti de la mer, une carte et une plante qui lit les visages. On doit tout comprendre à la première phrase, sans explication.
- La chose connue est vécue par tout le monde : un jeu de cour, tomber en public, sa chaise, son prénom, son crush, sa mère. Une idée abstraite ou une leçon de vie reste en bas.
- Quelqu'un VEUT quelque chose ou CACHE quelque chose dès la phrase 2, avec un prix à payer et une limite de temps. Jamais un résumé de faits avec date, lieu et compétition au début.
- Deux ou trois essais ratés, de plus en plus fous, chacun en une phrase et une image.
- Un détail banal montré au début devient la solution à la fin. La dernière phrase retourne le sens du début, puis on coupe net.
- Pas de « partie 2 » : les suites font moins que la première. On refait le même MOULE avec une nouvelle situation, 3 ou 4 fois, puis on change."""
SOCLE_FOOT = """FOOT, même méthode (4 chaînes de foot animées ou racontées) :
- Ce qui marche : la vie des SUPPORTERS et la rivalité entre très grands clubs (5 vidéos sur 5 au-dessus de leur chaîne, jusqu'à 1,8 million), puis « ce club ou cette star peut-il… ? », puis une superstar qui a peur, qui cache ou qui veut quelque chose.
- Ce qui rate : l'anecdote d'un joueur moins connu, le règlement, le match raconté dans l'ordre. Une belle histoire avec un inconnu fait 3 000 vues ; avec Beckham et Ferguson, 1,3 million."""

SOCLE_NOUS = """NOS PROPRES CHIFFRES (YouTube Studio, 39 Shorts, 29/12/2026) : ce qui décide des vues chez nous, c'est la PREMIÈRE SECONDE.
- Part des gens qui restent au lieu de balayer : corrélation de 0,83 avec les vues. La durée (0,1) et le pourcentage regardé (0,3) ne disent presque rien.
- Moins de 30 % restent : 130 vues. 30 à 40 % : 660. Plus de 40 % : 920. Record : 67 % pour « Neymar Outran His Own Ball », personnage 3D connu, déjà en pleine action.
- Premières phrases qui retiennent (45 à 53 %) : UN personnage et SON impossible, courte, sans contexte : « Every keeper dives to guess. Leo never moved. » / « He never missed a single shot in his entire career. » / « Football's most famous bad haircut was a trick. »
- Premières phrases qui font fuir (15 à 27 %) : le reproche au spectateur (« You want the starting spot, but you skip the quiet work »), la situation à expliquer (« You are leading the final in injury time, and… »), le décor avant le héros (« The entire universe is fading away… »).
- Sorties du 28 et 29/12, relevées le 29 au soir : avec une star (Neymar, Ronaldo, « 11 Messis vs 11 Ronaldos ») 2 109, 1 492, 657 ; sans star (Barbade contre Grenade, un gardien inventé, « Wall vs Story ») 12 à 29. Une star ou un très grand club dans le titre ET la première phrase.
- Première image : le héros en grand, visage visible, déjà en mouvement, avec l'objet étrange. Jamais un écran vide, un texte seul, un plan de tactique ou un fondu."""
SOCLE_LONG = """FILMS LONGS « et si tu… », même méthode (9 chaînes, 215 films, 29/12/2026) :
- Ce qui perce : un PROCHE (mamie, mère, papi) cache quelque chose d'énorme au héros, et le public le sait avant lui : 43 millions, 12 millions, 1,8 million, 1,3 million, chez 6 chaînes différentes. Attention, « entraîné en secret » est maintenant très copié : garder le secret d'un proche, changer le secret.
- Puis : quelqu'un de très fort qui doit passer pour normal (13 millions deux fois, 1,2 million), et une progression qu'on peut compter, avec un objet lourd ou un lieu extrême (13 et 11 millions).
- Ce qui rate chez presque tous : un pouvoir tout seul (invisible, se transformer, tout contrôler, la chance) et une histoire de crush sans secret ni enjeu.
- Le succès n'est jamais dû au seul thème : la même idée fait 1,4 million puis 100 000 à la dixième version."""


def _fichier():
    return api.DOSSIER / "percer.json"


def _chaines() -> dict[str, str]:
    """Chaînes de foot fixes, puis les sentinelles pas trop grosses."""
    s = read_json(api.DOSSIER / "sentinelles.json", {}).get("chaines", {})
    return {c: "mirabilium" for c in FOOT} | {c: eq for eq, L in SHORTS.items() for c in L.split()} | {c: x.get("eq", "") for c, x in s.items() if x.get("ab", 0) < 700_000}


def _rangs(V: list[dict]) -> list[tuple[str, float]]:
    """Rang de 0 à 1 de chaque Short dans sa chaîne ; les ex æquo ont le même."""
    L = [v["vues"] for v in V]
    return [(v["titre"], (sum(x < v["vues"] for x in L) + .5 * L.count(v["vues"])) / len(L)) for v in V]


def mesurer(b: Budget) -> int:
    d, jour = read_json(_fichier(), {}), api.maintenant().date().isoformat()
    C, n = d.setdefault("chaines", {}), 0
    connues = _chaines()
    for c in sorted(connues, key=lambda c: C.get(c, {}).get("jour", ""))[:PAR_JOUR]:
        try:
            ids = [i["contentDetails"]["videoId"] for i in b.get("playlistItems", part="contentDetails", playlistId="UU" + c[2:], maxResults=50)]
        except RuntimeError as e:
            if "404" in str(e):
                continue
            log.warning("percer : %s", e)
            break
        V = [v for v in api.videos(b, ids, abonnes=False) if 0 < v["duree"] <= 180 and v["heures"] >= 72]      # une vidéo trop jeune n'a pas fini sa course
        fiche = {"eq": connues[c], "jour": jour, "n": len(V), "t": {}, "m": moules.reperer(V) if len(V) >= MINI else {}}
        if len(V) >= MINI:
            R, med = _rangs(V), max(st.median(v["vues"] for v in V), 1)
            for k, r in TRAITS.items():
                a, s = [p for t, p in R if r.search(t)], [p for t, p in R if not r.search(t)]
                if len(a) >= 2 and len(s) >= 2:
                    fiche["t"][k] = [round(st.mean(a) - st.mean(s), 3), len(a), len(s)]
            g = max(V, key=lambda v: v["vues"])
            fiche |= {"mediane": round(med), "part": round(g["vues"] / max(sum(v["vues"] for v in V), 1), 2), "x5": sum(v["vues"] >= 5 * med for v in V), "x20": sum(v["vues"] >= 20 * med for v in V)}
        C[c] = fiche
        n += 1
    lim = (api.maintenant() - api.dt.timedelta(days=GARDE)).date().isoformat()
    d["chaines"] = {c: x for c, x in C.items() if x["jour"] >= lim}
    write_json(_fichier(), d)
    return n


def bilan(eq: str | None = None) -> dict:
    """Écart de rang par trait, toutes chaînes réunies. z = combien de fois l'écart dépasse ce que donne le hasard."""
    C = [x for x in read_json(_fichier(), {}).get("chaines", {}).values() if x.get("mediane") and (eq is None or x["eq"] == eq)]
    par, out = defaultdict(list), []
    for x in C:
        for k, (e, a, s) in x["t"].items():
            par[k].append((e, a * s / (a + s), a))
    for k, L in par.items():
        w = sum(p for _, p, _ in L)
        e = sum(v * p for v, p, _ in L) / w
        z, pour = e * math.sqrt(12 * w), sum((v > 0) == (e > 0) for v, _, _ in L)
        out.append({"trait": k, "ecart": round(100 * e), "z": round(z, 1), "chaines": len(L), "accord": pour, "videos": sum(a for _, _, a in L), "sur": abs(z) >= SUR and len(L) >= 4 and pour >= .7 * len(L)})
    N = sum(x["n"] for x in C)
    return {"chaines": len(C), "videos": N, "x5": sum(x["x5"] for x in C), "x20": sum(x["x20"] for x in C), "part": round(st.median(x["part"] for x in C), 2) if C else None, "traits": sorted(out, key=lambda t: -abs(t["z"]))}


def lignes(r: dict, surs: bool = False) -> list[str]:
    return [f"{t['trait']} : {t['ecart']:+d} places sur 100 dans sa chaîne ({t['accord']} chaînes sur {t['chaines']}, {t['videos']} vidéos){' [sûr]' if t['sur'] else ' [piste]'}" for t in r["traits"] if t["sur"] or (not surs and abs(t["z"]) >= 2)]


def pour_redacteur(eq: str) -> str:
    foot = eq.startswith("mirabilium")
    L = lignes(bilan("mirabilium" if foot else None), surs=True)
    return "\n".join([SOCLE, *([SOCLE_LONG] if not eq.endswith("_shorts") and not foot else []), *([SOCLE_FOOT] if foot else []), *([SOCLE_NOUS] if foot or eq.endswith("_shorts") else []), *(["Remesuré depuis (lien, pas forcément cause) :", *["- " + x for x in L]] if L else []), *([m] if (m := moules.pour_redacteur()) else []), "Garde la construction, jamais l'histoire, la phrase ou l'image d'une autre chaîne."])


def en_clair() -> list[str]:
    r = bilan()
    if not r["chaines"]:
        return ["Première mesure au prochain passage."]
    return [f"{r['videos']} Shorts de {r['chaines']} chaînes, comparés seulement à leur propre chaîne. {r['x5']} ont fait 5 fois la médiane, {r['x20']} ont fait 20 fois. La meilleure vidéo d'une chaîne fait à elle seule {round(100 * r['part'])} % de ses vues : il faut plusieurs essais très différents.", *["- " + x for x in lignes(r)]]
