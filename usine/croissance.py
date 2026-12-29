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
    "tiktok": ["Follow for the next one.", "New one every day on this page."],
    "instagram": [f"The full films are on YouTube: {YT_LONGUES}", f"We make long football films too. YouTube: {YT_LONGUES}"],
}

# Séries : on suit pour la suite. Instagram renvoie vers les deux autres comptes (28/12/2026 : c'est là que le public existe déjà).
SERIE = {
    "youtube": ["“{serie}” is a series. Subscribe so you don't miss the next one, and leave a like.", "More “{serie}” on the channel. Like, subscribe, and pick your favourite."],
    "tiktok": ["“{serie}” is a series. Follow for the next one, and leave a like.", "More “{serie}” on our page. Like and follow for the next one."],
    "instagram": [f"More “{{serie}}” on YouTube {YT_LONGUES} and TikTok @mirabiliumoff.",
                  f"“{{serie}}” is a series. Every episode is on YouTube: {YT_LONGUES}."],
}

# (nom affiché, plateforme, abonnés, autre condition)
SEUILS = [("Dons des fans YouTube", "youtube", 500, "et 3 000 h de vues longues en 12 mois, ou 3 M de vues Shorts en 90 jours"),
          ("Cadeaux Instagram", "instagram", 500, ""),
          ("Pubs YouTube", "youtube", 1000, "et 4 000 h de vues longues en 12 mois (8 000 h dès le 01/02/2027), ou 10 M de vues Shorts en 90 jours (20 M dès le 01/02/2027)"),
          ("Primes TikTok", "tiktok", 10000, "et 100 000 vues en 30 jours ; seules les vidéos de plus d'1 min paient")]


def dernier_film() -> tuple[str, str] | None:
    """(titre, lien) du dernier film long de Mirabilium EN LIGNE. Demande du propriétaire (30/12/2026) : chaque Short lui fait de la pub."""
    try:
        for r in sorted(all_runs(), key=lambda r: r.get("created", ""), reverse=True):
            x = (r.get("videos") or {}).get("youtube_long") or {}
            m = re.search(r"(?:v=|youtu\.be/)([\w-]{11})", x.get("post_url") or "")
            if m and x.get("statut") == "publiée" and (x.get("meta") or {}).get("titre"):
                return x["meta"]["titre"], f"https://youtu.be/{m[1]}"
    except Exception as e:                                  # noqa: BLE001  (la pub ne bloque jamais une sortie)
        log.warning("dernier film : %s", str(e)[:100])
    return None


def pub_film(texte: str) -> str:
    """Ajoute le dernier film à une description ou à un premier commentaire YouTube, jamais deux fois."""
    f = dernier_film()
    return texte if not f or f[1] in texte else f"{texte.rstrip()}\n\n🎬 Our latest film: {f[0]} {f[1]}".strip()


def _choix(liste: list[str], cle: str) -> str:
    return liste[int(hashlib.sha1(cle.encode()).hexdigest(), 16) % len(liste)]


def suivre(plateforme: str, cle: str, serie: str = "") -> str:
    """Un épisode de série donne une vraie raison de suivre : la suite."""
    return _choix(SERIE[plateforme], cle).format(serie=serie) if serie and plateforme in SERIE else _choix(SUIVRE[plateforme], cle)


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


def legende(p: str, texte: str, cle: str, serie: str = "", liens: list[str] = (), mention: str = "") -> str:
    """Légende propre à chaque plateforme (28/12/2026).
    YouTube : complète, avec les sources. TikTok : courte, sans adresse ni publicité pour une autre appli (l'étiquette IA est posée à l'envoi).
    Instagram : renvoi vers YouTube une fois sur deux seulement, aucun appel au like ou au tag (Instagram dit limiter ce type d'appât)."""
    texte = texte.strip()
    fiction = [mention] if mention.startswith(("Fictional", "Hypothetical")) else []
    if p == "youtube":
        return "\n".join([pub_film(texte + "\n" + suivre(p, cle, serie))] + (["Sources: " + " ".join(liens)] if liens else []) + [mention])
    if p == "tiktok":
        texte = re.sub(r"\s*(send this to|tag (a|your|the)|share this)[^.!?\n]*[.!?]?", "", texte, flags=re.I).strip() or texte
        return "\n".join([texte] + ([f"More “{serie}” on this page."] if serie else []) + ["Fictional story."] * bool(fiction))
    yt = int(hashlib.sha1(cle.encode()).hexdigest(), 16) % 2 == 0
    plus = suivre(p, cle, serie) if serie or yt else ""
    return "\n".join([texte] + ([plus] if plus else []) + (["Sources: Wikipedia"] if liens else []) + [mention])


