"""Récupère les stats des vidéos publiées et en tire des leçons (jamais sur une seule vidéo)."""
from __future__ import annotations

import re
from collections import defaultdict

import requests

from .core import RUNS, all_runs, log, now, read_json, secret, write_json, DATA

LEARN = DATA / "learnings.json"
MIN_VIDEOS = 3


def _yt_id(url: str):
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def youtube_stats(url):
    key, vid = secret("YOUTUBE_API_KEY"), _yt_id(url)
    if not key or not vid:
        return None
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=20,
                     params={"part": "statistics", "id": vid, "key": key}).json()
    it = (r.get("items") or [{}])[0].get("statistics", {})
    return {"vues": int(it.get("viewCount", 0)), "likes": int(it.get("likeCount", 0)),
            "commentaires": int(it.get("commentCount", 0))}


def instagram_stats(media_url, media_id=None):
    token = secret("IG_ACCESS_TOKEN")
    if not token or not media_id:
        return None
    r = requests.get(f"https://graph.instagram.com/v23.0/{media_id}/insights", timeout=20, params={
        "metric": "views,reach,saved,shares,comments,likes,total_interactions,ig_reels_avg_watch_time",
        "access_token": token}).json()
    out = {}
    for m in r.get("data", []):
        out[m["name"]] = m["values"][0]["value"] if m.get("values") else m.get("total_value", {}).get("value")
    return out or None


def zernio_stats(post_url):
    """Statistiques TikTok via Zernio (endpoint analytics ; format à confirmer au 1er usage)."""
    k = secret("ZERNIO_API_KEY")
    if not k:
        return None
    try:
        r = requests.get("https://zernio.com/api/v1/analytics", headers={"Authorization": f"Bearer {k}"},
                         params={"platformPostUrl": post_url}, timeout=20)
        return r.json() if r.status_code == 200 else None
    except requests.RequestException:
        return None


def refresh():
    n = 0
    for p in RUNS.glob("*.json"):
        run = read_json(p, {})
        changed = False
        for plat, v in run.get("videos", {}).items():
            url = v.get("post_url")
            if not url:
                continue
            try:
                s = {"youtube": lambda: youtube_stats(url),
                     "instagram": lambda: instagram_stats(url, v.get("ig_media_id")),
                     "tiktok": lambda: zernio_stats(url)}[plat]()
            except Exception as e:
                log.warning("stats %s: %s", plat, e)
                s = None
            if s:
                v["stats"] = s
                v["stats_t"] = now()
                changed = True
                n += 1
        if changed:
            write_json(p, run)
    learn()
    return n


def _views(v):
    s = v.get("stats") or {}
    return s.get("vues") or s.get("views") or s.get("plays") or 0


def learn() -> dict:
    """Moyennes par thème / animation / durée, par plateforme. Qualité et performance séparées."""
    agg = defaultdict(lambda: defaultdict(list))
    for r in all_runs():
        for plat, v in r.get("videos", {}).items():
            if not v.get("post_url") or not v.get("stats"):
                continue
            vu = _views(v)
            agg[plat]["theme:" + r["keyword"]].append(vu)
            agg[plat]["anim:" + v.get("sim", "?")].append(vu)
            agg[plat]["duree:" + str(int(v.get("duration", 0) // 15 * 15)) + "s"].append(vu)
            agg[plat]["_hooks"].append((vu, v.get("accroche", ""), v.get("qa", {}).get("score")))
    out = {}
    for plat, d in agg.items():
        hooks = sorted(d.pop("_hooks"), reverse=True)
        out[plat] = {
            "meilleurs": {k: round(sum(x) / len(x)) for k, x in d.items() if len(x) >= MIN_VIDEOS},
            "accroches_top": [h[1] for h in hooks[:5]] if len(hooks) >= MIN_VIDEOS else [],
            "nb_videos": len(hooks),
        }
    write_json(LEARN, out)
    return out


def learnings() -> dict:
    return read_json(LEARN, {})


def best_theme(candidates: list[str]) -> str:
    """Pour AUTO : 70 % exploitation du meilleur thème mesuré, 30 % exploration."""
    import random
    L = learnings()
    scores = defaultdict(list)
    for plat in L.values():
        for k, v in plat.get("meilleurs", {}).items():
            if k.startswith("theme:") and k[6:] in candidates:
                scores[k[6:]].append(v)
    if scores and random.random() < 0.7:
        return max(scores, key=lambda t: sum(scores[t]) / len(scores[t]))
    return random.choice(candidates)
