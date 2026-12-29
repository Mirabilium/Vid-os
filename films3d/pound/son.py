"""Film « One pound » : voix + musique composée ici + bruitages -> mix.wav.  python3 son.py <voix.wav>"""
import os;ICI=os.path.dirname(os.path.abspath(__file__));OUT=ICI+"/../outils";MOT=ICI+"/../moteur"
import json,sys,numpy as np,soundfile as sf
src=open(OUT+'/synth.py').read();JT=json.load(open(MOT+'/tl_p.json'))
g0=src.index("import json,sys");tete=src[g0:src.index("TK={k:J")].replace("J=json.load(open(R+'jobs.json'));TOT=J[-1]['t0']+J[-1]['duree'];","TOT=JT['total'];")
VOIX=sys.argv[1];sys.argv=sys.argv[:1];exec(tete);R=ICI+'/'
LL={(l['c'],l['i']):l for l in JT['L']}
def L_(q,o=0.):c,i=map(int,str(q).split('.'));return LL[(c,i)]['t']+o
def fin(q):c,i=map(int,q.split('.'));l=LL[(c,i)];return l['t']+l['d']
@memo
def pizz(m,d=.4):t=T(d);f=hz(m);return sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(9+5*h))/h**1.3 for h in range(1,7))*np.minimum(1,t/.002)*.30
@memo
def bois():t=T(.12);return np.sin(2*np.pi*820*t)*np.exp(-t*60)*.5
@memo
def tuba(m,d=.34):t=T(d);f=hz(m);x=np.tanh(1.8*np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t));return F(x,700)*np.minimum(1,t/.015)*np.minimum(1,(d-t)/.08)*.28
@memo
def clar(m,d):t=T(d);f=hz(m)*(1+.004*np.sin(2*np.pi*5.2*t)*np.minimum(1,t/.25));p=2*np.pi*np.cumsum(f)/SR;return F(sum(np.sin(h*p)/h**1.25 for h in(1,3,5,7))+.12*np.sin(2*p),3200)*np.minimum(1,t/.03)*np.minimum(1,(d-t)/.06)*.17
@memo
def boite(m,d=1.6):t=T(d);f=hz(m);return (np.sin(2*np.pi*f*t)+.45*np.sin(2*np.pi*f*3.01*t)*np.exp(-t*6)+.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*14))*np.exp(-t*3.2)*np.minimum(1,t/.002)*.22
@memo
def violon(m,d):t=T(d);f=hz(m)*(1+.0045*np.sin(2*np.pi*5.6*t)*np.minimum(1,t/.35));p=np.cumsum(f)/SR;return F(2*(p%1)-1+.6*(2*((p*1.003+.3)%1)-1),2600)*np.minimum(1,t/.09)*np.minimum(1,(d-t)/.12)*.11
@memo
def accord(m,d):t=T(d);f=hz(m);x=sum(2*((f*k*t+.17*i)%1)-1 for i,k in enumerate((.996,1.,1.0045)));return F(x,[180,3400],'band')*np.minimum(1,t/.04)*np.minimum(1,(d-t)/.07)*.065
COM=[[53,57,60,64],[50,57,60,65],[55,58,62,65],[48,55,58,64]]
AIRS=[[(0,72,.4),(.5,74,.4),(1,76,.8),(2.5,72,.4),(3,69,.7)],[(0,69,.4),(.5,72,.4),(1,74,1.3)],[(0,74,.4),(.5,77,.4),(1,74,.4),(1.5,70,.4),(2,67,1.2)],[(1,70,.4),(1.5,69,.4),(2,67,.4),(2.5,64,.9)]]
def comique(a,b,niv=1.):
    n=60/112;mes=4*n;t=a;k=0
    while t<b-.2:
        ch=COM[k%4];r=np.random.default_rng(k%8+40)
        for s in range(4):
            if s%2==0:add(mus,tuba(ch[0]-12 if s==0 else ch[0]-5-12+12*(ch[0]<52)),t+s*n,niv*.75)
            else:[add(sec,pizz(m),t+s*n,niv*.5,.35) for m in ch[1:]]
        if k%8>=4:[add(sec,clar(m,d*n*1.05),t+s*n,niv*.62,-.2) for s,m,d in AIRS[k%4]]
        elif k%2==0 or k>3:
            for s in range(8):
                if r.random()<.62:add(sec,pizz([*ch,ch[1]+12][int(r.integers(1,5))]+12),t+s*n/2+(.03 if s%2 else 0),niv*(.8 if s%2==0 else .55),-.35)
        if k>1:[add(mus,bois(),t+s*n,niv*.30,.2) for s in(1,3)]
        k+=1;t+=mes
