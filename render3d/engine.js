// Plateau 3D "bureau d'enquête" : photos d'archives, documents, carte à épingles, accessoires,
// lumière de lampe, caméra en mouvement continu. Chiffres sur fiches posées (2.5D), papier gondolé, ombres douces, poussière en avant-plan.
// Piloté depuis Python : await init(cfg) puis frame(t) -> JPEG (dataURL), image par image.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import * as topojson from "topojson-client";

const canvas = document.getElementById("c");
let W = 1080, H = 1920;
let renderer, scene, camera, composer, bokeh, cfg, rnd;
let items = {}, shots = [], poses = [];

// ------------------------------------------------------------------ utilitaires
function mulberry(a) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const smooth = (x) => { x = clamp(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); };
const easeOut = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
const lerp = (a, b, k) => a + (b - a) * k;
function canvasTex(cv, srgb = true) {
  const t = new THREE.CanvasTexture(cv);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
function noiseFill(ctx, w, h, amount, alpha) {
  const img = ctx.getImageData(0, 0, w, h), d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    const n = (rnd() - 0.5) * amount;
    d[i] += n; d[i + 1] += n; d[i + 2] += n; d[i + 3] = alpha ?? d[i + 3];
  }
  ctx.putImageData(img, 0, 0);
}
function wrapText(ctx, text, x, y, maxW, lh, maxLines = 99) {
  const words = String(text || "").split(/\s+/);
  let line = "", n = 0;
  for (const w of words) {
    const test = line ? line + " " + w : w;
    if (ctx.measureText(test).width > maxW && line) {
      ctx.fillText(line, x, y); y += lh; line = w; if (++n >= maxLines) return y;
    } else line = test;
  }
  if (line) { ctx.fillText(line, x, y); y += lh; }
  return y;
}
function loadImage(src) {
  return new Promise((res) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; });
}

// ------------------------------------------------------------------ matières
function woodTexture() {
  const cv = document.createElement("canvas"); cv.width = 2048; cv.height = 2048;
  const c = cv.getContext("2d");
  c.fillStyle = cfg.palette.bois; c.fillRect(0, 0, 2048, 2048);
  for (let p = 0; p < 9; p++) {                       // lames de parquet / plateau
    const y0 = p * 228;
    c.fillStyle = `rgba(0,0,0,${0.05 + rnd() * 0.10})`; c.fillRect(0, y0, 2048, 228);
    c.filter = "blur(1.6px)";
    for (let i = 0; i < 70; i++) {                    // veines
      c.strokeStyle = `rgba(${rnd() < 0.5 ? "20,10,4" : "255,220,180"},${0.03 + rnd() * 0.07})`;
      c.lineWidth = 1 + rnd() * 3; c.beginPath();
      let y = y0 + rnd() * 228; c.moveTo(0, y);
      for (let x = 0; x <= 2048; x += 64) { y += (rnd() - 0.5) * 6; c.lineTo(x, y); }
      c.stroke();
    }
    c.filter = "none";
    c.fillStyle = "rgba(0,0,0,0.35)"; c.fillRect(0, y0, 2048, 3);
  }
  noiseFill(c, 2048, 2048, 6);
  const t = canvasTex(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(cfg.deskBig[0] / 7, cfg.deskBig[1] / 7);
  return t;
}
// Tableau en liège (décor « enquête ») : granulés, nuances, cadre bois sombre hors champ.
function corkTexture() {
  const cv = document.createElement("canvas"); cv.width = 2048; cv.height = 2048;
  const c = cv.getContext("2d");
  c.fillStyle = "#9a6b3f"; c.fillRect(0, 0, 2048, 2048);
  for (let i = 0; i < 60000; i++) {                    // granulés de liège
    const l = rnd();
    c.fillStyle = l < 0.45 ? `rgba(70,40,18,${0.25 + rnd() * 0.35})` : l < 0.8 ? `rgba(190,140,90,${0.2 + rnd() * 0.3})` : `rgba(40,22,10,${0.3 + rnd() * 0.3})`;
    const r = 1 + rnd() * 3.2; c.beginPath(); c.ellipse(rnd() * 2048, rnd() * 2048, r, r * (0.6 + rnd() * 0.6), rnd() * 3, 0, 7); c.fill();
  }
  for (let i = 0; i < 40; i++) {                        // traces de vieilles punaises
    c.fillStyle = "rgba(30,15,5,0.55)"; c.beginPath(); c.arc(rnd() * 2048, rnd() * 2048, 2.5, 0, 7); c.fill();
  }
  noiseFill(c, 2048, 2048, 10);
  const t = canvasTex(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(cfg.deskBig[0] / 5, cfg.deskBig[1] / 5);
  return t;
}
function surfaceTexture() { return cfg.decor === "enquete" ? corkTexture() : woodTexture(); }

function paperCanvas(w, h, tint = "#efe7d4") {
  const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
  const c = cv.getContext("2d");
  if (cfg.decor === "horreur" && tint === "#efe7d4") tint = "#b9b2a2";      // papier jauni, sale
  c.fillStyle = tint; c.fillRect(0, 0, w, h);
  const g = c.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.2, w / 2, h / 2, Math.max(w, h) * 0.75);
  g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(1, "rgba(120,90,40,0.28)");
  c.fillStyle = g; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 6; i++) {                       // taches légères
    c.fillStyle = `rgba(140,100,50,${0.03 + rnd() * 0.04})`;
    c.beginPath(); c.arc(rnd() * w, rnd() * h, 20 + rnd() * 120, 0, 7); c.fill();
  }
  if (cfg.decor === "horreur") {                      // taches d'humidité et bords brûlés par le temps
    for (let i = 0; i < 5; i++) { c.fillStyle = `rgba(40,30,20,${0.08 + rnd() * 0.1})`; c.beginPath();
      c.ellipse(rnd() * w, rnd() * h, 60 + rnd() * 200, 40 + rnd() * 140, rnd() * 3, 0, 7); c.fill(); }
    const e = c.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.35, w / 2, h / 2, Math.max(w, h) * 0.72);
    e.addColorStop(0, "rgba(0,0,0,0)"); e.addColorStop(1, "rgba(25,15,8,0.55)"); c.fillStyle = e; c.fillRect(0, 0, w, h);
  }
  noiseFill(c, w, h, cfg.decor === "horreur" ? 28 : 18);
  return { cv, c };
}

