"""Film « Ombre » : voix + musique composée ici + bruitages -> mix.wav.  python3 son.py <voix.wav>"""
import os;ICI=os.path.dirname(os.path.abspath(__file__));OUT=ICI+"/../outils";MOT=ICI+"/../moteur"
import json,sys,numpy as np,soundfile as sf
src=open(OUT+'/synth.py').read();JT=json.load(open(MOT+'/tl.json'))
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
# --- la valse de Marcel (composée pour le film)
VAL=[([53,57,60],[(0,69,2),(2,72,1)]),([53,57,60],[(0,77,3)]),([55,58,62],[(0,74,2),(2,70,1)]),([48,58,64],[(0,72,3)]),([57,61,67],[(0,73,2),(2,76,1)]),([50,57,65],[(0,74,2),(2,69,1)]),([55,58,62],[(0,70,1),(1,69,1),(2,67,1)]),([48,58,64],[(0,72,3)]),
([53,57,60],[(0,69,2),(2,72,1)]),([53,57,60],[(0,77,2),(2,81,1)]),([46,58,62],[(0,79,2),(2,77,1)]),([46,58,61],[(0,73,2),(2,77,1)]),([48,57,65],[(0,72,2),(2,69,1)]),([50,60,66],[(0,69,1),(1,72,1),(2,74,1)]),([48,58,64],[(0,70,1),(1,74,1),(2,76,1)]),([53,57,60],[(0,77,3)])]
def valse(b_,a,b,style,niv=1.,bpm=126,k0=0,dec=0):
    n=60/bpm;t=a;k=k0
    while t<b-.1:
        ch,me=VAL[k%16];ral=1.
        if style=='boite':
            [add(b_,boite(m+12,1.8),t+s*n,niv*.8,.1) for s,m,d in me];k%2==0 and add(b_,boite(ch[0]+12,1.8),t,niv*.35,-.2)
        elif style=='gramo':
            add(b_,tuba(ch[0]-12,.3),t,niv*.7);[add(b_,accord(m,n*.55),t+s*n,niv*.75) for s in(1,2) for m in ch[1:]];[add(b_,accord(m,d*n*.98),t+s*n,niv*1.7) for s,m,d in me];[add(b_,accord(m-12,d*n*.98),t+s*n,niv*.7) for s,m,d in me]
        else:
            add(b_,piano(ch[0]-12,2.6),t,niv*.55);[add(b_,piano(m,1.4),t+s*n+rng.normal(0,.006),niv*.26,.25) for s in(1,2) for m in ch[1:]];[add(b_,piano(m,2.6),t+s*n+rng.normal(0,.006),niv*.85,-.15) for s,m,d in me]
            if style=='pleine':[add(b_,violon(m,d*n*1.02),t+s*n,niv*1.15,.15) for s,m,d in me];[add(b_,violon(m,3*n),t,niv*.35,-.3) for m in ch[1:]]
        k+=1;t+=3*n