BADGE_S, Y_BADGE = 2.0, 1165      # au-dessus du panneau de sous-titres, dans la zone sûre d'Instagram


def badge(video: str, plateforme: str, duree: float, cle: str = "", question: str = "", look: str = "", langue: str = "en") -> str:
    """Bandeau animé de 2 s aux deux tiers de la vidéo, jamais sur la fin : un bandeau final annonce « c'est fini » et fait partir avant la boucle."""
    src, yt = Path(video), plateforme == "youtube"
    out = src.with_name(f"{src.stem}.{'yt' if yt else 'follow'}.mp4")
    if out.exists():
        return str(out)
    y0 = 1430 if look == "pixel" else Y_BADGE               # look pixel : les personnages sont au milieu, le bandeau passe à leurs pieds
    t0, f = max(2.0, duree * 0.62), (ROOT / "assets" / "fonts").as_posix()
    y = f"{y0}+max(0\\,1-(t-{t0:.2f})/0.25)*60"
    a = f"enable='between(t,{t0:.2f},{t0 + BADGE_S:.2f})'"
    def fichier(t: str) -> str:                              # texte lu dans un fichier : apostrophes et deux-points sans piège
        p = src.with_name(f"{src.stem}.{hashlib.sha1(t.encode()).hexdigest()[:8]}.txt")
        p.write_text(t, encoding="utf-8")
        return p.resolve().as_posix()

    txt = lambda t, police, taille, coul, x, dy: f"drawtext=fontfile={f}/{police}:textfile='{fichier(t)}':expansion=none:fontsize={taille}:fontcolor={coul}:x={x}:y={y}+{dy}:{a}"   # noqa: E731
    grand, petit = ("LIKE + SUBSCRIBE", "Full films on our channel") if yt else ("FOLLOW FOR THE NEXT ONE", f"Full films on YouTube  {YT_LONGUES}")
    if yt and 0 < len(question.strip()) <= 34:                # demander un like fait fuir (60 % d'interactions en moins), une vraie question en rapporte 26 % de plus (Metricool, 2,3 M de TikTok, 2026)
        grand, petit = question.strip().upper(), "Answer in the comments"
    if plateforme == "tiktok":                              # aucune pub pour une autre appli ici : on cherche des commentaires
        q = question.strip()
        grand, petit = (q.upper(), "Answer in the comments") if 0 < len(q) <= 34 else ("FOLLOW FOR THE NEXT ONE", "New story every day")
        if langue == "fr":
            grand, petit = (q.upper(), "Réponds en commentaire") if 0 < len(q) <= 38 else ("ABONNE-TOI POUR LA SUITE", "Une nouvelle histoire chaque jour")
    if plateforme == "instagram" and int(hashlib.sha1(cle.encode()).hexdigest(), 16) % 2:       # une vidéo sur deux : la destination en grand
        grand, petit = "FULL FILMS ON YOUTUBE", YT_LONGUES
    vf = ",".join([f"drawbox=x=90:y={y0}:w=900:h=150:color=0x07090f@0.88:t=fill:{a}", f"drawbox=x=90:y={y0}:w=12:h=150:color=0xff2b40:t=fill:{a}",
                   txt(grand, "Anton-Regular.ttf", 66 if len(grand) < 24 else 52, "white", "(w-text_w)/2", 14),
                   txt(petit, "Inter_600SemiBold.ttf", 32, "0xffd21f", "(w-text_w)/2", 98)])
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
    t = derniere_longue() if sport == "foot" and not dernier_film() else None        # sinon pub_film ajoute le titre et le lien
    return q + (f"\n\nFull film on our channel: “{t}”" if t else "")


def jauges(abonnes: dict) -> list[str]:
    out = ["🎯 Vers la monétisation"]
    for nom, p, but, plus in SEUILS:
        n = abonnes.get(p)
        out.append(f"   • {nom} : {'n/d' if n is None else n} / {but} abonnés" + (" ✅" if n is not None and n >= but else "") + (f" ({plus})" if plus else ""))
    return out
