"""Point d'entrée unique.

  python main.py MOTIVATION     -> crée + publie la vidéo (TACTIQUE, MOMENT, MOTIVATION, REMISE, FICTION, DELIRE)
  python main.py AUTO           -> le système choisit le thème
  python main.py TEST DELIRE    -> crée sans publier (vidéo envoyée sur Telegram)
  python main.py LONG SCIENCE   -> vidéo longue YouTube 16:9 (10 à 20 min) ; sujet libre accepté : LONG SOMMEIL
  python main.py TEST LONG ...  -> vidéo longue sans publication
  python main.py STATUS | STATS | BUDGET | STOP | START | RETRY
  python main.py poll           -> lit les commandes Telegram (utilisé par GitHub Actions)
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys

import requests

from usine import notify, stats
from usine.core import CFG, DATA, STOP_FILE, THEMES, Run, all_runs, budget_state, read_json, secret, write_json

HELP = ("Commandes : TACTIQUE (tactique en pions), MOMENT (vrai moment de foot décortiqué), MOTIVATION, "
        "REMISE (remise en question), FICTION (histoire de joueur inventé), DELIRE (histoire absurde et drôle), "
        "AUTO (le système choisit), TEST <FORMAT> (sans publier), STATUS, STATS, BUDGET, STOP, START, RETRY, "
        "PUBLIER [id] [FORCE], ETUDE, AUDIT, RADAR, COMMENTAIRES, REPONSES [ON|OFF], POSTS")


def cmd_status() -> str:
    runs = all_runs()
    paused = "⏸ EN PAUSE (STOP)" if STOP_FILE.exists() else "🟢 actif"
    if not runs:
        return f"{paused}\nAucune exécution pour l'instant."
    last = runs[-1]
    return (f"{paused}\nDernière : {last['keyword']} — {last['status']} (étape {last.get('step')})\n"
            f"Total : {len(runs)} exécutions, "
            f"{sum(1 for r in runs for v in r.get('videos', {}).values() if v.get('post_url'))} vidéos publiées")


def cmd_stats() -> str:
    n = stats.refresh()
    etude = stats.study_winners()
    try:                                                   # leçons d'écriture tirées des critiques + des gagnantes
        from usine.foot import lessons_update
        lessons_update()
    except Exception as e:
        print(f"leçons : {e}")
    from usine import audit, evolue, niche
    niche.etudier()
    notify.send("\n\n".join(x for x in (audit.rapport(), evolue.texte(), niche.resume()) if x))      # message à part : Telegram coupe à 4 000 signes
    from usine.bilan import rapport
    return (rapport() + "\n\n" + f"Stats mises à jour ({n} vidéos).\n" + stats.report()
            + (f"\n\n{etude}" if etude else ""))


def cmd_budget() -> str:
    m = dt.date.today().strftime("%Y-%m")
    b = budget_state()["mois"].get(m, {"eur": 0, "par_service": {}})
    serv = ", ".join(f"{k}: {v['appels']} appels / {v['eur']} €" for k, v in b["par_service"].items())
    return f"Budget {m} : {b['eur']} € dépensés. {serv or 'aucun appel'}"


def cmd_retry():
    failed = [r for r in all_runs() if r["status"] in ("failed", "stopped")]
    if not failed:
        return None
    return Run(failed[-1])


def dispatch_github(keyword: str, test: bool, long: bool = False, raw: bool = False):
    """Depuis le poller : lance le workflow de production (le poller reste léger)."""
    repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    r = requests.post(f"https://api.github.com/repos/{repo}/actions/workflows/usine.yml/dispatches",
                      headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
                      json={"ref": os.environ.get("GITHUB_REF_NAME", "main"),
                            "inputs": {"commande": keyword if raw else
                                       f"{'TEST ' if test else ''}{'LONG ' if long else ''}{keyword}"}},
                      timeout=30)
    return r.status_code == 204


def cancel_github_runs():
    subprocess.run("gh run list --workflow usine.yml --status in_progress --json databaseId -q '.[].databaseId' "
                   "| xargs -r -n1 gh run cancel", shell=True)


MENU_TXT = ("⚽ Choisis une vidéo avec les boutons (le système trouve le sujet),\n"
            "ou écris un format + ton idée :\n"
            "  TACTIQUE pourquoi les corners d'Arsenal 25/26 sont si efficaces\n"
            "  DELIRE prime Ronaldo contre l'Empire romain\n"
            "  IDEE <ton idée> (le système choisit le format)\n"
            "Ajoute TEST devant pour recevoir la vidéo sans la publier.\n"
            "Formats : TACTIQUE (pions), MOMENT (vrai moment décortiqué), MOTIVATION, REMISE (remise en question), "
            "FICTION (histoire de joueur), DELIRE (histoire absurde).\n"
            "ANALYSE [sujet] = vidéo longue YouTube (faits vérifiés, 95/100 minimum).\n"
            "Basket : BASKET (analyse), BDEBAT (débat), BWHATIF (et si…), BMOTIVATION, BREMISE.")
FOOT = ("TACTIQUE", "MOMENT", "MOTIVATION", "REMISE", "FICTION", "DELIRE",
        "BASKET", "BDEBAT", "BWHATIF", "BMOTIVATION", "BREMISE")


def handle_foot(raw: str, from_poller: bool) -> str | None:
    """Commandes foot : FORMAT [sujet], IDEE <sujet>, avec TEST devant si besoin. Le sujet garde sa casse."""
    toks = raw.split()
    test = toks[0].upper().lstrip("/") == "TEST"
    if test:
        toks = toks[1:]
    fmt = toks[0].upper().lstrip("/").replace("É", "E")
    sujet = " ".join(toks[1:]).strip() or None
    if fmt == "IDEE" and not sujet:
        return "Écris ton idée après IDEE, ex. : IDEE le gardien qui avait peur du ballon"
    if STOP_FILE.exists():
        STOP_FILE.unlink()
    if from_poller:
        ok = dispatch_github(raw.strip(), False, raw=True)
        quoi = f"{fmt}{f' « {sujet} »' if sujet else ''}"
        return f"🚀 {'TEST ' if test else ''}{quoi} : production lancée." if ok else "❌ Impossible de lancer le workflow."
    from usine.foot import run_foot
    run_foot(fmt if fmt in FOOT else "IDEE", test, sujet=sujet)
    return None


def handle(text: str, from_poller: bool = False) -> str | None:
    parts = text.strip().upper().split()
    if not parts:
        return HELP
    c = parts[0].lstrip("/")
    if c in ("MENU", "START", "AIDE", "HELP") and len(parts) == 1:
        notify.send_menu(MENU_TXT)
        return None
    rest0 = parts[1:] if c == "TEST" else parts
    if rest0 and (rest0[0].lstrip("/").replace("É", "E") == "IDEE" or (rest0[0].lstrip("/") in FOOT and len(rest0) > 1)):
        return handle_foot(text, from_poller)                 # format + sujet libre, ou IDEE <sujet>
    if c == "SCHEDULED":  # anciens crons de usine.yml : remplacés par les 5 créneaux foot du poller
        if CFG.get("foot", {}).get("creneaux"):
            return None
        if STOP_FILE.exists():
            return "En pause : créneau automatique ignoré."
        c, parts = "AUTO", ["AUTO"]
    if c == "AUTOFOOT":   # créneau automatique foot (lancé par le poller) : rotation + apprentissage, publication
        if STOP_FILE.exists():
            return None
        from usine.foot import run_slot
        heure = text.split()[1] if len(text.split()) > 1 else None   # heure de mise en ligne (ISO)
        run_slot(heure)
        return None
    if c == "LONGEXTRAIT":                                  # LONGEXTRAIT psg : 2 chapitres + miniature sur Telegram, rien de publié
        if from_poller:
            return "🎬 Extrait lancé (20 min)." if dispatch_github(text, False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine.longfoot import extrait
        mots = text.split()
        extrait(mots[1], int(mots[2]) if len(mots) > 2 and mots[2].isdigit() else 2)
        return None
    if "LONGPROMO" in (c, (parts[1:2] or [""])[0]):         # LONGPROMO psg <lien> : Short qui renvoie vers la vidéo longue
        if from_poller:
            return "📱 Short promo lancé." if dispatch_github(text, False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine.promo import lancer
        mots = text.split()
        lancer(mots[-2], mots[-1], c == "TEST")
        return None
    if "LONGPRET" in (c, (parts[1:2] or [""])[0]):          # LONGPRET psg : script déjà écrit ; TEST LONGPRET psg : verdict seul
        if from_poller:
            return "🎬 C'est lancé." if dispatch_github(text, False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine.longfoot import run_analyse
        run_analyse(None, c == "TEST", script=text.split()[-1])
        return None
    if c in ("AUTOLONG", "LONGFOOT", "ANALYSE") or (c == "TEST" and parts[1:2] and parts[1] in ("LONGFOOT", "ANALYSE")):
        test, mots = c == "TEST", text.split()              # analyse longue YouTube : ANALYSE [sujet], TEST ANALYSE [sujet]
        reste = " ".join(mots[2 if test else 1:]).strip()
        if from_poller:
            ok = dispatch_github(f"{'TEST ' if test else ''}LONGFOOT {reste}".strip(), False, raw=True)
            return "🎬 Analyse longue lancée (1 h à 2 h)." if ok else "❌ Impossible de lancer le workflow."
        if c == "AUTOLONG" and STOP_FILE.exists():
            return None
        from usine.longfoot import run_analyse
        run_analyse(None if c == "AUTOLONG" else reste or None, test, heure=reste if c == "AUTOLONG" and reste else None)
        return None
    if c == "YOUTUBE":                                      # les codes de Pompon et Pancake marchent-ils vraiment ?
        from usine import youtube_direct
        return youtube_direct.bilan()
    if c == "LABO":                                         # recettes essayées sur nos chaînes, et ce qu'elles ont donné
        from usine import labo
        return labo.dire()
    if c in ("STATUS",):
        return cmd_status()
    if c == "SCRIPTS":                                      # écrit les scripts du jour (lancé tout seul après 9 h)
        if from_poller:
            return "✍️ Écriture lancée." if dispatch_github("SCRIPTS", False, raw=True) else "❌ Impossible de lancer le workflow."
        if STOP_FILE.exists():
            return None
        from usine.foot import ecrire_stock
        ecrire_stock()
        return None
    if c == "POSTSAUTO":                                    # écrit les posts des 2 jours suivants (images + textes)
        if from_poller:
            return "🗓 J'écris les prochains posts (10 min)." if dispatch_github("POSTSAUTO", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine.posts_auto import lancer
        lancer()
        return None
    if c == "POSTS":                                        # posts Instagram en images : où en est la série
        from usine.posts import resume
        return resume()
    if c == "STATS":
        return cmd_stats()
    if c == "STATSQUIET":                                  # chaque matin : stats + étude des gagnantes
        stats.refresh()
        from usine import niche
        from usine import commentaires
        commentaires.du_jour()                             # à poster à la main : jamais envoyés par l'usine
        niche.etudier()                                    # ce qui explose chez les autres chaînes foot (tous les 3 jours, si la clé YouTube existe)
        from usine import radar
        if radar.etudier() and (r := radar.resume()):      # une fois par semaine : ce qui explose HORS du foot, et comment l'adapter
            notify.send(r)
        from usine import statsniche
        if statsniche.etudier() and (r := statsniche.resume()):
            notify.send(r[:3900])
        etude = stats.study_winners()
        if etude:
            notify.send(etude)
        try:
            from usine.foot import lessons_update
            lessons_update()
            from usine.soin import bilan_soin
            b = bilan_soin()
            if b:
                notify.send(b)
        except Exception as e:
            print(f"leçons : {e}")
        return None
    if c == "REPONSES":                                    # réponses aux commentaires sous NOS vidéos ; REPONSES OFF / ON pour couper ou remettre
        from usine import reponses
        if parts[1:2] and parts[1] in ("ON", "OFF"):
            return reponses.commande(parts[1])
        if from_poller:
            return "💬 Je regarde les commentaires." if dispatch_github("REPONSES", False, raw=True) else "❌ Impossible de lancer le workflow."
        txt = reponses.repondre()
        if txt:
            notify.send(txt)
        return None
    if c == "COMMENTAIRES":                                # commentaires prêts à copier sous les vidéos des grosses chaînes
        if from_poller:
            return "💬 Je cherche, ça arrive dans 5 min." if dispatch_github("COMMENTAIRES", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import commentaires
        if not commentaires.du_jour(force=True):
            notify.send("💬 Rien trouvé cette fois (clé YouTube, quota de l'IA ou aucune vidéo adaptée).")
        return None
    if c == "RADAR":                                       # relevé des niches et statistiques titres + images, tout de suite
        if from_poller:
            return "📡 Je mesure environ 1 000 vidéos, ça arrive dans 10 min." if dispatch_github("RADAR", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import radar, statsniche
        radar.etudier(force=True)
        d = statsniche.etudier(force=True)
        for r in (radar.resume(), statsniche.resume(d)):
            if r:
                notify.send(r[:3900])
        return None if d else "📡 Relevé impossible (clé YouTube ou quota du jour)."
    if c == "AUDIT":                                       # bilan de mes posts, comparés à la médiane du compte
        from usine import audit, evolue, niche
        return "\n\n".join(x for x in (audit.rapport(), evolue.texte(), niche.resume()) if x)
    if c in ("ETUDE", "GAGNANTES"):                        # forcer l'étude des gagnantes maintenant
        if from_poller:
            ok = dispatch_github("ETUDE", False, raw=True)
            return "🔎 Étude des gagnantes lancée." if ok else "❌ Impossible de lancer le workflow."
        stats.refresh()
        notify.send(stats.study_winners(force=True) or "Pas assez de vidéos publiées pour une étude (il en faut 6 sur 7 jours).")
        return None
    if c == "BONUS":                                       # créneau bonus : seulement si un thème gagne nettement
        if STOP_FILE.exists() or not CFG.get("apprentissage", {}).get("bonus", True):
            return None
        w = stats.winner()
        if not w:
            print("Pas de thème gagnant : créneau bonus ignoré.")
            return None
        if from_poller:
            return None
        from usine.pipeline import run_pipeline
        notify.send(f"🏆 Créneau bonus : {w} performe nettement au-dessus de ta moyenne → une vidéo de plus.")
        run_pipeline(w, False)
        return None
    if c == "BUDGET":
        return cmd_budget()
    if c == "STOP":
        STOP_FILE.write_text(dt.datetime.now().isoformat())
        if from_poller:
            cancel_github_runs()
        return "⏹ Arrêt : tâches en cours annulées, publications auto en pause. Tape START pour reprendre."
    if c == "START":
        STOP_FILE.unlink(missing_ok=True)
        return "🟢 Reprise : le système tourne de nouveau."
    if c in ("START@",):
        return HELP
    if c in ("BILAN", "REVENUS"):                          # bilan vues / abonnés / revenus ; saisie des revenus
        from usine import bilan
        if c == "REVENUS":
            return bilan.note_revenus(text)
        if from_poller:
            ok = dispatch_github("BILAN", False, raw=True)
            return "📅 Bilan en préparation." if ok else "❌ Impossible de lancer le workflow."
        notify.send(bilan.rapport())
        return None
    if c == "POSTER":                                    # publie les vidéos prêtes de a_publier/
        if from_poller:
            ok = dispatch_github(" ".join(parts), False, raw=True)
            return "📤 Publication des vidéos prêtes lancée." if ok else "❌ Impossible de lancer le workflow."
        from usine.poster import run as poster_run
        poster_run(parts[1] if len(parts) > 1 else None)
        return None
    if c == "TIKTOKMAIN":                                 # TIKTOKMAIN 2 : les 2 prochaines TikTok arrivent ici, à poster à la main
        n = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
        if from_poller:
            ok = dispatch_github(f"TIKTOKMAIN {n}", False, raw=True)
            return "📱 C'est noté." if ok else "❌ Impossible de lancer le workflow."
        from usine.demarrage import a_la_main
        notify.send(a_la_main(n))
        return None
    if c == "FILMLONG" and len(parts) > 1:                # FILMLONG pound : film 3D fabriqué ici de A à Z (films3d/), jamais publié tout seul
        nom = parts[1].lower()
        if from_poller:
            return f"🎬 Film « {nom} » lancé : environ 1 h." if dispatch_github(f"FILMLONG {nom}", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import film3d
        notify.send(film3d.fabriquer(nom))
        return None
    if c == "VILLE" and len(parts) > 1:                   # VILLE pompon : écrit un Short 3D « Dans cette ville… » (usine/ville.py)
        ch = parts[1].lower()
        if from_poller:
            return f"🏙 Écriture d'un Short pour « {ch} »." if dispatch_github(f"VILLE {ch}", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import ville
        notify.send(ville.fabriquer(ch))
        return None
    if c == "FILMECRIT" and len(parts) > 1:               # FILMECRIT pancake : écrit un film 3D long tout seul (usine/filmauto.py)
        ch = parts[1].lower()
        if from_poller:
            return f"✍️ Écriture d'un film pour « {ch} »." if dispatch_github(f"FILMECRIT {ch}", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import filmauto
        notify.send(filmauto.fabriquer(ch))
        return None
    if c == "VEILLE":                                      # agents de veille YouTube : tendances, niches, idées à nous (chaque jour à 10 h, docs/VEILLE.md)
        if from_poller:
            return "🔭 Les agents de veille partent. Rapport dans quelques minutes." if dispatch_github("VEILLE", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import veille
        notify.send(veille.tourner())
        from usine import rotation
        notify.send(rotation.bilan())
        notify.send_document("data/veille/tableau.html", "Tableau de bord : ouvre-le, les 3 meilleures pistes sont en haut.")
        return None
    if c == "MARCHE":                                      # étude de marché hors foot (data/marche.json)
        if from_poller:
            return "📊 Étude lancée." if dispatch_github("MARCHE", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine import marche
        print("marché :", marche.etudier())
        return None
    if c == "VOIX" and len(parts) > 1:                    # VOIX mourinho : voix off longue enregistrée avec la clé gratuite, sons sur la branche voix-mourinho
        nom = parts[1].lower()
        if from_poller:
            return "🎙️ Enregistrement lancé." if dispatch_github(f"VOIX {nom}", False, raw=True) else "❌ Impossible de lancer le workflow."
        from usine.voixoff import enregistrer
        notify.send(enregistrer(nom))
        return None
    if c == "FICHIER" and len(parts) > 1:                 # FICHIER messi : vidéo longue déjà montée, déposée sur la branche envoi-messi
        nom = parts[1].lower()
        if from_poller:
            ok = dispatch_github(f"FICHIER {nom}", False, raw=True)
            return "📤 Envoi de la vidéo lancé." if ok else "❌ Impossible de lancer le workflow."
        from usine.fichier import publier
        notify.send(publier(nom))
        return None
    if c in ("PUBLIER", "PUBLISH"):                       # poste une vidéo restée en kit manuel / échec
        args = [p.lower() for p in parts[1:]]
        force = any(a in ("force", "forcer") for a in args)
        rid = next((a for a in args if a not in ("force", "forcer")), "")
        if from_poller:
            ok = dispatch_github(f"PUBLIER {rid}{' FORCE' if force else ''}".strip(), False, raw=True)
            return "📤 Publication lancée." if ok else "❌ Impossible de lancer le workflow."
        from usine.later import publish_later
        out = publish_later(rid or None, force)
        notify.send(out)
        return None
    test = c == "TEST"
    rest = parts[1:] if test else parts
    if rest and rest[0] == "CONVERSATION" or (rest[:2] and rest[0] in ("LONG", "LONGUE") and rest[1:2] == ["CONVERSATION"]):
        long = rest[0] in ("LONG", "LONGUE")
        sujet = " ".join(rest[2:] if long else rest[1:]) or "CONVERSATION"
        if STOP_FILE.exists():
            STOP_FILE.unlink()
        if from_poller:
            ok = dispatch_github(f"{'TEST ' if test else ''}{'LONG ' if long else ''}CONVERSATION {sujet}".strip(),
                                 False, raw=True)
            return (f"🚀 {'TEST ' if test else ''}CONVERSATION {'longue ' if long else ''}{sujet} : production lancée."
                    if ok else "❌ Impossible de lancer le workflow.")
        from usine.conversation import run_conversation
        run_conversation(sujet if sujet != "CONVERSATION" else "CONVERSATION", test, "long" if long else "short")
        return None
    if rest and rest[0] in ("LONG", "LONGUE"):           # vidéo longue : thème connu OU sujet libre
        kw = " ".join(rest[1:]) or "CURIOSITE"
        if STOP_FILE.exists():
            STOP_FILE.unlink()
        if from_poller:
            ok = dispatch_github(kw, test, long=True)
            return (f"🚀 {'TEST ' if test else ''}LONG {kw} : production lancée (2 h à 4 h)." if ok
                    else "❌ Impossible de lancer le workflow.")
        from usine.long import run_long
        run_long(kw, test)
        return None
    kw = (parts[1] if test and len(parts) > 1 else ("CURIOSITE" if test else c))
    if c == "RETRY":
        kw = "RETRY"
    elif kw not in THEMES and kw != "AUTO":
        return f"Mot-clé inconnu : {kw}\n{HELP}\n(Ajoute-le dans themes.yaml)"
    if STOP_FILE.exists():
        STOP_FILE.unlink()
    if from_poller:
        ok = dispatch_github(kw, test)
        return f"🚀 {'TEST ' if test else ''}{kw} : production lancée." if ok else "❌ Impossible de lancer le workflow."
    from usine.pipeline import run_pipeline
    if kw == "RETRY":
        r = cmd_retry()
        if not r:
            return "Rien à relancer."
        if r.d.get("foot"):
            from usine.foot import run_foot
            run_foot(r.d["keyword"], r.d["test"], resume=r)
        elif r.d.get("conversation"):
            from usine.conversation import run_conversation
            run_conversation(r.d["keyword"], r.d["test"], r.d["conversation"], resume=r)
        elif r.d.get("long"):
            from usine.long import run_long
            run_long(r.d["keyword"], r.d["test"], resume=r)
        else:
            run_pipeline(r.d["keyword"], r.d["test"], resume=r)
    else:
        run_pipeline(kw, test)
    return None


def poll():
    tok, chat = secret("TELEGRAM_BOT_TOKEN"), secret("TELEGRAM_CHAT_ID")
    if not tok:
        print("TELEGRAM_BOT_TOKEN absent")
        return
    st_path = DATA / "telegram.json"
    st = read_json(st_path, {"offset": 0})
    r = requests.get(f"https://api.telegram.org/bot{tok}/getUpdates",
                     params={"offset": st["offset"], "timeout": 0}, timeout=30).json()
    for u in r.get("result", []):
        st["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id")) != str(chat):
            continue  # seuls TES messages sont acceptés
        reply = handle(msg.get("text", ""), from_poller=True)
        if reply:
            notify.send(reply)
    write_json(st_path, st)
    try:
        if not scripts_du_matin():                        # à 9 h : d'abord écrire les scripts, les créneaux au passage suivant
            auto_slots()
    except Exception as e:                                # jamais bloquant pour le poller
        print(f"créneaux auto : {e}")
    try:                                                  # vidéo longue déposée toute montée (data/envois.json)
        from usine.fichier import a_lancer
        nom = a_lancer()
        cmd = f"{'POSTER' if nom and (DATA.parent / 'a_publier' / nom).is_dir() else 'FICHIER'} {nom}"      # Short prêt partout, ou vidéo longue
        if nom and not dispatch_github(cmd, False, raw=True):
            notify.send(f"❌ Envoi « {nom} » : workflow non lancé. Écris {cmd} pour réessayer.")
    except Exception as e:
        print(f"envois : {e}")
    try:                                                  # voix off longue demandée (data/voix.json)
        from usine import voixoff
        for _ in range(3):                                 # plusieurs voix peuvent attendre le même quota
            nom = voixoff.a_lancer()
            if not nom:
                break
            if not dispatch_github(f"VOIX {nom}", False, raw=True):
                print(f"voix {nom} : workflow non lancé, nouvel essai plus tard")
    except Exception as e:
        print(f"voix : {e}")
    try:                                                  # étude de marché demandée (data/marche.json)
        from usine import marche
        if marche.a_lancer() and not dispatch_github("MARCHE", False, raw=True):
            print("étude de marché : workflow non lancé")
    except Exception as e:
        print(f"marché : {e}")
    try:                                                  # Pompon et Pancake : le code YouTube marche-t-il ?
        from usine import youtube_direct
        youtube_direct.surveiller(notify.send)
    except Exception as e:
        print(f"codes YouTube : {e.__class__.__name__}")
    try:                                                  # films 3D dont la voix vient d'arriver
        from usine import film3d
        if (nom := film3d.a_lancer()) and not dispatch_github(f"FILMLONG {nom}", False, raw=True):
            print(f"film {nom} : workflow non lancé")
    except Exception as e:
        print(f"films 3D : {e}")
    try:                                                  # Shorts 3D « Dans cette ville… » des chaînes secondaires
        from usine import ville
        if (ch := ville.a_lancer()) and not dispatch_github(f"VILLE {ch}", False, raw=True):
            print(f"ville {ch} : workflow non lancé")
    except Exception as e:
        print(f"villes : {e}")
    try:                                                  # films 3D longs écrits par l'usine
        from usine import filmauto
        if (ch := filmauto.a_lancer()) and not dispatch_github(f"FILMECRIT {ch}", False, raw=True):
            print(f"film écrit {ch} : workflow non lancé")
    except Exception as e:
        print(f"films écrits : {e}")
    try:                                                  # agents de veille : une fois par jour, après 10 h
        from usine import veille
        if veille.besoin() and dispatch_github("VEILLE", False, raw=True):
            veille.noter_lancement()
    except Exception as e:
        print(f"veille : {e}")
    try:                                                  # posts Instagram en images (carrousels, débats, quiz)
        from usine.posts import passage
        passage()
        from usine.posts_auto import besoin, noter_lancement
        if besoin() and dispatch_github("POSTSAUTO", False, raw=True):       # moins de 3 jours d'avance : on écrit la suite
            noter_lancement()
    except Exception as e:
        print(f"posts Instagram : {e}")
    try:                                                  # commentaires reçus sous nos vidéos : réponse par l'IA dans le grand workflow
        from usine.reponses import besoin as commentaires_neufs
        if commentaires_neufs():
            dispatch_github("REPONSES", False, raw=True)
    except Exception as e:
        print(f"réponses : {e}")
    try:                                                  # répare seul : renvois, créneaux vides, alertes
        from usine.soin import sante
        sante(lambda cmd: dispatch_github(cmd, False, raw=True))
    except Exception as e:
        print(f"soin : {e}")
    try:                                                  # liens des posts programmés / en traitement
        from usine.later import pending_check
        pending_check()
        from usine.soin import memoire
        memoire()
    except Exception as e:                                # jamais bloquant pour le poller
        print(f"suivi des publications : {e}")


def scripts_du_matin() -> bool:
    """1er passage du poller après 9 h (Paris) : lance SCRIPTS, une fois par jour, quand le quota Gemini vient d'être rechargé."""
    from zoneinfo import ZoneInfo
    fc = CFG.get("foot", {})
    if not fc.get("scripts_matin", True) or STOP_FILE.exists():
        return False
    now = dt.datetime.now(ZoneInfo(CFG["publication"].get("fuseau", "Europe/Paris")))
    path = DATA / "scripts.json"
    if not 9 <= now.hour < 12 or (now.hour == 9 and now.minute < 5) or read_json(path, {}).get("jour") == now.date().isoformat():
        return False
    if not dispatch_github("SCRIPTS", False, raw=True):
        return False
    write_json(path, {"jour": now.date().isoformat()})
    return now.hour < 11                                  # trop tard pour attendre : le créneau de 14 h part tout de suite


