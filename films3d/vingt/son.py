"""Film « Vingt heures » : voix + musique composée ici + bruitages -> mix.wav.  python3 son.py <voix.wav>"""
import os;ICI=os.path.dirname(os.path.abspath(__file__));OUT=ICI+"/../outils";MOT=ICI+"/../moteur"
import json,sys,numpy as np,soundfile as sf
src=open(OUT+'/synth.py').read();JT=json.load(open(MOT+'/tl_v.json'))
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
# --- la berceuse de la pendule (composée pour le film) : 4 temps, tic-tac dessous
BER=[([48,55,64],[(0,72,1),(1,76,1),(2,79,2)]),([45,52,60],[(0,81,1),(1,79,1),(2,76,2)]),([41,53,60],[(0,77,1),(1,76,1),(2,74,1),(3,72,1)]),([43,55,59],[(0,74,3)]),
([48,55,64],[(0,72,1),(1,76,1),(2,79,2)]),([45,52,60],[(0,84,1),(1,81,1),(2,79,2)]),([41,53,57],[(0,77,1),(1,81,1),(2,79,1),(3,77,1)]),([43,55,59],[(0,76,1),(1,74,1),(2,71,2)]),
([45,57,60],[(0,72,2),(2,76,2)]),([40,55,59],[(0,71,2),(2,79,2)]),([41,53,57],[(0,77,1),(1,76,1),(2,77,1),(3,81,1)]),([48,55,64],[(0,79,3)]),([41,53,60],[(0,81,1),(1,79,1),(2,77,1),(3,76,1)]),([40,52,59],[(0,79,1),(1,77,1),(2,76,2)]),([43,53,59],[(0,74,1),(1,77,1),(2,76,1),(3,74,1)]),([48,55,64],[(0,72,4)])]
def berceuse(b_,a,b,style,niv=1.,bpm=84,k0=0):
    n=60/bpm;t=a;k=k0
    while t<b-.1:
        ch,me=BER[k%16]
        if style=='boite':
            [add(b_,boite(m+12,1.8),t+s*n,niv*.8,.1) for s,m,d in me];add(b_,boite(ch[0]+24,1.8),t,niv*.35,-.2)
        else:
            for s,j in((0,0),(.5,1),(1,2),(1.5,1),(2,0),(2.5,1),(3,2),(3.5,1)):add(b_,piano(ch[j],1.6),t+s*n+rng.normal(0,.005),niv*(.42 if s==0 else .26),.25)
            [add(b_,piano(m,2.4),t+s*n+rng.normal(0,.006),niv*.85,-.15) for s,m,d in me]
            if style=='pleine':[add(b_,violon(m,d*n*1.02),t+s*n,niv*1.15,.15) for s,m,d in me];[add(b_,violon(m+12,4*n),t,niv*.32,-.3) for m in ch];add(b_,pizz(ch[0],.6),t,niv*.8);add(b_,pizz(ch[0]+7,.6),t+2*n,niv*.6);[add(b_,bois(),t+s*n,niv*.16,.3) for s in(1,3)]
        k+=1;t+=4*n
