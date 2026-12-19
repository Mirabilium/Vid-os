// Plateau 3D "bureau d'enquête" : photos d'archives, documents, carte à épingles, accessoires,
// lumière de lampe, caméra en mouvement continu. Passages 2D (chiffres) en plein écran.
// Piloté depuis Python : await init(cfg) puis frame(t) -> JPEG (dataURL), image par image.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { BokehPass } from "three/addons/postprocessing/BokehPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import * as topojson from "topojson-client";

const canvas = document.getElementById("c");
let W = 1080, H = 1920;
let renderer, scene, camera, composer, bokeh, cfg, rnd;
let items = {}, shots = [], poses = [], flat = null;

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
    for (let i = 0; i < 70; i++) {                    // veines
      c.strokeStyle = `rgba(${rnd() < 0.5 ? "20,10,4" : "255,220,180"},${0.03 + rnd() * 0.07})`;
      c.lineWidth = 1 + rnd() * 3; c.beginPath();
      let y = y0 + rnd() * 228; c.moveTo(0, y);
      for (let x = 0; x <= 2048; x += 64) { y += (rnd() - 0.5) * 6; c.lineTo(x, y); }
      c.stroke();
    }
    c.fillStyle = "rgba(0,0,0,0.35)"; c.fillRect(0, y0, 2048, 3);
  }
  noiseFill(c, 2048, 2048, 14);
  const t = canvasTex(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1.6, 1.6);
  return t;
}
function paperCanvas(w, h, tint = "#efe7d4") {
  const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
  const c = cv.getContext("2d");
  c.fillStyle = tint; c.fillRect(0, 0, w, h);
  const g = c.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.2, w / 2, h / 2, Math.max(w, h) * 0.75);
  g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(1, "rgba(120,90,40,0.28)");
  c.fillStyle = g; c.fillRect(0, 0, w, h);
  for (let i = 0; i < 6; i++) {                       // taches légères
    c.fillStyle = `rgba(140,100,50,${0.03 + rnd() * 0.04})`;
    c.beginPath(); c.arc(rnd() * w, rnd() * h, 20 + rnd() * 120, 0, 7); c.fill();
  }
  noiseFill(c, w, h, 18);
  return { cv, c };
}

// ------------------------------------------------------------------ objets du plateau
function sheet(w, h, tex, thick = 0.006) {
  const g = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.92, metalness: 0 });
  const side = new THREE.MeshStandardMaterial({ color: 0xd9d1bf, roughness: 0.95 });
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, thick, h), [side, side, mat, side, side, side]);
  m.castShadow = true; m.receiveShadow = true; g.add(m);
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
    c.filter = it.archive ? "contrast(1.05) sepia(0.15)" : "contrast(1.04) saturate(0.92)";
    c.drawImage(im, b + (px - dw) / 2, b + (py - dh) / 2, dw, dh); c.restore();
  }
  if (it.legende) {
    c.fillStyle = "#3a2f22"; c.font = "44px 'Special Elite'"; c.textAlign = "center";
    c.fillText(String(it.legende).slice(0, 38), cv.width / 2, py + b + 64);
  }
  noiseFill(c, cv.width, cv.height, 10);
  const SW = ar > 1.15 ? maxH / ar : maxW, SH = SW * cv.height / cv.width;
  const g = sheet(SW, SH, canvasTex(cv), 0.008);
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
  const g = sheet(w, h, canvasTex(cv), 0.004);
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
function props() {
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
  [base, arm, head].forEach(m => { m.castShadow = true; m.receiveShadow = true; });
  lamp.add(base, arm, head, bulb);
  lamp.position.set(-4.9, 0, -3.6); lamp.rotation.y = -0.6; g.add(lamp);
  // tasse
  const mug = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.18, 0.42, 32), new THREE.MeshStandardMaterial({ color: 0x7a1f1a, roughness: 0.4 }));
  mug.position.set(5.3, 0.21, -2.9); mug.castShadow = true; g.add(mug);
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.17, 32), new THREE.MeshStandardMaterial({ color: 0x1a0d06, roughness: 0.1 }));
  coffee.rotation.x = -Math.PI / 2; coffee.position.set(mug.position.x, 0.4, mug.position.z); g.add(coffee);
  // stylo
  const pen = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.0, 16), new THREE.MeshStandardMaterial({ color: 0x111111, metalness: 0.6, roughness: 0.3 }));
  pen.rotation.z = Math.PI / 2; pen.rotation.y = 0.5; pen.position.set(4.6, 0.03, 2.6); pen.castShadow = true; g.add(pen);
  // loupe
  const mag = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.03, 16, 48), brass);
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.27, 48), new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.12, roughness: 0.05, metalness: 0.2 }));
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.6, 16), new THREE.MeshStandardMaterial({ color: 0x3b2414, roughness: 0.6 }));
  handle.rotation.z = Math.PI / 2; handle.position.x = 0.58;
  [ring, glass, handle].forEach(m => { m.castShadow = true; }); mag.add(ring, glass, handle);
  mag.rotation.x = -Math.PI / 2; mag.position.set(-5.2, 0.04, 2.4); g.add(mag);
  // pile de dossiers
  for (let i = 0; i < 5; i++) {
    const f = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.03, 2.0), new THREE.MeshStandardMaterial({ color: i % 2 ? 0xc9a96e : 0xb8955a, roughness: 0.9 }));
    f.position.set(6.4, 0.02 + i * 0.032, 0.2 + (rnd() - 0.5) * 0.1); f.rotation.y = (rnd() - 0.5) * 0.15;
    f.castShadow = true; f.receiveShadow = true; g.add(f);
  }
  return g;
}