# --- l'hymne du club (composé pour le film) : fanfare de village, sol majeur
HYM=[([43,55,59,62],[(0,74,1),(1,71,1),(2,74,1),(3,79,1)]),([48,55,60,64],[(0,76,1.5),(1.5,74,.5),(2,72,2)]),([50,54,57,62],[(0,74,1),(1,72,1),(2,71,1),(3,69,1)]),([43,55,59,62],[(0,71,3)]),
([40,52,55,59],[(0,71,1),(1,74,1),(2,79,1),(3,78,1)]),([48,55,60,64],[(0,76,2),(2,79,2)]),([50,54,57,60],[(0,78,1),(1,76,1),(2,74,1),(3,72,1)]),([43,55,59,62],[(0,71,1),(1,74,1),(2,79,2)])]
@memo
def cuivre(m,d):t=T(d);f=hz(m)*(1+.003*np.sin(2*np.pi*5*t)*np.minimum(1,t/.3));p=np.cumsum(f)/SR;x=(2*(p%1)-1)+.5*(2*((p*1.002+.4)%1)-1);return F(x*np.minimum(1,t/.05),1500+500*(m>70))*np.minimum(1,(d-t)/.08)*.17
def hymne(b_,a,b,style,niv=1.,bpm=100,k0=0):
    n=60/bpm;t=a;k=k0
    while t<b-.1:
        ch,me=HYM[k%8]
        if style=='piano':
            [add(b_,piano(m,2.6),t+s*n+rng.normal(0,.006),niv*.9,-.15) for s,m,d in me];add(b_,piano(ch[0],3.),t,niv*.5,.2);[add(b_,piano(m,2.2),t+2*n+rng.normal(0,.006),niv*.26,.25) for m in ch[1:]]
        elif style=='boite':[add(b_,boite(m+12,1.8),t+s*n,niv*.8,.1) for s,m,d in me];add(b_,boite(ch[0]+24,1.8),t,niv*.35,-.2)
        else:
            [add(b_,cuivre(m,d*n*.96),t+s*n,niv*1.1,.1) for s,m,d in me];[add(b_,cuivre(m-12,d*n*.96),t+s*n,niv*.45,-.3) for s,m,d in me]
            for q in range(4):add(b_,tuba(ch[0]-(0 if q%2==0 else 5)+(12 if ch[0]<45 else 0),.34),t+q*n,niv*.9) if q%2==0 else [add(b_,clar(m,n*.5),t+q*n,niv*.5,.3) for m in ch[1:]]
            [add(b_,bois(),t+q*n,niv*.3,.2) for q in(1,3)]
            if style=='pleine':[add(b_,violon(m+12,d*n*1.02),t+s*n,niv*.8,.2) for s,m,d in me]
        k+=1;t+=4*n