// ------------------------------------------------------------------ objets du plateau
// Feuille "2.5D" : papier légèrement gondolé (coin soulevé, bombé), relief de fibre, verso, ombre de contact douce.
let FIBER = null, SOFT = null;
function fiberTex() {
  if (FIBER) return FIBER;
  const cv = document.createElement("canvas"); cv.width = cv.height = 512;
  const c = cv.getContext("2d"); c.fillStyle = "#808080"; c.fillRect(0, 0, 512, 512);
  noiseFill(c, 512, 512, 60);
  for (let i = 0; i < 900; i++) {                      // fibres
    c.strokeStyle = `rgba(${rnd() < 0.5 ? "255,255,255" : "0,0,0"},0.10)`; c.lineWidth = 1;
    const x = rnd() * 512, y = rnd() * 512, a = rnd() * 7, l = 4 + rnd() * 14;
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke();
  }
  FIBER = canvasTex(cv, false); FIBER.wrapS = FIBER.wrapT = THREE.RepeatWrapping; FIBER.repeat.set(3, 3);
  return FIBER;
}
function softShadowTex() {
  if (SOFT) return SOFT;
  const cv = document.createElement("canvas"); cv.width = cv.height = 256;
  const c = cv.getContext("2d"); c.filter = "blur(22px)"; c.fillStyle = "#000";
  c.fillRect(44, 44, 168, 168);
  SOFT = canvasTex(cv, false);
  return SOFT;
}
function sheet(w, h, tex, opts = {}) {
  const g = new THREE.Group();
  const geo = new THREE.PlaneGeometry(w, h, 36, 44); geo.rotateX(-Math.PI / 2);
  // déformation : bombé doux + un coin qui se soulève (jamais sous la table)
  const lift = opts.lift ?? (0.035 + rnd() * 0.05), bow = opts.bow ?? (0.006 + rnd() * 0.012);
  const cx = rnd() < 0.5 ? 1 : -1, cz = rnd() < 0.5 ? 1 : -1, ph = rnd() * 6;
  const P = geo.attributes.position;
  for (let i = 0; i < P.count; i++) {
    const u = P.getX(i) / (w / 2), v = P.getZ(i) / (h / 2);
    const corner = Math.max(0, (u * cx + v * cz - 1.05) / 0.95);
    const y = bow * (1 - u * u) * (1 - 0.4 * v * v) + lift * corner * corner + 0.002 * Math.sin(u * 3 + v * 2 + ph);
    P.setY(i, Math.max(0, y));
  }
  geo.computeVertexNormals();
  const front = new THREE.MeshPhysicalMaterial(Object.assign({
    map: tex, roughness: 0.88, metalness: 0, bumpMap: fiberTex(), bumpScale: 0.6,
  }, opts.glossy ? { roughness: 0.42, clearcoat: 0.55, clearcoatRoughness: 0.28, bumpScale: 0.25 } : {}));
  const m = new THREE.Mesh(geo, front); m.castShadow = true; m.receiveShadow = true; m.position.y = 0.004;
  const back = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: opts.backColor ?? 0xd8cfbb, roughness: 0.95, side: THREE.BackSide }));
  back.position.y = 0.0035; back.castShadow = true;
  const sh = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.62, h * 1.5), new THREE.MeshBasicMaterial({
    map: softShadowTex(), transparent: true, opacity: 0.7, depthWrite: false, color: 0x000000 }));
  sh.rotation.x = -Math.PI / 2; sh.position.set(0.06, 0.0012, 0.08); sh.renderOrder = -1;
  g.add(sh, back, m);
  g.userData.shadow = sh; g.userData.front = m;
  return g;
}

async function makePhoto(it) {
  const im = await loadImage(it.src);
  const maxW = 1.7, maxH = 2.1;
  let ar = im ? im.height / im.width : 0.75;
  ar = clamp(ar, 0.6, 1.45);
  const px = 1100, py = Math.round(px * ar), b = 46;
  const cv = document.createElement("canvas"); cv.width = px + 2 * b; cv.height = py + 2 * b + (it.legende ? 90 : 0);
  const c = cv.getContext("2d");
  c.fillStyle = "#f1ece0"; c.fillRect(0, 0, cv.width, cv.height);
  if (im) {                                            // remplissage "cover" centré
    const s = Math.max(px / im.width, py / im.height);
    const dw = im.width * s, dh = im.height * s;
    c.save(); c.beginPath(); c.rect(b, b, px, py); c.clip();
    c.filter = cfg.decor === "horreur" ? "grayscale(0.65) contrast(1.28) brightness(0.86)"
      : cfg.decor === "clair" ? "contrast(1.06) saturate(1.1) brightness(1.04)"
      : it.archive ? "contrast(1.05) sepia(0.15)" : "contrast(1.04) saturate(0.92)";
    c.drawImage(im, b + (px - dw) / 2, b + (py - dh) / 2, dw, dh); c.restore();
  }
  if (it.legende) {
    c.fillStyle = "#3a2f22"; c.font = "44px 'Special Elite'"; c.textAlign = "center";
    c.fillText(String(it.legende).slice(0, 38), cv.width / 2, py + b + 64);
  }
  noiseFill(c, cv.width, cv.height, 10);
  const SW = ar > 1.15 ? maxH / ar : maxW, SH = SW * cv.height / cv.width;
  const g = sheet(SW, SH, canvasTex(cv), { glossy: true, backColor: 0xeeeadf });
  g.userData.size = [SW, SH];
  return g;
}

function makeDocument(it) {
  const { cv, c } = paperCanvas(1100, 1500);
  c.fillStyle = "#2a2118"; c.textAlign = "left";
  c.font = "34px 'Special Elite'"; c.fillText(String(it.entete || "DOSSIER").toUpperCase().slice(0, 40), 90, 120);
  c.fillRect(90, 140, 920, 3);
  c.font = "112px Anton"; c.fillStyle = "#1d1712";
  let y = wrapText(c, String(it.titre || "").toUpperCase(), 90, 290, 920, 124, 3);
  c.font = "46px 'Special Elite'"; c.fillStyle = "#2f261c";
  y = wrapText(c, it.texte || "", 90, y + 40, 920, 64, 12);
  if (it.date) {                                        // tampon rouge
    c.save(); c.translate(760, 1300); c.rotate(-0.18);
    c.strokeStyle = "rgba(170,30,25,0.85)"; c.lineWidth = 10; c.strokeRect(-230, -70, 460, 130);
    c.fillStyle = "rgba(170,30,25,0.85)"; c.font = "76px Anton"; c.textAlign = "center";
    c.fillText(String(it.date).toUpperCase().slice(0, 14), 0, 30); c.restore();
  }
  const g = sheet(1.45, 1.98, canvasTex(cv));
  g.userData.size = [1.45, 1.98];
  return g;
}

