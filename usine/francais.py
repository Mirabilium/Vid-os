"""TikTok en français (28/12/2026). Relevé TikTok Studio du 28/12 : 86 % des spectateurs en France, 93 % avec la Belgique et la Suisse,
pour des vidéos en anglais regardées 1,8 à 2,7 s et arrêtées entre 63 et 84 vues. YouTube et Instagram restent en anglais.

- Épisodes écrits à la main : texte français écrit à la main, scripts_series/fr/textes.json.
- Scripts de l'IA : adaptés par un modèle léger, un plan pour un plan, puis contrôlés. Un doute = la version anglaise, jamais un créneau perdu.
Réglage : foot.declinaisons.tiktok.langue (« fr » ; « en » pour revenir)."""
from __future__ import annotations

import json
import re
from contextlib import contextmanager

from .core import ROOT, log, read_json

TEXTES = ROOT / "scripts_series" / "fr" / "textes.json"
VOIX_EDGE = "fr-FR-RemyMultilingualNeural"
SIGLES = {"True Story": "Histoire vraie", "What do you do?": "Tu fais quoi ?", "One Choice": "Un seul choix", "Big Dave": "Big Dave",
          "Tactics Room": "Salle tactique", "Moment Breakdown": "Le moment", "Film Room": "Salle vidéo", "The Debate": "Le débat"}
TAGS = ["#foot"]
DECOR = {"titre", "label", "texte", "petit", "legende", "haut", "coin", "grand"}


@contextmanager
def parler():
    """Voix, reconnaissance des mots et règle de langue de l'IA passent au français, puis reviennent à l'anglais quoi qu'il arrive."""
    from . import lang, voice
    a, b = lang.LANG, voice.LANG
    lang.LANG = voice.LANG = "fr"
    try:
        yield
    finally:
        lang.LANG, voice.LANG = a, b


def _serre(t: str) -> str:
    """« quoi ? » → « quoi? » : sinon la ponctuation devient un mot à part et décale les sous-titres."""
    return re.sub(r"\s+([?!:;%»])", r"\1", re.sub(r"«\s+", "«", " ".join(str(t).split())))


def _appliquer(script: dict, f: dict) -> dict:
    s = json.loads(json.dumps(script))
    for i, (p, t) in enumerate(zip(s["plans"], f["textes"])):
        p["texte"] = _serre(t)
        if p.get("lignes"):
            p["lignes"] = (f.get("lignes") or {}).get(str(i)) or [p["texte"]]
        for c, (haut, grand, coin) in zip(p.get("cartes") or [], (f.get("cartes") or {}).get(str(i)) or []):
            c.update(haut=haut, grand=grand, coin=coin)
        for x in (p.get("etiquettes") or []) + (p.get("zones") or []):
            for k in ("texte", "label"):
                if x.get(k) in (f.get("mots") or {}):
                    x[k] = f["mots"][x[k]]
    s["narration"] = " ".join(p["texte"] for p in s["plans"])
    s["accroche"] = {**(s.get("accroche") or {}), "petit": f["petit"], "grand": f["grand"], "rester": f.get("rester") or ""}
    s["variantes"] = {}
    s["titre"], s["question"], s["langue"] = f["titre"], f["question"], "fr"
    s["sigle"] = SIGLES.get(s.get("sigle") or "", s.get("sigle") or "")
    s["tiktok"] = {"titre": f["titre"], "description": f"{f['titre']}\n{f['question']}", "hashtags": ((s.get("tiktok") or {}).get("hashtags") or [])[:2] + TAGS[:1]}
    return s


def _textes_a_ecran(script: dict) -> list[str]:
    """Tout ce qui s'affiche dans les plans et devrait être en français."""
    out = []

    def voir(x, cle=""):
        if isinstance(x, dict):
            for k, v in x.items():
                voir(v, k)
        elif isinstance(x, list):
            for v in x:
                voir(v, cle)
        elif isinstance(x, str) and cle in DECOR and re.search(r"[A-Za-z]{2}", x) and x not in out:
            out.append(x)
    for p in script["plans"]:
        voir({k: v for k, v in p.items() if k not in ("texte", "decor", "type", "lignes", "items", "nom")})
    return out