Q=[(L_('0.0',-.2),L_('0.4',-.05),'tension',.95),(L_('0.6'),L_('1.0',-.2),'drive',.9),(L_('1.0'),L_('1.4',-.1),'com',.95),(L_('1.6'),L_('1.10',-.1),'com',.8),(L_('1.10'),L_('1.11',.5),'com',1.),(L_('1.12'),L_('1.13',-.1),'sombre',.9),(L_('1.13'),L_('2.6',-.1),'com',1.),
(L_('3.0'),L_('3.1',-.1),'drive',.95),(L_('3.4'),L_('3.7',-.2),'com',1.),(L_('3.7'),L_('4.0',-.3),'groove',.95),(L_('4.0'),L_('4.3',-.1),'com',1.05),(L_('4.3'),L_('4.5',-.2),'sombre',.7),(L_('4.6'),L_('4.9',-.1),'groove',1.05),(L_('5.0'),L_('5.2',-.1),'tension',.7),
(L_('6.0'),L_('6.3',-.1),'tension',.75),(L_('6.4'),L_('6.8',-.1),'piano',.85),(L_('6.8'),L_('7.0',-.4),'sombre',.85),(L_('7.0'),L_('7.3',-.1),'sombre',.6),(L_('8.4'),L_('8.6',-.1),'tension',.8),(L_('8.7'),L_('8.10',-.05),'tension',1.),(L_('10.4',.3),L_('10.6',-.1),'com',.6),(L_('10.6'),TOT,'com',1.05)]
fen=np.zeros(N+SR*4,'f')
def porte(a,b,f1=.5):
    i,j=max(0,int(a*SR)),int(b*SR);f=min(int(f1*SR),(j-i)//3);w=np.ones(j-i);w[:int(.04*SR)]=np.linspace(0,1,int(.04*SR));w[-f:]=np.linspace(1,0,f)**1.5;j=min(j,len(fen));fen[i:j]=np.maximum(fen[i:j],w[:j-i])
for a,b,s,g in Q:
    if b-a<1:continue
    a=max(0,a);comique(a,b,1.15*g) if s=='com' else morceau(a,b,s,{'sombre':.7,'piano':.85,'chaud':.95,'tension':.95,'drive':1.1,'espoir':1.1,'groove':1.}[s]*g);porte(a,b)
def hy(a,b,st,g=1.,bpm=100,k0=0,f=1.):hymne(sec,a,b,st,g,bpm,k0);porte(a,b+.6,f)
hy(L_('4.9',.4),L_('5.0',-.4),'fanfare',.9,108);hy(L_('5.2',.2),L_('5.5',-.1),'piano',.9,84);hy(L_('5.5'),L_('5.8',-.2),'fanfare',.95,116);hy(L_('5.8'),L_('6.0',-.4),'piano',.95,76)
hy(L_('7.3'),L_('7.7',-.1),'piano',.8,72);hy(L_('7.8'),L_('8.0',-.1),'piano',.95,84,4);hy(L_('8.0'),L_('8.4',-.05),'fanfare',1.,116)
hy(L_('9.0'),L_('9.5'),'boite',.95,76);hy(L_('9.7',-.05),L_('9.9'),'pleine',1.15,112);hy(L_('9.9'),L_('10.0',-.3),'piano',1.,84);hy(L_('10.0'),L_('10.2',-.1),'fanfare',.9,112);hy(L_('10.2'),L_('10.4',-.05),'piano',.8,84)
exec(src[src.index("from scipy.signal import oaconvolve"):src.index("for c in J:\n    P=c['plan']")])
# ------------------------------------------------------------------ bruitages
def pop(f=520):return np.sin(2*np.pi*(f*T(.16)+f*3.2*T(.16)**2))*np.exp(-T(.16)*30)*np.minimum(1,T(.16)/.003)
def ding(f=1320,d=.9):t=T(d);return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*8))*np.exp(-t*5)*.5
def tremblement(d=.7):t=T(d);return F(rng.normal(0,1,len(t)),[300,5200],'band')*(.5+.5*np.sign(np.sin(2*np.pi*(26+20*t)*t)))*np.sin(np.pi*t/d)*.6+.35*np.sin(2*np.pi*(180+520*t)*t)*np.sin(np.pi*t/d)*np.sign(np.sin(2*np.pi*31*t))
def monte(d=.45):t=T(d);return np.sin(2*np.pi*(380*t+900*t*t))*np.sin(np.pi*t/d)**.6*.5
def descend(d=.6):t=T(d);return np.sin(2*np.pi*(900*t-560*t*t))*np.sin(np.pi*t/d)**.6*.5
def prout():
    d=.95;t=T(d);f=92+26*np.sin(2*np.pi*3.1*t)-34*t;x=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*(.6+.4*F(rng.normal(0,1,len(t)),40)*8).clip(.2,1.4);return F(x,[110,1300],'band')*np.minimum(1,t/.015)*np.minimum(1,(d-t)/.18)*.55
def boing():t=T(.6);return np.sin(2*np.pi*(150*t+30*np.sin(2*np.pi*9*t)*np.exp(-t*4)))*np.exp(-t*5)
def pas(v=1):t=T(.09);return (F(rng.normal(0,1,len(t)),[180,1500],'band')*np.exp(-t*60)+.5*np.sin(2*np.pi*95*t)*np.exp(-t*50))*v
def corbeau():
    o=np.zeros(int(1.5*SR))
    for a in(.0,.42,.84):
        t=T(.26);f=720-260*t/.26;p=2*np.pi*np.cumsum(f)/SR;x=(np.sign(np.sin(p))*.4+rng.normal(0,.5,len(t)))*np.sin(np.pi*t/.26)**.7;i=int(a*SR);o[i:i+len(t)]+=F(x,[600,3200],'band')
    return o
