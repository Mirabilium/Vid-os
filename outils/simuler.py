'''Journée simulée : le vrai code fabrique les 3 versions de chaque créneau, avec fausse voix, fausse IA, AUCUNE publication.
    python3 outils/simuler.py 2026-12-29T14:00:00+01:00 …     (environ 2 à 3 min par créneau ; vidéos dans /tmp/simu/work)'''
import sys,os,shutil,subprocess,json,datetime as dt
D='/tmp/simu';shutil.rmtree(D,ignore_errors=True);shutil.copytree(str(__import__('pathlib').Path(__file__).resolve().parent.parent),D,ignore=shutil.ignore_patterns('.git','work'));os.chdir(D);sys.path.insert(0,D)
from usine import foot,voice,publish,notify,llm,soin,core
notify.send=lambda *a,**k:print('TELEGRAM',str(a[0])[:200]);notify.report=lambda r:print('RAPPORT',r.id,r.d['status'])
def narrate(texte,voix,debit,d,tag,**k):
    w=[];t=.15
    for x in texte.split():
        u=.15+.03*len(x);w.append({'w':x,'s':round(t,2),'e':round(t+u,2)});t+=u+(.25 if x[-1] in '.!?"' else .03)
    a=str(d/f'{tag}.wav');subprocess.run(['ffmpeg','-y','-loglevel','error','-f','lavfi','-i',f'anoisesrc=d={t}:a=0.09:c=pink',a]);return {'audio':a,'duration':t,'words':w,'moteur':'essai'}
voice.narrate=narrate
P=[]
def pub(p,path,meta,key=None):
    P.append((p,path.name,meta));return {'ok':True,'post_id':'x'+str(len(P)),'statut':'programmée','pour':meta.get('programmer')}
foot.publish=pub
def ask(prompt,**k):
    if 'reste' in prompt and 'pouce' in prompt:return {'reste':60,'sujet_clair':True,'texte_ok':True,'raison':'','conseil':''}
    return {'note':8,'defauts':[],'conseils':['x']}
llm.ask=ask;foot.ask=ask
for h in sys.argv[1:]:
    r=foot.serie_run(h);print(h,r and (r.d['keyword'],r.d['episode']))
    n=len(P);x=foot.run_foot(r.d['keyword'],resume=r,auto=True,heure=h)
    print('STATUT',x.d['status'],x.d.get('errors'))
    for p,v in x.d['videos'].items():print(' ',p,v.get('statut'),v['version'],v['ouverture'],v['musique'],round(v['duration'],1),v['accroche'],v['decision'],v['qa']['score'],v['qa']['eliminatoire'])
    for q in P[n:]:print('   ->',q[0],q[1],json.dumps(q[2],ensure_ascii=False)[:420])
