// LE PLATEAU MIRABILIUM : direction artistique des analyses (foot et basket), chargée après foot.js.
// Idée : un vrai jeu de plateau posé sur une table bleu nuit. Terrain vu du dessus en plan large, légèrement incliné en plan serré, pions de dame épais aux couleurs des
// équipes, bandeau crème, accents corail et or. Trois zones qui ne se touchent jamais : bandeau (titre), plateau, sous-titres.
// 9:16 : on attaque vers le haut. 16:9 (vidéos longues) : on attaque vers la droite.
"use strict";
const INK = "#12172b", CREAM = "#f7f0e1", CORAL = "#ff5a3c", GOLD = "#ffc531";
const LAND = () => W > H;
const MINI = () => plans.length === 1 && plans[0].type === "miniature";
let FEN = () => MINI() ? { x0: 110, x1: W - 110, y0: H * 0.5, y1: H * 0.9 } : LAND() ? { x0: 90, x1: W - 90, y0: H * 0.215, y1: H * 0.93 } : { x0: 78, x1: W - 78, y0: H * 0.272, y1: H * 0.672 };
// Demande du propriétaire : plan large = vue du dessus ; plan serré = la caméra s'incline un peu et donne du relief.
let INCL = (cm) => { if (MINI()) return 0; const a = BASKET ? 16 : LAND() ? 14 : 16, b = BASKET ? 21 : LAND() ? 22 : 23, k = clamp((cm.s - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };
let TILT = (cm) => 1 - 0.26 * INCL(cm), PERS = (cm) => (BASKET ? 0.0052 : 0.0042) * INCL(cm);
const uv = (x, y) => LAND() ? [PL - y, x] : [x, y];

// ------------------------------------------------------------------ couleurs
const hex = (c) => { const m = /^#?([0-9a-f]{6})$/i.exec(String(c || "").trim()); if (!m) return null; const n = parseInt(m[1], 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
const css = (a) => `rgb(${a.map((v) => Math.round(clamp(v, 0, 255))).join(",")})`;
const lum = (a) => 0.299 * a[0] + 0.587 * a[1] + 0.114 * a[2];
const ecart = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const ton = (a, k) => a.map((v) => k < 0 ? v * (1 + k) : v + (255 - v) * k);
let CT = { A: hex(CORAL), B: hex("#27315a") };
function equipe(k) { const e = (cfg.equipes || {})[k]; return typeof e === "string" ? { nom: e } : (e || {}); }
function choisirCouleurs() {
  const sol = BASKET ? hex("#d9a066") : hex("#2c8c5a");
  let a = hex(equipe("A").couleur) || hex(CORAL), b = hex(equipe("B").couleur) || hex("#27315a");
  if (ecart(a, sol) < 95) a = hex(CORAL);
  if (ecart(b, sol) < 95 || ecart(a, b) < 120) b = lum(a) > 120 ? hex("#27315a") : hex(CREAM);
  if (ecart(a, b) < 120) b = hex(CREAM);
  CT = { A: a, B: b };
}

// ------------------------------------------------------------------ caméra : cadre toujours l'action dans la fenêtre du plateau
function proj(cm, x, y, h = 0) {
  const [u, v] = uv(x, y), X = u - cm.u, Y = v - cm.v, d = 1 / Math.max(0.35, 1 - Y * PERS(cm)), f = FEN();
  return [(f.x0 + f.x1) / 2 + X * cm.s * d, (f.y0 + f.y1) / 2 + Y * cm.s * TILT(cm) * d - h * cm.s * d, d];
}
function tient(cm, pts) {
  const f = FEN();
  return pts.every(([x, y]) => { const q = proj(cm, x, y); return q[0] > f.x0 && q[0] < f.x1 && q[1] > f.y0 && q[1] < f.y1; });
}
function cadrer(pts, prev, large) {
  const LY = BASKET ? 47 : PL; pts = pts.map(([x, y]) => [clamp(x, -1, PW + 1), clamp(y, -1, LY + 1)]);   // rien à montrer hors du terrain
  const f = FEN(), P = pts.map(([x, y]) => uv(x, y));
  const u0 = Math.min(...P.map((p) => p[0])), u1 = Math.max(...P.map((p) => p[0])), v0 = Math.min(...P.map((p) => p[1])), v1 = Math.max(...P.map((p) => p[1]));
  const smax = BASKET ? (LAND() ? 24 : 21) : (LAND() ? 24 : 24), smin = BASKET ? 13 : (LAND() ? 9 : 7);
  const cm = { u: (u0 + u1) / 2, v: (v0 + v1) / 2, s: smax };
  const recentrer = () => {                           // le plateau remplit l'écran : pas de grand vide de table sur un côté
    const L = LAND() ? PL : PW, demi = W / 2 / cm.s; cm.u = demi * 2 >= L ? L / 2 : clamp((u0 + u1) / 2, demi - 5, L - demi + 5);
    if (LAND()) { const dv = (f.y1 - f.y0) / 2 / (cm.s * TILT(cm)); cm.v = dv * 2 >= PW ? PW / 2 : clamp((v0 + v1) / 2, dv - 4, PW - dv + 4); }
  };
  recentrer(); while (cm.s > smin && !tient(cm, pts)) { cm.s *= 0.97; recentrer(); }
  if (prev && !large && tient(prev, pts) && cm.s < prev.s * 1.15) return { ...prev };   // déjà bien cadré : la caméra ne bouge pas
  return cm;
}
prepTableau = function () {
  choisirCouleurs();
  const state = {}; let ball = BASKET ? [25, 32] : [34, 60], prem = true, prev = null, titre = "";
  for (const p of plans) {
    if (p.titre) titre = p.titre; p._titre = titre;
    if (p.type !== "terrain" && p.type !== "miniature") continue;
    p._start = {}; p._end = {};
    for (const [k, v] of Object.entries(state)) p._start[k] = { ...v };
    if (p.reset) for (const k of Object.keys(p._start)) delete p._start[k];
    const neufs = Object.keys(state).length === 0 || p.reset;
    for (const pc of p.pions || []) { const o = p._start[pc.id] || {}; p._start[pc.id] = { x: pc.x, y: pc.y, eq: pc.equipe || o.eq || "A", n: pc.n ?? o.n ?? "", nom: pc.nom || o.nom || "" }; }
    for (const id of p.retirer || []) delete p._start[id];
    for (const [k, v] of Object.entries(p._start)) p._end[k] = { ...v };
    for (const m of p.mouvements || []) if (p._end[m.id] && m.a) { p._end[m.id].x = m.a[0]; p._end[m.id].y = m.a[1]; }
    for (const S of neufs ? [p._start, p._end] : [p._end]) ecarter(S);
    for (const k of Object.keys(state)) delete state[k];
    Object.assign(state, JSON.parse(JSON.stringify(p._end)));
    // ballon
    const pt = (v, S) => typeof v === "string" ? (S[v] ? [S[v].x, S[v].y] : null) : Array.isArray(v) ? [+v[0], +v[1]] : null;
    if (prem || p.reset) { const f0 = (p.fleches || []).find((f) => (f.style || "passe") === "passe"); ball = pt(f0 ? f0.de : p.ballon, p._start) || ball; prem = false; }
    p._b0 = [...ball]; p._b1 = pt(p.ballon, p._end) || [...ball]; ball = [...p._b1];
    // joueurs concernés par le plan
    const S = new Set((p.mouvements || []).map((m) => m.id));
    for (const f of p.fleches || []) for (const v of [f.de, f.a]) if (typeof v === "string") S.add(v);
    for (const l of p.liens || []) for (const v of l) S.add(v);
    for (const e of p.etiquettes || []) if (typeof e.sur === "string") S.add(e.sur);
    if (p.focus) S.add(p.focus);
    if (typeof p.ballon === "string") S.add(p.ballon);
    p._act = new Set([...S].filter((k) => p._end[k]));
    const pts = [];
    const m = BASKET ? 4 : 6, add = (x, y) => pts.push([x - m, y - m], [x + m, y + m], [x - m, y + m], [x + m, y - m]);
    for (const k of p._act) { add(p._start[k] ? p._start[k].x : p._end[k].x, p._start[k] ? p._start[k].y : p._end[k].y); add(p._end[k].x, p._end[k].y); }
    for (const f of p.fleches || []) for (const v of [f.de, f.a]) if (Array.isArray(v)) add(+v[0], +v[1]);
    for (const z of p.zones || []) pts.push([+z.x, +z.y], [+z.x + +z.w, +z.y + +z.h]);
    if (p._act.size || (p.zones || []).length) add(...p._b1);
    const large = !pts.length || (neufs && !(p.fleches || []).length);
    if (large) { pts.length = 0; const c = BASKET ? [[1, -1], [49, 45]] : [[2, 1], [66, 104]]; if (BASKET || LAND()) pts.push(...c, [c[0][0], c[1][1]], [c[1][0], c[0][1]]); else for (const v of Object.values(p._end)) if (v.n !== 1) pts.push([v.x - 3, v.y - 3], [v.x + 3, v.y + 5]); }
    p._c0 = prev; p._c1 = cadrer(pts, prev, large); if (!p._c0) p._c0 = { ...p._c1, s: p._c1.s * 0.9 }; prev = p._c1;
  }
};
function ecarter(S) {                                 // deux pions ne se superposent jamais
  const ids = Object.keys(S), min = BASKET ? 3.6 : 3.4;
  for (let n = 0; n < 6; n++) for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
    const a = S[ids[i]], b = S[ids[j]]; let dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
    if (d >= min) continue;
    if (d < 0.01) { dx = 1; dy = 0; d = 1; }
    const k = (min - Math.min(d, min)) / d, q = b.eq === "B" ? b : a.eq === "B" ? a : b, s = q === b ? 1 : -1;
    q.x += dx * k * s; q.y += dy * k * s * (BASKET ? 1 : 0.15);   // surtout sur la largeur : la ligne de hors-jeu ne bouge pas
  }
}

// ------------------------------------------------------------------ le plateau
function poly(cm, pts, close = true) { ctx.beginPath(); pts.forEach((p, i) => { const q = proj(cm, p[0], p[1]); i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); if (close) ctx.closePath(); }
function trait(cm, pts, w, close = false) { poly(cm, pts, close); ctx.lineWidth = w * cm.s; ctx.stroke(); }
function arc(cx, cy, r, a0, a1) { const o = []; for (let i = 0; i <= 36; i++) { const a = a0 + (a1 - a0) * i / 36; o.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); } return o; }
const rectP = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
function table() {
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#1b2242"); g.addColorStop(0.5, INK); g.addColorStop(1, "#0b0e1d");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = "rgba(247,240,225,0.045)";           // motif de la table : semis de pions
  for (let j = 0, y = 30; y < H; y += 74, j++) for (let x = (j % 2) * 37 + 10; x < W; x += 74) { ctx.beginPath(); ctx.arc(x, y, 7, 0, 7); ctx.fill(); }
}
function plateau(cm) {
  table();
  const b = BASKET ? 1.6 : 3.2, Lp = BASKET ? 47 : PL;
  ctx.save(); ctx.lineJoin = "round"; ctx.lineCap = "round";
  // tranche et cadre du plateau
  ctx.save(); ctx.shadowColor = "rgba(0,0,0,0.6)"; ctx.shadowBlur = 60; ctx.shadowOffsetY = 40; ctx.fillStyle = "#c9b48c"; poly(cm, rectP(-b, -b, PW + 2 * b, Lp + 2 * b)); ctx.fill(); ctx.restore();
  ctx.fillStyle = CREAM; poly(cm, rectP(-b * 0.92, -b * 0.92, PW + 1.84 * b, Lp + 1.84 * b)); ctx.fill();
  if (BASKET) {
    for (let i = 0; i < 25; i++) { ctx.fillStyle = i % 2 ? "#dba56b" : "#d49b5e"; poly(cm, rectP(i * 2, 0, 2.03, Lp)); ctx.fill(); }
    ctx.fillStyle = css(ton(CT.A, -0.05)); ctx.globalAlpha = 0.85; poly(cm, rectP(17, 0, 16, 19)); ctx.fill(); ctx.globalAlpha = 1;
    ctx.strokeStyle = CREAM; const w = 0.3, a = Math.acos(22 / 23.75);
    trait(cm, rectP(0, 0, 50, 47), w, true); trait(cm, rectP(17, 0, 16, 19), w, true);
    trait(cm, arc(25, 19, 6, 0, Math.PI), w); trait(cm, [[47, 0], ...arc(25, 5.25, 23.75, a, Math.PI - a), [3, 0]], w);
    trait(cm, arc(25, 5.25, 4, 0, Math.PI), w); trait(cm, arc(25, 47, 6, Math.PI, 2 * Math.PI), w);
    ctx.strokeStyle = INK; trait(cm, [[22, 4], [28, 4]], 0.5); ctx.strokeStyle = "#e8401f"; trait(cm, arc(25, 5.25, 0.95, 0, 6.3), 0.4, true);
  } else {
    for (let i = 0; i < 14; i++) { ctx.fillStyle = i % 2 ? "#2f9460" : "#298556"; poly(cm, rectP(0, i * PL / 14, PW, PL / 14 + 0.05)); ctx.fill(); }
    ctx.strokeStyle = CREAM; const w = 0.34;
    trait(cm, rectP(0, 0, PW, PL), w, true); trait(cm, [[0, PL / 2], [PW, PL / 2]], w); trait(cm, arc(34, 52.5, 9.15, 0, 6.2832), w, true);
    ctx.fillStyle = CREAM; for (const y of [11, 52.5, PL - 11]) { poly(cm, arc(34, y, 0.45, 0, 6.28)); ctx.fill(); }
    for (const t of [0, 1]) {
      const Y = (y) => t ? PL - y : y;
      trait(cm, [[13.84, Y(0)], [13.84, Y(16.5)], [54.16, Y(16.5)], [54.16, Y(0)]], w); trait(cm, [[24.84, Y(0)], [24.84, Y(5.5)], [43.16, Y(5.5)], [43.16, Y(0)]], w);
      trait(cm, arc(34, 11, 9.15, 0.6435, Math.PI - 0.6435).map(([x, y]) => [x, Y(y)]), w);
      // but vu du dessus : cadre et filet derrière la ligne
      const d = t ? 1 : -1, y0 = Y(0); ctx.save(); poly(cm, [[30.34, y0], [30.34, y0 + 2.2 * d], [37.66, y0 + 2.2 * d], [37.66, y0]], false); ctx.fillStyle = "rgba(18,23,43,0.35)"; ctx.fill();
      ctx.lineWidth = 0.4 * cm.s; ctx.strokeStyle = INK; ctx.stroke();
      const hb = 2.3 * INCL(cm); if (hb > 0.05) {      // en plan serré, le but prend du relief
        const p = [proj(cm, 30.34, y0), proj(cm, 30.34, y0, hb), proj(cm, 37.66, y0, hb), proj(cm, 37.66, y0)];
        ctx.fillStyle = "rgba(247,240,225,0.22)"; ctx.strokeStyle = CREAM; ctx.beginPath(); p.forEach((q, j) => j ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.fill(); ctx.stroke();
      }
      ctx.restore();
    }
  }
  ctx.restore();
}
function rayon(cm) { return (BASKET ? clamp(cm.s * 1.5, 26, 40) : clamp(cm.s * 1.75, 24, 40)) * (LAND() ? 0.92 : 1) * (cfg._grand || 1); }
function pion(cm, x, y, e, actif, foc, t) {
  const [sx, sy, d] = proj(cm, x, y), r = rayon(cm) * clamp(d, 0.8, 1.25), i = INCL(cm), k = 1 - 0.2 * i, ep = r * 0.42 * i, c = CT[e.eq] || CT.A;
  ctx.save(); ctx.globalAlpha = actif ? 1 : 0.8;
  ctx.fillStyle = "rgba(10,14,30,0.42)"; ctx.beginPath(); ctx.ellipse(sx + r * 0.13, sy + r * 0.2, r * 1.1, r * 1.1 * k, 0, 0, 7); ctx.fill();
  if (foc) { const q = 1.5 + 0.1 * Math.sin(t * 5); ctx.strokeStyle = GOLD; ctx.lineWidth = r * 0.16; ctx.beginPath(); ctx.ellipse(sx, sy, r * q, r * q * k, 0, 0, 7); ctx.stroke(); }
  ctx.fillStyle = css(ton(c, -0.42)); const re = r * (1.07 - 0.07 * i); ctx.beginPath(); ctx.ellipse(sx, sy, re, re * k, 0, 0, Math.PI); ctx.lineTo(sx - re, sy - ep); ctx.ellipse(sx, sy - ep, re, re * k, 0, Math.PI, Math.PI * 2); ctx.closePath(); ctx.fill();      // tranche du pion
  const Y = sy - ep;
  ctx.fillStyle = css(c); ctx.beginPath(); ctx.ellipse(sx, Y, r, r * k, 0, 0, 7); ctx.fill();
  ctx.lineWidth = r * 0.07; ctx.strokeStyle = css(ton(c, lum(c) > 140 ? -0.28 : 0.35)); ctx.beginPath(); ctx.ellipse(sx, Y, r * 0.78, r * 0.78 * k, 0, 0, 7); ctx.stroke();
  ctx.strokeStyle = "rgba(255,255,255,0.65)"; ctx.lineWidth = r * 0.06; ctx.beginPath(); ctx.ellipse(sx, Y, r * 0.96, r * 0.96 * k, 0, Math.PI * 1.08, Math.PI * 1.75); ctx.stroke();
  if (e.n !== "" && e.n != null) { ctx.fillStyle = lum(c) > 140 ? INK : CREAM; ctx.font = `${Math.round(r * 0.98)}px Anton`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(String(e.n), sx, Y + r * 0.05); }
  ctx.restore();
  return [sx, sy, r];
}
function plaque(txt, x, y, size, fond, encre, a = 1) {
  ctx.save(); ctx.globalAlpha = a; ctx.font = `800 ${size}px InterX`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; const w = ctx.measureText(txt).width + size * 0.8;
  ctx.fillStyle = "rgba(10,14,30,0.35)"; rr(ctx, x - w / 2 + 2, y - size * 0.68 + 4, w, size * 1.36, size * 0.34); ctx.fill();
  ctx.fillStyle = fond; rr(ctx, x - w / 2, y - size * 0.68, w, size * 1.36, size * 0.34); ctx.fill(); ctx.fillStyle = encre; ctx.fillText(txt, x, y + size * 0.05); ctx.restore(); return w;
}
function fleche(cm, a, b, k, style) {
  if (k <= 0) return;
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, bend = style === "passe" || style === "tir" || style === "ecran" ? 0 : 0.14;
  const c = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend];
  const rP = rayon(cm) / cm.s, u0 = Math.min(0.3, rP * 1.1 / L), u1 = 1 - Math.min(0.3, rP * 1.15 / L);
  const B = (u) => [(1 - u) ** 2 * a[0] + 2 * (1 - u) * u * c[0] + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * c[1] + u * u * b[1]];
  const col = { passe: CREAM, course: GOLD, dribble: GOLD, tir: CORAL, danger: "#ff3344", ecran: CREAM, adverse: css(ton(CT.B, lum(CT.B) < 90 ? 0.45 : 0)) }[style] || CREAM;
  const w = cm.s * (BASKET ? 0.42 : 0.5) * (style === "tir" ? 1.35 : 1), pts = []; const fin = lerp(u0, u1, k);
  for (let i = 0; i <= 30; i++) { const q = B(lerp(u0, fin, i / 30)); pts.push(proj(cm, q[0], q[1])); }
  const p1 = pts[30], p0 = pts[26], an = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]), h = w * 3.6;
  const ligne = () => { ctx.beginPath(); pts.slice(0, 29).forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.stroke(); };
  const pointe = () => { ctx.beginPath(); if (style === "ecran") { ctx.moveTo(p1[0] - h * Math.sin(an), p1[1] + h * Math.cos(an)); ctx.lineTo(p1[0] + h * Math.sin(an), p1[1] - h * Math.cos(an)); ctx.stroke(); } else { ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p1[0] - h * Math.cos(an - 0.5), p1[1] - h * Math.sin(an - 0.5)); ctx.lineTo(p1[0] - h * Math.cos(an + 0.5), p1[1] - h * Math.sin(an + 0.5)); ctx.closePath(); ctx.fill(); ctx.stroke(); } };
  ctx.save(); ctx.lineCap = "round"; ctx.lineJoin = "round";
  const tirets = { course: [w * 2.4, w * 1.9], danger: [w * 2.4, w * 1.9], adverse: [w * 2.4, w * 1.9], dribble: [w * 0.1, w * 1.8] }[style] || [];
  ctx.strokeStyle = ctx.fillStyle = "rgba(12,17,36,0.75)"; ctx.lineWidth = w * 1.9; ctx.setLineDash(tirets); ligne(); ctx.setLineDash([]); ctx.lineWidth = w * 0.9; pointe();
  ctx.strokeStyle = ctx.fillStyle = col; ctx.lineWidth = w; ctx.setLineDash(tirets); ligne(); ctx.setLineDash([]); ctx.lineWidth = style === "ecran" ? w * 1.2 : 1; pointe();
  ctx.restore();
}
function balle(cm, x, y, h) {
  const [gx, gy, d] = proj(cm, x, y), r = rayon(cm) * 0.44 * d; const i = INCL(cm), by = gy - r * 0.8 * i - h * cm.s * (0.35 + 0.65 * i);
  ctx.save(); ctx.fillStyle = "rgba(10,14,30,0.45)"; ctx.beginPath(); ctx.arc(gx + r * 0.15 + h * cm.s * 0.2, gy + r * 0.2 + h * cm.s * 0.3, r, 0, 7); ctx.fill();
  const g = ctx.createRadialGradient(gx - r * 0.35, by - r * 0.4, r * 0.1, gx, by, r); if (BASKET) { g.addColorStop(0, "#ffb066"); g.addColorStop(1, "#e2661a"); } else { g.addColorStop(0, "#ffffff"); g.addColorStop(1, "#d5dae6"); }
  ctx.fillStyle = g; ctx.strokeStyle = INK; ctx.lineWidth = Math.max(2.5, r * 0.16); ctx.beginPath(); ctx.arc(gx, by, r, 0, 7); ctx.fill(); ctx.stroke();
  if (BASKET) { ctx.lineWidth = r * 0.12; ctx.beginPath(); ctx.moveTo(gx - r, by); ctx.lineTo(gx + r, by); ctx.moveTo(gx, by - r); ctx.lineTo(gx, by + r); ctx.stroke(); }
  else { ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(gx, by, r * 0.34, 0, 7); ctx.fill(); for (let i = 0; i < 5; i++) { const a = i * 1.2566 - 1.57; ctx.beginPath(); ctx.arc(gx + Math.cos(a) * r * 0.78, by + Math.sin(a) * r * 0.78, r * 0.17, 0, 7); ctx.fill(); } }
  ctx.restore();
}
drawTerrain = function (p, u, d, t) {
  const kc = p.type === "miniature" ? 1 : ease(clamp(u / Math.min(1.0, d * 0.5), 0, 1)), a = p._c0, b = p._c1;
  const cm = { u: lerp(a.u, b.u, kc), v: lerp(a.v, b.v, kc), s: lerp(a.s, b.s, kc) * (1 + 0.02 * clamp(u / d, 0, 1)) };
  plateau(cm);
  const m0 = Math.min(0.3, d * 0.12), m1 = Math.max(m0 + 0.45, Math.min(d * 0.8, m0 + 2.2)), km = ease((u - m0) / (m1 - m0));
  const pos = (id, k) => { const q = p._end[id], s = p._start[id] || q; return q ? [lerp(s.x, q.x, k), lerp(s.y, q.y, k)] : null; };
  const res = (v, fin) => typeof v === "string" ? pos(v, fin ? 1 : 0) : Array.isArray(v) ? [+v[0], +v[1]] : null;
  // zones
  for (const z of p.zones || []) {
    const kz = easeOut((u - 0.15) / 0.45); if (kz <= 0) continue; const c = z.couleur === "rouge" ? "255,68,68" : "255,197,49";
    ctx.save(); poly(cm, rectP(+z.x, +z.y, z.w * kz, +z.h)); ctx.fillStyle = `rgba(${c},0.30)`; ctx.fill(); ctx.clip(); ctx.strokeStyle = `rgba(${c},0.40)`; ctx.lineWidth = 0.5 * cm.s;
    for (let i = -z.h; i < +z.w; i += 2.6) { poly(cm, [[z.x + i, +z.y + +z.h], [z.x + i + +z.h, +z.y]], false); ctx.stroke(); } ctx.restore();
    ctx.save(); poly(cm, rectP(+z.x, +z.y, z.w * kz, +z.h)); ctx.strokeStyle = `rgb(${c})`; ctx.lineWidth = 0.42 * cm.s; ctx.lineJoin = "round"; ctx.stroke(); ctx.restore();
  }
  // liens entre joueurs (triangles, lignes de bloc)
  for (const l of p.liens || []) {
    const q = l.map((id) => pos(id, km)).filter(Boolean); if (q.length < 2) continue; const kl = easeOut((u - 0.2) / 0.5); if (kl <= 0) continue;
    const c = CT[(p._end[l[0]] || {}).eq] || CT.A;
    ctx.save(); ctx.globalAlpha = kl; poly(cm, q, q.length > 2); if (q.length > 2) { ctx.fillStyle = css(c).replace("rgb", "rgba").replace(")", ",0.28)"); ctx.fill(); }
    ctx.lineJoin = "round"; ctx.strokeStyle = "rgba(12,17,36,0.6)"; ctx.lineWidth = 0.95 * cm.s; ctx.stroke(); ctx.strokeStyle = CREAM; ctx.lineWidth = 0.42 * cm.s; ctx.stroke(); ctx.restore();
  }
  if (p.ligne_hj && !BASKET) {                        // ligne de hors-jeu
    const ys = Object.keys(p._end).filter((k) => p._end[k].eq === "B").map((k) => pos(k, km)[1]).sort((x, y) => x - y);
    if (ys.length > 1) { ctx.save(); ctx.strokeStyle = CORAL; ctx.setLineDash([cm.s * 1.2, cm.s * 0.9]); trait(cm, [[0, ys[1]], [PW * easeOut(u / 0.6), ys[1]]], 0.4); ctx.restore(); }
  }
  // traînées des joueurs qui bougent
  for (const m of p.mouvements || []) {
    const s = p._start[m.id], q = pos(m.id, km); if (!s || !q || Math.hypot(q[0] - s.x, q[1] - s.y) < 1.5) continue;
    ctx.save(); ctx.lineCap = "round"; ctx.globalAlpha = 0.38; ctx.strokeStyle = css(ton(CT[s.eq] || CT.A, 0.25)); trait(cm, [[s.x, s.y], q], 1.5); ctx.restore();
  }
  (p.fleches || []).forEach((f, i) => { const x = res(f.de, false), y = res(f.a, true); if (x && y) fleche(cm, x, y, easeOut((u - (0.1 + (f.delai ?? i * 0.12) * d * 0.5)) / Math.max(0.45, Math.min(1.1, d * 0.35))), f.style || "passe"); });
  // pions, du plus loin au plus près
  const ordre = Object.keys(p._end).map((id) => [id, pos(id, km)]).sort((x, y) => uv(...x[1])[1] - uv(...y[1])[1]);
  const poses = [], tous = !p._act.size;
  for (const [id, q] of ordre) poses.push([id, ...pion(cm, q[0], q[1], p._end[id], tous || p._act.has(id), id === p.focus, t)]);
  const sz = Math.round(clamp(rayon(cm) * 0.74, LAND() ? 22 : 25, 40)), mis = [];
  for (const [id, x, y, r] of poses.filter((q) => p._end[q[0]].nom).sort((a1, b1) => p._act.has(b1[0]) - p._act.has(a1[0]))) {
    const e = p._end[id], act = p._act.has(id); if (e.eq === "B" && !act) continue;    // noms adverses seulement s'ils jouent un rôle dans le plan
    ctx.font = `800 ${sz}px InterX`; const w = ctx.measureText(e.nom).width / 2 + sz * 0.5, yy = e.eq === "B" ? y - r * 1.1 - sz * 0.75 : y + r * 1.1 + sz * 0.7;
    if (!LAND() && yy + sz > H * 0.69) continue;       // jamais un nom à moitié caché par les sous-titres
    if (mis.some((o) => Math.abs(o[0] - x) < o[2] + w && Math.abs(o[1] - yy) < sz * 1.4) && !act) continue;
    mis.push([x, yy, w]); plaque(e.nom, x, yy, sz, act ? CREAM : "rgba(247,240,225,0.75)", INK, act || tous ? 1 : 0.8);
  }
  if (p.ballon !== false) {
    const kb = ease((u - m0) / (m1 - m0)), D = Math.hypot(p._b1[0] - p._b0[0], p._b1[1] - p._b0[1]), porte = typeof p.ballon === "string" && D < 1;
    const q = porte ? pos(p.ballon, km) : [lerp(p._b0[0], p._b1[0], kb), lerp(p._b0[1], p._b1[1], kb)];
    const tir = BASKET && (p.fleches || []).some((f) => f.style === "tir"), off = (BASKET ? 1.7 : 1.9) * (LAND() ? 0.8 : 1);
    balle(cm, q[0] + (LAND() ? off * 0.2 : off * 0.8), q[1] - (LAND() ? off : off * 0.35), Math.sin(Math.PI * kb) * (tir ? 7 : D > 22 ? 3.4 : D > 3 ? 0.6 : 0));
  }
  for (const z of p.zones || []) if (z.label && u > 0.35) { const [x, y] = proj(cm, +z.x + z.w / 2, +z.y + (LAND() ? z.h / 2 : 0)); plaque(z.label.toUpperCase(), clamp(x, 150, W - 150), y, LAND() ? 28 : 32, z.couleur === "rouge" ? "#ff4444" : GOLD, z.couleur === "rouge" ? "#fff" : INK, easeOut((u - 0.35) / 0.3)); }
  for (const e of p.etiquettes || []) {
    const ke = back((u - 0.3) / 0.35), q = res(e.sur || [e.x, e.y], true); if (ke <= 0 || !q) continue; const [x, y] = proj(cm, q[0], q[1]);
    const o = typeof e.sur === "string" && p._end[e.sur]; const Y = y - rayon(cm) * 2.5 - (o && o.eq === "B" && o.nom ? sz * 1.35 : 0); ctx.save();   // au-dessus du nom d'un adversaire, jamais dessus
    ctx.fillStyle = INK; ctx.beginPath(); ctx.moveTo(x - 13, Y + 14); ctx.lineTo(x + 13, Y + 14); ctx.lineTo(x, Y + 38); ctx.fill(); ctx.restore();
    ctx.save(); ctx.translate(x, Y); ctx.scale(ke, ke); plaque(String(e.texte), 0, 0, LAND() ? 30 : 34, INK, GOLD); ctx.restore();
  }
  if (p.type === "terrain") { p.stats ? bandeau(p, u, t, p.stats) : bandeau(p, u, t); if (p.cta) abonne(u); }
};

