"""Config, état persistant (fichiers JSON versionnés dans data/), logs, budget."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
import re
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RUNS = DATA / "runs"
WORK = ROOT / "work"          # fichiers temporaires (non versionnés)
for p in (DATA, RUNS, WORK):
    p.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("usine")

CFG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
# TikTok Creator Rewards (≥ 10 000 abonnés, ≥ 100 000 vues / 30 j) ne paie que les vidéos d'au moins 1 minute :
# une fois le compte éligible, `plateformes.tiktok.remuneration: true` fait passer les versions TikTok au-delà de 60 s.
_tt = (CFG.get("plateformes") or {}).get("tiktok") or {}
if _tt.get("remuneration") and _tt.get("duree_remuneration_s"):
    _tt["duree_cible_s"] = _tt["duree_remuneration_s"]
THEMES = yaml.safe_load((ROOT / "themes.yaml").read_text(encoding="utf-8"))


def secret(name: str) -> str | None:
    v = os.environ.get(name, "").strip()
    return v or None


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60]


def fingerprint(text: str) -> str:
    return hashlib.sha1(slug(text).encode()).hexdigest()[:12]


# ---------------- JSON helpers ----------------
def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


# ---------------- Runs ----------------
class Run:
    """Une exécution = un mot-clé = 3 vidéos. Sauvegardée à chaque étape (reprise après interruption)."""

    def __init__(self, data: dict):
        self.d = data

    @classmethod
    def new(cls, keyword: str, test: bool) -> "Run":
        rid = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + slug(keyword)
        r = cls({"id": rid, "keyword": keyword, "test": test, "created": now(),
                 "status": "running", "step": "start", "videos": {}, "errors": [], "llm_calls": 0,
                 "gh_run_id": os.environ.get("GITHUB_RUN_ID")})
        r.save()
        return r

    @classmethod
    def load(cls, rid: str) -> "Run":
        return cls(read_json(RUNS / f"{rid}.json", {}))

    @property
    def id(self):
        return self.d["id"]

    @property
    def dir(self) -> Path:
        p = WORK / self.id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def step(self, name: str):
        self.d["step"] = name
        self.save()
        log.info("[%s] étape: %s", self.id, name)
        check_stop()

    def error(self, msg: str):
        self.d["errors"].append({"t": now(), "msg": msg[:500]})
        log.error("[%s] %s", self.id, msg)
        self.save()

    def save(self):
        write_json(RUNS / f"{self.id}.json", self.d)


def all_runs() -> list[dict]:
    return sorted((read_json(p, {}) for p in RUNS.glob("*.json")), key=lambda r: r.get("created", ""))


def postee(r: dict) -> bool:
    """La vidéo est-elle en ligne (ou programmée) quelque part ? Un sujet refusé ou un TEST peut, lui, être repris."""
    return any(v.get("post_url") or v.get("post_id") for v in (r.get("videos") or {}).values())


def videos_postees() -> list[dict]:
    """Toutes les vidéos postées : date, format, titre, concept, plateformes. Sert aux anti-doublons et à CLAUDE.md."""
    out = []
    for cle, x in read_json(DATA / "postes.json", {}).items():          # vidéos déposées dans a_publier/ (commande POSTER)
        nom, plat = cle.rsplit(":", 1)
        if x.get("ok"):
            s = read_json(ROOT / "a_publier" / nom / "script.json", {})
            dej = next((o for o in out if o["id"] == nom), None)
            if dej:
                dej["ou"].append(plat)
            else:
                out.append({"id": nom, "date": "2026-12-20", "format": s.get("format", ""), "titre": s.get("titre") or nom,
                            "concept": " ".join(p.get("texte", "") for p in (s.get("plans") or [])[:3]), "ou": [plat]})
    for r in all_runs():
        if postee(r) and r.get("concept", {}).get("titre"):
            out.append({"id": r["id"], "date": r.get("created", "")[:10], "format": r.get("keyword", ""), "titre": r["concept"]["titre"],
                        "concept": r["concept"].get("histoire", ""), "ou": [p for p, v in r["videos"].items() if v.get("post_url") or v.get("post_id")]})
    return out


def used_topics() -> set[str]:
    return {r["concept"]["fingerprint"] for r in all_runs() if (postee(r) or r.get("status") == "stock") and r.get("concept", {}).get("fingerprint")}


def recent_titles(n=120) -> list[str]:
    """Sujets déjà POSTÉS (titre + idée), donnés au rédacteur pour ne jamais refaire la même vidéo."""
    prets = [f"{r['concept']['titre']} — {str(r['concept'].get('histoire') or '')[:110]}" for r in all_runs() if r.get("status") == "stock" and r.get("concept")]
    return ([f"{v['titre']} — {v['concept'][:110]}" for v in videos_postees()] + prets)[-n:]                 # + scripts en réserve


# ---------------- STOP ----------------
STOP_FILE = DATA / "STOP"


class Stopped(Exception):
    pass


def check_stop():
    if STOP_FILE.exists():
        raise Stopped("Arrêt demandé (STOP).")


# ---------------- Budget ----------------
BUDGET_FILE = DATA / "budget.json"


def budget_state() -> dict:
    b = read_json(BUDGET_FILE, {"mois": {}, "appels": {}})
    return b


def spend(service: str, eur: float = 0.0, calls: int = 1):
    b = budget_state()
    m = dt.date.today().strftime("%Y-%m")
    mb = b["mois"].setdefault(m, {"eur": 0.0, "par_service": {}})
    mb["eur"] = round(mb["eur"] + eur, 4)
    s = mb["par_service"].setdefault(service, {"eur": 0.0, "appels": 0})
    s["eur"] = round(s["eur"] + eur, 4)
    s["appels"] += calls
    write_json(BUDGET_FILE, b)


def can_spend(eur: float, video_spent: float = 0.0) -> bool:
    m = dt.date.today().strftime("%Y-%m")
    spent = budget_state()["mois"].get(m, {}).get("eur", 0.0)
    return (spent + eur <= CFG["budget"]["max_eur_par_mois"]
            and video_spent + eur <= CFG["budget"]["max_eur_par_video"])
