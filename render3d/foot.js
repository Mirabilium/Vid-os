// Format FOOT : vidéos de foot animées en 2D, image par image (même interface que chat.js : init(cfg) puis frame(t)).
// Trois looks :
//   tableau : terrain vu du dessus, sombre, pions de dame lumineux, flèches de passes/courses, zones (TACTIQUE, MOMENT)
//   neon    : stade de nuit en couleurs, joueurs habillés, gros texte cinétique (MOTIVATION, REMISE). style_neon "ancien" = silhouettes sur fond noir
//   pixel   : pixel art propre (scènes de quartier, stade, vestiaire…), gros plans de visages (FICTION, DELIRE)
// cfg = { W, H, fps, seed, look, accroche:{petit, grand}, sigle, words:[{w,s,e}], plans:[{s, e, type, ...}] }
"use strict";
const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
let W = 1080, H = 1920, cfg, plans = [], words = [], chunks = [], snap = null, snapFrom = -1, lastIdx = -1;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const ease = (x) => { x = clamp(x, 0, 1); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const easeOut = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
const back = (x) => { x = clamp(x, 0, 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function rr(c, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
  c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath();
}
// texte avec *mots accentués* -> segments
function segs(text) {
  const out = []; let acc = false;
  for (const part of String(text || "").split("*")) { if (part) out.push({ t: part, a: acc }); acc = !acc; }
  return out;
}
function wrapWords(c, text, maxW) {
  const lines = []; let line = "";
  for (const w of String(text).split(/\s+/)) {
    if (!w) continue;
    const t = line ? line + " " + w : w;
    if (c.measureText(t.replace(/\*/g, "")).width > maxW && line) { lines.push(line); line = w; } else line = t;
  }
  if (line) lines.push(line);
  return lines;
}

// ================================================================== sous-titres (mot par mot)
const WEAK = new Set("a an the of to in on at for and or but with by from as is are was be his her their my your our its that this".split(" "));
function makeChunks(ws) {
  const out = []; let cur = [];
  const starts = plans.map((p) => p.s).filter((s) => s > 0);
  let si = 0;
  const len = (a) => a.reduce((n, w) => n + w.w.length + 1, 0);
  for (let i = 0; i < ws.length; i++) {
    const w = ws[i];
    while (si < starts.length && starts[si] <= (cur[0] || w).s + 0.01) si++;
    if (cur.length && si < starts.length && w.s >= starts[si] - 0.05) { out.push(cur); cur = []; si++; }
    if (cur.length && (len(cur) + w.w.length > 18 || cur.length >= 4)) {
      if (WEAK.has(cur[cur.length - 1].w.toLowerCase().replace(/[^a-z]/g, "")) && cur.length > 1) { const k = cur.pop(); out.push(cur); cur = [k]; }
      else { out.push(cur); cur = []; }
    }
    cur.push(w);
    if (/[.!?…]$/.test(w.w) || (/[,:;]$/.test(w.w) && len(cur) > 6)) { out.push(cur); cur = []; }
  }
  if (cur.length) out.push(cur);
  return out;
}
function drawCaptions(t, p) {
  if (cfg.sous_titres === false || (p && p.type === "texte")) return;
  const ch = chunks.find((c, i) => t >= c[0].s - 0.02 && t < Math.min(c[c.length - 1].e + 0.35, (chunks[i + 1] || [{ s: 1e9 }])[0].s));
  if (!ch) return;
  const look = cfg.look;
  const cur = ch.findIndex((w, i) => t >= w.s && t < ((ch[i + 1] || {}).s ?? 1e9));
  const size = look === "neon" ? 104 : look === "pixel" && W > H ? 60 : 74;
  const font = look === "neon" ? `${size}px "Archivo Black"` : `800 ${size}px InterX`;
  ctx.save();
  ctx.font = font; ctx.textBaseline = "middle";
  // découpe en 2 lignes max
  const txts = ch.map((w) => look === "neon" ? w.w.toUpperCase() : w.w);
  const sp = ctx.measureText(" ").width, maxW = W * 0.82;
  const lines = [[]]; let lw = 0;
  txts.forEach((s, i) => { const ww = ctx.measureText(s).width; if (lw + ww > maxW && lines[lines.length - 1].length) { lines.push([]); lw = 0; } lines[lines.length - 1].push(i); lw += ww + sp; });
  const lh = size * 1.18;
  // zone sûre : tout ce qui compte reste entre 18 % et 80 % de la hauteur (aperçu 4:5 / 3:4 d'Instagram, interface TikTok)
  const y0 = look === "neon" ? H * 0.225 : (look === "pixel" ? H * (W > H ? 0.915 : 0.27) : H * 0.655);
  const age = t - ch[0].s, pop = look === "neon" ? back(age / 0.22) : 0.9 + 0.1 * back(age / 0.12);
  lines.forEach((ln, li) => {
    const widths = ln.map((i) => ctx.measureText(txts[i]).width);
    const tot = widths.reduce((a, b) => a + b, 0) + sp * (ln.length - 1);
    let x = W / 2 - tot / 2;
    const y = y0 + (li - (lines.length - 1) / 2) * lh;
    ctx.save(); ctx.translate(W / 2, y); ctx.scale(pop, pop); ctx.translate(-W / 2, -y);
    if (look === "pixel") {                       // boîte sombre derrière la ligne (style livre animé)
      ctx.fillStyle = "rgba(14,16,22,0.86)"; rr(ctx, x - 22, y - lh / 2 + 4, tot + 44, lh - 8, 14); ctx.fill();
    }
    ln.forEach((i, k) => {
      const active = i === cur, said = i <= cur || cur < 0;
      const s = txts[i];
      if (look === "tableau" && active) {
        ctx.fillStyle = ACC; rr(ctx, x - 10, y - size * 0.6, widths[k] + 20, size * 1.18, 8); ctx.fill();
        ctx.fillStyle = "#06231a"; ctx.fillText(s, x, y);
      } else if (look === "neon") {
        ctx.shadowColor = active ? "rgba(255,40,70,0.9)" : "rgba(255,255,255,0.35)"; ctx.shadowBlur = active ? 30 : 14;
        if (cfg.style_neon !== "ancien") { ctx.shadowBlur = 0; ctx.lineJoin = "round"; ctx.lineWidth = 26; ctx.strokeStyle = "#0a1022"; ctx.strokeText(s, x, y); ctx.fillStyle = active ? "#ffd23f" : "#ffffff"; }
        else ctx.fillStyle = active ? "#ff2e4d" : (said ? "#ffffff" : "rgba(255,255,255,0.35)");
        ctx.fillText(s, x, y); ctx.shadowBlur = 0;
      } else {
        if (look === "tableau") { ctx.lineWidth = 12; ctx.strokeStyle = "rgba(4,14,16,0.85)"; ctx.lineJoin = "round"; ctx.strokeText(s, x, y); }
        ctx.fillStyle = active && look === "pixel" ? "#3fe0c5" : "#ffffff";
        ctx.fillText(s, x, y);
      }
      x += widths[k] + sp;
    });
    ctx.restore();
  });
  ctx.restore();
}

// ================================================================== LOOK TABLEAU (terrain vu du dessus, pions)
let ACC = "#3ef0a0", ACR = "62,240,160", BASKET = false;   // couleur d'accent (vert foot, orange basket)
let PL = 105, PW = 68, MID = [34, 52.5];                          // terrain vertical : x = largeur (0-68), y = longueur (0 = but adverse)
const TEAM = { A: ["#3ef0a0", "#0b3b2c"], B: ["#9a7bff", "#2a1d5c"], N: ["#e8eef0", "#3a4448"] };
let pitchLayer = null;
function cam(c) { return { x: c?.x ?? MID[0], y: c?.y ?? MID[1], z: c?.zoom ?? 1, r: c?.rot ?? 0 }; }
function prepTableau() {
  const state = {}, ball = { p: BASKET ? [25, 32] : [34, 60] };
  let camPrev = cam(null), camFirst = true;
  for (const p of plans) {
    if (p.type !== "terrain") continue;
    p._start = {}; p._end = {};
    for (const [k, v] of Object.entries(state)) p._start[k] = { ...v };
    if (p.reset) for (const k of Object.keys(p._start)) delete p._start[k];
    for (const pc of p.pions || []) p._start[pc.id] = { x: pc.x, y: pc.y, eq: pc.equipe || (p._start[pc.id] || {}).eq || "A", n: pc.n ?? (p._start[pc.id] || {}).n ?? "", nom: pc.nom || (p._start[pc.id] || {}).nom || "" };
    for (const id of p.retirer || []) delete p._start[id];
    for (const [k, v] of Object.entries(p._start)) p._end[k] = { ...v };
    for (const m of p.mouvements || []) if (p._end[m.id] && m.a) { p._end[m.id].x = m.a[0]; p._end[m.id].y = m.a[1]; }
    for (const k of Object.keys(state)) delete state[k];
    Object.assign(state, JSON.parse(JSON.stringify(p._end)));
    if (camFirst) {
      const f0 = (p.fleches || []).find((f) => (f.style || "passe") === "passe"), src = f0 ? f0.de : p.ballon;
      const q = typeof src === "string" ? p._start[src] : null;
      if (q) ball.p = [q.x + 1.2, q.y - 1.2]; else if (Array.isArray(src)) ball.p = [...src];
      camFirst = false;
    }
    p._b0 = [...ball.p];
    let b1 = p.ballon ?? null;
    if (typeof b1 === "string") b1 = p._end[b1] ? [p._end[b1].x + 1.2, p._end[b1].y - 1.2] : null;
    p._b1 = b1 || [...ball.p];
    if (typeof p.ballon === "string" && !p._start[p.ballon]) p._b1 = [...ball.p];
    ball.p = [...p._b1];
    let c = p.camera;
    if (!c && p.focus && p._end[p.focus]) c = { x: lerp(MID[0], p._end[p.focus].x, 0.6), y: p._end[p.focus].y + 4, zoom: 1.3 };
    p._c0 = camPrev; p._c1 = cam(c); camPrev = p._c1;
  }
}
function pitchToScreen(cm, x, y) {
  const s = (W * 0.84 / PW) * cm.z;   // terrain centré à 47 % : visible en 9:16 comme en aperçu 4:5
  const dx = (x - cm.x) * s, dy = (y - cm.y) * s, cr = Math.cos(cm.r), sr = Math.sin(cm.r);
  return [W / 2 + dx * cr - dy * sr, H * 0.47 + dx * sr + dy * cr, s];
}
function drawPitchBg(t) {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  const f = BASKET ? ["#150d0a", "#2a1810", "#100a08"] : ["#081418", "#0c2327", "#071114"];
  g.addColorStop(0, f[0]); g.addColorStop(0.5, f[1]); g.addColorStop(1, f[2]);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
}
function drawCourt(cm) {                             // demi-terrain NBA (pieds) : ligne de fond en haut
  ctx.save();
  const [ox, oy, s] = pitchToScreen(cm, 0, 0);
  ctx.translate(ox, oy); ctx.rotate(cm.r); ctx.scale(s, s);
  for (let i = -2; i < 27; i++) { ctx.fillStyle = i % 2 ? "rgba(255,170,90,0.055)" : "rgba(0,0,0,0.05)"; ctx.fillRect(i * 2, -4, 2, 55); }
  ctx.fillStyle = "rgba(255,140,60,0.10)"; ctx.fillRect(17, 0, 16, 19);
  ctx.strokeStyle = "rgba(255,205,150,0.55)"; ctx.lineWidth = 0.24; ctx.shadowColor = "rgba(255,150,70,0.5)"; ctx.shadowBlur = 10;
  ctx.strokeRect(0, 0, 50, 47); ctx.strokeRect(17, 0, 16, 19); ctx.strokeRect(19, 0, 12, 19);
  ctx.beginPath(); ctx.arc(25, 19, 6, 0, Math.PI); ctx.stroke();
  ctx.save(); ctx.setLineDash([1, 1]); ctx.beginPath(); ctx.arc(25, 19, 6, Math.PI, 2 * Math.PI); ctx.stroke(); ctx.restore();
  const a = Math.acos(22 / 23.75);                    // ligne à 3 points : droite dans les corners puis arc de 23,75 pieds
  ctx.beginPath(); ctx.moveTo(47, 0); ctx.lineTo(47, 5.25 + 23.75 * Math.sin(a)); ctx.arc(25, 5.25, 23.75, a, Math.PI - a); ctx.lineTo(3, 0); ctx.stroke();
  ctx.beginPath(); ctx.arc(25, 5.25, 4, 0, Math.PI); ctx.stroke();
  ctx.beginPath(); ctx.arc(25, 47, 6, Math.PI, 2 * Math.PI); ctx.stroke();
  ctx.lineWidth = 0.4; ctx.strokeStyle = "#ffffff"; ctx.beginPath(); ctx.moveTo(22, 4); ctx.lineTo(28, 4); ctx.stroke();
  ctx.strokeStyle = "#ff5a2a"; ctx.beginPath(); ctx.arc(25, 5.25, 0.9, 0, 7); ctx.stroke();
  ctx.restore();
}
function drawPitch(cm) {
  if (BASKET) return drawCourt(cm);
  ctx.save();
  const [ox, oy, s] = pitchToScreen(cm, 0, 0);
  ctx.translate(ox, oy); ctx.rotate(cm.r); ctx.scale(s, s);
  for (let i = 0; i < 14; i++) { ctx.fillStyle = i % 2 ? "rgba(90,200,170,0.045)" : "rgba(0,0,0,0.05)"; ctx.fillRect(-6, i * PL / 14, PW + 12, PL / 14); }
  ctx.strokeStyle = "rgba(130,255,210,0.42)"; ctx.lineWidth = 0.32; ctx.shadowColor = "rgba(80,255,190,0.5)"; ctx.shadowBlur = 10;
  ctx.strokeRect(0, 0, PW, PL);
  ctx.beginPath(); ctx.moveTo(0, PL / 2); ctx.lineTo(PW, PL / 2); ctx.stroke();
  ctx.beginPath(); ctx.arc(PW / 2, PL / 2, 9.15, 0, 7); ctx.stroke();
  for (const top of [true, false]) {
    const y0 = top ? 0 : PL, d = top ? 1 : -1;
    ctx.strokeRect(PW / 2 - 20.16, top ? 0 : PL - 16.5, 40.32, 16.5);
    ctx.strokeRect(PW / 2 - 9.16, top ? 0 : PL - 5.5, 18.32, 5.5);
    ctx.beginPath(); ctx.arc(PW / 2, y0 + d * 11, 9.15, top ? 0.93 : Math.PI + 0.93, top ? Math.PI - 0.93 : 2 * Math.PI - 0.93); ctx.stroke();
    ctx.fillStyle = "rgba(130,255,210,0.5)"; ctx.fillRect(PW / 2 - 3.66, top ? -1.4 : PL, 7.32, 1.4);
  }
  ctx.restore();
}
function piece(x, y, s, eq, n, focus, alpha, nom) {
  const r = BASKET ? Math.max(30, s * 1.6) : Math.max(27, s * 1.85), [c1, c2] = TEAM[eq] || TEAM.A;
  ctx.save(); ctx.globalAlpha = alpha;
  ctx.fillStyle = "rgba(0,0,0,0.45)"; ctx.beginPath(); ctx.ellipse(x + r * 0.12, y + r * 0.22, r * 1.02, r * 0.98, 0, 0, 7); ctx.fill();
  ctx.shadowColor = c1; ctx.shadowBlur = focus ? 46 : 18;
  // pion de dame : disque épais, bord en relief, cannelures, numéro
  ctx.fillStyle = c2; ctx.beginPath(); ctx.arc(x, y + r * 0.16, r, 0, 7); ctx.fill();
  const g = ctx.createRadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r);
  g.addColorStop(0, "#ffffff"); g.addColorStop(0.25, c1); g.addColorStop(1, c2);
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill(); ctx.shadowBlur = 0;
  ctx.strokeStyle = "rgba(255,255,255,0.55)"; ctx.lineWidth = r * 0.07; ctx.beginPath(); ctx.arc(x, y, r * 0.7, 0, 7); ctx.stroke();
  ctx.strokeStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.arc(x, y, r * 0.82, 0, 7); ctx.stroke();
  if (n !== "" && n != null) {
    ctx.fillStyle = "#04201a"; ctx.font = `800 ${Math.round(r * 0.95)}px InterX`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(String(n), x, y + r * 0.04);
  }
  if (nom) {                                          // nom du joueur sous le pion
    ctx.font = `800 ${Math.round(Math.max(22, r * 0.72))}px InterX`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.lineWidth = 7; ctx.lineJoin = "round"; ctx.strokeStyle = "rgba(4,10,12,0.9)"; ctx.strokeText(nom, x, y + r * 1.62);
    ctx.fillStyle = "#ffffff"; ctx.fillText(nom, x, y + r * 1.62);
  }
  if (focus) {
    ctx.strokeStyle = c1; ctx.lineWidth = r * 0.12; ctx.shadowColor = c1; ctx.shadowBlur = 24;
    ctx.beginPath(); ctx.arc(x, y, r * (1.45 + 0.08 * Math.sin(focus * 6)), 0, 7); ctx.stroke();
  }
  ctx.restore();
}
function arrow(pts, k, style, s) {
  if (k <= 0) return;
  const col = { passe: "#e9fff7", course: ACC, dribble: "#ffffff", ecran: "#ffd84a", tir: "#ffd84a", danger: "#ff3b5c", adverse: "#9a7bff" }[style] || "#e9fff7";
  ctx.save(); ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = s * (style === "tir" ? 0.55 : 0.34); ctx.lineCap = "round";
  ctx.shadowColor = col; ctx.shadowBlur = 16;
  if (style === "dribble") ctx.setLineDash([s * 0.35, s * 0.7]);
  if (style === "course" || style === "adverse" || style === "danger") ctx.setLineDash([s * 1.1, s * 0.8]);
  // courbe de Bézier (légère pour une course, droite pour une passe)
  const [a, b] = pts, mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
  const bend = style === "passe" || style === "tir" ? 0 : 0.18;
  const cx = mx - (b[1] - a[1]) * bend, cy = my + (b[0] - a[0]) * bend;
  const P = (u) => [(1 - u) * (1 - u) * a[0] + 2 * (1 - u) * u * cx + u * u * b[0], (1 - u) * (1 - u) * a[1] + 2 * (1 - u) * u * cy + u * u * b[1]];
  ctx.beginPath(); ctx.moveTo(a[0], a[1]);
  for (let u = 0.04; u <= k + 1e-6; u += 0.04) { const p = P(u); ctx.lineTo(p[0], p[1]); }
  ctx.stroke(); ctx.setLineDash([]);
  if (k > 0.96 && style === "ecran") {                // écran : barre perpendiculaire au bout
    const p1 = P(1), p0 = P(0.94), g = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + Math.PI / 2, h = s * 1.8;
    ctx.beginPath(); ctx.moveTo(p1[0] - h * Math.cos(g), p1[1] - h * Math.sin(g)); ctx.lineTo(p1[0] + h * Math.cos(g), p1[1] + h * Math.sin(g)); ctx.stroke();
  } else if (k > 0.96) {
    const p1 = P(1), p0 = P(0.94), ang = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]), h = s * 1.5;
    ctx.beginPath(); ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p1[0] - h * Math.cos(ang - 0.45), p1[1] - h * Math.sin(ang - 0.45));
    ctx.lineTo(p1[0] - h * Math.cos(ang + 0.45), p1[1] - h * Math.sin(ang + 0.45)); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
}
function spaced(text, x, y, size, color, glow, align = "center", track = 0.18) {
  ctx.save(); ctx.font = `${size}px "Archivo Black"`; ctx.textBaseline = "middle"; ctx.fillStyle = color;
  ctx.shadowColor = glow || color; ctx.shadowBlur = glow ? 24 : 0;
  const chars = [...String(text)], tr = size * track;
  const tw = chars.reduce((n, c) => n + ctx.measureText(c).width + tr, -tr);
  let cx = align === "center" ? x - tw / 2 : x;
  for (const c of chars) { ctx.fillText(c, cx, y); cx += ctx.measureText(c).width + tr; }
  ctx.restore(); return tw;
}
function typeText(text, u) { const n = Math.floor(clamp(u, 0, 1) * text.length); return text.slice(0, n); }
function drawTerrain(p, u, d, t) {
  drawPitchBg(t);
  const kc = ease(clamp(u / Math.min(0.9, d * 0.5), 0, 1));
  const c0 = p._c0, c1 = p._c1, drift = 1 + 0.025 * clamp(u / d, 0, 1);
  const cm = { x: lerp(c0.x, c1.x, kc), y: lerp(c0.y, c1.y, kc), z: lerp(c0.z, c1.z, kc) * drift, r: lerp(c0.r, c1.r, kc) };
  drawPitch(cm);
  const s = pitchToScreen(cm, 0, 0)[2];
  const m0 = Math.min(0.35, d * 0.15), m1 = Math.max(m0 + 0.4, d * 0.78);
  const km = ease((u - m0) / (m1 - m0));
  const pos = (id, k) => { const a = p._start[id], b = p._end[id]; if (!a || !b) return null; return [lerp(a.x, b.x, k), lerp(a.y, b.y, k)]; };
  const resolve = (v, end) => typeof v === "string" ? (pos(v, end ? 1 : 0)) : v;
  // zones
  for (const z of p.zones || []) {
    const kz = easeOut((u - 0.15) / 0.5); if (kz <= 0) continue;
    const [x0, y0] = pitchToScreen(cm, z.x, z.y), [x1, y1] = pitchToScreen(cm, z.x + z.w, z.y + z.h);
    const col = z.couleur === "rouge" ? "255,59,92" : ACR;
    ctx.save(); ctx.globalAlpha = kz; ctx.fillStyle = `rgba(${col},0.14)`; ctx.strokeStyle = `rgba(${col},0.95)`; ctx.lineWidth = 4;
    ctx.shadowColor = `rgb(${col})`; ctx.shadowBlur = 20;
    rr(ctx, Math.min(x0, x1), Math.min(y0, y1), Math.abs(x1 - x0), Math.abs(y1 - y0), 10); ctx.fill(); ctx.stroke();
    if (z.label) {
      ctx.font = `30px "Archivo Black"`; const tw = ctx.measureText(z.label.toUpperCase()).width + 30;
      ctx.fillStyle = `rgb(${col})`; rr(ctx, Math.min(x0, x1) + 10, Math.min(y0, y1) + 10, tw, 46, 6); ctx.fill();
      ctx.shadowBlur = 0; spaced(z.label.toUpperCase(), Math.min(x0, x1) + 25, Math.min(y0, y1) + 34, 24, z.couleur === "rouge" ? "#2b0710" : "#04201a", null, "left", 0.12);
    }
    ctx.restore();
  }
  // flèches
  for (const [i, f] of (p.fleches || []).entries()) {
    const a = resolve(f.de, false), b = resolve(f.a, true); if (!a || !b) continue;
    const t0 = 0.12 + (f.delai ?? i * 0.12) * d * 0.5;
    const k = easeOut((u - t0) / Math.max(0.5, d * 0.4));
    const sa = pitchToScreen(cm, a[0], a[1]), sb = pitchToScreen(cm, b[0], b[1]);
    arrow([[sa[0], sa[1]], [sb[0], sb[1]]], k, f.style || "passe", s);
  }
  // pions (les adversaires d'abord)
  const ids = Object.keys(p._end).sort((a, b) => (p._end[a].eq === "A") - (p._end[b].eq === "A"));
  for (const id of ids) {
    const q = pos(id, km); const [x, y] = pitchToScreen(cm, q[0], q[1]);
    const fresh = !Object.keys(p._start).includes(id);
    piece(x, y, s, p._end[id].eq, p._end[id].n, id === p.focus ? t + 1 : 0, p.focus && id !== p.focus && p.attenuer ? 0.45 : 1, p._end[id].nom);
  }
  // ballon
  if (p.ballon !== false) {
    const kb = ease((u - m0) / (m1 - m0));
    const bx = lerp(p._b0[0], p._b1[0], kb), by = lerp(p._b0[1], p._b1[1], kb), lift = Math.sin(Math.PI * kb) * (Math.hypot(p._b1[0] - p._b0[0], p._b1[1] - p._b0[1]) > 15 ? 2.2 : 0.4);
    const [x, y] = pitchToScreen(cm, bx, by);
    ctx.fillStyle = "rgba(0,0,0,0.5)"; ctx.beginPath(); ctx.ellipse(x + 4, y + 6, s * 0.75, s * 0.6, 0, 0, 7); ctx.fill();
    ctx.save(); ctx.shadowColor = "#fff"; ctx.shadowBlur = 18; ctx.fillStyle = BASKET ? "#ff8a2b" : "#ffffff";
    ctx.beginPath(); ctx.arc(x, y - lift * s, s * 0.72 * (1 + lift * 0.08), 0, 7); ctx.fill(); ctx.restore();
  }
  // étiquettes sur le terrain
  for (const e of p.etiquettes || []) {
    const ke = easeOut((u - 0.3) / 0.4); if (ke <= 0) continue;
    const q = resolve(e.sur || [e.x, e.y], true) || MID; const [x, y] = pitchToScreen(cm, q[0], q[1]);
    ctx.save(); ctx.globalAlpha = ke; spaced(typeText(e.texte.toUpperCase(), ke * 1.3), x, y - s * 3.2, 26, "#bfffe6", `rgba(${ACR},0.8)`, "center", 0.14); ctx.restore();
  }
  const accrocheVisible = cfg.accroche && t < (cfg.accroche.duree || 2.2);      // jamais deux titres superposés
  if (p.titre && !accrocheVisible) {
    const kt = (u - 0.05) / 0.55;
    const T = p.titre.toUpperCase(), nT = [...T].length;
    spaced(typeText(T, kt), W / 2, H * 0.215, Math.min(62, Math.floor(W * 0.88 / (nT * 0.86))), ACC, `rgba(${ACR},0.9)`, "center", 0.12);
  }
  if (p.stats && !accrocheVisible) drawStats(p.stats, u);
  else if (cfg.equipes && !p.titre && !(cfg.accroche && t < (cfg.accroche.duree || 2.2))) drawEquipes();
}
function drawEquipes() {                              // légende : qui est en couleur, qui est en violet
  [["A", 0.29], ["B", 0.71]].forEach(([k, fx]) => {
    const n = cfg.equipes[k]; if (!n) return;
    spaced(String(n).toUpperCase().slice(0, 16), W * fx, H * 0.215, 30, TEAM[k][0], null, "center", 0.08);
  });
}
function drawStats(stats, u) {
  stats.forEach((st, i) => {
    const k = back((u - 0.15 - i * 0.18) / 0.4); if (k <= 0) return;
    const x = stats.length === 1 ? W / 2 : W * (0.27 + 0.46 * i), y = H * 0.205;
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k); ctx.textAlign = "center"; ctx.textBaseline = "alphabetic";
    ctx.font = `46px Serif`; ctx.fillStyle = "#f3ead8"; ctx.shadowColor = "rgba(0,0,0,0.7)"; ctx.shadowBlur = 12; ctx.fillText(st.label || "", 0, -10);
    const v = String(st.valeur ?? "");
    const num = parseFloat(v), shown = isNaN(num) ? v : (Math.round(num * clamp((u - 0.15 - i * 0.18) / 0.8, 0, 1) * 10) / 10).toString().replace(/\.0$/, "");
    ctx.font = `128px Serif`; ctx.fillStyle = "#ffc94a"; const tw = ctx.measureText(shown).width;
    ctx.fillText(shown, -20, 104);
    ctx.font = `44px Serif`; ctx.fillStyle = "#ffc94a"; ctx.textAlign = "left"; ctx.fillText(st.unite || "", tw / 2 - 8, 104);
    ctx.restore();
  });
}
function drawListe(p, u, d) {
  drawPitchBg(0);
  const cmv = { x: MID[0], y: BASKET ? 27 : 60, z: 1.0 + 0.03 * u / d, r: 0 }; drawPitch(cmv);
  ctx.fillStyle = "rgba(4,12,14,0.55)"; ctx.fillRect(0, 0, W, H);
  const items = p.items || [], n = items.length;
  items.forEach((it, i) => {
    const ki = easeOut((u - (i / Math.max(1, n)) * d * 0.7) / 0.35);
    const y = H * 0.22 + i * 84;
    ctx.save(); ctx.globalAlpha = 0.28 + 0.72 * clamp(ki, 0, 1); ctx.font = `800 64px InterX`; ctx.textAlign = "center";
    ctx.fillStyle = "#ffffff"; ctx.shadowColor = `rgba(${ACR},0.6)`; ctx.shadowBlur = ki > 0.9 ? 18 : 0; ctx.fillText(it, W / 2, y); ctx.restore();
  });
}

