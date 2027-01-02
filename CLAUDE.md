# CLAUDE.md — à lire en premier

Projet : usine à vidéos **Mirabilium** (YouTube, TikTok, Instagram), 100 % automatique. Foot 70 %, basket 30 %, vidéos en anglais.
Repo public `Mirabilium/Vid-os`, tout tourne sur GitHub Actions, piloté par un bot Telegram (rapports en français).

## Règle n°1 : aucun secret ici
Ce repo est PUBLIC. Jamais de mot de passe, clé, jeton ou identifiant dans un fichier. Les clés sont dans
*Settings → Secrets and variables → Actions* : `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `ZERNIO_API_KEY`, `BUFFER_API_KEY`,
`POLLINATIONS_KEY`. Claude ne les lit jamais.
Anonymat : jamais le prénom du propriétaire ici, écrire « propriétaire ».

## Ce qui tourne
- 5 vidéos courtes par jour, EN LIGNE à 14h, 18h, 20h, 22h, minuit (Paris), fabriquées jusqu'à 5 h avant. TikTok + YouTube par Zernio, Instagram par Buffer.
- 2 analyses longues par semaine (mercredi 18h30, dimanche 17h30) : `usine/longfoot.py`, plus de 8 min, 95/100 minimum, chaque fait prouvé par une citation.
- 3 carrousels Instagram par jour (10h, 13h, 18h30), faits pour être envoyés à un ami : humour, motivation, « who am I? », histoires. JAMAIS de news. Personnages : `usine/dessins.py`.
  `usine/posts_auto.py` écrit la suite tout seul (`data/posts/`), `usine/visuels.py` dessine, `usine/posts.py` envoie à Buffer (mémoire `data/posts.json`). Séries écrites à la main : `posts/`.
- Posts YouTube : pas d'API. Les textes (plateforme « youtube » des mêmes séries) sont programmés dans YouTube par Claude, depuis le PC, le mercredi et le dimanche : 1 sondage ou quiz par jour à 18h30. Limite YouTube : 7 créations par 24 h.
- 5 Shorts par jour MINIMUM, note 85 minimum (demande du propriétaire). Ordre : script du matin à 90 et plus, puis nouvel essai, puis réserve (`foot.reserve()`, 85 et plus,
  10 scripts d'avance, complétée chaque matin), puis jusqu'à 4 relances par le poller. Jamais un fait non prouvé ni un défaut d'image pour remplir un créneau.
- Auto-réparation et auto-réglage : `usine/soin.py` (aucun besoin de Claude).

## Où sont les choses
- `main.py` : commandes et créneaux. `config.yaml` : réglages. `themes.yaml` : formats.
- `usine/foot.py` : vidéos courtes (sujets, faits, écriture, juge, rendu). `usine/terrain.py` : contrôle hors-jeu et cohérence, sans IA.
- `render3d/board.js` : direction artistique des analyses (plateau, bandeau, sous-titres). `render3d/foot.js` : néon et pixel art.
- `usine/publish.py`, `usine/buffer_api.py` : publication. `usine/stats.py` : apprentissage. `data/` : mémoire du système.

## Ligne éditoriale (non négociable)
- Analyses PRÉCISES d'une vraie équipe, d'un coach ou d'un joueur : actuel, ou légende récente. Jamais un concept abstrait.
- Aucun chiffre ni fait hors des articles lus. Aucun joueur hors-jeu au départ d'une passe. Jamais d'images de match ni de logo.
- Vrais joueurs autorisés avec respect ; parodie évidente seulement ; aucune fausse citation.

## Travailler ici
- Lecture : clone public. Écriture : GitHub Desktop sur le PC du propriétaire, puis `git fetch` et comparaison.
- Quota Gemini gratuit très limité sur les bons modèles (remis à zéro à 9 h, Paris) : `data/quota.json`.

## Vidéos déjà postées (anti-doublons)
Mise à jour automatique : ne pas écrire à la main entre les deux repères. Ne jamais refaire un de ces concepts.
<!-- videos-postees:debut -->
- 2026-12-20 · TACTIQUE · **The third man run, explained** : Why do the best teams pass backwards to go forwards? It's called the third man run. Your centre back has the ball. The forward pass is blocked. (tiktok)
- 2026-12-20 · REMISE · **The striker who never misses** : Two strikers. Same talent. Same team. The first one waits for the perfect chance. The second one shoots. And misses. (tiktok)
- 2026-12-20 · DELIRE · **Sunday league striker vs Medusa** : Medusa turned every hero who looked at her into stone. Then Big Dave walks into her temple. Sunday league striker. Forty one goals. Zero assists. (tiktok)
- 2026-12-20 ·  · **neymar-2015** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-huss-huss** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-mbappe-zidane** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-salah-bus** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-zlatan-essai** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-ronaldo-burger** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-beckham-bonnet** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-fan-ronaldo-messi** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-fan-madrid** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-haaland-saut** :  (youtube, tiktok)
- 2026-12-20 ·  · **mirabilium-messi-serviette** :  (youtube, tiktok, instagram)
- 2026-12-20 ·  · **mirabilium-lewandowski-volcan** :  (youtube, tiktok, instagram)
- 2026-12-20 · TACTIQUE · **The Half-Space Overload** : Why packing four players into the channel between the wing and center breaks defensive structures. You force the opponent into impossible marking choices. (tiktok)
- 2026-12-21 · MOMENT · **The 1999 Corner Trap** : How Manchester United stole the Champions League final in three minutes by abusing one single Bayern Munich defensive substitution. (youtube, tiktok)
- 2026-12-21 · DELIRE · **The Goalkeeper Who Caught a Meteor** : A relegation-threatened keeper faces an incoming space rock instead of a penalty kick. He calmly claims it out of the air and immediately rolls it out to start a counter-attack. (youtube, tiktok, instagram)
- 2026-12-21 · BMOTIVATION · **The Empty Gym Debt** : Success is a payment plan where you pay the interest in private before you get the capital in public. Nobody sees the thousands of shots you take in the dark. (youtube, instagram)
- 2026-12-22 · ANALYSE · **The Ghost Nine: how Luis Enrique's PSG won back-to-back Champions Leagues** : Dembélé leaves the striker position, nobody can mark him; Arsenal stop it by guarding spaces, and Luis Enrique wins by swapping the jobs. (youtube_long)
- 2026-12-22 · MOMENT · **Maradona's 1986 Geometry** : The 'Goal of the Century' wasn't just speed; it was a masterclass in drawing defenders into a narrow corridor. We map how Maradona used his body as a magnet to keep five England players away from the ball. (youtube, instagram)
- 2026-12-22 · REMISE · **The Carlos Tevez Grind vs The Waiting Star** : Two players on the pitch: one runs until his lungs burn like Carlos Tevez at Manchester City, the other waits for the perfect tactical system. Watch the worker build a brick wall of success while the waiter slowly turns to dust. (youtube, instagram)
- 2026-12-22 · ANALYSE · **The Ghost Nine: how Luis Enrique's PSG won back-to-back Champions Leagues** : Dembélé leaves the striker position, nobody can mark him; Arsenal stop it by guarding spaces, and Luis Enrique wins by swapping the jobs. (youtube_long)
- 2026-12-22 · PROMO · **You're the centre-back. Dembélé walks away. What do you do?** : Bande-annonce de https://www.youtube.com/watch?v=Q0cFwWs2oOE (youtube, tiktok, instagram)
- 2026-12-22 · FICTION · **The Last Dance of the Street King** : Carlos Tevez steps onto the pitch for one final match, running until his lungs burn like he is still playing on the dirt pitches of Apache. Every sprint tells a story of a boy who never forgot where he came from. (youtube, instagram)
- 2026-12-22 · DELIRE · **Carlos Tevez Fights the Roman Empire** : Carlos Tevez gets sent off on a brutal away day at the Colosseum and simply out-runs the entire Praetorian Guard. Caesar tries to offer him a loan move, but Tevez refuses to track back on a Tuesday in Rome. (youtube, tiktok, instagram)
- 2026-12-22 · REMISE · **The Carlos Tevez Hustle vs The Standing Statue** : Two players on the pitch: one chases every lost ball like Carlos Tevez at Manchester City, the other stands waiting for a clean pass. Watch the worker build a fortress of possession while the waiter fades into gray. (youtube, instagram)
- 2026-12-22 · MOTIVATION · **The Carlos Tevez Inheritance** : Comparing the relentless work rate of a legend like Carlos Tevez to your own training habits. It highlights how effort is the only currency that doesn't depreciate in football. (youtube, instagram)
- 2026-12-23 · BREMISE · **The Bench Press Reality** : One rookie complains about his lack of minutes on social media, while the other stays after practice to guard the team's best scorer for free. Guess who gets subbed in first? (youtube, instagram)
- 2026-12-23 · BMOTIVATION · **The Empty Court Echo** : A solitary player shoots jumpers in a dark gym while everyone else sleeps. The real game isn't won under the arena lights; it's paid for in silence. (youtube, instagram)
- 2026-12-23 · MOTIVATION · **The Tommy DeVito Reality Check** : Comparing the backup QB mindset to the benchwarmer's ego in football. It's about staying ready when nobody is watching, just like a career backup waiting for the call. (youtube, tiktok, instagram)
- 2026-12-23 · REMISE · **The Tactical Blamer vs The Match Reviewer** : Two players leave the pitch after a heavy defeat. One spends the ride home blaming the referee and his teammates; the other silently replays every missed duel on his phone. (youtube, tiktok, instagram)
- 2026-12-23 · FICTION · **The Goalkeeper Who Stopped Time** : Leo starts his career on a dusty local pitch where every penalty he saves literally freezes the stadium clock. He rides this impossible power all the way to a Champions League final, until he realizes the clock only stops for everyone else while he ages twice  (youtube, instagram)
- 2026-12-23 · DELIRE · **The Referee Who Blew the Whistle on Zeus** : An amateur referee accidentally awards a yellow card to Mount Olympus for excessive time-wasting during a thunderstorm, and the ancient Greek gods are forced to respect the disciplinary code. (youtube, tiktok, instagram)
- 2026-12-23 · REMISE · **The Instagram Influencer vs The Silent Academy Grinder** : One young winger spends two hours posting aesthetic training clips with motivational quotes. The other is in a muddy academy pitch working on his weak foot in the freezing rain. (youtube, instagram)
- 2026-12-23 · BREMISE · **The Highlight Collector vs The Bricklayer** : One player hunts for ankle-breaker clips to post on TikTok while playing zero defense. The quiet teammate sets hard screens, grabs dirty boards, and builds a real winning foundation. (youtube, instagram)
- 2026-12-23 · FICTION · **The Captain Who Substituted Himself Off** : Winning 1-0 in the final minute, the veteran captain decided his younger self on the bench deserved the trophy more than he did. He subbed himself off before the final whistle. (youtube, instagram)
- 2026-12-24 · MOMENT · **The 2014 Bale Sprint: Running Off the Pitch to Win** : In the 85th minute of the 2014 Copa del Rey Final against Barcelona, Gareth Bale pushed the ball down the left wing. Forced off the grass by Marc Bartra, Bale ran outside the touchline entirely before cutting back inside to score. (youtube, instagram)
- 2026-12-24 · DELIRE · **The Avengers: Doomsday VAR Review** : A referee spends forty minutes checking a VAR monitor during an Avengers crossover match to see if Thanos was offside when he snapped his fingers. (youtube, instagram)
- 2026-12-24 · MOTIVATION · **The Unforgiven 90th Minute** : A striker misses an open goal in the final minute, but instead of blaming bad luck, he stays on the pitch alone to shoot one thousand more times against the empty net. (youtube, instagram)
- 2026-12-24 · REMISE · **The 'Next Rep' mindset vs The 'Good Enough' trap** : A player finishing a session does five more sprints, while his peer walks to the car after the team drill ends. (youtube, tiktok, instagram)
- 2026-12-25 · REMISE · **The Pre-Scan Midfielder vs The Reactionary Midfielder** : Two central midfielders receive the exact same pass under press. One turns his head three times before the ball arrives to map his exit, while the other only looks around after receiving and gets tackled instantly. (youtube, instagram)
- 2026-12-25 · FICTION · **The Goalkeeper Who Refused to Dive** : Leo learned to play in a tight street cage where diving meant bloody knees, so he trained himself to never flinch. In the professional league, his frozen stare forced world-class strikers to panic and miss, leading to a legendary standoff against the coldest p (youtube, instagram)
- 2026-12-25 · FICTION · **The Keeper's Contract** : A goalkeeper signs a deal where he never concedes, but in exchange, his teammates are forbidden from ever scoring. He wins every game zero-zero, relying on infinite penalty shootouts. (youtube, instagram)
- 2026-12-25 · BMOTIVATION · **The 4 AM Jumper** : Two players leave the arena after a tough loss. One goes straight to social media to complain about his teammates, while the other goes to a dark, empty gym to fix his mechanics. (youtube, instagram)
- 2026-12-25 · ANALYSE · **How Messi Made Barça, Then Broke It** :  (youtube_long)
- 2026-12-25 · PROMO · **You're the Real Madrid defender. Messi walks away. What do you do?** : Bande-annonce de https://www.youtube.com/watch?v=j3Y2Zh6Bva4 (youtube, tiktok, instagram)
- 2026-12-26 · MOTIVATION · **The N'Golo Kanté Tracking Rule vs The Jogging Winger** : Two wingers lose the ball on the attack. One stands with his hands on his hips watching the counter-attack unfold, while the other sprints back 70 yards to make a goal-line clearance like N'Golo Kanté. Real talent isn't measured when the ball is at your feet,  (youtube, instagram)
- 2026-12-26 · BREMISE · **The Shot Clock Hero vs The First-Quarter Builder** : Two guards start the game. One hunts for step-back isolation highlights for social media, while the other sets five bruising off-ball screens in the first quarter that nobody will clip. (youtube, tiktok, instagram)
- 2026-12-26 · MOTIVATION · **The Rodri Scanning Habit vs The Ball-Watcher** : Two midfielders receive a pass under heavy pressure. One scans his shoulders three times before the ball arrives, while the other watches only the leather. (youtube, instagram)
- 2026-12-26 · REMISE · **The Trent Alexander-Arnold Blind Diagonal vs The Safe Sideways Pass** : Two fullbacks facing the same build-up situation. One drills a fifty-yard switch into space, the other plays it safe to the center-back and kills the momentum. (youtube, tiktok, instagram)
- 2026-12-27 · REMISE · **The 80th-Minute Sub: The Sulker vs The Spark** : Subbed on with ten minutes remaining, one winger walks onto the pitch sulking because he didn't start. The other sprints straight into the high press, forcing a turnover on his very first sequence. (youtube, tiktok, instagram)
- 2026-12-27 · MOTIVATION · **The Quiet Grinder vs The Neon Highlight Hunter** : A young winger spends two hours recording aesthetic skills for his profile while his teammate finishes five extra defensive sprints in complete silence. (youtube, instagram)
- 2026-12-27 · DELIRE · **The Goalkeeper Who Claimed a Meteor** : A struggling relegation-threatened goalkeeper faces an incoming interstellar space rock instead of a standard penalty kick and calmly claims it out of the air like a routine cross. (youtube, instagram)
- 2026-12-27 · BMOTIVATION · **The Benchwarmer's Ego vs The Ready Mindset** : One player complains on his phone about zero minutes, while the veteran stays locked in, knowing the game can call his name at any second. (youtube, instagram)
- 2026-12-28 · MOMENT · **Empty goal. The keeper is hurt. What do you do?** : Everton-West Ham 1-1, 16/12/2000 Di Canio attrape le ballon, Gerrard blessé ovation de Goodison Park Prix du fair-play FIFA 2001 Redknapp furieux (youtube, tiktok, instagram)
- 2026-12-28 · REMISE · **The Bukayo Saka Recovery Sprint vs The Hands-On-Hips Winger** : A winger loses the ball in the final third. One immediately sprints back forty yards to shut down the counter-attack, while the other stands still complaining to the referee. (youtube, instagram)
- 2026-12-28 · MOTIVATION · **The Training Ground Wall vs The Instagram Story** : One player hits a hundred clean passes against a brick wall in the pouring rain, while the other posts a filter-heavy gym selfie. (youtube, instagram)
- 2026-12-28 · LEGENDE · **Why Ronaldo Had THAT Haircut** : Before the 2002 semi-final, Ronaldo shaved all his hair except a triangle at the front He said he was at 60 percent and that journalists stopped talking about his injury He scored the only goal against Turkey and both goals in the final He later apologised to  (youtube, tiktok, instagram)
- 2026-12-29 · DELIRE · **A Study About Goalkeepers** : According to a study Dave just made up. (youtube, instagram)
- 2026-12-29 · MOMENT · **Mbappé is running at you. What do you do?** : France-Argentine 4-3, 30/06/2018 faute de Rojo, penalty de Griezmann 13e Mbappé 64e et 68e (youtube, tiktok, instagram)
- 2026-12-29 · LEGENDE · **A Dog Found the Stolen World Cup** : The World Cup trophy was stolen in London in March 1966 A dog called Pickles found it on 27 March 1966, wrapped in newspaper, while out with his owner Pickles was invited to the players' celebration banquet after England won (youtube, instagram)
- 2026-12-29 · DELIRE · **11 Messis vs 11 Ronaldos** : Eleven Messis, eleven Ronaldos, one problem. (youtube, tiktok, instagram)
- 2026-12-29 · LEGENDE · **They Scored an Own Goal on Purpose. To Win.** : 27 January 1994, Caribbean Cup qualifying: Barbados had to beat Grenada by two goals A golden goal in extra time counted double Barbados led 2-0, Grenada scored in the 83rd minute In the 87th minute Barbados scored an own goal on purpose: 2-2 Grenada then trie (youtube, tiktok, instagram)
- 2026-12-29 · ANALYSE · **The Night Ten Men Stopped Prime Messi** :  (youtube_long)
- 2026-12-29 · ANALYSE · **What If You Were Called Up to the World Cup by Mistake?** :  (youtube_long)
- 2026-12-30 · LEGENDE · **Six Minutes. Then His Knee Gave Way.** : On 12 April 2000, in the Coppa Italia final first leg against Lazio, Ronaldo came back from a knee injury and lasted about six minutes Doctors told him he would not play again, he said He scored eight goals at the 2002 World Cup, two of them in the final again (youtube, tiktok, instagram)
- 2026-12-30 · FICTION · **The Captain Gave His Penalty Away** : Nine years later, he finally gets his answer. Send this to your captain. (youtube, tiktok, instagram)
- 2026-12-30 · LEGENDE · **Pelé Was Paid to Tie His Shoes** : Before the 1970 quarter-final against Peru, Pelé asked for time to tie his Puma boots and was reportedly paid 120,000 dollars Adidas and Puma had agreed not to sign him Brazil won 4-2 (youtube, instagram)
- 2026-12-30 · REMISE · **When Thierry Henry Just Walked Away** : Thierry Henry is waiting to take a corner kick while the opposing fans throw objects at him, so he calmly picks up a banana peel from the turf, eats it, and curls the ball straight onto his teammate's head for a goal. (youtube, instagram)
- 2026-12-30 · DELIRE · **Every Man United Fan in August** : Same shirt. Same sentence. Send this to a United fan. They already know. (youtube, tiktok, instagram)
- 2026-12-31 · DELIRE · **Messi vs 5 Defenders. Then 10. Then 40.** : Every time he beats them, we add more. (youtube, tiktok, instagram)
- 2026-12-31 · LEGENDE · **What Roy Keane Said in the Tunnel** : Before Arsenal v Manchester United on 1 February 2005 Patrick Vieira confronted Gary Neville in the Highbury tunnel Roy Keane stepped in and pointed at the pitch: "I'll see you out there" Referee Graham Poll stood between them Vieira scored first, Manchester U (youtube, instagram)
- 2026-12-31 · DELIRE · **Big Dave's 2027 Resolutions** : It lasted until lunch. What is your football resolution? (youtube, instagram)
- 2026-12-31 · MOMENT · **You're Boateng. Messi is running at you.** : Barça-Bayern, demi-finale 2015, 80e (youtube, tiktok, instagram)
- 2026-12-31 · LEGENDE · **3-0 Down at Half-Time. In the Champions League Final.** : 25 May 2005, Istanbul: AC Milan led 3-0 at half-time (Maldini 1, Crespo 39 and 44) Gerrard 54, Smicer 56, Alonso 60: his penalty was saved and he scored the rebound Dudek made a double save from Shevchenko late in extra time Liverpool won the shoot-out 3-2, Du (youtube, tiktok, instagram)
- 2027-01-01 · MOMENT · **Neymar wants your penalty. Do you give him the ball?** : PSG-Lyon 2-0, 17/09/2017, deux buts contre son camp (Marcelo, Morel) Cavani garde le penalty réclamé par Neymar, Lopes le détourne sur la barre (youtube, tiktok)
- 2027-01-01 · LEGENDE · **£30 a Week to Premier League Champion** : Vardy was released by Sheffield Wednesday at 16 He earned about £30 a week at Stocksbridge and worked in a factory making medical splints Leicester paid Fleetwood £1 million in 2012 He scored in 11 consecutive Premier League matches in 2015 and won the title i (youtube, instagram)
- 2027-01-01 · FICTION · **38 Games. 0 Minutes.** : Somebody always came. Send this to the person who never missed your games. (youtube, instagram)
- 2027-01-01 · DELIRE · **Never Ask a Barcelona Fan to Take the Bins Out** : Beautiful football. Terrible housework. Send this to a Barcelona fan. (youtube, tiktok, instagram)
- 2027-01-01 · LEGENDE · **149-0. They Scored Every Goal Against Themselves.** : 31 October 2002, Toamasina: AS Adema 149-0 SO l'Emyrne SOE were the reigning champions; a draw in their previous play-off match cost them the title, and they blamed the referee All 149 goals were own goals, kicked in straight after each kick-off The Adema play (youtube, tiktok, instagram)
- 2027-01-02 · DELIRE · **Ronaldo Is Not Allowed to Shoot** : One rule. Ninety minutes. One very difficult evening. (youtube, tiktok, instagram)
- 2027-01-02 · LEGENDE · **A Bus Ticket Cost Them Ronaldo** : As a boy Ronaldo Nazário had a trial with Flamengo but could not afford the bus fares and the club did not help He joined São Cristóvão instead He won the World Cup in 1994 and 2002 (youtube, tiktok, instagram)
- 2027-01-02 · MOMENT · **You're Ronaldinho. Five players block your free kick.** : Barça-Werder Brême 2-0, 05/12/2006, coup franc de Ronaldinho à la 13e sous le mur de cinq joueurs qui saute (youtube, tiktok, instagram)
<!-- videos-postees:fin -->

## Outils de contrôle et réglages automatiques (28/12/2026)
- `python3 outils/verifier.py` : tous les épisodes écrits à la main (longueur, accroches, sources, objets) et le programme des 16 jours. À lancer avant chaque envoi.
- `node outils/planche.js <série>.json [ids]` : planche d'images dans /tmp/planche_*.png, à REGARDER. `python3 outils/simuler.py <heure ISO>` : un créneau complet sans publier.
- Les épisodes s'écrivent dans `scripts_series/fabrique.py`, puis `python3 scripts_series/fabrique.py` refait les JSON.
- `usine/evolue.py` règle seul l'ouverture, la vitesse de voix, la musique, le choix des séries, d'après les vues (`evolution` dans config.yaml, résultat dans `data/evolution.json` et la commande AUDIT). Ne pas régler ces points à la main sans désactiver l'essai.
