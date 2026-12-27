"""Vers la monétisation : raison de s'abonner (légende + 1er commentaire), et suivi des seuils dans le bilan.

Demande du propriétaire (22/12/2026) : inviter à s'abonner, liker et voir les vidéos longues PARTOUT (vidéos, légendes, posts, images).
Rien d'artificiel : pas de faux abonnés, pas d'échanges, rien promis contre un like. La phrase change d'un post à l'autre. Seuils relevés le 22/12/2026 : à revérifier s'ils changent."""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

from .core import ROOT, all_runs, log

YT_LONGUES = "@mirabilium-k4t"
SUIVRE = {
    "youtube": ["Like, subscribe, and watch our full films on the channel.", "Enjoyed it? Leave a like, subscribe, and try one of our long films next.", "Subscribe and like for more, then watch the full films on our channel.",
                "A like helps a lot. Subscribe, and see the full stories in our long videos.", "Like this one, subscribe for the next one, and catch our long films on the channel."],
    "post_youtube": ["Vote, like, and subscribe for the next one. Our full films are on the channel.", "Subscribe for a new one every day, and leave a like. Full films on the channel.",
                     "Like it, subscribe, and tell us why below. Then try one of our full films."],
    "tiktok": [f"Like, follow, and watch the full films on YouTube: {YT_LONGUES}", f"Follow and like for more. Full films on YouTube: {YT_LONGUES}", f"Liked it? Follow us. The long films are on YouTube: {YT_LONGUES}"],
    "instagram": [f"Like, follow, and watch the full films on YouTube: {YT_LONGUES}", f"Leave a like, follow for the next one, and see our full films on YouTube: {YT_LONGUES}",
                  f"Follow us and drop a like. The long films are on YouTube: {YT_LONGUES}", f"Like it? Follow along. Full films on YouTube: {YT_LONGUES}"],
}

# (nom affiché, plateforme, abonnés, autre condition)
SEUILS = [("Dons des fans YouTube", "youtube", 500, "et 3 000 h de vues longues en 12 mois, ou 3 M de vues Shorts en 90 jours"),
          ("Cadeaux Instagram", "instagram", 500, ""),
          ("Pubs YouTube", "youtube", 1000, "et 4 000 h de vues longues en 12 mois, ou 10 M de vues Shorts en 90 jours"),
          ("Primes TikTok", "tiktok", 10000, "et 100 000 vues en 30 jours ; seules les vidéos de plus d'1 min paient")]


def _choix(liste: list[str], cle: str) -> str:
    return liste[int(hashlib.sha1(cle.encode()).hexdigest(), 16) % len(liste)]


def suivre(plateforme: str, cle: str) -> str:
    return _choix(SUIVRE[plateforme], cle)


def avec_appel(texte: str, plateforme: str, cle: str) -> str:
    """Ajoute l'appel à un post, avant ses hashtags. Jamais deux fois."""
    if re.search(r"\b(subscribe|follow (us|for|along)|like, follow)\b", texte, re.I) and YT_LONGUES in texte or "subscribe" in texte.lower():
        return texte
    m = re.search(r"\n+(#\w+[\s#\w]*)$", texte)
    corps, tags = (texte[:m.start()], "\n\n" + m.group(1).strip()) if m else (texte, "")
    corps = corps.replace(f"Full video on YouTube: {YT_LONGUES}", "").strip()        # déjà dit par l'appel
    return corps + "\n\n" + suivre("post_youtube" if plateforme == "youtube" else plateforme, cle) + tags


def sans_appel(texte: str) -> str:
    """Le texte sans l'appel (anti-doublons, relecture par le juge)."""
    for x in sum(SUIVRE.values(), []):
        texte = texte.replace(x, "")
    return texte.strip()


BADGE_S, Y_BADGE = 2.0, 1165      # au-dessus du panneau de sous-titres, dans la zone sûre d'Instagram


def badge(video: str, plateforme: str, duree: float) -> str:
    """Bandeau animé de 2 s aux deux tiers de la vidéo, jamais sur la fin : un bandeau final annonce « c'est fini » et fait partir avant la boucle."""
    src, yt = Path(video), plateforme == "youtube"
    out = src.with_name(f"{src.stem}.{'yt' if yt else 'follow'}.mp4")
    if out.exists():
        return str(out)
    t0, f = max(2.0, duree * 0.62), (ROOT / "assets" / "fonts").as_posix()
    y = f"{Y_BADGE}+max(0\\,1-(t-{t0:.2f})/0.25)*60"
    a = f"enable='between(t,{t0:.2f},{t0 + BADGE_S:.2f})'"
    txt = lambda t, police, taille, coul, x, dy: f"drawtext=fontfile={f}/{police}:text='{t}':fontsize={taille}:fontcolor={coul}:x={x}:y={y}+{dy}:{a}"   # noqa: E731
    vf = ",".join([f"drawbox=x=90:y={Y_BADGE}:w=900:h=150:color=0x07090f@0.88:t=fill:{a}", f"drawbox=x=90:y={Y_BADGE}:w=12:h=150:color=0xff2b40:t=fill:{a}",
                   txt("LIKE + SUBSCRIBE" if yt else "LIKE + FOLLOW", "Anton-Regular.ttf", 66, "white", "(w-text_w)/2", 14),
                   txt("Full films on our channel" if yt else f"Full films on YouTube  {YT_LONGUES}", "Inter_600SemiBold.ttf", 32, "0xffd21f", "(w-text_w)/2", 98)])
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "copy", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
    if r.returncode or not out.exists():
        log.warning("bandeau de fin impossible : %s", r.stderr[-300:])
        out.unlink(missing_ok=True)
        return video
    return str(out)


def derniere_longue() -> str | None:
    """Titre de la dernière vidéo longue en ligne : les Shorts y envoient (seules les longues comptent en heures de visionnage)."""
    for r in reversed(all_runs()):
        v = (r.get("videos") or {}).get("youtube_long") or {}
        if v.get("post_url") and (v.get("meta") or {}).get("titre"):
            return v["meta"]["titre"]
    return None


def commentaire(cle: str, sport: str, question: str = "") -> str:
    """1er commentaire d'un Short : une question, et la vidéo longue quand elle existe (foot seulement)."""
    q = question or _choix(["Agree or not? Tell us why.", "What would you have done?", "Who does this better than anyone?", "Which one should we explain next?"], cle + "q")
    t = derniere_longue() if sport == "foot" else None
    return q + (f"\n\nFull film on our channel: “{t}”" if t else "")


def jauges(abonnes: dict) -> list[str]:
    out = ["🎯 Vers la monétisation"]
    for nom, p, but, plus in SEUILS:
        n = abonnes.get(p)
        out.append(f"   • {nom} : {'n/d' if n is None else n} / {but} abonnés" + (" ✅" if n is not None and n >= but else "") + (f" ({plus})" if plus else ""))
    return out