// ================================================================== LOOK NEON (silhouette lumineuse, projecteur)
const FLOOR = () => H * 0.70;
const POSES = {
  // angles en degrés depuis la verticale vers le bas (+ = vers l'avant, la silhouette regarde à droite)
  //          torse, tête, bras G (épaule, coude), bras D, jambe G (hanche, genou), jambe D
  debout:     [0, 0, [14, 0], [-14, 0], [5, 0], [-5, 0]],
  tete_basse: [12, 38, [8, 6], [-2, 8], [5, 0], [-5, 0]],
  bras_leves: [-4, -14, [160, 10], [-160, -10], [9, 0], [-9, 0]],
  pousse:     [30, 4, [84, 6], [78, 14], [26, -18], [-30, 8]],
  assis:      [-6, 4, [24, 50], [14, 60], [88, -88], [84, -84]],
  agenouille: [10, 14, [30, 40], [-6, 30], [88, -88], [0, -88]],
  frappe:     [-12, -4, [-70, 10], [60, 10], [70, 20], [-24, 0]],
  pointe:     [0, -4, [14, 0], [96, 0], [5, 0], [-5, 0]],
  shoot:      [-4, -10, [158, 14], [-172, 24], [12, -10], [-8, 0]],
  allonge:    [92, 0, [70, 0], [110, 0], [-88, 0], [-92, 0]],
  doute:      [4, 20, [30, 120], [-8, 6], [5, 0], [-5, 0]],
  pose_brique: [64, 26, [100, 20], [110, 10], [70, -80], [0, -70]],
  celebre:    [-6, -18, [150, 20], [-150, -20], [20, -40], [-8, 0]],
};
function poseAt(name, ph) {
  if (name === "marche" || name === "court") {
    const a = name === "court" ? 42 : 24, s = Math.sin(ph), c = Math.cos(ph);
    return [name === "court" ? 14 : 4, 0, [-a * s, name === "court" ? 70 : 12], [a * s, name === "court" ? 70 : 12], [a * s, -Math.max(0, c) * (name === "court" ? 70 : 30)], [-a * s, -Math.max(0, -c) * (name === "court" ? 70 : 30)]];
  }
  return POSES[name] || POSES.debout;
}
function mixPose(a, b, k) {
  const m = (x, y) => Array.isArray(x) ? x.map((v, i) => lerp(v, y[i], k)) : lerp(x, y, k);
  return a.map((v, i) => m(v, b[i]));
}
function figure(x, floor, sc, pose, col, alpha) {
  const [tor, head, aL, aR, lL, lR] = pose;
  const leg = 150 * sc, th = 140 * sc, arm = 112 * sc, hr = 36 * sc;
  const rad = (d) => d * Math.PI / 180;
  const pts = (o, a1, a2, len) => {
    const p1 = [o[0] + Math.sin(rad(a1)) * len / 2, o[1] + Math.cos(rad(a1)) * len / 2];
    return [p1, [p1[0] + Math.sin(rad(a1 + a2)) * len / 2, p1[1] + Math.cos(rad(a1 + a2)) * len / 2]];
  };
  // la hanche se place pour que le point le plus bas (pied ou genou) touche le sol
  const low = Math.max(...[lL, lR].flatMap((l) => pts([0, 0], l[0], l[1], leg).map((q) => q[1])), tor > 70 ? 18 * sc : 0);
  const hip = [x, floor - low - 6 * sc];
  ctx.save(); ctx.globalAlpha = alpha;
  ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.lineWidth = 30 * sc;
  ctx.shadowColor = col === "#ffffff" ? "rgba(255,255,255,0.85)" : col; ctx.shadowBlur = 26 * sc;
  const limb = (o, a1, a2, len) => { const [p1, p2] = pts(o, a1, a2, len); ctx.beginPath(); ctx.moveTo(o[0], o[1]); ctx.lineTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]); ctx.stroke(); return p2; };
  const nk = [hip[0] + Math.sin(rad(tor)) * th, hip[1] - Math.cos(rad(tor)) * th];
  limb(hip, lL[0], lL[1], leg); limb(hip, lR[0], lR[1], leg);
  ctx.beginPath(); ctx.moveTo(hip[0], hip[1]); ctx.lineTo(nk[0], nk[1]); ctx.stroke();
  const sh = [nk[0] + Math.sin(rad(tor)) * 8 * sc, nk[1] + 8 * sc];
  limb(sh, aL[0], aL[1], arm); limb(sh, aR[0], aR[1], arm);
  const hx = nk[0] + Math.sin(rad(tor + head)) * (hr + 10 * sc), hy = nk[1] - Math.cos(rad(tor + head)) * (hr + 10 * sc);
  ctx.beginPath(); ctx.arc(hx, hy, hr, 0, 7); ctx.fill();
  ctx.restore();
  return { x, top: hy - hr };
}
// Joueur habillé (maillot, short, chaussettes, peau, cheveux) : remplace la silhouette blanche sur fond noir (relevé du 28/12/2026 : format le moins regardé)
const HABITS = {
  "#ffffff": { maillot: "#f4f6fb", bord: "#1f4fd8", short: "#1f4fd8", bas: "#f4f6fb", peau: "#c98d62", cheveux: "#20150f" },
  "#ff2e4d": { maillot: "#e3203c", bord: "#ffffff", short: "#ffffff", bas: "#e3203c", peau: "#8a5a3c", cheveux: "#0f0a08" },
  "#7a7477": { maillot: "#8e95a5", bord: "#5b6272", short: "#4b5263", bas: "#8e95a5", peau: "#d9a883", cheveux: "#4a2e1c" },
};
function footeux(x, floor, sc, pose, col, alpha) {
  const T = HABITS[col] || HABITS["#ffffff"], [tor, head, aL, aR, lL, lR] = pose, rad = (d) => d * Math.PI / 180, enc = "#0b1020";
  const leg = 150 * sc, th = 128 * sc, arm = 116 * sc, hr = 38 * sc;
  const pts = (o, a1, a2, len) => { const p1 = [o[0] + Math.sin(rad(a1)) * len / 2, o[1] + Math.cos(rad(a1)) * len / 2]; return [p1, [p1[0] + Math.sin(rad(a1 + a2)) * len / 2, p1[1] + Math.cos(rad(a1 + a2)) * len / 2]]; };
  const low = Math.max(...[lL, lR].flatMap((l) => pts([0, 0], l[0], l[1], leg).map((q) => q[1])), tor > 70 ? 18 * sc : 0);
  const hip = [x, floor - low - 16 * sc];
  ctx.save(); ctx.globalAlpha = alpha; ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.shadowBlur = 0;
  const seg = (a, b, w, c) => { ctx.strokeStyle = enc; ctx.lineWidth = w + 9 * sc; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); };
  const mil = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];
  const nk = [hip[0] + Math.sin(rad(tor)) * th, hip[1] - Math.cos(rad(tor)) * th], sh = [nk[0], nk[1] + 14 * sc];
  const bras = (a) => { const [c, m] = pts(sh, a[0], a[1], arm); seg(c, m, 21 * sc, T.peau); seg(sh, mil(sh, c, 0.86), 34 * sc, T.maillot); };
  const jambe = (l) => {
    const [g, f] = pts(hip, l[0], l[1], leg);
    seg(g, f, 26 * sc, T.peau); seg(mil(g, f, 0.35), f, 29 * sc, T.bas);
    seg([f[0] - 4 * sc, f[1] + 4 * sc], [f[0] + 24 * sc, f[1] + 5 * sc], 20 * sc, "#ffd23f");
    seg(hip, mil(hip, g, 0.86), 44 * sc, T.short);
  };
  bras(aL); jambe(lL); jambe(lR);
  seg(hip, nk, 70 * sc, T.maillot);
  const hx = nk[0] + Math.sin(rad(tor + head)) * (hr + 30 * sc), hy = nk[1] - Math.cos(rad(tor + head)) * (hr + 30 * sc);
  seg(nk, mil(nk, [hx, hy], 0.6), 24 * sc, T.peau);
  ctx.strokeStyle = T.bord; ctx.lineWidth = 9 * sc; ctx.beginPath(); ctx.moveTo(nk[0] - 19 * sc, nk[1] - 22 * sc); ctx.lineTo(nk[0] + 19 * sc, nk[1] - 22 * sc); ctx.stroke();
  ctx.fillStyle = enc; ctx.beginPath(); ctx.arc(hx, hy, hr + 5 * sc, 0, 7); ctx.fill(); ctx.fillStyle = T.peau; ctx.beginPath(); ctx.arc(hx, hy, hr, 0, 7); ctx.fill();
  ctx.save(); ctx.translate(hx, hy); ctx.rotate(rad(tor + head)); ctx.fillStyle = T.cheveux; ctx.beginPath(); ctx.arc(0, -3 * sc, hr + 2 * sc, Math.PI * 1.02, Math.PI * 1.98); ctx.quadraticCurveTo(0, -14 * sc, -hr, -4 * sc); ctx.fill();
  ctx.fillStyle = enc; for (const q of [-1, 1]) { ctx.beginPath(); ctx.arc(q * 12 * sc + 5 * sc, 4 * sc, 4.4 * sc, 0, 7); ctx.fill(); }
  ctx.strokeStyle = enc; ctx.lineWidth = 3.4 * sc; ctx.beginPath(); ctx.moveTo(-5 * sc, 20 * sc); ctx.lineTo(14 * sc, 20 * sc); ctx.stroke(); ctx.restore();
  bras(aR);
  ctx.restore();
  return { x, top: hy - hr };
}
let fondCouleur = null;
function stadeCouleur() {                                // stade de nuit en couleurs : ciel, projecteurs, tribune, pelouse rayée (parquet pour le basket)
  if (fondCouleur) return fondCouleur;
  const c = document.createElement("canvas"); c.width = W; c.height = H; const x = c.getContext("2d"), hz = H * 0.60, r = rng(41);
  let g = x.createLinearGradient(0, 0, 0, hz); g.addColorStop(0, "#142a6b"); g.addColorStop(0.55, "#2a55b8"); g.addColorStop(1, "#4c86e0"); x.fillStyle = g; x.fillRect(0, 0, W, hz);
  const y0 = H * 0.40; x.fillStyle = "#172248"; x.fillRect(0, y0, W, hz - y0);
  const cols = ["#e94b5a", "#f3f5fb", "#3f74e8", "#f6c445", "#6a7391", "#26345f", "#26345f"];
  for (let j = 0; j < 15; j++) for (let i = 0; i < 46; i++) { const qx = (i + (j % 2) / 2) * W / 45, qy = y0 + 16 + j * (hz - y0 - 60) / 14; x.fillStyle = cols[Math.floor(r() * cols.length)]; x.globalAlpha = 0.55; x.beginPath(); x.arc(qx, qy, 8.5, 0, 7); x.fill(); x.fillRect(qx - 8, qy + 6, 16, 11); }
  x.globalAlpha = 1; x.fillStyle = "#0f1836"; x.fillRect(0, y0 - 16, W, 16);
  for (const q of [0.14, 0.86]) { x.fillStyle = "#0f1836"; x.fillRect(q * W - 7, H * 0.16, 14, y0 - H * 0.16); x.fillStyle = "#dfe9ff"; for (let i = 0; i < 8; i++) { x.beginPath(); x.arc(q * W - 54 + (i % 4) * 36, H * 0.135 + Math.floor(i / 4) * 36, 14, 0, 7); x.fill(); } const h = x.createRadialGradient(q * W, H * 0.145, 10, q * W, H * 0.145, 330); h.addColorStop(0, "rgba(235,243,255,0.60)"); h.addColorStop(1, "rgba(235,243,255,0)"); x.fillStyle = h; x.fillRect(0, 0, W, hz); }
  x.fillStyle = "#e3203c"; x.fillRect(0, hz - 40, W, 40); x.fillStyle = "rgba(255,255,255,0.9)"; for (let i = 0; i < 9; i++) x.fillRect(i * W / 9 + 14, hz - 24, W / 9 - 60, 8);
  for (let i = 0; i < 9; i++) { x.fillStyle = BASKET ? (i % 2 ? "#d08a4b" : "#c67f41") : (i % 2 ? "#37a63f" : "#2f9638"); const a = hz + (H - hz) * (i / 9) ** 1.35, b = hz + (H - hz) * ((i + 1) / 9) ** 1.35; x.fillRect(0, a, W, b - a + 1); }
  x.strokeStyle = "rgba(255,255,255,0.85)"; x.lineWidth = 7; x.beginPath(); x.moveTo(0, H * 0.79); x.lineTo(W, H * 0.79); x.stroke();
  return fondCouleur = c;
}
function drawNeonBg(u, d, accent) {
  if (cfg.style_neon !== "ancien") {
    const b = stadeCouleur(), z = 1.03 + 0.03 * clamp(u / Math.max(0.5, d), 0, 1); ctx.drawImage(b, W * (1 - z) / 2, H * (1 - z) / 2, W * z, H * z);
    if (accent) { ctx.fillStyle = "rgba(150,10,35,0.20)"; ctx.fillRect(0, 0, W, H); }
    return;
  }
  ctx.fillStyle = "#070506"; ctx.fillRect(0, 0, W, H);
  const g = ctx.createRadialGradient(W / 2, H * 0.48, 10, W / 2, H * 0.48, W * 0.85);
  g.addColorStop(0, accent ? "rgba(120,10,28,0.55)" : "rgba(70,10,20,0.35)"); g.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  // projecteur
  const sp = ctx.createLinearGradient(0, H * 0.22, 0, FLOOR());
  sp.addColorStop(0, "rgba(255,255,255,0.0)"); sp.addColorStop(1, "rgba(255,255,255,0.10)");
  ctx.fillStyle = sp; ctx.beginPath(); ctx.moveTo(W * 0.42, H * 0.22); ctx.lineTo(W * 0.58, H * 0.22); ctx.lineTo(W * 0.86, FLOOR()); ctx.lineTo(W * 0.14, FLOOR()); ctx.closePath(); ctx.fill();
  // sol
  ctx.save(); ctx.strokeStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 5; ctx.shadowColor = "#fff"; ctx.shadowBlur = 18;
  ctx.beginPath(); ctx.moveTo(W * 0.04, FLOOR()); ctx.lineTo(W * 0.96, FLOOR()); ctx.stroke(); ctx.restore();
  // poussières
  const r = rng(77);
  for (let i = 0; i < 40; i++) { const x = r() * W, y = (r() * H * 0.6 + u * 18 * (0.3 + r())) % (H * 0.6) + H * 0.12; ctx.fillStyle = `rgba(255,${120 + r() * 120},${130 + r() * 100},${0.15 + r() * 0.35})`; ctx.fillRect(x, y, 3, 3); }
}
function glowStroke(col, w, blur) { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.shadowColor = col; ctx.shadowBlur = blur; }
function prop(pr, u, d) {
  const x = (pr.x ?? 0.5) * W, fl = FLOOR(), k = clamp(u / Math.max(0.3, d * 0.8), 0, 1);
  const prog = lerp(pr.de ?? 0, pr.a ?? pr.de ?? 1, ease(k));
  ctx.save(); ctx.lineCap = "round"; ctx.lineJoin = "round";
  switch (BASKET && pr.type === "but" ? "panier" : pr.type) {
    case "mur": {                                     // mur de briques qui monte
      const rows = Math.round(prog * (pr.rangs || 14)), bw = 76, bh = 38, cols = pr.largeur || 4;
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const bx = x - cols * bw / 2 + c * bw + (r % 2 ? bw / 2 : 0) - bw / 4, by = fl - (r + 1) * bh;
        const g = ctx.createLinearGradient(bx, by, bx, by + bh); g.addColorStop(0, pr.gris ? "#6d6762" : "#e9dccb"); g.addColorStop(1, pr.gris ? "#4a4542" : "#b9a68f");
        ctx.fillStyle = g; rr(ctx, bx + 2, by + 2, bw - 4, bh - 4, 4); ctx.fill();
      }
      break;
    }
    case "panier": {                                  // panier de basket vu de côté
      const d = pr.miroir ? -1 : 1; glowStroke("rgba(255,255,255,0.9)", 9, 18);
      ctx.beginPath(); ctx.moveTo(x + 70 * d, fl); ctx.lineTo(x + 70 * d, fl - 520); ctx.lineTo(x + 6 * d, fl - 560); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x, fl - 660); ctx.lineTo(x, fl - 500); ctx.stroke();
      glowStroke("#ff2e4d", 10, 24); ctx.beginPath(); ctx.moveTo(x - 8 * d, fl - 530); ctx.lineTo(x - 108 * d, fl - 530); ctx.stroke();
      ctx.strokeStyle = "rgba(255,255,255,0.45)"; ctx.lineWidth = 3; ctx.shadowBlur = 0;
      for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(x - (12 + i * 24) * d, fl - 526); ctx.lineTo(x - (32 + i * 14) * d, fl - 440); ctx.stroke(); }
      break;
    }
    case "ballon": {
      let bx = x, by = fl - 34;
      if (pr.vers) { const kk = ease((u - (pr.t ?? 0.3) * d) / 0.7); bx = lerp(x, pr.vers[0] * W, kk); by = lerp(fl - 34, (pr.vers[1] ?? 0.5) * H, kk) - Math.sin(Math.PI * kk) * 160; }
      ctx.fillStyle = "#fff"; ctx.shadowColor = "#fff"; ctx.shadowBlur = 30; ctx.beginPath(); ctx.arc(bx, by, 32, 0, 7); ctx.fill();
      if (BASKET) {
        ctx.fillStyle = "#ff8a2b"; ctx.shadowColor = "#ff8a2b"; ctx.beginPath(); ctx.arc(bx, by, 33, 0, 7); ctx.fill();
        ctx.shadowBlur = 0; ctx.strokeStyle = "#2a1208"; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(bx - 33, by); ctx.lineTo(bx + 33, by); ctx.moveTo(bx, by - 33); ctx.lineTo(bx, by + 33); ctx.stroke();
        ctx.beginPath(); ctx.arc(bx - 38, by, 26, -0.9, 0.9); ctx.stroke(); ctx.beginPath(); ctx.arc(bx + 38, by, 26, Math.PI - 0.9, Math.PI + 0.9); ctx.stroke();
        break;
      }
      ctx.shadowBlur = 0; ctx.fillStyle = "#1a0d10"; ctx.beginPath(); ctx.arc(bx, by, 11, 0, 7); ctx.fill();
      for (let i = 0; i < 5; i++) { const a = i * 1.2566; ctx.beginPath(); ctx.arc(bx + Math.cos(a) * 24, by + Math.sin(a) * 24, 6, 0, 7); ctx.fill(); }
      break;
    }
    case "but": {
      glowStroke("rgba(255,255,255,0.9)", 9, 18); const w = 380, h = 230;
      ctx.beginPath(); ctx.moveTo(x - w / 2, fl); ctx.lineTo(x - w / 2, fl - h); ctx.lineTo(x + w / 2, fl - h); ctx.lineTo(x + w / 2, fl); ctx.stroke();
      ctx.lineWidth = 2; ctx.shadowBlur = 0; ctx.strokeStyle = "rgba(255,255,255,0.18)";
      for (let i = 1; i < 10; i++) { ctx.beginPath(); ctx.moveTo(x - w / 2 + i * w / 10, fl - h); ctx.lineTo(x - w / 2 + i * w / 10, fl); ctx.stroke(); }
      for (let i = 1; i < 6; i++) { ctx.beginPath(); ctx.moveTo(x - w / 2, fl - h + i * h / 6); ctx.lineTo(x + w / 2, fl - h + i * h / 6); ctx.stroke(); }
      break;
    }
    case "porte": {
      glowStroke("rgba(255,255,255,0.9)", 9, 18); ctx.strokeRect(x - 85, fl - 330, 170, 330);
      ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(x + 55, fl - 160, 8, 0, 7); ctx.fill(); break;
    }
    case "canape": {
      glowStroke("rgba(255,255,255,0.9)", 9, 16);
      rr(ctx, x - 160, fl - 150, 320, 150, 26); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x - 120, fl - 70); ctx.lineTo(x + 120, fl - 70); ctx.stroke(); break;
    }
    case "cercle": {                                  // anneau qui se remplit (temps qui passe, boucle), texte au centre
      const cy = pr.y ? pr.y * H : fl - 330, R = 210;
      glowStroke("rgba(255,255,255,0.25)", 16, 0); ctx.beginPath(); ctx.arc(x, cy, R, 0, 7); ctx.stroke();
      glowStroke("#ff2e4d", 18, 34); ctx.beginPath(); ctx.arc(x, cy, R, -Math.PI / 2, -Math.PI / 2 + prog * Math.PI * 2); ctx.stroke();
      const g = ctx.createRadialGradient(x, cy, 0, x, cy, R); g.addColorStop(0, "rgba(140,10,30,0.55)"); g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, cy, R - 10, 0, 7); ctx.fill();
      if (pr.texte) { ctx.shadowBlur = 0; ctx.fillStyle = "#fff"; ctx.font = `110px "Archivo Black"`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(pr.texte, x, cy + 6); }
      break;
    }
    case "escalier": {
      glowStroke("rgba(255,255,255,0.9)", 8, 16); const n = pr.marches || 6, sw = 90, sh = 62;
      ctx.beginPath(); ctx.moveTo(x - n * sw / 2, fl);
      for (let i = 0; i < n; i++) { ctx.lineTo(x - n * sw / 2 + i * sw, fl - (i + 1) * sh); ctx.lineTo(x - n * sw / 2 + (i + 1) * sw, fl - (i + 1) * sh); }
      ctx.stroke(); break;
    }
    case "trophee": {
      const ty = fl - 60, s = pr.taille || 1;
      ctx.fillStyle = "#ffcf4a"; ctx.shadowColor = "#ffcf4a"; ctx.shadowBlur = 40;
      ctx.beginPath(); ctx.moveTo(x - 70 * s, ty - 230 * s); ctx.quadraticCurveTo(x, ty - 40 * s, x + 70 * s, ty - 230 * s); ctx.closePath(); ctx.fill();
      ctx.fillRect(x - 12 * s, ty - 110 * s, 24 * s, 80 * s); ctx.fillRect(x - 55 * s, ty - 32 * s, 110 * s, 32 * s);
      glowStroke("#ffcf4a", 10 * s, 20); ctx.beginPath(); ctx.arc(x - 78 * s, ty - 190 * s, 26 * s, 1.4, 4.9); ctx.stroke(); ctx.beginPath(); ctx.arc(x + 78 * s, ty - 190 * s, 26 * s, -1.75, 1.75); ctx.stroke();
      break;
    }
    case "table": {
      glowStroke("rgba(255,255,255,0.9)", 8, 14); ctx.beginPath(); ctx.moveTo(x - 140, fl - 150); ctx.lineTo(x + 140, fl - 150);
      ctx.moveTo(x - 110, fl - 150); ctx.lineTo(x - 110, fl); ctx.moveTo(x + 110, fl - 150); ctx.lineTo(x + 110, fl); ctx.stroke();
      if (pr.texte !== "") { ctx.lineWidth = 5; ctx.strokeRect(x - 70, fl - 196, 140, 44); ctx.beginPath(); ctx.moveTo(x, fl - 196); ctx.lineTo(x, fl - 152); ctx.stroke(); }
      break;
    }
    case "telephone": {
      ctx.fillStyle = "#121014"; glowStroke("rgba(255,255,255,0.8)", 6, 22); rr(ctx, x - 70, fl - 380, 140, 250, 22); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "rgba(255,46,77,0.85)"; rr(ctx, x - 52, fl - 350, 104, 34, 8); ctx.fill(); break;
    }
    case "chaine": {                                  // boulet au pied
      ctx.fillStyle = "#2b2b30"; ctx.shadowColor = "#ff2e4d"; ctx.shadowBlur = 20; ctx.beginPath(); ctx.arc(x, fl - 46, 46, 0, 7); ctx.fill();
      glowStroke("rgba(255,255,255,0.6)", 6, 8); ctx.setLineDash([16, 10]); ctx.beginPath(); ctx.moveTo(x - 46, fl - 40); ctx.lineTo(pr.vers ? pr.vers * W : x - 160, fl - 20); ctx.stroke(); ctx.setLineDash([]); break;
    }
  }
  ctx.restore();
}
function drawNeon(p, u, d, t) {
  drawNeonBg(u, d, p.accent);
  for (const pr of p.objets || []) prop(pr, u, d);
  if (p.foule) {                                      // foule : beaucoup de petites silhouettes, quelques-unes en rouge
    const n = p.foule.n || 20, cols = 5, rows = Math.ceil(n / cols);
    for (let i = 0; i < n; i++) {
      const c = i % cols, r = Math.floor(i / cols), k = easeOut((u - i * 0.03) / 0.3); if (k <= 0) continue;
      const red = (p.foule.rouges || []).includes(i);
      figure(W * (0.14 + c * 0.18), H * 0.36 + r * H * 0.095, 0.34, POSES.debout, red ? "#ff2e4d" : "#ffffff", k);
    }
  }
  for (const f of p.figures || []) {
    const k = clamp(u / Math.max(0.4, d * 0.85), 0, 1);
    const x0 = (f.x ?? 0.5) * W, x1 = (f.vers ?? f.x ?? 0.5) * W, x = lerp(x0, x1, ease(k));
    const moving = Math.abs(x1 - x0) > 4;
    const ph = u * (f.pose === "court" ? 11 : 7);
    let pose = poseAt(moving && !["court", "marche"].includes(f.pose) ? "marche" : f.pose, ph);
    if (f.puis) pose = mixPose(pose, poseAt(f.puis, ph), ease((u - d * 0.55) / 0.4));
    const col = f.couleur === "rouge" ? "#ff2e4d" : f.couleur === "gris" ? "#7a7477" : "#ffffff";
    const sc = (f.taille || 1) * 1.3;
    const fl = f.y ? f.y * H : FLOOR();
    // reflet au sol
    if (cfg.style_neon === "ancien") {
      ctx.save(); ctx.translate(0, 2 * fl); ctx.scale(1, -1); figure(x, fl, sc, pose, col, 0.12); ctx.restore();
      figure(x, fl, sc, pose, col, f.couleur === "gris" ? 0.7 : 1);
    } else {
      ctx.fillStyle = "rgba(8,30,14,0.38)"; ctx.beginPath(); ctx.ellipse(x + 14 * sc, fl + 6 * sc, 92 * sc, 17 * sc, 0, 0, 7); ctx.fill();
      footeux(x, fl, sc * 1.32, pose, col, 1);
    }
    if (f.label && cfg.style_neon !== "ancien") {
      if (!(cfg.accroche && t < (cfg.accroche.duree || 2.2))) {      // jamais deux textes en même temps pendant l'accroche
        ctx.save(); ctx.globalAlpha = easeOut(u / 0.4); ctx.font = `36px "Archivo Black"`; const tx = f.label.toUpperCase(), lw = ctx.measureText(tx).width + 44;
        const lx = clamp(x, lw / 2 + 30, W - lw / 2 - 30), ly = fl + 74 * sc; ctx.fillStyle = "rgba(10,16,34,0.88)"; rr(ctx, lx - lw / 2, ly - 32, lw, 64, 14); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(tx, lx, ly + 2); ctx.restore();
      }
    } else if (f.label) {
      ctx.save(); ctx.globalAlpha = easeOut(u / 0.4) * (f.couleur === "gris" ? 0.5 : 1);
      spaced(f.label.toUpperCase(), x, fl - 470 * sc, 34, "#ffffff", "rgba(255,255,255,0.6)", "center", 0.2); ctx.restore();
    }
  }
  if (p.chiffre) {                                    // gros chiffre qui défile (statistique)
    const v = parseFloat(p.chiffre.valeur), k = ease(u / Math.max(0.5, d * 0.6));
    const shown = isNaN(v) ? p.chiffre.valeur : (v >= 100 ? Math.round(v * k).toLocaleString("en-US") : (Math.round(v * k * 10) / 10).toString());
    ctx.save(); ctx.textAlign = "center"; ctx.font = `230px "Archivo Black"`; ctx.fillStyle = "#ff2e4d"; ctx.shadowColor = "#ff2e4d"; ctx.shadowBlur = 50;
    ctx.fillText(shown + (p.chiffre.unite || ""), W / 2, H * 0.47); ctx.shadowBlur = 0;
    if (p.chiffre.label) { ctx.font = `44px "Archivo Black"`; ctx.fillStyle = "#fff"; ctx.fillText(p.chiffre.label.toUpperCase(), W / 2, H * 0.53); }
    ctx.restore();
  }
}

