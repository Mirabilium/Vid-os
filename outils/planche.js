const {chromium}=require('playwright');const fs=require('fs');
// Planche d'images d'une série : node outils/planche.js true_story.json [id,id…] -> /tmp/planche_1.png…
const R=require('path').resolve(__dirname,'..'),{execSync}=require('child_process');
execSync('rm -f /tmp/z_*');
(async()=>{const S=JSON.parse(fs.readFileSync(R+'/scripts_series/'+process.argv[2]));const b=await chromium.launch();const pg=await b.newPage();pg.on('pageerror',e=>console.log('ERR',e.message));await pg.goto('file://'+R+'/render3d/foot.html');let n=0;
const ids=(process.argv[3]||'').split(',').filter(Boolean);
for(const e of S.episodes.filter(e=>!ids.length||ids.includes(e.id))){let t=0;const words=[];const plans=e.plans.map(p=>{const o={...p,s:t};for(const x of p.texte.split(' ')){words.push({w:x,s:t,e:t+.4});t+=.42}o.e=t;return o});await pg.reload();await pg.evaluate(c=>window.init(c),{look:'pixel',seed:3,W:1080,H:1920,fps:30,plans,words,accroche:{petit:e.petit,grand:e.grand,duree:1.5},sigle:S.sigle,sport:'foot'});
const T=[.3,...plans.map(p=>p.s+(p.e-p.s)*.62)];for(let i=0;i<9;i++){const x=T[i];if(x==null){execSync(`ffmpeg -y -loglevel error -f lavfi -i color=black:s=1080x1920 -frames:v 1 /tmp/z_${String(n++).padStart(3,'0')}.jpg`);continue}const u=await pg.evaluate(t=>window.frame(t),x);fs.writeFileSync(`/tmp/z_${String(n++).padStart(3,'0')}.jpg`,Buffer.from(u.split(',')[1],'base64'))}}await b.close();execSync('rm -f /tmp/planche_*.png; ffmpeg -y -loglevel error -framerate 1 -i /tmp/z_%03d.jpg -vf "scale=170:-1,tile=9x4:padding=4" /tmp/planche_%d.png')})()
