"""Messages Telegram (rapports, alertes, vidéos de TEST)."""
from __future__ import annotations

from pathlib import Path

import requests

from .core import log, secret


def _api(method, **kw):
    tok, chat = secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        return None
    try:
        files = kw.pop("files", None)
        r = requests.post(f"https://api.telegram.org/bot{tok}/{method}", data={"chat_id": chat, **kw},
                          files=files, timeout=120)
        return r.json()
    except requests.RequestException as e:
        log.warning("Telegram: %s", e)
        return None


def send(text: str):
    log.info("[telegram] %s", text.replace("\n", " | ")[:200])
    _api("sendMessage", text=text[:4000], disable_web_page_preview="true")


def send_video(path: str, caption: str):
    p = Path(path)
    if not p.exists() or p.stat().st_size > 49 * 1024 * 1024:
        return
    with open(p, "rb") as f:
        _api("sendVideo", caption=caption[:1000], supports_streaming="true", files={"video": f})


def send_photo(path: str, caption: str = ""):
    p = Path(path)
    if p.exists() and p.stat().st_size < 9 * 1024 * 1024:
        with open(p, "rb") as f:
            _api("sendPhoto", caption=caption[:1000], files={"photo": f})


def send_document(path: str, caption: str = ""):
    p = Path(path)
    if p.exists() and p.stat().st_size < 49 * 1024 * 1024:
        with open(p, "rb") as f:
            _api("sendDocument", caption=caption[:1000], files={"document": f})


def report(run):
    d = run.d
    icon = {"done": "✅", "failed": "❌", "stopped": "⏹"}.get(d["status"], "•")
    lines = [f"{icon} {d['keyword']} — {d['status']} ({d['id']})"]
    if d.get("concept"):
        lines.append(f"Sujet : {d['concept']['titre']}")
    im = d.get("images")
    if im:
        lines.append(f"🖼 Images : {im.get('retenues', im.get('obtenues', '?'))}/{im.get('demandees', '?')} gardées"
                     f" — contrôle IA : {im.get('controle', '?')}")
        for r in im.get("rejetees", [])[:4]:
            lines.append(f"   rejetée {r}")
        if im.get("probleme"):
            lines.append(f"   ⚠️ {im['probleme']}")
    for plat, v in d.get("videos", {}).items():
        q = v.get("qa", {})
        status = v.get("post_url") or v.get("publish_error") or q.get("decision")
        lines.append(f"• {plat} : {q.get('score', '?')}/100 → {status}")
        if q.get("eliminatoire"):
            lines.append(f"   bloquant : {', '.join(q['eliminatoire'])}")
    if d.get("errors"):
        lines.append(f"Erreur : {d['errors'][-1]['msg']}")
    send("\n".join(lines))
    if d.get("test"):
        for plat, v in d.get("videos", {}).items():
            send_video(v["path"], f"TEST {plat} — {v.get('qa', {}).get('score', '?')}/100")
