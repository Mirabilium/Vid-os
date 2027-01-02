"""FILMLONG <nom> : fabrique un film 3D de A à Z sur GitHub, à partir de films3d/<nom>/ et de sa voix (branche voix-<nom>).

voix -> calage au mot près -> sous-titres -> musique et bruitages -> images 3D (un Chrome par cœur) -> montage -> contrôles -> livraison.
Rien n'est publié ici. Chaîne automatique (Mirabilium) : le film attend sur la branche envoi-<nom> et part seulement avec FICHIER <nom>, écrit par le propriétaire.
Autres chaînes : paquet à télécharger, avec le nom de la chaîne sur chaque fichier."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from . import chaines, critique, notify
from .rotation import dire, reserver
from .core import CFG, DATA, ROOT, log, read_json, write_json

FILMS, ETAT = ROOT / "films3d", DATA / "films3d.json"     # {nom: {"statut": "lancé" | "prêt" | "raté", "erreur": texte}}
NOM = re.compile(r"[a-z0-9-]{2,40}")


def a_lancer() -> str | None:
    """Pour le poller : un film dont la voix est complète et qui n'a pas encore été fabriqué. Marqué AVANT le lancement, un seul essai."""
    voix, e = read_json(DATA / "voix.json", {}), read_json(ETAT, {})
    import datetime as dt
    demain = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=20)).isoformat()
    t0 = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    def rang(d: Path) -> tuple:                           # le plus pressé d'abord ; un Short sans date sort dès demain, un film long passe après les Shorts datés du jour
        f = read_json(d / "film.json", {}) if d.is_dir() else {}
        q = f.get("quand")
        t = dt.datetime.fromisoformat(q).astimezone(dt.timezone.utc).isoformat() if q else demain
        return t, sum(1 for n in e if n.startswith(f"{f.get('chaine')}-")), d.name       # à égalité, la chaîne la moins servie
    for d in sorted(FILMS.iterdir(), key=rang) if FILMS.exists() else []:
        f = read_json(d / "film.json", {}) if d.is_dir() else {}
        x = e.get(d.name, {})
        if NOM.fullmatch(d.name) and f.get("titre") and voix.get(f.get("voix"), {}).get("statut") == "fini" and (not x.get("statut") or (x["statut"] == "raté" and not x.get("repris") and "timed out" not in x.get("erreur", ""))):      # raté = refait UNE fois, sauf un calcul trop long
            write_json(ETAT, {**e, d.name: {"statut": "lancé", "t": t0, **({"repris": True} if x else {})}})
            return d.name
    if n := a_reprendre(e, voix):
        write_json(ETAT, {**e, n: {"statut": "lancé", "t": t0, "reprises": e[n].get("reprises", 0) + 1}})
        return n
    return None


PERDU_H, REPRISES = 7, 4                                 # un run dure 6 h au plus sur GitHub : au-delà, « lancé » veut dire « perdu »


def _perdu(x: dict, now) -> bool:
    import datetime as dt
    return x.get("statut") == "lancé" and (not x.get("t") or now - dt.datetime.fromisoformat(x["t"]) > dt.timedelta(hours=PERDU_H))


def a_reprendre(e: dict, voix: dict) -> str | None:
    """Une vidéo jamais partie (chaîne mal reliée, ou run dont l'état s'est perdu) : refaite et programmée dès que la chaîne répond vraiment.
    Heure passée = prochaine place libre. Jamais une vidéo déjà sur la chaîne, même mise à la main avec un titre un peu changé."""
    import datetime as dt
    from . import youtube_direct
    main = read_json(DATA / "deja_en_ligne.json", {})      # mises à la main sous un tout autre titre
    P, now, L = {x["nom"]: x["quand"] for x in read_json(DATA / "planning_shorts.json", [])}, dt.datetime.now(dt.timezone.utc), []
    for n, x in e.items():
        f = read_json(FILMS / n / "film.json", {}) if isinstance(x, dict) and x.get("statut") else {}
        if n in main or not f.get("titre") or f.get("chaine") not in youtube_direct.autres() or x.get("reprises", 0) >= REPRISES:
            continue
        long = f.get("format") != "short"
        if not (_perdu(x, now) or x.get("manuel") or (long and x["statut"] == "prêt" and "directement sur YouTube" not in x.get("dit", ""))):
            continue
        y = youtube_direct.etat(f["chaine"])
        if not y["ok"] or youtube_direct.deja(f["titre"], not long, y["titres"]):
            continue
        q = f.get("quand") or P.get(n)
        t = dt.datetime.fromisoformat(q) if q else None
        L.append((long, not (t and t > now + dt.timedelta(hours=3)), -t.timestamp() if t and t <= now else t.timestamp() if t else 0, n))
    return min(L)[3] if L else None                       # Shorts d'abord, puis ceux dont l'heure n'est pas passée