def aboie():t=T(.17);f=430-900*t;return F(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))+rng.normal(0,.6,len(t)),[250,2600],'band')*np.sin(np.pi*t/.17)**.6
def pluie_(d):t=T(d);return np.stack([F(rng.normal(0,1,len(t)),[900,8500],'band')*(.85+.15*F(rng.normal(0,1,len(t)),1.2)*30).clip(.5,1.4) for _ in(0,1)])*np.minimum(1,t/.4)*np.minimum(1,(d-t)/.4)
def tonnerre(d=3.4,v=1):t=T(d);x=F(rng.normal(0,1,len(t)),170)*6;e=np.exp(-t*1.1)*(1+.7*np.sin(2*np.pi*2.3*t+1)*np.exp(-t*.7));return np.tanh(x*e)*np.minimum(1,t/.02)*v+.35*F(rng.normal(0,1,len(t)),[400,3000],'band')*np.exp(-t*9)
def grele_(d,dens=70,metal=0):
    o=np.zeros((2,int(d*SR)));n=int(d*dens)
    for a in rng.uniform(0,d-.1,n):
        t=T(.06 if not metal else .22);f=rng.uniform(900,2600) if not metal else rng.uniform(2100,3900);x=np.sin(2*np.pi*f*t)*np.exp(-t*(90 if not metal else 22))*rng.uniform(.3,1);i=int(a*SR);p=rng.uniform(0,1);x=x[:o.shape[1]-i];o[0,i:i+len(x)]+=x*p;o[1,i:i+len(x)]+=x*(1-p)
    return o*.5
def bois_craque():t=T(.45);return F(rng.normal(0,1,len(t))*(rng.random(len(t))>.985)*9,[500,4200],'band')*np.sin(np.pi*t/.45)+.2*np.sin(2*np.pi*(210+90*t)*t)*np.sin(np.pi*t/.45)
def horloge():t=T(.05);return F(rng.normal(0,1,len(t)),[1800,4200],'band')*np.exp(-t*110)
def applaud(d):
    o=np.zeros((2,int(d*SR)))
    for a in rng.uniform(0,d-.08,int(d*60)):t=T(.03);x=F(rng.normal(0,1,len(t)),[900,5000],'band')*np.exp(-t*170);i=int(a*SR);p=rng.uniform(.1,.9);o[0,i:i+len(t)]+=x*p;o[1,i:i+len(t)]+=x*(1-p)
    return o*np.minimum(1,T(d)[:o.shape[1]]/.3)*np.minimum(1,(d-T(d)[:o.shape[1]])/.5)
def oiseaux(d):
    o=np.zeros((2,int(d*SR)))
    for a in rng.uniform(0,max(.1,d-.6),max(1,int(d*.9))):
        t=T(.10);f=rng.uniform(3000,4800)
        for k in range(int(rng.integers(2,5))):x=np.sin(2*np.pi*(f*t+rng.uniform(-6000,6000)*t*t))*np.sin(np.pi*t/.1)**2;i=int((a+k*.12)*SR);p=rng.uniform(.1,.9);x=x[:max(0,o.shape[1]-i)];o[0,i:i+len(x)]+=x*p;o[1,i:i+len(x)]+=x*(1-p)
    return o*.5
def zone(q0,q1,f,g,o0=0,o1=0):a=L_(q0,o0);b=(L_(q1,o1) if q1!='fin' else TOT);pose(am,f(b-a),a,g)
def course(a,b,v=.12,ca=.172):
    for k,x in enumerate(np.arange(a,b,ca)):add(fx,pas(),x,v,.25 if k%2 else -.25)
def saut(a,b,c=.4545,g=.16):
    for x in np.arange(a,b,c):add(fx,frappe(),x,g)
compteur=lambda q,o=0:(add(fx,pop(640),L_(q,o),.20),add(fx,ding(1560,.7),L_(q,o+.05),.09))
def miaou(f0=620):t=T(.55);f=f0*(1+.55*np.sin(np.pi*t/.55));p=2*np.pi*np.cumsum(f)/SR;return F(sum(np.sin(h*p)/h for h in range(1,7)),2600)*np.sin(np.pi*t/.55)**.7*.4