// Fiche « chapitre » (vidéos longues) : chemise cartonnée kraft, onglet, numéro romain, titre du chapitre.
const ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];
function makeChapter(it) {
  const PW = 1700, PH = 1200;
  const { cv, c } = paperCanvas(PW, PH, "#c8a66d");
  c.fillStyle = "rgba(90,60,25,0.16)"; c.fillRect(0, 0, PW, 150);                 // bande de l'onglet
  c.fillStyle = "#b8935a"; c.fillRect(90, 40, 520, 110);
  c.fillStyle = "rgba(40,25,10,0.75)"; c.font = "46px 'Special Elite'"; c.textAlign = "left";
  c.fillText(String(it.entete || "DOSSIER").toUpperCase().slice(0, 22), 120, 112);
  c.textAlign = "center"; c.fillStyle = "rgba(45,28,12,0.9)";
  const label = String(it.label || "CHAPITRE").toUpperCase().slice(0, 24);
  c.font = "64px 'Special Elite'"; c.fillText(label, PW / 2, 360);
  // numéro : chiffres romains pour un chapitre, sinon tel quel (« 7 », « DIAMANT », « 10^100 »)
  const num = (label === "CHAPITRE" || label === "CHAPTER") && ROMAN[it.numero] ? ROMAN[it.numero] : String(it.numero ?? "").toUpperCase().slice(0, 14);
  let fs = 260; c.font = `${fs}px Anton`;
  while (c.measureText(num).width > PW * 0.8 && fs > 110) { fs -= 10; c.font = `${fs}px Anton`; }
  c.fillText(num, PW / 2, 640);
  c.fillRect(PW / 2 - 260, 700, 520, 6);
  c.font = "104px Anton"; c.fillStyle = "#1d140b";
  wrapText(c, String(it.titre || "").toUpperCase(), PW / 2, 840, PW * 0.84, 112, 2);
  c.save(); c.translate(PW - 300, PH - 150); c.rotate(-0.12);                   // tampon
  c.strokeStyle = "rgba(160,30,25,0.8)"; c.lineWidth = 8; c.strokeRect(-190, -60, 380, 110);
  c.fillStyle = "rgba(160,30,25,0.8)"; c.font = "60px Anton"; c.fillText("CLASSÉ", 0, 22); c.restore();
  const w = 2.6, h = w * PH / PW;
  const g = sheet(w, h, canvasTex(cv), { backColor: 0xa8874f, lift: 0.02, bow: 0.006 });
  g.userData.size = [w, h];
  return g;
}

let LAND = null;
async function land() {
  if (!LAND) {
    const r = await fetch("./node_modules/world-atlas/countries-50m.json");
    const topo = await r.json();
    LAND = { countries: topojson.feature(topo, topo.objects.countries), borders: topojson.mesh(topo, topo.objects.countries, (a, b) => a !== b) };
  }
  return LAND;
}
async function makeMap(it) {
  const L = await land();
  const pts = [[it.lon, it.lat]].concat(it.vers ? [[it.vers.lon, it.vers.lat]] : []);
  let lon0 = Math.min(...pts.map(p => p[0])), lon1 = Math.max(...pts.map(p => p[0]));
  let lat0 = Math.min(...pts.map(p => p[1])), lat1 = Math.max(...pts.map(p => p[1]));
  const span = Math.max(14, (lon1 - lon0) * 1.6, (lat1 - lat0) * 2.2);
  const cx = (lon0 + lon1) / 2, cy = (lat0 + lat1) / 2;
  const PW = 2048, PH = 1460, k = Math.cos(cy * Math.PI / 180);
  const sx = PW / span;                                    // équirectangulaire corrigée (cos latitude)
  const proj = ([lo, la]) => [PW / 2 + (lo - cx) * sx * k, PH / 2 - (la - cy) * sx];
  const { cv, c } = paperCanvas(PW, PH, "#e9dcc0");
  c.fillStyle = "rgba(160,190,200,0.25)"; c.fillRect(0, 0, PW, PH);   // mer
  const draw = (geom) => {
    const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.coordinates;
    c.beginPath();
    for (const poly of polys) for (const ring of poly) {
      ring.forEach((p, i) => { const [x, y] = proj(p); i ? c.lineTo(x, y) : c.moveTo(x, y); }); c.closePath();
    }
  };
  c.shadowColor = "rgba(60,40,20,0.35)"; c.shadowBlur = 10;
  for (const f of L.countries.features) { if (!f.geometry) continue; c.fillStyle = "#d6bf92"; draw(f.geometry); c.fill("evenodd"); }
  c.shadowBlur = 0;
  c.strokeStyle = "rgba(90,60,30,0.55)"; c.lineWidth = 2.2;
  for (const line of L.borders.coordinates) { c.beginPath(); line.forEach((p, i) => { const [x, y] = proj(p); i ? c.lineTo(x, y) : c.moveTo(x, y); }); c.stroke(); }
  c.strokeStyle = "rgba(90,60,30,0.18)"; c.lineWidth = 1.5;           // graticule
  for (let lo = Math.floor((cx - span) / 5) * 5; lo < cx + span; lo += 5) { const [x] = proj([lo, 0]); c.beginPath(); c.moveTo(x, 0); c.lineTo(x, PH); c.stroke(); }
  for (let la = Math.floor((cy - span) / 5) * 5; la < cy + span; la += 5) { const [, y] = proj([0, la]); c.beginPath(); c.moveTo(0, y); c.lineTo(PW, y); c.stroke(); }
  c.fillStyle = "#2a1d10"; c.font = "54px 'Special Elite'"; c.textAlign = "left";
  const lab = (p, txt) => { const [x, y] = proj(p); c.fillText(String(txt || "").toUpperCase().slice(0, 28), x + 34, y - 24); };
  lab([it.lon, it.lat], it.lieu); if (it.vers) lab([it.vers.lon, it.vers.lat], it.vers.lieu);
  noiseFill(c, PW, PH, 12);
  const w = 2.9, h = w * PH / PW;
  const g = sheet(w, h, canvasTex(cv), { lift: 0.025, bow: 0.008 });
  g.userData.size = [w, h];
  const toLocal = (p) => { const [x, y] = proj(p); return new THREE.Vector3((x / PW - 0.5) * w, 0.01, (y / PH - 0.5) * h); };
  const pinA = pin(0xc0261f); pinA.position.copy(toLocal([it.lon, it.lat])); g.add(pinA);
  g.userData.pins = [pinA];
  if (it.vers) {
    const pinB = pin(0xc0261f); pinB.position.copy(toLocal([it.vers.lon, it.vers.lat])); g.add(pinB);
    g.userData.pins.push(pinB);
    const a = pinA.position.clone().setY(0.16), b2 = pinB.position.clone().setY(0.16);
    const mid = a.clone().lerp(b2, 0.5); mid.y += 0.05;
    const curve = new THREE.QuadraticBezierCurve3(a, mid, b2);
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 80, 0.008, 6), new THREE.MeshStandardMaterial({ color: 0xb01c18, roughness: 0.6 }));
    tube.castShadow = true; g.add(tube); g.userData.thread = tube;
    tube.geometry.setDrawRange(0, 0);
  }
  return g;
}
function pin(color) {
  const g = new THREE.Group();
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.045, 20, 14), new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.1 }));
  head.position.y = 0.17; head.castShadow = true;
  const needle = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.17, 6), new THREE.MeshStandardMaterial({ color: 0xbbbbbb, metalness: 0.9, roughness: 0.3 }));
  needle.position.y = 0.085; needle.castShadow = true;
  g.add(head, needle); g.visible = false;
  return g;
}