// ------------------------------------------------------------------ passages 2D (chiffres, dates)
function makeFlat(it) {
  const cv = document.createElement("canvas"); cv.width = W; cv.height = H;
  const tex = canvasTex(cv);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
  const sc = new THREE.Scene(); sc.add(m);
  const target = parseFloat(String(it.valeur).replace(/\s/g, "").replace(",", ".").match(/-?\d+(\.\d+)?/)?.[0] ?? "NaN");
  const suffix = String(it.valeur).replace(/^[\s\d.,-]+/, "");
  return { sc, cv, tex, it, target, suffix, cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) };
}
function drawFlat(f, k, t) {
  const c = f.cv.getContext("2d");
  const g = c.createLinearGradient(0, 0, W, H);
  g.addColorStop(0, "#14110d"); g.addColorStop(1, "#060505"); c.fillStyle = g; c.fillRect(0, 0, W, H);
  c.strokeStyle = "rgba(255,255,255,0.035)"; c.lineWidth = 2;                // trame discrète qui glisse
  const off = (t * 40) % 120;
  for (let x = -H; x < W + H; x += 120) { c.beginPath(); c.moveTo(x + off, 0); c.lineTo(x + off - H * 0.5, H); c.stroke(); }
  const a = easeOut(k / 0.35);
  let txt = String(f.it.valeur);
  if (!isNaN(f.target)) {
    const v = f.target * easeOut(k / 0.5);
    const dec = Number.isInteger(f.target) ? 0 : 1;
    txt = v.toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + (f.suffix ? " " + f.suffix.trim() : "");
  }
  c.save(); c.globalAlpha = a; c.textAlign = "center"; c.fillStyle = "#f4efe6";
  let size = 330; c.font = `${size}px Anton`;
  while (c.measureText(txt).width > W * 0.86 && size > 90) { size -= 10; c.font = `${size}px Anton`; }
  c.translate(W / 2, H * 0.43 + (1 - a) * 60); c.fillText(txt, 0, 0); c.restore();
  const lw = W * 0.5 * easeOut((k - 0.15) / 0.4);                             // trait ambre qui se dessine
  c.fillStyle = "#ffc830"; c.fillRect(W / 2 - lw / 2, H * 0.43 + 50, lw, 10);
  c.save(); c.globalAlpha = easeOut((k - 0.25) / 0.4); c.fillStyle = "#d9d2c5"; c.textAlign = "center";
  c.font = "64px 'Special Elite'"; wrapText(c, f.it.legende || "", W / 2, H * 0.43 + 160, W * 0.8, 78, 3); c.restore();
  f.tex.needsUpdate = true;
}

// ------------------------------------------------------------------ mise en place
function layout(list) {
  // Disposition en serpentin : chaque nouvel objet est voisin du précédent -> trajets caméra courts.
  const cols = 3, dx = 3.1, dz = 2.6;
  return list.map((id, i) => {
    const r = Math.floor(i / cols), cIdx = r % 2 ? cols - 1 - (i % cols) : i % cols;
    return [(cIdx - (cols - 1) / 2) * dx + (rnd() - 0.5) * 0.5, (r - 1) * dz + (rnd() - 0.5) * 0.4, (rnd() - 0.5) * 0.35];
  });
}