compteur=lambda q,o=0:(add(fx,pop(640),L_(q,o),.20),add(fx,ding(1560,.7),L_(q,o+.05),.09))
def miaou(f0=620):t=T(.55);f=f0*(1+.55*np.sin(np.pi*t/.55));p=2*np.pi*np.cumsum(f)/SR;return F(sum(np.sin(h*p)/h for h in range(1,7)),2600)*np.sin(np.pi*t/.55)**.7*.4

def gong(v=1):
    t=T(3.2);x=sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,a,k in((196,.9,1.3),(392.7,.6,1.8),(587,.35,2.4),(740,.30,2.9),(1046,.18,4),(1490,.12,6)));return (x+.4*F(rng.normal(0,1,len(t)),[600,3500],'band')*np.exp(-t*40))*.42*v*np.minimum(1,t/.002)
def dong(q,o=0,g=.55):add(fx,gong(),L_(q,o),g);add(fx,impact(),L_(q,o),.25)
def wi(q,k):l=LL[tuple(map(int,q.split('.')))];m=l.get('m');w=l['x'].split(' ');return m[min(k,len(m)-1)][0] if m else l['t']+l['d']*len(' '.join(w[:k]))/len(l['x'])
def tictac(a,b,g=.16,pasn=1.):
    for k,x in enumerate(np.arange(a,b,pasn)):add(fx,horloge(),x,g if k%2==0 else g*.7,-.15 if k%2 else .15)
def vrr(f0,d):t=T(d);return F(np.sign(np.sin(2*np.pi*f0*t))*.5+rng.normal(0,.5,len(t)),[200,2600],'band')*np.minimum(1,t/.05)*np.minimum(1,(d-t)/.05)
def bzzz(d):t=T(d);return F(np.sign(np.sin(2*np.pi*118*t)),1400)*np.minimum(1,t/.01)*np.minimum(1,(d-t)/.02)*.6
def pin(d):
    t=T(d);f=np.where((t*2.2)%1<.5,880,660);return np.sin(2*np.pi*np.cumsum(f)/SR)*np.minimum(1,t/.01)*np.minimum(1,(d-t)/.05)*.5
def vibre(d=.8):t=T(d);return F(np.sign(np.sin(2*np.pi*155*t))*.5+np.sin(2*np.pi*310*t),900)*(.6+.4*np.sign(np.sin(2*np.pi*23*t)))*np.minimum(1,t/.02)*np.minimum(1,(d-t)/.05)
def sonnette():return np.concatenate([ding(1180,.35),ding(930,.9)])
def bois_tape():t=T(.10);return F(rng.normal(0,1,len(t)),[250,1500],'band')*np.exp(-t*55)+.6*np.sin(2*np.pi*210*t)*np.exp(-t*45)
def de_roule(a,d=.7):
    for k,x in enumerate(np.cumsum(np.linspace(.05,.13,int(d/.09)))):add(fx,bois_tape(),a+x,.30*(1-.08*k),.1)
def toboggan(q,o,d):
    for k,x in enumerate(np.arange(0,d,.145)):add(fx,frappe(),L_(q,o)+x,.17,.5-1.*x/d)
    add(fx,descend(d),L_(q,o),.10);add(fx,souffle(.4),L_(q,o)+d-.1,.16)
compteur=lambda q,o=0:(add(fx,pop(640),L_(q,o),.20),add(fx,ding(1560,.7),L_(q,o+.05),.09))
ecran=lambda q,o=0:add(fx,pop(560),L_(q,o),.18)
def porte_g(d=1.6):t=T(d);f=250+190*np.sin(2*np.pi*.8*t)+60*np.sin(2*np.pi*3.1*t);p=np.cumsum(f)/SR;return F((2*(p%1)-1)*(.5+.5*np.sign(np.sin(2*np.pi*(17+9*t)*t))),[500,3800],'band')*np.sin(np.pi*t/d)**.6*.5

