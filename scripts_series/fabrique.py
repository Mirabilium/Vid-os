import json
def P(id,x,vers=None,act='debout',prof=.55,m='#e6603c',s='#1b1f2a',peau='mate',ch='noir',t=2):
    d=dict(id=id,x=x,prof=prof,action=act,maillot=m,short=s,peau=peau,cheveux=ch,numero=True,taille=t)
    if vers is not None:d['vers']=vers
    return d
def px(texte,dec,pers,but=None,ballon=None,eff='zoom'):
    d=dict(type='pixel',decor=dec,personnages=pers,effet=eff,texte=texte)
    if but:d['but']=dict(x=but if but is not True else .5,taille=1.2)
    if ballon:d['ballon']=ballon
    return d
def ob(p,*o):p['objets']=[dict(type=t,x=x,prof=y) for t,x,y in o];return p
def gp(texte,dec,perso,expr,eff='impact'):return dict(type='pixel',decor=dec,gros_plan=dict(perso=perso,expression=expr),effet=eff,texte=texte)
def ca(texte,*c):return dict(type='cartes',cartes=[dict(haut=a,grand=b,coin=k) for a,b,k in c],texte=texte)
def tx(texte,*l):return dict(type='texte',lignes=list(l),texte=texte)
D=lambda x,vers=None,act='debout',**k:P('dave',x,vers,act,m='#3fb950',s='#1b1f2a',peau='claire',ch='roux',**k)
DV=dict(peau='claire',cheveux='roux',maillot='#3fb950',barbe=True)
R=lambda x,vers=None,act='debout',**k:P('ref',x,vers,act,m='#f2d024',s='#111111',peau='foncee',ch='chauve',**k)
RV=dict(peau='foncee',cheveux='chauve',maillot='#f2d024',barbe=False)
O=lambda id,x,vers=None,act='debout',**k:P(id,x,vers,act,m='#2a56b0',s='#ffffff',peau='foncee',ch='noir',**k)
K=lambda x,vers=None,act='debout',**k:P('kid',x,vers,act,**{**dict(m='#c4202e',s='#ffffff',peau='mate',ch='brun'),**k})
KV=dict(peau='mate',cheveux='brun',maillot='#c4202e',barbe=False)
C=lambda x,vers=None,act='debout',**k:P('cap',x,vers,act,m='#c4202e',s='#ffffff',peau='foncee',ch='noir',**k)
CV=dict(peau='foncee',cheveux='noir',maillot='#c4202e',barbe=True)
B=lambda de,a='but',t=.3,lob=False:dict(de=de,a=a,t=t,lob=lob)
dave=[
 dict(id='dave-var',titre='Big Dave vs VAR',petit='VAR check',grand='Four minutes',question='What would you do with twelve players? 👇',desc='Nobody noticed him. Send this to the friend who never leaves the pitch.',plans=[
  ob(px('The referee checks the monitor. Big Dave checks his sandwich.','stade',[D(.66),R(.3)],eff='impact'),('ecran',.13,.5),('sandwich',.82,.62)),
  ob(px('Four minutes. Nobody knows what they are looking at.','stade',[R(.42),O('a',.18,act='triste'),O('b',.86)]),('ecran',.64,.5)),
  gp('He zooms in. He turns pale.','stade',RV,'choc'),
  px("It's not offside. It's not handball.",'stade',[R(.5),O('a',.25),O('b',.75)]),
  tx("There are twelve players on the pitch.",'*12*','PLAYERS.'),
  ob(px('Dave slowly puts the sandwich down.','stade',[D(.5,act='triste')]),('sandwich',.66,.75)),
  px('He was subbed off in the first half.','stade',[D(.5,.9,'court')],eff='impact')]),
 dict(id='dave-notes',titre="Big Dave's Penalty Notes",petit='Penalty shootout',grand="He's got notes",question='Milk first or eggs first? 👇',desc='Three saves. One shopping list. Send this to your goalkeeper.',plans=[
  ob(px("Shootout. The keeper has notes on his bottle: who shoots where.",'stade_nuit',[D(.45,act='garde')],True,eff='impact'),('bouteille',.66,.6)),
  px('First penalty. He reads. Dives left. Saved.','stade_nuit',[D(.5,.3,'tombe'),O('a',.55,act='tir',prof=.95)],True,B([.55,.9],[.32,.3])),
  px('Second one. Stays in the middle. Saved.','stade_nuit',[D(.5,act='garde'),O('b',.45,act='tir',prof=.95)],True,B([.45,.9],[.5,.4],lob=True)),
  px('Third one. Right. Saved. They win.','stade_nuit',[D(.5,.72,'tombe'),O('c',.5,act='tir',prof=.95)],True,B([.5,.9],[.7,.3]),'impact'),
  ob(px('The coach grabs the bottle.','stade_nuit',[P('co',.42,m='#1b1f2a',s='#1b1f2a',peau='claire',ch='gris')]),('bouteille',.58,.55)),
  tx('It says: milk, eggs, bread.','MILK. EGGS.','*BREAD*.')]),
 dict(id='dave-wall',titre='Big Dave Builds a Wall',petit='Free kick',grand='Not enough men',question='How many men in YOUR wall? 👇',desc='The biggest wall in Sunday league history. Send this to your defence.',plans=[
  px('Free kick. Big Dave builds the wall. Two men. Not enough.','stade',[D(.5,act='garde',prof=.2),O('w1',.42,act='debout'),O('w2',.52)],True,eff='impact'),
  px('Four men. Not enough.','stade',[O('w1',.3),O('w2',.42),O('w3',.54),O('w4',.66)],True),
  px('He calls the bench. The physio. The burger van man.','stade',[O('w1',.14),O('w2',.26),O('w3',.38),O('w4',.5),R(.62),P('b',.74,m='#ffffff',s='#c4202e',peau='claire',ch='gris'),O('w5',.86)],eff='impact'),
  gp("The striker looks up. He can't see the goal.",'stade',KV,'choc'),
  px("He can't see the stadium. He passes it backwards.",'stade',[K(.5,act='tir',prof=.5)],None,B([.5,.6],[.2,1.1],.3)),
  px('Clean sheet.','stade',[D(.5,act='celebre')],True,eff='impact')]),
 dict(id='dave-talk',titre="Big Dave's Team Talk",petit='Half-time. 0-4.',grand='Dave stands up',question='Worst team talk you ever heard? 👇',desc='Inspiring. Almost. Send this to your captain.',plans=[
  px('Nil-four at half-time. Nobody speaks. Big Dave stands up.','vestiaire',[D(.5),O('a',.2,act='triste'),O('b',.8,act='triste')],eff='impact'),
  gp('"Lads. Look around this room."','vestiaire',DV,'determine'),
  px('"Somebody in here still believes. Somebody in here is a winner."','vestiaire',[D(.3,.62),O('a',.18),O('b',.84)]),
  px('Silence. One hand goes up.','vestiaire',[D(.62),O('a',.2,act='celebre')]),
  tx('"Dave. This is the other team\'s dressing room."','WRONG','*DRESSING ROOM*.'),
  px('They still clapped.','vestiaire',[D(.5,.95,'court'),O('a',.2,act='celebre'),O('b',.4,act='celebre')],eff='impact')]),
 dict(id='dave-corner',titre='Big Dave Goes Up for the Corner',petit='94th minute',grand='Keeper goes up',question='Does he get back in time? 👇',desc='He is still running. Send this to a keeper who loves going up.',plans=[
  px('Ninety-fourth minute. The keeper comes up for the corner.','stade',[D(.1,.55),O('a',.75),O('b',.35)],True,eff='impact'),
  px('Big Dave wins the header. It hits the bar.','stade',[D(.5,act='celebre',prof=.3),O('a',.7)],True,B([.9,.4],'but',.1,True),'impact'),
  px('It flies the length of the pitch, over everybody.','stade',[O('a',.3),O('b',.6),K(.8)],None,B([.1,.2],[.95,.1],.05,True)),
  gp('Towards his own empty goal.','stade',DV,'choc'),
  px('He turns round. He starts to run.','stade',[D(.05,.6)],eff='impact'),
  px("He's still running. That was Tuesday.",'rue_nuit',[D(.1,.9)])]),
]
choix=[
 dict(id='choice-pen',titre='The Captain Gave His Penalty Away',petit='Last penalty',grand='You take it',question='Would you give it to him? 👇',desc='Nine years later, he finally gets his answer. Send this to your captain.',plans=[
  px("Last penalty. You're the captain. You give the ball to the kid.",'stade_nuit',[C(.35,.45),K(.62)],eff='impact'),
  gp("He's seventeen. He's shaking.",'stade_nuit',KV,'triste'),
  gp('The whole stadium is screaming at you.','stade_nuit',CV,'determine','zoom'),
  tx('Nine years ago, you were seventeen.','*9 YEARS*','AGO.'),
  px('Your captain said: "I\'ll take it." He missed.','pluie',[P('old',.5,act='tir',m='#c4202e',s='#ffffff',peau='claire',ch='gris')],True,B([.5,.6],[.95,.0],.3,True)),
  px('You never got to find out.','pluie',[C(.5,act='triste')]),
  px('So. "Go on, kid."','stade_nuit',[C(.25,act='debout'),K(.5,act='tir',prof=.7)],True,B([.5,.8],'but',.4),'impact')]),
 dict(id='choice-sub',titre='38 Games. 0 Minutes.',petit='38 games',grand='0 minutes',question='Who would you play for? 👇',desc='Somebody always came. Send this to the person who never missed your games.',plans=[
  px('Thirty-eight games. Zero minutes.','stade',[K(.2,act='triste')],eff='impact'),
  px('He warmed up every single week. Same sprint. Same touchline.','pluie',[K(.08,.85)]),
  ca('Another name on the board. Never his.',('Week 12','0 MIN','bench'),('Week 25','0 MIN','bench'),('Week 38','0 MIN','bench')),
  px('Final day. The stadium empties. He walks on alone.','stade_nuit',[K(.15,.5)],True,eff='impact'),
  px('In the top row, one old man is still clapping.','stade_nuit',[P('dad',.5,act='celebre',m='#6a7391',s='#26345f',peau='mate',ch='gris',prof=.2)]),
  gp("He'd come to all thirty-eight.",'stade_nuit',KV,'pleure')]),
 dict(id='choice-own',titre='He Scored in the Wrong Net',petit='Last minute',grand='Wrong net',question='Best teammate you ever had? 👇',desc='Nobody said a word. They did something better. Send this to your team.',plans=[
  px('He scored in the last minute. In the wrong net.','stade',[K(.5,act='tir')],True,B([.5,.6],'but',.2),'impact'),
  gp('Two hundred kilometres home. Nobody on the bus said a word.','rue_nuit',KV,'triste'),
  px("He sat at the front, so he wouldn't see their faces.",'rue_nuit',[K(.8,act='triste')]),
  tx('Then a knee touched his seat. Then another.','THEN','*A SEAT MOVED*.'),
  gp('He turned round.','rue_nuit',KV,'choc'),
  px('The whole team had moved up to sit with him.','rue_nuit',[C(.2),K(.5),P('t1',.35,m='#c4202e',s='#ffffff',peau='claire',ch='blond'),P('t2',.66,m='#c4202e',s='#ffffff',peau='tres_foncee',ch='noir'),P('t3',.82,m='#c4202e',s='#ffffff',peau='mate',ch='roux')],eff='impact')]),
 dict(id='choice-brothers',titre='Your Brother Plays for Them',petit='90th minute',grand="He's your brother",question='Do you tackle your own brother? 👇',desc='Same bedroom. Different shirts. Send this to your brother.',plans=[
  px("Ninetieth minute. He's through on goal. You're the last man.",'stade',[K(.62,.5,prof=.35),P('bro',.2,.42,m='#2a56b0',s='#ffffff',peau='mate',ch='brun',prof=.6)],True,eff='impact'),
  gp("He's your brother.",'stade',dict(peau='mate',cheveux='brun',maillot='#2a56b0',barbe=False),'determine'),
  px("You shared a bedroom for sixteen years.",'chambre',[P('k1',.35,m='#c4202e',s='#ffffff',peau='mate',ch='brun',t=1.5),P('k2',.62,m='#2a56b0',s='#ffffff',peau='mate',ch='brun',t=1.5)]),
  px('You know exactly which way he goes. You slide. Clean.','stade',[K(.55,.4,'tombe'),P('bro',.45,.6,m='#2a56b0',s='#ffffff',peau='mate',ch='brun')],eff='impact'),
  gp("He looks up. He's laughing.",'stade',dict(peau='mate',cheveux='brun',maillot='#2a56b0',barbe=False),'sourire','zoom'),
  px('Mum cheered for both of you.','stade',[P('mum',.5,act='celebre',m='#a05ac0',s='#26345f',peau='mate',ch='brun')],eff='impact')]),
 dict(id='choice-boots',titre='Everyone Laughed at His Boots',petit='Taped boots',grand='Everyone laughed',question='Whose boots would you wear? 👇',desc='Two sizes too big, and worth more than any new pair. Send this to your dad.',plans=[
  px('Everyone laughed at his boots. Taped up. Two sizes too big.','quartier',[K(.5,act='triste'),O('a',.2,act='celebre'),O('b',.8,act='celebre')],eff='impact'),
  px('Then the trial started.','quartier',[K(.15,.7),O('a',.5,act='tombe')],None,B([.2,.6],[.75,.6],.05)),
  px('He scored three.','quartier',[K(.5,act='tir')],True,B([.5,.6],'but',.2),'impact'),
  gp('The scout asked about the boots.','quartier',dict(peau='claire',cheveux='gris',maillot='#26345f',barbe=True),'neutre','zoom'),
  gp("\"They're my dad's. He had a trial here too.\"",'quartier',KV,'triste'),
  tx('"He never had the bus fare."','HE NEVER HAD','*THE BUS FARE*.'),
  px('The scout put his list away. "Same time tomorrow?"','quartier',[P('sc',.35,m='#26345f',s='#111111',peau='claire',ch='gris'),K(.6,act='celebre')],eff='impact')]),
]

