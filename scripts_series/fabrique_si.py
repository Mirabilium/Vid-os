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


def foule(x0, x1, act="debout"):
    """Cent enfants : trois rangs de petits, assez serrés pour que l'image dise « trop »."""
    return [ro(f"e{i}", round(x0 + (x1 - x0) * ((i % 9) + (i // 9) * .33) / 9, 3), act=act, prof=[.12, .34, .58][i // 9], t=1.0, peau=["foncee", "mate", "claire"][i % 3], ch=["noir", "brun", "blond", "roux"][i % 4]) for i in range(27)]


def but(p, t):
    """But géant (règle « le but grandit »)."""
    p["but"] = dict(p.get("but") or {}, x=.5, taille=t)
    return p


mb = lambda id, x, vers=None, act="debout", **k: J(id, x, "#22316f", "#f4f0e6", vers, act, peau="foncee", ch="noir", **k)  # noqa: E731
dv = lambda id, x, vers=None, act="debout", **k: J(id, x, "#3fb950", "#1b1f2a", vers, act, peau="claire", ch="roux", **k)  # noqa: E731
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
 dict(id="si-but", titre="Score a Goal, Go Home", petit="One strange rule", grand="Score = you leave", question="Invent the next rule 👇", desc="In this league, scoring is the worst thing you can do.", tags=["#football", "#soccer", "#sundayleague"],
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
  fr=dict(titre="Tu marques, tu rentres chez toi", petit="Tu marques", grand="Tu sors", question="Invente la prochaine règle", lignes={"8": ["11-0", "*DÉFAITE*"]}, textes=[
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
 dict(id="si-silence", titre="Nobody Is Allowed to Speak", petit="One strange rule", grand="No talking", question="Invent the next rule 👇", desc="In this league, one word costs you a goal.", tags=["#football", "#soccer", "#sundayleague"],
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
  fr=dict(titre="Interdit de parler", petit="Un mot", grand="Un but contre toi", question="Invente la prochaine règle", lignes={"8": ["0-46", "*AUCUN REGRET*"]}, textes=[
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
 dict(id="si-arbitre", titre="You Can Substitute the Referee", petit="One strange rule", grand="Sub the referee", question="Invent the next rule 👇", desc="In this league, both teams can change the referee. Once.", tags=["#referee", "#football", "#sundayleague"],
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
  fr=dict(titre="On peut remplacer l'arbitre", petit="Mauvais arbitre", grand="Change-le", question="Invente la prochaine règle", textes=[
   "Dans ce championnat, on peut remplacer l'arbitre.", "Quatrième minute. Penalty pour les Bleus. Les Rouges le changent.", "Nouvel arbitre. Pas de penalty. Les Bleus le changent aussi.", "Maintenant, personne ne veut siffler. On demande à quelqu'un dans le public.", "C'est la mère de l'attaquant.", "Son fils plonge dans la surface. Elle arrive. Lentement.", "Carton rouge. Et ce soir, il fait la vaisselle.", "Personne n'a râlé. Pour la première fois de l'histoire."])),
 # --- 2e lot (28/12/2026 au soir) : 40 % seulement des gens restent à la 1re image, donc une image absurde comprise sans le son
 dict(id="si-enfants", titre="11 Pros vs 100 Kids", petit="11 pros", grand="vs 100 kids", rester="One kid is crying", question="Who wins? 👇", desc="Eleven professionals. One hundred seven-year-olds. No plan.", tags=["#football", "#kids", "#soccer"],
  var=dict(tiktok=dict(petit="11 pros", grand="100 kids"), instagram=dict(petit="Tag a coach", grand="100 kids")),
  plans=[
   px("Eleven professionals against one hundred kids.", "stade", [bl("a", .32, prof=.8), ro("c", .66, act="dispute", prof=.85, t=1.8), *foule(.05, .98)], eff="impact"),
   px("Kick-off. All one hundred run after the ball.", "stade", [bl("a", .5, .3, "court", prof=.8), *foule(.05, .98, "court")], eff="impact"),
   px("Nobody can see the ball. Nobody can see the referee.", "stade", [bl("a", .5, act="triste", prof=.3), *foule(.02, .98, "saute")]),
   px("The pros still score. Five times. They feel terrible.", "stade", [bl("a", .3, act="triste"), bl("b", .5, act="triste"), bl("c", .7, act="triste")], True),
   gp("Because one kid is crying.", "stade", dict(peau="mate", cheveux="noir", maillot="#c4202e", barbe=False), "pleure"),
   px("So the goalkeeper lets one in.", "stade", [ro("c", .5, act="tir", prof=.85, t=1.8), go("k", .5, .25, "tombe", prof=.2)], True, B([.5, .85]), "impact"),
   px("Then another kid cries. And another. Ninety-nine of them.", "stade", [go("k", .5, act="triste", prof=.4), *foule(.02, .98)], True, eff="impact"),
   tx("Final score.", "5-100", "*BEST DAY EVER*")],
  fr=dict(titre="11 pros contre 100 enfants", petit="11 pros", grand="Contre 100 enfants", rester="Un petit se met à pleurer", question="Qui gagne ?", lignes={"7": ["5-100", "*MEILLEUR JOUR*"]}, textes=[
   "Onze pros contre cent enfants.", "Coup d'envoi. Les cent courent après le ballon.", "Plus personne ne voit le ballon. Plus personne ne voit l'arbitre.", "Les pros marquent quand même. Cinq fois. Ils s'en veulent.", "Parce qu'un petit pleure.", "Alors le gardien en laisse passer un.", "Puis un autre petit pleure. Et un autre. Quatre-vingt-dix-neuf.", "Score final."])),
 dict(id="si-ajoute", titre="Messi vs 5 Defenders. Then 10. Then 40.", petit="Messi vs 5", grand="Then vs 40", rester="Look behind them", question="Who should we test next? 👇", desc="Every time he beats them, we add more.", tags=["#messi", "#football", "#soccer"],
  var=dict(tiktok=dict(petit="Messi vs 5", grand="Then 40"), instagram=dict(petit="One Messi", grand="40 defenders")),
  plans=[
   px("Messi against five defenders. Every goal, we add five more.", "stade", [me("a", .22, prof=.8), ro("c", .6, prof=.8), *onze(ro, .5, .99, n=4)], eff="impact"),
   px("Five. Easy. Goal.", "stade", [me("a", .5, act="tir", prof=.85), go("k", .5, .3, "tombe", prof=.2)], True, B([.5, .85]), "impact"),
   px("Ten. He needs four seconds.", "stade", [me("a", .2, .8, "court", prof=.85), *onze(ro, .1, .95, "dispute")], eff="impact"),
   px("Twenty. They stand in a circle. He goes under someone's legs.", "stade", [me("a", .5, .85, "court", prof=.7), *onze(ro, .02, .98, n=16)]),
   gp("Forty. That's a wall of people. He stops. He smiles.", "stade_nuit", MEV, "sourire"),
   px("All forty of them are looking at him.", "stade_nuit", [me("a", .5, prof=.9), *onze(ro, .02, .98, n=18)], eff="impact"),
   px("So he passes to the guy next to him.", "stade_nuit", [me("a", .25, act="tir", prof=.8), me("b", .78, act="celebre", prof=.8)], None, B([.25, .8], [.78, .8], .1), "impact"),
   px("Nobody was marking him. Nobody ever is.", "stade_nuit", [me("b", .5, act="tir", prof=.8)], True, B([.5, .8]), "impact")],
  fr=dict(titre="Messi contre 5 défenseurs. Puis 10. Puis 40.", petit="Messi contre 5", grand="Puis contre 40", rester="Regarde derrière eux", question="On teste qui après ?", textes=[
   "Messi contre cinq défenseurs. À chaque but, on en ajoute cinq.", "Cinq. Facile. But.", "Dix. Il lui faut quatre secondes.", "Vingt. Ils font un cercle. Il passe entre les jambes d'un gars.", "Quarante. C'est un mur. Il s'arrête. Il sourit.", "Les quarante le regardent.", "Alors il fait la passe à son pote d'à côté.", "Personne ne le marquait. Personne ne le marque jamais."])),
 dict(id="si-passe", titre="Ronaldo Is Not Allowed to Shoot", petit="Ronaldo", grand="Can't shoot", rester="Minute 90 is chaos", question="Does that goal count? 👇", desc="One rule. Ninety minutes. One very difficult evening.", tags=["#ronaldo", "#cr7", "#football"],
  var=dict(tiktok=dict(petit="Ronaldo", grand="No shooting"), instagram=dict(petit="Ronaldo", grand="Only passes")),
  plans=[
   px("In this match, Ronaldo isn't allowed to shoot.", "stade", [cr("a", .5, act="dispute", prof=.85), R(.8)], True, eff="impact"),
   px("Minute one. Open goal. He passes. It hurts.", "stade", [cr("a", .5, act="tir", prof=.8), cr("b", .85, prof=.8)], True, B([.5, .8], [.85, .8], .1), "impact"),
   px("Minute thirty. Free kick. The whole stadium stands up.", "stade", [cr("a", .5, prof=.95), *onze(bl, .2, .85, n=6)], True, eff="impact"),
   px("Five steps back. Deep breath. Tiny little pass.", "stade", [cr("a", .3, act="tir", prof=.85), cr("b", .62, prof=.8)], None, B([.3, .85], [.62, .8], .1)),
   gp("His teammates have never touched the ball this much.", "stade", ROV, "choc"),
   px("Last minute. Nil-nil. A clearance hits him on the back.", "stade_nuit", [cr("a", .5, prof=.6), bl("d", .5, act="tir", prof=.95)], True, B([.5, .95], [.5, .6], .1), "impact"),
   px("It goes in.", "stade_nuit", [cr("a", .5, act="saute", prof=.8), go("k", .5, .25, "tombe", prof=.2)], True, B([.5, .7]), "impact"),
   px("Not a shot, says the referee. He's already celebrating.", "stade_nuit", [cr("a", .35, act="celebre", prof=.85), R(.72)], True, eff="impact")],
  fr=dict(titre="Ronaldo n'a pas le droit de tirer", petit="Ronaldo", grand="Interdit de tirer", rester="La 90e est folle", question="Le but compte ?", textes=[
   "Dans ce match, Ronaldo n'a pas le droit de tirer.", "Première minute. But vide. Il fait la passe. Ça fait mal.", "Trentième. Coup franc. Tout le stade se lève.", "Cinq pas en arrière. Grande respiration. Toute petite passe.", "Ses coéquipiers n'ont jamais autant touché le ballon.", "Dernière minute. Zéro zéro. Un dégagement lui tape dans le dos.", "Ça rentre.", "Ce n'est pas un tir, dit l'arbitre. Lui, il fête déjà."])),
 dict(id="si-cage", titre="The Goal Gets Bigger Every Minute", petit="One strange rule", grand="The goal grows", rester="Look at minute 90", question="What rule should we try next? 👇", desc="By the end, it's harder to miss. Almost.", tags=["#football", "#goalkeeper", "#soccer"],
  var=dict(tiktok=dict(petit="Every minute", grand="The goal grows"), instagram=dict(petit="Tag your keeper", grand="The goal grows")),
  plans=[
   but(px("In this league, the goal gets bigger every minute.", "stade", [go("k", .5, prof=.3)], True, eff="impact"), 1.9),
   but(px("Minute five. Normal goal. Great save.", "stade", [go("k", .5, .7, "tombe", prof=.2), ro("a", .5, act="tir", prof=.9)], True, B([.5, .9]), "impact"), 1),
   but(px("Minute thirty. The keeper needs a run-up to dive.", "stade", [go("k", .15, .8, "court", prof=.3)], True), 1.8),
   but(px("Minute sixty. He asks for a second keeper. Then a bike.", "stade", [go("k", .4, act="dispute", prof=.4), R(.72)], True, eff="impact"), 2.3),
   but(px("Minute ninety. The goal is as wide as the pitch.", "stade_nuit", [go("k", .5, act="triste", prof=.2, t=1.8)], True, eff="impact"), 3),
   but(px("Still nil-nil. The striker is alone. Two metres out.", "stade_nuit", [ro("a", .5, prof=.8), go("k", .12, act="triste", prof=.2, t=1.8)], True, eff="impact"), 3),
   gp("Over the bar.", "stade_nuit", ROV, "choc"),
   px("They still talk about him. Every single minute.", "stade_nuit", [ro("a", .5, act="triste"), go("k", .75, act="celebre")], eff="impact")],
  fr=dict(titre="Le but grandit à chaque minute", petit="Chaque minute", grand="Le but grandit", rester="Attends la 90e", question="On teste quelle règle après ?", textes=[
   "Dans ce championnat, le but grandit à chaque minute.", "Cinquième minute. But normal. Grosse parade.", "Trentième. Le gardien prend de l'élan pour plonger.", "Soixantième. Il demande un deuxième gardien. Puis un vélo.", "Quatre-vingt-dixième. Le but fait la largeur du terrain.", "Toujours zéro zéro. L'attaquant est seul. À deux mètres.", "Au-dessus.", "On parle encore de lui. À chaque minute."])),
 dict(id="si-maman", titre="The Match Ends When a Mum Calls", petit="One strange rule", grand="Mum calls = over", rester="89th minute...", question="Would your mum call? 👇", desc="Three-nil up. Eighty-ninth minute. Dinner's ready.", tags=["#football", "#sundayleague", "#mum"],
  var=dict(tiktok=dict(petit="Your mum calls", grand="You lose"), instagram=dict(petit="Tag your mum", grand="Mum calls = over")),
  plans=[
   ob(px("In this league, if your mum calls, your team loses.", "stade", [ro("a", .32, act="dispute", prof=.8), R(.8, prof=.4)], eff="impact"), ("telephone", .62, .8)),
   px("The Reds are three-nil up. It's perfect.", "stade", [ro("a", .5, act="celebre"), ro("b", .28, act="celebre"), ro("c", .72, act="celebre")], eff="impact"),
   px("Eighty-ninth minute. The other coach smiles.", "stade_nuit", [co(.5)]),
   gp("He's got the mums' numbers.", "stade_nuit", COV, "sourire"),
   ob(px("A phone rings. Nobody moves. Eleven players check their socks.", "stade_nuit", [ro("a", .32, act="triste", prof=.8), *onze(ro, .1, .95, "triste")], eff="impact"), ("telephone", .64, .8)),
   gp("It's the goalkeeper's. Dinner's ready.", "stade_nuit", dict(peau="foncee", cheveux="noir", maillot="#3fb950", barbe=False), "choc"),
   px("Three-nil up. They lose. He goes home.", "rue_nuit", [go("k", .3, .7, "court")], eff="impact"),
   px("It was lasagne. He says it was worth it.", "chambre", [go("k", .5, act="celebre")], eff="impact")],
  fr=dict(titre="Si ta mère appelle, ton équipe perd", petit="Ta mère appelle", grand="Ton équipe perd", rester="89e minute...", question="Ta mère, elle appelle ?", textes=[
   "Dans ce championnat, si ta mère appelle, ton équipe perd.", "Les Rouges mènent trois zéro. Tout va bien.", "Quatre-vingt-neuvième. L'autre coach sourit.", "Il a le numéro des mamans.", "Un téléphone sonne. Personne ne bouge. Onze joueurs regardent leurs chaussettes.", "C'est celui du gardien. C'est prêt, à table.", "Ils menaient trois zéro. Ils perdent. Il rentre.", "C'étaient des lasagnes. Il dit que ça valait le coup."])),
 dict(id="si-marche", titre="Nobody Is Allowed to Run", petit="One strange rule", grand="No running", rester="Gary gets a phone call", question="Your turn: invent a rule 👇", desc="Finally, a league for the rest of us.", tags=["#football", "#sundayleague", "#soccer"],
  var=dict(tiktok=dict(petit="No running", grand="Gary's league"), instagram=dict(petit="Tag a slow mate", grand="No running")),
  plans=[
   px("In this league, running is a red card.", "stade", [ro("a", .5, .9, "court", prof=.85), R(.25, prof=.6)], eff="impact"),
   ob(px("Minute one. The fastest player in the world is sent off.", "stade", [R(.3), ro("a", .75, act="dispute")], eff="impact"), ("rouge", .48, .5)),
   px("Minute two. So is everybody else under thirty.", "stade", [ro("a", .25, act="triste"), bl("b", .5, act="triste"), ro("c", .75, act="triste")]),
   px("Only one player keeps going. Gary. From the pub.", "stade", [pub("g", .5, ch="chauve", prof=.85)], True, eff="impact"),
   gp("Gary hasn't run since 2009.", "stade", dict(peau="claire", cheveux="chauve", maillot="#f08a24", barbe=True), "determine"),
   px("He walks past everybody. He walks into the box. He scores.", "stade", [pub("g", .5, act="tir", ch="chauve", prof=.85), go("k", .5, .3, "tombe", prof=.2)], True, B([.5, .85]), "impact"),
   ob(px("The next day, his phone rings. A giant club. Eighty million.", "vestiaire", [pub("g", .35, act="saute", ch="chauve")], eff="impact"), ("telephone", .68, .7)),
   px("He failed the medical. On the stairs.", "vestiaire", [pub("g", .5, act="tombe", ch="chauve")], eff="impact")],
  fr=dict(titre="Interdit de courir", petit="Tu cours", grand="Carton rouge", rester="Le téléphone va sonner", question="À toi : invente une règle", textes=[
   "Dans ce championnat, courir, c'est carton rouge.", "Première minute. Le joueur le plus rapide du monde est expulsé.", "Deuxième minute. Tous les moins de trente ans aussi.", "Il n'en reste qu'un. Gary. Du bar.", "Gary n'a pas couru depuis 2009.", "Il dépasse tout le monde en marchant. Il entre dans la surface. Il marque.", "Le lendemain, son téléphone sonne. Un club géant. Quatre-vingts millions.", "Il a raté la visite médicale. Dans l'escalier."])),
 dict(id="si-daves", titre="1 Mbappé vs 11 Big Daves", petit="1 Mbappé", grand="vs 11 Big Daves", rester="Dave has a plan", question="Is this legal? 👇", desc="Speed against eleven very slow men with one idea.", tags=["#mbappe", "#sundayleague", "#football"],
  var=dict(tiktok=dict(petit="1 Mbappé", grand="11 Daves"), instagram=dict(petit="Speed", grand="vs 11 Daves")),
  plans=[
   px("One Mbappé against eleven Big Daves.", "stade", [mb("a", .26, prof=.8), D(.62, act="dispute", prof=.8), *onze(dv, .5, .99, "dispute")], eff="impact"),
   px("Kick-off. One-nil. The Daves haven't turned round yet.", "stade", [mb("a", .5, act="tir", prof=.85), D(.8, act="debout", prof=.9)], True, B([.5, .85]), "impact"),
   px("Ten-nil. Two Daves are lying down. Nobody touched them.", "stade", [mb("a", .5, act="celebre"), D(.2, act="tombe"), dv("d2", .8, act="tombe", t=2)], eff="impact"),
   ob(px("Half-time. Eleven sandwiches. One idea.", "vestiaire", [D(.35)], eff="impact"), ("sandwich", .66, .65)),
   px("They all lie down. In the goal. On top of each other.", "stade", [dv(f"d{i}", x, act="tombe", prof=pr, t=2.1) for i, (x, pr) in enumerate([(.34, .16), (.54, .16), (.72, .16), (.3, .05), (.5, .05), (.68, .05), (.42, -.06), (.62, -.06)])] , True, eff="impact"),
   px("Mbappé shoots. It hits a Dave. He shoots again. Another Dave.", "stade", [mb("a", .5, act="tir", prof=.9), dv("d1", .36, act="tombe", prof=.1, t=1.7), dv("d2", .62, act="tombe", prof=.1, t=1.7)], True, B([.5, .9], [.5, .4]), "impact"),
   gp("There is no hole. It's all Dave.", "stade", dict(peau="foncee", cheveux="noir", maillot="#22316f", barbe=False), "choc"),
   tx("Second half score.", "0-0", "*UNBEATEN*")],
  fr=dict(titre="1 Mbappé contre 11 Big Dave", petit="1 Mbappé", grand="Contre 11 Big Dave", rester="Dave a une idée", question="C'est légal, ça ?", lignes={"7": ["0-0", "*INVAINCUS*"]}, textes=[
   "Un Mbappé contre onze Big Dave.", "Coup d'envoi. Un zéro. Les Dave ne se sont pas encore retournés.", "Dix zéro. Deux Dave sont par terre. Personne ne les a touchés.", "Mi-temps. Onze sandwichs. Une idée.", "Ils s'allongent tous. Dans le but. Les uns sur les autres.", "Mbappé tire. Ça tape un Dave. Il retire. Encore un Dave.", "Il n'y a pas de trou. Il n'y a que du Dave.", "Score de la deuxième mi-temps."])),
 dict(id="si-vote", titre="The Fans Vote on Every Decision", petit="One strange rule", grand="Fans decide", rester="One away fan is left", question="What rule do we try next? 👇", desc="Sixty thousand referees. All of them from the same city.", tags=["#football", "#referee", "#var"],
  var=dict(tiktok=dict(petit="60,000 fans", grand="They decide"), instagram=dict(petit="No more VAR", grand="Fans decide")),
  plans=[
   px("In this league, there's no referee. The fans vote.", "stade", [ro("a", .3, act="dispute", prof=.8), bl("b", .7, act="dispute", prof=.8), *onze(ro, .05, .95, "saute", n=8)], eff="impact"),
   px("Minute one. A Blue player breathes. Vote. Red card.", "stade", [bl("b", .5, act="dispute")], eff="impact"),
   px("Minute five. Penalty for the Reds. Nobody knows why.", "stade", [ro("a", .5, act="celebre", prof=.85), go("k", .5, act="triste", prof=.2)], True, eff="impact"),
   px("Half-time. The Blues have three players left. And one fan.", "stade", [bl("a", .25, act="triste"), bl("b", .5, act="triste"), bl("c", .75, act="triste")]),
   gp("The Reds feel bad. So they let that one fan vote alone.", "stade", ROV, "triste"),
   px("Penalty for the Blues. Then another. Then twenty more.", "stade_nuit", [bl("b", .5, act="tir", prof=.85), ro("k", .5, .3, "tombe", prof=.2)], True, B([.5, .85]), "impact"),
   px("Then he gives himself a contract.", "stade_nuit", [P("fan", .35, act="celebre", m="#2a56b0", s="#3a3f4a", peau="claire", ch="roux"), bl("b", .7)], eff="impact"),
   px("Four years. Number ten.", "vestiaire", [P("fan", .5, act="celebre", m="#2a56b0", s="#f4f0e6", peau="claire", ch="roux")], eff="impact")],
  fr=dict(titre="Les supporters votent chaque décision", petit="Plus d'arbitre", grand="Le public décide", rester="Il reste un supporter", question="On teste ta règle ?", textes=[
   "Dans ce championnat, il n'y a pas d'arbitre. Le public vote.", "Première minute. Un Bleu respire. Vote. Carton rouge.", "Cinquième minute. Penalty pour les Rouges. Personne ne sait pourquoi.", "Mi-temps. Il reste trois joueurs aux Bleus. Et un supporter.", "Les Rouges ont des remords. Alors ils laissent ce supporter voter seul.", "Penalty pour les Bleus. Puis un autre. Puis vingt autres.", "Puis il se donne un contrat.", "Quatre ans. Numéro dix."])),
]
for e in L:
    if e["id"] in ("si-messi", "si-pub", "si-gardiens", "si-ajoute", "si-daves"):
        e["plans"][0]["duel"] = True          # caméra sur les deux camps (render3d/foot.js cadrePixel)
if __name__ == "__main__":
    avant = {e["id"]: e.get("rester", "") for e in json.load(open(ICI + "/what_if.json", encoding="utf-8"))["episodes"]}      # 3e accroche déjà écrite : gardée
    E = [dict(id=e["id"], rester=e.get("rester") or avant.get(e["id"], ""), titre=e["titre"], petit=e["petit"], grand=e["grand"], plans=e["plans"], question=e["question"], description=e["desc"], hashtags=e["tags"], variantes=e["var"]) for e in L]
    json.dump(dict(nom="What If", sigle="What If", format="DELIRE", type_accroche="serie_what_if", episodes=E), open(ICI + "/what_if.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    p = ICI + "/fr/textes.json"
    brut = open(p, encoding="utf-8").read()
    T = json.loads(brut)
    T.update({e["id"]: {"rester": T.get(e["id"], {}).get("rester", ""), **e["fr"]} for e in L})
    json.dump(T, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1 if brut.startswith('{\n "') else 2)
    for e in L:
        assert len(e["fr"]["textes"]) == len(e["plans"]), e["id"]
        print(e["id"], sum(len(x["texte"].split()) for x in e["plans"]), "mots,", len(e["plans"]), "plans, fr", sum(len(x.split()) for x in e["fr"]["textes"]))