// ------------------------------------------------------------------ interface
function jeton(x, y, r) {                             // logo : le pion Mirabilium
  ctx.save(); ctx.fillStyle = "#b93a22"; ctx.beginPath(); ctx.arc(x, y + r * 0.16, r, 0, 7); ctx.fill(); ctx.fillStyle = CORAL; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
  ctx.strokeStyle = CREAM; ctx.lineWidth = r * 0.09; ctx.beginPath(); ctx.arc(x, y, r * 0.78, 0, 7); ctx.stroke(); ctx.fillStyle = CREAM; ctx.font = `${r * 1.1}px Anton`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText("M", x, y + r * 0.06); ctx.restore();
}
function carte(x, y, w, h, fond, r = 26) { ctx.save(); ctx.shadowColor = "rgba(5,8,20,0.55)"; ctx.shadowBlur = 30; ctx.shadowOffsetY = 12; ctx.fillStyle = fond; rr(ctx, x, y, w, h, r); ctx.fill(); ctx.restore(); }
function ajuste(txt, police, max, w) { ctx.font = police(max); const m = ctx.measureText(txt).width; const s = m > w ? Math.floor(max * w / m) : max; ctx.font = police(s); return s; }
const anton = (s) => `${s}px Anton`, inter = (s) => `800 ${s}px InterX`;
function puces(x, y, size, droite) {                  // les deux équipes, dans leur couleur
  const L = ["A", "B"].map((k) => [k, String(equipe(k).nom || "").toUpperCase().slice(0, 20)]).filter((e) => e[1]); if (!L.length) return;
  ctx.save(); ctx.font = inter(size); ctx.textBaseline = "middle"; const lar = L.map((e) => ctx.measureText(e[1]).width + size * 1.7), tot = lar.reduce((a, b) => a + b + 14, -14);
  let cx = droite ? x - tot : x;
  L.forEach(([k, n], i) => { const c = CT[k]; ctx.fillStyle = css(c); rr(ctx, cx, y - size * 0.78, lar[i], size * 1.56, size * 0.78); ctx.fill(); ctx.strokeStyle = INK; ctx.lineWidth = 3; ctx.stroke(); ctx.fillStyle = lum(c) > 140 ? INK : CREAM; ctx.textAlign = "center"; ctx.fillText(n, cx + lar[i] / 2, y + size * 0.06); cx += lar[i] + 14; });
  ctx.restore();
}
function bandeau(p, u, t, stats) {
  if (cfg.accroche && t < (cfg.accroche.duree || 2.2)) return;
  const land = LAND(), x = land ? 60 : 44, y = land ? 40 : H * 0.137, w = land ? W - 120 : W - 88, h = land ? 132 : 214;
  carte(x, y, w, h, CREAM);
  ctx.save(); ctx.fillStyle = CORAL; rr(ctx, x, y, 16, h, 8); ctx.fill(); ctx.restore();
  const neuf = p.titre && u < 0.45, k = neuf ? easeOut(u / 0.4) : 1;
  let titre = String(p._titre || cfg.titre || "").toUpperCase(), sur = "";
  if (stats && stats.length) {
    const st = stats[0], v = String(st.valeur ?? ""), num = /^[\d.,]+$/.test(v) ? parseFloat(v.replace(",", ".")) : NaN, kk = clamp((u - 0.1) / 0.8, 0, 1);
    titre = `${isNaN(num) || num > 1900 && num < 2100 ? v : (num % 1 ? (num * kk).toFixed(1) : Math.round(num * kk))} ${st.unite || ""}`.trim().toUpperCase(); sur = String(st.label || "").toUpperCase();
    if (stats[1]) titre += `  ·  ${stats[1].valeur} ${stats[1].unite || stats[1].label || ""}`.toUpperCase();
  }
  ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip(); ctx.textAlign = "left"; ctx.textBaseline = "middle";
  if (land) {
    jeton(x + 82, y + h / 2 - 5, 40); let tx = x + 146;
    if (cfg.chapitre) { ctx.font = anton(64); ctx.fillStyle = CORAL; ctx.fillText(cfg.chapitre, tx, y + h / 2 + 3); tx += ctx.measureText(cfg.chapitre).width + 26; }
    ctx.font = inter(30); const nb = ["A", "B"].reduce((n, q) => n + (equipe(q).nom ? ctx.measureText(String(equipe(q).nom).toUpperCase().slice(0, 20)).width + 66 : 0), 0);
    ctx.globalAlpha = k; ajuste(titre, anton, 74, x + w - 40 - nb - tx - (sur ? 330 : 0)); ctx.fillStyle = stats ? CORAL : INK; ctx.fillText(titre, tx, y + h / 2 + 3 + (1 - k) * 30);
    if (sur) { const tw = ctx.measureText(titre).width; ctx.font = inter(32); ctx.fillStyle = INK; ctx.fillText(sur, tx + tw + 24, y + h / 2 + 6); }
    ctx.globalAlpha = 1; puces(x + w - 34, y + h / 2, 30, true);
  } else {
    jeton(x + 66, y + 52, 27); ctx.fillStyle = INK; ajuste(sur || "MIRABILIUM", inter, 34, sur ? w - 170 : 300); ctx.fillText(sur || "MIRABILIUM", x + 108, y + 54); if (!sur) puces(x + w - 26, y + 53, 27, true);
    ctx.globalAlpha = k; const s = ajuste(titre, anton, 100, w - 92); ctx.fillStyle = stats ? CORAL : INK; ctx.fillText(titre, x + 46, y + 147 + (1 - k) * 40);
  }
  ctx.restore();
  // avancement de la vidéo
  const T = plans.length ? plans[plans.length - 1].e : 1, by = land ? H - 16 : y - 26, n = land ? 1 : Math.min(plans.length, 24), gw = (w - (n - 1) * 8) / n;
  ctx.save(); for (let i = 0; i < n; i++) { const a = n === 1 ? 0 : plans[i].s, b = n === 1 ? T : plans[i].e, f = clamp((t - a) / Math.max(0.1, b - a), 0, 1), bx = x + i * (gw + 8); ctx.fillStyle = "rgba(247,240,225,0.28)"; rr(ctx, bx, by, gw, 8, 4); ctx.fill(); if (f > 0) { ctx.fillStyle = GOLD; rr(ctx, bx, by, Math.max(8, gw * f), 8, 4); ctx.fill(); } } ctx.restore();
}
function abonne(u) {                                  // « abonne-toi » : bouton qui s'enfonce puis cloche
  const k = back((u - 0.2) / 0.4); if (k <= 0) return; const w = 620, h = 150, x = W / 2, y = LAND() ? H * 0.84 : H * 0.62, p = u > 1.3 && u < 1.5 ? 0.94 : 1, ok = u > 1.45;
  ctx.save(); ctx.translate(x, y); ctx.scale(k * p, k * p); carte(-w / 2, -h / 2, w, h, CREAM, 75); jeton(-w / 2 + 78, -4, 48);
  ctx.fillStyle = ok ? INK : CORAL; rr(ctx, -w / 2 + 146, -48, w - 176, 96, 48); ctx.fill(); ctx.fillStyle = CREAM; ctx.font = anton(58); ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(ok ? "SUBSCRIBED" : "SUBSCRIBE", 58, 4); ctx.restore();
}
const _captions = drawCaptions;
drawCaptions = function (t, p) {
  if (cfg.look !== "tableau") return _captions(t, p);
  if (cfg.sous_titres === false || (p && (p.type === "texte" || p.type === "chapitre" || p.type === "miniature"))) return;
  const y = H * 0.694, h = 172, x = 44, w = W - 88; carte(x, y, w, h, INK, 30); ctx.save(); ctx.strokeStyle = "rgba(247,240,225,0.9)"; ctx.lineWidth = 5; rr(ctx, x, y, w, h, 30); ctx.stroke(); ctx.restore();
  const i = chunks.findIndex((c, j) => t >= c[0].s - 0.02 && t < (chunks[j + 1] || [{ s: 1e9 }])[0].s); if (i < 0) return;
  const ch = chunks[i], cur = ch.findIndex((q, j) => t >= q.s && t < ((ch[j + 1] || {}).s ?? 1e9)), txt = ch.map((q) => q.w);
  ctx.save(); const s = ajuste(txt.join(" "), inter, 82, w - 90), sp = ctx.measureText(" ").width, L = txt.map((q) => ctx.measureText(q).width), tot = L.reduce((a, b) => a + b, 0) + sp * (L.length - 1);
  ctx.textBaseline = "middle"; let cx = W / 2 - tot / 2; const cy = y + h / 2 + 3;
  txt.forEach((q, j) => { if (j === cur) { ctx.fillStyle = GOLD; rr(ctx, cx - 12, cy - s * 0.66, L[j] + 24, s * 1.28, 14); ctx.fill(); } ctx.fillStyle = j === cur ? INK : CREAM; ctx.fillText(q, cx, cy); cx += L[j] + sp; });
  ctx.restore();
};
const _accroche = drawAccroche;
drawAccroche = function (t) {
  if (cfg.look !== "tableau") return _accroche(t);
  const E = etapeAccroche(t); if (!E) return; const a = E.a; t = E.t; const k = 1 + (E.fort ? 0.12 : 0.07) * Math.max(0, 1 - t / 0.3), y = H * 0.125, FOND = [CORAL, "#2446c8", "#0c8f6a"][E.fort ? E.i : E.i === 2 ? 2 : 0], w = W - 88;   // lisible dès la 1re image (décision de rester ou non)
  ctx.save(); ctx.translate(W / 2, y); ctx.scale(k, k); ctx.rotate(-0.012); carte(-w / 2, 0, w, 356, FOND, 34); if (a.petit) jeton(-w / 2 + 70, 64, 34);
  ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.fillStyle = CREAM; const p = (a.petit || "").toUpperCase(); ajuste(p, inter, 46, w - 170); ctx.fillText(p, -w / 2 + 122, 66);
  const g = (a.grand || "").toUpperCase(), mots = g.split(" "); let L = [g];
  if (mots.length > 1) { let best = 1e9; for (let i = 1; i < mots.length; i++) { const c = [mots.slice(0, i).join(" "), mots.slice(i).join(" ")], m = Math.max(c[0].length, c[1].length); if (m < best) { best = m; L = c; } } }
  ctx.textAlign = "center"; ctx.fillStyle = CREAM; const s = Math.min(...L.map((l) => ajuste(l, anton, L.length > 1 ? 112 : 170, w - 80))); ctx.font = anton(s); L.forEach((l, i) => ctx.fillText(l, 0, (a.petit ? 232 : 186) + (i - (L.length - 1) / 2) * s * 1.02)); ctx.restore();
};
const _sigle = drawSigle; drawSigle = function (t) { if (cfg.look !== "tableau") _sigle(t); };
const _texte = drawTexte;
drawTexte = function (p, u, d) {
  if (cfg.look !== "tableau") return _texte(p, u, d);
  ctx.fillStyle = CREAM; ctx.fillRect(0, 0, W, H); ctx.fillStyle = "rgba(18,23,43,0.06)"; for (let j = 0, y = 20; y < H; y += 74, j++) for (let x = (j % 2) * 37; x < W; x += 74) { ctx.beginPath(); ctx.arc(x, y, 9, 0, 7); ctx.fill(); }
  jeton(W / 2, H * (LAND() ? 0.2 : 0.27), 74 * back(u / 0.3)); const L = (p.lignes || [p.texte || ""]).flatMap((l) => { ctx.font = anton(170); return wrapWords(ctx, String(l).toUpperCase(), W * 0.84); });
  L.forEach((ln, i) => { const k = back((u - 0.1 - i * 0.18) / 0.35); if (k <= 0) return; ctx.save(); ctx.translate(W / 2, H * 0.48 + (i - (L.length - 1) / 2) * 180); ctx.scale(k, k); const pl = ln.replace(/\*/g, ""), s = ajuste(pl, anton, 170, W * 0.84), S = segs(ln); let x = -ctx.measureText(pl).width / 2; ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.font = anton(s); for (const q of S) { ctx.fillStyle = q.a ? CORAL : INK; ctx.fillText(q.t, x, 0); x += ctx.measureText(q.t).width; } ctx.restore(); });
};
function drawChapitre(p, u, d) {                      // carton de chapitre (vidéos longues)
  ctx.fillStyle = CORAL; ctx.fillRect(0, 0, W, H); ctx.fillStyle = "rgba(247,240,225,0.10)"; for (let j = 0, y = 20; y < H; y += 74, j++) for (let x = (j % 2) * 37; x < W; x += 74) { ctx.beginPath(); ctx.arc(x, y, 9, 0, 7); ctx.fill(); }
  const k = easeOut(u / 0.45); ctx.save(); ctx.textBaseline = "middle"; ctx.textAlign = "left"; ctx.fillStyle = "rgba(247,240,225,0.95)"; ctx.font = anton(H * 0.42); const n = String(p.numero || ""), nw = ctx.measureText(n).width; ctx.fillText(n, 120 - (1 - k) * 200, H / 2 + 10);
  ctx.fillStyle = INK; ctx.fillRect(120 + nw + 60, H / 2 - H * 0.17 * k, 10, H * 0.34 * k); const x = 120 + nw + 110; ctx.globalAlpha = k; const t = String(p.titre || "").toUpperCase(); ctx.font = anton(140); const L = wrapWords(ctx, t, W - x - 90); const s = Math.min(...L.map((l) => ajuste(l, anton, L.length > 2 ? 110 : 140, W - x - 90))); ctx.font = anton(s); ctx.fillStyle = CREAM; L.forEach((l, i) => ctx.fillText(l, x + (1 - k) * 120, H / 2 + (i - (L.length - 1) / 2) * s * 1.08)); ctx.restore();
}
drawListe = function (p, u, d, t) {
  const der = [...plans].reverse().find((q) => q.type === "terrain" && q.s <= p.s && q._c1); if (der) {
    if (!p._fond) {                                   // fond flou calculé UNE fois : un filtre actif pendant le dessin flouterait chaque trait (minutes par image)
      plateau(der._c1); const q = document.createElement("canvas"); q.width = W / 4; q.height = H / 4; const c = q.getContext("2d"); c.filter = "blur(2.25px) brightness(0.6)"; c.drawImage(canvas, 0, 0, q.width, q.height); p._fond = q;
    }
    ctx.imageSmoothingQuality = "high"; ctx.drawImage(p._fond, 0, 0, W, H);
  } else table();
  bandeau(p, u, t ?? p.s + u); const it = p.items || [], f = FEN(), n = it.length || 1, hh = Math.min(168, (f.y1 - f.y0) / n - 22);
  it.forEach((s, i) => { const v = u - (i / n) * d * 0.65, k = back(v / 0.35); if (v <= 0 || k <= 0) return; const w = LAND() ? W * 0.62 : W - 130, y = (f.y0 + f.y1) / 2 + (i - (n - 1) / 2) * (hh + 22); ctx.save(); ctx.translate(W / 2 - (1 - Math.min(1, k)) * 200, y); carte(-w / 2, -hh / 2, w, hh, CREAM, 24); ctx.fillStyle = CORAL; ctx.beginPath(); ctx.arc(-w / 2 + 74, 0, hh * 0.32, 0, 7); ctx.fill(); ctx.fillStyle = CREAM; ctx.font = anton(hh * 0.4); ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(i + 1, -w / 2 + 74, 3); const tx = String(s).replace(/^\s*\d+[.)]\s*/, ""); ctx.textAlign = "left"; ctx.fillStyle = INK; ajuste(tx, inter, 58, w - 180); ctx.fillText(tx, -w / 2 + 142, 3); ctx.restore(); });
};
function drawMiniature(p) {                           // 1280 x 720 : l'action clé + 2 à 4 mots énormes
  cfg._grand = 1.75; drawTerrain(p, 3, 3.2, 0); const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "rgba(10,14,30,0.55)"); g.addColorStop(0.45, "rgba(10,14,30,0)"); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const S = segs(String(p.mots || "").toUpperCase()).map((s) => ({ ...s, t: s.t.trim() })).filter((s) => s.t); let size = 190; const lar = () => { ctx.font = anton(size); return S.reduce((n, s) => n + ctx.measureText(s.t).width + (s.a ? 64 : 20) + 22, 0); }; while (lar() > W - 90 && size > 70) size -= 4;
  ctx.save(); ctx.translate(44, 40); ctx.rotate(-0.02); ctx.textBaseline = "middle"; ctx.textAlign = "left"; let x = 0; const h = size * 1.28;
  for (const s of S) { const w = ctx.measureText(s.t).width; if (s.a) { carte(x, 0, w + 64, h, CORAL, 18); ctx.fillStyle = CREAM; ctx.fillText(s.t, x + 32, h / 2 + size * 0.06); x += w + 86; } else { ctx.lineWidth = 22; ctx.lineJoin = "round"; ctx.strokeStyle = INK; ctx.strokeText(s.t, x + 10, h / 2 + size * 0.06); ctx.fillStyle = CREAM; ctx.fillText(s.t, x + 10, h / 2 + size * 0.06); x += w + 42; } } ctx.restore(); jeton(W - 92, H - 92, 56);
}
const _plan = drawPlan;
drawPlan = function (p, t, idx) {
  const u = t - p.s, d = Math.max(0.3, p.e - p.s);
  if (cfg.look === "tableau") { if (p.type === "chapitre") return drawChapitre(p, u, d); if (p.type === "miniature") return drawMiniature(p); if (p.type === "liste") return drawListe(p, u, d, t); }
  return _plan(p, t, idx);
};