def piece_():return ding(2350,.6)*.7+ding(3140,.6)*.4
def oiseaux2(d):return oiseaux(d)
def zone(q0,q1,f,g,o0=0,o1=0):a=L_(q0,o0);b=(L_(q1,o1) if q1!='fin' else TOT);pose(am,f(b-a),a,g)
def plouf():return F(rng.normal(0,1,int(.5*SR)),[200,2600],'band')*np.exp(-T(.5)*8)*2.4
def chute_(d):t=T(d);return np.stack([F(rng.normal(0,1,len(t)),[700,7000],'band') for _ in(0,1)])*np.minimum(1,t/.4)*np.minimum(1,(d-t)/.4)
def moteur(d):t=T(d);return F(rng.normal(0,1,len(t)),[50,260],'band')*3*np.sin(np.pi*t/d)
for q0,q1,g in(('0.0','0.6',.07),('4.9','4.10',.08),('5.5','5.8',.09),('6.9','7.0',.03),('7.0','7.3',.035),('8.0','8.2',.07),('8.3','8.5',.07),('8.5','8.11',.035),('9.7','10.1',.12),('10.5','fin',.035)):zone(q0,q1,lambda d:foule(d,1.),g)
for q0,q1 in(('2.0','2.6'),('3.1','3.7'),('5.4','5.5'),('6.1','6.4'),('7.7','7.8')):zone(q0,q1,oiseaux,.045)
zone('2.6','3.0',pluie_,.05,1.5);zone('6.8','7.0',pluie_,.06);zone('5.2','5.4',chute_,.05);zone('10.4','10.5',chute_,.05)
ecran('0.0',.0);add(fx,impact(),wi('0.0',7),.4);add(fx,piece_(),wi('0.1',3),.35);add(fx,pop(520),wi('0.3',14),.2);add(fx,impact(),wi('0.3',26),.25)
for x in np.arange(L_('0.5'),L_('0.6'),.4545):add(fx,horloge(),x,.5)
add(fx,souffle(.8)[::-1],L_('0.6'),.16);add(fx,grince() if 'grince' in globals() else monte(.4),L_('1.0',.6),.1)
for x in(.4,1.1,1.7):add(fx,clac(500),L_('1.1',x),.25)
add(fx,impact(),wi('1.3',5),.2);add(fx,piece_(),wi('1.7',7),.35);add(fx,vrr(60,1.0),L_('1.9',.1),.14);add(fx,F(rng.normal(0,1,int(.9*SR)),3000)*np.sin(np.pi*T(.9)/.9),L_('1.9',.35),.05);pose(fx,np.stack([plume(.9)]*2),L_('1.10',.1),.06)
add(fx,impact(),L_('1.11',.9),.35);add(fx,impact(),L_('1.12',.8),.3);add(fx,pop(400),wi('1.12',4),.15)
add(fx,bois_craque(),wi('2.1',8),.2);add(fx,pop(620),wi('2.2',2),.14);add(fx,pop(720),wi('2.2',2)+.5,.14);add(fx,boing(),L_('2.3',.5),.14)
for k in range(5):add(fx,F(rng.normal(0,1,int(.3*SR)),[800,4000],'band')*np.hanning(int(.3*SR)),L_('2.4',.4+.7*k),.06)
add(fx,sifflet(.6),L_('3.0',.1),.08);add(fx,plouf(),wi('3.0',19)+.1,.35)
for k in range(7):add(fx,filet() if 'filet' in globals() else souffle(.2),L_('3.1',.05+k*LL[(3,1)]['d']/8.5),.14)
add(fx,plouf(),L_('3.2',.6),.14);add(fx,impact(),wi('3.8',6),.2);add(fx,impact(),wi('3.8',12),.3)
for i in range(6):add(fx,pop(480+40*i),L_('4.1',.3+.28*i),.12)
add(fx,clac(600),wi('4.1',9),.2);[add(fx,pop(300),L_('4.2',.2+.28*k),.06) for k in range(12)];add(fx,ding(196,2.4),L_('4.3',.05),.3);add(fx,ding(196,2.4),L_('4.5',.0),.2);add(fx,impact(),L_('4.5',.05),.35);pose(am,foule(2.2,1.6),L_('4.5',.3),.0)
for k in range(24):add(fx,horloge(),L_('4.7',.2+.08*k*(1+k*.012)),.12)
add(fx,ding(1560,1.),L_('4.7',.2+.7*LL[(4,7)]['d']),.16);pose(am,foule(2.6,2.2),wi('4.9',7),.26);add(fx,impact(),wi('4.9',7),.3)
for x in np.arange(L_('5.0',.4),L_('5.1'),.5):add(fx,clac(900),x,.16)
for o in(0,.9):add(fx,bois_craque(),wi('5.1',7)+o,.24)
add(fx,F(rng.normal(0,1,int(1.6*SR)),[1500,8000],'band')*np.exp(-T(1.6)*1.6),L_('5.2',.05),.22);pose(am,foule(2.8,2.2),L_('5.5'),.28)
b=wi('5.6',3)+.25;add(fx,boing(),b,.4);add(fx,frappe(),b,.5);add(fx,souffle(.3),b+.4,.2);pose(am,foule(2.4,2.4),b+.55,.30)
for k in range(6):add(fx,plume(.15),wi('5.8',9)+1.0*k,.08)
add(fx,moteur(2.4),L_('6.0'),.10);add(fx,clac(700),L_('6.0',2.0),.2);compteur('6.1',.3);add(fx,impact(),wi('6.2',5),.25);add(fx,clac(520),wi('6.6',8),.35);add(fx,plume(.3),wi('6.7',4),.14);add(fx,impact(),wi('6.7',4),.16)
add(fx,F(np.sin(2*np.pi*2100*T(.5))*np.exp(-T(.5)*4),1500,'high'),L_('7.0',4.),.06)
add(fx,porte_g(1.4),wi('7.7',5)-.2,.12);add(fx,piece_(),wi('7.6',3),.3);add(fx,clac(1800),wi('7.8',11),.12);add(fx,piece_(),wi('7.8',14)+1.0,.6);add(fx,ding(1046,1.6),wi('7.8',14)+1.0,.12);pose(am,foule(2.2,2.2),L_('7.9',1.6),.22)
for q,n in(('8.0',9),('8.1',7),('8.3',22)):
    for k in range(n):add(fx,piece_(),L_(q,.1+k*LL[tuple(map(int,q.split('.')))]['d']/n+rng.uniform(-.05,.05)),.16,rng.uniform(-.5,.5))
