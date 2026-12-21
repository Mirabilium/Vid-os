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


MENU = [["TACTIQUE", "MOMENT", "MOTIVATION"], ["REMISE", "FICTION", "DELIRE"],
        ["BASKET", "BDEBAT", "BWHATIF"], ["BMOTIVATION", "BREMISE"], ["ANALYSE", "AUTO", "STATUS"]]


def send_menu(text: str):
    """Clavier permanent en bas de Telegram : un bouton = une vidéo lancée (sujet choisi par le système)."""
    import json
    kb = {"keyboard": [[{"text": b} for b in row] for row in MENU], "resize_keyboard": True, "is_persistent": True,
          "input_field_placeholder": "TACTIQUE ton sujet… / IDEE ton idée…"}
    _api("sendMessage", text=text[:4000], reply_markup=json.dumps(kb), disable_web_page_preview="true")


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
    manual = []
    for plat, v in d.get("videos", {}).items():
        q = v.get("qa", {})
        st = v.get("statut")
        if v.get("post_url"):
            status = v["post_url"]
        elif st == "programmée":
            status = f"programmée ({v.get('programmee_pour', '?')})"
        elif st == "en cours":
            status = "envoyée, en traitement (le lien arrivera ici)"
        elif st == "retenue TikTok":
            status = "pas envoyée (démarrage du compte)" + (", prête à poster dans l'appli ci-dessous" if v.get("kit_appli") else "")
            if v.get("kit_appli"):
                manual.append((plat, v))
        elif st == "kit manuel":
            status = "compte non connecté → kit à poster ci-dessous"
            manual.append((plat, v))
        else:
            status = v.get("publish_error") or q.get("decision")
        lines.append(f"• {plat} : {q.get('score', '?')}/100 → {status}")
        if q.get("eliminatoire"):
            lines.append(f"   bloquant : {', '.join(q['eliminatoire'])}")
    if d.get("errors"):
        lines.append(f"Erreur : {d['errors'][-1]['msg']}")
    if d.get("test") and d["status"] == "done" and d.get("videos"):
        ok = any(v.get("decision") == "publier" for v in d["videos"].values())
        lines.append("👉 Elles te plaisent ? Envoie PUBLIER pour les poster partout"
                     + ("" if ok else " (refusées par la QA : PUBLIER FORCE pour poster quand même)") + ".")
    send("\n".join(lines))
    if d.get("test"):
        sent = set()
        for plat, v in d.get("videos", {}).items():
            if v["path"] in sent:                      # conversation : une même vidéo pour les 3 plateformes
                continue
            sent.add(v["path"])
            send_video(v["path"], f"TEST {plat} — {v.get('qa', {}).get('score', '?')}/100")
    for plat, v in manual:
        kit(plat, v)


def kit(plat: str, v: dict):
    """Prêt à poster à la main : la vidéo, puis le texte seul dans un message (appui long = copier)."""
    m = v.get("meta", {})
    tiktok = plat == "tiktok"
    send_video(v["path"], f"À poster sur {plat}" + (". Avant de publier, active l'étiquette « contenu généré par IA »." if tiktok else ""))
    titre = "" if tiktok else f"{m.get('titre', '')}\n\n"
    send(f"{titre}{m.get('description', '')}\n\n{' '.join(m.get('hashtags') or [])}")