Q=[(L_('0.0',-.2),L_('0.4',-.1),'com',.95),(L_('0.4',.6),L_('0.7',-.05),'drive',1.05),(L_('0.8',1.),L_('0.10',-.1),'com',1.),(L_('1.0'),L_('1.4',-.1),'chaud',.8),(L_('1.5'),L_('1.6',-.1),'com',.75),(L_('1.6'),L_('1.10',-.1),'tension',.7),(L_('1.11'),L_('1.12',-.1),'com',.85),(L_('1.14'),L_('2.0',-.3),'com',1.),
(L_('2.0'),L_('2.5',-.1),'com',1.),(L_('2.5'),L_('2.7',.9),'groove',1.),(L_('2.8'),L_('2.12',-.1),'drive',1.1),(L_('2.13',.2),L_('2.16',-.1),'com',.7),(L_('2.18'),L_('2.19',-.1),'com',1.),(L_('3.0',.9),L_('3.5',-.1),'com',.9),(L_('3.5'),L_('3.8',-.1),'tension',.85),(L_('3.8'),L_('3.12',-.1),'sombre',.8),(L_('3.12'),L_('3.14',-.1),'com',1.05),
(L_('4.0'),L_('4.3',-.1),'com',1.),(L_('4.3'),L_('4.7',-.05),'tension',.9),(L_('4.8'),L_('4.9',-.1),'tension',.9),(L_('4.10'),L_('4.12',-.1),'sombre',.75),(L_('4.14'),L_('4.16',.3),'com',1.),(L_('4.18',.3),L_('4.20',-.1),'drive',1.05),(L_('4.21',.8),L_('4.22',.8),'com',.8),(L_('4.24'),fin('4.25'),'com',1.),
(L_('5.4'),L_('5.6',-.1),'com',1.),(L_('5.8'),L_('5.9',-.1),'com',1.),(L_('5.11'),L_('5.13',-.1),'com',.95),(L_('5.13'),fin('5.15'),'piano',.85),(L_('6.0'),L_('6.1',-.1),'tension',.7),(L_('6.2'),L_('6.8',-.1),'sombre',.75),(L_('6.8'),L_('6.9',-.1),'tension',.95),
(L_('7.0'),L_('7.4',-.1),'tension',1.1),(L_('8.0',.6),L_('8.4',-.1),'com',.7),(L_('8.12'),L_('8.14',-.1),'chaud',.9),(L_('8.14'),L_('8.15',.2),'tension',.6),(L_('8.15',.2),fin('8.15')+.4,'drive',1.15),(L_('9.0'),L_('9.3',-.1),'com',1.),(L_('9.3'),L_('9.6',-.1),'tension',.7),(L_('9.8'),TOT,'com',1.05)]
fen=np.zeros(N+SR*4,'f')
def porte(a,b,f1=.5):
    i,j=max(0,int(a*SR)),int(b*SR);f=min(int(f1*SR),(j-i)//3);w=np.ones(j-i);w[:int(.04*SR)]=np.linspace(0,1,int(.04*SR));w[-f:]=np.linspace(1,0,f)**1.5;j=min(j,len(fen));fen[i:j]=np.maximum(fen[i:j],w[:j-i])
for a,b,s,g in Q:
    if b-a<1:continue
    a=max(0,a);comique(a,b,1.15*g) if s=='com' else morceau(a,b,s,{'sombre':.7,'piano':.85,'chaud':.95,'tension':.95,'drive':1.1,'espoir':1.1,'groove':1.}[s]*g);porte(a,b)
for q0,q1,g in(('0.9','0.10',0),):pass
def ber(a,b,st,g=1.,bpm=84,k0=0,f=1.):berceuse(sec,a,b,st,g,bpm,k0);porte(a,b+.6,f)
ber(L_('2.16'),L_('2.18',-.2),'boite',.9);ber(L_('3.14'),L_('4.0',-.6),'boite',.9);ber(L_('4.20'),L_('4.21',-.2),'boite',.85);ber(L_('5.0'),L_('5.4',-.3),'boite',.9);ber(L_('5.6'),L_('5.8',-.2),'boite',.9);ber(L_('5.10'),L_('5.11',-.1),'boite',.8)
ber(L_('6.10'),L_('6.16',-.1),'boite',.95,76);ber(L_('6.18'),L_('7.0',-.5),'boite',.9,76)
# la partie : piano, puis tout le monde à partir du tic-tac ; ensuite la lettre
c0=L_('7.4',.2);c1=L_('7.9');c2=L_('7.15');n4=4*60/92;kb=lambda x,a0:max(1,int(round((x-a0)/n4)))
t1=c0+kb(c1,c0)*n4;t2=t1+kb(c2,t1)*n4
berceuse(sec,c0,t1,'piano',.85,92);berceuse(sec,t1,t2,'pleine',1.05,92);berceuse(sec,t2,L_('7.21',.3),'piano',.95,92,k0=8);porte(c0,L_('7.21',.6),.4)
ber(L_('8.4'),L_('8.9',-.1),'piano',.95,72);ber(L_('9.6'),L_('9.8',-.1),'boite',1.,84)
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
# 0
pose(am,np.stack([vibre(.01)]*2),0,0);ecran('0.0',.25);ecran('0.4');ecran('0.7');add(fx,impact(),L_('0.5',.05),.5);add(fx,frappe(),L_('0.5',.05),.4);toboggan('0.5',1.35,max(1.2,LL[(0,5)]['d']-1.4))
add(fx,sonnette(),L_('0.8',.1),.30);add(fx,impact(),wi('0.10',5),.32);tictac(L_('0.10'),L_('1.0'),.2,.5)
for x in(.3,.8,1.4,1.9):add(fx,pop(900+300*(x%1)),L_('0.6',x),.06)
# 1
for k in (2,6,10):add(fx,pop(500+40*k),wi('1.2',k),.15)
for k in range(4):add(fx,bois_tape(),wi('1.2',6)+.12*k,.22);add(fx,bois_tape(),wi('1.2',10)+.12*k,.22)
for k in(0,9,17):add(fx,horloge(),wi('1.5',k),.4)
tictac(L_('1.6'),L_('1.8'),.22,1.);add(fx,impact(),L_('1.7',.1),.14)
for x in np.arange(L_('1.8',.5),wi('1.8',11),.13):add(fx,horloge(),x,.25);
for x in np.arange(L_('1.8',.7),wi('1.8',11),.42):add(fx,clac(620),x,.10)
add(fx,ding(520,1.4),wi('1.8',11),.2);add(fx,tremblement(.7),L_('1.10',.9),.22);add(fx,prout()*0,L_('1.10'),0)
add(fx,pop(700),wi('1.11',7),.0)
for x in np.arange(wi('1.11',7),fin('1.11'),.11):add(fx,horloge(),x,.10,.5)
dong('1.12',.02);add(fx,descend(.7),L_('1.13',.0),.16);add(fx,pop(300),L_('1.13',.5),.2)
for x in(.1,.35,.6,.85):add(fx,souffle(.14,2),L_('1.14',x),.14)
add(fx,pop(880),L_('1.15',.1),.28);add(fx,pop(990),L_('1.19',.55),.26);add(fx,pop(500),L_('1.21',1.4),.1);compteur('1.18')
# 2
add(fx,bois_craque(),L_('2.0',.3),.12);add(fx,frappe(),L_('2.0',.95),.10)
for x in np.arange(L_('2.0',.2),L_('2.0',5.5),.17):add(fx,pas(.6),x,.08,rng.uniform(-.7,.7))
def ecrire(a,d):pose(fx,np.stack([plume(d)]*2),a,.05)
ecrire(L_('2.1'),1.6);dong('2.2',wi('2.2',7)-L_('2.2'),.32);add(fx,monte(.4),L_('2.5',.9),.10);compteur('2.5',1.1)
for x in np.arange(L_('2.6'),L_('2.6',2.4),.5):add(fx,clac(2400),x+.2,.10);add(fx,pop(360),x+.35,.08)
for x in np.arange(L_('2.6',5.7),L_('2.7',-.1),.667):add(fx,boing(),x,.16)
add(fx,impact(),wi('2.7',3),.25);add(fx,verre() if 'verre' in globals() else clac(2500),wi('2.7',3)+.1,.2)
add(fx,bzzz(1.2),L_('2.8',2.2),.14);add(fx,vrr(92,max(.4,wi('2.8',22)-wi('2.8',19))),wi('2.8',19),.16);add(fx,pin(max(1.,fin('2.8')-wi('2.8',22)+.2)),wi('2.8',22),.10)
add(fx,pop(520),L_('2.9',.15),.2)
for k in range(3):add(fx,F(rng.normal(0,1,int(.16*SR)),900)*np.exp(-T(.16)*22)*3,wi('2.9',18)+.35*k,.16)
toboggan('2.10',3.4,max(1.2,LL[(2,10)]['d']-3.5));add(fx,frappe(),fin('2.10')+.1,.4)
for k in range(26):add(fx,clac(1800+60*k),L_('2.11',4.1)+.05*k*(1+.02*k),.07,rng.uniform(-.4,.4))
for q in(196,247,294,392):add(fx,boite(int(69+12*np.log2(q/440)),1.4),L_('2.11',3.5),.22)
for x in np.arange(L_('2.12'),L_('2.13'),.12):add(fx,pas(.7),x,.09,.6*np.sin(x*2.2))
add(fx,impact(),L_('2.14',.1),.22);ecrire(L_('2.15',.6),1.2);add(fx,pop(520),L_('2.15',.5),.12)
for q in('1.4','2.19','3.16','5.9'):add(fx,pop(330),L_(q,.28),.2);add(fx,horloge(),L_(q,.6),.3);add(fx,horloge(),L_(q,1.1),.22)
# 3
dong('3.0',wi('3.0',1)-L_('3.0'),.40);ecrire(L_('3.1',.5),1.);compteur('3.3',.05);add(fx,impact(),L_('3.3'),.2);ecrire(L_('3.7'),1.)
b=wi('3.7',7);pp=(fin('3.7')-b)/8.2
for k in range(8):add(fx,gong(.6)[:int(.5*SR)],b+k*pp,.12+.02*k);add(fx,horloge(),b+k*pp,.3)
for x in np.arange(L_('3.6'),L_('3.6',.8),.09):add(fx,horloge(),x,.22)
add(fx,impact(),L_('3.9'),.12);add(fx,clac(700),L_('3.10',.6),.22)
for x in np.arange(wi('3.12',13),wi('3.12',17),.22):add(fx,bois_craque()[:int(.25*SR)],x,.16)
for k in range(9):add(fx,pop(260+22*k),L_('3.13',.35+.16*k),.06)
ecrire(wi('3.17',7),3.2);add(fx,souffle(.2,2),wi('3.17',21),.14);tictac(L_('3.14'),L_('4.0',-.4),.0)
# 4
for k in range(3):add(fx,clac(2900),wi('4.2',5)+.55*k,.24);add(fx,souffle(.2,2),wi('4.2',5)+.55*k,.08)
add(fx,bois_craque(),L_('4.2',.05),.14);compteur('4.0');tictac(L_('4.3'),L_('4.9'),.26,1.);dong('4.9',.02)
for x in(.25,.4):add(fx,pop(760+300*x),L_('4.10',x),.22)
for k in(7,14,20):add(fx,pop(420),wi('4.11',k),.16)
add(fx,impact(),L_('4.13',-.05),.14)
for k in range(3):add(fx,impact(),wi('4.14',17)+.45*k,.14);add(fx,pop(560),wi('4.14',17)+.45*k,.14)
add(fx,souffle(.4,1.3),L_('4.16',.25),.22);add(fx,F(rng.normal(0,1,int(.35*SR)),700)*np.exp(-T(.35)*12)*3.4,L_('4.16',.6),.5);add(fx,frappe(),L_('4.16',.6),.3);add(fx,pop(200),L_('4.16',.75),.25)
def porte_g(d=1.6):t=T(d);f=250+190*np.sin(2*np.pi*.8*t)+60*np.sin(2*np.pi*3.1*t);p=np.cumsum(f)/SR;return F((2*(p%1)-1)*(.5+.5*np.sign(np.sin(2*np.pi*(17+9*t)*t))),[500,3800],'band')*np.sin(np.pi*t/d)**.6*.5
add(fx,porte_g(),L_('4.18',1.4),.16);add(fx,pop(640),wi('4.19',11),.22);add(fx,ding(1320,1.4),wi('4.19',11)+.05,.16);add(fx,clac(1500),wi('4.19',11)-.1,.2)
def ronfle(d=1.5):t=T(d);return F(rng.normal(0,1,len(t)),[90,420],'band')*np.sin(np.pi*t/d)**2*(.6+.4*np.sin(2*np.pi*27*t))*3
for k in range(3):add(fx,ronfle(),L_('4.20',.4+2.1*k),.06,(-.4,.4,0)[k])
dong('4.21',wi('4.21',4)-L_('4.21'),.28);add(fx,ding(1760,1.6),wi('4.25',7),.2);pose(am,applaud(2.4),wi('4.25',7)+.1,.10)
# 5
compteur('5.0',.05);add(fx,bois_craque(),L_('5.3',.2),.14);compteur('5.4');add(fx,clac(520),wi('5.4',2)+.12,.45);add(fx,frappe(),wi('5.4',2)+.12,.35);add(fx,croque_() if 'croque_' in globals() else clac(800),wi('5.4',2)+.16,.3)
for x in np.arange(L_('5.6'),fin('5.6'),.42):add(fx,F(rng.normal(0,1,int(.30*SR)),[200,1300],'band')*np.hanning(int(.30*SR)),x,.14)
add(fx,vibre(.7),wi('5.8',5)-.5,.12);compteur('5.11');add(fx,souffle(.3),L_('5.11',5.0),.0)
def ruban(d=.45):t=T(d);return F(rng.normal(0,1,len(t)),[1200,7000],'band')*(.6+.4*np.sign(np.sin(2*np.pi*60*t)))*np.minimum(1,t/.03)*np.minimum(1,(d-t)/.02)
for k in range(3):add(fx,ruban(),L_('5.12',.05+.42*k),.12)
for k in range(2):add(fx,ruban(),wi('5.12',10)-.2+.4*k,.12)
add(fx,clac(2700),wi('5.13',17),.16);tictac(wi('5.15',9),L_('6.1'),.30,1.)
# 6
dong('6.1',.02,.62);compteur('6.2',.05)
for k,x in enumerate(np.cumsum(np.geomspace(.32,.07,34))):
    if L_('6.8')+x<L_('6.9'):add(fx,horloge(),L_('6.8')+x,.16+.006*k)
for x in(.4,.95):add(fx,F(rng.normal(0,1,int(.30*SR)),[300,1600],'band')*np.hanning(int(.30*SR)),L_('6.10',x),.16,.4)
for x in np.arange(L_('6.11'),fin('6.11'),.40):add(fx,F(rng.normal(0,1,int(.26*SR)),[250,1400],'band')*np.hanning(int(.26*SR)),x,.13,.4-.6*(x-L_('6.11'))/LL[(6,11)]['d']);add(fx,pas(.5),x+.2,.09)
for x in np.arange(wi('6.12',13),fin('6.12')+.1,.393):add(fx,bois_tape(),x,.30)
add(fx,bois_tape(),wi('6.13',10),.22);add(fx,ding(1046,1.6),L_('6.14',1.),.12);add(fx,souffle(.7)[::-1],L_('6.16',.4),.18)
for k in(5,13):add(fx,horloge(),wi('6.17',k),.5)
for k in(0,8):add(fx,pop(700),wi('6.17',k),.12)
# 7
for x in np.arange(L_('7.0'),L_('7.4'),.10):add(fx,horloge(),x,.13)
b=wi('7.1',5);add(fx,clac(900),b,.3);[add(fx,bois_tape(),b+.06*k,.25,rng.uniform(-.3,.3)) for k in range(12)]
add(fx,bois_tape(),L_('7.2',.3),.25);de_roule(L_('7.5',.35));compteur('7.5',wi('7.5',4)-L_('7.5'));add(fx,monte(.35),L_('7.6',.4),.12);add(fx,F(rng.normal(0,1,int(.22*SR)),600)*np.exp(-T(.22)*18)*3.2,L_('7.6',1.15),.35);add(fx,pop(230),L_('7.6',1.18),.3);compteur('7.6',wi('7.6',11)-L_('7.6'))
b=wi('7.7',10);[add(fx,bois_tape(),b+.13*k,.26) or add(fx,pop(500+45*k),b+.13*k,.07) for k in range(10)]
add(fx,vibre(.8),wi('7.8',14),.16);add(fx,horloge(),fin('7.9')-.45,.9);add(fx,clac(900),fin('7.9')-.45,.25);add(fx,horloge(),L_('7.10',.12),.9);add(fx,clac(760),L_('7.10',.12),.25);tictac(L_('7.10',1.12),L_('7.21'),.22,1.)
for q in('7.12','7.13','7.14'):add(fx,gong(.5)[:int(1.5*SR)],L_(q),.12);compteur(q,.1)
de_roule(wi('7.12',12)-.6,.6);add(fx,pop(500),wi('7.13',12)+.5,.12);de_roule(L_('7.21',.35),max(.3,wi('7.21',4)-L_('7.21')-.5));dong('7.21',wi('7.21',4)-L_('7.21'),.62)
# 8
tictac(L_('8.0',1.),L_('8.14'),.10,1.)
for x in np.arange(L_('8.4'),wi('8.4',9),.4):add(fx,souffle(.16,2),x,.10)
def papier(d=.5):t=T(d);return F(rng.normal(0,1,len(t))*(rng.random(len(t))>.9)*3,[1500,8000],'band')*np.sin(np.pi*t/d)
add(fx,papier(),wi('8.4',9),.12);add(fx,papier(.4),L_('8.6',-.15),.10);ecrire(L_('8.6',.05),1.6);ecrire(L_('8.7',.05),1.4)
for o in(.05,.75):add(fx,vibre(.55),L_('8.9',o),.17)
add(fx,vibre(.5),wi('8.9',4)+.3,.10);add(fx,ding(1320,1.8),L_('8.11',.1),.10);add(fx,clac(700),wi('8.12',5)-.1,.25)
for k in(7,11,16):add(fx,pop(380+20*k),wi('8.14',k),.12)
d=LL[(8,15)]['d'];toboggan('8.15',.1,d*.62);add(fx,impact(),L_('8.15',.1+d*.62),.3);pose(am,applaud(2.2),L_('8.15',.2+d*.62),.10)
# 9
add(fx,gong(.6),L_('9.0'),.2)
for k in range(5):add(fx,bois_tape(),wi('9.1',10)+.14*k,.24)
add(fx,sonnette(),L_('9.2',.1),.16);tictac(L_('9.3'),L_('9.8',-.1),.20,1.);add(fx,F(rng.normal(0,1,int(.16*SR)),900)*np.exp(-T(.16)*22)*3,wi('9.4',9),.22);add(fx,impact(),wi('9.4',9),.2);add(fx,impact(),L_('9.7'),.14);dong('9.8',fin('9.8')-L_('9.8')-.25,.5)
for o in(2.6,3.2):add(fx,pop(520+90*o),L_('9.9',o),.18)
def oiseaux_():pass
pose(am,grillons(L_('1.10')-L_('1.6')),L_('1.6'),.008) if 'grillons' in globals() else None
rever(fx,IRc,.22)
V,_sr=sf.read(VOIX);V=V if V.ndim==1 else V[:,0]
if _sr!=SR:V=resample_poly(V,SR//np.gcd(SR,_sr),_sr//np.gcd(SR,_sr))
V=np.concatenate([V,np.zeros(N+SR*4)])[:N+SR*4].astype('f');rms_=lambda x:np.sqrt(np.mean(x[np.abs(x)>.03*np.abs(x).max()]**2));V*=.11/rms_(V)
fin_=src[src.index("V=F(V,75,'high')"):].replace(".080/np.sqrt",".078/np.sqrt");exec(fin_)
q=np.abs(V[:N])>.02;sm=lambda a:20*np.log10(np.sqrt(np.mean(a[0,:N][q]**2))+1e-9);print('pendant la voix : voix %.1f musique %.1f bruit %.1f ambiance %.1f'%(sm(VS*1.45),sm(M),sm(fx),sm(am)))