def og(p,*o):p['objets']=[dict(type=t,x=x,prof=y,taille=k) for t,x,y,k in ((*z,1.5)[:4] for z in o)];return p
W=lambda id,x,m,ch='noir',peau='mate',s='#1b1f2a',**k:P(id,x,k.pop('vers',None),k.pop('act','debout'),m=m,s=s,peau=peau,ch=ch,**k)
V=lambda m,ch='noir',peau='mate',barbe=False:dict(peau=peau,cheveux=ch,maillot=m,barbe=barbe)
JA,BR,AL,AR,OR,VE,NO='#f6d021','#f6d021','#f4f4f4','#8ec5ee','#ff7a1a','#1f6f43','#1b1f2a'
vrai=[
 dict(id='vrai-r9',titre='Why Ronaldo Had THAT Haircut',petit='World Cup 2002',grand='That haircut',var=dict(tiktok=dict(petit='Ronaldo, 2002',grand='He did it on purpose'),instagram=dict(petit='Every 2002 kid',grand='Had this haircut')),question='Did you ever get this haircut? 👇',desc='Ronaldo Nazário, 2002. The most copied bad haircut in football had a job to do.',tags=['#ronaldo','#r9','#brazil','#worldcup'],
  faits=['Before the 2002 semi-final, Ronaldo shaved all his hair except a triangle at the front','He said he was at 60 percent and that journalists stopped talking about his injury','He scored the only goal against Turkey and both goals in the final','He later apologised to all the mothers'],src=['https://www.90min.com/posts/ronaldo-apologises-all-mothers-2002-world-cup-haircut','https://foxsports.com/stories/soccer/ronaldo-reveals-the-real-reason-for-his-wedge-haircut-at-the-2002-world-cup'],plans=[
  px("Football's most famous bad haircut was a trick.",'stade',[W('r9',.5,JA,'r9',s='#2a56b0')],eff='impact'),
  px('World Cup 2002. Ronaldo is hurt. He says he is only at sixty percent.','stade_nuit',[W('r9',.5,JA,'chauve',s='#2a56b0',act='triste')]),
  px('And every journalist asks about one thing. The injury.','vestiaire',[W('r9',.5,JA,'chauve',s='#2a56b0'),W('j1',.2,'#5b6472','brun','claire'),W('j2',.8,'#3a3f4a','gris','claire')]),
  og(px('So before the semi-final, he shaves his head. Except the front.','vestiaire',[W('r9',.4,JA,'r9',s='#2a56b0')],eff='impact'),('tondeuse',.72,.6,2)),
  gp('His teammates tell him it is horrible.','vestiaire',V(JA,'noir','foncee'),'choc'),
  px('But nobody asks about the injury anymore.','vestiaire',[W('r9',.5,JA,'r9',s='#2a56b0',act='celebre'),W('j1',.2,'#5b6472','brun','claire'),W('j2',.8,'#3a3f4a','gris','claire')]),
  px('He scores in the semi-final. Twice in the final. World champion.','stade_nuit',[W('r9',.45,JA,'r9',s='#2a56b0',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  dict(gp('Years later, he apologised to all the mothers.','stade',V(JA,'r9'),'sourire','zoom'),eclat=True)]),
 dict(id='vrai-crete',titre='What Beckham Hid From Ferguson',petit='What is Beckham',grand='Hiding?',var=dict(tiktok=dict(petit='One hour before kick-off',grand='Shave it off'),instagram=dict(petit='When the boss says no',grand='He means it')),question='Would you have shaved it? 👇',desc='David Beckham, Wembley, August 2000. One hat, one mohawk, one very serious manager.',tags=['#beckham','#manutd','#ferguson','#football'],
  faits=['Beckham wore a beanie in training, at dinner and at breakfast to hide a mohawk from Alex Ferguson','Ferguson made him shave it off at Wembley before the 2000 Charity Shield','Chelsea won 2-0'],src=['https://www.skysports.com/football/news/11095/11721274/david-beckham-says-sir-alex-ferguson-made-him-shave-his-head-before-manchester-united-game','https://www.sportsmole.co.uk/off-the-pitch/man-utd/news/beckham-ferguson-made-me-shave-off-mohawk_207867.html'],plans=[
  gp('David Beckham wore a hat to breakfast. He was hiding something.','chambre',V('#c4202e','bonnet','claire'),'neutre'),
  px('He trained in the hat. He had dinner in the hat.','quartier',[W('db',.35,'#c4202e','bonnet','claire',s='#ffffff',vers=.65)]),
  gp('Under it? A brand new mohawk.','vestiaire',V('#c4202e','crete','claire'),'sourire'),
  px('August 2000. Wembley. The hat comes off. Alex Ferguson sees it.','vestiaire',[W('db',.35,'#c4202e','crete','claire',s='#ffffff'),W('sf',.68,'#1b1f2a','gris','claire')]),
  dict(gp('"Go and shave it off."','vestiaire',V('#1b1f2a','gris','claire'),'colere'),eclat=True),
  px('Beckham laughs. Ferguson does not.','vestiaire',[W('db',.35,'#c4202e','crete','claire',s='#ffffff',act='celebre'),W('sf',.68,'#1b1f2a','gris','claire')]),
  og(px('So he finds some clippers. At Wembley. Just before the match.','vestiaire',[W('db',.4,'#c4202e','chauve','claire',s='#ffffff',act='triste')],eff='impact'),('tondeuse',.72,.6,2)),
  px('They lost two-nil. It was not the hair.','stade',[W('db',.5,'#c4202e','chauve','claire',s='#ffffff',act='triste')])]),
 dict(id='vrai-note',titre="The Note in the Goalkeeper's Sock",petit='Penalty shootout',grand='The note in his sock',var=dict(tiktok=dict(petit='His name',grand="Isn't on the list"),instagram=dict(petit='The most expensive',grand='Piece of paper'))  ,question='Bluff or genius? 👇',desc='Jens Lehmann, World Cup 2006. The most famous cheat sheet in football.',tags=['#worldcup','#germany','#argentina','#goalkeeper'],
  faits=['Lehmann kept a note on Argentina penalty takers in his sock in the 2006 quarter-final','He saved from Ayala and Cambiasso; Cambiasso was not on the list','The note raised one million euros for charity'],src=['https://inside.fifa.com/news/the-piece-of-paper-that-helped-germany-turn-the-page-2811265','https://www.footballshirtculture.com/collecting/lehmann-world-cup-penalty-note-fetches-one-million-euros.html'],plans=[
  og(px('This goalkeeper hid a note in his sock. It sold for one million euros.','stade',[W('le',.38,'#f2a93b','brun','claire',act='garde')],eff='impact'),('papier',.72,.65,2)),
  px('World Cup 2006. Germany, Argentina. Penalties.','stade',[W('le',.5,'#f2a93b','brun','claire',act='garde'),W('a',.5,AR,s=NO,prof=.95)],True),
  og(px('The note says where each Argentinian likes to shoot.','stade',[]),('papier',.5,1.0,4)),
  px('Jens Lehmann reads it before every kick. He saves one.','stade',[W('le',.5,'#f2a93b','brun','claire',vers=.3,act='tombe'),W('a',.55,AR,s=NO,prof=.95,act='tir')],True,B([.55,.9],[.32,.3])),
  px('Last chance. Cambiasso. He has to score.','stade',[W('ca',.5,AR,'chauve','claire',s=NO)],eff='zoom'),
  gp("Lehmann checks the note. Cambiasso isn't on it.",'stade',V('#f2a93b','brun','claire'),'choc'),
  px('He guesses. He saves it. Germany go through.','stade',[W('le',.5,'#f2a93b','brun','claire',vers=.3,act='tombe'),W('ca',.5,AR,'chauve','claire',s=NO,prof=.95,act='tir')],True,B([.5,.9],[.32,.3]),'impact'),
  og(px('The best part of the note was the bluff.','stade',[W('le',.38,'#f2a93b','brun','claire',act='celebre')]),('papier',.72,.65,2))]),
 dict(id='vrai-lacets',titre='Pelé Was Paid to Tie His Shoes',petit='$120,000',grand='To tie his shoes',var=dict(tiktok=dict(petit='The referee is waiting',grand='He ties his shoes'),instagram=dict(petit='The easiest $120,000',grand='In football history')),question='What would you do for $120,000? 👇',desc='Pelé, World Cup 1970. The smartest pair of laces in football.',tags=['#pele','#brazil','#worldcup','#footballhistory'],
  faits=['Before the 1970 quarter-final against Peru, Pelé asked for time to tie his Puma boots and was reportedly paid 120,000 dollars','Adidas and Puma had agreed not to sign him','Brazil won 4-2'],src=['https://nowiknow.com/?p=6806','https://balls.ie/football/pele-adidas-puma-537997'],plans=[
  og(px('Pelé was reportedly paid a hundred and twenty thousand dollars. To tie his shoes.','stade',[W('pe',.36,JA,'noir','tres_foncee',s='#2a56b0')],eff='impact'),('chaussure',.7,.7,2)),
  px('1970. World Cup quarter-final. Brazil, Peru. The world is watching.','stade',[W('pe',.4,JA,'noir','tres_foncee',s='#2a56b0'),W('p1',.75,'#f4f4f4',s='#ffffff')]),
  px('The referee is ready. Pelé says: wait.','stade',[W('pe',.36,JA,'noir','tres_foncee',s='#2a56b0',act='celebre'),W('re',.68,'#1b1f2a','gris','claire')]),
  og(px('He bends down. He ties his laces. Slowly.','stade',[]),('chaussure',.5,.95,5)),
  px('The cameras zoom in. Right on the boots.','stade',[W('pe',.5,JA,'noir','tres_foncee',s='#2a56b0',act='triste')],eff='impact'),
  gp('Two rival brands had promised: nobody signs Pelé. Too expensive.','vestiaire',V('#1b1f2a','gris','claire'),'determine','zoom'),
  gp('One of them broke the promise.','vestiaire',V('#5b2230','brun','claire'),'sourire'),
  px('Brazil won four-two. The boots won before kick-off.','stade',[W('pe',.5,JA,'noir','tres_foncee',s='#2a56b0',act='celebre')],eff='impact')]),
 dict(id='vrai-rayures',titre="Why Cruyff's Shirt Was Different",petit='Count the stripes',grand="Cruyff's shirt",var=dict(tiktok=dict(petit='Look closely',grand='Wrong shirt'),instagram=dict(petit='Same team',grand='Different shirt')),question='Had you ever noticed? 👇',desc='Johan Cruyff, World Cup 1974. Look at the sleeves.',tags=['#cruyff','#netherlands','#worldcup','#footballhistory'],
  faits=['In 1974 Cruyff, sponsored by Puma, refused the three Adidas stripes and played with two','His teammates wore three stripes','The Netherlands lost the final'],src=['https://historicalkits.co.uk/international/tournaments/fifa-world-cup/1974/1974-group-3.html','https://www.flashscore.com/news/forever-johan-14-short-stories-to-remember-the-legendary-johan-cruyff/4M61Xdme'],plans=[
  og(px("Count the stripes on Johan Cruyff's sleeve.",'stade',[W('jc',.36,OR,'brun','claire',s='#ffffff')],eff='impact'),('manche2',.7,.85,2)),
  px('World Cup 1974. The Netherlands. Everybody in the same shirt.','stade',[W('a',.2,OR,'blond','claire',s='#ffffff'),W('jc',.5,OR,'brun','claire',s='#ffffff'),W('b',.8,OR,'brun','claire',s='#ffffff')]),
  og(px('His teammates have three stripes. He has two.','stade',[]),('manche3',.3,.95,3),('manche2',.7,.95,3)),
  gp('Three stripes means Adidas. Cruyff is paid by Puma.','vestiaire',V(OR,'brun','claire'),'determine'),
  px('He refuses to wear them. The World Cup is coming.','vestiaire',[W('jc',.36,OR,'brun','claire',s='#ffffff'),W('bo',.7,'#1b1f2a','gris','claire')]),
  gp('So they make a shirt just for him.','vestiaire',V('#1b1f2a','gris','claire'),'triste'),
  og(px('Same orange. One stripe less.','stade',[]),('manche2',.5,1.0,4)),
  px('He wore two stripes all the way to the final.','stade',[W('jc',.3,OR,'brun','claire',s='#ffffff',vers=.7)],eff='impact')]),
 dict(id='vrai-kaiser',titre='The Striker Who Never Played',petit='Signed by giants',grand='Never played',var=dict(tiktok=dict(petit='You are coming on',grand="He can't play"),instagram=dict(petit='The best career',grand='Zero matches')),question='Genius or fraud? 👇',desc='Carlos Kaiser, Brazil. The greatest footballer never to play football.',tags=['#carloskaiser','#brazil','#footballstories','#football'],
  faits=['Carlos Kaiser signed for clubs such as Flamengo and Bangu and never played a regular game','He hid his limited ability with fake injuries','At Bangu, sent to warm up, he fought with fans and got a red card before coming on'],src=['https://en.wikipedia.org/wiki/Carlos_Kaiser_(footballer)','https://www.fourfourtwo.com/features/confessions-carlos-kaiser-footballs-biggest-conman'],plans=[
  px("This striker signed for some of Brazil's biggest clubs. He never played a match.",'stade',[W('ck',.5,'#c4202e','brun','claire',s='#ffffff')],eff='impact'),
  gp("Carlos Kaiser had one small problem. He wasn't good enough.",'vestiaire',V('#c4202e','brun','claire',True),'sourire'),
  px('So he signs. He trains. And he falls. Injured. Again.','quartier',[W('ck',.5,'#c4202e','brun','claire',s='#ffffff',act='tombe')]),
  px('Then one day his team is losing two-nil. The coach says: warm up.','stade',[W('ck',.36,'#c4202e','brun','claire',s='#ffffff'),W('co',.68,'#1b1f2a','gris','claire')]),
  gp('He is going to have to play.','stade',V('#c4202e','brun','claire',True),'choc'),
  px('He hears some fans shouting. He jumps the fence and starts a fight.','stade',[W('ck',.3,'#c4202e','brun','claire',s='#ffffff',vers=.55),W('f1',.7,'#2a56b0'),W('f2',.86,'#5b6472','blond','claire')],eff='impact'),
  og(px('Red card. Before he even stepped on the pitch.','stade',[W('re',.38,'#1b1f2a','gris','claire')],eff='impact'),('rouge',.66,.65,2)),
  px('Career goals: zero. Career matches: zero. Perfect plan.','stade',[W('ck',.5,'#c4202e','brun','claire',s='#ffffff',act='celebre')])]),
 dict(id='vrai-cousin',titre='The Fake Cousin in the Premier League',petit='One phone call',grand='Premier League debut',var=dict(tiktok=dict(petit='Nobody checked',grand='The fake cousin'),instagram=dict(petit='The best CV',grand='Was a phone call')),question='How long would YOU last? 👇',desc='Southampton, November 1996. The strangest debut the Premier League has seen.',tags=['#premierleague','#southampton','#footballstories','#football'],
  faits=['In November 1996 Southampton got a call claiming to be from George Weah recommending his cousin Ali Dia','Dia replaced the injured Matt Le Tissier after 32 minutes against Leeds and was taken off after 53 minutes on the pitch','The claims were false'],src=['https://en.wikipedia.org/wiki/Ali_Dia','https://fourfourtwo.com/features/what-really-happened-ali-dia-trail-premier-leagues-worst-player'],plans=[
  og(px('One phone call put this man in the Premier League.','vestiaire',[W('ad',.36,'#c4202e','noir','foncee')],eff='impact'),('telephone',.7,.65,2)),
  gp('1996. Southampton. The voice says it is George Weah.','vestiaire',V('#1b1f2a','gris','claire'),'choc'),
  px('Weah is a superstar. And he says: sign my cousin.','vestiaire',[W('co',.36,'#1b1f2a','gris','claire'),W('ad',.68,'#c4202e','noir','foncee')]),
  px('Saturday. Against Leeds. The star player gets injured.','stade',[W('lt',.5,'#c4202e','brun','claire',act='tombe')]),
  px('On comes the cousin.','stade',[W('ad',.25,'#c4202e','noir','foncee',vers=.6)],eff='impact'),
  gp('It does not go well.','stade',V('#1b1f2a','gris','claire'),'triste'),
  px('Fifty-three minutes later, they take him off again.','stade',[W('ad',.6,'#c4202e','noir','foncee',act='triste'),W('co',.25,'#1b1f2a','gris','claire')]),
  tx("He was not Weah's cousin.",'NOT HIS','*COUSIN*.')]),
 dict(id='vrai-jaunes',titre='Three Yellow Cards. One Player.',petit='World Cup 2006',grand='Three yellow cards',var=dict(tiktok=dict(petit='Second yellow',grand='He keeps playing'),instagram=dict(petit='The referee',grand='Forgot to count')),question='What would you do if the ref forgot? 👇',desc='Croatia vs Australia, World Cup 2006. The referee lost count.',tags=['#worldcup','#referee','#croatia','#football'],
  faits=['Graham Poll booked Josip Simunic in the 61st, 90th and 93rd minutes of Croatia-Australia in 2006 before sending him off','Poll said he wrote down the right number but the wrong name'],src=['https://en.wikipedia.org/wiki/List_of_2006_FIFA_World_Cup_controversies','https://soccerladuma.co.za/local/archive/top-50-world-cup-moments-three-yellow-cards-for-simunic-20140516'],plans=[
  og(px('Two yellow cards, you go home. Unless you are Josip Simunic.','stade',[W('js',.38,'#e8453c','blond','claire',s='#ffffff')],eff='impact'),('jaune',.7,.65,2)),
  og(px('World Cup 2006. Croatia, Australia. Minute sixty-one. Yellow.','stade',[W('re',.35,'#1b1f2a','brun','claire'),W('js',.78,'#e8453c','blond','claire',s='#ffffff')]),('jaune',.54,.55,1)),
  og(px('Minute ninety. Another foul. Another yellow.','stade_nuit',[W('re',.35,'#1b1f2a','brun','claire'),W('js',.78,'#e8453c','blond','claire',s='#ffffff')],eff='impact'),('jaune',.54,.55,1)),
  gp('Everybody waits for the red. It never comes.','stade_nuit',V('#e8453c','blond','claire'),'choc'),
  og(px('The referee wrote down the wrong name.','stade_nuit',[W('re',.36,'#1b1f2a','brun','claire')]),('papier',.68,.65,2)),
  px('So Simunic just keeps playing.','stade_nuit',[W('js',.3,'#e8453c','blond','claire',s='#ffffff',vers=.7)]),
  og(px('Final whistle. He pushes the referee. Third yellow.','stade_nuit',[W('re',.36,'#1b1f2a','brun','claire'),W('js',.8,'#e8453c','blond','claire',s='#ffffff')],eff='impact'),('jaune',.56,.55,1)),
  og(px('And finally... the red.','stade_nuit',[W('re',.38,'#1b1f2a','brun','claire')],eff='impact'),('rouge',.66,.65,2))]),
 dict(id='vrai-krul',titre='The Goalkeeper Who Came On Just for Penalties',petit='120th minute',grand='He changes his keeper',var=dict(tiktok=dict(petit='Nobody told him',grand='He is coming off'),instagram=dict(petit='The bravest sub',grand='In World Cup history')),question='Would you make this sub? 👇',desc='Netherlands vs Costa Rica, World Cup 2014. One substitution, two saves.',tags=['#worldcup','#netherlands','#timkrul','#goalkeeper'],
  faits=['Van Gaal replaced Cillessen with Tim Krul at the end of extra time against Costa Rica in 2014 after a 0-0 draw','Cillessen had not been told of the plan','Krul had saved 2 of 20 penalties for Newcastle and saved two in the shootout'],src=['https://www.espn.com/soccer/report/_/gameId/383243','https://gulfnews.com/sport/football/fifa-world-cup-2014-keeper-not-warned-about-tim-krul-substitution-1.1356330'],plans=[
  px('World Cup quarter-final. One minute left. The coach takes off his goalkeeper.','stade_nuit',[W('jc',.36,'#3fb950','blond','claire',act='triste'),W('vg',.7,'#1b1f2a','gris','claire')],eff='impact'),
  px('2014. Netherlands, Costa Rica. Nil-nil. Penalties are coming.','stade_nuit',[W('a',.3,OR,'brun','claire',s='#ffffff'),W('b',.7,'#c4202e',s='#2a56b0')],True),
  gp('Jasper Cillessen is furious. Nobody had told him.','stade_nuit',V('#3fb950','blond','claire'),'colere'),
  px('On comes Tim Krul. He has saved two penalties out of twenty for Newcastle.','stade_nuit',[W('tk',.3,'#3a7bff','brun','claire',vers=.6)]),
  gp('But he tells the Costa Ricans he knows where they will shoot.','stade_nuit',V('#3a7bff','brun','claire'),'determine'),
  px('One save.','stade_nuit',[W('tk',.5,'#3a7bff','brun','claire',vers=.3,act='tombe'),W('b',.55,'#c4202e',s='#2a56b0',prof=.95,act='tir')],True,B([.55,.9],[.32,.3],t=.1),'impact'),
  px('Two saves. Semi-final.','stade_nuit',[W('tk',.5,'#3a7bff','brun','claire',vers=.72,act='tombe'),W('b',.45,'#c4202e',s='#2a56b0',prof=.95,act='tir')],True,B([.45,.9],[.7,.3],t=.1),'impact'),
  px('Next match? Back on the bench.','stade',[W('tk',.5,'#3a7bff','brun','claire',act='triste')])]),
]
vrai+=[
 dict(id='vrai-glass',titre='The Goalkeeper Who Saved His Club... by Scoring',petit='Ten seconds left',grand='The keeper goes up',var=dict(tiktok=dict(petit='Last kick of the season',grand='Who is that?'),instagram=dict(petit='On loan. Three games.',grand='Hero forever')),question='Best last-minute goal ever? 👇',desc='Jimmy Glass, Carlisle United, 8 May 1999. On loan, three matches, one goal.',tags=['#carlisle','#goalkeeper','#footballstories','#lastminute'],
  faits=['On 8 May 1999 goalkeeper Jimmy Glass, on loan, scored in stoppage time for Carlisle against Plymouth (2-1)','Carlisle needed to win to stay in the Football League','It was his third and last match for the club'],src=['https://en.wikipedia.org/wiki/Jimmy_Glass','https://www.fourfourtwo.com/news/jimmy-glass-20-years-goal-which-sealed-greatest-escapes'],plans=[
  px('Ten seconds left. If they do not score, the club goes down.','stade',[W('jg',.5,'#c4202e','brun','claire',act='garde')],True,eff='impact'),
  px('May 1999. Carlisle, one. Plymouth, one. Corner.','stade',[W('a',.3,'#2a56b0','brun','claire',s='#ffffff'),W('b',.7,'#1f6f43','noir','claire',s='#ffffff')]),
  px('And the goalkeeper starts running. The wrong way.','stade',[W('jg',.15,'#c4202e','brun','claire',vers=.8)],eff='impact'),
  gp('Jimmy Glass is only on loan. It is his third match for the club.','stade',V('#c4202e','brun','claire'),'determine'),
  px('The ball drops. Right in front of him.','stade',[W('jg',.5,'#c4202e','brun','claire',prof=.8),W('b',.72,'#1f6f43','noir','claire',s='#ffffff')],True,B([.7,.1],[.52,.75],lob=True)),
  px('Goal. By the goalkeeper. With the last kick of the season.','stade',[W('jg',.5,'#c4202e','brun','claire',prof=.8,act='tir')],True,B([.52,.8]),'impact'),
  px('The club is saved.','stade',[W('jg',.5,'#c4202e','brun','claire',act='celebre'),W('a',.25,'#2a56b0','brun','claire',s='#ffffff',act='celebre'),W('c',.75,'#2a56b0','noir','foncee',s='#ffffff',act='celebre')]),
  gp('He never played for them again.','stade_nuit',V('#c4202e','brun','claire'),'sourire','zoom')]),
 dict(id='vrai-danemark',titre='They Won a Euro They Never Qualified For',petit='Not qualified',grand='Champions anyway',var=dict(tiktok=dict(petit='Ten days before',grand='The phone rings'),instagram=dict(petit='Not even invited',grand='Won the party')),question='Biggest surprise ever? 👇',desc='Denmark, Euro 1992. Eliminated in qualifying. Champions of Europe.',tags=['#denmark','#euro92','#footballhistory','#football'],
  faits=['Denmark finished second behind Yugoslavia in qualifying for Euro 1992','They were invited about ten days before the tournament when Yugoslavia were excluded','They beat the Netherlands on penalties and Germany 2-0 in the final'],src=['https://en.wikipedia.org/wiki/UEFA_Euro_1992_final','https://www.uefa.com/uefaeuro/history/news/0253-0d80be152a3e-f695744c6a2f-1000--peter-schmeichel-on-denmark-s-euro-92-win'],plans=[
  px("This team wasn't even qualified. They won the whole thing.",'stade',[W('d1',.5,'#d4212f','blond','claire',s='#ffffff')],eff='impact'),
  px('Euro 1992. Denmark finished second in their group. They are out.','stade_nuit',[W('d1',.35,'#d4212f','blond','claire',s='#ffffff',act='triste'),W('d2',.65,'#d4212f','brun','claire',s='#ffffff',act='triste')]),
  og(px('Then, about ten days before the tournament, a call.','quartier',[W('d1',.36,'#5b6472','blond','claire')],eff='impact'),('telephone',.7,.65,2)),
  gp('The team ahead of them is excluded. Denmark are in.','quartier',V('#d4212f','blond','claire'),'choc'),
  px('First two matches: no goals. Nobody is worried about them.','stade',[W('d1',.35,'#d4212f','blond','claire',s='#ffffff',act='triste'),W('d2',.65,'#d4212f','brun','claire',s='#ffffff')]),
  px('Then they beat France. Then the Netherlands, on penalties.','stade',[W('d1',.5,'#d4212f','blond','claire',s='#ffffff',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  px('The final. Germany, world champions. Two-nil. For Denmark.','stade_nuit',[W('d1',.3,'#d4212f','blond','claire',s='#ffffff',act='celebre'),W('d2',.5,'#d4212f','brun','claire',s='#ffffff',act='celebre'),W('g',.78,'#f4f4f4','brun','claire',act='triste')]),
  gp('Always answer the phone.','stade',V('#d4212f','blond','claire'),'sourire')]),
 dict(id='vrai-vardy',titre='£30 a Week to Premier League Champion',petit='£30 a week',grand='Then champion',var=dict(tiktok=dict(petit='Factory by day',grand='Breaks the record'),instagram=dict(petit='For everyone told',grand='Too small, too late')),question='Best rise in football? 👇',desc='Jamie Vardy. Released at 16. Champion of England at 29.',tags=['#vardy','#leicester','#premierleague','#footballstories'],
  faits=['Vardy was released by Sheffield Wednesday at 16','He earned about £30 a week at Stocksbridge and worked in a factory making medical splints','Leicester paid Fleetwood £1 million in 2012','He scored in 11 consecutive Premier League matches in 2015 and won the title in 2016'],src=['https://www.uefa.com/uefachampionsleague/news/0253-0d816f9afcee-549adcca5392-1000--the-rise-of-leicester-and-england-s-jamie-vardy','https://www.guinnessworldrecords.com/news/2025/4/jamie-vardys-rags-to-riches-record-breaking-football-career-as-he-quits-leicester-city'],plans=[
  px('Jamie Vardy earned thirty pounds a week. Six years later, he was champion of England.','stade',[W('jv',.5,'#2a56b0','brun','claire',s='#ffffff')],eff='impact'),
  gp('At sixteen, his club lets him go.','pluie',V('#5b6472','brun','claire'),'triste'),
  px('So he works in a factory. And plays in the eighth division.','quartier',[W('jv',.3,'#5b6472','brun','claire',vers=.7)]),
  px('Leicester pay one million pounds for him. He is twenty-five.','vestiaire',[W('jv',.36,'#2a56b0','brun','claire',s='#ffffff'),W('co',.68,'#1b1f2a','gris','claire')]),
  px('2015. He scores. The next match, he scores.','stade',[W('jv',.5,'#2a56b0','brun','claire',s='#ffffff',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  tx('Eleven matches in a row.','*11*','IN A ROW.'),
  px('A Premier League record. And Leicester win the league.','stade_nuit',[W('jv',.5,'#2a56b0','brun','claire',s='#ffffff',act='celebre'),W('a',.25,'#2a56b0','noir','foncee',s='#ffffff',act='celebre'),W('b',.75,'#2a56b0','blond','claire',s='#ffffff',act='celebre')],eff='impact'),
  gp('Still think it is too late for you?','stade',V('#2a56b0','brun','claire'),'sourire','zoom')]),
 dict(id='vrai-chilavert',titre='The Goalkeeper Who Scored a Hat-Trick',petit='The goalkeeper',grand='Scored a hat-trick',var=dict(tiktok=dict(petit='Penalty number three',grand='Same keeper'),instagram=dict(petit='Your keeper',grand='After one good game')),question='Would you let your keeper take them? 👇',desc='José Luis Chilavert, Vélez, 28 November 1999.',tags=['#chilavert','#goalkeeper','#footballhistory','#football'],
  faits=['On 28 November 1999 José Luis Chilavert scored three penalties for Vélez in a 6-1 win over Ferro Carril Oeste','He was the first goalkeeper known to score a hat-trick in professional football'],src=['https://www.guinnessworldrecords.com/world-records/73511-most-goals-scored-by-a-goalkeeper-in-one-game','https://www.planetfootball.com/nostalgia/jose-luis-chilavert-hat-trick-penalties-velez-sarsfield-ferril-paraguay'],plans=[
  px('Three goals in one match. And he is the goalkeeper.','stade',[W('ch',.5,'#6b3fa0','noir','mate',act='garde')],eff='impact'),
  px('Argentina, 1999. Velez get a penalty. Chilavert leaves his goal.','stade',[W('ch',.2,'#6b3fa0','noir','mate',vers=.75)]),
  px('He walks past everybody. He scores.','stade',[W('ch',.5,'#6b3fa0','noir','mate',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  px('Second penalty. Here he comes again. Goal.','stade',[W('ch',.5,'#6b3fa0','noir','mate',act='tir',prof=.8)],True,B([.52,.8],t=.15),'impact'),
  gp('The other goalkeeper has seen enough.','stade',V('#3fb950','brun','claire'),'pleure'),
  px('Third penalty. Guess who.','stade',[W('ch',.2,'#6b3fa0','noir','mate',vers=.7)]),
  px('Hat-trick.','stade_nuit',[W('ch',.5,'#6b3fa0','noir','mate',act='celebre')],eff='impact'),
  gp('No goalkeeper had ever done that before.','stade_nuit',V('#6b3fa0','noir','mate',True),'sourire','zoom')]),
 dict(id='vrai-scorpion',titre='He Could Have Just Caught It',petit='Wembley, 1995',grand='Just catch it',var=dict(tiktok=dict(petit='Easy save',grand='He jumps forward'),instagram=dict(petit='Every keeper',grand='When someone is filming')),question='Genius or crazy? 👇',desc='René Higuita, Wembley, 6 September 1995. The scorpion kick.',tags=['#higuita','#scorpionkick','#wembley','#goalkeeper'],
  faits=['On 6 September 1995 René Higuita cleared a Jamie Redknapp ball with a scorpion kick at Wembley','The linesman had already flagged for offside','England-Colombia ended 0-0; his nickname was El Loco'],src=['https://inside.fifa.com/news/colombia-s-scorpion-king-25-years-on','https://www.thescore.com/chlg/news/824493'],plans=[
  px("The easiest save of his life. He didn't use his hands.",'stade',[W('rh',.5,'#e8742c','noir','foncee',act='garde')],True,eff='impact'),
  px('Wembley, 1995. England, Colombia. A friendly. Nothing is happening.','stade',[W('a',.3,'#f4f4f4','brun','claire',s='#26304f'),W('b',.7,'#f6d021','noir','foncee',s='#2a56b0')]),
  px('Jamie Redknapp hits a bad cross. It floats towards goal.','stade',[W('jr',.3,'#f4f4f4','brun','claire',s='#26304f',act='tir',prof=.9)],True,B([.35,.85],[.5,.3],lob=True)),
  gp('René Higuita can catch it. With his eyes closed.','stade',V('#e8742c','noir','foncee',True),'neutre'),
  px('He lets it go over his head...','stade',[W('rh',.5,'#e8742c','noir','foncee')],True,B([.5,.8],[.5,.2],lob=True)),
  px('...dives forward, and kicks it away with his heels.','stade',[W('rh',.4,'#e8742c','noir','foncee',vers=.6,act='tombe')],True,B([.5,.3],[.8,.9],lob=True),'impact'),
  gp('The whole stadium looks like this.','stade',V('#5b6472','blond','claire'),'choc'),
  px('And the flag was already up for offside. He did it for nothing.','stade',[W('rh',.5,'#e8742c','noir','foncee',act='celebre')])]),
 dict(id='vrai-buffon',titre='Buffon Was a Midfielder',petit='Buffon, age 12',grand='Still a midfielder',var=dict(tiktok=dict(petit='One match on TV',grand='He changes position'),instagram=dict(petit='The player',grand='Who changed your life')),question='Which player made YOU start? 👇',desc='Gianluigi Buffon and Thomas N’Kono. One World Cup, one idea, one career.',tags=['#buffon','#nkono','#cameroon','#goalkeeper'],
  faits=["Buffon played in midfield as a child and became a goalkeeper after watching Thomas N'Kono at the 1990 World Cup when he was 12","He won the 2006 World Cup and named his first son Louis Thomas after N'Kono"],src=['https://myjoyonline.com/gianluigi-buffon-how-cameroon-great-thomas-nkono-inspired-the-italy-legends-career',"https://en.wikipedia.org/wiki/Thomas_N%27Kono"],plans=[
  px("Buffon wasn't a goalkeeper. He was a midfielder.",'quartier',[W('gb',.5,'#2a56b0','brun','claire',s='#ffffff')],eff='impact'),
  gp('He is twelve. He wants to score goals.','quartier',V('#2a56b0','brun','claire'),'sourire'),
  px('Summer 1990. The World Cup is on TV. Cameroon are playing.','chambre',[W('gb',.5,'#2a56b0','brun','claire',s='#ffffff')]),
  px("And their goalkeeper is flying. His name is Thomas N'Kono.",'stade',[W('tn',.5,'#3fb950','noir','tres_foncee',vers=.3,act='tombe')],True,B([.6,.9],[.32,.3]),'impact'),
  gp('The kid decides, right there. I want to do that.','chambre',V('#2a56b0','brun','claire'),'choc'),
  px('Sixteen years later, he wins the World Cup. In goal.','stade_nuit',[W('gb',.5,'#f2c230','brun','claire',act='celebre')],True,eff='impact'),
  px('Then his first son is born.','quartier',[W('gb',.4,'#5b6472','brun','claire'),W('ls',.62,'#f2c230','brun','claire',t=1)]),
  gp('He names him Louis Thomas.','stade',V('#3fb950','noir','tres_foncee'),'sourire','zoom')]),
 dict(id='vrai-pizza',titre='The Pizza Behind the 5,000-1 Title',petit='5,000 to 1',grand='He promised pizza',var=dict(tiktok=dict(petit='No clean sheet',grand='No pizza'),instagram=dict(petit='No goals against',grand='Free pizza')),question='What would your coach have to promise? 👇',desc='Claudio Ranieri, Leicester, October 2015. The best motivation in football.',tags=['#ranieri','#leicester','#premierleague','#footballstories'],
  faits=['Ranieri promised Leicester players pizza for their first clean sheet in 2015-16','It came in a 1-0 win over Crystal Palace; he then made them make their own pizzas','Leicester won the 2015-16 Premier League at 5000-1'],src=['https://www.lcfc.com/news/432264','https://www.eurosport.co.uk/football/premier-league/2015-2016/leicester-city-s-premier-league-title-win-the-greatest-underdog-story-of-all_sto5521114/story.shtml'],plans=[
  px('Leicester kept letting in goals. So the coach promised pizza.','vestiaire',[W('cr',.5,'#1b1f2a','gris','claire')],eff='impact'),
  px('2015. Match after match, they concede. Every time.','stade',[W('gk',.5,'#3fb950','blond','claire',act='triste')],True,B([.5,.9])),
  gp('Claudio Ranieri tries everything. Then he remembers he is Italian.','vestiaire',V('#1b1f2a','gris','claire'),'sourire'),
  px('No goals against, and pizza is on me.','vestiaire',[W('cr',.3,'#1b1f2a','gris','claire',act='celebre'),W('a',.6,'#2a56b0','brun','claire',s='#ffffff'),W('b',.8,'#2a56b0','noir','foncee',s='#ffffff')]),
  px('Next match. Crystal Palace. One-nil. Clean sheet.','stade',[W('gk',.5,'#3fb950','blond','claire',act='celebre')],True,eff='impact'),
  gp('He takes them to the pizzeria. And there is no pizza.','quartier',V('#2a56b0','brun','claire'),'choc'),
  px('He says: you work for everything. Make your own.','quartier',[W('cr',.3,'#1b1f2a','gris','claire'),W('a',.6,'#f4f4f4','brun','claire'),W('b',.8,'#f4f4f4','noir','foncee')]),
  px('That season, they won the league. At five thousand to one.','stade_nuit',[W('cr',.5,'#1b1f2a','gris','claire',act='celebre'),W('a',.25,'#2a56b0','brun','claire',s='#ffffff',act='celebre'),W('b',.75,'#2a56b0','noir','foncee',s='#ffffff',act='celebre')],eff='impact')]),
 dict(id='vrai-hadary',titre='First World Cup Match. Age 45.',petit='World Cup debut',grand='Age 45',var=dict(tiktok=dict(petit='45 years old',grand='Penalty against him'),instagram=dict(petit='Too old?',grand='Penalty saved')),question='Too old? Never? 👇',desc='Essam El Hadary, Egypt, World Cup 2018. The oldest player the World Cup had ever seen.',tags=['#elhadary','#egypt','#worldcup','#goalkeeper'],
  faits=['Essam El Hadary made his World Cup debut on 25 June 2018 aged 45 years and 161 days','He saved a penalty against Saudi Arabia; Egypt lost 2-1','He made his Egypt debut in 1996'],src=['https://inside.fifa.com/tournaments/mens/worldcup/2018russia/news/el-hadary-world-cup-history-2968573','https://www.guinnessworldrecords.com/world-records/oldest-player-to-make-a-fifa-world-cup-finals-debut'],plans=[
  px('His first World Cup match. He is forty-five years old.','stade',[W('eh',.5,'#3fb950','noir','mate',act='garde')],True,eff='impact'),
  px('Essam El Hadary first played for Egypt in 1996. And he waited.','quartier',[W('eh',.3,'#3fb950','noir','mate',vers=.7)]),
  tx('Twenty-two years.','*22*','YEARS.'),
  px('2018. Saudi Arabia, Egypt. Finally, he starts.','stade',[W('eh',.5,'#3fb950','noir','mate',act='celebre')]),
  gp('Then the referee points to the spot. Penalty. Against him.','stade',V('#3fb950','noir','mate',True),'determine'),
  px('He flies. He saves it.','stade',[W('eh',.5,'#3fb950','noir','mate',vers=.3,act='tombe'),W('s',.55,'#f4f4f4','noir','mate',act='tir',prof=.95)],True,B([.55,.9],[.32,.3],t=.15),'impact'),
  px('The oldest player the World Cup had ever seen.','stade_nuit',[W('eh',.5,'#3fb950','noir','mate',act='celebre')]),
  gp('Too old for what, exactly?','stade_nuit',V('#3fb950','noir','mate',True),'sourire','zoom')]),
]
vrai+=[
 dict(id='vrai-tunnel',titre='What Roy Keane Said in the Tunnel',petit='Highbury, 2005',grand='Before kick-off',var=dict(tiktok=dict(petit='Two captains',grand='One tunnel'),instagram=dict(petit='Your captain',grand='When someone pushes you')),question='Keane or Vieira? 👇',desc='Arsenal vs Manchester United, 1 February 2005.',tags=['#roykeane','#vieira','#premierleague','#footballhistory'],
  faits=['Before Arsenal v Manchester United on 1 February 2005 Patrick Vieira confronted Gary Neville in the Highbury tunnel','Roy Keane stepped in and pointed at the pitch: "I\'ll see you out there"','Referee Graham Poll stood between them','Vieira scored first, Manchester United won 4-2'],src=['https://www.manutd.com/en/news/detail/looking-back-at-the-keane-v-vieira-rivalry-on-anniversary-of-highbury-tunnel-game','https://www.skysports.com/football/news/11670/11823404/manchester-united-vs-arsenal-how-the-battle-of-minds-boiled-over'],plans=[
  px("England's most famous argument happened before kick-off.",'vestiaire',[W('rk',.32,'#c4202e','noir','claire',s='#ffffff'),W('pv',.7,'#8e1a2e','chauve','foncee',s='#ffffff')],eff='impact'),
  px('February 2005. Arsenal against Manchester United. The tunnel.','vestiaire',[W('gn',.25,'#c4202e','brun','claire',s='#ffffff'),W('pv',.6,'#8e1a2e','chauve','foncee',s='#ffffff')]),
  gp('Vieira has a problem with Gary Neville. He tells him.','vestiaire',V('#8e1a2e','chauve','foncee'),'colere'),
  px("Then Roy Keane arrives. Neville's captain.",'vestiaire',[W('gn',.16,'#c4202e','brun','claire',s='#ffffff'),W('rk',.3,'#c4202e','noir','claire',s='#ffffff',vers=.5),W('pv',.78,'#8e1a2e','chauve','foncee',s='#ffffff')],eff='impact'),
  px('The referee has to stand between them.','vestiaire',[W('rk',.26,'#c4202e','noir','claire',s='#ffffff'),W('ref',.5,'#111111','brun','claire',s='#111111'),W('pv',.74,'#8e1a2e','chauve','foncee',s='#ffffff')]),
  gp('"I\'ll see you out there."','vestiaire',V('#c4202e','noir','claire',True),'colere'),
  px('Vieira scores first.','stade_nuit',[W('pv',.5,'#8e1a2e','chauve','foncee',s='#ffffff',act='celebre')],eff='impact'),
  px('Final score. Arsenal, two. United, four.','stade_nuit',[W('rk',.4,'#c4202e','noir','claire',s='#ffffff',act='celebre'),W('gn',.62,'#c4202e','brun','claire',s='#ffffff',act='celebre')],eff='impact')]),
 dict(id='vrai-audition',titre='Zlatan Said No to Arsenal',petit='Zlatan, still a teenager',grand='Number nine',var=dict(tiktok=dict(petit='Arsenal want him',grand='One condition'),instagram=dict(petit='Know your worth',grand='Like a young Zlatan')),question='Would you have done the trial? 👇',desc='Zlatan Ibrahimović and Arsenal, 2000. The transfer that never happened.',tags=['#zlatan','#arsenal','#ajax','#footballstories'],
  faits=['In 2000 Arsenal gave the young Zlatan Ibrahimović a number 9 shirt with his name','Arsène Wenger wanted him to do a trial first','Ibrahimović: "Zlatan doesn\'t do auditions"','He joined Ajax in 2001'],src=['https://www.skysports.com/football/news/7568008/ibra-claims-arsenal-snub','https://english.ahram.org.eg/News/36004.aspx'],plans=[
  px('Arsenal had his shirt ready. Name on it. Number nine.','vestiaire',[W('z',.5,'#c4202e','noir','mate',s='#ffffff')],eff='impact'),
  px('The year 2000. A teenager from Malmö flies to London.','vestiaire',[W('z',.32,'#8ec5ee','noir','mate',s='#ffffff'),W('co',.68,'#1b1f2a','gris','claire')]),
  gp('Zlatan. He is not famous yet.','vestiaire',V('#8ec5ee','noir','mate'),'determine'),
  px('Wenger likes him. But first, he wants a trial.','stade',[W('co',.3,'#1b1f2a','gris','claire'),W('z',.66,'#8ec5ee','noir','mate',s='#ffffff')]),
  gp('"Zlatan doesn\'t do auditions."','stade',V('#8ec5ee','noir','mate'),'determine'),
  px('And he leaves. Without the club. Without the contract.','quartier',[W('z',.3,'#5b6472','noir','mate',vers=.8)],eff='impact'),
  px('One year later, he signs for Ajax. Then Juventus. Inter. Barcelona. Milan.','stade_nuit',[W('z',.5,'#f4f4f4','noir','mate',act='celebre')],eff='impact'),
  gp('The best audition he never did.','stade',V('#1b1f2a','gris','claire'),'triste','zoom')]),
 dict(id='vrai-23',titre='23-0. One Kid Scored All 23.',petit='Final score: 23-0',grand='Same scorer',var=dict(tiktok=dict(petit='He is 13',grand='Goal number 20'),instagram=dict(petit='The friend',grand='Who never passes')),question='Who is he? You know. 👇',desc='Ronaldinho, Porto Alegre, age 13. Still smiling.',tags=['#ronaldinho','#brazil','#footballstories','#football'],
  faits=['At 13 Ronaldinho scored all 23 goals in a 23-0 win for a local team','He was named FIFA World Player of the Year in 2004 and 2005'],src=['https://en.wikipedia.org/wiki/Ronaldinho','https://www.encyclopedia.com/people/sports-and-games/sports-biographies/ronaldinho'],plans=[
  px('Twenty-three nil. And the same kid scored every goal.','quartier',[W('r',.5,'#f6d021','noir','foncee',s='#2a56b0',act='tir')],True,B([.52,.8]),'impact'),
  px('Brazil. He is thirteen.','quartier',[W('r',.5,'#f6d021','noir','foncee',s='#2a56b0')]),
  px('One. Two. Three.','quartier',[W('r',.5,'#f6d021','noir','foncee',s='#2a56b0',act='tir',prof=.8),W('g',.62,'#5b6472','brun','mate',act='tombe',prof=.2)],True,B([.52,.8])),
  gp('Imagine being the goalkeeper.','quartier',V('#5b6472','brun','mate'),'pleure'),
  px('Nineteen. Twenty. Twenty-one.','quartier',[W('r',.5,'#f6d021','noir','foncee',s='#2a56b0',act='celebre')],eff='impact'),
  tx('Twenty-three.','*23*','- 0.'),
  gp('The local press writes about the boy. Always smiling.','quartier',V('#f6d021','noir','foncee'),'sourire'),
  px('Eleven years later, he is voted best player in the world.','stade_nuit',[W('r',.5,'#7a2a55','noir','foncee',s='#26345f',act='celebre')],eff='impact'),
  gp('Ronaldinho.','stade_nuit',V('#7a2a55','noir','foncee'),'sourire','zoom')]),
 dict(id='vrai-grece',titre='150-1. They Won the Euro.',petit='Odds: 150 to 1',grand='Euro champions',var=dict(tiktok=dict(petit='They beat the hosts',grand='Twice'),instagram=dict(petit='Nobody believed',grand='Except one dressing room')),question='Bigger shock: Greece or Leicester? 👇',desc='Greece, Euro 2004. The hosts lost to them twice.',tags=['#greece','#euro2004','#footballhistory','#football'],
  faits=['Greece had never won a match at a final tournament before Euro 2004','Bookmakers offered odds of up to 150-1','They beat hosts Portugal in the opening match and in the final','They beat France 1-0 in the quarter-final','Angelos Charisteas scored the only goal of the final in the 57th minute'],src=['https://www.uefa.com/uefaeuro/history/news/025f-0fc9efea527b-e034aa1fe430-1000--stars-recall-greece-s-euro-2004-triumph-against-the-odds','https://en.wikipedia.org/wiki/UEFA_Euro_2004_final'],plans=[
  px('They had never won a single match at a big tournament. Not one.','stade',[W('g1',.5,'#f4f4f4','noir','mate',s='#2a56b0')],eff='impact'),
  px('Euro 2004. Greece. The bookmakers say: a hundred and fifty to one.','stade',[W('g1',.3,'#f4f4f4','noir','mate',s='#2a56b0'),W('g2',.5,'#f4f4f4','brun','mate',s='#2a56b0'),W('g3',.7,'#f4f4f4','noir','mate',s='#2a56b0')]),
  px('First match. Against the hosts, Portugal. Greece win.','stade',[W('g1',.5,'#f4f4f4','noir','mate',s='#2a56b0',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  gp('Just luck. Right?','stade',V('#c4202e','brun','claire'),'sourire'),
  px('Quarter-final. France, the holders. One-nil. Out.','stade_nuit',[W('g1',.35,'#f4f4f4','noir','mate',s='#2a56b0',act='celebre'),W('f',.7,'#26345f','noir','foncee',s='#ffffff',act='triste')]),
  px('The final. Portugal again. In Lisbon.','stade_nuit',[W('p',.32,'#c4202e','brun','mate',s='#1f6f43'),W('g1',.68,'#f4f4f4','noir','mate',s='#2a56b0')]),
  px('Fifty-seventh minute. One corner. One header.','stade_nuit',[W('g1',.5,'#f4f4f4','noir','mate',s='#2a56b0',prof=.4)],True,B([.95,.4],[.5,.6],lob=True),'impact'),
  gp('The hosts lost to Greece. Twice.','stade_nuit',V('#c4202e','brun','claire'),'pleure')]),
 dict(id='vrai-serviette',titre="Messi's First Contract Was a Napkin",petit='Sold for $965,000',grand='A paper napkin',var=dict(tiktok=dict(petit='No paper',grand='So he took a napkin'),instagram=dict(petit='The best thing',grand='Ever written on a napkin')),question='What would you have written on it? 👇',desc='Barcelona, 14 December 2000. Messi is 13.',tags=['#messi','#barcelona','#footballhistory','#football'],
  faits=['On 14 December 2000 Barcelona director Carles Rexach committed the club to signing Lionel Messi on a napkin at a tennis club','Messi was 13','The napkin was sold at auction in May 2024 for £762,400, about $965,000'],src=['https://www.npr.org/2024/05/18/1252319131/lionel-messi-first-contract-barcelona-auction-soccer-napkin','https://global.espn.com/football/story/_/id/40164590/lionel-messi-famous-barcelona-napkin-sold-auction'],plans=[
  og(px('This napkin sold for almost a million dollars.','quartier',[W('m',.32,'#5b6472','brun','claire',t=1.6)],eff='impact'),('serviette',.68,.65,2)),
  px('Barcelona, December 2000. A boy of thirteen. Very small. Very good.','stade',[W('m',.5,'#7a2a55','brun','claire',s='#26345f',t=1.6)],None,B([.56,.6],[.6,.62])),
  px('He did the trial. Now his father waits. And waits.','quartier',[W('p',.35,'#5b6472','brun','claire'),W('m',.62,'#5b6472','brun','claire',t=1.6)]),
  gp('He is losing patience. He could take his son home.','quartier',V('#5b6472','brun','claire'),'triste'),
  px("A Barcelona director meets the agent. At a tennis club. There's no paper.",'quartier',[W('d',.35,'#1b1f2a','gris','claire'),W('ag',.68,'#26345f','brun','claire')]),
  og(px('So he takes a napkin. And he writes: we sign the boy.','quartier',[W('d',.34,'#1b1f2a','gris','claire')],eff='impact'),('serviette',.68,.65,2)),
  px('He becomes the top scorer in the history of the club.','stade_nuit',[W('m',.5,'#7a2a55','brun','claire',s='#26345f',act='celebre')],eff='impact'),
  gp('Keep your napkins.','stade_nuit',V('#7a2a55','brun','claire'),'sourire','zoom')]),
 dict(id='vrai-pickles',titre='A Dog Found the Stolen World Cup',petit='World Cup 1966',grand='Trophy stolen',var=dict(tiktok=dict(petit='Police: nothing',grand='The dog: found it'),instagram=dict(petit='Man of the tournament',grand='Was a dog')),question='Best signing of 1966? 👇',desc='Pickles, London, 27 March 1966. Good boy.',tags=['#worldcup','#1966','#footballhistory','#dog'],
  faits=['The World Cup trophy was stolen in London in March 1966','A dog called Pickles found it on 27 March 1966, wrapped in newspaper, while out with his owner','Pickles was invited to the players\' celebration banquet after England won'],src=['https://en.wikipedia.org/wiki/Pickles_(dog)','https://www.si.com/soccer/dog-saved-1966-world-cup-pickles-stolen-trophy'],plans=[
  og(px('1966. Four months before the World Cup, somebody steals it.','vestiaire',[W('v',.32,'#1b1f2a','bonnet','claire',vers=.18)],eff='impact'),('trophee',.62,.65,1.9)),
  px('London. The police look everywhere. Nothing.','rue_nuit',[W('p1',.32,'#26345f','brun','claire',s='#26345f'),W('p2',.68,'#26345f','noir','claire',s='#26345f')]),
  og(px('One week later, a man walks his dog.','rue_nuit',[W('m',.34,'#5b6472','brun','claire')]),('chien',.6,.65,1.4)),
  og(px('The dog stops. He smells something. A parcel.','quartier',[W('m',.26,'#5b6472','brun','claire')],eff='impact'),('chien',.5,.65,1.4),('papier',.8,.65,1.1)),
  gp('Wrapped in newspaper. And inside...','quartier',V('#5b6472','brun','claire'),'choc'),
  og(px('The World Cup. Found by a dog called Pickles.','quartier',[W('m',.24,'#5b6472','brun','claire',act='celebre')],eff='impact'),('chien',.52,.65,1.4),('trophee',.8,.65,1.4)),
  px('That summer, England win it.','stade',[W('e',.4,'#c4202e','brun','claire',s='#ffffff',act='celebre'),W('f',.62,'#c4202e','blond','claire',s='#ffffff',act='celebre')]),
  og(px('And Pickles is invited to the party. With the players.','vestiaire',[W('e',.26,'#c4202e','brun','claire',s='#ffffff',act='celebre')],eff='impact'),('chien',.58,.65,1.6))]),
 dict(id='vrai-ceni',titre='The Goalkeeper With More Than 100 Goals',petit='Over 100 goals',grand='Goalkeeper',var=dict(tiktok=dict(petit='The keeper',grand='Takes the free kick'),instagram=dict(petit='Your striker',grand='Has fewer goals')),question='Does your striker have more goals than him? 👇',desc='Rogério Ceni, São Paulo. Goal number 100: 27 March 2011, a free kick against Corinthians.',tags=['#rogerioceni','#saopaulo','#goalkeeper','#footballhistory'],
  faits=['On 27 March 2011 goalkeeper Rogério Ceni scored the 100th goal of his career, a free kick in a 2-1 win over Corinthians','He finished with about 130 goals'],src=['https://www.fourfourtwo.com/news/goalkeeper-rogerio-scores-100th-goal','https://www.lance.com.br/sao-paulo/video-centesimo-gol-de-rogerio-ceni-pelo-sao-paulo-completa-12-anos-relembre.html'],plans=[
  px('He has scored more than a hundred goals. Look at his gloves.','stade',[W('rc',.5,'#d9b43a','brun','claire',act='garde')],eff='impact'),
  px('Rogério Ceni. São Paulo. Goalkeeper.','stade',[W('rc',.5,'#d9b43a','brun','claire',act='garde')],True),
  px('Free kick? He leaves his goal. He crosses the whole pitch.','stade',[W('rc',.12,'#d9b43a','brun','claire',vers=.8,act='court')],eff='impact'),
  px('March 2011. Against Corinthians. The big rivals.','stade_nuit',[W('rc',.34,'#d9b43a','brun','claire'),W('c1',.62,'#f4f4f4','noir','foncee'),W('c2',.76,'#f4f4f4','brun','mate')]),
  gp('He has ninety-nine goals.','stade_nuit',V('#d9b43a','brun','claire'),'determine'),
  px('Over the wall. Top corner.','stade_nuit',[W('rc',.5,'#d9b43a','brun','claire',prof=.9,act='tir')],True,B([.52,.9],lob=True),'impact'),
  tx('One hundred.','*100*','GOALS.'),
  gp('Then he has to run back. Fast.','stade_nuit',V('#d9b43a','brun','claire'),'choc','zoom')]),
 dict(id='vrai-avion',titre='The Footballer Who Refused to Fly',petit='World-class player',grand='He never flies',var=dict(tiktok=dict(petit='The team flies',grand='He takes the car'),instagram=dict(petit='That one friend',grand='Who drives 12 hours')),question='Plane, train or car? 👇',desc='Dennis Bergkamp. The fear, the clause, the career anyway.',tags=['#bergkamp','#arsenal','#netherlands','#footballstories'],
  faits=['After the 1994 World Cup in the United States Dennis Bergkamp stopped flying','A flight with the Dutch team had engine trouble and a journalist joked about a bomb','His Arsenal contract accepted that he would not fly to matches'],src=['https://www.irishtimes.com/sport/hold-the-back-page-1.590021','https://www.sportsmole.co.uk/off-the-pitch/ajax/news/bergkamp-ill-never-fly-again_107098.html'],plans=[
  px('He could control any ball in the world. He could not take a plane.','stade',[W('db',.5,'#c4202e','blond','claire',s='#ffffff')],None,B([.55,.6],[.56,.5]),'impact'),
  px('1994. The World Cup, in America. The Dutch team is on a plane.','vestiaire',[W('db',.3,'#ff7a1a','blond','claire'),W('a',.5,'#ff7a1a','brun','claire'),W('b',.7,'#ff7a1a','noir','foncee')]),
  px('Engine trouble. And a journalist makes a joke. About a bomb.','vestiaire',[W('j',.35,'#5b6472','brun','claire'),W('db',.68,'#ff7a1a','blond','claire',act='triste')],eff='impact'),
  gp('Dennis Bergkamp decides. Never again.','vestiaire',V('#ff7a1a','blond','claire'),'choc'),
  px('Arsenal sign him anyway. It is even in his contract.','vestiaire',[W('co',.34,'#1b1f2a','gris','claire'),W('db',.66,'#c4202e','blond','claire',s='#ffffff')]),
  px('When the team flies, he takes the car. Or the train. Or he stays home.','quartier',[W('db',.2,'#5b6472','blond','claire',vers=.8)]),
  px('Eleven seasons. Three league titles.','stade_nuit',[W('db',.5,'#c4202e','blond','claire',s='#ffffff',act='celebre')],eff='impact'),
  gp('On the ground.','stade_nuit',V('#c4202e','blond','claire'),'sourire','zoom')]),
]
vrai+=[
 dict(id='vrai-bus',titre='A Bus Ticket Cost Them Ronaldo',petit='He passed the trial',grand='No bus money',var=dict(tiktok=dict(petit='One bus ticket',grand='Worst saving ever'),instagram=dict(petit='The boy they sent home',grand='Won two World Cups')),question='Worst decision a club ever made? 👇',desc='Ronaldo Nazário, Flamengo and the price of a bus ride, Rio de Janeiro.',tags=['#ronaldo','#r9','#brazil','#footballstories'],
  faits=['As a boy Ronaldo Nazário had a trial with Flamengo but could not afford the bus fares and the club did not help','He joined São Cristóvão instead','He won the World Cup in 1994 and 2002'],src=['https://www.planetfootball.com/in-depth/the-making-of-o-fenomeno-in-brazil-it-was-as-if-he-had-come-from-the-moon','https://www.theringer.com/2022/8/17/23302934/22-goals-ronaldo-2002-south-korea-japan-world-cup'],plans=[
  px('A big club lost Ronaldo. Because of a bus ticket.','quartier',[W('r',.5,'#5b6472','r9','mate',t=1.6)],eff='impact'),
  px('Rio de Janeiro. He gets a trial at Flamengo. His favourite club.','stade',[W('r',.5,'#5b6472','noir','mate',act='tir',prof=.8,t=1.6)],True,B([.52,.8])),
  gp('They like him. They say: come back.','stade',V('#5b6472','noir','mate'),'sourire'),
  px('But there is no money for the bus.','quartier',[W('r',.5,'#5b6472','noir','mate',act='triste',t=1.6)]),
  px('He asks the club for help. The answer is no.','vestiaire',[W('co',.34,'#1b1f2a','gris','claire'),W('r',.68,'#5b6472','noir','mate',act='triste',t=1.6)],eff='impact'),
  px('So he plays for a small club, closer to home.','quartier',[W('r',.3,'#f4f4f4','noir','mate',vers=.7,t=1.6)],None,B([.36,.6],[.76,.62])),
  px('At seventeen, he goes to the World Cup. In 2002, he scores twice in the final.','stade_nuit',[W('r',.5,'#f6d021','r9','mate',s='#2a56b0',act='celebre')],eff='impact'),
  gp('Somebody at Flamengo saved a few coins.','quartier',V('#1b1f2a','gris','claire'),'pleure','zoom')]),
 dict(id='vrai-six',titre='Six Minutes. Then His Knee Gave Way.',petit='Ronaldo is back',grand='Six minutes later',var=dict(tiktok=dict(petit='Doctors told him',grand='Never again'),instagram=dict(petit='For anyone injured',grand='Read this one')),question='Greatest comeback in football? 👇',desc='Ronaldo Nazário, Rome, 12 April 2000. Then the World Cup, 2002.',tags=['#ronaldo','#r9','#comeback','#worldcup'],
  faits=['On 12 April 2000, in the Coppa Italia final first leg against Lazio, Ronaldo came back from a knee injury and lasted about six minutes','Doctors told him he would not play again, he said','He scored eight goals at the 2002 World Cup, two of them in the final against Germany'],src=['https://www.fourfourtwo.com/performance/training/ronaldos-kneecap-exploded-it-was-his-thigh','https://www.fourfourtwo.com/features/ronaldos-2002-world-cup-redemption-according-him-moment-i-felt-complete'],plans=[
  px('He waited five months to come back. It lasted six minutes.','stade_nuit',[W('r',.5,'#2456b8','chauve','mate',s='#1b1f2a',vers=.62)],None,B([.55,.6],[.68,.62]),'impact'),
  px('Rome, April 2000. Ronaldo. Best player in the world. One bad knee.','stade_nuit',[W('r',.5,'#2456b8','chauve','mate',s='#1b1f2a')]),
  px('He runs at the defence. A stepover. Nobody touches him.','stade_nuit',[W('r',.4,'#2456b8','chauve','mate',s='#1b1f2a',vers=.6),W('l',.82,'#8ec5ee','brun','claire',s='#ffffff')],None,B([.44,.6],[.64,.62]),'impact'),
  px('He falls. The knee is gone.','stade_nuit',[W('r',.5,'#2456b8','chauve','mate',s='#1b1f2a',act='tombe')],eff='impact'),
  gp('Doctors tell him: you will never play again.','vestiaire',V('#5b6472','chauve','mate'),'pleure'),
  px('He misses a whole season. He starts again from zero.','quartier',[W('r',.15,'#5b6472','chauve','mate',vers=.6,act='court')]),
  px('World Cup 2002. The final. Two goals.','stade_nuit',[W('r',.5,'#f6d021','r9','mate',s='#2a56b0',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  gp('Eight goals. World champion. On that knee.','stade_nuit',V('#f6d021','r9','mate'),'sourire','zoom')]),
 dict(id='vrai-robson',titre='The Goal That Broke His Own Coach',petit='Watch the coach',grand='Not the goal',var=dict(tiktok=dict(petit='They pull his shirt',grand='He keeps running'),instagram=dict(petit='Your face',grand='When your friend does that')),question='Best solo goal ever? 👇',desc='Ronaldo Nazário, Compostela v Barcelona, 12 October 1996.',tags=['#ronaldo','#r9','#barcelona','#footballhistory'],
  faits=['On 12 October 1996 Ronaldo ran from his own half through the Compostela defence and scored for Barcelona, who won 5-1','Coach Bobby Robson put his hands on his head','He scored 47 goals that season, his only one at Barcelona'],src=['https://www.fcbarcelona.com/en/news/2286801/on-this-day-25-years-ago-ronaldos-legendary-goal-against-compostela','https://www.fourfourtwo.com/us/features/year-zero-making-ronaldo-barcelona-199697'],plans=[
  px('His own coach could not believe this goal.','stade_nuit',[W('br',.5,'#1b1f2a','gris','claire',s='#1b1f2a',act='celebre')],eff='impact'),
  px('October 1996. Ronaldo is twenty. He gets the ball in his own half.','stade_nuit',[W('r',.3,'#7a2a55','chauve','mate',s='#26345f')],None,B([.36,.6],[.36,.62])),
  px('One pulls his shirt. He keeps running.','stade_nuit',[W('d',.14,'#f4f4f4','brun','claire',s='#2a56b0',vers=.42,act='court'),W('r',.26,'#7a2a55','chauve','mate',s='#26345f',vers=.6,act='court')],None,B([.3,.6],[.66,.62]),'impact'),
  px('Two more. He goes between them.','stade_nuit',[W('d1',.34,'#f4f4f4','noir','claire',s='#2a56b0',act='tombe'),W('r',.4,'#7a2a55','chauve','mate',s='#26345f',vers=.6,act='court'),W('d2',.76,'#f4f4f4','brun','claire',s='#2a56b0',act='tombe')],None,B([.44,.6],[.66,.62])),
  px('Then the box. Then the net.','stade_nuit',[W('r',.5,'#7a2a55','chauve','mate',s='#26345f',act='tir',prof=.8)],True,B([.52,.8]),'impact'),
  gp('On the bench, Bobby Robson holds his head in his hands.','stade_nuit',V('#1b1f2a','gris','claire'),'choc'),
  tx('Forty-seven goals that season. His only season there.','*47* GOALS.','ONE SEASON.')]),
]
KR=[x for x in vrai if x['id']=='vrai-krul'][0];KR['de'],KR['a']='2027-01-25','2027-03-01'      # le même fait passe déjà le 4 janvier dans « What do you do? »
KR['plans'][-1]=ob(KR['plans'][-1],('banc',.5,.62))
dave+=[
 dict(id='dave-etude',titre='A Study About Goalkeepers',petit='New study',grand='Goalkeepers are better',de='2026-12-29',a='2027-01-20',question='Which position is the smartest? 👇',desc='According to a study Dave just made up.',plans=[
  og(px('New study. Goalkeepers are smarter, funnier and better looking.','vestiaire',[D(.36)],eff='impact'),('papier',.7,.65,2)),
  gp('The strikers are not happy.','vestiaire',dict(peau='foncee',cheveux='noir',maillot='#2a56b0',barbe=False),'colere'),
  tx('One hundred percent of people agreed.','*100%*','AGREED.'),
  px('"How many people did you ask?"','vestiaire',[O('a',.36),D(.68)]),
  gp('"One."','vestiaire',DV,'neutre'),
  px('"Who?"','vestiaire',[O('a',.36),D(.68)]),
  gp('"A goalkeeper."','vestiaire',DV,'sourire')]),
 dict(id='dave-2027',titre="Big Dave's 2027 Resolutions",petit='New year',grand='New Dave',de='2026-12-31',a='2027-01-05',question='Which one will you break first? 👇',desc='It lasted until lunch. What is your football resolution?',plans=[
  px('January first. Big Dave has three resolutions.','quartier',[D(.5)],eff='impact'),
  og(px('One. No more sandwiches.','quartier',[D(.4,act='triste')]),('sandwich',.72,.7)),
  px('Two. Train every day.','quartier',[D(.25,.75)]),
  gp('Three. Never shout at the referee again.','stade',DV,'determine'),
  px('January second.','stade',[D(.4),R(.72)],eff='impact'),
  gp('"REF! That is NEVER a foul!"','stade',DV,'colere'),
  og(px('He said it with his mouth full.','stade',[D(.4)],eff='impact'),('sandwich',.66,.62))]),
 dict(id='dave-mercato',titre='The Transfer Window Is Open',petit='Transfer window',grand='His phone rings',de='2027-01-02',a='2027-01-12',question='Which club should sign Big Dave? 👇',desc='The transfer window is open. So is the oven.',plans=[
  og(px('The transfer window is open. Big Dave puts his phone on the table.','vestiaire',[D(.36)],eff='impact'),('telephone',.7,.65,2)),
  gp('It rings. The whole team stops.','vestiaire',dict(peau='foncee',cheveux='noir',maillot='#3fb950',barbe=False),'choc'),
  px('"Yes. Yes. I understand."','vestiaire',[D(.5),O('a',.2),O('b',.82)]),
  gp('He hangs up. He is crying.','vestiaire',DV,'pleure'),
  px('"Big club?"','vestiaire',[O('a',.34),D(.68)]),
  px('"Mum."','vestiaire',[D(.5)],eff='impact'),
  gp('"Dinner is ready."','vestiaire',DV,'sourire')]),
 dict(id='dave-toty',titre='Big Dave for Team of the Year',petit='Team of the Year',grand='Vote for Dave',de='2027-01-05',a='2027-01-15',question='Who is YOUR goalkeeper of the year? 👇',desc='Eleven votes. One suspicious voter. Who is in your team of the year?',plans=[
  px('Team of the Year. Everybody can vote.','stade_nuit',[D(.5,act='celebre')],eff='impact'),
  gp('Big Dave voted.','chambre',DV,'determine'),
  px('Goalkeeper: Big Dave. Defence: Big Dave, four times.','stade',[D(.2),D(.4),D(.6),D(.8)]),
  px('Midfield: Dave. Dave. And Dave.','stade',[D(.25),D(.5),D(.75)]),
  px('Up front? Nobody. He never passes the ball anyway.','stade',[D(.5)],True),
  gp('He got eleven votes.','stade_nuit',DV,'sourire'),
  px('All from the same phone.','stade_nuit',[D(.36,act='triste')],eff='impact')]),
]
dave[-1]['plans'][-1]=og(dave[-1]['plans'][-1],('telephone',.7,.65,2))
VAR={
 'dave-var':('VAR check','He turns pale','Every team','Has a Big Dave'),'dave-notes':('How does he know','Three saves in a row','Your goalkeeper','Has a system'),
 'dave-wall':('Free kick','Seven in the wall','Your keeper','On every free kick'),'dave-talk':('Best speech ever','Wrong room','Your captain','At half-time'),
 'dave-corner':('Empty goal','Run, Dave, run','Your keeper','In the 94th minute'),
 'choice-pen':('He is 17','You give him the ball','A real captain','Gives it away'),'choice-sub':('One man','Still clapping','The person','Who never missed a game'),
 'choice-own':('Own goal','The bus is silent','Own goal','Real teammates'),'choice-brothers':('Last man','You slide on your brother','Two brothers','Two shirts'),
 'choice-boots':('He scored three',"In his dad's boots","Dad's boots",'Two sizes too big'),
 'dave-etude':('Science says','Goalkeepers win','Tell your strikers','Goalkeepers are better'),'dave-2027':('It lasted','One day','My resolutions','Lasted one day'),
 'dave-mercato':('He is crying','Big club?','Every January','Same phone call'),'dave-toty':('One team','Eleven Big Daves','Team of the Year','According to Dave')}
# ------- lot du 28/12 au soir : 6 Big Dave, 4 One Choice
NAN=lambda x,vers=None,act='debout',**k:P('nan',x,vers,act,m='#a05ac0',s='#26345f',peau='claire',ch='gris',**k)
NV=dict(peau='claire',cheveux='gris',maillot='#a05ac0',barbe=False)
MA=lambda x,vers=None,act='debout',**k:P('mas',x,vers,act,**{**dict(m='#3fb950',s='#1b1f2a',peau='mate',ch='brun',t=1.4),**k})
MV=dict(peau='mate',cheveux='brun',maillot='#3fb950',barbe=False)
dave+=[
 dict(id='dave-nan',titre='Big Dave Explains Offside to His Nan',petit='Nan asks Dave',grand='What is offside?',question='Can YOU explain offside in one sentence? 👇',desc='Salt, pepper, ketchup. Send this to someone who still does not get it.',plans=[
  ob(px("Big Dave's nan asks him to explain offside.",'chambre',[D(.32),NAN(.62)],eff='impact'),('ketchup',.85,.62)),
  px('"Right. The salt is the striker. The pepper is the defender."','chambre',[D(.34,act='celebre'),NAN(.68)]),
  gp('Nan nods.','chambre',NV,'neutre'),
  og(px('Twenty minutes later. "So the ketchup is offside?"','chambre',[D(.25,act='triste'),NAN(.52)]),('ketchup',.8,.65,1.8)),
  gp('"No, Nan. The ketchup is the referee."','chambre',DV,'triste'),
  px('Nan is a lineswoman now. Every Sunday.','stade',[NAN(.2,.7)],eff='impact'),
  gp('She has given him offside twice. He is a goalkeeper.','stade',DV,'choc')]),
 dict(id='dave-gloves',titre="Big Dave's Lucky Gloves",petit='Eleven clean sheets',grand='Lucky gloves',question='What is YOUR lucky item? Be honest 👇',desc='Never washed. Never beaten. Send this to a superstitious teammate.',plans=[
  px('Eleven matches. No goals conceded. Big Dave says it is the gloves.','stade',[D(.5,act='garde')],True,eff='impact'),
  gp('He has not washed them since August.','vestiaire',DV,'sourire'),
  px('The striker runs at him. Then stops.','stade',[K(.8,.55,'court'),D(.2,act='garde')],eff='impact'),
  gp('Then turns around.','stade',KV,'choc'),
  px('Corner. Nobody wants to stand near the goal.','stade',[D(.5,act='garde',prof=.25),O('a',.12,prof=.9),O('b',.86,prof=.9)],True),
  px('Not even his own defenders.','stade',[D(.5,act='garde')],True,eff='impact')]),
 dict(id='dave-wind',titre='The Longest Goal Kick Ever',petit='Goal kick',grand='Very windy',question='Worst weather you ever played in? 👇',desc='It went up. It is still going. Send this to someone who plays in the wind.',plans=[
  px('Big Dave takes a goal kick. It is a bit windy.','pluie',[D(.5,act='tir')],None,B([.55,.7],[.6,.02],.2,True),'impact'),
  px('The ball goes up.','pluie',[D(.35),K(.65)]),
  gp('Everybody waits.','pluie',DV,'neutre'),
  px('The referee checks his watch. Four minutes.','pluie',[R(.5),O('a',.2),K(.8)]),
  px('Half-time. They change ends. They start again.','pluie',[D(.25,.8),O('a',.7,.2)]),
  px('Then it comes down.','pluie',[D(.5)],True,B([.5,.0],[.5,.5],.2),'impact'),
  tx('Behind him. Own goal? Nobody is sure.','OWN GOAL?','*NOBODY KNOWS*.')]),
 dict(id='dave-scout',titre='A Scout Came to Watch Big Dave',petit='A scout is here',grand='Taking notes',question='Would you sign him? 👇',desc='Ten saves. One notebook. Send this to a player waiting to be discovered.',plans=[
  ob(px('A man with a notebook is watching Big Dave.','stade',[D(.3,act='garde'),P('sc',.62,m='#26345f',s='#111111',peau='claire',ch='gris')],eff='impact'),('papier',.84,.6)),
  gp('Dave has waited twenty years for this.','stade',DV,'determine'),
  px('He saves one. The man writes something.','stade',[D(.5,.3,'tombe')],True,B([.55,.9],[.32,.3]),'impact'),
  px('He saves ten.','stade',[D(.5,.72,'tombe')],True,B([.5,.9],[.7,.3]),'impact'),
  px('Final whistle. The man walks up to him.','stade',[P('sc',.15,.42,m='#26345f',s='#111111',peau='claire',ch='gris'),D(.7)]),
  gp('"Is that your car? The green one?"','stade',dict(peau='claire',cheveux='gris',maillot='#26345f',barbe=True),'neutre'),
  og(px('He works for the car park.','stade',[D(.26,act='triste')],eff='impact'),('voiture',.66,.62,1.6))]),
 dict(id='dave-toss',titre="Big Dave's Best Catch",petit='Big Dave is captain',grand='Heads or tails?',question='Heads or tails? 👇',desc='Heads, tails, or Dave. Send this to a keeper with safe hands.',plans=[
  px('The captain is ill. Today, it is Big Dave.','stade',[D(.5,act='celebre')],eff='impact'),
  px('The referee takes out the coin. "Heads or tails?"','stade',[R(.34),D(.68)]),
  gp('Dave has never been asked before.','stade',DV,'choc'),
  og(px('The coin goes up.','stade',[R(.3,act='celebre'),D(.72)],eff='impact'),('piece',.5,.6,1.6)),
  px('Big Dave dives. Full stretch. One hand. He has got it.','stade',[D(.7,.4,'tombe'),R(.2)],eff='impact'),
  gp('"That is not how it works."','stade',RV,'triste'),
  px('Still his best save of the season.','stade',[D(.5,act='celebre')],eff='impact')]),
 dict(id='dave-mascot',titre='One of Them Is Shaking',petit='Hand in hand',grand='Someone is scared',question='Who told YOU to breathe? 👇',desc='The bravest person on the pitch is seven years old. Send this to someone who needs it today.',plans=[
  px('Cup final. The keeper walks out with the mascot. One of them is shaking.','stade_nuit',[D(.47),MA(.585)],eff='impact'),
  gp('It is not the kid.','stade_nuit',DV,'triste'),
  gp('"Breathe, Dave."','stade_nuit',MV,'sourire'),
  px('Ninetieth minute. Penalty against them.','stade_nuit',[D(.5,act='garde'),O('a',.45,act='debout',prof=.95)],True,eff='impact'),
  px('He looks at the stand. The kid takes a big breath.','stade_nuit',[MA(.5)]),
  px('So does Dave.','stade_nuit',[D(.5,act='garde')],True),
  px('Saved.','stade_nuit',[D(.5,.3,'tombe'),O('a',.55,act='tir',prof=.95)],True,B([.55,.9],[.32,.3]),'impact'),
  gp('"Told you."','stade_nuit',MV,'sourire')]),
]
choix+=[
 dict(id='choice-friend',titre='Your Best Friend Takes the Penalty',petit='He shoots left',grand='He always does',question='Left, right or middle? 👇',desc='Fifteen years in the same garden. Now one of you loses. Send this to your best friend.',plans=[
  px('Your best friend against you. Penalty. You know he shoots left.','stade_nuit',[K(.5,act='garde',m='#3fb950'),O('fr',.45,act='debout',prof=.95)],True,eff='impact'),
  px('You played in the same garden for fifteen years.','quartier',[K(.35,t=1.5),O('fr',.65,t=1.5)],None,B([.42,.65],[.6,.65],.1)),
  gp('But he knows that you know.','stade_nuit',dict(peau='foncee',cheveux='noir',maillot='#2a56b0',barbe=False),'determine'),
  px('He runs. You choose. Right.','stade_nuit',[K(.5,.74,'tombe',m='#3fb950'),O('fr',.5,act='tir',prof=.95)],True,B([.5,.9],[.5,.35],.2),'impact'),
  tx('He goes down the middle.','DOWN THE','*MIDDLE*.'),
  px('Goal. He does not celebrate. He helps you up.','stade_nuit',[O('fr',.42),K(.6,m='#3fb950')],True),
  gp('"You always go right."','stade_nuit',dict(peau='foncee',cheveux='noir',maillot='#2a56b0',barbe=False),'sourire','zoom')]),
 dict(id='choice-honest',titre='Nobody Touched You. The Ref Says Penalty.',petit='No contact at all',grand='Penalty given',question='Do you tell the referee? 👇',desc='The hardest sentence in football. Send this to the most honest player you know.',plans=[
  px('You fall in the box. Nobody touched you. The referee gives a penalty.','stade',[K(.4,act='tombe'),O('d',.66),R(.86)],True,eff='impact'),
  gp('Ninetieth minute. Nil-nil. Your whole team is celebrating.','stade',CV,'sourire'),
  px('Only two people know. You. And him.','stade',[K(.34),O('d',.68,act='triste')]),
  gp('"Ref. He never touched me."','stade',KV,'determine'),
  px('No penalty. They score one minute later. You lose.','stade',[K(.5,act='triste'),O('d',.8,.6,'celebre')],eff='impact'),
  px('In the dressing room, nobody talks to you.','vestiaire',[K(.5,act='triste'),C(.16),P('t1',.84,m='#c4202e',s='#ffffff',peau='claire',ch='blond')]),
  px('Then someone knocks. The whole other team is outside.','vestiaire',[K(.2),O('d',.5,act='celebre'),O('e',.68,act='celebre'),O('f',.86,act='celebre')],eff='impact')]),
 dict(id='choice-ten',titre='They Offered Him the Number 10',petit='Number 10 is free',grand='He says no',question='Which number would you wear? 👇',desc='Some shirts are never really free. Send this to a player who left something behind.',plans=[
  px('They offer you the number ten. You say no.','vestiaire',[C(.34),K(.66)],eff='impact'),
  gp('"Why? It is free."','vestiaire',CV,'neutre'),
  px('You were six. You waited for the old number ten after every match.','pluie',[P('old',.36,m='#c4202e',s='#ffffff',peau='claire',ch='gris'),K(.62,t=1.4)]),
  px('He always stopped. Even in the rain. Even when they lost.','pluie',[P('old',.44,m='#c4202e',s='#ffffff',peau='claire',ch='gris'),K(.58,t=1.4,act='celebre')]),
  gp('Today, he washes the shirts. Nobody asks him for anything.','vestiaire',dict(peau='claire',cheveux='gris',maillot='#5b6472',barbe=True),'triste'),
  px('You take thirty-one. And you give him the ten.','vestiaire',[K(.34),P('old',.62,m='#c4202e',s='#5b6472',peau='claire',ch='gris')],eff='impact'),
  gp('It still fits.','vestiaire',dict(peau='claire',cheveux='gris',maillot='#c4202e',barbe=True),'sourire','zoom')]),
 dict(id='choice-bus',titre='The Last Bus Home',petit='The last bus',grand='One kid still waiting',question='Who waited with you? 👇',desc='Some coaches never know what they did. Send this to yours.',plans=[
  px('Training is over. Your last bus leaves in two minutes. One kid is still waiting.','pluie',[K(.6,t=1.4,act='triste'),P('co',.3,m='#1b1f2a',s='#1b1f2a',peau='claire',ch='brun')],eff='impact'),
  gp('His dad is late. Again.','pluie',KV,'triste'),
  px('You let the bus go.','rue_nuit',[P('co',.5,m='#1b1f2a',s='#1b1f2a',peau='claire',ch='brun')],eff='impact'),
  px('You play one against one. In the rain. Until the car comes.','pluie',[P('co',.34,m='#1b1f2a',s='#1b1f2a',peau='claire',ch='brun'),K(.62,t=1.4)],None,B([.42,.65],[.56,.65],.1)),
  tx('Twelve years later.','*12 YEARS*','LATER.'),
  px('You are at the same bus stop. A car pulls over.','pluie',[P('co',.34,m='#1b1f2a',s='#1b1f2a',peau='claire',ch='gris'),K(.9,.66)]),
  gp('"Get in, coach. I will wait with you this time."','pluie',KV,'sourire')]),
]
VAR.update({
 'dave-nan':('Salt and pepper','Offside explained','Your nan','Knows the rules now'),'dave-gloves':('Not washed','Since August','That teammate','Lucky gloves'),
 'dave-wind':('The ball went up','Still waiting','Sunday league','In January'),'dave-scout':('Twenty years','He waited for this','When the scout','Finally comes'),
 'dave-toss':('Coin in the air','He dives','Never let your keeper','Be captain'),'dave-mascot':('Penalty','He looks at the kid','Breathe','The kid told him'),
 'choice-friend':('He knows','That you know','Your best friend','On the penalty spot'),'choice-honest':('Only two people','Know the truth','The hardest sentence','In football'),
 'choice-ten':('They offer the ten','He says no','The old number ten','Still here'),'choice-bus':('Two minutes','He lets it go','Thank you, coach','Read to the end')})
for e in dave+choix:
    v=VAR[e['id']];e['var']=dict(tiktok=dict(petit=v[0],grand=v[1]),instagram=dict(petit=v[2],grand=v[3]))
TAG=['#football','#soccer','#footballfunny'],['#football','#soccer','#footballstory']
import os
def ok(L,nom,sigle,cle,kw,tags,f):
    E=[dict(id=e['id'],titre=e['titre'],petit=e['petit'],grand=e['grand'],plans=e['plans'],question=e['question'],description=e['desc'],hashtags=e.get('tags') or tags,variantes=e.get('var') or {},**({'faits':e['faits'],'sources':e['src']} if e.get('faits') else {}),**({'de':e['de'],'a':e['a']} if e.get('de') else {})) for e in L]
    json.dump(dict(nom=nom,sigle=sigle,format=kw,type_accroche=cle,episodes=E),open(f,'w'),ensure_ascii=False,indent=1)
    for e in E:print(e['id'],sum(len(p['texte'].split()) for p in e['plans']),'mots',len(e['plans']),'plans')
ok(dave,'Big Dave','Big Dave','serie_big_dave','DELIRE',TAG[0],'scripts_series/big_dave.json');ok(choix,'One Choice','One Choice','serie_one_choice','FICTION',TAG[1],'scripts_series/one_choice.json')

# ordre de sortie : les histoires les plus connues ou les plus étonnantes d'abord, jamais deux du même genre de suite (gardiens espacés)
ORDRE='r9 pickles crete bus serviette note 23 lacets tunnel six kaiser rayures glass audition cousin jaunes chilavert robson grece vardy scorpion danemark avion buffon pizza ceni hadary krul'.split()
vrai.sort(key=lambda e:ORDRE.index(e['id'][5:]))
ok(vrai,'True Story','True Story','serie_histoire_vraie','LEGENDE',[],'scripts_series/true_story.json')