def auto_slots():
    """5 vidéos par jour sans rien envoyer, en ligne PILE aux heures de foot.creneaux (14h, 18h, 20h, 22h, minuit).
    Le poller (en pratique toutes les 45-140 min) lance la fabrication `avance_min` minutes avant ; la vidéo est ensuite
    programmée sur les 3 plateformes pour l'heure exacte. Un créneau raté de plus de 2 h est abandonné."""
    from zoneinfo import ZoneInfo
    fc = CFG.get("foot", {})
    slots = fc.get("creneaux") or []
    if not slots or STOP_FILE.exists():
        return
    tz = ZoneInfo(CFG["publication"].get("fuseau", "Europe/Paris"))
    now = dt.datetime.now(tz)
    avance = dt.timedelta(minutes=int(fc.get("avance_min", 300)))
    path = DATA / "creneaux.json"
    st = read_json(path, {})
    faits = [k for k in st.get("faits", []) if k >= (now - dt.timedelta(days=3)).strftime("%Y-%m-%d")]
    for jour in (now.date(), now.date() + dt.timedelta(days=1)):
        for hm in slots:
            h, m = (int(x) for x in hm.split(":"))
            t = dt.datetime(jour.year, jour.month, jour.day, h, m, tzinfo=tz)
            cle = t.strftime("%Y-%m-%d %H:%M")
            if cle in faits or now < t - avance:
                continue
            if now - t > dt.timedelta(hours=2):
                faits.append(cle)
                continue
            ok = dispatch_github(f"AUTOFOOT {t.isoformat()}", False, raw=True)
            print(f"créneau {cle} : {'lancé' if ok else 'échec du lancement, nouvel essai au prochain passage'}")
            if ok:
                faits.append(cle)
                st.setdefault("lances", {})[t.isoformat()] = dt.datetime.now(dt.timezone.utc).isoformat()
            st["lances"] = dict(list(st.get("lances", {}).items())[-20:])
            write_json(path, {**st, "faits": faits})
            return                                        # un créneau par passage
    # analyse longue YouTube : foot_long.creneaux, ex. {2: "18:30", 6: "17:30"} (0 = lundi … 6 = dimanche)
    lg = CFG.get("foot_long", {})
    for jour in (now.date(), now.date() + dt.timedelta(days=1)):
        hm = (lg.get("creneaux") or {}).get(jour.weekday())
        if not hm:
            continue
        h, m = (int(x) for x in hm.split(":"))
        t = dt.datetime(jour.year, jour.month, jour.day, h, m, tzinfo=tz)
        cle = "long " + t.strftime("%Y-%m-%d %H:%M")
        if cle in st.get("longs", []) or now < t - dt.timedelta(hours=float(lg.get("avance_h", 20))) or now > t:
            continue
        if dispatch_github(f"AUTOLONG {t.isoformat()}", False, raw=True):
            st["longs"] = (st.get("longs", []) + [cle])[-12:]
        break
    write_json(path, {**st, "faits": faits})