def _traduire(script: dict, run) -> dict | None:
    """Script écrit par l'IA : adaptation française, un plan pour un plan."""
    from .llm import ask
    T, L, E = [p["texte"] for p in script["plans"]], [p.get("lignes") or p.get("items") for p in script["plans"]], _textes_a_ecran(script)
    with parler():
        d = ask(f"""Tu adaptes une vidéo courte de foot pour des spectateurs français de TikTok. Français PARLÉ, naturel, tutoiement, phrases courtes, comme un pote qui raconte. Pas de mot à mot.
Garde exactement les mêmes faits, noms, chiffres et la même chute. N'ajoute aucune information. Aucun anglais, sauf les noms propres. Pas plus long que l'original.
PLANS (rends exactement {len(T)} phrases, dans le même ordre) : {json.dumps(T, ensure_ascii=False)}
TEXTES PLEIN ÉCRAN, par plan (null = rien ; garde les étoiles *mot*) : {json.dumps(L, ensure_ascii=False)}
PETITS TEXTES À L'IMAGE : {json.dumps(E, ensure_ascii=False)}
ACCROCHE ACTUELLE : {json.dumps(script.get('accroche'), ensure_ascii=False)} ; QUESTION : {script.get('question') or ''}
JSON : {{"textes":["…"],"lignes":[null],"mots":{{"texte anglais":"texte français"}},"petit":"4 mots au plus","grand":"4 mots au plus, compréhensible seul, ne donne pas la fin","rester":"4 mots au plus : la raison de regarder jusqu'au bout, sans raconter la fin","titre":"60 signes au plus","question":"une question courte"}}""",
                run=run, temperature=0.4, use_cache=False, leger=True)
    t = [str(x).strip() for x in d.get("textes") or []]
    if len(t) != len(T) or not all(t):
        raise ValueError(f"{len(t)} phrases pour {len(T)} plans")
    a, b = len(" ".join(T).split()), len(" ".join(t).split())
    if b > a * 1.35 + 6 or sum(bool(re.search(r"\b(the|and|you|with|his|they|was|goal|ball)\b", x, re.I)) for x in t) > 1:
        raise ValueError("adaptation trop longue ou restée en anglais")
    chiffres = lambda L_: sorted(set(re.findall(r"\d+", " ".join(L_))))  # noqa: E731
    if set(chiffres(t)) - set(chiffres(T)) and len(set(chiffres(t)) - set(chiffres(T))) > 3:
        raise ValueError("chiffres nouveaux dans l'adaptation")
    lignes = {str(i): [str(z) for z in x] for i, x in enumerate(d.get("lignes") or []) if isinstance(x, list) and x}
    f = {"textes": t, "lignes": lignes, "mots": {str(k): str(v) for k, v in (d.get("mots") or {}).items()}, "petit": str(d.get("petit") or "")[:26],
         "grand": str(d.get("grand") or "")[:24], "rester": str(d.get("rester") or "")[:32], "titre": str(d.get("titre") or "")[:90], "question": str(d.get("question") or "")[:80]}
    if not (f["grand"] and f["titre"]):
        raise ValueError("accroche ou titre manquant")
    s = _appliquer(script, f)
    for i, p in enumerate(s["plans"]):
        if p.get("items") and str(i) in lignes:
            p["items"] = lignes[str(i)]
        remplacer(p, f["mots"])
    return s


def remplacer(x, mots: dict) -> None:
    for k, v in (x.items() if isinstance(x, dict) else enumerate(x)):
        if isinstance(v, (dict, list)):
            remplacer(v, mots)
        elif isinstance(v, str) and k in DECOR and k != "texte" and v in mots:
            x[k] = mots[v]


def version(run, script: dict) -> dict | None:
    """Le script en français, ou None (la version anglaise est alors gardée)."""
    f = read_json(TEXTES, {}).get(run.d.get("episode") or "")
    if f and len(f["textes"]) == len(script["plans"]):
        return _appliquer(script, f)
    try:
        return _traduire(script, run)
    except Exception as e:
        log.warning("TikTok en français impossible, anglais gardé : %s", e)
        return None


def voix(run, script: dict, consigne: str, debit: str) -> dict:
    from .core import fingerprint
    from .voice import narrate
    with parler():
        v = narrate(script["narration"], VOIX_EDGE, debit, run.dir, f"fr-{fingerprint(script['narration'])}", consigne=consigne)
    if v.get("moteur") == "aucun" or v.get("offline"):
        raise RuntimeError("aucune voix française")
    return v


def legende(texte: str, serie: str, fiction: bool) -> str:
    return "\n".join([texte.strip()] + ([f"D'autres « {SIGLES.get(serie, serie)} » sur la page."] if serie else []) + (["Histoire inventée."] if fiction else []))