// ------------------------------------------------------------------ accessoires (ambiance)
function stickyNote(color) {                        // post-it griffonné (tableau d'enquête)
  const cv = document.createElement("canvas"); cv.width = cv.height = 256;
  const c = cv.getContext("2d"); c.fillStyle = color; c.fillRect(0, 0, 256, 256);
  c.strokeStyle = "rgba(20,20,60,0.55)"; c.lineWidth = 3;
  for (let i = 0; i < 4; i++) { c.beginPath(); let x = 30, y = 60 + i * 42; c.moveTo(x, y);
    while (x < 200 - rnd() * 60) { x += 10; c.lineTo(x, y + (rnd() - 0.5) * 7); } c.stroke(); }
  noiseFill(c, 256, 256, 10);
  const g = sheet(0.55, 0.55, canvasTex(cv), { lift: 0.04, bow: 0.004, backColor: 0xd8c860 });
  g.userData.size = [0.55, 0.55];
  return g;
}
function boardProps() {
  const g = new THREE.Group();
  const [dw, dd] = cfg.desk;
  const cols = ["#f3dd6b", "#f6c35a", "#9fd3e6", "#f29ab0"];
  for (let i = 0; i < 9; i++) {
    const n = stickyNote(cols[i % cols.length]);
    const x = (rnd() - 0.5) * dw * 1.3, z = (rnd() - 0.5) * dd * 1.3;
    n.position.set(x, 0.005, z); n.rotation.y = (rnd() - 0.5) * 0.4; g.add(n);
    const p = pin([0xc0261f, 0x1e5bc6, 0x2a9d4b][i % 3]); p.visible = true; p.position.set(x, 0.01, z - 0.18); g.add(p);
  }
  return g;
}
function props() {
  if (cfg.decor === "enquete") return boardProps();
  const g = new THREE.Group();
  const metal = new THREE.MeshStandardMaterial({ color: 0x2b2b2b, metalness: 0.8, roughness: 0.35 });
  const brass = new THREE.MeshStandardMaterial({ color: 0xb08d57, metalness: 0.9, roughness: 0.3 });
  // lampe de bureau
  const lamp = new THREE.Group();
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.42, 0.08, 40), metal);
  const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.6, 12), brass);
  arm.position.set(0.2, 0.8, 0); arm.rotation.z = -0.25;
  const head = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.5, 40, 1, true), new THREE.MeshStandardMaterial({ color: 0x1f3d2b, metalness: 0.4, roughness: 0.4, side: THREE.DoubleSide }));
  head.position.set(0.55, 1.5, 0); head.rotation.z = 2.3;
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffe6b0 }));
  bulb.position.set(0.68, 1.38, 0);
  [base, arm, head].forEach(m => { m.receiveShadow = true; });
  lamp.add(base, arm, head, bulb);
  lamp.position.set(-8.2, 0, -6.4); lamp.rotation.y = -0.6; if (cfg.decor !== "horreur") g.add(lamp);
  // tasse
  const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.18, 0.42, 32), new THREE.MeshStandardMaterial({ color: 0x7a1f1a, roughness: 0.4 }));
  mug.position.set(6.6, 0.21, -4.6); mug.castShadow = true;
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.17, 32), new THREE.MeshStandardMaterial({ color: 0x1a0d06, roughness: 0.1 }));
  coffee.rotation.x = -Math.PI / 2; coffee.position.set(mug.position.x, 0.4, mug.position.z);
  if (cfg.decor !== "horreur") g.add(mug, coffee);
  else {                                               // bougie éteinte, fumée absente : juste la cire et la mèche
    const candle = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.13, 0.55, 24), new THREE.MeshStandardMaterial({ color: 0xd9d2c0, roughness: 0.7 }));
    candle.position.set(6.6, 0.27, -4.6); candle.castShadow = true; g.add(candle);
  }
  // stylo
  const pen = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.0, 16), new THREE.MeshStandardMaterial({ color: 0x111111, metalness: 0.6, roughness: 0.3 }));
  pen.rotation.z = Math.PI / 2; pen.rotation.y = 0.5; pen.position.set(6.0, 0.03, 3.9); pen.castShadow = true; g.add(pen);
  // loupe
  const mag = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.03, 16, 48), brass);
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.27, 48), new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.12, roughness: 0.05, metalness: 0.2 }));
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.6, 16), new THREE.MeshStandardMaterial({ color: 0x3b2414, roughness: 0.6 }));
  handle.rotation.z = Math.PI / 2; handle.position.x = 0.58;
  [ring, glass, handle].forEach(m => { m.castShadow = true; }); mag.add(ring, glass, handle);
  mag.rotation.x = -Math.PI / 2; mag.position.set(-6.6, 0.04, 3.6); g.add(mag);
  // pile de dossiers
  for (let i = 0; i < 5; i++) {
    const f = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.03, 2.0), new THREE.MeshStandardMaterial({ color: i % 2 ? 0xc9a96e : 0xb8955a, roughness: 0.9 }));
    f.position.set(7.8, 0.02 + i * 0.032, 0.2 + (rnd() - 0.5) * 0.1); f.rotation.y = (rnd() - 0.5) * 0.15;
    f.castShadow = true; f.receiveShadow = true; g.add(f);
  }
  return g;
}

// ------------------------------------------------------------------ fiches "chiffre" (2.5D : posées sur le bureau)
// Avant : écran noir plat. Maintenant : fiche cartonnée sombre posée sur le plateau, le chiffre défile dessus,
// caméra en 3/4 avec profondeur de champ -> même univers que le reste, plus d'aplat 2D.
const FW = 1100, FH = 1500;
function makeFigure(it) {
  const cv = document.createElement("canvas"); cv.width = FW; cv.height = FH;
  const base = document.createElement("canvas"); base.width = FW; base.height = FH;
  const b = base.getContext("2d");
  const g = b.createLinearGradient(0, 0, FW, FH); g.addColorStop(0, "#26211b"); g.addColorStop(1, "#15120f");
  b.fillStyle = g; b.fillRect(0, 0, FW, FH);
  noiseFill(b, FW, FH, 16);
  b.strokeStyle = "rgba(230,215,180,0.18)"; b.lineWidth = 4; b.strokeRect(46, 46, FW - 92, FH - 92);
  b.fillStyle = "rgba(230,215,180,0.55)"; b.font = "36px 'Special Elite'"; b.textAlign = "left";
  b.fillText(String(it.entete || "FICHE").toUpperCase().slice(0, 36), 96, 130);
  const tex = canvasTex(cv);
  const grp = sheet(1.5, 1.5 * FH / FW, tex, { backColor: 0x1c1814, lift: 0.03 });
  grp.userData.size = [1.5, 1.5 * FH / FW];
  const target = parseFloat(String(it.valeur).replace(/\s/g, "").replace(",", ".").match(/-?\d+(\.\d+)?/)?.[0] ?? "NaN");
  const suffix = String(it.valeur).replace(/^[\s\d.,-]+/, "");
  grp.userData.fig = { cv, base, tex, it, target, suffix, last: -1 };
  drawFigure(grp.userData.fig, 1);
  return grp;
}
function drawFigure(f, k) {
  const q = Math.round(clamp(k, 0, 1) * 60) / 60;          // 60 pas suffisent : on évite de réenvoyer la texture
  if (q === f.last) return; f.last = q;
  const c = f.cv.getContext("2d"); c.drawImage(f.base, 0, 0);
  let txt = String(f.it.valeur);
  if (!isNaN(f.target)) {
    const v = f.target * easeOut(q / 0.55), dec = Number.isInteger(f.target) ? 0 : 1;
    txt = v.toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  }
  const sfx = isNaN(f.target) ? "" : f.suffix.trim();
  c.textAlign = "center"; c.fillStyle = "#f3ead8";
  let size = 330; c.font = `${size}px Anton`;
  while (c.measureText(txt).width > FW * 0.8 && size > 90) { size -= 10; c.font = `${size}px Anton`; }
  c.fillText(txt, FW / 2, FH * 0.44);
  if (sfx) { c.font = "110px Anton"; c.fillStyle = "#e8dcc2"; c.fillText(sfx.slice(0, 18), FW / 2, FH * 0.44 + 140); }
  const lw = FW * 0.5 * easeOut((q - 0.15) / 0.4);
  c.fillStyle = "#ffc830"; c.fillRect(FW / 2 - lw / 2, FH * 0.44 + (sfx ? 190 : 60), lw, 12);
  c.globalAlpha = easeOut((q - 0.25) / 0.4); c.fillStyle = "#d9d0bd"; c.font = "60px 'Special Elite'";
  wrapText(c, f.it.legende || "", FW / 2, FH * 0.44 + (sfx ? 320 : 190), FW * 0.78, 76, 4); c.globalAlpha = 1;
  f.tex.needsUpdate = true;
}