window.init = async (c) => {
  cfg = c; W = c.W; H = c.H; rnd = mulberry(c.seed || 7);
  cfg.palette = Object.assign({ bois: "#4a2f1c", fond: 0x1a120c }, c.palette || {});
  await document.fonts.load("100px Anton"); await document.fonts.load("40px 'Special Elite'");
  canvas.width = W; canvas.height = H;
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  scene = new THREE.Scene();
  scene.background = new THREE.Color(cfg.palette.fond); scene.fog = new THREE.Fog(cfg.palette.fond, 10, 26);
  camera = new THREE.PerspectiveCamera(32, W / H, 0.05, 60);

  // plateau
  const order = []; for (const s of c.shots) if (s.item && !order.includes(s.item) && c.items[s.item]?.type !== "chiffre") order.push(s.item);
  const pos = layout(order);
  const rows = Math.ceil(order.length / 3);
  cfg.desk = [3 * 3.1 + 7, rows * 2.6 + 9];            // marges larges : jamais de vide noir dans le cadre
  const desk = new THREE.Mesh(new THREE.BoxGeometry(cfg.desk[0], 0.3, cfg.desk[1]), new THREE.MeshStandardMaterial({ map: woodTexture(), roughness: 0.55, metalness: 0.05 }));
  desk.position.y = -0.15; desk.receiveShadow = true; scene.add(desk);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({ color: 0x0a0807, roughness: 1 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -3; scene.add(floor);
  scene.add(props());

  // lumières : lampe chaude (ombres douces) + contre-jour froid + ambiance
  const key = new THREE.SpotLight(0xffd7a0, 140, 0, 0.75, 0.65, 1.6);
  key.position.set(-4.2, 5.2, -3.2); key.target.position.set(0.5, 0, 0.8);
  key.castShadow = true; key.shadow.mapSize.set(1536, 1536); key.shadow.radius = 6; key.shadow.bias = -0.0004;
  scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(0x8fb4ff, 0.6); rim.position.set(6, 5, 8); scene.add(rim);
  const fill = new THREE.PointLight(0xffc890, 18, 18, 1.4); fill.position.set(2.5, 3.2, 1.5); scene.add(fill);  // débouche le bureau
  scene.add(new THREE.HemisphereLight(0x9aa6b8, 0x2a1a0c, 0.55));

  // objets
  for (let i = 0; i < order.length; i++) {
    const it = c.items[order[i]];
    let g = it.type === "photo" ? await makePhoto(it) : it.type === "carte" ? await makeMap(it) : makeDocument(it);
    const [x, z, ry] = pos[i];
    g.position.set(x, 0.01 + i * 0.002, z); g.rotation.y = ry; g.visible = false;
    g.userData.home = g.position.clone(); g.userData.rot = ry;
    scene.add(g); items[order[i]] = g;
  }
  // passages 2D
  for (const [id, it] of Object.entries(c.items)) if (it.type === "chiffre") items[id] = makeFlat(it);

  composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  bokeh = new BokehPass(scene, camera, { focus: 4, aperture: 0.0016, maxblur: 0.006 });
  composer.addPass(bokeh); composer.addPass(new OutputPass());

  shots = c.shots;
  poses = shots.map((s, i) => shotPoses(s, i));
  window.ready = true;
  return true;
};

// ------------------------------------------------------------------ caméra
function shotPoses(s, i) {
  const g = items[s.item];
  if (!g || !g.isObject3D) return null;
  const p = g.userData.home, [w, h] = g.userData.size;
  const fovH = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect);
  const d = (w / 0.86) / (2 * Math.tan(fovH / 2));
  const seen = shots.slice(0, i).filter((x) => x.item === s.item).length;
  const kind = cfg.items[s.item].type;
  const seq = kind === "carte" ? [0, 3, 2] : kind === "document" ? [0, 2, 1] : [0, 1, 2];
  const style = seq[(seen + (s.variant || 0) + (kind === "photo" ? i : 0)) % seq.length];
  const side = (i % 2 ? 1 : -1);
  const at = (dx, dy, dz) => new THREE.Vector3(p.x + dx, p.y + dy, p.z + dz);
  let a, b, la, lb;
  if (style === 0) {            // plongée qui descend lentement
    a = at(0, d * 1.02, d * 0.22); b = at(0, d * 0.90, d * 0.18); la = at(0, 0, 0); lb = at(0, 0, 0);
  } else if (style === 1) {     // 3/4 rasant, travelling latéral
    a = at(side * d * 0.42, d * 0.82, d * 0.62); b = at(side * d * 0.18, d * 0.80, d * 0.64); la = at(0, 0, -h * 0.08); lb = at(0, 0, -h * 0.08);
  } else if (style === 2) {     // détail : très près, glisse sur l'objet
    a = at(-side * w * 0.12, d * 0.66, d * 0.16 + h * 0.10); b = at(side * w * 0.12, d * 0.62, d * 0.14 + h * 0.06);
    la = at(-side * w * 0.12, 0, h * 0.02); lb = at(side * w * 0.12, 0, -h * 0.02);
  } else {                      // plan large qui révèle le bureau
    a = at(side * 1.2, d * 2.3, d * 0.95); b = at(side * 0.9, d * 2.05, d * 0.80); la = at(0, 0, 0); lb = at(0, 0, 0);
  }
  return { a, b, la, lb, d };
}

const TRANS = 0.55;   // durée du mouvement de caméra entre deux plans (s)
function camAt(t) {
  let i = shots.findIndex((s) => t >= s.s && t < s.e); if (i < 0) i = t < shots[0].s ? 0 : shots.length - 1;
  const s = shots[i], P = poses[i];
  if (!P) return { i, flat: true };
  const k = clamp((t - s.s) / Math.max(0.6, s.e - s.s), 0, 1);
  const hold = smooth(k);
  let pos = P.a.clone().lerp(P.b, hold), look = P.la.clone().lerp(P.lb, hold);
  // raccord : on part de la fin du plan précédent (si 3D) et on y arrive en ~0,55 s, avec un léger arc
  let prev = i - 1; while (prev >= 0 && !poses[prev]) prev--;
  if (prev >= 0 && prev === i - 1 && t - s.s < TRANS) {
    const q = smooth((t - s.s) / TRANS), Pp = poses[prev];
    pos = Pp.b.clone().lerp(pos, q); pos.y += Math.sin(q * Math.PI) * 0.35;
    look = Pp.lb.clone().lerp(look, q);
  }
  return { i, pos, look, d: P.d };
}

window.frame = (t) => {
  const c = camAt(t);
  const s = shots[c.i];
  if (c.flat) {
    const f = items[s.item];
    drawFlat(f, (t - s.s) / Math.max(0.8, s.e - s.s), t);
    renderer.render(f.sc, f.cam);
    return canvas.toDataURL("image/jpeg", 0.93);
  }
  // apparition des objets : ils tombent en place quand on en parle pour la 1re fois
  for (const [id, g] of Object.entries(items)) {
    if (!g.isObject3D) continue;
    const first = shots.find((x) => x.item === id);
    const t0 = first ? first.s - 0.05 : 1e9;
    if (t < t0) { g.visible = false; continue; }
    g.visible = true;
    const k = easeOut((t - t0) / 0.42);
    g.position.set(g.userData.home.x, g.userData.home.y + (1 - k) * 0.7, g.userData.home.z - (1 - k) * 0.25);
    g.rotation.set((1 - k) * 0.25, g.userData.rot + (1 - k) * 0.3, 0);
    (g.userData.pins || []).forEach((p, j) => {
      const kp = easeOut((t - t0 - 0.35 - j * 0.45) / 0.3);
      p.visible = kp > 0; p.position.y = 0.01 + (1 - kp) * 0.5;
    });
    if (g.userData.thread) {
      const n = g.userData.thread.geometry.index ? g.userData.thread.geometry.index.count : 0;
      g.userData.thread.geometry.setDrawRange(0, Math.floor(n * easeOut((t - t0 - 0.8) / 0.9)));
    }
  }
  camera.position.copy(c.pos); camera.lookAt(c.look);
  bokeh.uniforms.focus.value = camera.position.distanceTo(c.look);
  composer.render();
  return canvas.toDataURL("image/jpeg", 0.93);
};