add(fx,piece_(),L_('8.4',.5),.2);add(fx,piece_(),L_('8.4',1.8),.14);add(fx,impact(),L_('8.6',.4),.4);[add(fx,piece_(),L_('8.5',2.+.35*k),.07) for k in range(12)];add(fx,clac(1500),L_('8.9',.4),.25)
for k in range(3):add(fx,impact(),wi('8.10',k),.3);add(fx,horloge(),wi('8.10',k),.6)
add(fx,pop(520),wi('8.11',14),.16);add(fx,ding(1320,1.6),L_('9.2',.6),.12);add(fx,frappe(),L_('9.5',.9),.35);add(fx,sum(np.sin(2*np.pi*f*T(.8))*np.exp(-T(.8)*(7+k)) for k,f in enumerate((2300,3170,4420,5830)))*.25+F(rng.normal(0,1,int(.8*SR)),4000,'high')*np.exp(-T(.8)*14)*.4,L_('9.5',.92),.3)
add(fx,piece_(),L_('9.6',.30),1.);add(fx,ding(1568,2.4),L_('9.6',.30),.3)
pose(am,foule(6.,3.),L_('9.7',-.05),.42);add(fx,impact(),L_('9.7',-.05),.5);pose(am,applaud(5.),L_('9.7',.2),.14);add(fx,plouf(),wi('9.7',18),.25)
for k in range(5):add(fx,pas(.8),wi('9.9',9)+.5*k,.12)
add(fx,sifflet(.9),L_('10.0',.2),.08);t=T(.9);add(fx,F(np.sign(np.sin(2*np.pi*np.cumsum(520+260*np.sin(np.pi*t/.9)+14*np.sin(2*np.pi*7*t))/SR)),[400,3200],'band')*np.sin(np.pi*t/.9)**.5*.5,wi('10.4',4),.14);add(fx,impact(),wi('10.5',5),.16);add(fx,piece_(),L_('10.6',.5),.25)
rever(fx,IRc,.22)
V,_sr=sf.read(VOIX);V=V if V.ndim==1 else V[:,0]
if _sr!=SR:V=resample_poly(V,SR//np.gcd(SR,_sr),_sr//np.gcd(SR,_sr))
V=np.concatenate([V,np.zeros(N+SR*4)])[:N+SR*4].astype('f');rms_=lambda x:np.sqrt(np.mean(x[np.abs(x)>.03*np.abs(x).max()]**2));V*=.11/rms_(V)
fin_=src[src.index("V=F(V,75,'high')"):].replace(".080/np.sqrt",".078/np.sqrt");exec(fin_)
q=np.abs(V[:N])>.02;sm=lambda a:20*np.log10(np.sqrt(np.mean(a[0,:N][q]**2))+1e-9);print('pendant la voix : voix %.1f musique %.1f bruit %.1f ambiance %.1f'%(sm(VS*1.45),sm(M),sm(fx),sm(am)))
