// node critique.node.js dossier [numéros de plans, ex. 0,4,7] : une image par plan (prise à 55 % de sa durée) + plans.json [[numéro, clé, début, fin]]. Lancé depuis films3d/moteur (usine/critique.py)
const {chromium}=require(process.env.CHROME?'playwright-core':'playwright');const srv=require('./serveur')(0);const fs=require('fs');
(async()=>{const [d,choix]=process.argv.slice(2),voulus=choix?new Set(choix.split(',').map(Number)):null;
const b=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{}),args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage();p.on('pageerror',e=>console.log('PE',e.message));await p.goto(`http://localhost:${srv.address().port}/page.html?${process.env.F}&z=0.5`);await p.waitForFunction('window.ok',null,{timeout:120000});
const P=await p.evaluate('plans()'),tot=await p.evaluate('total'),L=P.map((q,i)=>[i,q[1],q[0],P[i+1]?.[0]??tot]);
for(const [i,,a,z] of L){if(voulus&&!voulus.has(i))continue;const u=await p.evaluate(t=>img(t,.88),a+(z-a)*.55);fs.writeFileSync(`${d}/${i}.jpg`,Buffer.from(u.split(',')[1],'base64'))}
fs.writeFileSync(`${d}/plans.json`,JSON.stringify(L));await b.close();process.exit()})()