// ------------------------------------------------------------------ poussière dans le faisceau (avant-plan -> parallaxe)
function dust() {
  const n = 1300, pos = new Float32Array(n * 3), seed = new Float32Array(n);
  const [dw, dd] = cfg.desk;
  for (let i = 0; i < n; i++) {
    pos[i * 3] = (rnd() - 0.5) * dw; pos[i * 3 + 1] = 0.3 + rnd() * 5; pos[i * 3 + 2] = (rnd() - 0.5) * dd; seed[i] = rnd() * 100;
  }
  const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const cv = document.createElement("canvas"); cv.width = cv.height = 64;
  const c = cv.getContext("2d"); const rg = c.createRadialGradient(32, 32, 0, 32, 32, 32);
  rg.addColorStop(0, "rgba(255,240,210,1)"); rg.addColorStop(1, "rgba(255,240,210,0)"); c.fillStyle = rg; c.fillRect(0, 0, 64, 64);
  const pts = new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.017, map: canvasTex(cv), transparent: true, opacity: 0.55,
    depthWrite: false, blending: THREE.AdditiveBlending, color: 0xffe2b0 }));
  pts.userData = { base: pos.slice(), seed };
  return pts;
}
function moveDust(pts, t) {
  const P = pts.geometry.attributes.position, b = pts.userData.base, s = pts.userData.seed;
  for (let i = 0; i < s.length; i++) {
    P.array[i * 3] = b[i * 3] + Math.sin(t * 0.21 + s[i]) * 0.25;
    P.array[i * 3 + 1] = b[i * 3 + 1] + Math.sin(t * 0.13 + s[i] * 1.7) * 0.18;
    P.array[i * 3 + 2] = b[i * 3 + 2] + Math.cos(t * 0.17 + s[i] * 0.6) * 0.25;
  }
  P.needsUpdate = true;
}

// ------------------------------------------------------------------ mise en place
function layout(list) {
  // Disposition en serpentin : chaque nouvel objet est voisin du précédent -> trajets caméra courts.
  const cols = 3, dx = cfg.decor === "enquete" ? 3.4 : 3.1, dz = cfg.decor === "enquete" ? 2.9 : 2.6;
  const jit = cfg.decor === "enquete" ? 1.0 : 0.5, rot = cfg.decor === "enquete" ? 0.22 : 0.35;
  return list.map((id, i) => {
    const r = Math.floor(i / cols), cIdx = r % 2 ? cols - 1 - (i % cols) : i % cols;
    return [(cIdx - (cols - 1) / 2) * dx + (rnd() - 0.5) * jit, (r - 1) * dz + (rnd() - 0.5) * jit * 0.8, (rnd() - 0.5) * rot];
  });
}