def _watchdog(argv):
    """Garde-fou : un run ne peut plus rester figé des heures.
    - toutes les 15 min, la pile Python est écrite dans le log GitHub (on voit où ça bloque) ;
    - au-delà de la limite (shorts 95 min, long 330 min), message Telegram puis arrêt propre du run."""
    import faulthandler
    import threading
    import time as _t
    faulthandler.dump_traceback_later(int(CFG.get("garde_fou", {}).get("pile_toutes_les_s", 900)), repeat=True)
    g = CFG.get("garde_fou", {})
    limite = g.get("long_min", 330) if any("LONG" in a.upper() or a.upper() == "ANALYSE" for a in argv[:2]) else g.get("court_min", 95)
    debut = _t.time()

    def stop():
        etape = "?"
        try:
            last = all_runs()[-1]
            etape = f"{last['keyword']} — étape {last.get('step')}"
        except Exception:
            pass
        try:
            notify.send(f"⛔ {' '.join(argv)} arrêté après {int((_t.time() - debut) / 60)} min ({etape}). "
                        "Rien n'a été publié par ce run. Renvoie la commande pour réessayer.")
        finally:
            faulthandler.dump_traceback(all_threads=True)
            os._exit(3)

    t = threading.Timer(limite * 60, stop)
    t.daemon = True
    t.start()