def _noter(nom: str, x: dict) -> None:
    """Le run a démarré AVANT que le poller enregistre « lancé », et d'autres runs finissent pendant ce temps : on repart de l'état en ligne."""
    en_ligne = None
    if os.environ.get("GITHUB_ACTIONS"):
        try:
            _sh(["git", "fetch", "-q", "origin", "main"], ROOT)
            en_ligne = json.loads(_sh(["git", "show", "origin/main:data/films3d.json"], ROOT))
        except Exception as err:                          # noqa: BLE001
            log.warning("état en ligne illisible : %s", str(err)[:120])
    e = en_ligne if isinstance(en_ligne, dict) else read_json(ETAT, {})
    garde = {k: v for k, v in (e.get(nom) or {}).items() if k in ("reprises", "repris")}
    write_json(ETAT, {**e, nom: {**garde, **x}})


def _sh(cmd: list, cwd: Path, timeout: int = 1800, env: dict | None = None) -> str:
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, timeout=timeout, env={**os.environ, **(env or {})})
    if r.returncode:
        raise RuntimeError(f"{Path(str(cmd[1])).name if len(cmd) > 1 else cmd[0]} : {(r.stderr or r.stdout)[-300:]}")
    return r.stdout


def _voix(nom: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    _sh(["git", "fetch", "-q", "--depth", "1", "origin", f"voix-{nom}"], ROOT)
    for f in _sh(["git", "ls-tree", "--name-only", "FETCH_HEAD"], ROOT).split():
        if re.fullmatch(r"p\d+\.(ogg|mots\.json)", f):
            (dest / f).write_bytes(subprocess.run(["git", "show", f"FETCH_HEAD:{f}"], cwd=ROOT, capture_output=True, check=True).stdout)


def _images(m: Path, f: dict, total: float, dest: Path) -> list[Path]:
    """Le film coupé en tranches égales, une par cœur."""
    k = max(1, int(os.environ.get("FILM_TRANCHES") or os.cpu_count() or 2))
    ips = int(os.environ.get("FILM_IPS") or f.get("ips", 24))
    N = round(total * ips)
    bornes = [round(N * i / k) / ips for i in range(k)] + ["fin"]
    P = [(dest / f"t{i}.mp4", subprocess.Popen(["node", "rendu.node.js", str(dest / f"t{i}.mp4"), str(bornes[i]), str(bornes[i + 1]), os.environ.get("FILM_ECHELLE", "1"), str(ips)], cwd=m,
                                             env={**os.environ, **({"F": f["rendu"]} if f.get("rendu") else {})}, stdout=open(dest / f"t{i}.log", "w"), stderr=subprocess.STDOUT)) for i in range(k)]
    for v, p in P:
        if p.wait(timeout=17_000) or not v.exists() or "PE " in (dest / f"{v.stem}.log").read_text():
            raise RuntimeError(f"image 3D en erreur ({v.stem}) : {(dest / (v.stem + '.log')).read_text()[-300:]}")
    return [v for v, _ in P]


def controler(sortie: str, total: float) -> list[str]:
    """Défauts qui interdisent la livraison en l'état."""
    out = []
    d = re.search(r"format\|duration=([\d.]+)", sortie)
    if not d or abs(float(d[1]) - total) > 1.5:
        out.append(f"durée {d[1] if d else 'inconnue'} au lieu de {total:.1f} s")
    if "black_start" in sortie:
        out.append("écran noir")
    if any(float(x) > 6 for x in re.findall(r"freeze_duration: ([\d.]+)", sortie)):
        out.append("image figée plus de 6 s")
    if any(float(x) > 4 for x in re.findall(r"silence_duration: ([\d.]+)", sortie)):
        out.append("silence de plus de 4 s")
    v = re.search(r"I:\s+(-?[\d.]+) LUFS", sortie)
    if not v or abs(float(v[1]) + 14) > 1.5:
        out.append(f"volume {v[1] if v else 'inconnu'} au lieu de -14")
    return out


def fabriquer(nom: str) -> str:
    if not NOM.fullmatch(nom) or not (FILMS / nom / "film.json").exists():
        return f"❌ Film « {nom} » inconnu."
    try:
        txt = _fabriquer(nom)
        x = {"statut": "prêt", "dit": re.sub(r"\s+", " ", txt)[-600:]}          # ce que YouTube a répondu, relisible sans Telegram
        if read_json(FILMS / nom / "film.json", {}).get("format") == "short" and "à mettre en ligne" in txt and "déjà sur la chaîne" not in txt:
            x["manuel"] = True                            # pas partie : refaite et programmée toute seule dès que la chaîne répond (a_reprendre)
    except Exception as err:                              # noqa: BLE001
        log.exception("film %s", nom)
        x = {"statut": "raté", "erreur": str(err)[-400:]}
        txt = f"❌ Film « {nom} » : {str(err)[:300]}"
    if os.environ.get("GITHUB_ACTIONS"):                  # la critique corrige plans.json sur place : un fichier suivi et modifié bloquait « git pull », et l'état du film se perdait
        subprocess.run(["git", "checkout", "-q", "--", f"films3d/{nom}"], cwd=ROOT, capture_output=True)
    _noter(nom, x)
    return txt


def _fabriquer(nom: str) -> str:
    f = json.loads((FILMS / nom / "film.json").read_text(encoding="utf-8"))
    ch = chaines.toutes()[f["chaine"]]                    # chaîne inconnue = erreur tout de suite
    W, m, o = ROOT / "work" / f"film-{nom}", FILMS / "moteur", FILMS / "outils"
    shutil.rmtree(W, ignore_errors=True)
    W.mkdir(parents=True)
    if not (m / "rendu.node.js").exists():                # moteur 3D et outils, rangés dans une seule archive
        with zipfile.ZipFile(FILMS / "atelier.zip") as z:
            z.extractall(FILMS)
    if not (m / "node_modules").exists():
        _sh(["npm", "install", "--no-audit", "--no-fund", "--silent"], m)
    if not os.environ.get("CHROME") and shutil.which("google-chrome"):
        os.environ["CHROME"] = shutil.which("google-chrome")
    if f.get("decoupe") and not (FILMS / nom / "plans.json").exists():
        from .filmauto import decouper_film
        decouper_film(nom, f)
    env = {"PYTHONPATH": str(FILMS / nom)}
    if not os.environ.get("FILM_SANS_VOIX"):              # essai hors ligne : voix.wav et voix.json déjà dans FILM_SANS_VOIX
        _voix(f["voix"], W / "gem")
        r = _sh(["python3", o / "caler.py", "gem"], W, env=env)
        reconnu = [int(x) for x in re.findall(r"'(\d+)%'", r)]
        if not reconnu or min(reconnu) < 80:
            raise RuntimeError(f"voix mal reconnue ({reconnu}) : à écouter avant de continuer")
    else:
        for x in ("voix.wav", "voix.json"):
            shutil.copy(Path(os.environ["FILM_SANS_VOIX"]) / x, W / x)
    _sh(["python3", o / "tl.py", "voix.json", "voix.wav", m / f["tl"]], W, env=env)
    total = json.loads((m / f["tl"]).read_text())["total"]
    base = f"long-{f['chaine']}-{nom}"
    _sh(["python3", o / "srt.py", "voix.json", W / f"{base}.srt"], W)
    bilan = None
    if critique.concerne(nom, f):                         # les images sont jugées et corrigées AVANT le long calcul
        bilan = critique.verifier(nom, f, m, W)
    if (FILMS / nom / "plans.json").exists():             # film écrit par l'usine (usine/ville.py) : images et bruitages lus dans plans.json
        shutil.copy(FILMS / nom / "plans.json", m / f"plans_{nom}.json")
        _sh(["python3", o / "son_auto.py", W / "voix.wav", m / f["tl"], FILMS / nom / "plans.json"], W, env=env)
    else:
        _sh(["python3", FILMS / nom / "son.py", W / "voix.wav"], W, env=env)
        shutil.move(FILMS / nom / "mix.wav", W / "mix.wav")
    V = _images(m, f, total, W)
    film = W / f"{base}.mp4"
    s = _sh(["python3", o / "monte.py", film, W / "mix.wav", *V], W, timeout=3000)
    defauts = controler(s, total) + critique.bloquants(bilan)
    if bilan:
        notify.send(critique.dire(f["titre"], bilan))
    f["description"] = f["description"].replace("{chapitres}", _chapitres(f, json.loads((m / f["tl"]).read_text())["L"]))
    mini = W / f"{base}.miniature.jpg"
    if (FILMS / nom / "miniature.jpg").exists():
        shutil.copy(FILMS / nom / "miniature.jpg", mini)
    elif read_json(FILMS / nom / "plans.json", {}).get("mini"):               # miniature dessinée par le même moteur
        _sh(["node", "rendu.node.js", W / "mini.mp4", "1", "1.05", "1", "24"], m, env={"F": f["rendu"] + "&mini=1"})
        _sh(["ffmpeg", "-y", "-v", "error", "-i", W / "mini.mp4", "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "2", mini], W)
    (W / f"{base}.youtube.txt").write_text(f"CHAÎNE : {ch['nom']} ({ch['poignee']})\n\nTITRE\n{f['titre']}\n\nDESCRIPTION\n{f['description']}\n\nMOTS-CLÉS\n{', '.join(f['tags'])}\n", encoding="utf-8")
    for p in V:
        p.unlink()
    _planche(film, total, W / "planche.jpg")
    if not os.environ.get("GITHUB_ACTIONS"):
        return f"essai : {film} {defauts}"
    if f.get("format") == "short":
        return _short(nom, f, ch, film, defauts)
    notify.send_photo(str(W / "planche.jpg"), f"🎬 {ch['nom']} : {f['titre']}")
    if not defauts and f["chaine"] != chaines.ICI:        # Mirabilium a déjà ses Shorts quotidiens
        try:
            notify.send(extrait(nom, f, ch, m, W, film))
        except Exception as x:                            # noqa: BLE001
            log.warning("extrait de %s : %s", nom, str(x)[:200])
    if mini.exists():
        notify.send_photo(str(mini), "Miniature")
    lien = f"{os.environ.get('GITHUB_SERVER_URL')}/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/{os.environ.get('GITHUB_RUN_ID')}"
    if defauts:
        return f"⚠️ {ch['nom']} : « {f['titre']} » est fabriqué, mais à revoir : {', '.join(defauts)}.\n{lien}"
    if ch["publication"] == "auto":
        _deposer(nom, f, film, mini, total)
        if ch.get("validation") == "aucune":              # le propriétaire a donné carte blanche pour cette chaîne : le poller publie au passage suivant
            write_json(DATA / "envois.json", {**read_json(DATA / "envois.json", {}), nom: {"statut": "a_lancer"}})
            return f"🎬 {ch['nom']} : « {f['titre']} » est prêt ({total / 60:.0f} min), il part sur {ch['poignee']} dans quelques minutes."
        return f"🎬 {ch['nom']} : « {f['titre']} » est prêt ({total / 60:.0f} min).\nLa vidéo : {lien} (en bas, « video-longue »).\nPour la publier, réponds : FICHIER {nom}"
    from . import youtube_direct
    if ch.get("validation") == "aucune" and youtube_direct.pret(f["chaine"]):
        try:
            quand = reserver(nom, f["chaine"])
            r = youtube_direct.poster(f["chaine"], film, f["titre"], f["description"], quand, f.get("tags"), mini, court=False)
            return f"🎬 {ch['nom']} : « {f['titre']} » est programmé {dire(quand)}, directement sur YouTube.\n{r['url']}" + ("\n🖼 Miniature refusée : ajoute-la dans Studio (chaîne à vérifier sur youtube.com/verify)." if r["miniature"] is False else "")
        except Exception as x:                            # noqa: BLE001
            return f"⚠️ {ch['nom']} : « {f['titre']} » n'est pas parti sur YouTube ({str(x)[:200]}).\nLa vidéo : « video-longue » en bas de {lien}"
    if (CFG.get("longs") or {}).get("buffer") and ch.get("validation") == "aucune":
        try:
            from . import buffer_youtube
            if buffer_youtube.canal(f["chaine"]):
                leger = W / "leger.mp4"                   # Buffer refuse plus de 100 Mo
                _sh(["ffmpeg", "-y", "-v", "error", "-i", film, "-c:v", "libx264", "-preset", "slow", "-b:v", f"{int(88 * 8192 / total) - 160}k", "-maxrate", "2500k", "-bufsize", "5000k", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", leger], W, timeout=7200)
                quand = reserver(nom, f["chaine"])
                buffer_youtube.poster(f["chaine"], leger, f["titre"], f["description"], quand, "regularVideo")
                return f"🎬 {ch['nom']} : « {f['titre']} » est programmé {dire(quand)}, par Buffer.\n🖼 Buffer ne pose pas la miniature : ajoute-la dans YouTube dès qu'il est en ligne (elle est juste au-dessus)."
        except Exception as x:                            # noqa: BLE001
            notify.send(f"⚠️ Buffer n'a pas pris le film « {f['titre']} » : {str(x)[:200]}. À mettre en ligne à la main.")
    return f"🎬 {ch['nom']} : « {f['titre']} » est prêt ({total / 60:.0f} min).\n🗓 À mettre en ligne {dire(reserver(nom, f['chaine']))}.\nTélécharge « video-longue » en bas de {lien}\n⚠️ À mettre sur {ch['poignee']} et nulle part ailleurs.\n\nTitre :\n{f['titre']}\n\nDescription :\n{f.get('description', '')[:2500]}"


def extrait(nom: str, f: dict, ch: dict, m: Path, W: Path, film: Path) -> str:
    """L'ouverture du film refaite en vertical, avec la même voix : un Short gratuit qui mène au film. "extrait": {"a": "0.9", "titre": …} dans film.json, sinon tout le chapitre 0."""
    L = json.loads((m / f["tl"]).read_text())["L"]
    e = f.get("extrait") or {}
    c0 = [l for l in L if l["c"] == 0]
    fin = next((l for l in c0 if f"0.{l['i']}" == e.get("a")), c0[-1])
    suite = min((l["t"] for l in L if l["t"] > fin["t"] + fin["d"]), default=fin["t"] + fin["d"] + .6)
    t = round(min(fin["t"] + fin["d"] + .45, suite - .05), 3)
    if not 12 <= t <= 75:
        return f"(pas d'extrait : ouverture de {t:.0f} s)"
    v = W / "extrait_images.mp4"
    _sh(["node", "rendu.node.js", v, "0", str(t), "1", str(f.get("ips", 24))], m, timeout=9000, env={"F": (f.get("rendu") or "f=entier.js") + "&v=1" + ("&cadre=fixe&ec=.72" if not f.get("rendu") else "")})
    s = W / f"long-{f['chaine']}-{nom}-s1.mp4"
    _sh(["ffmpeg", "-y", "-v", "error", "-i", v, "-i", film, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", f"afade=t=out:st={t - .35:.2f}:d=0.35", "-t", str(t), "-movflags", "+faststart", s], W)
    fr = f.get("titre", "")
    titre = e.get("titre") or re.sub(r"\s+", " ", c0[0]["x"]).strip(" .")[:90]
    ia = f["description"].strip().split("\n")[-1]
    g = {**f, "format": "short", "titre": titre, "description": f"{fr}\n\n{ia}\n\n#shorts #animation"}
    return _short(f"{nom}-extrait", g, ch, s, []) + "\n🔗 Dans YouTube Studio, mets le film en « vidéo associée » de ce Short."


def _short(nom: str, f: dict, ch: dict, film: Path, defauts: list[str]) -> str:
    """Short d'une chaîne secondaire : programmé par Buffer si elle y est reliée, et toujours envoyé sur Telegram."""
    notify.send_video(str(film), f"📱 {ch['nom']} : {f['titre']}" + (f"\n⚠️ {', '.join(defauts)}" if defauts else ""))
    if defauts:
        return f"⚠️ Short « {f['titre']} » à revoir : {', '.join(defauts)}. Rien n'est publié."
    from . import buffer_youtube
    from .rotation import reserver_short
    import datetime as dt
    fixe = f.get("quand")                                 # heure choisie à la main (sujet daté) ; dépassée = prochaine place
    quand = fixe if fixe and dt.datetime.fromisoformat(fixe) > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=30) else reserver_short(nom, f["chaine"])
    if f["chaine"] == chaines.ICI and f.get("accord"):    # le propriétaire a dit oui à CE Short : YouTube, TikTok et Instagram, une seule fois (data/postes.json)
        return _mirabilium(nom, f, film, quand)
    if ch.get("validation") != "aucune":
        return f"📱 Short « {f['titre']} » prêt. Il attend ton accord."
    try:
        from . import youtube_direct
        if youtube_direct.pret(f["chaine"]):
            r = youtube_direct.poster(f["chaine"], film, f["titre"], f["description"], quand, f.get("tags"))
            return f"📱 {ch['nom']} : « {f['titre']} » est programmé {dire(quand)}, directement sur YouTube.\n{r['url']}"
        if buffer_youtube.canal(f["chaine"]):
            buffer_youtube.poster(f["chaine"], film, f["titre"], f["description"], quand)
            return f"📱 {ch['nom']} : « {f['titre']} » est programmé {dire(quand)}, par Buffer."
    except Exception as e:                                # noqa: BLE001
        return f"⚠️ {ch['nom']} : « {f['titre']} » n'est pas parti ({str(e)[:200]}). La vidéo est juste au-dessus, à mettre en ligne {dire(quand)}."
    return f"📱 {ch['nom']} : « {f['titre']} » est prêt, à mettre en ligne {dire(quand)}. La vidéo est juste au-dessus.\nTitre :\n{f['titre']}\n\nDescription :\n{f['description']}"


def _mirabilium(nom: str, f: dict, film: Path, quand: str) -> str:
    from . import poster
    d = ROOT / "a_publier" / nom                          # jamais envoyé dans le dépôt : l'usine n'enregistre que data/
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy(film, d / "video.mp4")
    _sh(["ffmpeg", "-y", "-v", "error", "-ss", str(f.get("couverture", 1.0)), "-i", film, "-frames:v", "1", "-q:v", "2", d / "couverture.jpg"], d)
    base = {"titre": f["titre"], "programmer": quand}
    from .croissance import pub_film
    if y := f["publie"].get("youtube"):                   # pub du dernier film long, description et premier commentaire
        f = {**f, "publie": {**f["publie"], "youtube": {**y, "description": pub_film(y.get("description", "")), "premier_commentaire": pub_film(y.get("premier_commentaire", ""))}}}
    write_json(d / "meta.json", {"chaine": f["chaine"], "theme": "3D", **{p: {**base, **f["publie"][p]} for p in ("youtube", "tiktok", "instagram") if p in f["publie"]}})
    return poster.run(nom) + f"\nPrévu {dire(quand)}."


def _chapitres(f: dict, lignes: list[dict]) -> str:
    """0:00 Titre… : l'instant vient de la vraie voix. YouTube en veut au moins 3, espacés de 10 s."""
    out, prec = [], -99.0
    for c, nom in enumerate(f.get("chapitres", [])):
        t = min((l["t"] for l in lignes if l["c"] == c), default=None)
        if t is None or nom == "" or t - prec < 10:
            continue
        s = 0 if not out else int(t)
        out.append(f"{s // 60}:{s % 60:02d} {nom}")
        prec = t
    return "\n".join(out) if len(out) >= 3 else ""


def _planche(film: Path, total: float, dest: Path) -> None:
    _sh(["ffmpeg", "-y", "-v", "error", "-i", film, "-vf", f"fps=1/{total / 24:.3f},scale=320:-1,tile=4x6", "-frames:v", "1", dest], film.parent)


def _deposer(nom: str, f: dict, film: Path, mini: Path, total: float) -> None:
    """Branche envoi-<nom> : la même que pour les films montés à la main. Rien ne part sans FICHIER <nom>."""
    a = film.parent / "depot"
    _sh(["git", "worktree", "add", "--detach", a], ROOT)
    try:
        d = a / "envois" / nom
        d.mkdir(parents=True)
        h, n = hashlib.sha256(), 0
        with open(film, "rb") as x:
            while (b := x.read(90_000_000)):
                h.update(b)
                (d / f"video.mp4.{n:03d}").write_bytes(b)
                n += 1
        shutil.copy(mini, d / "miniature.jpg")
        (d / "fiche.json").write_text(json.dumps({"chaine": f["chaine"], "titre": f["titre"], "description": f["description"], "tags": f["tags"], "octets": film.stat().st_size, "sha256": h.hexdigest(), "duree": total}, ensure_ascii=False, indent=1), encoding="utf-8")
        _sh(["git", "add", "-A"], a)
        _sh(["git", "-c", "user.name=usine-bot", "-c", "user.email=usine-bot@users.noreply.github.com", "commit", "-qm", f"film {nom}"], a)
        _sh(["git", "push", "-q", "--force", "origin", f"HEAD:refs/heads/envoi-{nom}"], a)
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(a)], cwd=ROOT, check=False, capture_output=True)
