"""Série « One Match » : histoires vraies d'environ une minute (28/12/2026 : 17 des 23 Shorts qui explosent dans la niche durent plus de 60 s).
python3 scripts_series/fabrique_minute.py  -> scripts_series/one_match.json + textes français dans fr/textes.json"""
import json
import os
ICI = os.path.dirname(os.path.abspath(__file__))
exec(open(ICI + "/fabrique.py", encoding="utf-8").read().split("dave=[")[0])          # mêmes raccourcis de dessin que les autres séries
V = lambda peau, ch, m, barbe=False: dict(peau=peau, cheveux=ch, maillot=m, barbe=barbe)  # noqa: E731
J = lambda id, x, m, s, vers=None, act="debout", peau="mate", ch="noir", **k: P(id, x, vers, act, m=m, s=s, peau=peau, ch=ch, **k)  # noqa: E731
bar = lambda id, x, vers=None, act="debout", **k: J(id, x, "#2347a5", "#f1c93b", vers, act, peau="tres_foncee", **k)  # noqa: E731
gre = lambda id, x, vers=None, act="debout", **k: J(id, x, "#c4202e", "#2f8f4e", vers, act, peau="foncee", **k)  # noqa: E731
ita = lambda id, x, vers=None, act="debout", **k: J(id, x, "#2a6bd0", "#ffffff", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
urs = lambda id, x, vers=None, act="debout", **k: J(id, x, "#c4202e", "#ffffff", vers, act, peau="claire", ch=k.pop("ch", "blond"), **k)  # noqa: E731
arb = lambda x, vers=None, act="debout", id="ref", **k: J(id, x, "#1b1d26", "#1b1d26", vers, act, peau="claire", ch=k.pop("ch", "gris"), **k)  # noqa: E731
arg = lambda id, x, vers=None, act="debout", **k: J(id, x, "#8fc3ea", "#1b1f2a", vers, act, **k)  # noqa: E731
ang = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f4f0e6", "#1b2a5a", vers, act, peau="claire", ch=k.pop("ch", "blond"), **k)  # noqa: E731
rfa = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f4f0e6", "#15171f", vers, act, peau="claire", ch=k.pop("ch", "blond"), **k)  # noqa: E731
aut = lambda id, x, vers=None, act="debout", **k: J(id, x, "#d2323c", "#ffffff", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
alg = lambda id, x, vers=None, act="debout", **k: J(id, x, "#2f9e5b", "#ffffff", vers, act, **k)  # noqa: E731
zai = lambda id, x, vers=None, act="debout", **k: J(id, x, "#2f9e5b", "#f1c93b", vers, act, peau="tres_foncee", **k)  # noqa: E731
bre = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f1d021", "#2a56b0", vers, act, **k)  # noqa: E731
soe = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f4f0e6", "#2a56b0", vers, act, peau="foncee", **k)  # noqa: E731
ade = lambda id, x, vers=None, act="debout", **k: J(id, x, "#2f9e5b", "#f4f0e6", vers, act, peau="foncee", **k)  # noqa: E731
sam = lambda id, x, vers=None, act="debout", **k: J(id, x, "#22336e", "#c4202e", vers, act, peau="mate", **k)  # noqa: E731
aus = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f1c93b", "#1f6b43", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
cha = lambda id, x, vers=None, act="debout", **k: J(id, x, "#c4202e", "#f4f0e6", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
hud = lambda id, x, vers=None, act="debout", **k: J(id, x, "#5b9bdc", "#f4f0e6", vers, act, peau="claire", ch=k.pop("ch", "blond"), **k)  # noqa: E731
liv = lambda id, x, vers=None, act="debout", **k: J(id, x, "#c4202e", "#c4202e", vers, act, peau="claire", ch=k.pop("ch", "brun"), **k)  # noqa: E731
mil = lambda id, x, vers=None, act="debout", **k: J(id, x, "#f4f0e6", "#f4f0e6", vers, act, peau="claire", ch=k.pop("ch", "noir"), **k)  # noqa: E731
ZV, AV, RVN = V("tres_foncee", "noir", "#2f9e5b"), V("mate", "noir", "#8fc3ea"), V("claire", "gris", "#1b1d26")

L = [
 dict(id="match-barbade", titre="They Scored an Own Goal on Purpose. To Win.", petit="On purpose", grand="Own goal to win", question="Genius or cheating? 👇",
  desc="Barbados v Grenada, 27 January 1994. The strangest three minutes in football.", tags=["#football", "#soccer", "#barbados", "#footballstory"],
  var=dict(tiktok=dict(petit="Wrong net", grand="On purpose"), instagram=dict(petit="One strange rule", grand="Two goals to defend")),
  src=["https://en.wikipedia.org/wiki/Barbados_4%E2%80%932_Grenada_(1994_Caribbean_Cup_qualification)", "https://www.snopes.com/sports/soccer/barbados.asp", "https://www.planetfootball.com/nostalgia/when-barbados-grenada-both-tried-to-score-deliberate-own-goals"],
  faits=["27 January 1994, Caribbean Cup qualifying: Barbados had to beat Grenada by two goals", "A golden goal in extra time counted double", "Barbados led 2-0, Grenada scored in the 83rd minute", "In the 87th minute Barbados scored an own goal on purpose: 2-2", "Grenada then tried to score in either net; Barbados defended both", "Barbados won in extra time, 4-2", "Grenada's manager said the person who made the rule must be a candidate for a madhouse"],
  plans=[
   px("They scored an own goal. On purpose. To win.", "stade", [bar("d", .5, act="tir", prof=.6), bar("k", .3, act="debout", prof=.2)], True, B([.5, .6]), "impact"),
   px("1994. Caribbean Cup. Barbados must beat Grenada by two goals.", "stade", [bar("d", .32), gre("g", .68)]),
   tx("And there's one strange rule. A golden goal in extra time counts double.", "GOLDEN GOAL", "*= 2 GOALS*"),
   px("Barbados go two-nil up. Perfect.", "stade", [bar("d", .5, act="celebre"), bar("e", .28, act="celebre")], True, eff="impact"),
   px("Then, minute eighty-three. Grenada score. Two-one.", "stade", [gre("g", .5, act="tir", prof=.8), bar("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   gp("Now Barbados are going out.", "stade", V("tres_foncee", "noir", "#2347a5"), "choc"),
   px("They need one more goal. They attack. Nothing.", "stade", [gre("g", .2, act="garde"), gre("h", .4, act="garde"), gre("i", .6, act="garde"), gre("j", .8, act="garde")], True),
   gp("Then somebody does the maths.", "stade", V("tres_foncee", "noir", "#2347a5"), "determine"),
   tx("If it ends two-all, there's extra time. And there, one goal counts double.", "2-2 =", "*EXTRA TIME*"),
   px("So a defender turns around. And shoots into his own net.", "stade", [bar("d", .5, act="tir", prof=.6), bar("k", .3, prof=.2)], True, B([.5, .6]), "impact"),
   px("Now any goal sends Grenada through. At either end.", "stade", [gre("g", .3, .7, "court"), gre("h", .7, .3, "court")], None, eff="impact"),
   px("So for three minutes, Barbados defend both goals.", "stade", [bar("d", .22, act="garde"), bar("e", .78, act="garde"), gre("g", .5, act="triste")], True),
   px("Extra time. Barbados score. It counts double.", "stade_nuit", [bar("d", .5, act="tir", prof=.8), gre("k", .5, .72, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   gp("Grenada's coach said whoever made that rule belonged in a madhouse.", "stade_nuit", V("foncee", "gris", "#1b1f2a", True), "colere"),
   px("Barbados went through.", "stade_nuit", [bar("d", .5, act="celebre"), bar("e", .26, act="celebre"), bar("f", .74, act="celebre")], eff="impact")],
  fr=dict(titre="Ils marquent contre leur camp. Exprès.", petit="Le mauvais but", grand="C'était exprès", question="Génie ou triche ?", lignes={"2": ["BUT EN OR", "*= 2 BUTS*"], "8": ["2-2 =", "*PROLONGATION*"]}, textes=[
   "Ils marquent contre leur camp. Exprès. Pour gagner.", "1994. Coupe des Caraïbes. La Barbade doit battre la Grenade de deux buts.", "Et il y a une règle bizarre. En prolongation, un but en or compte double.", "La Barbade mène deux zéro. Parfait.",
   "Puis, quatre-vingt-troisième. La Grenade marque. Deux un.", "Là, la Barbade est éliminée.", "Il faut encore un but. Ils attaquent. Rien.", "Alors quelqu'un fait le calcul.", "À deux partout, il y a prolongation. Et là, un but compte double.",
   "Donc un défenseur se retourne. Et tire dans son propre but.", "Maintenant, n'importe quel but qualifie la Grenade. Des deux côtés.", "Pendant trois minutes, la Barbade défend les deux buts.", "Prolongation. La Barbade marque. Ça compte double.", "Pour le coach de la Grenade, l'inventeur de la règle est bon pour l'asile.", "La Barbade est passée."])),
 dict(id="match-piece", titre="A Coin Decided the Euro Semi-Final", petit="Euro semi-final", grand="Heads or tails", question="Coin or penalties? 👇",
  desc="Italy v Soviet Union, 5 June 1968. No winner after 120 minutes. No penalties either.", tags=["#italy", "#euro", "#football", "#footballhistory"],
  var=dict(tiktok=dict(petit="No penalties yet", grand="Just a coin"), instagram=dict(petit="70,000 people", grand="Waiting for a coin")),
  src=["https://www.uefa.com/news/newsid=1760720.html", "https://www.irishtimes.com/sport/soccer/international/euro-moments-tails-the-call-as-italy-reach-68-final-via-bizarre-coin-toss-1.2634824", "https://www.flashscore.com/news/football-euro-euro-rewind-catenaccio-and-coin-toss-see-italy-to-home-glory/Sr9FvIXb/"],
  faits=["5 June 1968, Naples: Italy 0-0 Soviet Union after extra time, about 70,000 people", "Rivera was injured early, Italy were down to ten men", "Domenghini hit the post near the end of extra time", "There was no penalty shoot-out in the rules yet", "Facchetti went down to the dressing rooms with the Soviet captain; the referee pulled out an old coin; he called tails", "He ran back up; his celebration told the crowd", "Italy won the final after a replay", "Penalty shoot-outs came two years later"],
  plans=[
   ob(px("A place in the Euro final. Decided by a coin.", "vestiaire", [arb(.40)], eff="impact"), ("piece", .56, .62)),
   px("Naples, 1968. Italy against the Soviet Union.", "stade_nuit", [ita("a", .32), urs("b", .68)]),
   px("Italy lose a player early. They finish with ten men.", "stade_nuit", [ita("a", .5, act="tombe"), ita("c", .25, act="triste")]),
   px("Ninety minutes. Nil-nil.", "pluie", [ita("a", .35, .6, "court"), urs("b", .65, .4, "court")]),
   px("Extra time. Italy hit the post. Still nil-nil.", "pluie", [ita("a", .5, act="tir", prof=.8), urs("k", .5, .7, "tombe", prof=.2)], True, B([.5, .8], [.27, .2]), "impact"),
   tx("Today you'd have penalties. In 1968, they're not in the rules.", "PENALTIES?", "*NOT YET*"),
   px("So the referee calls the two captains. And they leave the pitch.", "stade_nuit", [arb(.5, .8, "court"), ita("a", .3, .62, "court"), urs("b", .15, .45, "court")]),
   ob(px("Down in the dressing room, he takes out an old coin.", "vestiaire", [arb(.36), ita("a", .16), urs("b", .88)], eff="impact"), ("piece", .62, .55)),
   gp("Facchetti, Italy's captain, picks tails.", "vestiaire", V("claire", "brun", "#2a6bd0"), "determine"),
   px("Upstairs, seventy thousand people are waiting. Nobody can see.", "stade_nuit", [ita("c", .3, act="triste"), urs("d", .7, act="triste")]),
   px("Then Facchetti comes running back up the stairs.", "stade_nuit", [ita("a", .3, .62, "court")], eff="impact"),
   gp("He's celebrating. That's how the stadium finds out.", "stade_nuit", V("claire", "brun", "#2a6bd0"), "sourire"),
   ob(px("Italy go to the final. And they win the Euro.", "stade_nuit", [ita("a", .38, act="celebre"), ita("c", .16, act="celebre")], eff="impact"), ("trophee", .72, .6)),
   px("Two years later, football had penalty shoot-outs.", "stade", [ang("a", .5, act="tir", prof=.9), arb(.5, .3, "tombe", id="k", prof=.2)], True, B([.5, .9]))],
  fr=dict(titre="Une pièce a décidé d'une demi-finale d'Euro", petit="Pas encore de penalties", grand="Juste une pièce", question="La pièce ou les penalties ?", lignes={"5": ["PENALTIES ?", "*PAS ENCORE*"]}, textes=[
   "Une place en finale d'Euro. Décidée par une pièce.", "Naples, 1968. L'Italie contre l'Union soviétique.", "L'Italie perd un joueur très tôt. Elle finit à dix.", "Quatre-vingt-dix minutes. Zéro zéro.", "Prolongation. L'Italie touche le poteau. Toujours zéro zéro.",
   "Aujourd'hui, il y aurait les penalties. En 1968, ce n'est pas dans les règles.", "Alors l'arbitre appelle les deux capitaines. Et ils quittent le terrain.", "Dans le vestiaire, il sort une vieille pièce.", "Facchetti, le capitaine italien, choisit pile.", "En haut, soixante-dix mille personnes attendent. Personne ne voit rien.",
   "Et puis Facchetti remonte les escaliers en courant.", "Il fait la fête. C'est comme ça que le stade l'apprend.", "L'Italie va en finale. Et elle gagne l'Euro.", "Deux ans plus tard, le foot avait les tirs au but."])),
 dict(id="match-cartons", titre="Red Cards Exist Because of a Traffic Light", petit="Before red cards", grand="He won't leave", question="Worst red card ever? 👇",
  desc="England v Argentina, Wembley, 1966. One captain, one referee, no common language.", tags=["#england", "#argentina", "#worldcup", "#football"],
  var=dict(tiktok=dict(petit="Sent off", grand="He stays"), instagram=dict(petit="Every red card", grand="Started here")),
  src=["https://inside.fifa.com/news/1966-world-cup-gripping-tales-and-inspirational-traffic-lights-2812820", "https://www.smithsonianmag.com/history/brief-history-dating-180951915/", "https://www.lcfc.com/news/amp/2997176", "https://www.taipeitimes.com/News/sport/archives/2026/07/13/2003860658"],
  faits=["World Cup quarter-final 1966: England v Argentina at Wembley", "Referee Kreitlein sent off captain Rattín after 35 minutes; he spoke no Spanish, Rattín no German; they argued for several minutes", "Ken Aston, head of the referees, had to persuade him to go", "Rattín sat on the red carpet reserved for the Queen", "Driving home, Aston stopped at a traffic light on Kensington High Street: yellow, take it easy; red, stop, you're off", "Cards were used at the 1970 World Cup"],
  plans=[
   ob(px("Red cards exist because of a traffic light.", "rue_nuit", [arb(.40)], eff="impact"), ("rouge", .56, .62)),
   px("Wembley, 1966. England against Argentina. World Cup quarter-final.", "stade", [ang("a", .3), arg("b", .7)]),
   px("After thirty-five minutes, the referee sends off Argentina's captain.", "stade", [arb(.35), arg("b", .66)], eff="impact"),
   gp("But Antonio Rattín doesn't move.", "stade", AV, "colere"),
   tx("The referee speaks no Spanish. Rattín speaks no German. And cards don't exist.", "NO CARDS.", "*NO SPANISH.*"),
   px("So they argue. For several minutes. In two languages.", "stade", [arb(.38), arg("b", .62), arg("c", .84, act="triste")]),
   px("The boss of all the referees has to come down to the pitch.", "stade", [arb(.2, .5, "court", id="ast", ch="brun"), arg("b", .72)]),
   gp("His name is Ken Aston. Rattín finally leaves.", "stade", V("claire", "brun", "#1b1d26"), "determine"),
   px("And sits down on the red carpet. The Queen's.", "stade", [arg("b", .5, act="triste", prof=.7)], eff="impact"),
   ob(px("After the match, Aston drives through London.", "rue_nuit", [], eff="zoom"), ("voiture", .5, .65)),
   ob(px("The traffic light goes yellow. Then red.", "rue_nuit", [arb(.2, id="ast", ch="brun")], eff="impact"), ("jaune", .5, .5), ("rouge", .78, .5)),
   gp("Yellow, take it easy. Red, stop, you're off.", "rue_nuit", V("claire", "brun", "#1b1d26"), "sourire"),
   ob(px("Everybody understands that. In every language.", "stade", [arb(.4), ang("a", .16), arg("b", .88)]), ("rouge", .62, .5)),
   px("Four years later, the World Cup had cards.", "stade", [arb(.4), bre("a", .7, act="triste")], eff="impact")],
  fr=dict(titre="Le carton rouge vient d'un feu rouge", petit="Expulsé", grand="Il reste là", question="Le pire carton rouge ?", lignes={"4": ["PAS DE CARTONS.", "*PAS D'ESPAGNOL.*"]}, textes=[
   "Le carton rouge existe grâce à un feu rouge.", "Wembley, 1966. Angleterre Argentine. Quart de finale du Mondial.", "Trente-cinquième minute. L'arbitre expulse le capitaine argentin.", "Mais Antonio Rattín ne bouge pas.", "L'arbitre ne parle pas espagnol. Rattín ne parle pas allemand. Et les cartons n'existent pas.",
   "Alors ils se disputent. Plusieurs minutes. En deux langues.", "Le chef de tous les arbitres doit descendre sur la pelouse.", "Il s'appelle Ken Aston. Rattín finit par sortir.", "Et il s'assoit sur le tapis rouge. Celui de la Reine.", "Après le match, Aston roule dans Londres.", "Le feu passe à l'orange. Puis au rouge.", "Jaune, on se calme. Rouge, stop, tu sors.", "Tout le monde comprend ça. Dans toutes les langues.", "Quatre ans plus tard, le Mondial avait des cartons."])),
 dict(id="match-gijon", titre="The World Cup Match Where Both Teams Stopped Playing", petit="World Cup 1982", grand="They stop playing", question="Would you keep playing? 👇",
  desc="West Germany v Austria, 25 June 1982. The reason the last group games kick off together.", tags=["#worldcup", "#algeria", "#germany", "#footballhistory"],
  var=dict(tiktok=dict(petit="Both teams", grand="Stop playing"), instagram=dict(petit="The rule we have", grand="Because of this")),
  src=["https://en.wikipedia.org/wiki/Disgrace_of_Gij%C3%B3n", "https://www.irishtimes.com/sport/soccer/international/world-cup-moments-1982-s-disgrace-of-gijon-1.3479123", "https://www.dawn.com/news/1114543"],
  faits=["Algeria beat West Germany 2-1, lost 2-0 to Austria and beat Chile 3-2", "West Germany v Austria was played the day after Algeria's last match", "A 1-0 or 2-0 German win sent both teams through", "Hrubesch scored in the 10th minute", "Algerian fans waved banknotes at the players", "Algeria complained to FIFA, the result stood", "Since 1986 the last group games kick off at the same time"],
  plans=[
   px("Two teams stop playing. In a World Cup match.", "stade", [rfa("a", .42), aut("b", .60)], eff="impact"),
   px("Spain, 1982. Algeria have just shocked the world. They beat West Germany.", "stade", [alg("a", .4, act="celebre"), alg("b", .2, act="celebre"), rfa("c", .78, act="triste")]),
   px("They finish the group with two wins.", "stade", [alg("a", .5, act="celebre"), alg("b", .28, act="celebre")], eff="impact"),
   px("But Germany and Austria play the next day. They know every result.", "stade", [rfa("a", .3), aut("b", .7)]),
   tx("One-nil to Germany, and both go through. Algeria go home.", "1-0 =", "*BOTH THROUGH*"),
   px("Minute ten. Germany score. One-nil.", "stade", [rfa("a", .5, act="tir", prof=.8), aut("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   gp("And then, football stops.", "stade", V("claire", "brun", "#d2323c"), "neutre"),
   px("They pass it sideways. They pass it back. For eighty minutes.", "stade", [rfa("a", .2), rfa("b", .5), rfa("c", .8)], None, B([.2, .6], [.8, .6], .2)),
   gp("In the stands, the Algerian fans understand.", "stade", V("mate", "noir", "#2f9e5b", True), "colere"),
   ob(px("They wave banknotes at the players.", "stade", [alg("a", .3, act="celebre"), alg("b", .54, act="celebre")], eff="impact"), ("papier", .78, .5)),
   px("Full-time. One-nil. Both teams go through.", "stade", [rfa("a", .35), aut("b", .62)]),
   px("Algeria are out. They complain. The result stands.", "stade_nuit", [alg("a", .5, act="triste"), alg("b", .25, act="triste")]),
   px("But since then, the last two group games start at the same time.", "stade_nuit", [ang("a", .22), arg("b", .42), bre("c", .62), rfa("d", .82)]),
   gp("When you're watching two matches at once, that's for Algeria.", "stade_nuit", V("mate", "noir", "#2f9e5b", True), "sourire")],
  fr=dict(titre="Le match où les deux équipes arrêtent de jouer", petit="Les deux équipes", grand="Arrêtent de jouer", question="Tu aurais continué à jouer ?", lignes={"4": ["1-0 =", "*LES DEUX PASSENT*"]}, textes=[
   "Deux équipes arrêtent de jouer. En pleine Coupe du monde.", "Espagne, 1982. L'Algérie choque le monde. Elle bat l'Allemagne de l'Ouest.", "Elle finit la poule avec deux victoires.", "Mais l'Allemagne et l'Autriche jouent le lendemain. Elles connaissent tous les résultats.", "Un zéro pour l'Allemagne, et les deux passent. L'Algérie rentre chez elle.", "Dixième minute. L'Allemagne marque. Un zéro.", "Et là, le foot s'arrête.",
   "Passe sur le côté. Passe en arrière. Pendant quatre-vingts minutes.", "En tribune, les supporters algériens ont compris.", "Ils agitent des billets de banque.", "Fin du match. Un zéro. Les deux équipes passent.", "L'Algérie est éliminée. Elle réclame. Le résultat ne change pas.", "Mais depuis, les deux derniers matchs de poule commencent en même temps.", "Quand tu regardes deux matchs à la fois, c'est pour l'Algérie."])),
 dict(id="match-zaire", titre="Everybody Laughed at Him. He Knew Exactly What He Was Doing.", petit="Brazil's free kick", grand="He kicks it away", question="Did you know this story? 👇",
  desc="Mwepu Ilunga, Zaire v Brazil, World Cup 1974. The free kick everybody got wrong.", tags=["#worldcup", "#brazil", "#congo", "#footballstory"],
  var=dict(tiktok=dict(petit="The world laughed", grand="He had a reason"), instagram=dict(petit="Everyone laughed", grand="Nobody asked why")),
  src=["https://africa.espn.com/football/story/_/id/37370095/mwepu-ilunga-explains-zaire-dismal-1974-campaign", "https://www.vice.com/en/article/throwback-thursday-the-bizarre-tragedy-of-zaires-world-cup-debut/", "https://www.history.co.uk/article/the-dark-story-of-zaires-9-nil-defeat-in-the-1974-world-cup", "https://en.wikipedia.org/wiki/Mwepu_Ilunga"],
  faits=["World Cup 1974, Zaire v Brazil: Mwepu Ilunga ran out of the wall and kicked the ball away before the free kick", "He was cautioned", "Zaire were the first sub-Saharan African team at a World Cup and the African champions", "Players learned they would not be paid; they lost 9-0 to Yugoslavia", "Ilunga said presidential guards came to threaten them: lose 4-0 to Brazil and nobody goes home", "He told L'Équipe he wanted a red card", "Brazil won 3-0"],
  plans=[
   px("Brazil have a free kick. And this man runs out and kicks it away.", "stade", [zai("a", .55, .4, "court"), bre("b", .22)], None, B([.4, .6], [.8, .1]), "impact"),
   gp("For years, the whole world laughed at him.", "stade", ZV, "neutre"),
   px("On TV, they said he didn't know the rules.", "stade", [zai("a", .5), bre("b", .2), bre("c", .8)]),
   px("His name was Mwepu Ilunga. And his team were champions of Africa.", "stade", [zai("a", .5, act="celebre"), zai("b", .26, act="celebre"), zai("c", .74, act="celebre")], eff="impact"),
   px("Zaire. World Cup 1974. The first Black African team ever to play there.", "stade", [zai("a", .5), zai("b", .28), zai("c", .72)]),
   px("Then the players find out. They won't be paid.", "vestiaire", [zai("a", .5, act="triste"), zai("b", .24, act="triste"), zai("c", .78, act="triste")]),
   px("They lose nine-nil to Yugoslavia.", "stade_nuit", [zai("k", .5, .3, "tombe", prof=.2), ita("a", .6, act="tir", prof=.8)], True, B([.6, .8]), "impact"),
   px("And the president's guards come to see them.", "vestiaire", [P("g1", .3, m="#2c3326", s="#2c3326", peau="tres_foncee", ch="noir"), P("g2", .52, m="#2c3326", s="#2c3326", peau="tres_foncee", ch="noir"), zai("a", .82, act="triste")], eff="impact"),
   tx("The message, he said: lose four-nil to Brazil, and nobody goes home.", "LOSE 4-0,", "*DON'T COME HOME*"),
   gp("So now, look at that free kick again.", "stade", ZV, "determine"),
   px("Brazil are winning. The clock is running. One more goal is dangerous.", "stade", [zai("a", .4, act="garde"), zai("b", .56, act="garde"), zai("c", .72, act="garde"), bre("b2", .16)]),
   px("He runs. He kicks it as far as he can.", "stade", [zai("a", .5, act="tir", prof=.6), bre("b", .2)], None, B([.5, .6], [.9, .05]), "impact"),
   ob(px("Years later, he said he wanted the red card.", "stade", [arb(.34), zai("a", .8)]), ("jaune", .56, .5)),
   px("He got a yellow. Brazil won three-nil. Not four.", "stade", [zai("a", .5), zai("b", .28), zai("c", .72)], eff="impact")],
  fr=dict(titre="Tout le monde a ri de lui. Il savait très bien.", petit="Le monde a ri", grand="Il avait une raison", question="Tu connaissais cette histoire ?", lignes={"8": ["PERDEZ 4-0,", "*NE RENTREZ PAS*"]}, textes=[
   "Coup franc pour le Brésil. Et lui, il sort du mur et dégage le ballon.", "Pendant des années, le monde entier a ri de lui.", "À la télé, on a dit qu'il ne connaissait pas les règles.", "Il s'appelait Mwepu Ilunga. Et son équipe était championne d'Afrique.", "Le Zaïre. Mondial 1974. La première équipe d'Afrique noire à y jouer.", "Puis les joueurs apprennent une chose. Ils ne seront pas payés.", "Ils perdent neuf zéro contre la Yougoslavie.",
   "Et les gardes du président viennent les voir.", "Le message, d'après lui : perdez quatre zéro contre le Brésil, et personne ne rentre.", "Maintenant, regarde ce coup franc.", "Le Brésil mène. Le temps passe. Un but de plus, c'est dangereux.", "Il court. Il tape le plus loin possible.", "Des années après, il a dit qu'il voulait le carton rouge.", "Il a pris un jaune. Le Brésil a gagné trois zéro. Pas quatre."])),
 dict(id="match-149", titre="149-0. They Scored Every Goal Against Themselves.", petit="Final score", grand="149-0", question="Funny or disgraceful? 👇",
  desc="AS Adema v SO l'Emyrne, Madagascar, 31 October 2002. The angriest protest in football.", tags=["#football", "#madagascar", "#owngoal", "#footballstory"],
  var=dict(tiktok=dict(petit="149 goals", grand="Same net"), instagram=dict(petit="Not a typo", grand="149-0")),
  src=["https://www.guinnessworldrecords.com/world-records/101619-most-own-goals-in-a-domestic-league-football-match", "https://en.wikipedia.org/wiki/AS_Adema_149%E2%80%930_SO_l%27Emyrne", "https://archive.seattletimes.com/archive/20021102/websoccer02/madagascar-team-scores-149-own-goals-in-a-game"],
  faits=["31 October 2002, Toamasina: AS Adema 149-0 SO l'Emyrne", "SOE were the reigning champions; a draw in their previous play-off match cost them the title, and they blamed the referee", "All 149 goals were own goals, kicked in straight after each kick-off", "The Adema players watched", "Fans went to the ticket booths to ask for their money back", "The coach was banned for three years and four players were suspended", "It is a Guinness World Record"],
  plans=[
   px("This match ended one hundred and forty-nine to nil.", "stade", [soe("a", .5, act="tir", prof=.6), soe("k", .3, act="triste", prof=.2)], True, B([.5, .6]), "impact"),
   gp("And the losing team scored every single goal.", "stade", V("foncee", "noir", "#f4f0e6"), "determine"),
   px("Madagascar, 2002. The champions are playing for the title.", "stade", [soe("a", .5, act="celebre"), soe("b", .26), soe("c", .74)]),
   px("In the match before, one referee's decision costs them everything.", "stade", [arb(.34), soe("a", .66, act="triste")], eff="impact"),
   px("The title is gone. But there's one game left. Against their biggest rivals.", "vestiaire", [soe("a", .5, act="triste"), soe("b", .24, act="triste"), soe("c", .78, act="triste")]),
   px("Kick-off. They take the ball. And they turn around.", "stade", [soe("a", .5, .3, "court"), ade("b", .8)]),
   px("One-nil. Own goal.", "stade", [soe("a", .5, act="tir", prof=.6), soe("k", .3, prof=.2)], True, B([.5, .6]), "impact"),
   px("Kick-off. They do it again. And again.", "stade", [soe("a", .45, act="tir", prof=.6), soe("b", .75, .5, "court", prof=.7)], True, B([.45, .6]), "impact"),
   gp("The other team just stand there. They don't touch the ball.", "stade", V("foncee", "noir", "#2f9e5b"), "choc"),
   tx("That's a goal every thirty-six seconds. For ninety minutes.", "1 GOAL", "*EVERY 36 SECONDS*"),
   px("The fans run to the ticket office. They want their money back.", "rue_nuit", [P("f1", .25, .5, "court", m="#7a3fd0"), P("f2", .5, .7, "court", m="#e07a2f"), P("f3", .75, .9, "court", m="#2a6bd0")]),
   px("The coach gets a three-year ban. Four players are suspended.", "vestiaire", [P("co", .5, act="triste", m="#1b1f2a", s="#1b1f2a", peau="foncee", ch="gris"), soe("a", .22, act="triste"), soe("b", .78, act="triste")], eff="impact"),
   px("But it's still in the Guinness World Records.", "stade_nuit", [soe("a", .5), soe("b", .26), soe("c", .74)], eff="impact")],
  fr=dict(titre="149-0. Tous les buts contre leur camp.", petit="149 buts", grand="Même filet", question="Drôle ou honteux ?", lignes={"9": ["1 BUT", "*TOUTES LES 36 SECONDES*"]}, textes=[
   "Ce match s'est terminé sur le score de cent quarante-neuf à zéro.", "Et c'est l'équipe qui perd qui a mis tous les buts.", "Madagascar, 2002. Les champions jouent le titre.", "Au match d'avant, une décision de l'arbitre leur coûte tout.", "Le titre est perdu. Mais il reste un match. Contre leur plus grand rival.",
   "Coup d'envoi. Ils prennent le ballon. Et ils se retournent.", "Un zéro. Contre leur camp.", "Coup d'envoi. Ils recommencent. Encore et encore.", "Les autres restent plantés là. Ils ne touchent pas le ballon.", "Ça fait un but toutes les trente-six secondes. Pendant quatre-vingt-dix minutes.",
   "Les supporters courent au guichet. Ils veulent être remboursés.", "Le coach prend trois ans de suspension. Quatre joueurs aussi sont suspendus.", "Mais ils sont toujours dans le Guinness des records."])),
 dict(id="match-31", titre="He Conceded 31 Goals. Ten Years Later, He Came Back.", petit="One goalkeeper", grand="31 goals", question="Would you have come back? 👇",
  desc="Australia v American Samoa, 11 April 2001, and what Nicky Salapu did next.", tags=["#goalkeeper", "#australia", "#worldcup", "#footballstory"],
  var=dict(tiktok=dict(petit="31-0", grand="He came back"), instagram=dict(petit="Worst day ever", grand="Then this")),
  src=["https://inside.fifa.com/news/the-story-behind-an-unlikely-world-record", "https://www.fourfourtwo.com/features/australia-31-0-american-samoa-the-loneliest-game-in-history", "https://en.wikipedia.org/wiki/Australia_31%E2%80%930_American_Samoa"],
  faits=["11 April 2001, World Cup qualifier in Coffs Harbour: Australia 31-0 American Samoa, a world record", "Passport problems left goalkeeper Nicky Salapu as the only member of the original squad; teenagers were called up", "16-0 at half-time; Archie Thompson scored 13", "The scoreboard showed 32-0 before a recount", "In 2011, with Salapu in goal, American Samoa beat Tonga 2-1, their first official win"],
  plans=[
   px("This goalkeeper let in thirty-one goals. In one match.", "stade", [sam("k", .5, act="tombe", prof=.2), aus("a", .5, act="tir", prof=.6)], True, B([.5, .6]), "impact"),
   gp("His name is Nicky Salapu. Remember him.", "stade", V("mate", "noir", "#22336e"), "triste"),
   px("2001. World Cup qualifying. American Samoa go to Australia.", "stade", [sam("a", .3), aus("b", .7)]),
   ob(px("But there's a passport problem. Almost the whole squad can't play.", "vestiaire", [sam("k", .3, act="triste")], eff="impact"), ("papier", .62, .55)),
   px("Only the goalkeeper is left. So they call up teenagers.", "vestiaire", [sam("k", .5), sam("a", .25, t=1.6), sam("b", .75, t=1.6)]),
   px("Ten minutes in, one-nil. At half-time, it's sixteen.", "stade", [aus("a", .5, act="tir", prof=.8), sam("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   px("One striker scores thirteen. By himself.", "stade", [aus("a", .5, act="celebre"), sam("b", .2, act="triste"), sam("c", .8, act="triste")], eff="impact"),
   tx("Even the scoreboard gets lost. It says thirty-two. They have to count again.", "32-0", "*NO, 31-0*"),
   px("It's a world record. And everybody laughs.", "stade_nuit", [sam("k", .5, act="triste")]),
   gp("But Salapu doesn't stop. He wants one win. Just one.", "stade_nuit", V("mate", "noir", "#22336e"), "determine"),
   tx("Ten years later.", "2011", "*SAME GOALKEEPER*"),
   px("American Samoa against Tonga. They're winning two-one.", "stade", [sam("a", .4, act="garde"), sam("k", .5, act="garde", prof=.2), P("t", .7, act="tir", m="#c4202e", s="#f4f0e6", peau="mate", ch="noir", prof=.8)], True),
   px("Final whistle. The first win in their history.", "stade", [sam("a", .3, act="celebre"), sam("k", .5, act="celebre"), sam("b", .7, act="celebre")], eff="impact"),
   gp("And the goalkeeper is still Nicky Salapu.", "stade", V("mate", "noir", "#22336e"), "sourire")],
  fr=dict(titre="Il prend 31 buts. Dix ans après, il revient.", petit="31-0", grand="Il est revenu", question="Tu serais revenu, toi ?", lignes={"7": ["32-0", "*NON, 31-0*"], "10": ["2011", "*MÊME GARDIEN*"]}, textes=[
   "Ce gardien a pris trente et un buts. En un seul match.", "Il s'appelle Nicky Salapu. Retiens son nom.", "2001. Qualifications du Mondial. Les Samoa américaines vont en Australie.", "Mais il y a un problème de passeports. Presque toute l'équipe ne peut pas jouer.", "Il ne reste que le gardien. Alors on appelle des ados.",
   "Dix minutes, un zéro. À la mi-temps, seize.", "Un attaquant en met treize. À lui tout seul.", "Même le tableau d'affichage est perdu. Il dit trente-deux. Il faut recompter.", "C'est un record du monde. Et tout le monde rit.", "Mais Salapu n'arrête pas. Il veut une victoire. Une seule.",
   "Dix ans plus tard.", "Samoa américaines contre Tonga. Ils mènent deux un.", "Coup de sifflet final. La première victoire de leur histoire.", "Et le gardien, c'est toujours Nicky Salapu."])),
 dict(id="match-istanbul", titre="3-0 Down at Half-Time. In the Champions League Final.", petit="Champions League final", grand="3-0 down", question="Greatest final ever? 👇",
  desc="AC Milan v Liverpool, Istanbul, 25 May 2005. Six minutes that nobody can explain.", tags=["#liverpool", "#acmilan", "#championsleague", "#gerrard"],
  var=dict(tiktok=dict(petit="It was over", grand="Six minutes"), instagram=dict(petit="Istanbul 2005", grand="It was over")),
  src=["https://www.uefa.com/uefachampionsleague/news/025d-0f819a8c9306-8568eba6147f-1000--classics-liverpool-vs-milan-2005", "https://en.wikipedia.org/wiki/2005_UEFA_Champions_League_final", "https://global.espn.com/football/story/_/id/37423404/one-night-istanbul"],
  faits=["25 May 2005, Istanbul: AC Milan led 3-0 at half-time (Maldini 1, Crespo 39 and 44)", "Gerrard 54, Smicer 56, Alonso 60: his penalty was saved and he scored the rebound", "Dudek made a double save from Shevchenko late in extra time", "Liverpool won the shoot-out 3-2, Dudek saved Shevchenko's last penalty"],
  plans=[
   px("Three-nil down at half-time. In the Champions League final.", "vestiaire", [liv("a", .5, act="triste"), liv("b", .24, act="triste"), liv("c", .78, act="triste")], eff="impact"),
   px("Istanbul, 2005. Liverpool against AC Milan. Milan score in the first minute.", "stade_nuit", [mil("m", .5, act="tir", prof=.8), liv("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   px("Then two more before the break. It's finished.", "stade_nuit", [mil("m", .5, act="celebre"), mil("n", .28, act="celebre"), liv("a", .78, act="triste")]),
   gp("But nobody told Steven Gerrard.", "stade_nuit", V("claire", "brun", "#c4202e"), "determine"),
   px("Minute fifty-four. Gerrard, with his head. Three-one.", "stade_nuit", [liv("a", .5, .52, "court", prof=.7), mil("k", .5, .7, "tombe", prof=.2)], True, B([.5, .7]), "impact"),
   px("Minute fifty-six. Smicer, from far out. Three-two.", "stade_nuit", [liv("b", .4, act="tir", prof=.9), mil("k", .5, .3, "tombe", prof=.2)], True, B([.4, .9]), "impact"),
   gp("Milan's players look at each other.", "stade_nuit", V("claire", "noir", "#f4f0e6"), "choc"),
   px("Minute sixty. Penalty. Saved. And Alonso scores the rebound.", "stade_nuit", [liv("a", .5, act="tir", prof=.7), mil("k", .5, .25, "tombe", prof=.2)], True, B([.5, .7]), "impact"),
   tx("Three goals. Six minutes.", "3-3", "*IN 6 MINUTES*"),
   px("Extra time. Shevchenko shoots from two metres. Dudek saves it. Twice.", "stade_nuit", [mil("m", .45, act="tir", prof=.5), liv("k", .5, .6, "tombe", prof=.2)], True, eff="impact"),
   px("So it goes to penalties. If Shevchenko misses, Liverpool win.", "stade_nuit", [mil("m", .5, prof=.9), liv("k", .5, act="garde", prof=.2)], True),
   gp("He looks at Dudek. The same Dudek.", "stade_nuit", V("claire", "blond", "#f4f0e6"), "neutre"),
   px("He shoots. Saved.", "stade_nuit", [mil("m", .5, act="tir", prof=.9), liv("k", .5, .4, "tombe", prof=.2)], True, eff="impact"),
   ob(px("Never leave at half-time.", "stade_nuit", [liv("a", .4, act="celebre"), liv("b", .18, act="celebre")], eff="impact"), ("trophee", .72, .6))],
  fr=dict(titre="3-0 à la mi-temps. En finale de Ligue des champions.", petit="C'était fini", grand="Six minutes", question="La plus grande finale ?", lignes={"8": ["3-3", "*EN 6 MINUTES*"]}, textes=[
   "Trois zéro à la mi-temps. En finale de la Ligue des champions.", "Istanbul, 2005. Liverpool contre l'AC Milan. Milan marque dès la première minute.", "Puis deux autres avant la pause. C'est fini.", "Mais personne ne l'a dit à Steven Gerrard.", "Cinquante-quatrième. Gerrard, de la tête. Trois un.",
   "Cinquante-sixième. Smicer, de loin. Trois deux.", "Les joueurs de Milan se regardent.", "Soixantième. Penalty. Arrêté. Et Alonso marque sur le rebond.", "Trois buts. Six minutes.", "Prolongation. Chevtchenko tire à deux mètres. Dudek arrête. Deux fois.",
   "Alors, les tirs au but. Si Chevtchenko rate, Liverpool gagne.", "Il regarde Dudek. Le même Dudek.", "Il tire. Arrêté.", "Ne pars jamais à la mi-temps."])),
 dict(id="match-76", titre="5-1 Down With Ten Men. They Won 7-6.", petit="Ten men", grand="5-1 down", question="Best comeback ever? 👇",
  desc="Charlton v Huddersfield, 21 December 1957. The comeback nobody filmed.", tags=["#charlton", "#huddersfield", "#comeback", "#footballhistory"],
  var=dict(tiktok=dict(petit="5-1 down", grand="New boots"), instagram=dict(petit="No video exists", grand="5-1 down")),
  src=["https://www.charltonafc.com/news/view/5fe05dc0cc45c/remember-the-greatest-comeback-of-all-time", "https://en.wikipedia.org/wiki/Charlton_Athletic_F.C._7%E2%80%936_Huddersfield_Town_A.F.C.", "https://www.sportsjournalists.co.uk/other-bodies/great-footballing-comebacks-charlton-score-four-and-win-7-6/"],
  faits=["21 December 1957, The Valley: Charlton 7-6 Huddersfield", "Charlton's captain Derek Ufton was injured after about a quarter of an hour; no substitutes were allowed", "Huddersfield, managed by Bill Shankly, led 5-1 with 27 minutes left", "Johnny Summers changed his old boots at half-time and was moved to centre-forward; left-footed, he scored his five goals with his right", "Huddersfield equalised at 6-6 in the last minutes; Ryan scored the winner from a Summers pass", "The BBC had planned to film it and cancelled"],
  plans=[
   px("Five-one down. With ten men. And twenty-seven minutes left.", "stade", [cha("a", .5, act="triste"), hud("b", .25, act="celebre"), hud("c", .78, act="celebre")], eff="impact"),
   px("London, 1957. Four days before Christmas. Charlton against Huddersfield.", "stade", [cha("a", .32), hud("b", .68)]),
   px("Charlton's captain gets injured early. And in 1957, there are no substitutes.", "stade", [cha("a", .5, act="tombe"), cha("b", .26, act="triste")], eff="impact"),
   gp("But at half-time, Johnny Summers changes one thing.", "vestiaire", V("claire", "brun", "#c4202e"), "determine"),
   ob(px("His boots. The old ones are falling apart.", "vestiaire", [cha("a", .32)], eff="impact"), ("chaussure", .62, .62)),
   px("Five-two. Then Summers. Five-three.", "stade", [cha("a", .5, act="tir", prof=.8), hud("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   px("Summers. Five-four. Summers again. Five-all.", "stade", [cha("a", .4, act="tir", prof=.7), hud("k", .5, .7, "tombe", prof=.2)], True, B([.4, .7]), "impact"),
   px("Summers. Six-five. And he's left-footed. Every goal is with his right.", "stade", [cha("a", .5, act="celebre"), cha("b", .26, act="celebre"), hud("c", .8, act="triste")], eff="impact"),
   px("Then Huddersfield equalise. Six-all. Four minutes left.", "stade", [hud("a", .5, act="tir", prof=.8), cha("k", .5, .3, "tombe", prof=.2)], True, B([.5, .8]), "impact"),
   px("Last seconds. Summers runs down the wing.", "stade", [cha("a", .2, .5, "court"), hud("b", .7, .5, "court")]),
   px("He passes. Ryan shoots.", "stade", [cha("b", .55, act="tir", prof=.7), hud("k", .5, .3, "tombe", prof=.2)], True, B([.55, .7]), "impact"),
   tx("Seven-six. The only team in England to score six and still lose.", "7-6", "*WITH TEN MEN*"),
   px("The BBC were supposed to film it. They cancelled.", "stade", [P("tv", .5, act="triste", m="#6b7280", s="#2c2f3a", peau="claire", ch="gris")], eff="impact")],
  fr=dict(titre="Menés 5-1 à dix. Ils gagnent 7-6.", petit="Menés 5-1", grand="Nouvelles chaussures", question="La plus belle remontée ?", lignes={"11": ["7-6", "*À DIX*"]}, textes=[
   "Menés cinq un. À dix. Et il reste vingt-sept minutes.", "Londres, 1957. Quatre jours avant Noël. Charlton contre Huddersfield.", "Le capitaine de Charlton se blesse très tôt. Et en 1957, il n'y a pas de remplaçants.", "Mais à la mi-temps, Johnny Summers change une chose.", "Ses chaussures. Les vieilles tombent en morceaux.",
   "Cinq deux. Puis Summers. Cinq trois.", "Summers. Cinq quatre. Encore Summers. Cinq partout.", "Summers. Six cinq. Il est gaucher. Et il marque tout du pied droit.", "Puis Huddersfield égalise. Six partout. Il reste quatre minutes.", "Dernières secondes. Summers part sur l'aile.", "Il centre. Ryan tire.",
   "Sept six. La seule équipe d'Angleterre qui en met six et qui perd.", "La BBC devait filmer le match. Elle a annulé."])),
]
if __name__ == "__main__":
    E = [dict(id=e["id"], titre=e["titre"], petit=e["petit"], grand=e["grand"], plans=e["plans"], question=e["question"], description=e["desc"], hashtags=e["tags"], variantes=e["var"], faits=e["faits"], sources=e["src"]) for e in L]
    json.dump(dict(nom="One Match", sigle="One Match", format="LEGENDE", type_accroche="serie_une_minute", duree=[42, 90], mots=[95, 170], episodes=E), open(ICI + "/one_match.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    p = ICI + "/fr/textes.json"
    T = json.load(open(p, encoding="utf-8"))
    brut = open(p, encoding="utf-8").read()
    T.update({e["id"]: e["fr"] for e in L})
    json.dump(T, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1 if brut.startswith('{\n "') else 2)
    for e in L:
        assert len(e["fr"]["textes"]) == len(e["plans"]), e["id"]
        print(e["id"], sum(len(x["texte"].split()) for x in e["plans"]), "mots", len(e["plans"]), "plans, fr", sum(len(x.split()) for x in e["fr"]["textes"]))