window.init = async (c) => {
  cfg = c; W = c.W; H = c.H; rnd = mulberry(c.seed || 7);
  cfg.decor = c.decor || "bureau";
  const PAL = { bureau: { bois: "#4a2f1c", fond: 0x1a120c }, clair: { bois: "#9b6b43", fond: 0x2b2118 },
    horreur: { bois: "#1d1b18", fond: 0x040405 }, enquete: { bois: "#4a2f1c", fond: 0x120d09 } };
  cfg.palette = Object.assign({}, PAL[cfg.decor] || PAL.bureau, c.palette || {});
  TRANS = c.trans || 0.6;
  await document.fonts.load("100px Anton"); await document.fonts.load("40px 'Special Elite'");
  canvas.width = W; canvas.height = H;
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.VSMShadowMap; renderer.shadowMap.autoUpdate = false;  // recalculée seulement quand un objet bouge
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = { clair: 1.28, horreur: 0.8, enquete: 1.05 }[cfg.decor] || 1.0;
  cfg.exposure = renderer.toneMappingExposure;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  scene = new THREE.Scene();
  scene.background = new THREE.Color(cfg.palette.fond); scene.fog = new THREE.Fog(cfg.palette.fond, 10, 26);
  camera = new THREE.PerspectiveCamera(38, W / H, 0.05, 80);   // focale plus courte = plus de perspective (2.5D)
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;   // reflets doux sur photos/métal
  scene.environmentIntensity = 0.16;

  // plateau
  const order = []; for (const s of c.shots) if (s.item && !order.includes(s.item)) order.push(s.item);
  for (const id of Object.keys(c.items)) if (!order.includes(id)) order.push(id);   // pièces de tableau (montage hybride)
  const pos = layout(order);
  const rows = Math.ceil(order.length / 3);
  cfg.desk = [3 * 3.1 + 7, rows * 2.6 + 9]; cfg.deskBig = [cfg.desk[0] + 30, cfg.desk[1] + 30];            // marges larges : jamais de vide noir dans le cadre
  const desk = new THREE.Mesh(new THREE.BoxGeometry(cfg.deskBig[0], 0.3, cfg.deskBig[1]), new THREE.MeshStandardMaterial({ map: surfaceTexture(), roughness: cfg.decor === "enquete" ? 0.95 : 0.55, metalness: 0.05 }));
  desk.position.y = -0.15; desk.receiveShadow = true; scene.add(desk);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({ color: 0x0a0807, roughness: 1 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -3; scene.add(floor);
  scene.add(props());

  // lumières : lampe chaude (ombres douces) + contre-jour froid + ambiance
  const keyCol = { clair: 0xfff0d8, horreur: 0x9fb4d8, enquete: 0xffeacc }[cfg.decor] || 0xffd7a0;
  const key = new THREE.SpotLight(keyCol, { clair: 300, horreur: 9, enquete: 240 }[cfg.decor] || 230, 0, 0.85, 1.0, 1.6);
  const zc = (rows - 2) * 1.3; key.position.set(-3.0, 8.0, zc - 3.0); key.target.position.set(0.4, 0, zc + 0.6);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 14; key.shadow.blurSamples = 16;
  key.shadow.bias = -0.0002; key.shadow.normalBias = 0.01; key.shadow.camera.near = 2; key.shadow.camera.far = 30;
  scene.add(key, key.target);
  const H_ = cfg.decor === "horreur";
  const rim = new THREE.DirectionalLight(H_ ? 0x5a78b0 : 0x8fb4ff, H_ ? 0.35 : 0.6); rim.position.set(6, 5, 8); scene.add(rim);
  const fill = new THREE.PointLight(0xffc890, H_ ? 0 : cfg.decor === "clair" ? 16 : 10, 14, 1.6); fill.position.set(2.5, 3.2, 1.5); scene.add(fill);  // débouche le bureau
  scene.add(new THREE.HemisphereLight(0x9aa6b8, 0x2a1a0c, H_ ? 0.05 : cfg.decor === "clair" ? 0.45 : 0.28));
  if (H_) {                                            // lampe torche tenue par la caméra : elle balaie ce qu'on regarde
    cfg.torch = new THREE.SpotLight(0xcfdcff, 60, 0, 0.24, 0.55, 1.6);
    scene.add(cfg.torch, cfg.torch.target);
    scene.fog = new THREE.Fog(cfg.palette.fond, 6, 15);
  }
  cfg.dust = dust(); scene.add(cfg.dust);

  // objets
  for (let i = 0; i < order.length; i++) {
    const it = c.items[order[i]];
    let g = it.type === "photo" ? await makePhoto(it) : it.type === "carte" ? await makeMap(it)
      : it.type === "chiffre" ? makeFigure(it) : it.type === "chapitre" ? makeChapter(it) : makeDocument(it);
    const [x, z, ry] = pos[i];
    g.position.set(x, 0.01 + i * 0.002, z); g.rotation.y = ry; g.visible = false;
    g.userData.home = g.position.clone(); g.userData.rot = ry;
    if ((cfg.decor === "enquete" || it.t0 != null) && g.userData.size && it.type !== "carte") {   // punaise en haut de chaque pièce
      const tack = pin(0xc0261f); tack.position.set(0, 0.012, -g.userData.size[1] / 2 + 0.14); g.add(tack);
      g.userData.pins = (g.userData.pins || []).concat([tack]); g.userData.tack = tack;
    }
    scene.add(g); items[order[i]] = g;
  }
  // fils rouges entre pièces liées (décor enquête) ; sans lien explicite : chaque pièce est reliée à la précédente
  cfg.threads = [];
  if (cfg.decor === "enquete" || order.some((id) => c.items[id].lien && c.items[id].t0 != null)) {
    const anyLink = order.some((id) => c.items[id].lien && items[c.items[id].lien]);
    order.forEach((id, i) => {
      const to = anyLink ? c.items[id].lien : (i > 0 ? order[i - 1] : null);
      if (!to || !items[to] || to === id) return;
      const A = items[to], B = items[id];
      const pa = (g) => { const tk = g.userData.tack || (g.userData.pins || [])[0];
        const v = tk ? tk.position.clone() : new THREE.Vector3(); v.applyAxisAngle(new THREE.Vector3(0, 1, 0), g.userData.rot);
        return v.add(g.userData.home).setY(0.17); };
      const a = pa(A), b2 = pa(B), mid = a.clone().lerp(b2, 0.5); mid.z += a.distanceTo(b2) * 0.08;   // le fil pend un peu
      const curve = new THREE.QuadraticBezierCurve3(a, mid, b2);
      const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 60, 0.011, 6), new THREE.MeshStandardMaterial({ color: 0xb3141b, roughness: 0.55 }));
      tube.castShadow = true; tube.geometry.setDrawRange(0, 0); scene.add(tube);
      cfg.threads.push({ tube, item: id });
    });
  }
  // passages 2D

  // profondeur de champ maison : relit la profondeur du rendu principal (le BokehPass de three re-rendait toute la
  // scène une 2e fois pour la profondeur -> 2x plus lent sans GPU)
  const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
  rt.depthTexture = new THREE.DepthTexture(W, H); rt.depthTexture.type = THREE.UnsignedIntType;
  composer = new EffectComposer(renderer, rt);
  composer.renderTarget2.depthTexture = new THREE.DepthTexture(W, H);   // chaque tampon a SA profondeur (sinon boucle)
  composer.renderTarget2.depthTexture.type = THREE.UnsignedIntType;
  composer.addPass(new RenderPass(scene, camera));
  bokeh = new ShaderPass(DOF); bokeh.uniforms.aspect.value = W / H;
  const dofRender = bokeh.render.bind(bokeh);   // la profondeur lue est TOUJOURS celle du tampon d'entrée (pas de boucle)
  bokeh.render = (r, w, rd, dt, m) => { bokeh.uniforms.tDepth.value = rd.depthTexture; dofRender(r, w, rd, dt, m); };
  bokeh.uniforms.near.value = camera.near; bokeh.uniforms.far.value = camera.far;
  composer.addPass(bokeh); composer.addPass(new OutputPass());

  shots = c.shots;
  poses = shots.map((s, i) => shotPoses(s, i));
  window.__dbg = { renderer, composer, bokeh, scene, camera };   // diagnostic des temps de rendu
  window.ready = true;
  return true;
};

// ------------------------------------------------------------------ profondeur de champ (16 échantillons, disque de Poisson)
const DOF = {
  uniforms: { tDiffuse: { value: null }, tDepth: { value: null }, focus: { value: 4 }, aperture: { value: 0.0026 },
    maxblur: { value: 0.009 }, near: { value: 0.05 }, far: { value: 80 }, aspect: { value: 1 },
    P: { value: [[-0.94,-0.40],[0.95,-0.77],[-0.09,-0.93],[0.34,0.29],[-0.92,0.46],[-0.38,-0.12],[0.29,-0.40],[0.53,0.84],
      [-0.25,0.85],[0.82,0.06],[-0.56,-0.75],[0.60,-0.19],[-0.66,0.12],[0.05,0.55],[0.17,-0.75],[0.98,0.58]].map(([x, y]) => new THREE.Vector2(x, y)) } },
  vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
  fragmentShader: `uniform sampler2D tDiffuse; uniform sampler2D tDepth; uniform float focus, aperture, maxblur, near, far, aspect;
    varying vec2 vUv;
    float lin(float d){ float z = d * 2.0 - 1.0; return 2.0 * near * far / (far + near - z * (far - near)); }
    uniform vec2 P[16];
    void main(){
      float coc = clamp(abs(lin(texture2D(tDepth, vUv).x) - focus) * aperture, 0.0, maxblur);
      vec4 c = texture2D(tDiffuse, vUv);
      if (coc < 0.0004) { gl_FragColor = c; return; }
      vec2 s = vec2(1.0, aspect) * coc; float w = 1.0;
      for (int i = 0; i < 12; i++) {                   // 12 échantillons : flou doux, coût divisé par ~2.5
        vec2 uv = vUv + P[i] * s;
        c += texture2D(tDiffuse, uv); w += 1.0;
      }
      gl_FragColor = c / w;
    }`,
};

