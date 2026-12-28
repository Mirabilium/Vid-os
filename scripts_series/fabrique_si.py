"""Série « What If » : duels et règles absurdes, courts et compris en 1 seconde (28/12/2026 : sous 1 000 vues, refaire pareil marche 2 fois sur 100 ;
changer pour plus court + connu + un duel ou une règle bizarre, 13 fois sur 100. Étude Tested for Creators, 1 359 chaînes).
python3 scripts_series/fabrique_si.py -> scripts_series/what_if.json + textes français dans fr/textes.json"""
import json
import os
ICI = os.path.dirname(os.path.abspath(__file__))
exec(open(ICI + "/fabrique.py", encoding="utf-8").read().split("dave=[")[0])
J = lambda id, x, m, s, vers=None, act="debout", peau="mate", ch="noir", **k: P(id, x, vers, act, m=m, s=s, peau=peau, ch=ch, **k)  # noqa: E731
me = lambda id, x, vers=None, act="debout", **k: J(id, x, "#8fc3ea", "#1b1f2a", vers, act, peau="claire", ch="brun", **k)  # noqa: E731
cr = lambda id, x, vers=None, act="debout", **k: J(id, x, "#b3202c", "#1f6b43", vers, act, peau="mate", ch="noir", **k)  # noqa: E731
ba = lambda id, x, vers=None, act="debout", **k: J(id, x, "#8c1f4b", "#1f3f8c", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
pub = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f08a24", "#1b1f2a", vers, act, peau=k.pop("peau", "claire"), ch=k.pop("ch", "gris"), **k)  # noqa: E731
go = lambda id, x, vers=None, act="garde", **k: J(id, x, "#3fb950", "#1b1f2a", vers, act, peau=k.pop("peau", "foncee"), **k)  # noqa: E731
go2 = lambda id, x, vers=None, act="garde", **k: J(id, x, "#f2d024", "#1b1f2a", vers, act, peau="claire", ch="blond", **k)  # noqa: E731
ro = lambda id, x, vers=None, act="debout", **k: J(id, x, "#c4202e", "#f4f0e6", vers, act, peau=k.pop("peau", "foncee"), **k)  # noqa: E731
bl = lambda id, x, vers=None, act="debout", **k: J(id, x, "#2a56b0", "#f4f0e6", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
MEV, CRV = dict(peau="claire", cheveux="brun", maillot="#8fc3ea", barbe=True), dict(peau="mate", cheveux="noir", maillot="#b3202c", barbe=False)
ROV, COV = dict(peau="foncee", cheveux="noir", maillot="#c4202e", barbe=False), dict(peau="claire", cheveux="gris", maillot="#1b1f2a", barbe=True)
co = lambda x, vers=None, act="debout", **k: P("co", x, vers, act, m="#1b1f2a", s="#1b1f2a", peau="claire", ch="gris", **k)  # noqa: E731

def onze(f, x0, x1, act="debout", n=10):
    """Le reste de l'équipe, sur deux rangs derrière la vedette : « onze » se voit au lieu de se dire."""
    c = (n + 1) // 2
    return [f(f"{x0}{i}", round(x0 + (x1 - x0) * ((i % c) + (.5 if i >= c else .15)) / c, 3), act=act, prof=.30 if i < c else .50, t=1.4) for i in range(n)]


L = [
 dict(id="si-messi", titre="11 Messis vs 11 Ronaldos", petit="11 against 11", grand="Messis vs Ronaldos", question="Who wins? 👇", desc="Eleven Messis, eleven Ronaldos, one problem.", tags=["#messi", "#ronaldo", "#football"],
  var=dict(tiktok=dict(petit="11 vs 11", grand="Messi or Ronaldo"), instagram=dict(petit="One match", grand="No goalkeepers")),
  plans=[
   px("Eleven Messis against eleven Ronaldos.", "stade", [me("a", .39, prof=.8), cr("c", .61, act="dispute", prof=.8), *onze(me, .02, .47), *onze(cr, .54, .99, "dispute")], eff="impact"),
   px("Corner. Eleven Ronaldos jump. One-nil.", "stade", [cr("a", .5, act="saute", prof=.8), *onze(cr, .1, .92, "saute")], True, B([.5, .6]), "impact"),
   px("Messi, to Messi, to Messi. One-all.", "stade", [me("a", .2), me("b", .5), me("c", .8, act="celebre")], None, B([.2, .7], [.8, .7], .1), "impact"),
   px("Free kick. All eleven Ronaldos want to take it.", "stade", [cr("a", .5, act="dispute", prof=.8), *onze(cr, .1, .92, "dispute")], eff="impact"),
   gp("They're still arguing.", "stade", CRV, "colere"),
   px("The Messis score again. Nobody celebrates. They're all too shy.", "stade", [me("a", .5, prof=.8), *onze(me, .1, .92)]),
   px("Then both teams notice something.", "stade", [me("a", .25, .4, "court"), cr("b", .75, .6, "court")], True),
   px("Nobody wants to go in goal.", "stade", [me("a", .22), cr("b", .78)], True, eff="impact"),
   tx("Final score.", "47-47", "*WHO WINS?*")],
  fr=dict(titre="11 Messi contre 11 Ronaldo", petit="11 contre 11", grand="Messi ou Ronaldo", question="Qui gagne ?", lignes={"8": ["47-47", "*QUI GAGNE ?*"]}, textes=[
   "Onze Messi contre onze Ronaldo.", "Corner. Onze Ronaldo sautent. Un zéro.", "Messi, pour Messi, pour Messi. Un partout.", "Coup franc. Les onze Ronaldo veulent le tirer.", "Ils discutent encore.", "Les Messi marquent encore. Personne ne le fête. Trop timides.", "Puis les deux équipes remarquent un truc.", "Personne ne veut aller dans les buts.", "Score final."])),
 dict(id="si-but", titre="Score a Goal, Go Home", petit="One strange rule", grand="Score = you leave", question="Would your team win? 👇", desc="In this league, scoring is the worst thing you can do.", tags=["#football", "#soccer", "#sundayleague"],
  var=dict(tiktok=dict(petit="You score", grand="You're out"), instagram=dict(petit="New rule", grand="Don't score")),
  plans=[
   px("In this league, if you score, you go home.", "stade", [ro("a", .5, .9, "court"), R(.3)], True, eff="impact"),
   px("The Reds start fast. Three goals.", "stade", [ro("a", .5, act="celebre"), ro("b", .28, act="celebre"), ro("c", .72, act="celebre")], eff="impact"),
   px("So now they're eight. And their three best players are on the bus.", "rue_nuit", [ro("a", .3, act="triste"), ro("b", .5, act="triste"), ro("c", .7, act="triste")]),
   gp("The other coach smiles. He told his team not to shoot.", "stade", COV, "sourire"),
   px("The Reds can't stop. Four. Five. Six.", "stade", [ro("a", .5, act="tir", prof=.8), bl("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   px("Ten-nil. One player left. The goalkeeper.", "stade_nuit", [go("k", .5, prof=.3)], True, eff="impact"),
   px("Eleven against one.", "stade_nuit", [go("k", .5, prof=.02), bl("a", .5, prof=.8), *[bl(f"b{i}", round(.06 + i * .098, 3), prof=.45 + .12 * (i % 2), t=1.6) for i in range(10)]], True),
   px("He kicks it away. As far as he can. It bounces. It goes in.", "stade_nuit", [go("k", .5, act="tir", prof=.8)], True, B([.5, .8]), "impact"),
   tx("Eleven-nil. No players. They lose.", "11-0", "*DEFEAT*")],
  fr=dict(titre="Tu marques, tu rentres chez toi", petit="Tu marques", grand="Tu sors", question="Ton équipe gagnerait ?", lignes={"8": ["11-0", "*DÉFAITE*"]}, textes=[
   "Dans ce championnat, si tu marques, tu rentres chez toi.", "Les Rouges partent fort. Trois buts.", "Donc ils sont huit. Et leurs trois meilleurs joueurs sont dans le bus.", "L'autre coach sourit. Il a dit à ses joueurs de ne pas tirer.", "Les Rouges n'arrivent pas à s'arrêter. Quatre. Cinq. Six.", "Dix zéro. Il reste un joueur. Le gardien.", "Onze contre un.", "Il dégage. Le plus loin possible. Ça rebondit. Ça rentre.", "Onze zéro. Plus de joueurs. Ils ont perdu."])),
 dict(id="si-dave", titre="Big Dave vs Messi. Five Penalties.", petit="Big Dave vs Messi", grand="5 penalties", question="Did he save it? 👇", desc="Five penalties. One of them is now a legend at the pub.", tags=["#messi", "#goalkeeper", "#sundayleague"],
  var=dict(tiktok=dict(petit="Sunday keeper", grand="Against Messi"), instagram=dict(petit="Tag your keeper", grand="Dave vs Messi")),
  plans=[
   px("Messi against our Sunday league goalkeeper. Five penalties.", "stade", [me("a", .5, prof=.95), D(.5, act="garde", prof=.2)], True, eff="impact"),
   px("One. Top corner. Dave is still tying his laces.", "stade", [me("a", .5, act="tir", prof=.95), D(.42, act="triste", prof=.2)], True, B([.5, .95]), "impact"),
   px("Two. Dave dives. The ball went in a while ago.", "stade", [me("a", .2), D(.5, .2, "tombe", prof=.2)], True, eff="impact"),
   px("Three. Dave closes his eyes. Goal.", "stade", [me("a", .5, act="tir", prof=.95), D(.5, act="garde", prof=.2)], True, B([.5, .95]), "impact"),
   gp("Four. Dave tells him about his knee.", "stade", DV, "triste"),
   px("Messi listens. He nods. Then he scores.", "stade", [me("a", .4, act="celebre"), D(.65, act="triste")], True),
   px("Five. Dave slips over before the shot.", "stade", [me("a", .5, prof=.95), D(.5, .56, "tombe", prof=.2)], True, eff="impact"),
   gp("Messi laughs so much, he hits the post.", "stade", MEV, "sourire"),
   ob(px("Dave's been telling people he saved it. For nine years.", "vestiaire", [D(.36, act="celebre"), C(.8, act="triste")], eff="impact"), ("trophee", .58, .6))],
  fr=dict(titre="Big Dave contre Messi. Cinq penalties.", petit="Gardien du dimanche", grand="Contre Messi", question="Il l'a arrêté, ou pas ?", textes=[
   "Messi contre notre gardien du dimanche. Cinq penalties.", "Un. Lucarne. Dave fait encore ses lacets.", "Deux. Dave plonge. Le ballon est rentré depuis longtemps.", "Trois. Dave ferme les yeux. But.", "Quatre. Dave lui parle de son genou.", "Messi écoute. Il hoche la tête. Puis il marque.", "Cinq. Dave glisse avant le tir.", "Messi rit tellement qu'il tape le poteau.", "Dave raconte à tout le monde qu'il l'a arrêté. Depuis neuf ans."])),
 dict(id="si-silence", titre="Nobody Is Allowed to Speak", petit="One strange rule", grand="No talking", question="How long would you last? 👇", desc="In this league, one word costs you a goal.", tags=["#football", "#soccer", "#sundayleague"],
  var=dict(tiktok=dict(petit="One word", grand="One goal against"), instagram=dict(petit="Tag the shouter", grand="No talking")),
  plans=[
   px("In this league, every word you say is a goal against you.", "stade", [ro("a", .3), bl("b", .7), R(.5)], eff="impact"),
   px("Ten minutes. Total silence. Nil-nil.", "stade", [ro("a", .3, .5, "court"), bl("b", .7, .5, "court")]),
   px("A cross comes in. Two players go for it. Nobody shouts.", "stade", [ro("a", .3, .47, "court"), ro("b", .7, .53, "court")], True, eff="impact"),
   px("They both go to hospital.", "stade", [ro("a", .36, act="tombe"), ro("b", .64, act="tombe")], eff="impact"),
   px("Last minute. The striker is alone. In front of an empty goal.", "stade_nuit", [ro("a", .5, prof=.7)], True),
   gp("He misses.", "stade_nuit", ROV, "choc"),
   gp("And his coach has been quiet for ninety minutes.", "stade_nuit", COV, "colere"),
   px("He says forty-six words.", "stade_nuit", [co(.5, act="garde"), ro("a", .2, act="triste"), ro("b", .8, act="triste")], eff="impact"),
   tx("Final score.", "0-46", "*WORTH IT*")],
  fr=dict(titre="Interdit de parler", petit="Un mot", grand="Un but contre toi", question="Tu tiens combien de temps ?", lignes={"8": ["0-46", "*AUCUN REGRET*"]}, textes=[
   "Dans ce championnat, chaque mot que tu dis est un but contre toi.", "Dix minutes. Silence total. Zéro zéro.", "Un centre arrive. Deux joueurs y vont. Personne ne crie.", "Ils finissent tous les deux à l'hôpital.", "Dernière minute. L'attaquant est seul. Devant le but vide.", "Il rate.", "Et son coach se tait depuis quatre-vingt-dix minutes.", "Il dit quarante-six mots.", "Score final."])),
 dict(id="si-pub", titre="Prime Barcelona vs 11 Guys From the Pub", petit="Prime Barcelona", grand="vs 11 pub players", question="Would your team score one? 👇", desc="They only needed one goal. Not to win. To talk about.", tags=["#barcelona", "#sundayleague", "#football"],
  var=dict(tiktok=dict(petit="Your mates", grand="Prime Barcelona"), instagram=dict(petit="Your team", grand="Prime Barcelona")),
  plans=[
   px("Barcelona, at their best. Against eleven guys from the pub.", "stade", [ba("a", .39, prof=.8), pub("c", .61, act="dispute", prof=.8), *onze(ba, .02, .47), *onze(lambda i, x, **k: pub(i, x, ch=["gris", "chauve", "roux"][int(x * 97) % 3], **k), .54, .99)], eff="impact"),
   px("After eight minutes, it's five-nil.", "stade", [ba("a", .5, act="celebre"), pub("c", .8, act="triste")], eff="impact"),
   px("The pub haven't touched the ball. Gary touched the referee.", "stade", [pub("c", .4, ch="chauve"), R(.56, act="triste")]),
   px("Half-time. Nineteen-nil.", "vestiaire", [pub("c", .24, act="triste"), pub("d", .5, act="triste", ch="chauve"), pub("e", .78, act="triste", ch="roux")]),
   px("Then it rains. The pitch turns to mud. The ball stops moving.", "pluie", [ba("a", .3, act="triste"), ba("b", .7, act="triste")], eff="impact"),
   gp("Gary knows this pitch. He plays here every Sunday.", "pluie", dict(peau="claire", cheveux="chauve", maillot="#f08a24", barbe=True), "determine"),
   px("Long ball. Elbow. Knee. Goal.", "pluie", [pub("c", .5, act="tir", prof=.6, ch="chauve"), ba("k", .5, .3, "tombe", prof=.2)], True, B([.5, .6]), "impact"),
   tx("Final score.", "34-1", "*THEY WON*"),
   px("Nobody at the pub remembers the thirty-four.", "vestiaire", [pub("c", .5, act="celebre", ch="chauve"), pub("d", .26, act="celebre"), pub("e", .74, act="celebre", ch="roux")], eff="impact")],
  fr=dict(titre="Le grand Barça contre 11 gars du bar", petit="Tes potes", grand="Contre le grand Barça", question="Ton équipe en mettrait un ?", lignes={"7": ["34-1", "*ILS ONT GAGNÉ*"]}, textes=[
   "Le grand Barça. Contre onze gars du bar.", "Après huit minutes, ça fait cinq zéro.", "Le bar n'a pas touché le ballon. Gary a touché l'arbitre.", "Mi-temps. Dix-neuf zéro.", "Puis il pleut. Le terrain devient de la boue. Le ballon n'avance plus.", "Gary connaît ce terrain. Il y joue tous les dimanches.", "Long ballon. Coude. Genou. But.", "Score final.", "Au bar, personne ne se souvient des trente-quatre."])),
 dict(id="si-gardiens", titre="11 Goalkeepers vs 11 Strikers", petit="11 against 11", grand="Keepers vs strikers", question="Who wins? 👇", desc="Eleven people who only save. Eleven who never defend.", tags=["#goalkeeper", "#striker", "#football"],
  var=dict(tiktok=dict(petit="Only keepers", grand="Only strikers"), instagram=dict(petit="Tag your keeper", grand="11 keepers")),
  plans=[
   px("Eleven goalkeepers against eleven strikers.", "stade", [go("a", .39, prof=.8), ro("c", .61, act="dispute", prof=.8), *onze(go, .02, .47, "garde"), *onze(ro, .54, .99, "dispute")], eff="impact"),
   px("The strikers shoot. Saved. Again. Saved. By four of them.", "stade", [go("a", .2, .4, "tombe", prof=.2), go("b", .5, prof=.2), go("c", .8, .6, "tombe", prof=.2), ro("s", .5, act="tir", prof=.9)], True, B([.5, .9], [.5, .3]), "impact"),
   px("Eighty shots. Nil-nil.", "stade", [ro("a", .5, act="dispute", prof=.8), *onze(ro, .1, .92, "dispute")]),
   px("Then the goalkeepers get the ball. And they all look at each other.", "stade", [go("a", .25), go("b", .5), go("c", .75)], None, None, "impact"),
   gp("Nobody's ever told them what happens next.", "stade", dict(peau="foncee", cheveux="noir", maillot="#3fb950", barbe=False), "choc"),
   px("So one of them kicks it. Long.", "stade", [go("a", .5, act="tir", prof=.8)], None, B([.5, .8], [.5, .05]), "impact"),
   px("Eleven strikers watch it go over their heads. Nobody runs back.", "stade", [ro("a", .5, prof=.8), *onze(ro, .1, .92)]),
   px("It rolls in. One-nil.", "stade_nuit", [go("a", .28, act="celebre"), go("b", .72, act="celebre")], True, B([.5, .8]), "impact"),
   gp("The strikers blame the midfield. They don't have one.", "stade_nuit", ROV, "colere")],
  fr=dict(titre="11 gardiens contre 11 attaquants", petit="Que des gardiens", grand="Que des attaquants", question="Qui gagne ?", textes=[
   "Onze gardiens contre onze attaquants.", "Les attaquants tirent. Arrêté. Encore. Arrêté. Par quatre gardiens.", "Quatre-vingts tirs. Zéro zéro.", "Puis les gardiens ont le ballon. Et ils se regardent tous.", "Personne ne leur a jamais dit la suite.", "Alors un gardien dégage. Très loin.", "Onze attaquants regardent passer le ballon. Personne ne revient défendre.", "Ça roule. Ça rentre. Un zéro.", "Les attaquants accusent le milieu. Ils n'en ont pas."])),
 dict(id="si-arbitre", titre="You Can Substitute the Referee", petit="One strange rule", grand="Sub the referee", question="Which minute do you change him? 👇", desc="In this league, both teams can change the referee. Once.", tags=["#referee", "#football", "#sundayleague"],
  var=dict(tiktok=dict(petit="Bad referee", grand="Change him"), instagram=dict(petit="Finally", grand="Sub the referee")),
  plans=[
   px("In this league, you can substitute the referee.", "stade", [R(.5, .85, "court"), co(.2)], eff="impact"),
   px("Four minutes. Penalty for the Blues. The Reds change him.", "stade", [R(.4), ro("a", .16, act="triste"), bl("b", .8, act="celebre")], eff="impact"),
   px("New referee. No penalty. The Blues change him too.", "stade", [P("r2", .5, m="#e8e6df", s="#111111", peau="claire", ch="blond"), bl("b", .8, act="triste")], eff="impact"),
   px("Now nobody wants the job. So they ask someone in the crowd.", "stade", [ro("a", .25), bl("b", .75)]),
   gp("It's the striker's mum.", "stade", dict(peau="foncee", cheveux="gris", maillot="#c98bd0", barbe=False), "neutre"),
   px("Her son dives in the box. She walks over. Slowly.", "stade", [ro("a", .65, act="tombe"), P("mum", .2, .45, "court", m="#c98bd0", s="#3a2f4a", peau="foncee", ch="gris")], eff="impact"),
   ob(px("Red card. And he's washing up tonight.", "stade", [P("mum", .4, m="#c98bd0", s="#3a2f4a", peau="foncee", ch="gris"), ro("a", .75, act="triste")], eff="impact"), ("rouge", .56, .5)),
   px("Nobody complained. For the first time in history.", "stade_nuit", [ro("a", .2), ro("b", .38), bl("c", .62), bl("d", .8)], eff="impact")],
  fr=dict(titre="On peut remplacer l'arbitre", petit="Mauvais arbitre", grand="Change-le", question="Tu le changes à quelle minute ?", textes=[
   "Dans ce championnat, on peut remplacer l'arbitre.", "Quatrième minute. Penalty pour les Bleus. Les Rouges le changent.", "Nouvel arbitre. Pas de penalty. Les Bleus le changent aussi.", "Maintenant, personne ne veut siffler. On demande à quelqu'un dans le public.", "C'est la mère de l'attaquant.", "Son fils plonge dans la surface. Elle arrive. Lentement.", "Carton rouge. Et ce soir, il fait la vaisselle.", "Personne n'a râlé. Pour la première fois de l'histoire."])),
]
for e in L:
    if e["id"] in ("si-messi", "si-pub", "si-gardiens"):
        e["plans"][0]["duel"] = True          # caméra sur les deux camps (render3d/foot.js cadrePixel)
if __name__ == "__main__":
    E = [dict(id=e["id"], titre=e["titre"], petit=e["petit"], grand=e["grand"], plans=e["plans"], question=e["question"], description=e["desc"], hashtags=e["tags"], variantes=e["var"]) for e in L]
    json.dump(dict(nom="What If", sigle="What If", format="DELIRE", type_accroche="serie_what_if", episodes=E), open(ICI + "/what_if.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    p = ICI + "/fr/textes.json"
    brut = open(p, encoding="utf-8").read()
    T = json.loads(brut)
    T.update({e["id"]: e["fr"] for e in L})
    json.dump(T, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1 if brut.startswith('{\n "') else 2)
    for e in L:
        assert len(e["fr"]["textes"]) == len(e["plans"]), e["id"]
        print(e["id"], sum(len(x["texte"].split()) for x in e["plans"]), "mots,", len(e["plans"]), "plans, fr", sum(len(x.split()) for x in e["fr"]["textes"]))