def main(argv):
    if not argv:
        print(HELP)
        return
    if argv[0] == "poll":
        poll()
    elif argv[0] == "refresh-ig-token":
        from usine.publish import refresh_instagram_token
        t = refresh_instagram_token()
        if t:
            subprocess.run(["gh", "secret", "set", "IG_ACCESS_TOKEN", "--body", t], check=True)
            print("Jeton Instagram renouvelé")
    else:
        argv = " ".join(argv).split()
        if argv[0].upper() not in ("STATUS", "STATS", "BUDGET", "STOP", "START"):
            _watchdog(argv)
            if os.environ.get("GITHUB_ACTIONS"):          # un fichier modifié hors de data/ ne doit plus jamais empêcher d'enregistrer l'état
                subprocess.run(["git", "config", "rebase.autoStash", "true"], cwd=DATA.parent)
            try:                                          # signaux forts remesurés à chaque passage, au plus toutes les 5 h (1 unité YouTube)
                if os.environ.get("GITHUB_ACTIONS") and os.environ.get("YOUTUBE_API_KEY"):
                    from usine import notify
                    from usine.veille import antennes, signaux
                    signaux.rapide()
                    antennes.veiller(notify.send)
            except Exception as e:
                print(f"suivi rapide : {e.__class__.__name__}")
        out = handle(" ".join(argv))
        if out:
            print(out)
            if argv[0].upper() in ("STATUS", "STATS", "BUDGET", "STOP", "START"):
                notify.send(out)


if __name__ == "__main__":
    main(sys.argv[1:])