// ------------------------------------------------------------------ caméra
function shotPoses(s, i) {
  if (s.group && s.group.length > 1) {              // tableau : toutes les pièces reliées dans le cadre, léger recul
    const gs = s.group.map((id) => items[id]).filter((g) => g && g.userData.home);
    if (gs.length) {
      const C = new THREE.Vector3(); let R = 0;
      gs.forEach((g) => C.add(g.userData.home)); C.multiplyScalar(1 / gs.length);
      gs.forEach((g) => { R = Math.max(R, g.userData.home.distanceTo(C) + Math.max(...g.userData.size) * 0.6); });
      const fovH = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect);
      const d = Math.max(2.2, (R * 1.85) / (2 * Math.tan(Math.min(fovH, THREE.MathUtils.degToRad(camera.fov)) / 2)));
      const side = i % 2 ? 1 : -1;
      return { a: new THREE.Vector3(C.x + side * 0.4, d * 0.80, C.z + d * 0.42), b: new THREE.Vector3(C.x + side * 0.15, d * 0.92, C.z + d * 0.50),
        la: C.clone(), lb: C.clone(), d };
    }
  }
  const g = items[s.item];
  if (!g || !g.isObject3D) return null;
  const p = g.userData.home, [w, h] = g.userData.size;
  const fovH = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect);
  const fovV = THREE.MathUtils.degToRad(camera.fov);
  // l'objet tient dans le cadre en largeur ET en hauteur (indispensable en 16:9 pour les vidéos longues)
  const d = Math.max((w / 0.86) / (2 * Math.tan(fovH / 2)), (h / (W > H ? 0.64 : 0.78)) / (2 * Math.tan(fovV / 2)));
  const seen = shots.slice(0, i).filter((x) => x.item === s.item).length;
  const kind = cfg.items[s.item].type;
  // plus de plongée pure à 90° (c'est elle qui faisait « scan 2D ») : toujours un peu d'angle et de profondeur
  const seq = kind === "carte" ? [0, 3, 2] : kind === "document" ? [0, 2, 1] : kind === "chiffre" ? [1, 4]
    : kind === "chapitre" ? [0, 4] : [4, 1, 2];
  let style = seq[(seen + (s.variant || 0) + (kind === "photo" ? i : 0)) % seq.length];
  if (cfg.decor === "enquete" && kind !== "chapitre") {
    // le tableau doit se lire comme un tableau : plans larges réguliers (fils visibles) et révélation finale
    if (i === shots.length - 1 && shots.length > 3) style = 5;
    else if (seen > 0 || (i % 4 === 3)) style = 3;
  }
  const side = (i % 2 ? 1 : -1);
  const at = (dx, dy, dz) => new THREE.Vector3(p.x + dx, p.y + dy, p.z + dz);
  let a, b, la, lb;
  if (style === 0) {            // plongée inclinée qui descend lentement
    a = at(side * d * 0.10, d * 0.95, d * 0.42); b = at(side * d * 0.04, d * 0.84, d * 0.36); la = at(0, 0, -h * 0.04); lb = at(0, 0, -h * 0.02);
  } else if (style === 1) {     // 3/4 rasant, travelling latéral
    a = at(side * d * 0.48, d * 0.62, d * 0.70); b = at(side * d * 0.22, d * 0.60, d * 0.72); la = at(0, 0.02, -h * 0.10); lb = at(0, 0.02, -h * 0.08);
  } else if (style === 2) {     // détail : très près, glisse sur l'objet
    a = at(-side * w * 0.14, d * 0.52, d * 0.34 + h * 0.10); b = at(side * w * 0.14, d * 0.48, d * 0.30 + h * 0.06);
    la = at(-side * w * 0.12, 0, h * 0.02); lb = at(side * w * 0.12, 0, -h * 0.02);
  } else if (style === 3) {     // plan large qui révèle le bureau
    a = at(side * 1.0, d * 1.45, d * 1.05); b = at(side * 0.7, d * 1.30, d * 0.92); la = at(0, 0, 0); lb = at(0, 0, 0);
  } else if (style === 5) {     // révélation : tout le tableau d'enquête, la caméra recule lentement
    const C = new THREE.Vector3(); let n = 0;
    for (const g of Object.values(items)) { if (g.userData && g.userData.home) { C.add(g.userData.home); n++; } }
    C.multiplyScalar(1 / Math.max(1, n));
    const R = Math.max(cfg.desk[0], cfg.desk[1]) * 0.44;
    a = new THREE.Vector3(C.x + side * 0.6, R * 0.95, C.z + R * 0.55); b = new THREE.Vector3(C.x + side * 0.3, R * 1.25, C.z + R * 0.75);
    la = C.clone(); lb = C.clone();
  } else {                      // orbite lente autour de l'objet (parallaxe avec le décor)
    const r = d * 0.78, a0 = side * 0.42, a1 = side * 0.12;
    a = at(Math.sin(a0) * r, d * 0.66, Math.cos(a0) * r); b = at(Math.sin(a1) * r, d * 0.62, Math.cos(a1) * r);
    la = at(0, 0.02, -h * 0.06); lb = at(0, 0.02, -h * 0.06);
  }
  if (kind === "chiffre" && cfg.subs !== false) {     // fiche remontée dans le cadre : les sous-titres (bas-centre) ne la recouvrent pas
    la.z += h * 0.32; lb.z += h * 0.32;
  }
  return { a, b, la, lb, d };
}

let TRANS = 0.6;      // durée du mouvement de caméra entre deux plans (s) : réglée par la direction artistique
function camAt(t) {
  let i = shots.findIndex((s) => t >= s.s && t < s.e); if (i < 0) i = t < shots[0].s ? 0 : shots.length - 1;
  const s = shots[i], P = poses[i];
  const k = clamp((t - s.s) / Math.max(0.6, s.e - s.s), 0, 1);
  const hold = smooth(k);
  let pos = P.a.clone().lerp(P.b, hold), look = P.la.clone().lerp(P.lb, hold);
  // raccord : on part de la fin du plan précédent et on y arrive en ~0,6 s, avec un léger arc
  const TR = s.fx === "choc" ? 0.12 : TRANS;
  if (i > 0 && poses[i - 1] && t - s.s < TR) {
    const q = smooth((t - s.s) / TR), Pp = poses[i - 1];
    pos = Pp.b.clone().lerp(pos, q); pos.y += Math.sin(q * Math.PI) * 0.35;
    look = Pp.lb.clone().lerp(look, q);
  }
  // CHOC : la caméra se jette sur l'objet (0,22 s) puis se pose ; en horreur, petite secousse qui s'éteint
  if (s.fx === "choc") {
    const kc = (t - s.s);
    if (kc < 0.5) {
      const back = P.a.clone().sub(P.la).multiplyScalar(0.55 * (1 - easeOut(kc / 0.22)));
      pos.add(back);
      if (cfg.decor === "horreur") { const j = Math.exp(-kc * 9) * P.d * 0.02; pos.x += Math.sin(kc * 80) * j; pos.y += Math.cos(kc * 67) * j; }
    }
  }
  // caméra « tenue à la main » : micro-dérive lente, jamais de tremblement (plus nerveuse en horreur)
  const amp = P.d * (cfg.decor === "horreur" ? 0.011 : 0.006);
  pos.x += (Math.sin(t * 0.9) + 0.5 * Math.sin(t * 2.3 + 1)) * amp;
  pos.y += (Math.sin(t * 0.7 + 2) + 0.5 * Math.sin(t * 1.9)) * amp * 0.6;
  pos.z += Math.sin(t * 0.6 + 4) * amp;
  return { i, pos, look, d: P.d };
}