Q=[(L_('0.0',-.2),L_('0.6',.2),'com',.95),(L_('0.8'),L_('0.10',-.05),'tension',.6),(L_('0.11',.8),L_('1.8',-.1),'com',1.),(L_('1.8'),L_('1.11',-.1),'piano',.7),(L_('1.12'),L_('1.15',-.2),'com',1.),(L_('1.15'),L_('1.17'),'sombre',.7),(L_('1.18'),L_('2.0',-.3),'com',1.),
(L_('2.0'),L_('2.7',-.1),'drive',.9),(L_('2.9'),L_('2.13'),'tension',.7),(L_('2.15'),L_('2.20',-.1),'com',1.05),(L_('2.20'),L_('3.0',-.3),'piano',.8),(L_('3.0'),L_('3.3',-.1),'com',.9),(L_('3.5'),L_('3.8',2.3),'chaud',.8),(L_('3.9'),L_('3.12'),'chaud',.6),(L_('3.12'),L_('4.0',-.3),'sombre',.7),
(L_('4.1'),L_('4.6',-.15),'tension',.75),(L_('4.6'),L_('5.0',-.5),'piano',.95),(L_('5.0'),L_('5.4',1.8),'tension',.85),(L_('5.5'),L_('5.11',-.1),'groove',.8),(L_('5.12',1.0),L_('5.18'),'sombre',.95),
(L_('6.0'),L_('6.9',-.1),'com',1.05),(L_('6.9'),L_('6.10',1.1),'tension',.8),(L_('6.12'),L_('6.13',.7),'sombre',.7),(L_('7.0',-.1),L_('7.10',-.05),'drive',1.15),(L_('7.14'),L_('7.17',-.1),'drive',1.),(L_('7.18'),L_('7.22',-.1),'drive',1.1),(L_('7.22'),L_('7.24',2.6),'espoir',1.05),(L_('7.25'),L_('7.28',1.4),'sombre',.8),
(L_('9.0'),L_('9.3',.4),'com',.95),(L_('9.6',1.2),L_('9.8',-.3),'espoir',.8),(L_('9.8'),L_('9.14',4.6),'com',.95),(L_('9.14',5.2),TOT,'com',1.1)]
fen=np.zeros(N+SR*4,'f')
def porte(a,b,f1=.5):
    i,j=max(0,int(a*SR)),int(b*SR);f=min(int(f1*SR),(j-i)//3);w=np.ones(j-i);w[:int(.04*SR)]=np.linspace(0,1,int(.04*SR));w[-f:]=np.linspace(1,0,f)**1.5;j=min(j,len(fen));fen[i:j]=np.maximum(fen[i:j],w[:j-i])
for a,b,s,g in Q:
    if b-a<1:continue
    a=max(0,a);comique(a,b,1.15*g) if s=='com' else morceau(a,b,s,{'sombre':.7,'piano':.85,'chaud':.95,'tension':.95,'drive':1.1,'espoir':1.1,'groove':1.}[s]*g);porte(a,b)
# valse : citations
valse(sec,L_('3.3'),L_('3.5',-.2),'boite',1.,108);porte(L_('3.3'),L_('3.5',.2),1.);import gc
a=L_('8.12');b=fin('8.26')+.3
# jouée en entier : piano, puis violons quand elle raconte la soirée, puis tout le monde quand l'ombre revient
c1=L_('8.17');c2=L_('8.24');n3=3*60/112
kb=lambda x,a0:int(round((x-a0)/n3))
t1=a+kb(c1,a)*n3;t2=t1+kb(c2,t1)*n3
valse(sec,a,t1,'piano',.95,112);valse(sec,t1,t2,'pleine',.8,112,k0=8);valse(sec,t2,b,'pleine',1.15,112,k0=8);porte(a,b+1.2,1.6)
exec(src[src.index("from scipy.signal import oaconvolve"):src.index("for c in J:\n    P=c['plan']")])
# le tourne-disque : même valse, petit pavillon, craquements
ga,gb=L_('8.1'),L_('8.12',.3);Ng=int((gb-ga)*SR);gr=np.zeros((2,Ng+SR*3),'f');valse(gr,0.,gb-ga,'gramo',1.,112);m=gr.sum(0);del gr;m=F(m,[420,3000],'band',2);m=np.tanh(m*2.2)*.5;n_=len(m)
cr=(rng.random(n_)>.99975)*rng.normal(0,1.6,n_);cr=F(cr,[900,6000],'band');sil=F(rng.normal(0,1,n_),[1500,5000],'band')*.012
e=np.interp(np.arange(n_)/SR+ga,[ga,ga+1.6,L_('8.2'),L_('8.2',1.5),L_('8.12',-.6),gb],[0,.35,.45,1,1,0]);GR=((m+cr*.5+sil)*e).astype('f');del m,cr,sil,e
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
# ambiances
zone('0.0','1.2',oiseaux,.05,-.2);zone('1.18','1.21',oiseaux,.05);zone('2.15','2.18',oiseaux,.05);zone('2.18','2.20',lambda d:foule(d,.7),.035);zone('2.20','3.1',oiseaux,.05);zone('4.3','4.6',oiseaux,.045);zone('6.0','6.1',oiseaux,.05);zone('6.2','6.3',oiseaux,.05);zone('9.0','9.8',oiseaux,.05)
def grillons(d):
    t=T(d);x=np.sin(2*np.pi*4300*t)*(np.sin(2*np.pi*21*t)>.2)*(np.sin(2*np.pi*.9*t)>-.2);y=np.sin(2*np.pi*4650*t)*(np.sin(2*np.pi*24*t)>.2)*(np.sin(2*np.pi*.7*t+1)>-.1);return np.stack([F(x,6000),F(y,6000)])*np.minimum(1,t/.5)*np.minimum(1,(d-t)/.5)
zone('5.0','6.0',grillons,.012);zone('3.5','3.9',grillons,.008)
zone('6.9','7.0',pluie_,.030,1.6);zone('7.0','7.25',pluie_,.085,-.1);zone('7.25','8.2',pluie_,.030);zone('8.2','8.12',pluie_,.012)
for q,o,g in(('6.10',1.15,.42),('6.12',.4,.12),('7.0',.2,.30),('7.4',.3,.20),('7.9',.2,.22),('7.13',.3,.14),('7.18',1.2,.28),('7.20',.2,.18),('7.25',.8,.16)):add(fx,tonnerre(),L_(q,o),g,rng.uniform(-.3,.3))
pose(am,grele_(L_('7.17')-L_('7.16',.8),90),L_('7.16',.8),.22);pose(am,grele_(fin('7.17')-L_('7.17')+.6,60),L_('7.17'),.16);pose(fx,grele_(1.4,9,1),L_('7.17',.25),.30)
# 0
ta=L_('0.0',-.2)
saut(ta+.1,L_('0.9',-1.0),.4545,.07)
tb=L_('0.6',.95);add(fx,souffle(.3,1.4),tb-.3,.22,.6);add(fx,frappe(),tb,.6);add(fx,boing(),tb+.02,.30);add(fx,impact(),tb,.25);saut(tb+.25,L_('0.8',.1),.4545,.15);add(fx,monte(.3),L_('0.8',.1),.10);add(fx,frappe(),L_('0.10',1.1),.16);compteur('0.11',.9)
add(fx,F(rng.normal(0,1,int(.5*SR)),[900,3500],'band')*np.sin(np.pi*T(.5)/.5)*.3,L_('0.5',.2),.12)
# 1
for x in np.arange(L_('1.1',1.5),L_('1.2',-.3),.5):add(fx,horloge(),x,.14)
add(fx,clac(1700),L_('1.2',1.5),.16);add(fx,pop(520),L_('1.7',1.2),.16)
def ecrire(a,d):
    pose(fx,np.stack([plume(d)]*2),a,.05)
ecrire(L_('1.7'),2.4);ecrire(L_('1.14'),1.6);ecrire(L_('1.20',.2),2.4);ecrire(L_('5.6'),1.0);ecrire(L_('5.7'),1.);ecrire(L_('5.8'),1.);ecrire(L_('5.9'),.9);ecrire(L_('5.10'),.9)
for k,o in enumerate((0,.34,.67)):add(fx,pop(420+60*k),L_('1.10',o*(LL[(1,10)]['d']+.25)),.18)
add(fx,bois_craque(),L_('1.11',.75),.16);add(fx,prout(),L_('1.11',.92),.26);add(fx,tremblement(1.0),L_('1.17',.5),.24);compteur('1.19',.1);add(fx,pop(520),L_('1.20',.3),.16)
add(fx,clac(1500),L_('1.21',2.6),.2);add(fx,ding(1760),L_('1.21',2.65),.12)
# 2
d22=L_('2.3')-L_('2.2')-0.0;
for q,a in(('2.2',d22-.75),('2.3',.42*(L_('2.4')-L_('2.3'))-.55),('2.4',.72)):
    t0=L_(q,-.12)+a;add(fx,frappe(),t0-.55,.28);add(fx,souffle(.3),t0-.4,.12);add(fx,frappe(),t0,.42);pose(am,applaud(1.2),t0+.1,.10)
add(fx,sifflet(.35),L_('2.1',1.2),.06,.4);add(fx,corbeau(),L_('2.8',.0),.10,.3);add(fx,pop(480),L_('2.7',2.2+4.0*0),.0)
for x in np.arange(L_('2.9',1.9),L_('2.9',4.6),.42):add(fx,pas(),x,.10,-.2+.1*(x%2))
add(fx,clac(1900),L_('2.9',4.9),.14);add(fx,descend(.5),L_('2.10'),.12);add(fx,tremblement(.9),L_('2.13',1.9),.24);compteur('2.14',.1)
for k,x in enumerate(np.arange(L_('2.16',.1),L_('2.16',3.4),.11)):add(fx,F(rng.normal(0,1,int(.07*SR)),[300,1600],'band')*np.hanning(int(.07*SR)),x,.07,.7-1.4*k/30)
add(fx,descend(.5),L_('2.16',1.5),.10);add(fx,pop(260),L_('2.16',2.25),.25);compteur('2.17')
add(fx,monte(.35),L_('2.18',.9),.12);add(fx,boing(),L_('2.18',1.75),.2);compteur('2.19');saut(L_('2.20'),L_('2.20',3.6),.4545,.06);compteur('2.23')
# 3
add(fx,ding(784,1.2),L_('3.0',.3),.16);add(fx,ding(622,1.2),L_('3.0',.75),.16)
def miaou(f0=620):t=T(.55);f=f0*(1+.55*np.sin(np.pi*t/.55));p=2*np.pi*np.cumsum(f)/SR;return F(sum(np.sin(h*p)/h for h in range(1,7)),2600)*np.sin(np.pi*t/.55)**.7*.4
def ronron(d):t=T(d);return F(rng.normal(0,1,len(t)),[60,240],'band')*(.5+.5*np.sin(2*np.pi*24*t))*(.6+.4*np.sin(2*np.pi*.5*t))*3
add(fx,miaou(),L_('3.1',1.5),.10);add(fx,pop(700),L_('3.1',5.3),.14);add(fx,pop(600),L_('3.1',5.6),.14);add(fx,impact(),L_('3.6',3.2),.16);add(fx,clac(1300),L_('3.6',3.7),.2);add(fx,clac(1500),L_('3.6',3.95),.2)
add(fx,F(rng.normal(0,1,int(.5*SR)),2000)*0,L_('3.9'),0);add(fx,pop(600),L_('3.12',1.4),.14)
# 4
for o in(.3,1.,1.7):compteur('4.1',o)
compteur('4.2')
for x in(.35,.62,1.15,1.42,1.95):add(fx,aboie(),L_('4.4',x),.17,-.2)
add(fx,clac(3000),L_('4.5',1.4),.28);add(fx,souffle(.2,2),L_('4.5',1.42),.12);compteur('4.6');add(fx,souffle(.5),L_('4.8',.8),.10);pose(am,applaud(2.4),L_('4.9',.2),.07)
# 5
for x in np.arange(L_('5.1',.5),L_('5.3',-.2),.172):add(fx,pas(),x,.07,-.6+.9*(x-L_('5.1'))/(L_('5.3')-L_('5.1')))
for k in range(3):add(fx,pop(420+80*k),L_('5.3',.05+1.05*k),.16)
course(L_('5.5'),L_('5.6',-.1),.08);saut(L_('5.6'),L_('5.7',-.2),.476,.10)
for k in range(3):add(fx,horloge(),L_('5.7',.2+.5*k),.18)
add(fx,impact(),L_('5.12',.0),.22);add(fx,impact(),L_('5.14',1.0),.16);add(fx,frappe(),L_('5.15',.35),.12)
for x in np.arange(L_('5.13'),L_('5.13',3.2),.62):add(fx,pas(.7),x,.09)
# 6
for x in(0,.18,.36,.54):add(fx,clac(700),L_('6.0',.1+x),.22);add(fx,frappe(),L_('6.0',.1+x),.10)
for q in('6.0','6.2','6.3','6.4'):compteur(q)
for i in range(5):add(fx,souffle(.16,2),L_('6.1',1.75+i*.28),.12);add(fx,pop(380),L_('6.1',1.6+i*.28),.10)
add(fx,impact(),L_('6.3',1.25),.18);add(fx,clac(900),L_('6.3',1.28),.25);add(fx,pop(300),L_('6.4',1.1),.25)
for i in range(10):add(fx,F(rng.normal(0,1,int(.14*SR)),600)*np.exp(-T(.14)*26)*3,L_('6.7',.35+i*.26),.12,rng.uniform(-.5,.5))
add(fx,miaou(480),L_('6.7',3.7),.12)
for x in np.arange(L_('6.9'),L_('6.10'),.5):add(fx,horloge(),x,.12)
add(fx,descend(.8),L_('6.10',1.5),.10);add(fx,impact(),L_('6.13'),.2)
# 7
course(L_('7.0'),L_('7.2',4.2));to=L_('7.2',4.25);add(fx,frappe(),to,.4);add(fx,ding(900,.5),to,.25);add(fx,boing(),to+.05,.2);saut(to+.3,L_('7.5',-.1),.476,.14)
def coche(x):add(fx,plume(.22),x,.10);add(fx,ding(1960,.7),x+.15,.14)
coche(L_('7.5',1.4));coche(L_('7.15',.0))
add(fx,horloge(),L_('7.11',.0),.4);add(fx,horloge(),L_('7.11',.38),.4);add(fx,bois_craque(),L_('7.12',.55),.3);add(fx,grince() if 'grince' in globals() else descend(.6),L_('7.12',.8),.14)
tc=L_('7.12',1.6);add(fx,souffle(.4,.8),tc-.35,.2);add(fx,impact(),tc,.75);add(fx,frappe(),tc,.7);add(fx,F(rng.normal(0,1,int(.9*SR)),2600)*np.exp(-T(.9)*6),tc,.35);add(fx,bois_craque(),tc+.1,.4)
add(fx,horloge(),L_('7.13'),.4);add(fx,ding(520,1.4),L_('7.17',.25),.34);add(fx,pop(420),L_('7.16',6.5),.2)
course(L_('7.18'),L_('7.18',1.),.12)
for x in np.arange(L_('7.18',3.2),L_('7.18',4.7),.16):add(fx,frappe(),x,.16);add(fx,clac(600),x,.10)
add(fx,souffle(.6)[::-1],L_('7.21',-.1),.14);add(fx,souffle(.6),L_('7.21',2.75),.14);add(fx,ding(660,1.2),L_('7.21',4.1),.2);add(fx,impact(),L_('7.23',2.),.22)
for k,x in enumerate(np.arange(L_('7.24',.1),L_('7.24',1.8),.24)):add(fx,clac(520+20*k),x,.18);add(fx,bois_craque()[:int(.2*SR)],x,.05)
add(fx,grince() if 'grince' in globals() else monte(.4),L_('7.24',1.9),.08);add(fx,frappe(),L_('7.26',.4),.16);add(fx,impact(),L_('7.25',.7),.16);add(fx,descend(.7),L_('7.29',.3),.12)
# 8
add(fx,frappe(),L_('8.6',.8),.12);add(fx,pop(700),L_('8.12',1.),.12)
sh=L_('8.13',4.75)
for k in range(8):add(fx,frappe(),sh+.28*k,.22);add(fx,clac(500+70*(k%3)),sh+.28*k,.16)
for k in range(6):add(fx,frappe(),L_('8.16',1.1+.22*k),.22);add(fx,clac(500+70*(k%3)),L_('8.16',1.1+.22*k),.16)
add(fx,boing(),L_('8.16',2.4),.18);add(fx,ding(1320,2.),L_('8.25',.1),.14);compteur('8.25',.5)
# 9
tb=L_('9.3',.55);add(fx,souffle(.3,1.4),tb-.3,.22,.6);add(fx,frappe(),tb,.6);add(fx,boing(),tb+.02,.30);add(fx,impact(),tb,.22);saut(tb+.25,L_('9.5',-.1),.4545,.14);course(L_('9.5'),L_('9.5',1.2),.10);add(fx,frappe(),L_('9.7',1.3),.45);add(fx,souffle(.4,1.5),L_('9.7',1.35),.2)
def verre():t=T(.8);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*(7+k)) for k,f in enumerate((2300,3170,4420,5830)))*.25+F(rng.normal(0,1,len(t)),4000,'high')*np.exp(-t*14)*.4
add(fx,verre(),L_('9.7',2.2),.20,.6);pose(am,np.stack([ronron(fin('9.9')-L_('9.9')+.4)]*2),L_('9.9',-.1),.05)
def croque():t=T(.13);return F(rng.normal(0,1,len(t))*(rng.random(len(t))>.8)*3,[700,5200],'band')*np.exp(-t*20)
for x in np.arange(L_('9.10',.3),fin('9.10')+.1,.36):add(fx,croque(),x,.10,.3)
for x in np.arange(L_('9.14',5.3),TOT-.6,.34):add(fx,croque(),x,.18,-.1)
add(fx,miaou(560),TOT-1.2,.12);add(fx,F(rng.normal(0,1,int(.35*SR)),[900,3500],'band')*np.sin(np.pi*T(.35)/.35)*.3,L_('9.12',.5),.12);add(fx,pop(700),L_('9.14',1.4),.12)
rever(fx,IRc,.22)
gg=np.stack([GR,GR]);rever(gg,IRc,.5);i=int(ga*SR);fx[:,i:i+gg.shape[1]]+=gg*.34;del gg
V,_sr=sf.read(VOIX);V=V if V.ndim==1 else V[:,0]
if _sr!=SR:V=resample_poly(V,SR//np.gcd(SR,_sr),_sr//np.gcd(SR,_sr))
V=np.concatenate([V,np.zeros(N+SR*4)])[:N+SR*4].astype('f');rms_=lambda x:np.sqrt(np.mean(x[np.abs(x)>.03*np.abs(x).max()]**2));V*=.11/rms_(V)
fin_=src[src.index("V=F(V,75,'high')"):].replace(".080/np.sqrt",".078/np.sqrt");exec(fin_)
q=np.abs(V[:N])>.02;sm=lambda a:20*np.log10(np.sqrt(np.mean(a[0,:N][q]**2))+1e-9);print('pendant la voix : voix %.1f musique %.1f bruit %.1f ambiance %.1f'%(sm(VS*1.45),sm(M),sm(fx),sm(am)))