// ================================================================== LOOK PIXEL (pixel art propre, basse définition agrandie)
const PX = 6;                                         // 1 pixel art = 6 px écran (180 x 320)
const PRF = () => (W > H ? 58 : 100);      // profondeur du terrain en pixels : moins haute en format large
const pw = () => Math.round(W / PX), ph = () => Math.round(H / PX);
let pc = null, px = null;
const PALS = {
  peau: { pierre: ["#a7a7a2", "#83837e"], verte: ["#7fb069", "#5e8c4b"], claire: ["#f2c6a0", "#d9a27e"], mate: ["#c98f62", "#a8714c"], foncee: ["#8a5a3c", "#6b4329"], tres_foncee: ["#5e3b28", "#45291b"] },
  cheveux: { serpents: "#3fa34d", noir: "#1b1714", brun: "#4a2e1c", blond: "#e0b85a", roux: "#b5532a", gris: "#9a9a9a", chauve: null, r9: null, crete: null, bonnet: null },
};
function P(x, y, w, h, c) { px.fillStyle = c; px.fillRect(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h))); }
function dither(y0, y1, c1, c2, r) { for (let y = y0; y < y1; y++) { const k = (y - y0) / (y1 - y0); for (let x = 0; x < pw(); x++) P(x, y, 1, 1, ((x + y) % 2 === 0 ? k * 1.1 : k * 0.9) > r() * 0.3 + 0.35 ? c2 : c1); } }
function bands(y0, y1, cols) { const n = cols.length; for (let i = 0; i < n; i++) P(0, y0 + (y1 - y0) * i / n, pw(), (y1 - y0) / n + 1, cols[i]); }
function grass(y0) {
  const w = pw(), h = ph();
  if (BASKET) {                                       // terrain de rue
    P(0, y0, w, h - y0, "#5b6472"); for (let i = 0; i < 60; i++) P((i * 53) % w, y0 + (i * 37) % (h - y0), 2, 1, "#525a67");
    P(0, y0 + 3, w, 1, "#e9eef5"); P(w * 0.28, y0 + 3, 1, 46, "#e9eef5"); P(w * 0.72, y0 + 3, 1, 46, "#e9eef5"); P(w * 0.28, y0 + 49, w * 0.44, 1, "#e9eef5");
    return;
  }
  for (let i = 0; y0 + i * 10 < h; i++) P(0, y0 + i * 10, w, 10, i % 2 ? "#3f9a3a" : "#47a841");
  P(0, y0 + 2, w, 1, "#e9f5e1");
}
function hoopPx(cx, gy, k, net) {                     // panier de face : poteau, planche, arceau, filet
  const top = gy - Math.round(74 * k);
  P(cx - 2, top + 20, 4, gy - top - 20, "#3a404c"); P(cx - 18 * k, top, 36 * k, 24 * k, "#f2f5fa"); P(cx - 18 * k, top, 36 * k, 1, "#c8d0dc");
  P(cx - 7 * k, top + 9 * k, 14 * k, 1, "#e6403c"); P(cx - 7 * k, top + 19 * k, 14 * k, 1, "#e6403c"); P(cx - 7 * k, top + 9 * k, 1, 10 * k, "#e6403c"); P(cx + 7 * k, top + 9 * k, 1, 11 * k, "#e6403c");
  P(cx - 7 * k, top + 21 * k, 15 * k, 2, "#ff6a2a");
  for (let i = 0; i < 9; i++) P(cx - 6 * k + (i % 2) + (net || 0), top + 23 * k + i, 12 * k - i, 1, i % 2 ? "rgba(255,255,255,0.65)" : "rgba(255,255,255,0.3)");
  return top + 21 * k;
}
function goalPx(cx, gy, gw, gh, net) {
  P(cx - gw / 2, gy - gh, gw, 2, "#ffffff"); P(cx - gw / 2, gy - gh, 2, gh, "#ffffff"); P(cx + gw / 2 - 2, gy - gh, 2, gh, "#ffffff");
  for (let x = cx - gw / 2 + 4; x < cx + gw / 2 - 2; x += 4) P(x + (net || 0), gy - gh + 2, 1, gh - 2, "rgba(255,255,255,0.35)");
  for (let y = gy - gh + 4; y < gy; y += 4) P(cx - gw / 2 + 2, y, gw - 4, 1, "rgba(255,255,255,0.3)");
}
function decor(name, u, seed) {
  const w = pw(), h = ph(), r = rng(seed);
  const G = Math.round(h * 0.58);
  if (BASKET && (name === "stade" || name === "stade_nuit")) name = "parquet";
  if (name === "playground") name = "quartier";
  switch (name) {
    case "parquet": {                                 // salle : tribunes sombres, parquet brillant
      P(0, 0, w, G, "#0d0f1c");
      for (let y = Math.round(h * 0.14); y < G - 8; y += 4) for (let x = (y / 4) % 2 ? 0 : 2; x < w; x += 4) {
        const v = r(), jump = Math.sin(u * 7 + x * 0.9 + y) > 0.7 ? 1 : 0;
        P(x, y + 1 - jump, 3, 2, v < 0.35 ? "#d8743a" : v < 0.6 ? "#2a2f55" : v < 0.8 ? "#c9c9d4" : "#7a2438"); P(x + 1, y - jump, 2, 1, ["#f2c6a0", "#c98f62", "#8a5a3c", "#5e3b28"][(v * 40 | 0) % 4]);
      }
      P(0, G - 8, w, 8, "#1d2333"); for (let x = 0; x < w; x += 12) P(x, G - 7, 8, 4, ["#ffd84a", "#ff7a2a", "#3a7bff"][(x / 12) % 3 | 0]);
      for (let y = G, i = 0; y < h; y += 6, i++) { P(0, y, w, 6, i % 2 ? "#c98a4b" : "#d19455"); for (let x = (i * 17) % 40; x < w; x += 40) P(x, y, 1, 6, "#b97b3f"); }
      P(0, G + 3, w, 1, "#ffffff"); P(w * 0.28, G + 3, w * 0.44, 46, "rgba(200,60,40,0.55)"); P(w * 0.28, G + 49, w * 0.44, 1, "#ffffff"); P(w * 0.28, G + 3, 1, 46, "#ffffff"); P(w * 0.72, G + 3, 1, 46, "#ffffff");
      break;
    }
    case "stade": case "stade_nuit": {
      bands(0, h * 0.16, ["#070b1c", "#0b1230", "#101a40"]);
      for (let y = Math.round(h * 0.16); y < G - 8; y += 4) {
        P(0, y + 3, w, 1, "#0a0e1f");
        for (let x = (y / 4) % 2 ? 0 : 2; x < w; x += 4) {
          const v = r(), jump = cfg.foule_debout && Math.sin(u * 7 + x * 0.9 + y) > 0.6 ? 1 : 0;
          const shirt = v < 0.35 ? "#d8b64a" : v < 0.55 ? "#1f2a5e" : v < 0.7 ? "#8a2230" : v < 0.85 ? "#c9c9d4" : "#2c3566";
          P(x, y + 1 - jump, 3, 2, shirt); P(x + 1, y - jump, 2, 1, ["#f2c6a0", "#c98f62", "#8a5a3c", "#5e3b28"][(v * 40 | 0) % 4]);
          if (v > 0.985 && Math.sin(u * 11 + x) > 0.7) P(x, y - 1, 1, 1, "#ffffff");
        }
      }
      P(0, 0, w, G - 8, name === "stade_nuit" ? "rgba(8,11,28,0.48)" : "rgba(8,11,28,0.30)");      // public en retrait : les personnages et les textes ressortent
      P(0, G - 8, w, 8, "#1d2333"); for (let x = 0; x < w; x += 12) P(x, G - 7, 8, 4, ["#ffd84a", "#e6403c", "#3a7bff"][(x / 12) % 3 | 0]);
      grass(G); for (const lx of [10, w - 16]) { P(lx, 6, 6, 4, "#fffbe0"); }
      break;
    }
    case "quartier": case "coucher": {
      bands(0, G, ["#f6c27a", "#f3a865", "#ec8f5c", "#e0785a", "#c9677a", "#8e5a86"].reverse().reverse());
      P(w * 0.7, h * 0.12, 18, 18, "#ffe6a8");
      for (let i = 0; i < 9; i++) { const bx = i * 22 - 4, bh = 28 + (i * 37 % 17); P(bx, G - bh, 20, bh, "#7a3e2e"); P(bx + 2, G - bh, 16, 3, "#5c2b20"); for (let wy = G - bh + 7; wy < G - 6; wy += 9) { P(bx + 4, wy, 4, 4, "#f7d27a"); P(bx + 12, wy, 4, 4, "#3a2018"); } }
      for (let i = 0; i < 6; i++) { const tx = 10 + i * 33; P(tx, G - 30, 14, 14, "#4d7a2e"); P(tx + 3, G - 36, 8, 8, "#5f8f36"); P(tx + 6, G - 16, 2, 16, "#4a2e1c"); }
      P(0, G - 6, w, 6, "#6b6b6b"); for (let x = 0; x < w; x += 6) P(x, G - 9, 1, 9, "#9a9a9a");
      grass(G); break;
    }
    case "pluie": {
      bands(0, G, ["#5f6670", "#6d747e", "#7a818a", "#868c94"]);
      for (let i = 0; i < 9; i++) { const bx = i * 22 - 4, bh = 26 + (i * 29 % 15); P(bx, G - bh, 20, bh, "#6a4a40"); }
      grass(G); for (let i = 0; i < 160; i++) { const x = (r() * w + u * 40) % w, y = (r() * h + u * 160) % h; P(x, y, 1, 3, "rgba(210,225,240,0.55)"); }
      break;
    }
    case "vestiaire": {
      P(0, 0, w, h, "#2b3e66"); for (let i = 0; i < 6; i++) { const lx = 6 + i * 29; P(lx, 30, 26, 120, "#22335a"); P(lx + 2, 34, 22, 40, "#e8edf5"); P(lx + 9, 40, 8, 8, "#3a7bff"); }
      P(0, 150, w, 8, "#8a6a48"); P(0, 158, w, h, "#3a3f4a"); for (let x = 0; x < w; x += 10) P(x, 158, 1, h, "#333842"); break;
    }
    case "chambre": {
      P(0, 0, w, h, "#3d3550"); P(20, 40, 50, 60, "#9fc7f0"); P(44, 40, 2, 60, "#3d3550"); P(20, 69, 50, 2, "#3d3550");
      P(110, 40, 40, 54, "#d84a4a"); P(118, 50, 24, 26, "#f3d26a"); P(0, 170, w, h, "#5a4636"); P(96, 140, 80, 34, "#e8e1d4"); P(96, 132, 24, 10, "#ffffff"); break;
    }
    case "temple": {
      bands(0, G, ["#7fc4f0", "#94cff2", "#a8d8f3"]);
      P(0, G - 70, w, 70, "#c9b48c"); for (let i = 0; i < 7; i++) { const cx = 6 + i * 28; P(cx, G - 96, 12, 96, "#b39b72"); P(cx - 2, G - 100, 16, 5, "#9c8560"); P(cx + 3, G - 96, 2, 96, "#cdb88f"); }
      P(0, G - 104, w, 6, "#8f7a57"); for (let y = G; y < h; y += 8) for (let x = 0; x < w; x += 8) P(x, y, 8, 8, ((x + y) / 8) % 2 ? "#e9dcb0" : "#d9c995");
      for (const tx of [14, w - 18]) { P(tx, G - 40, 3, 12, "#5a4636"); P(tx - 1, G - 46 + (Math.sin(u * 20) > 0 ? 0 : 1), 5, 6, "#ffb43a"); } break;
    }
    case "espace": {
      P(0, 0, w, h, "#060716"); for (let i = 0; i < 140; i++) P(r() * w, r() * h, 1, 1, r() < 0.2 ? "#ffd84a" : "#e9eefc");
      P(110, 40, 40, 40, "#c0532e"); P(114, 44, 14, 8, "#e07a44"); P(0, G, w, h, "#6b6f80"); for (let i = 0; i < 20; i++) P(r() * w, G + r() * (h - G), 5, 3, "#555a6a"); break;
    }
    case "trophees": {
      P(0, 0, w, h, "#121726"); for (let s = 0; s < 3; s++) { const sy = 70 + s * 70; P(10, sy, w - 20, 4, "#3a3122");
        for (let i = 0; i < 5; i++) { const tx = 22 + i * 32; P(tx, sy - 26, 14, 12, i % 2 ? "#ffd04a" : "#d9dbe4"); P(tx + 5, sy - 14, 4, 8, "#c79a2a"); P(tx + 2, sy - 6, 10, 6, "#6a4a20"); } } break;
    }
    case "rue_nuit": {
      bands(0, G, ["#0a0e22", "#121836", "#1a2148"]);
      for (let i = 0; i < 8; i++) { const bx = i * 25 - 5, bh = 60 + (i * 41 % 50); P(bx, G - bh, 23, bh, "#161b30"); for (let wy = G - bh + 6; wy < G - 6; wy += 8) for (let wx = bx + 3; wx < bx + 20; wx += 6) if (r() < 0.45) P(wx, wy, 3, 4, "#f2d06a"); }
      P(0, G, w, h, "#2a2d36"); for (let x = 0; x < w; x += 20) P(x, G + 30, 10, 2, "#d9d9d9"); break;
    }
    default: P(0, 0, w, h, "#1b2236");
  }
}
function personnage(c, x, y, act, ph, s = 2) {
  // sprite 18 x 22 « pixels art » agrandi s fois ; x,y = pieds
  // vie au repos : le buste respire, la tête se tourne, les yeux clignent (chacun à son rythme, décalé par sa position)
  const repos = act === "debout" || act === "triste" || act === "garde", dep = x * 0.7;
  const resp = repos && Math.sin(ph * 0.24 + dep) > 0.1 ? 1 : 0, cligne = (ph / 14 + dep) % 2.7 < 0.13, regardeX = act === "debout" && Math.sin(ph * 0.075 + dep) > 0.55 ? 1 : 0;
  // personne n'est planté comme un piquet : on passe d'un pied sur l'autre, on proteste avec les bras, on saute (28/12/2026)
  const appui = act === "debout" ? (Math.sin(ph * 0.13 + dep) > 0 ? 0.5 : -0.5) : act === "dispute" ? (Math.sin(ph * 0.42 + dep) > 0 ? 1 : -1) : act === "triste" ? (Math.sin(ph * 0.2 + dep) > 0.4 ? 0.5 : -0.5) : 0;
  const Q = (dx, dy, w, h, col) => P(x + (dx + (dy < -9 ? appui : 0)) * s, y + dy * s + (dy < -9 ? resp : 0), w * s, h * s, col);
  const sk = (PALS.peau[c.peau] || PALS.peau.mate)[0], sk2 = (PALS.peau[c.peau] || PALS.peau.mate)[1];
  const hair = c.cheveux in PALS.cheveux ? PALS.cheveux[c.cheveux] : PALS.cheveux.noir;
  const sh = c.maillot || "#e6403c", sho = c.short || "#1b1f2a", so = c.chaussettes || sh;
  const run = act === "court" || act === "tir";
  const step = run ? (Math.sin(ph) > 0 ? 1 : -1) : 0;
  if (act === "celebre") y -= Math.round(Math.abs(Math.sin(ph * 0.8)) * 4) * s;
  if (act === "saute") y -= Math.round(Math.abs(Math.sin(ph * 0.26 + dep * 0.05)) * 11) * s;
  if (act === "tombe") { Q(-9, -3, 7, 3, sh); Q(-2, -3, 3, 3, sho); Q(1, -3, 6, 2, so); Q(-13, -4, 4, 4, sk); if (hair) Q(-13, -5, 4, 2, hair); return; }
  if (act === "plongeD" || act === "plongeG") {          // corps allongé dans l'air, gants devant
    const v = act === "plongeD" ? 1 : -1, R = (dx, dy, w, h, col) => Q(v > 0 ? dx : -dx - w, dy, w, h, col);
    R(-13, -5, 3, 2, "#111111"); R(-10, -5, 5, 2, so); R(-12, -2, 3, 2, "#111111"); R(-9, -3, 4, 2, so);
    R(-5, -6, 3, 5, sho); R(-2, -7, 7, 6, sh); R(5, -7, 4, 5, sk); if (hair) R(5, -8, 4, 2, hair); R(8, -5, 1, 1, "#111");
    R(4, -9, 7, 2, sh); R(11, -9, 3, 3, c.gants ? "#ffd84d" : sk); R(9, -3, 3, 2, sh); R(12, -4, 3, 3, c.gants ? "#ffd84d" : sk);
    return;
  }
  Q(-3, 0, 9, 1, "rgba(0,0,0,0.25)");
  if (act === "arme") { Q(1, -6, 2, 6, so); Q(-7, -8, 5, 2, so); Q(-8, -9, 2, 2, "#111"); Q(1, -1, 2, 1, "#111"); }      // jambe en arrière, juste avant la frappe
  else if (act === "tir" && !BASKET) { Q(-3, -6, 2, 6, so); Q(1, -8, 5, 2, so); Q(5, -8, 2, 2, "#111"); Q(-3, -1, 2, 1, "#111"); }
  else { Q(-3 + step, -6, 2, 5, so); Q(1 - step, -6, 2, 5, so); Q(-3 + step, -1, 2, 1, "#111"); Q(1 - step, -1, 2, 1, "#111"); }
  Q(-3, -9, 6, 3, sho);
  const bend = act === "triste" ? 1 : 0;
  Q(-4, -15 + bend, 8, 6, sh); Q(-4, -15 + bend, 8, 1, "rgba(255,255,255,0.25)");
  if (c.numero) Q(-1, -14 + bend, 2, 3, "#ffffff");
  if (act === "dispute") {                               // un bras montre, l'autre s'agite, en alternance
    const g = Math.sin(ph * 0.42 + dep) > 0;
    if (g) { Q(4, -15, 6, 2, sh); Q(10, -15, 2, 2, sk); Q(-6, -15, 2, 5, sh); Q(-6, -10, 2, 1, sk); } else { Q(-10, -15, 6, 2, sh); Q(-12, -15, 2, 2, sk); Q(4, -21, 2, 6, sh); Q(4, -22, 2, 2, sk); }
  } else if (act === "celebre" || act === "saute" || (act === "tir" && BASKET)) { Q(-6, -21, 2, 6, sk); Q(4, -21, 2, 6, sk); }
  else if (act === "garde") { Q(-8, -15, 4, 2, sh); Q(4, -15, 4, 2, sh); Q(-9, -16, 2, 2, "#ffd84a"); Q(7, -16, 2, 2, "#ffd84a"); }
  else { const sw = run ? step : 0; Q(-6, -15 + bend + sw, 2, 5, sh); Q(4, -15 + bend - sw, 2, 5, sh); Q(-6, -10 + bend + sw, 2, 1, sk); Q(4, -10 + bend - sw, 2, 1, sk); }
  const hy = -21 + bend * 2, ey = hy + 2 + bend;
  Q(-3, hy, 6, 6, sk); Q(2, hy, 1, 6, sk2);
  if (hair) { Q(-3, hy - 1, 6, 2, hair); Q(-3, hy, 1, 3, hair); }
  if (c.cheveux === "r9") { Q(-2, hy - 1, 4, 1, "#1b1714"); Q(-1, hy, 2, 1, "#1b1714"); }
  if (c.cheveux === "crete") { Q(-1, hy - 3, 2, 4, "#d9b45a"); Q(-3, hy, 2, 2, "rgba(120,90,40,0.35)"); }
  if (c.cheveux === "bonnet") { Q(-3, hy - 2, 6, 3, "#26304f"); Q(-3, hy + 1, 6, 1, "#4d5f96"); }
  if (c.cheveux === "serpents") for (let i = 0; i < 5; i++) { const w = Math.sin(ph * 0.4 + i) > 0 ? 1 : 0; Q(-4 + i * 2, hy - 3 - w, 1, 2, hair); Q(-4 + i * 2 + w, hy - 4 - w, 1, 1, "#e8d14a"); }
  if (cligne) { Q(-1, ey, 1, 0.5, "#111"); Q(1, ey, 1, 0.5, "#111"); } else { Q(-1 + regardeX * 0.5, ey, 1, 1, "#111"); Q(1 + regardeX * 0.5, ey, 1, 1, "#111"); }
  if (act === "celebre" || act === "saute" || (act === "dispute" && Math.sin(ph * 0.9 + dep) > -0.2)) Q(-1, hy + 4, 3, 1, "#7a2a2a");
}
function grosPlan(c, expr, u, parle = 0) {            // parle : 0 à 1, ouverture de la bouche quand le personnage dit la réplique
  // portrait 60 x 64 px au centre, ombré, bouche/yeux selon l'expression
  const w = pw(), secousse = (expr === "choc" || expr === "colere") && u < 0.35 ? Math.round(Math.sin(u * 70) * 3 * (1 - u / 0.35)) : 0;
  const cx = Math.round(w / 2) + secousse, top = (W > H ? 44 : 112) + Math.round(Math.sin(u * 2.4) * 1.3) - (parle > 0.5 ? 1 : 0);
  const oeil = expr === "determine" || expr === "colere" ? 0 : Math.round(Math.sin(u * 1.3 + 0.6) * 1.6);      // le regard se déplace un peu
  const [sk, sk2] = PALS.peau[c.peau] || PALS.peau.mate, hair = c.cheveux in PALS.cheveux ? PALS.cheveux[c.cheveux] : PALS.cheveux.noir;
  const sh = c.maillot || "#e6403c";
  P(cx - 40, top + 70, 80, 60, sh); P(cx - 46, top + 76, 92, 54, sh); P(cx - 46, top + 76, 6, 54, "rgba(0,0,0,0.18)"); P(cx + 40, top + 76, 6, 54, "rgba(0,0,0,0.25)");
  P(cx - 14, top + 66, 28, 6, "#f4f4f4"); P(cx - 8, top + 70, 16, 8, sk2); P(cx - 4, top + 78, 8, 4, sk2);
  if (c.numero !== false) { P(cx + 18, top + 90, 3, 10, "#ffffff"); P(cx + 23, top + 90, 6, 3, "#ffffff"); P(cx + 26, top + 90, 3, 10, "#ffffff"); P(cx + 23, top + 97, 6, 3, "#ffffff"); }
  P(cx - 12, top + 52, 24, 16, sk2);
  P(cx - 26, top, 52, 58, sk); P(cx + 14, top, 12, 58, sk2);
  P(cx - 30, top + 22, 6, 12, sk2); P(cx + 24, top + 22, 6, 12, sk2);
  if (hair) { P(cx - 28, top - 8, 56, 14, hair); for (let i = 0; i < 14; i++) P(cx - 28 + i * 4, top - 11 + (i % 2) * 2, 4, 4, hair); P(cx - 28, top + 4, 6, 14, hair); P(cx + 22, top + 4, 6, 14, hair); }
  if (c.cheveux === "r9") { for (let i = 0; i < 9; i++) P(cx - 16 + i, top - 2 + i, 32 - i * 2, 1, "#1b1714"); P(cx - 16, top - 4, 32, 3, "#1b1714"); P(cx - 26, top, 8, 10, "rgba(20,16,14,0.18)"); P(cx + 18, top, 8, 10, "rgba(20,16,14,0.18)"); }
  if (c.cheveux === "crete") { P(cx - 6, top - 22, 12, 28, "#d9b45a"); for (let i = 0; i < 3; i++) P(cx - 6 + i * 4, top - 26 - (i % 2) * 3, 4, 6, "#e8c878"); P(cx - 26, top, 18, 10, "rgba(110,80,35,0.35)"); P(cx + 8, top, 18, 10, "rgba(110,80,35,0.35)"); }
  if (c.cheveux === "bonnet") { P(cx - 29, top - 14, 58, 20, "#26304f"); P(cx - 30, top + 4, 60, 8, "#4d5f96"); for (let i = 0; i < 10; i++) P(cx - 28 + i * 6, top + 5, 2, 6, "#3b4a78"); }
  if (c.barbe) for (let y = top + 38; y < top + 58; y++) for (let x = cx - 24; x < cx + 24; x++) if ((x + y) % 2 === 0) P(x, y, 1, 1, hair || "#1b1714");
  const blink = ((u + 2.2) % 3.1) < 0.12;      // jamais les yeux fermés sur la 1re image d'un visage
  const ey = top + 24;
  const brow = { choc: -4, triste: 2, colere: 3, determine: 2, pleure: 1 }[expr] ?? 0;
  P(cx - 18, ey - 7 + (expr === "colere" ? 1 : 0) + Math.min(0, brow), 12, 3, hair || "#3a2a20"); P(cx + 6, ey - 7 + (expr === "colere" ? 1 : 0) + Math.min(0, brow), 12, 3, hair || "#3a2a20");
  if (expr === "triste" || expr === "pleure") { P(cx - 18, ey - 5, 3, 2, hair || "#3a2a20"); P(cx + 15, ey - 5, 3, 2, hair || "#3a2a20"); }
  if (!blink) { const eh = expr === "choc" ? 7 : 5; P(cx - 16, ey, 8, eh, "#ffffff"); P(cx + 8, ey, 8, eh, "#ffffff"); P(cx - 13 + oeil, ey + 1, 4, eh - 1, "#1b1714"); P(cx + 11 + oeil, ey + 1, 4, eh - 1, "#1b1714"); }
  else { P(cx - 16, ey + 3, 8, 1, "#1b1714"); P(cx + 8, ey + 3, 8, 1, "#1b1714"); }
  P(cx - 3, ey + 8, 5, 8, sk2);
  const my = top + 44;
  if (parle > 0.12) { const mh = 3 + Math.round(parle * 7), mw = 14 + Math.round(parle * 4); P(cx - mw / 2, my - 1, mw, mh, "#3a1414"); P(cx - mw / 2 + 2, my - 1, mw - 4, 2, "#ffffff"); if (mh > 6) P(cx - 4, my + mh - 4, 8, 2, "#c4524a"); }
  else if (expr === "sourire") { P(cx - 10, my, 20, 3, "#ffffff"); P(cx - 10, my + 3, 20, 2, "#7a2a2a"); P(cx - 12, my - 1, 2, 2, "#7a2a2a"); P(cx + 10, my - 1, 2, 2, "#7a2a2a"); }
  else if (expr === "choc") { P(cx - 5, my - 1, 10, 8, "#3a1414"); }
  else if (expr === "triste" || expr === "pleure") { P(cx - 8, my + 2, 16, 2, "#7a2a2a"); P(cx - 10, my + 4, 2, 2, "#7a2a2a"); P(cx + 8, my + 4, 2, 2, "#7a2a2a"); }
  else if (expr === "colere") { P(cx - 9, my + 1, 18, 3, "#7a2a2a"); }
  else { P(cx - 8, my + 1, 16, 2, "#7a2a2a"); }
  if (expr === "pleure") { const k = (u * 1.5) % 1; P(cx - 15, ey + 6 + k * 24, 2, 4, "#8fd3ff"); P(cx + 13, ey + 6 + ((k + 0.5) % 1) * 24, 2, 4, "#8fd3ff"); }
  if (expr === "choc") for (let i = 0; i < 6; i++) { P(cx - 50 + i * 2, top - 14 + i * 3, 2, 2, "#ffffff"); P(cx + 48 - i * 2, top - 14 + i * 3, 2, 2, "#ffffff"); }
}
function objetPx(type, x, y, u) {                       // accessoires des histoires : on doit VOIR le gag
  if (type === "sandwich") { P(x - 9, y - 31, 18, 5, "#d9a25a"); P(x - 8, y - 32, 16, 1, "#e8bd7c"); P(x - 10, y - 26, 20, 2, "#5fbf4a"); P(x - 9, y - 24, 18, 2, "#e4574a"); P(x - 9, y - 22, 18, 4, "#c98f48"); }
  else if (type === "bouteille") { P(x - 4, y - 34, 8, 20, "#7fd0ff"); P(x - 2, y - 38, 4, 4, "#ffffff"); P(x - 4, y - 30, 8, 9, "#ffffff"); for (let i = 0; i < 3; i++) P(x - 3, y - 28 + i * 3, 6, 1, "#333333"); }
  else if (type === "ecran") { P(x - 1, y - 20, 3, 20, "#2a2f3c"); P(x - 15, y - 44, 30, 24, "#11151f"); P(x - 13, y - 42, 26, 20, Math.floor(u * 3) % 2 ? "#2f9d3a" : "#3bb547"); P(x - 13, y - 33, 26, 1, "#ffffff"); P(x - 3, y - 38, 3, 6, "#ffffff"); P(x + 4, y - 36, 3, 6, "#e0423a"); }
  else if (type === "papier") { P(x - 11, y - 34, 22, 28, "#f4efdc"); P(x + 5, y - 34, 6, 6, "#d8d0b4"); for (let i = 0; i < 5; i++) P(x - 8, y - 28 + i * 4, 11 + (i * 5) % 6, 1, "#4a4f63"); }
  else if (type === "telephone") { const v = Math.sin(u * 40) > 0 && u % 1.2 < 0.6 ? 1 : 0; P(x - 6 + v, y - 36, 12, 24, "#1d212c"); P(x - 5 + v, y - 34, 10, 18, u % 1.2 < 0.6 ? "#7ff0b0" : "#2f8f62"); if (u % 1.2 < 0.6) { P(x - 12, y - 32, 2, 2, "#ffffff"); P(x - 14, y - 26, 2, 2, "#ffffff"); P(x + 11, y - 32, 2, 2, "#ffffff"); P(x + 13, y - 26, 2, 2, "#ffffff"); } }
  else if (type === "jaune" || type === "rouge") { P(x - 8, y - 38, 16, 24, type === "jaune" ? "#ffd91a" : "#e3262f"); P(x - 8, y - 38, 16, 2, "rgba(255,255,255,0.5)"); P(x - 3, y - 14, 6, 6, "#c98f62"); }
  else if (type === "tondeuse") { const v = Math.floor(u * 30) % 2; P(x - 5 + v, y - 30, 10, 22, "#30364a"); P(x - 6 + v, y - 35, 12, 5, "#d5dbe8"); P(x - 1 + v, y - 24, 2, 6, "#e3262f"); }
  else if (type === "chaussure") { P(x - 14, y - 12, 26, 8, "#15171f"); P(x - 14, y - 20, 11, 9, "#15171f"); P(x + 8, y - 9, 7, 5, "#15171f"); P(x - 14, y - 4, 29, 2, "#e9e2c8"); for (let i = 0; i < 4; i++) P(x - 11 + i * 7, y - 2, 3, 3, "#8c93a6"); const k = u % 1 < 0.5 ? 1 : 0; for (let i = 0; i < 3; i++) P(x - 4 + i * 4, y - 14 - k, 3, 1, "#ffffff"); P(x - 6 - k, y - 17, 3, 3, "#ffffff"); P(x + 1 + k, y - 18, 3, 3, "#ffffff"); }
  else if (type === "manche3" || type === "manche2") { P(x - 13, y - 42, 26, 40, "#ff7a1a"); P(x - 13, y - 42, 4, 40, "rgba(0,0,0,0.15)"); P(x - 13, y - 4, 26, 3, "#15171f"); const n = type === "manche3" ? 3 : 2; for (let i = 0; i < n; i++) P(x - (n * 6 - 3) / 2 + i * 6, y - 42, 3, 38, "#15171f"); }
  else if (type === "chien") {                            // colley noir et blanc : queue qui remue, truffe au sol une fois sur deux
    const q = Math.floor(u * 9) % 2, b = u % 1.6 > 0.8 ? 3 : 0;
    P(x - 11, y - 14, 20, 8, "#1b1714"); P(x - 11, y - 8, 20, 2, "#f4f4f4"); P(x + 4, y - 15, 5, 9, "#f4f4f4");
    for (const k of [-10, -5, 3, 7]) P(x + k, y - 7, 2, 7, "#f4f4f4");
    P(x - 15, y - 18 - q * 2, 5, 2, "#1b1714"); P(x - 16, y - 20 - q * 2, 2, 3, "#f4f4f4");
    P(x + 7, y - 22 + b, 9, 9, "#1b1714"); P(x + 11, y - 22 + b, 2, 9, "#f4f4f4"); P(x + 15, y - 17 + b, 5, 4, "#f4f4f4"); P(x + 19, y - 17 + b, 2, 2, "#111111");
    P(x + 7, y - 25 + b, 3, 4, "#1b1714"); P(x + 13, y - 20 + b, 1, 2, "#ffffff"); P(x + 6, y - 13 + b, 4, 2, "#e3262f");
  }
  else if (type === "trophee") {                         // coupe dorée inventée (aucun trophée réel copié), reflet qui passe
    const r = Math.floor(u * 6) % 10;
    P(x - 8, y - 34, 16, 13, "#f2c230"); P(x - 6, y - 21, 12, 3, "#d9a51f"); P(x - 2, y - 18, 4, 8, "#d9a51f"); P(x - 7, y - 10, 14, 3, "#f2c230"); P(x - 9, y - 7, 18, 6, "#2f6b4a");
    P(x - 13, y - 32, 5, 2, "#f2c230"); P(x - 13, y - 32, 2, 8, "#f2c230"); P(x - 11, y - 25, 3, 2, "#f2c230"); P(x + 8, y - 32, 5, 2, "#f2c230"); P(x + 11, y - 32, 2, 8, "#f2c230"); P(x + 8, y - 25, 3, 2, "#f2c230");
    if (r < 7) P(x - 7 + r * 2, y - 33, 2, 11, "#fff3b8");
  }
  else if (type === "serviette") {                       // serviette en papier, écrite au stylo bleu
    P(x - 15, y - 36, 30, 30, "#ffffff"); P(x - 15, y - 36, 30, 1, "#d5dbe8"); P(x - 15, y - 7, 30, 1, "#d5dbe8"); P(x, y - 36, 1, 30, "#e6eaf2"); P(x - 15, y - 21, 30, 1, "#e6eaf2");
    for (let i = 0; i < 4; i++) P(x - 11, y - 31 + i * 5, [20, 16, 21, 12][i], 1, "#2a56b0"); P(x + 2, y - 11, 9, 1, "#2a56b0"); P(x + 5, y - 13, 1, 4, "#2a56b0");
  }
  else if (type === "ketchup") { P(x - 5, y - 26, 10, 22, "#d8262c"); P(x - 4, y - 30, 8, 4, "#b81d22"); P(x - 1, y - 35, 3, 5, "#ffffff"); P(x - 5, y - 20, 10, 8, "#ffffff"); P(x - 3, y - 17, 6, 2, "#d8262c"); P(x + 3, y - 26, 2, 22, "rgba(0,0,0,0.18)"); }
  else if (type === "piece") {                           // pièce lancée : monte, tourne, retombe
    const k = Math.min(1, u / 1.4), h = Math.sin(Math.PI * k) * 46, l = [12, 8, 3, 8][Math.floor(u * 14) % 4];
    P(x - l / 2, y - 30 - h, l, 12, "#f2c230"); if (l > 5) P(x - l / 2 + 2, y - 28 - h, l - 4, 8, "#ffe27a");
  }
  else if (type === "voiture") { P(x - 24, y - 16, 48, 11, "#3fb950"); P(x - 14, y - 26, 27, 10, "#3fb950"); P(x - 11, y - 24, 10, 8, "#bfe6ff"); P(x + 1, y - 24, 9, 8, "#bfe6ff"); P(x + 20, y - 14, 4, 4, "#fff3b8"); P(x - 24, y - 14, 3, 4, "#e3262f"); for (const k of [-15, 9]) { P(x + k, y - 8, 9, 9, "#15171f"); P(x + k + 3, y - 5, 3, 3, "#9aa3b5"); } }
  else if (type === "banc") { P(x - 34, y - 14, 68, 5, "#a8763f"); P(x - 30, y - 9, 4, 10, "#6d4a26"); P(x + 26, y - 9, 4, 10, "#6d4a26"); }
}
// Lumière (28/12/2026) : les animations qui font des millions isolent un héros dans une seule lumière et changent de couleur à chaque scène ;
// celles qui font 5 000 vues sont éclairées partout pareil. [couleur du noir, force du noir, couleur de la lumière, force, voile de couleur, force]
const LUM = {
  nuit: ["6,8,34", 0.86, "200,225,255", 0.40, "120,130,235", 0.30], rouge: ["34,3,8", 0.86, "255,190,150", 0.42, "235,80,80", 0.42], froid: ["5,16,40", 0.84, "185,225,255", 0.34, "95,150,225", 0.40],
  or: ["48,20,4", 0.66, "255,236,170", 0.52, "255,190,95", 0.42], violet: ["24,6,44", 0.84, "255,205,245", 0.38, "185,105,225", 0.40], jour: ["8,14,34", 0.60, "255,252,230", 0.34, "255,246,220", 0.05],
};
function lumiereDe(p, idx) {
  if (p.lumiere) return p.lumiere;
  const n = plans.length, e = (p.gros_plan || {}).expression, A = (p.personnages || []).map((q) => q.action);
  if (idx >= n - 1) return e === "triste" || e === "pleure" ? "froid" : "or";                       // la fin s'éclaire
  if (e) return { choc: "rouge", colere: "rouge", triste: "froid", pleure: "froid", sourire: "or", determine: "violet" }[e] || "nuit";
  if (A.length && A.every((x) => x === "triste" || x === "tombe")) return "froid";
  if ((p.objets || []).some((o) => o.type === "rouge")) return "rouge";
  if (A.includes("celebre") && !A.includes("triste")) return "or";
  if (p.ballon && p.ballon.a === "but") return "nuit";
  return ["nuit", "violet", "jour", "froid", "or"][idx % 5];                                      // 1re image : la nuit et un projecteur
}
// Peinte sur le décor, AVANT les personnages : le fond s'assombrit et se colore, le héros garde ses couleurs et se détache.
function eclaire(p, u, d, idx) {
  const [n, fn, l, fl, v, fv] = LUM[lumiereDe(p, idx)] || LUM.nuit, stars = (p.personnages || []).filter((q) => (q.taille || 2) >= 1.8), w = pw(), h = ph(), large = W > H;
  const L = (stars.length ? stars : p.personnages || []).concat((p.objets || []).map((o) => ({ x: o.x, prof: o.prof, taille: 2 }))), k = ease(clamp(u / Math.max(0.4, d * 0.8), 0, 1));
  let cx = w / 2, cy = h * (large ? 0.5 : 0.46), rx = w * (large ? 0.3 : 0.5);
  if (!p.gros_plan && L.length) {
    const X = L.map((q) => lerp(q.x ?? 0.5, q.vers ?? q.x ?? 0.5, k)), Y = L.map((q) => Math.round(h * 0.58) + 12 + (q.prof ?? 0.5) * PRF() - 8 * (q.taille || 2));
    cx = (Math.min(...X) + Math.max(...X)) / 2 * w; cy = (Math.min(...Y) + Math.max(...Y)) / 2; rx = Math.max(w * (large ? 0.16 : 0.3), (Math.max(...X) - Math.min(...X)) / 2 * w + w * (large ? 0.1 : 0.2));
  }
  const R = rx * (1 + 0.02 * Math.sin(u * 2.1));
  px.save();
  px.globalCompositeOperation = "multiply"; px.fillStyle = `rgba(${v},${fv + 0.3})`; px.fillRect(0, 0, w, h);
  px.globalCompositeOperation = "source-over"; px.translate(cx, cy); px.scale(1, large ? 0.8 : 0.72);
  let g = px.createRadialGradient(0, 0, R * 0.5, 0, 0, R * 2.1); g.addColorStop(0, `rgba(${n},0)`); g.addColorStop(0.5, `rgba(${n},${fn * 0.6})`); g.addColorStop(1, `rgba(${n},${fn})`);
  px.fillStyle = g; px.fillRect(-w * 2, -h * 3, w * 4, h * 6);
  px.globalCompositeOperation = "soft-light"; g = px.createRadialGradient(0, 0, 0, 0, 0, R * 1.3); g.addColorStop(0, `rgba(${l},${Math.min(1, fl * 2)})`); g.addColorStop(1, `rgba(${l},0)`); px.fillStyle = g; px.fillRect(-w * 2, -h * 3, w * 4, h * 6);
  px.restore();
  if (!p.gros_plan) {                                     // deux faisceaux de projecteur, du haut vers le héros
    px.save(); px.globalCompositeOperation = "screen"; const fx = /stade|tunnel|pluie/.test(p.decor || "") ? 0.6 : 0.22, f = px.createLinearGradient(0, 0, 0, cy); f.addColorStop(0, `rgba(${l},${fl * fx})`); f.addColorStop(1, `rgba(${l},${fl * fx * 0.2})`); px.fillStyle = f;
    for (const o of [-1, 1]) { const x0 = cx + o * w * 0.34; px.beginPath(); px.moveTo(x0 - 3, 0); px.lineTo(x0 + 3, 0); px.lineTo(cx + R * 0.75, cy); px.lineTo(cx - R * 0.75, cy); px.fill(); } px.restore();
  }
}
function drawPixel(p, u, d, t, idx) {
  const w = pw(), h = ph(), G = Math.round(h * 0.58);
  px.imageSmoothingEnabled = false;
  px.clearRect(0, 0, w, h);
  decor(p.decor || "quartier", t, (cfg.seed || 1) + idx * 7);
  if (p.gros_plan) {
    if (!cfg.lumiere) { px.fillStyle = "rgba(10,12,20,0.35)"; px.fillRect(0, 0, w, h); }
    if (cfg.lumiere) eclaire(p, u, d, idx);
    // réplique entre guillemets : la bouche suit les mots de la voix
    let parle = 0;
    if (/^["“]/.test(p.texte || "")) { const m = (cfg.words || []).find((x) => t >= x.s && t < x.e); if (m) { const k = (t - m.s) / Math.max(0.08, m.e - m.s); parle = Math.abs(Math.sin(Math.PI * k * Math.max(1, Math.round((m.w || "").length / 4)))) * 0.9 + 0.1; } }
    grosPlan(p.gros_plan.perso || {}, p.gros_plan.expression || "neutre", u, parle);
  } else {
    const goal = p.but;                               // {x: 0..1, taille}
    const rim = goal && BASKET ? hoopPx(goal.x * w, G + 12, goal.taille || 1, p.ballon && p.ballon.a === "but" && u > (p.ballon.t ?? 0.35) * d + 0.6 ? Math.round(Math.sin(u * 30)) : 0) : 0;
    if (goal && !BASKET) goalPx(goal.x * w, G + 10, 56 * (goal.taille || 1), 30 * (goal.taille || 1), p._goalHit && u > p._goalHit ? Math.round(Math.sin(u * 30)) : 0);
    if (cfg.lumiere) eclaire(p, u, d, idx);
    // frappe : à la 1re image de la vidéo le ballon part tout de suite (la moitié des gens décident avant 1 s)
    const tb = p.ballon ? (p.coupe ? 0.03 : idx === 0 ? Math.min(p.ballon.t ?? 0.35, 0.05) : p.ballon.t ?? 0.35) * d : 0, vise = p.ballon && p.ballon.a === "but" && goal && !BASKET;
    const garde = vise && (p.personnages || []).some((q) => q.action === "tombe" || q.action === "garde");
    for (const c of [...(p.personnages || [])].sort((a, b) => (a.prof ?? 0.5) - (b.prof ?? 0.5))) {
      const plongeon = vise && c.action === "tombe" && c.vers != null && Math.abs(c.vers - c.x) > 0.02;       // le gardien part avec le tir, pas avant
      const k = plongeon ? ease(clamp((u - tb - 0.05) / 0.5, 0, 1)) : ease(clamp(u / Math.max(0.4, d * 0.8), 0, 1));
      const x = lerp(c.x ?? 0.5, c.vers ?? c.x ?? 0.5, k) * w, y = G + 12 + (c.prof ?? 0.5) * PRF();
      const bouge = c.vers != null && Math.abs(c.vers - c.x) > 0.02;
      const plonge = bouge && c.action === "tombe" && k > 0.12;                                  // vrai plongeon : corps à l'horizontale, bras tendus vers le ballon
      let act = plonge ? (c.vers > c.x ? "plongeD" : "plongeG") : bouge && k < 1 ? "court" : (c.action || "debout");
      if (plongeon && !plonge) act = "garde";
      if (vise && act === "tir") act = u < tb - 0.02 ? "arme" : u > tb + (p.ballon.duree ?? 0.6) + 0.25 ? (garde ? "celebre" : "debout") : "tir";      // arme, frappe, fête
      if (vise && act === "tombe" && !bouge) { act = u < tb ? "garde" : u < tb + 0.55 ? "plongeG" : "tombe"; if (act === "plongeG") c.gants = c.gants ?? true; }
      if (plonge) c.gants = c.gants ?? (!!goal || c.id === "dave");      // tacle glissé : mains nues
      personnage(c, Math.round(x), Math.round(y - (plonge ? Math.sin(Math.PI * clamp((k - 0.12) / 0.88, 0, 1)) * 13 * (c.taille || 2) / 2 : 0)), act, u * 14, c.taille || 2);
    }
    for (const o of p.objets || []) {                  // taille 2, 3… : accessoire montré en grand
      const ox = Math.round((o.x ?? 0.5) * w), oy = G + 12 + Math.round((o.prof ?? 0.55) * PRF()), k = o.taille || 1;
      px.save(); px.translate(ox, oy); px.scale(k, k); objetPx(o.type, 0, 0, u); px.restore();
    }
    if (p.ballon) {
      const b = p.ballon, t0 = tb, k = ease((u - t0) / Math.max(0.25, b.duree ?? 0.6));
      const a = [b.de?.[0] ?? 0.5, b.de?.[1] ?? 0.7];
      const to = b.a === "but" && goal ? [goal.x, -0.08] : (b.a || a);
      const bx = lerp(a[0], to[0], k) * w, by = (G + 12 + lerp(a[1], to[1], k) * PRF() - 3) - Math.sin(Math.PI * k) * (b.lob ? 30 : 10);
      if (BASKET) {                                   // le ballon part des mains, monte en cloche et tombe dans l'arceau
        const y0 = G + 12 + a[1] * 100 - 30, y1 = b.a === "but" && goal ? rim : G + 12 + to[1] * 100 - 26;
        const yb = lerp(y0, y1, k) - Math.sin(Math.PI * k) * (b.a === "but" ? 42 : 12) + (b.a === "but" && k >= 1 ? Math.min(40, (u - t0 - 0.6) * 90) : 0);
        P(bx - 3, yb - 3, 6, 6, "#ff8a2b"); P(bx - 3, yb, 6, 1, "#7a3410"); P(bx, yb - 3, 1, 6, "#7a3410");
      } else {                                      // ballon assez gros pour un téléphone, avec une traînée quand il file
        const pos = (q) => [lerp(a[0], to[0], q) * w, (G + 12 + lerp(a[1], to[1], q) * PRF() - 3) - Math.sin(Math.PI * q) * (b.lob ? 30 : 10)];
        if (k > 0.02 && k < 0.98) for (let i = 4; i >= 1; i--) { const q = k - i * 0.07; if (q > 0) { const [tx, ty] = pos(q); P(tx - 2, ty - 2, 4, 4, `rgba(255,255,255,${0.42 - i * 0.08})`); } }
        const R = Math.round(4 - k * (b.a === "but" ? 1.4 : 0)); P(bx - R, by - R + 1, R * 2, R * 2 - 2, "#ffffff"); P(bx - R + 1, by - R, R * 2 - 2, R * 2, "#ffffff");
        P(bx - 1, by - 1, 2, 2, "#22252e"); if (R > 3) { P(bx - 3, by - 2, 1, 2, "#22252e"); P(bx + 2, by, 1, 2, "#22252e"); }
      }
    }
  }
  ctx.save(); ctx.imageSmoothingEnabled = false; ctx.drawImage(pc, 0, 0, w, h, 0, 0, W, H);
  if (cfg.ambiance === "doree") {                     // Instagram : lumière de fin de journée, image plus soignée que la version de base
    const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "rgba(255,120,60,0.55)"); g.addColorStop(0.45, "rgba(255,170,90,0.28)"); g.addColorStop(1, "rgba(70,40,130,0.42)");
    ctx.globalCompositeOperation = "soft-light"; ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    const h2 = ctx.createRadialGradient(W * 0.8, H * 0.2, 40, W * 0.8, H * 0.2, W * 1.1); h2.addColorStop(0, "rgba(255,200,120,0.34)"); h2.addColorStop(1, "rgba(255,200,120,0)");
    ctx.globalCompositeOperation = "screen"; ctx.fillStyle = h2; ctx.fillRect(0, 0, W, H);
  }
  ctx.restore();
  if (p.ecran) {
    const k = back(u / 0.35), e = p.ecran, y0 = H * 0.34 + (1 - k) * 240;
    ctx.save(); ctx.fillStyle = "rgba(8,10,16,0.5)"; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#14171f"; ctx.shadowColor = "rgba(0,0,0,0.6)"; ctx.shadowBlur = 40; rr(ctx, W * 0.12, y0, W * 0.76, 430, 30); ctx.fill();
    ctx.shadowBlur = 0; ctx.fillStyle = "#1f2430"; rr(ctx, W * 0.15, y0 + 30, W * 0.7, 150, 18); ctx.fill();
    ctx.fillStyle = "#3fe0c5"; ctx.fillRect(W * 0.15 + 30, y0 + 140, (W * 0.7 - 60) * clamp(u / Math.max(0.6, d * 0.6), 0, 1), 8); ctx.restore();
    const v = parseFloat(String(e.grand).replace(/[^0-9.]/g, "")), suf = String(e.grand).replace(/[0-9.,]/g, "");
    const shown = isNaN(v) ? e.grand : (Math.round(v * ease(u / Math.max(0.6, d * 0.6)) * 10) / 10).toString().replace(/\.0$/, "") + suf;
    ctx.save(); ctx.textAlign = "left"; ctx.fillStyle = "#ffffff"; ctx.font = `110px Anton`; ctx.fillText(shown, W * 0.17, y0 + 300);
    ctx.font = `800 34px InterX`; ctx.fillStyle = "#9aa3b5"; ctx.fillText((e.petit || "").toUpperCase(), W * 0.17, y0 + 350);
    if (e.legende) { ctx.fillStyle = "#e9eefc"; ctx.font = `800 30px InterX`; ctx.fillText(e.legende.toUpperCase().slice(0, 34), W * 0.17, y0 + 400); }
    ctx.restore();
  }
}

// ================================================================== plans communs
function drawTexte(p, u, d) {                         // carton plein écran : « 2 YEARS LATER. »
  const look = cfg.look;
  ctx.fillStyle = look === "tableau" ? "#071114" : look === "pixel" ? "#12152a" : "#060405"; ctx.fillRect(0, 0, W, H);
  if (look === "pixel" && cfg.sport !== "basket") {      // un carton immobile fait partir les gens (28/12/2026) : le match continue derrière le texte
    const j = (id, x, vers, m, s, prof) => ({ id, x, vers, prof, action: "court", maillot: m, short: s, peau: "mate", cheveux: "noir", taille: 2 });
    drawPixel({ type: "pixel", decor: "stade_nuit", texte: "", personnages: [j("t1", -0.1, 0.75, "#c4202e", "#f4f0e6", 0.35), j("t2", 1.1, 0.3, "#2a56b0", "#f4f0e6", 0.62), j("t3", 0.05, 0.95, "#c4202e", "#f4f0e6", 0.9)] }, u, d, p.s + u, 0);
    ctx.fillStyle = "rgba(8,10,20,0.62)"; ctx.fillRect(0, 0, W, H);
  } else if (look === "pixel") { const r = rng(9); for (let i = 0; i < 90; i++) { ctx.fillStyle = `rgba(255,220,120,${0.2 + r() * 0.5})`; ctx.fillRect(Math.floor(r() * W / 6) * 6, Math.floor(r() * H / 6) * 6, 6, 6); } }
  const lines = p.lignes || [p.texte_ecran || ""];
  ctx.save(); ctx.textAlign = "center"; ctx.textBaseline = "middle";
  let size = p.taille || 150;
  ctx.font = `${size}px Anton`;                       // la ligne la plus longue tient dans l'écran, même au pic du rebond
  { const mw = Math.max(1, ...lines.map((l) => segs(l.toUpperCase()).reduce((n, q) => n + ctx.measureText(q.t).width, 0))); if (mw > W * 0.84) size = Math.floor(size * W * 0.84 / mw); }
  lines.forEach((ln, i) => {
    const k = back((u - i * 0.25) / 0.35); if (k <= 0) return;
    ctx.save(); ctx.translate(W / 2, H * 0.42 + (i - (lines.length - 1) / 2) * size * 1.05); ctx.scale(k, k);
    ctx.font = `${size}px Anton`;
    const sg = segs(ln.toUpperCase()); const tw = sg.reduce((n, s) => n + ctx.measureText(s.t).width, 0); let x = -tw / 2;
    for (const s of sg) {
      const col = s.a ? (look === "tableau" ? ACC : look === "pixel" ? "#ffcf4a" : "#ff2e4d") : "#ffffff";
      ctx.fillStyle = col; ctx.shadowColor = col; ctx.shadowBlur = s.a ? 40 : 10; ctx.textAlign = "left"; ctx.fillText(s.t, x, 0); x += ctx.measureText(s.t).width;
    }
    ctx.restore();
  });
  ctx.restore();
}
function drawCartes(p, u, d) {                        // fiches empilées : « FINAL · 2031 — WON 1-0 »
  if (cfg.look === "pixel") { ctx.fillStyle = "#0e111c"; ctx.fillRect(0, 0, W, H); } else if (cfg.look === "neon") drawNeonBg(u, d); else drawPitchBg(0);
  (p.cartes || []).forEach((c, i) => {
    const k = back((u - i * Math.min(0.6, d / 4)) / 0.35); if (k <= 0) return;
    const y = H * (cfg.look === "tableau" ? 0.2 : 0.33) + i * 200;
    ctx.save(); ctx.translate(W / 2, y + 80); ctx.scale(k, k); ctx.translate(-W / 2, -(y + 80));
    ctx.fillStyle = "#151a26"; rr(ctx, W * 0.12, y, W * 0.76, 170, 14); ctx.fill();
    ctx.fillStyle = "#ffcf4a"; ctx.fillRect(W * 0.12, y, 8, 170);
    ctx.font = `800 28px InterX`; ctx.fillStyle = "#9aa3b5"; ctx.textAlign = "left"; ctx.fillText((c.haut || "").toUpperCase(), W * 0.16, y + 46);
    ctx.textAlign = "right"; ctx.fillStyle = "#ffcf4a"; ctx.fillText((c.coin || "").toUpperCase(), W * 0.85, y + 46);
    ctx.textAlign = "left"; ctx.font = `86px Anton`; ctx.fillStyle = "#ffffff"; ctx.fillText((c.grand || "").toUpperCase(), W * 0.16, y + 140);
    ctx.restore();
  });
}
// Compteur « 3 cas » : les ronds se remplissent, le dernier reste « ? » jusqu'à ce qu'il arrive (on veut le voir).
function drawCompteur(t, idx) {
  const n = cfg.compteur | 0; if (n < 2) return;
  let k = 0, t0 = 0; for (let i = 0; i <= idx; i++) { const e = cfg.plans[i].etape | 0; if (e > k) { k = e; t0 = cfg.plans[i].s; } }
  const col = cfg.look === "tableau" ? ACC : cfg.look === "neon" ? "#ff2e4d" : "#ffcf4a", R = 34, pas = 112, y = H * 0.085, x0 = W / 2 - (n - 1) * pas / 2;
  ctx.save(); ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.lineWidth = 6;
  ctx.fillStyle = "rgba(6,8,16,0.72)"; ctx.beginPath(); ctx.roundRect(x0 - R - 26, y - R - 18, (n - 1) * pas + 2 * R + 52, 2 * R + 36, R + 18); ctx.fill();
  for (let i = 1; i <= n; i++) {
    const x = x0 + (i - 1) * pas, plein = i <= k, neuf = i === k ? 1 + 0.45 * Math.max(0, 1 - (t - t0) / 0.3) : 1;
    if (i < n) { ctx.strokeStyle = i < k ? col : "rgba(255,255,255,0.25)"; ctx.beginPath(); ctx.moveTo(x + R + 6, y); ctx.lineTo(x + pas - R - 6, y); ctx.stroke(); }
    ctx.beginPath(); ctx.arc(x, y, R * neuf, 0, 7); ctx.fillStyle = plein ? col : "rgba(20,24,38,0.95)"; ctx.fill();
    ctx.strokeStyle = plein ? "#fff" : "rgba(255,255,255,0.45)"; ctx.stroke();
    ctx.font = `${Math.floor(42 * neuf)}px Anton`; ctx.fillStyle = plein ? (cfg.look === "neon" ? "#fff" : "#0a0d16") : "rgba(255,255,255,0.75)";
    ctx.fillText(!plein && i === n ? "?" : String(i), x, y + 3);
  }
  ctx.restore();
}
// Triple accroche : trois textes l'un après l'autre (situation, choc, raison de rester), chacun frappe à son arrivée.
function etapeAccroche(t) {
  const a = cfg.accroche; if (!a || t > (a.duree || 2.2)) return null;
  if (a.coups) { const L = a.coups, i = Math.max(0, L.filter((x) => x[0] <= t + 1e-6).length - 1); return { fort: true, i, t: t - L[i][0], a: { petit: "", grand: L[i][1], duree: (L[i + 1] ? L[i + 1][0] : a.duree) - L[i][0], net: 1, col: ["#ffffff", "#ffcf4a", "#4dffd2"][i] } }; }
  if (a.relance) return t >= a.relance ? { i: 2, t: t - a.relance, a: { petit: "", grand: a.rester, duree: a.duree - a.relance, col: "#4dffd2" } } : { i: 0, t, a: { ...a, duree: a.relance, net: 1 } };
  return { i: 0, t, a };
}
function drawAccroche(t) {
  const T0 = t, E = etapeAccroche(t); if (!E) return;
  const { a, fort } = E; t = E.t;
  const k = 1 + (fort ? 0.3 : 0.1) * Math.max(0, 1 - t / (fort ? 0.14 : 0.3)), out = a.net ? 1 : clamp(((a.duree || 2.2) - t) / 0.25, 0, 1);
  ctx.save(); ctx.globalAlpha = out; ctx.textAlign = "center";
  if (cfg.look === "tableau") {
    spaced((a.petit || "").toUpperCase(), W / 2, H * 0.19, 30, "#cfe", null, "center", 0.22);
    ctx.translate(W / 2, H * 0.245); ctx.scale(k, k);
    ctx.font = `128px Anton`; { const w0 = ctx.measureText((a.grand || "").toUpperCase()).width, mx = W * 0.86; if (w0 > mx) ctx.font = `${Math.floor(128 * mx / w0)}px Anton`; } ctx.fillStyle = ACC; ctx.shadowColor = ACC; ctx.shadowBlur = 30; ctx.textBaseline = "middle"; ctx.fillText((a.grand || "").toUpperCase(), 0, 0);
  } else {
    ctx.translate(W / 2, H * (cfg.look === "neon" && cfg.style_neon !== "ancien" ? 0.215 : cfg.look === "pixel" && (plans.find((p) => T0 < p.e) || {}).gros_plan ? 0.225 : 0.36)); ctx.scale(k, k);      // visage en gros : le titre passe au-dessus des cheveux
    ctx.textBaseline = "middle";
    ctx.font = `50px "Archivo Black"`; ctx.fillStyle = "#fff"; ctx.shadowColor = "rgba(0,0,0,0.9)"; ctx.shadowBlur = 20;
    ctx.font = `150px Anton`;
    const lines = wrapWords(ctx, (a.grand || "").toUpperCase(), W * 0.9);
    ctx.font = `50px "Archivo Black"`; { const wp = ctx.measureText((a.petit || "").toUpperCase()).width; if (wp > W * 0.88) ctx.font = `${Math.floor(50 * W * 0.88 / wp)}px "Archivo Black"`; }
    ctx.fillText((a.petit || "").toUpperCase(), 0, -lines.length * 75 - 70);
    ctx.font = `150px Anton`; const stade = cfg.look === "neon" && cfg.style_neon !== "ancien", col = a.col || (cfg.look === "neon" && !stade ? "#ff2e4d" : "#ffcf4a"); ctx.fillStyle = col; ctx.shadowColor = col; ctx.shadowBlur = 30;
    const mw = Math.max(...lines.map((l) => ctx.measureText(l).width), 1); if (fort) { const mk = Math.min(1.3, W * 0.96 / Math.min(mw, W * 0.9)); if (k > mk) ctx.scale(mk / k, mk / k); } if (mw > W * 0.9) ctx.font = `${Math.floor(150 * W * 0.9 / mw)}px Anton`;
    if (cfg.look === "pixel" || stade) { ctx.shadowBlur = 0; ctx.lineJoin = "round"; ctx.lineWidth = 34; ctx.strokeStyle = "#0b0d16"; lines.forEach((l, i) => ctx.strokeText(l, 0, 10 + (i - (lines.length - 1) / 2) * 150)); }   // contour net : lisible sur le public
    lines.forEach((l, i) => ctx.fillText(l, 0, 10 + (i - (lines.length - 1) / 2) * 150));
  }
  ctx.restore();
}
function drawSigle(tSigle) {
  if (!cfg.sigle || (cfg.accroche && tSigle < (cfg.accroche.duree || 2.2) && cfg.look !== "tableau")) return;      // jamais sous le titre
  ctx.save(); ctx.globalAlpha = 0.75;
  spaced(cfg.sigle.toUpperCase(), 60, H * 0.165, 24, cfg.look === "tableau" ? ACC : "#ffffff", null, "left", 0.3);
  if (cfg.look === "tableau") { ctx.fillStyle = `rgba(${ACR},0.35)`; ctx.fillRect(60, H * 0.165 + 22, W - 120, 2); }
  ctx.restore();
}

// ================================================================== interface
function drawPlan(p, t, idx) {
  const u = t - p.s, d = Math.max(0.3, p.e - p.s);
  switch (p.type) {
    case "terrain": return drawTerrain(p, u, d, t);
    case "liste": return drawListe(p, u, d);
    case "scene": return drawNeon(p, u, d, t);
    case "pixel": return drawPixel(p, u, d, t, idx);
    case "cartes": return drawCartes(p, u, d);
    case "texte": return drawTexte(p, u, d);
    default: return cfg.look === "neon" ? drawNeon(p, u, d, t) : cfg.look === "pixel" ? drawPixel(p, u, d, t, idx) : drawTerrain(p, u, d, t);
  }
}
// Plans larges : les joueurs se rapprochent, la caméra peut serrer. Avant, la foule prenait la moitié de l'écran (28/12/2026).
function resserre(p) {
  if (!(p.type === "pixel" || p.type == null) || p.gros_plan || p.duel || p.serre) return;
  const G = (p.personnages || []).filter((q) => (q.taille || 2) >= 1.8); if (G.length < 2) return;
  const X = G.map((q) => q.x ?? 0.5).sort((a, b) => a - b), ec = Math.min(...X.slice(1).map((x, i) => x - X[i]).filter((e) => e > 0.03).concat(1));
  const f = clamp(0.135 / ec, 0.58, 1), m = (v) => Math.round((0.5 + (v - 0.5) * f) * 1000) / 1000;
  p.serre = f;
  for (const q of p.personnages) { if (q.x != null) q.x = m(q.x); if (q.vers != null) q.vers = m(q.vers); }
  for (const o of p.objets || []) if (o.x != null) o.x = m(o.x);
  if (p.but && p.but.x != null) p.but.x = m(p.but.x);
  if (p.ballon) { if (p.ballon.de) p.ballon.de = [m(p.ballon.de[0]), p.ballon.de[1]]; if (Array.isArray(p.ballon.a)) p.ballon.a = [m(p.ballon.a[0]), p.ballon.a[1]]; }
}
window.init = async (c) => {
  cfg = c; if (c.look === "pixel" && c.sport !== "basket") { c.plans = JSON.parse(JSON.stringify(c.plans)); c.plans.forEach(resserre); } BASKET = c.sport === "basket";
  if (BASKET) { ACC = "#ff9f45"; ACR = "255,159,69"; TEAM.A = ["#ff9f45", "#5a2a08"]; PL = 47; PW = 50; MID = [25, 23.5]; }
  W = c.W; H = c.H; canvas.width = W; canvas.height = H;
  plans = (c.plans || []).slice().sort((a, b) => a.s - b.s);
  words = c.words || [];
  pc = document.createElement("canvas"); pc.width = pw(); pc.height = ph(); px = pc.getContext("2d");
  snap = document.createElement("canvas"); snap.width = W; snap.height = H;
  if (c.look === "tableau") prepTableau();
  chunks = makeChunks(words);
  for (const f of ["Anton", "Archivo Black", "InterX", "InterS", "Serif"]) { try { await document.fonts.load(`40px "${f}"`); } catch (e) {} }
  try { await document.fonts.load(`800 40px InterX`); } catch (e) {}
  return true;
};
// Caméra des scènes pixel : jamais plus de ~1,5 s sur le même cadre (gros sur le héros, large, serré côté but).
// 1re image de la vidéo = le héros en gros, déjà en action : c'est elle qui décide si on reste ou si on balaie.
const t0plan = (p) => p.s || 0;
function piedsL(p, stars) {                             // film large : les pieds et les objets restent au-dessus des sous-titres
  const L = (stars.length ? stars : p.personnages || []).concat((p.objets || []).filter((o) => o.type !== "rien")), couche = stars.some((q) => q.action === "tombe");
  return (Math.round(ph() * 0.58) + 12 + Math.max(...L.map((q) => q.prof ?? 0.5)) * PRF()) / ph() * H + (couche ? H * 0.05 : 0);
}
function cadrePixel(p, u, d, idx) {
  if (p.gros_plan) {                                    // visage : lente avancée, puis coupe plus serrée à mi-plan s'il dure
    const serre = d > 2.2 && u > d * 0.52, v = serre ? u - d * 0.52 : u, z = (serre ? 1.32 : 1.03) + 0.045 * v / Math.max(0.6, d / 2) + 0.07 * Math.exp(-v * 12);
    if (W > H) return { z: 1 + (z - 1) * 0.7, cx: W / 2, cy: clamp(H * 0.5, H * 0.5 / z, H - H * 0.5 / z), an: 0.5 };
    return { z, cx: W / 2, cy: clamp(H * 0.455, H * 0.62 / z, H - H * 0.38 / z) };
  }
  if (p.gros_plan || p.ecran || !(p.type === "pixel" || p.type == null || !["texte", "cartes", "liste", "scene", "terrain"].includes(p.type))) return null;
  const c = (p.personnages || [])[0]; if (!c) return null;
  const AN = idx > 0 && !p.coupe && t0plan(p) > 1.4 ? 0.53 : 0.62;      // après le titre, l'action remonte au milieu : la foule passe sous le tiers de l'écran
  const n = Math.max(1, Math.round(d / (cfg.nerveux ? 0.85 : 1.5))), i = Math.min(n - 1, Math.floor(u / (d / n))), v = u - i * d / n, L = d / n;
  const k = ease(clamp(u / Math.max(0.4, d * 0.8), 0, 1)), x = lerp(c.x ?? 0.5, c.vers ?? c.x ?? 0.5, k) * W;
  const y = (Math.round(ph() * 0.58) + 12 + (c.prof ?? 0.5) * PRF() - 14 * (c.taille || 2)) / ph() * H;
  const zs = p.coupe ? [2.1] : idx === 0 ? [2.5, 1.5, 1.9] : [1.45, 2.05, 1.65], z = zs[i % 3] * (1 + 0.05 * v / L) + 0.10 * Math.exp(-v * 12);
  const objs = (p.objets || []).flatMap((o) => { const m = Math.max(0, (o.taille || 1) - 1) * 0.055 + (["chien", "serviette", "voiture"].includes(o.type) ? 0.07 : 0); return [(o.x ?? 0.5) - m, (o.x ?? 0.5) + m]; });
  const vedette = (p.objets || []).some((o) => (o.taille || 1) >= 1.8);      // accessoire au cœur de l'histoire : visible dès la 1re image
  const stars = (p.personnages || []).filter((q) => (q.taille || 2) >= 1.8);
  const tous = (stars.length ? stars : p.personnages || []).flatMap((q) => [q.x ?? 0.5, q.vers ?? q.x ?? 0.5]).concat(objs);
  if (W > H) {                                             // film large : cadres plus calmes, tout le monde à l'image, on resserre une fois sur le héros
    const o = [x / W].concat(p.serre_sur === "heros" ? [] : tous), A = Math.min(...o) - 0.1, B = Math.max(...o) + 0.1, zl = clamp(1 / Math.max(0.42, B - A), 1, 1.7) * (1 + 0.035 * u / Math.max(1, d)) * (n > 2 && i === n - 1 ? 1.18 : 1);
    return { z: zl, cx: clamp((A + B) / 2 * W, W / 2 / zl, W - W / 2 / zl), cy: clamp(piedsL(p, stars) - H * 0.27 / zl, H * 0.56 / zl, H - H * 0.44 / zl), an: 0.56 };
  }
  if (tous.length > 2 && !p.coupe && (idx > 0 || u > 1.4 || vedette)) {        // plusieurs personnages : personne n'est coupé par le cadre
    const a = Math.min(...tous) - 0.1, b = Math.max(...tous) + 0.1, zm = clamp(1 / Math.max(0.3, b - a), 1, (p.personnages || []).length > stars.length ? 1.4 : 2.05), zz = Math.min(z, zm);
    return { z: zz, cx: clamp((a + b) / 2 * W, W / 2 / zz, W - W / 2 / zz), cy: clamp(y, H * AN / zz, H - H * (1 - AN) / zz), an: AN };
  }
  if (p.duel && (p.personnages || [])[1]) {               // duel : les deux camps visibles dès la 1re image
    const a = c.x ?? 0.5, b = p.personnages[1].x ?? 0.5, zz = clamp(1 / (Math.abs(b - a) + 0.24), 1, 2.3) * (1 + 0.04 * v / L) + 0.08 * Math.exp(-v * 12);
    return { z: zz, cx: clamp((a + b) / 2 * W, W / 2 / zz, W - W / 2 / zz), cy: clamp(y, H * AN / zz, H - H * (1 - AN) / zz), an: AN };
  }
  const cx = clamp(x, W / 2 / z, W - W / 2 / z), cy = clamp(y, H * AN / z, H - H * (1 - AN) / z);
  return { z, cx, cy, an: AN };                                  // le héros reste sous les sous-titres (62 % de la hauteur)
}
window.frame = (t) => {
  let idx = 0;
  for (let i = 0; i < plans.length; i++) if (t >= plans[i].s) idx = i;
  const p = plans[idx] || { type: "texte", s: 0, e: 1 };
  ctx.save();
  // effets de caméra du plan : poussée lente, impact (secousse + flash)
  const u = t - p.s;
  let z = 1 + (p.effet === "zoom" ? 0.08 : 0.025) * clamp(u / Math.max(0.5, p.e - p.s), 0, 1);
  if (p.effet === "impact" && u < 0.35) { const a = (0.35 - u) * 40; ctx.translate(Math.sin(t * 90) * a, Math.cos(t * 70) * a); z += 0.05 * (0.35 - u); }
  if (cfg.look === "tableau" && p.type === "terrain") z = 1;      // la caméra du terrain gère déjà le zoom
  const cp = cfg.look === "pixel" ? cadrePixel(p, u, Math.max(0.3, p.e - p.s), idx) : null;
  if (cp && (p.coupe || p.effet === "impact" || cfg.nerveux) && u < 0.28) {      // l'image tremble au coup, puis se cale
    const f = (p.coupe || cfg.nerveux ? 22 : 12) * (1 - u / 0.28) ** 2; ctx.translate(Math.sin(u * 95) * f, Math.cos(u * 78) * f); cp.z *= 1 + f / 500;
  }
  if (cp) { ctx.translate(W / 2, H * (cp.an || 0.62)); ctx.scale(cp.z, cp.z); ctx.translate(-cp.cx, -cp.cy); }
  else if (cfg.look === "neon" && cfg.style_neon !== "ancien" && idx === 0 && (p.figures || []).length && t < 2.1) {   // 1re image : le joueur en grand, puis on découvre la scène
    const f = p.figures[0], k = 1 + 0.42 * (1 - ease(clamp((t - 0.6) / 1.5, 0, 1))), q = lerp(f.x ?? 0.5, f.vers ?? f.x ?? 0.5, 0.3) * W;
    ctx.translate(W / 2, H * (0.62 + 0.05 * (k - 1) / 0.42)); ctx.scale(k, k); ctx.translate(-clamp(q, W / 2 / k, W - W / 2 / k), -H * 0.62);
  }
  else { ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2); }
  drawPlan(p, t, idx);
  ctx.restore();
  const next = plans[idx + 1];
  if (next && next.s - t <= 1.5 / (cfg.fps || 30)) { const sc = snap.getContext("2d"); sc.clearRect(0, 0, W, H); sc.drawImage(canvas, 0, 0); }
  // raccord : l'image d'avant s'efface en grossissant (néon / texte) ou fondu court (tableau)
  if (idx !== lastIdx) { if (lastIdx >= 0) snapFrom = t; lastIdx = idx; }
  if (snapFrom >= 0 && t - snapFrom < 0.22 && cfg.look !== "pixel") {
    const k = (t - snapFrom) / 0.22;
    ctx.save(); ctx.globalAlpha = 1 - easeOut(k);
    if (cfg.look === "neon") { ctx.translate(W / 2, H / 2); ctx.scale(1 + 0.12 * k, 1 + 0.12 * k); ctx.translate(-W / 2, -H / 2); }
    ctx.drawImage(snap, 0, 0); ctx.restore();
  }
  if (idx > 0 && p.effet === "impact" && u < 0.12 && !p.coupe && !(plans[idx - 1] || {}).coupe) {      // pas d'éclairs blancs en rafale : dangereux pour les yeux sensibles
    ctx.fillStyle = `rgba(255,255,255,${0.7 * (1 - u / 0.12)})`; ctx.fillRect(0, 0, W, H);
  }
  drawSigle(t);
  if (!(cfg.accroche && t < (cfg.accroche.duree || 2.2) && cfg.look !== "tableau")) drawCaptions(t, p);
  drawCompteur(t, idx);
  drawAccroche(t);
  return canvas.toDataURL("image/jpeg", 0.9);
};