// Flou de mouvement façon caméra de cinéma (obturateur à 180°) : quand la caméra bouge vite, on moyenne
// 3 sous-images prises pendant la moitié de la durée d'une image. Plans fixes : une seule image (pas de surcoût).
let accCv = null;
window.frame = (t) => {
  const dt = 1 / (cfg.fps || 24);
  if (cfg.motionBlur !== false) {
    const a = camAt(t - dt * 0.25), b = camAt(t + dt * 0.25);
    const d = Math.max(0.05, a.pos.distanceTo(a.look));
    const speed = (a.pos.distanceTo(b.pos) + a.look.distanceTo(b.look)) / d;
    if (speed > 0.012) {
      if (!accCv) { accCv = document.createElement("canvas"); accCv.width = canvas.width; accCv.height = canvas.height; }
      const g = accCv.getContext("2d");
      const N = speed > 0.05 ? 4 : 3;
      for (let k = 0; k < N; k++) {
        renderAt(t + (k / (N - 1) - 0.5) * dt * 0.5);
        g.globalAlpha = 1 / (k + 1);
        g.drawImage(canvas, 0, 0);
      }
      g.globalAlpha = 1;
      return accCv.toDataURL("image/jpeg", 0.93);
    }
  }
  renderAt(t);
  return canvas.toDataURL("image/jpeg", 0.93);
};

function renderAt(t) {
  const c = camAt(t);
  const s = shots[c.i];
  // apparition des objets : ils tombent en place quand on en parle pour la 1re fois (l'ombre se resserre à l'atterrissage)
  let moving = !cfg.shadowDone;
  for (const [id, g] of Object.entries(items)) {
    const first = shots.find((x) => x.item === id);
    const t0 = cfg.items[id].t0 != null ? cfg.items[id].t0 : first ? first.s - 0.05 : 1e9;
    if (t < t0) { if (g.visible) moving = true; g.visible = false; continue; }
    if (!g.visible || t - t0 < (g.userData.pins ? 1.7 : 0.6)) moving = true;   // ombres recalculées seulement pendant la chute
    g.visible = true;
    const k = easeOut((t - t0) / 0.42), up = (1 - k) * 0.7;
    g.position.set(g.userData.home.x, g.userData.home.y + up, g.userData.home.z - (1 - k) * 0.25);
    g.rotation.set((1 - k) * 0.25, g.userData.rot + (1 - k) * 0.3, 0);
    if (cfg.decor === "clair") {                       // « pop » : léger rebond à l'atterrissage
      const kp = (t - t0 - 0.3) / 0.35;
      g.scale.setScalar(kp > 0 && kp < 1 ? 1 + Math.sin(kp * Math.PI) * 0.06 : 1);
    }
    const sh = g.userData.shadow;
    if (sh) {
      sh.position.y = 0.0012 - up; sh.position.z = 0.08 + up * 0.35;
      sh.scale.setScalar(1 + up * 0.9); sh.material.opacity = 0.7 * (0.35 + 0.65 * k);
      sh.rotation.x = -Math.PI / 2 - (1 - k) * 0.25;
    }
    if (g.userData.fig) drawFigure(g.userData.fig, s.item === id ? (t - s.s) / Math.max(0.8, s.e - s.s) : 1);
    (g.userData.pins || []).forEach((p, j) => {
      const kp = easeOut((t - t0 - 0.35 - j * 0.45) / 0.3);
      p.visible = kp > 0; p.position.y = 0.01 + (1 - kp) * 0.5;
    });
    if (g.userData.thread) {
      const n = g.userData.thread.geometry.index ? g.userData.thread.geometry.index.count : 0;
      g.userData.thread.geometry.setDrawRange(0, Math.floor(n * easeOut((t - t0 - 0.8) / 0.9)));
    }
  }
  for (const th of cfg.threads || []) {               // le fil se tend après que la pièce a été punaisée
    const first = shots.find((x) => x.item === th.item);
    const t0 = cfg.items[th.item].t0 != null ? cfg.items[th.item].t0 + 0.2 : first ? first.s : 1e9, n = th.tube.geometry.index ? th.tube.geometry.index.count : 0;
    const kd = easeOut((t - t0 - 0.75) / 0.8);
    th.tube.geometry.setDrawRange(0, Math.floor(n * clamp(kd, 0, 1)));
    if (kd > 0 && kd < 1) moving = true;
  }
  // flash du choc + scintillement (horreur) : l'image « saute »
  const kc = s.fx === "choc" ? t - s.s : 9;
  let expo = cfg.exposure;
  if (kc < 0.35) expo *= cfg.decor === "horreur" ? 1 + 1.6 * Math.exp(-kc * 14) : 1 + 0.35 * Math.exp(-kc * 12);
  if (cfg.torch) {
    cfg.torch.position.copy(c.pos).add(new THREE.Vector3(0.35, 0.25, 0.1));
    cfg.torch.target.position.copy(c.look);
    // panne de lampe : rafales de scintillement rares (déterministes), et toujours juste avant un choc
    const nextChoc = shots.find((x) => x.fx === "choc" && x.s > t);
    const near = nextChoc && nextChoc.s - t < 0.9;
    const burst = near || (Math.sin(t * 0.37 + 1.3) > 0.985);
    const fl = burst ? 0.25 + 0.75 * (Math.sin(t * 61) * Math.sin(t * 23.7) > 0 ? 1 : 0.15) : 1 - 0.06 * Math.sin(t * 7.3);
    cfg.torch.intensity = 60 * fl;
  }
  renderer.toneMappingExposure = expo;
  if (cfg.dust) moveDust(cfg.dust, t);
  if (moving) { renderer.shadowMap.needsUpdate = true; cfg.shadowDone = true; }
  camera.position.copy(c.pos); camera.lookAt(c.look);
  const dist = camera.position.distanceTo(c.look);
  const fz = cfg.decor === "horreur" ? [1.05, 2.6] : [1.6, 4.5];
  scene.fog.near = dist * fz[0]; scene.fog.far = dist * fz[1];   // le brouillard suit la caméra (plus dense en horreur)
  bokeh.uniforms.focus.value = dist;
  composer.render();
}
