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
