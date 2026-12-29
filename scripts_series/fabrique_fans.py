"""Série « Fans » (29/12/2026) : la vie des supporters de très grands clubs. Étude docs/PERCER.md : 5 vidéos sur 5 au-dessus de leur chaîne.
Chaque épisode : une chose de tous les jours + une seule manie de supporter ; un détail du début revient à la fin. Tendre, jamais méchant, aucun écusson.
    python3 scripts_series/fabrique_fans.py"""
import json
from pathlib import Path

R = Path(__file__).resolve().parent
src = (R / "fabrique.py").read_text(encoding="utf-8")
exec(src[:src.index("D=lambda")])                          # P, px, ob, gp, ca, tx : les mêmes outils que les autres séries
F = lambda x, vers=None, act="debout", m="#c4202e", ch="brun", peau="claire", **k: P("fan", x, vers, act, m=m, s="#1b1f2a", peau=peau, ch=ch, **k)  # noqa: E731
A = lambda id, x, vers=None, act="debout", m="#5b6472", ch="noir", peau="mate", **k: P(id, x, vers, act, m=m, s="#1b1f2a", peau=peau, ch=ch, **k)  # noqa: E731
V = lambda m, ch="brun", peau="claire", barbe=False: dict(peau=peau, cheveux=ch, maillot=m, barbe=barbe)  # noqa: E731
U, B, L, C = "#c4202e", "#7a2a55", "#b01c2e", "#8ec5ee"
E = [
 dict(id="fan-aout", titre="Every Man United Fan in August", petit="August", grand="This is our year", question="What does YOUR club say every August? 👇", rester="He says it again", desc="Same shirt. Same sentence. Send this to a United fan. They already know.",
  var=(("Man United fans", "Every single August"), ("Be kind", "He's a United fan")), plans=[
  gp("August. A Man United fan says: this is our year.", "coucher", V(U), "sourire"),
  px("He's said it every August since twenty thirteen.", "quartier", [F(.5, act="celebre")]),
  ob(px("September. He turns off his phone.", "chambre", [F(.42, act="triste")]), ("telephone", .68, .62)),
  ob(px("October. He only watches matches from nineteen ninety-nine.", "chambre", [F(.35)]), ("ecran", .68, .55)),
  gp("December. His son asks: Dad, are we good?", "pluie", V(U), "triste"),
  px("He looks out of the window for a very long time.", "pluie", [F(.32, act="triste"), A("fils", .54, m=U, ch="blond", peau="claire", t=1.5)]),
  px("May. He folds the shirt. Slowly. Like a flag.", "vestiaire", [F(.5, act="triste")]),
  gp("August. New shirt.", "coucher", V(U), "sourire")],
  fr=dict(titre="Chaque fan de Manchester United en août", petit="Août", grand="C'est notre année", question="Et ton club, il dit quoi chaque année en août ?", rester="Il recommence", textes=["Août. Un fan de Manchester United dit : c'est notre année.", "Il le dit tous les ans, en août, depuis deux mille treize.", "Septembre. Il éteint son téléphone.", "Octobre. Il ne regarde plus que des matchs de mille neuf cent quatre-vingt-dix-neuf.", "Décembre. Son fils demande : papa, on est forts ?", "Il regarde par la fenêtre. Très longtemps.", "Mai. Il plie le maillot. Doucement. Comme un drapeau.", "Août. Nouveau maillot."])),
 dict(id="fan-poubelles", titre="Never Ask a Barcelona Fan to Take the Bins Out", petit="Barcelona fan", grand="Three metres to go", question="Who plays like this at home? 👇", rester="Did the bin get out?", desc="Beautiful football. Terrible housework. Send this to a Barcelona fan.",
  var=(("One bin bag", "Forty passes"), ("Your Barça friend", "At home")), plans=[
  px("I asked a Barcelona fan to take the bins out.", "quartier", [F(.4, m=B), A("moi", .72)], eff="impact"),
  gp("The door's three metres away. He says: too direct.", "chambre", V(B), "determine"),
  px("So he passes the bag to his sister.", "chambre", [F(.3, m=B, act="tir"), A("soeur", .7, m=B, ch="roux", peau="claire")], None, dict(de=[.34, .6], a=[.66, .6], t=.3, lob=False)),
  px("She passes it back. Nobody was even near her.", "chambre", [F(.3, m=B), A("soeur", .7, m=B, ch="roux", peau="claire", act="tir")], None, dict(de=[.66, .6], a=[.34, .6], t=.3, lob=False)),
  px("His nan drops deep to help.", "chambre", [F(.22, m=B), A("nan", .5, m=B, ch="gris", peau="claire"), A("soeur", .78, m=B, ch="roux", peau="claire")]),
  tx("Forty minutes. Ninety-one percent possession.", "*91%*", "POSSESSION"),
  px("The bag's still in the kitchen.", "chambre", [F(.5, m=B, act="celebre")]),
  gp("The bin lorry's gone. He says: we controlled it.", "quartier", V(B), "sourire")],
  fr=dict(titre="Ne demande jamais à un fan du Barça de sortir les poubelles", petit="Fan du Barça", grand="Plus que trois mètres", question="Qui joue comme ça à la maison ?", rester="La poubelle est sortie ?", lignes={"5": ["*91 %*", "DE POSSESSION"]}, textes=["J'ai demandé à un fan du Barça de sortir les poubelles.", "La porte est à trois mètres. Il dit : trop direct.", "Alors il passe le sac à sa sœur.", "Elle lui redonne. Personne n'était à côté d'elle.", "Sa mamie redescend pour aider.", "Quarante minutes. Quatre-vingt-onze pour cent de possession.", "Le sac est toujours dans la cuisine.", "Le camion est passé. Il dit : on a maîtrisé."])),
 dict(id="fan-jamais-seul", titre="Liverpool Fans Never Walk Alone. Literally.", petit="Liverpool fan", grand="Never alone", question="Who would YOU bring? 👇", rester="She has a secret too", desc="Table for two, please. Send this to a Liverpool fan.",
  var=(("First date", "He's not alone"), ("Your Liverpool friend", "Brought six friends")), plans=[
  px("This Liverpool fan never walks alone. Ever.", "quartier", [F(.5, .6, "court", m=L), A("a", .28, .38, "court", m=L), A("b", .74, .84, "court", m=L, ch="roux", peau="claire")], eff="impact"),
  px("He goes to the dentist. With six friends.", "chambre", [F(.5, m=L), A("a", .16, m=L), A("b", .3, m=L, ch="roux", peau="claire"), A("c", .7, m=L, ch="gris", peau="claire"), A("d", .85, m=L)]),
  px("He has a job interview. They all answer.", "vestiaire", [F(.4, m=L, act="celebre"), A("a", .2, m=L, act="celebre"), A("b", .6, m=L, act="celebre", ch="roux", peau="claire"), A("boss", .85, m="#26345f", ch="gris", peau="claire")]),
  gp("Then he meets a girl.", "coucher", V(L), "sourire"),
  px("First date. He's terrified. He comes with all of them.", "rue_nuit", [F(.34, m=L), A("a", .1, m=L), A("b", .2, m=L, ch="roux", peau="claire"), A("fille", .7, m="#e8a0b8", ch="blond", peau="claire")]),
  gp("She looks at them. One by one.", "rue_nuit", V("#e8a0b8", "blond"), "neutre"),
  px("Then she turns round. Hers were behind the tree.", "rue_nuit", [F(.22, m=L), A("fille", .5, m="#e8a0b8", ch="blond", peau="claire"), A("e", .68, m=L, ch="gris", peau="claire"), A("f", .8, m=L), A("g", .92, m=L, ch="roux", peau="claire")], eff="impact")],
  fr=dict(titre="Les fans de Liverpool ne marchent jamais seuls. Vraiment.", petit="Fan de Liverpool", grand="Jamais seul", question="Et toi, tu viendrais avec qui ?", rester="Elle aussi a un secret", textes=["Ce fan de Liverpool ne marche jamais seul. Jamais.", "Il va chez le dentiste. Avec six copains.", "Il a un entretien d'embauche. Ils répondent tous.", "Et puis il rencontre une fille.", "Premier rendez-vous. Il a la trouille. Il vient avec tout le monde.", "Elle les regarde. Un par un.", "Puis elle se retourne. Les siens étaient derrière l'arbre."])),
 dict(id="fan-maillot-bleu", titre="His Son Came Home in a City Shirt", petit="A family of United fans", grand="A blue shirt", question="What would your dad do? 👇", rester="What does he do on Saturday?", desc="Football is football. Your son is your son. Send this to your dad.",
  var=(("Dad supports United", "His son doesn't"), ("Send this", "To your dad")), plans=[
  px("Grandad: United. Dad: United. Even the dog: United.", "quartier", [A("papi", .24, m=U, ch="gris", peau="claire"), F(.5), A("maman", .76, m=U, ch="roux", peau="claire")], eff="impact"),
  px("One day, the boy comes home in a City shirt.", "quartier", [A("fils", .5, m=C, ch="blond", peau="claire", t=1.5)], eff="impact"),
  gp("Grandad sits down.", "quartier", V(U, "gris"), "choc"),
  ob(px("The dog leaves the room.", "chambre", [F(.35)]), ("chien", .75, .65)),
  gp("Dad says nothing. All week.", "pluie", V(U), "neutre"),
  px("Saturday. The boy waits outside the City ground. Alone.", "stade", [A("fils", .5, m=C, ch="blond", peau="claire", act="triste", t=1.5)]),
  px("A big hand takes his. It's Dad. In the blue end.", "stade", [F(.4), A("fils", .6, m=C, ch="blond", peau="claire", t=1.5)], eff="impact"),
  gp("Still in red. Let's not get carried away.", "stade", V(U), "sourire")],
  fr=dict(titre="Son fils est rentré avec un maillot de City", petit="Famille 100 % United", grand="Un maillot bleu", question="Et ton père, il ferait quoi ?", rester="Et samedi, il fait quoi ?", textes=["Papi : United. Papa : United. Même le chien : United.", "Un jour, le petit rentre avec un maillot de City.", "Papi s'assoit.", "Le chien quitte la pièce.", "Papa ne dit rien. De toute la semaine.", "Samedi. Le petit attend devant le stade de City. Tout seul.", "Une grande main prend la sienne. C'est papa. Côté bleu.", "Toujours en rouge. Faut pas abuser."])),
 dict(id="fan-fantasy", titre="Never Sit Next to a Fantasy Football Player", petit="Your mate", grand="He's screaming", question="Who's captain this week? 👇", rester="Who wins the league?", desc="He's crying because his own team scored. Send this to your league.",
  var=(("His team scored", "Why is he crying?"), ("That friend", "Every weekend")), plans=[
  gp("My mate's screaming at a match. He hates both teams.", "chambre", V("#3fb950", "roux"), "colere"),
  px("He's got the left-back in his fantasy team.", "stade", [A("lb", .5, m="#f4f4f4", act="court", vers=.7)]),
  px("Then his own club scores. In the last minute.", "stade_nuit", [A("but", .5, act="celebre", m=U)], True, None, "impact"),
  gp("He's crying. He had their goalkeeper.", "chambre", V("#3fb950", "roux"), "pleure"),
  ob(px("At his wedding, she says: I do.", "coucher", [F(.38, m="#1b1f2a", ch="roux"), A("elle", .62, m="#f4f4f4", ch="brun", peau="claire")]), ("telephone", .2, .6)),
  px("He says: one second, there's a line-up leak.", "coucher", [F(.38, m="#1b1f2a", ch="roux", act="triste"), A("elle", .62, m="#f4f4f4", ch="brun", peau="claire", act="dispute")], eff="impact"),
  px("He's second in the league. His nan's first.", "chambre", [F(.32, m="#3fb950", ch="roux", act="triste"), A("nan", .66, m="#a05ac0", ch="gris", peau="claire")]),
  gp("She picked them by haircut.", "chambre", V("#a05ac0", "gris"), "sourire")],
  fr=dict(titre="Ne t'assois jamais à côté d'un joueur de Fantasy", petit="Ton pote", grand="Il hurle", question="C'est qui ton capitaine cette semaine ?", rester="Qui gagne la ligue ?", textes=["Mon pote hurle devant un match. Il déteste les deux équipes.", "Il a l'arrière gauche dans son équipe Fantasy.", "Puis son propre club marque. À la dernière minute.", "Il pleure. Il avait leur gardien.", "À son mariage, elle dit : oui.", "Il répond : attends, y'a une fuite de la compo.", "Il est deuxième de la ligue. Sa mamie est première.", "Elle a choisi à la coupe de cheveux."])),
]
TAG = ["#football", "#soccer", "#footballfunny"]
fr = json.loads((R / "fr" / "textes.json").read_text(encoding="utf-8"))
eps = []
for e in E:
    v = e["var"]
    eps.append(dict(id=e["id"], titre=e["titre"], petit=e["petit"], grand=e["grand"], plans=e["plans"], question=e["question"], description=e["desc"], hashtags=TAG, rester=e["rester"],
                    variantes=dict(tiktok=dict(petit=v[0][0], grand=v[0][1]), instagram=dict(petit=v[1][0], grand=v[1][1]))))
    fr[e["id"]] = e["fr"]
json.dump(dict(nom="Fans", sigle="Fans", format="DELIRE", type_accroche="serie_fans", episodes=eps), open(R / "fans.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
raw = (R / "fr" / "textes.json").read_text(encoding="utf-8")
json.dump(fr, open(R / "fr" / "textes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1 if raw[2:4] == ' "' else 2)
print([(x["id"], sum(len(p["texte"].split()) for p in x["plans"])) for x in eps])
