// STYLE « NUIT » : vidéos longues 16:9. Deux mondes qui alternent toutes les 3 à 4 secondes :
//   tableau : schéma vu du dessus, noir, néons (plans larges, demande du propriétaire)
//   télé    : stade de nuit en perspective, joueurs debout qui courent, tribune, panneaux lumineux (plans serrés)
// Règle d'or : jamais une image immobile. Caméra en mouvement permanent, joueurs vivants, coupes sèches ou filées, mots-chocs calés sur la voix.
// Activé par cfg.style === "nuit" ; sans lui, board.js reste identique (vidéos courtes).
"use strict";
const NUIT = () => !!cfg && cfg.style === "nuit";
const JAUNE = "#ffe11a", ROUGE = "#ff2b40", BLANC = "#ffffff";
{ const f = FEN, i = INCL, t = TILT, p = PERS;
  FEN = () => NUIT() ? { x0: 70, x1: W - 70, y0: 90, y1: H - 90 } : f();
  INCL = (cm) => NUIT() ? (cm.tv || 0) : i(cm);
  TILT = (cm) => NUIT() ? 1 - 0.50 * (cm.tv || 0) : t(cm);
  PERS = (cm) => NUIT() ? 0.0142 * (cm.tv || 0) : p(cm); }
const _sprites = {};
function halo(c) {                                    // lueur précalculée : bien plus rapide qu'un flou par image
  if (_sprites[c]) return _sprites[c];
  const q = document.createElement("canvas"); q.width = q.height = 256; const x = q.getContext("2d"), a = hex(c) || [255, 255, 255], g = x.createRadialGradient(128, 128, 0, 128, 128, 128), k = a.join(",");
  g.addColorStop(0, `rgba(${k},0.95)`); g.addColorStop(0.35, `rgba(${k},0.42)`); g.addColorStop(0.7, `rgba(${k},0.10)`); g.addColorStop(1, `rgba(${k},0)`); x.fillStyle = g; x.fillRect(0, 0, 256, 256);
  return (_sprites[c] = q);
}
function lueur(c, x, y, rx, ry, a = 1) { ctx.save(); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = a; ctx.drawImage(halo(c), x - rx, y - ry, rx * 2, ry * 2); ctx.restore(); }
const grain = (id, n = 1) => { let h = 7 * n; for (const c of String(id)) h = (h * 31 + c.charCodeAt(0)) % 9973; return h / 9973; };
function tribune() {                                  // foule floue + projecteurs, dessinée une fois
  if (_sprites.foule) return _sprites.foule;
  const q = document.createElement("canvas"); q.width = 2400; q.height = 420; const x = q.getContext("2d"), r = rng(cfg.seed || 5);
  const g = x.createLinearGradient(0, 0, 0, 420); g.addColorStop(0, "#05070d"); g.addColorStop(1, "#121a2c"); x.fillStyle = g; x.fillRect(0, 0, 2400, 420);
  const A = css(ton(CT.A, 0.1)), B = css(ton(CT.B, 0.1));
  for (let y = 60; y < 420; y += 11) for (let i = 0; i < 2400; i += 9) { const v = r(); if (v < 0.25) continue; x.globalAlpha = 0.10 + 0.32 * r() * (y / 420); x.fillStyle = v < 0.45 ? A : v < 0.55 ? B : v < 0.8 ? "#8792ad" : "#c9b39a"; x.beginPath(); x.arc(i + r() * 6, y + r() * 6, 2.6 + r() * 2.4, 0, 7); x.fill(); }
  x.globalAlpha = 1; const h = document.createElement("canvas"); h.width = 2400; h.height = 420; const z = h.getContext("2d"); z.filter = "blur(2.2px)"; z.drawImage(q, 0, 0); z.filter = "none";
  z.globalCompositeOperation = "lighter"; for (let i = 0; i < 9; i++) { const X = 130 + i * 268; z.globalAlpha = 0.8; z.drawImage(halo("#cfe0ff"), X - 95, -70, 190, 190); z.globalAlpha = 1; for (let j = 0; j < 4; j++) { z.fillStyle = "#fff"; z.fillRect(X - 26 + j * 14, 18, 9, 9); } }
  return (_sprites.foule = h);
}

// ------------------------------------------------------------------ terrains
function lignes(cm, w, col) {
  ctx.strokeStyle = col; ctx.lineJoin = "round"; ctx.lineCap = "round";
  trait(cm, rectP(0, 0, PW, PL), w, true); trait(cm, [[0, PL / 2], [PW, PL / 2]], w); trait(cm, arc(34, 52.5, 9.15, 0, 6.2832), w, true);
  for (const t of [0, 1]) { const Y = (y) => t ? PL - y : y; trait(cm, [[13.84, Y(0)], [13.84, Y(16.5)], [54.16, Y(16.5)], [54.16, Y(0)]], w); trait(cm, [[24.84, Y(0)], [24.84, Y(5.5)], [43.16, Y(5.5)], [43.16, Y(0)]], w); trait(cm, arc(34, 11, 9.15, 0.6435, Math.PI - 0.6435).map(([x, y]) => [x, Y(y)]), w); }
}
function solTableau(cm, t) {
  const g = ctx.createRadialGradient(W / 2, H * 0.45, 100, W / 2, H / 2, W * 0.7); g.addColorStop(0, "#1b2029"); g.addColorStop(1, "#07090d"); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 14; i += 2) { ctx.fillStyle = "rgba(255,255,255,0.022)"; poly(cm, rectP(0, i * PL / 14, PW, PL / 14)); ctx.fill(); }
  lignes(cm, 0.62, "rgba(150,190,255,0.10)"); lignes(cm, 0.22, "rgba(255,255,255,0.62)");
  for (const [y0, d] of [[0, -1], [PL, 1]]) { ctx.strokeStyle = "rgba(255,255,255,0.8)"; trait(cm, [[30.34, y0], [30.34, y0 + 2.2 * d], [37.66, y0 + 2.2 * d], [37.66, y0]], 0.3); }
}
function solTele(cm, t) {
  ctx.fillStyle = "#04060a"; ctx.fillRect(0, 0, W, H);
  const hz = proj(cm, -5.5, PL / 2), d = hz[2], y = hz[1], hp = 2.6 * cm.s * d;          // bord du terrain côté tribune
  const g = ctx.createLinearGradient(0, y, 0, H); g.addColorStop(0, "#0e4a2a"); g.addColorStop(0.5, "#17683b"); g.addColorStop(1, "#0f4a2a"); ctx.fillStyle = g; ctx.fillRect(0, y, W, H - y);
  for (let i = -4; i < 20; i += 2) { ctx.fillStyle = "rgba(255,255,255,0.045)"; poly(cm, rectP(-5.5, i * PL / 14, PW + 60, PL / 14)); ctx.fill(); }
  lignes(cm, 0.26, "rgba(255,255,255,0.82)");
  if (y > 0) {
    const f = tribune(), k = Math.max(1, (y + 40) / 420), w = 2400 * k, dx = ((PL / 2 - cm.u) * cm.s * 0.35) % w; for (const o of [-w, 0, w]) ctx.drawImage(f, W / 2 - w / 2 + dx + o, y - hp - 420 * k, w, 420 * k);
    ctx.fillStyle = "#070a12"; ctx.fillRect(0, y - hp, W, hp); ctx.save(); ctx.beginPath(); ctx.rect(0, y - hp, W, hp); ctx.clip();
    const pas = 34 * cm.s * d; ctx.font = `italic ${Math.round(hp * 0.66)}px Anton`; ctx.textBaseline = "middle"; ctx.textAlign = "center"; const L = ["MIRABILIUM", "SEE THE GAME", "THINK LIKE A COACH"];
    for (let i = -6; i < 8; i++) { const X = W / 2 + (PL / 2 - cm.u) * cm.s * d + i * pas - ((t * 40) % (pas * 3)), n = ((i % 3) + 3) % 3; ctx.fillStyle = n === 1 ? ROUGE : "#10203f"; ctx.fillRect(X - pas / 2, y - hp, pas, hp); ctx.fillStyle = n === 1 ? "#fff" : "#9fc4ff"; ctx.fillText(L[n], X, y - hp * 0.48); }
    ctx.restore(); ctx.fillStyle = "rgba(255,255,255,0.35)"; ctx.fillRect(0, y - hp, W, 2);
  }
  for (const Y0 of [0, PL]) {                         // buts en relief
    const s = Y0 ? 1 : -1, P = (x, y, h) => proj(cm, x, y, h), a = [P(30.34, Y0, 0), P(30.34, Y0, 2.9), P(37.66, Y0, 2.9), P(37.66, Y0, 0)], b = [P(30.34, Y0 + 2.4 * s, 0), P(30.34, Y0 + 1.4 * s, 2.7), P(37.66, Y0 + 1.4 * s, 2.7), P(37.66, Y0 + 2.4 * s, 0)];
    ctx.save(); ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 1.5; for (let i = 0; i <= 8; i++) { const k = i / 8, m = (u, v) => [lerp(u[0], v[0], k), lerp(u[1], v[1], k)]; for (const [c, e] of [[m(b[0], b[3]), m(b[1], b[2])], [m(b[0], b[1]), m(b[3], b[2])], [m(a[1], a[2]), m(b[1], b[2])]]) { ctx.beginPath(); ctx.moveTo(...c); ctx.lineTo(...e); ctx.stroke(); } }
    ctx.strokeStyle = "#fff"; ctx.lineWidth = Math.max(3, 0.16 * cm.s * a[0][2]); ctx.lineJoin = "round"; ctx.beginPath(); a.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.stroke(); ctx.restore();
  }
}
// ------------------------------------------------------------------ joueurs
function anneau(x, y, r, k, c, t, plein) {
  lueur(c, x, y, r * 2.3, r * 2.3 * k, plein ? 0.75 : 0.45);
  ctx.save(); ctx.strokeStyle = c; ctx.lineWidth = Math.max(3, r * 0.13); ctx.setLineDash([r * 0.42, r * 0.24]); ctx.lineDashOffset = -t * r * 0.9; ctx.beginPath(); ctx.ellipse(x, y, r * 1.34, r * 1.34 * k, 0, 0, 7); ctx.stroke(); ctx.restore();
}
function jetonN(cm, x, y, e, act, foc, t) {
  const [sx, sy] = proj(cm, x, y), r = clamp(cm.s * 1.95, 30, 50) * (act ? 1.12 : 0.92), c = CT[e.eq] || CT.A, n = css(ton(c, lum(c) < 70 ? 0.28 : 0));
  if (foc || act) anneau(sx, sy, r, 1, foc ? JAUNE : e.eq === "B" ? ROUGE : JAUNE, t, foc);
  ctx.save(); ctx.globalAlpha = act ? 1 : 0.88; const g = ctx.createRadialGradient(sx - r * 0.35, sy - r * 0.45, r * 0.1, sx, sy, r); g.addColorStop(0, css(ton(c, 0.38))); g.addColorStop(1, css(ton(c, -0.22)));
  ctx.fillStyle = "rgba(0,0,0,0.5)"; ctx.beginPath(); ctx.arc(sx + 3, sy + 6, r * 1.04, 0, 7); ctx.fill(); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(sx, sy, r, 0, 7); ctx.fill(); ctx.strokeStyle = act ? "#fff" : n; ctx.lineWidth = r * 0.1; ctx.stroke();
  if (e.n !== "" && e.n != null) { ctx.fillStyle = lum(c) > 150 ? "#0b0d12" : "#fff"; ctx.font = `${Math.round(r * 1.08)}px Anton`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(String(e.n), sx, sy + r * 0.07); }
  ctx.restore(); return [sx, sy - r * 0.2, r, sy + r];
}
function joueur(cm, x, y, e, act, foc, t, vit, dir) { // joueur debout, jambes qui courent quand il se déplace
  const [sx, sy, d] = proj(cm, x, y), h = 4.5 * cm.s * d, c = CT[e.eq] || CT.A, f = grain(x.toFixed ? e.n + e.eq : 1), r = h * 0.27;
  if (act) lueur(foc ? JAUNE : "#ffffff", sx, sy - h * 0.45, h * 0.62, h * 0.75, 0.32); ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.42)"; ctx.beginPath(); ctx.ellipse(sx + h * 0.10, sy + h * 0.02, h * 0.30, h * 0.09, 0, 0, 7); ctx.fill(); ctx.restore();
  if (foc || act) anneau(sx, sy, r, 0.36, foc ? JAUNE : e.eq === "B" ? ROUGE : JAUNE, t, true);
  const v = clamp(vit, 0, 1), ph = t * 13 + f * 6, a = Math.sin(ph) * 0.62 * v, b = -a, saut = Math.abs(Math.cos(ph)) * 0.035 * v * h + Math.sin(t * 2.2 + f * 9) * 0.006 * h, pn = dir * 0.13 * v;
  const M = css(ton(c, -0.05)), F = css(ton(c, -0.38)), peau = "#d5dbe8", sh = lum(c) > 150 ? "#1b2233" : css(ton(c, -0.55));
  ctx.save(); ctx.translate(sx, sy - saut); ctx.rotate(pn); ctx.lineCap = "round"; ctx.lineJoin = "round"; if (!act) ctx.globalAlpha = 0.93;
  const jambe = (q, z) => { const hx = q * 0.05 * h, k = [hx + Math.sin(z) * 0.2 * h * (dir || 1), -0.25 * h], p = [k[0] - Math.max(0, -Math.sin(z)) * 0.12 * h * (dir || 1) + Math.sin(z) * 0.05 * h, -0.03 * h - Math.max(0, -Math.sin(z)) * 0.12 * h]; ctx.strokeStyle = peau; ctx.lineWidth = 0.078 * h; ctx.beginPath(); ctx.moveTo(hx, -0.44 * h); ctx.lineTo(...k); ctx.stroke(); ctx.strokeStyle = F; ctx.lineWidth = 0.075 * h; ctx.beginPath(); ctx.moveTo(...k); ctx.lineTo(...p); ctx.stroke(); ctx.fillStyle = "#0b0d12"; ctx.beginPath(); ctx.ellipse(p[0] + 0.03 * h * (dir || 0), p[1] + 0.02 * h, 0.062 * h, 0.03 * h, 0, 0, 7); ctx.fill(); ctx.strokeStyle = sh; ctx.lineWidth = 0.115 * h; ctx.beginPath(); ctx.moveTo(hx, -0.45 * h); ctx.lineTo(lerp(hx, k[0], 0.5), -0.36 * h); ctx.stroke(); };
  const bras = (q, z) => { const ep = [q * 0.125 * h, -0.755 * h], co = [q * 0.18 * h + Math.sin(z) * 0.09 * h * (dir || 1), -0.62 * h], ma = [co[0] + (0.05 * q + 0.09 * v * (dir || 0)) * h, -0.52 * h - 0.06 * v * h]; ctx.strokeStyle = peau; ctx.lineWidth = 0.055 * h; ctx.beginPath(); ctx.moveTo(...co); ctx.lineTo(...ma); ctx.stroke(); ctx.strokeStyle = F; ctx.lineWidth = 0.085 * h; ctx.beginPath(); ctx.moveTo(...ep); ctx.lineTo(...co); ctx.stroke(); };
  bras(-1, b); jambe(-1, a); jambe(1, b);
  const g = ctx.createLinearGradient(-0.15 * h, 0, 0.15 * h, 0); g.addColorStop(0, css(ton(c, -0.25))); g.addColorStop(0.4, css(ton(c, 0.14))); g.addColorStop(1, F); ctx.fillStyle = g;
  ctx.beginPath(); ctx.moveTo(-0.105 * h, -0.43 * h); ctx.lineTo(-0.15 * h, -0.74 * h); ctx.quadraticCurveTo(-0.13 * h, -0.81 * h, -0.04 * h, -0.815 * h); ctx.lineTo(0.04 * h, -0.815 * h); ctx.quadraticCurveTo(0.13 * h, -0.81 * h, 0.15 * h, -0.74 * h); ctx.lineTo(0.105 * h, -0.43 * h); ctx.closePath(); ctx.fill();
  bras(1, a); ctx.fillStyle = peau; ctx.fillRect(-0.028 * h, -0.86 * h, 0.056 * h, 0.06 * h); ctx.beginPath(); ctx.ellipse(0, -0.905 * h, 0.066 * h, 0.08 * h, 0, 0, 7); ctx.fill();
  if (e.n !== "" && e.n != null && h > 60) { ctx.fillStyle = lum(c) > 150 ? "#10131b" : "#fff"; ctx.font = `${Math.round(h * 0.19)}px Anton`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(String(e.n), 0, -0.635 * h); }
  ctx.restore(); return [sx, sy - h * 1.02, r, sy + r * 0.5];
}
function nomN(txt, x, y, taille, c, a = 1) { ctx.save(); ctx.globalAlpha = a; ctx.font = `italic ${taille}px Anton`; ctx.textAlign = "center"; ctx.textBaseline = "alphabetic"; ctx.lineJoin = "round"; ctx.lineWidth = taille * 0.24; ctx.strokeStyle = "rgba(4,6,10,0.9)"; const s = String(txt).toUpperCase(); ctx.strokeText(s, x, y); ctx.fillStyle = c; ctx.fillText(s, x, y); const w = ctx.measureText(s).width / 2 + taille * 0.6; ctx.restore(); return w; }
function flecheN(cm, a, b, k, style, t) {
  if (k <= 0) return; const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, droit = ["passe", "tir", "ecran"].includes(style), bend = droit ? 0 : 0.15, c = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend];
  const mg = Math.min(0.28, 2.1 / L), B = (u) => [(1 - u) ** 2 * a[0] + 2 * (1 - u) * u * c[0] + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * c[1] + u * u * b[1]], fin = lerp(mg, 1 - mg, k), P = [];
  for (let i = 0; i <= 28; i++) { const q = B(lerp(mg, fin, i / 28)); P.push(proj(cm, q[0], q[1])); }
  const fort = style === "tir" || style === "danger", col = fort ? ROUGE : style === "passe" || style === "ecran" ? BLANC : style === "adverse" ? "#ff7a88" : JAUNE, w = cm.s * (fort ? 1.05 : 0.62) * (cm.tv ? 1.1 : 1), T = cm.tv ? 0.62 : 1, p1 = P[28], p0 = P[24], an = Math.atan2((p1[1] - p0[1]) / T, p1[0] - p0[0]), h = w * 2.7;
  const Q = P.filter((q) => Math.hypot(q[0] - p1[0], (q[1] - p1[1]) / T) > h * 0.8); Q.push([p1[0] - h * 0.85 * Math.cos(an), p1[1] - h * 0.85 * Math.sin(an) * T]); const tige = () => { ctx.beginPath(); Q.forEach((q, i) => i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.stroke(); };
  const tete = (z) => { ctx.beginPath(); for (const [u, v] of [[h * 0.42 * z, 0], [-h * 0.95 * z, h * 0.78 * z], [-h * 0.95 * z, -h * 0.78 * z]]) ctx.lineTo(p1[0] + u * Math.cos(an) - v * Math.sin(an), p1[1] + (u * Math.sin(an) + v * Math.cos(an)) * T); ctx.closePath(); ctx.fill(); };
  ctx.save(); ctx.lineCap = "butt"; ctx.lineJoin = "round"; const m = P[14]; lueur(col, p1[0], p1[1], h * 2.4, h * 2.4 * T, 0.55);
  ctx.strokeStyle = ctx.fillStyle = "rgba(4,6,10,0.7)"; ctx.lineWidth = w * 1.75; tige(); tete(1.28);
  ctx.strokeStyle = ctx.fillStyle = col; ctx.lineWidth = w; if (!droit || style === "passe") { ctx.setLineDash([w * 2.6, w * 1.1]); ctx.lineDashOffset = -t * w * 7; } tige(); ctx.setLineDash([]); tete(1); ctx.restore();
}
// ------------------------------------------------------------------ caméra et découpage
function calerN(pts, tv, smax, smin) {
  const P = pts.map(([x, y]) => uv(clamp(x, -1, PW + 1), clamp(y, -1, PL + 1))), us = P.map((p) => p[0]), vs = P.map((p) => p[1]);
  const cm = { u: (Math.min(...us) + Math.max(...us)) / 2, v: (Math.min(...vs) + Math.max(...vs)) / 2, s: smax, tv }, mx = W * 0.09, m0 = H * (tv ? 0.36 : 0.13), m1 = H * (tv ? 0.10 : 0.13);
  while (cm.s > smin && !pts.every(([x, y]) => { const q = proj(cm, clamp(x, -1, PW + 1), clamp(y, -1, PL + 1)); return q[0] > mx && q[0] < W - mx && q[1] > m0 && q[1] < H - m1; })) cm.s *= 0.97;
  const du = W / 2 / cm.s * (tv ? 0.8 : 1); cm.u = du * 2 >= PL + 8 ? PL / 2 : clamp(cm.u, du - 6, PL - du + 6); if (!tv) { const dv = H / 2 / cm.s; cm.v = dv * 2 >= PW + 6 ? PW / 2 : clamp(cm.v, dv - 5, PW - dv + 5); }
  return cm;
}
function decouper() {
  let n = 0; cfg._cuts = [];
  for (const p of plans) {
    if (p.type !== "terrain") { cfg._cuts.push([p.s, 1]); continue; }
    const d = p.e - p.s, act = [...p._act], pts = [], S = p._start, E = p._end;
    for (const id of act) { if (S[id]) pts.push([S[id].x, S[id].y]); pts.push([E[id].x, E[id].y]); }
    for (const f of p.fleches || []) for (const v of [f.de, f.a]) if (Array.isArray(v)) pts.push([+v[0], +v[1]]);
    for (const z of p.zones || []) pts.push([+z.x, +z.y], [+z.x + +z.w, +z.y + +z.h]);
    if (pts.length) pts.push(p._b1);
    const tous = Object.values(E).map((v) => [v.x, v.y]), large = !pts.length, foc = p.focus && E[p.focus] ? [[S[p.focus] ? S[p.focus].x : E[p.focus].x, S[p.focus] ? S[p.focus].y : E[p.focus].y], [E[p.focus].x, E[p.focus].y]] : null;
    const V = { top: calerN(large ? tous : pts.concat(tous.length ? [] : []), 0, 21, 13.5), tele: calerN(large ? tous : pts, 1, 34, 14), gros: calerN(foc || (pts.length ? pts : tous), 1, 48, 22) };
    const m1 = Math.min(d * 0.8, Math.min(0.3, d * 0.12) + 2.2), k = Math.max(1, Math.round(d / 3.5)), T = p.vues ? p.vues.slice() : [0]; if (!p.vues) for (let i = 1; i < k; i++) T.push(Math.max(d * i / k, i === 1 ? Math.min(m1 + 0.25, d - 1.2) : 0)); T.push(d);
    const ordre = p.vue ? [p.vue, p.vue, p.vue] : large ? ["tele", "top", "gros"] : (n % 2 ? ["top", "tele", "gros"] : ["tele", "top", "gros"]); p._vues = [];
    for (let i = 0; i + 1 < T.length; i++) { if (T[i + 1] - T[i] < 0.9 && i) { p._vues[p._vues.length - 1].e = T[i + 1]; continue; } const g = ordre[(i) % 3]; p._vues.push({ s: T[i], e: T[i + 1], g, cm: V[g], sens: n % 4 < 2 ? 1 : -1, rejoue: i > 0 && (p.mouvements || []).length > 0 }); cfg._cuts.push([p.s + T[i], i ? 0 : 1]); n++; }
  }
}
const terrainJour = drawTerrain;
drawTerrain = function (p, u, d, t) {
  if (!NUIT() || p.type === "miniature") return terrainJour(p, u, d, t);
  const V = p._vues.find((v) => u < v.e) || p._vues[p._vues.length - 1], us = u - V.s, ds = V.e - V.s, uz = V.rejoue ? us : u, dz = V.rejoue ? ds : d, z = us / ds, tv = V.cm.tv;
  const m0 = Math.min(0.3, dz * 0.12), m1 = Math.max(m0 + 0.45, Math.min(dz * 0.8, m0 + 2.2)), km = ease((uz - m0) / (m1 - m0)), vit = uz > m0 && uz < m1 ? Math.sin(Math.PI * (uz - m0) / (m1 - m0)) : 0;
  const cm = { ...V.cm, s: V.cm.s * (1 + 0.09 * z + 0.12 * Math.exp(-us * 8)) }; cm.u += V.sens * (z - 0.5) * (tv ? 5 : 3) + 0.12 * Math.sin(t * 1.7); cm.v += 0.10 * Math.sin(t * 1.3 + 2);
  const vie = (id, a) => [0.22 * Math.sin(t * (0.9 + a) + a * 20), 0.22 * Math.cos(t * (0.7 + a * 0.8) + a * 11)];
  const pos = (id, k) => { const q = p._end[id], s = p._start[id] || q; if (!q) return null; const j = vie(id, grain(id)); return [lerp(s.x, q.x, k) + j[0], lerp(s.y, q.y, k) + j[1]]; };
  const res = (v, fin) => typeof v === "string" ? pos(v, fin ? 1 : 0) : Array.isArray(v) ? [+v[0], +v[1]] : null;
  ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(0.0035 * Math.sin(t * 0.8) + (tv ? 0 : V.sens * 0.012 * (z - 0.5))); ctx.scale(1.012, 1.012); ctx.translate(-W / 2, -H / 2);
  tv ? solTele(cm, t) : solTableau(cm, t);
  for (const a of p.zones || []) {
    const kz = easeOut((uz - 0.1) / 0.35); if (kz <= 0) continue; const r = a.couleur === "rouge", c = r ? "255,43,64" : "255,225,26", pl = 0.24 + 0.08 * Math.sin(t * 5);
    ctx.save(); poly(cm, rectP(+a.x, +a.y, a.w * kz, +a.h)); ctx.fillStyle = `rgba(${c},${pl})`; ctx.fill(); ctx.save(); ctx.clip(); ctx.strokeStyle = `rgba(${c},0.35)`; ctx.lineWidth = 0.7 * cm.s; const o = (t * 3) % 3.6; for (let i = -a.h; i < +a.w + 4; i += 3.6) { poly(cm, [[a.x + i + o, +a.y + +a.h], [a.x + i + o + +a.h, +a.y]], false); ctx.stroke(); } ctx.restore();
    poly(cm, rectP(+a.x, +a.y, a.w * kz, +a.h)); ctx.strokeStyle = `rgba(${c},0.28)`; ctx.lineWidth = 1.3 * cm.s; ctx.stroke(); ctx.strokeStyle = `rgb(${c})`; ctx.lineWidth = 0.36 * cm.s; ctx.stroke(); ctx.restore();
  }
  for (const l of p.liens || []) {
    const q = l.map((id) => pos(id, km)).filter(Boolean); if (q.length < 2) continue; const kl = easeOut((uz - 0.12) / 0.4); if (kl <= 0) continue; const c = (p._end[l[0]] || {}).eq === "B" ? ROUGE : JAUNE, a = hex(c);
    ctx.save(); ctx.globalAlpha = kl; ctx.lineJoin = "round"; poly(cm, q, q.length > 2); if (q.length > 2) { ctx.fillStyle = `rgba(${a},0.20)`; ctx.fill(); } ctx.strokeStyle = `rgba(${a},0.25)`; ctx.lineWidth = 1.5 * cm.s; ctx.stroke(); ctx.strokeStyle = c; ctx.lineWidth = 0.42 * cm.s; ctx.stroke(); ctx.restore();
  }
  if (p.ligne_hj) { const ys = Object.keys(p._end).filter((k) => p._end[k].eq === "B").map((k) => pos(k, km)[1]).sort((x, y) => x - y); if (ys.length > 1) { ctx.save(); ctx.strokeStyle = "rgba(255,43,64,0.3)"; trait(cm, [[0, ys[1]], [PW * easeOut(uz / 0.5), ys[1]]], 1.2); ctx.strokeStyle = ROUGE; trait(cm, [[0, ys[1]], [PW * easeOut(uz / 0.5), ys[1]]], 0.35); ctx.restore(); } }
  for (const m of p.mouvements || []) { const s = p._start[m.id], q = pos(m.id, km); if (!s || !q || Math.hypot(q[0] - s.x, q[1] - s.y) < 1.2) continue; const c = CT[s.eq] || CT.A; ctx.save(); ctx.lineCap = "round"; for (let i = 0; i < 6; i++) { ctx.globalAlpha = 0.08 + 0.07 * i; ctx.strokeStyle = css(ton(c, 0.35)); trait(cm, [[lerp(s.x, q[0], i / 6), lerp(s.y, q[1], i / 6)], q], 1.3 - 0.12 * i); } ctx.restore(); }
  const fl = () => (p.fleches || []).forEach((f, i) => { const x = res(f.de, false), y = res(f.a, true); if (x && y) flecheN(cm, x, y, easeOut((uz - (0.08 + (f.delai ?? i * 0.12) * Math.min(dz, 4) * 0.5)) / 0.55), f.style || "passe", t); });
  fl();
  const O = Object.keys(p._end).map((id) => [id, pos(id, km)]).sort((x, y) => x[1][0] - y[1][0]), tousAct = !p._act.size, poses = {};
  for (const [id, q] of O) { const e = p._end[id], s = p._start[id] || e, act = p._act.has(id), D = Math.hypot(e.x - s.x, e.y - s.y), dir = -Math.sign(e.y - s.y) || 1; poses[id] = (tv ? joueur : jetonN)(cm, q[0], q[1], e, act, id === p.focus, t, D > 0.8 ? vit * Math.min(1, D / 5 + 0.45) : 0.12, dir); }
  if (p.ballon !== false) {
    const kb = ease((uz - m0) / (m1 - m0)), D = Math.hypot(p._b1[0] - p._b0[0], p._b1[1] - p._b0[1]), porte = typeof p.ballon === "string" && D < 1, L = (k) => [lerp(p._b0[0], p._b1[0], k), lerp(p._b0[1], p._b1[1], k)], q = porte ? pos(p.ballon, km) : L(kb), hb = Math.sin(Math.PI * kb) * (D > 22 ? 3.6 : D > 3 ? 0.7 : 0);
    if (!porte && kb > 0.02 && kb < 0.98 && D > 3) for (let i = 1; i < 9; i++) { const a = L(Math.max(0, kb - i * 0.028)), g = proj(cm, a[0], a[1], tv ? hb : 0); lueur("#ffffff", g[0], g[1], 26 - i * 2, 26 - i * 2, 0.4 - i * 0.04); }
    const [gx, gy, dd] = proj(cm, q[0] + (tv ? 0.9 : 0.4), q[1] - (tv ? 0.8 : 1.7)), r = tv ? 0.46 * cm.s * dd : clamp(cm.s * 0.72, 11, 19), by = gy - (tv ? r * 0.9 + hb * cm.s * dd * 0.9 : hb * cm.s * 0.3); lueur("#ffffff", gx, by, r * 3, r * 3, 0.5);
    ctx.save(); ctx.fillStyle = "rgba(0,0,0,0.45)"; ctx.beginPath(); ctx.ellipse(gx, gy, r, r * (tv ? 0.4 : 1), 0, 0, 7); ctx.fill(); ctx.translate(gx, by); ctx.rotate(q[1] * 0.6); ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(0, 0, r, 0, 7); ctx.fill(); ctx.strokeStyle = "#0b0d12"; ctx.lineWidth = Math.max(2, r * 0.13); ctx.stroke(); ctx.fillStyle = "#0b0d12"; ctx.beginPath(); ctx.arc(0, 0, r * 0.33, 0, 7); ctx.fill(); for (let i = 0; i < 5; i++) { const a = i * 1.2566; ctx.beginPath(); ctx.arc(Math.cos(a) * r * 0.78, Math.sin(a) * r * 0.78, r * 0.17, 0, 7); ctx.fill(); } ctx.restore();
  }
  // projecteur sur le joueur clé : le reste s'assombrit
  if (p.focus && poses[p.focus]) { const [x, y, r, b] = poses[p.focus], k = easeOut((us - 0.1) / 0.5), R = tv ? 330 : 260, cy = (y + b) / 2, g = ctx.createRadialGradient(x, cy, R * 0.55, x, cy, R * 2.6); g.addColorStop(0, "rgba(3,4,8,0)"); g.addColorStop(1, `rgba(3,4,8,${(tv ? 0.52 : 0.34) * k})`); ctx.fillStyle = g; ctx.fillRect(-20, -20, W + 40, H + 40); }
  // noms
  const mis = [], tn = tv ? 40 : 34; for (const [id] of O.slice().reverse().sort((a, b) => (b[0] === p.focus) - (a[0] === p.focus) || p._act.has(b[0]) - p._act.has(a[0]))) {
    const e = p._end[id], act = p._act.has(id); if (!e.nom || (!act && (tv || e.eq === "B"))) continue; const [x, y, r, b] = poses[id], T = id === p.focus ? tn * 1.3 : act ? tn : 25, Y = tv ? y - 12 : e.eq === "B" ? y - r * 1.5 : b + T * 1.35; ctx.font = `italic ${T}px Anton`; const w = ctx.measureText(e.nom.toUpperCase()).width / 2 + 10;
    if (mis.some((o) => Math.abs(o[0] - x) < o[2] + w && Math.abs(o[1] - Y) < T * 1.05) && id !== p.focus) continue; mis.push([x, Y, w]); nomN(e.nom, x, Y, T, e.eq === "B" ? (act ? "#ff8b97" : "#c9ced8") : act ? JAUNE : "#c9ced8", act || tousAct ? 1 : 0.75);
    if (tv) { ctx.save(); ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.moveTo(x - 9, Y + 7); ctx.lineTo(x + 9, Y + 7); ctx.lineTo(x, Y + 18); ctx.fill(); ctx.restore(); }
  }
  for (const a of p.zones || []) if (a.label && uz > 0.3) { const [x, y] = proj(cm, +a.x + a.w / 2, +a.y + a.h / 2), k = back((uz - 0.3) / 0.3); ctx.save(); ctx.translate(clamp(x, 180, W - 180), y); ctx.scale(k, k); nomN(a.label, 0, 20, 56, a.couleur === "rouge" ? "#fff" : JAUNE); ctx.restore(); }
  for (const e of p.etiquettes || []) { const k = back((uz - 0.25) / 0.3), id = typeof e.sur === "string" ? e.sur : null, q = id && poses[id] ? poses[id] : (() => { const v = res(e.sur || [e.x, e.y], true); return v ? proj(cm, v[0], v[1]) : null; })(); if (k <= 0 || !q) continue; ctx.save(); ctx.translate(clamp(q[0], 200, W - 200), Math.max(150, q[1] - (tv ? 82 : 78))); ctx.rotate(-0.04); ctx.scale(k, k); ctx.font = "italic 46px Anton"; const s = String(e.texte).toUpperCase(), w = ctx.measureText(s).width + 44; ctx.fillStyle = ROUGE; ctx.beginPath(); ctx.moveTo(-w / 2 + 12, -36); ctx.lineTo(w / 2 + 12, -36); ctx.lineTo(w / 2 - 12, 30); ctx.lineTo(-w / 2 - 12, 30); ctx.fill(); ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(s, 0, 0); ctx.restore(); }
  ctx.restore();
  if (V.rejoue && !cfg.nu && us < ds - 0.1) { ctx.save(); ctx.globalAlpha = 0.65 + 0.35 * Math.sin(t * 7); ctx.fillStyle = ROUGE; ctx.beginPath(); ctx.arc(W - 262, 78, 10, 0, 7); ctx.fill(); ctx.globalAlpha = 0.95; ctx.font = "italic 38px Anton"; ctx.textBaseline = "middle"; ctx.textAlign = "left"; ctx.fillStyle = "#fff"; ctx.fillText("REPLAY", W - 240, 80); ctx.restore(); }
  if (cfg.nu) return; ambiance(); habillage(p, u, d, t);
};
// ------------------------------------------------------------------ habillage
function ambiance() { const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.52, W / 2, H / 2, W * 0.64); g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(0,0,0,0.62)"); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); }
function motsChocs(txt, x, y, taille, k, u, centre) {     // texte en italique, mot accentué sur bande rouge
  const S = segs(String(txt).toUpperCase()).map((s) => ({ a: s.a, t: s.t.trim() })).filter((s) => s.t); ctx.save(); ctx.font = `italic ${taille}px Anton`; const L = S.map((s) => ctx.measureText(s.t).width + (s.a ? taille * 0.42 : 0)), g = taille * 0.24, tot = L.reduce((a, b) => a + b + g, -g);
  if (tot > W * 0.86) { ctx.restore(); return motsChocs(txt, x, y, Math.floor(taille * W * 0.85 / tot), k, u, centre); }
  let X = centre ? -tot / 2 : 0; ctx.translate(x, y); ctx.rotate(-0.035); ctx.scale(k, k); ctx.textBaseline = "middle"; ctx.textAlign = "left";
  S.forEach((s, i) => { const ki = easeOut((u - i * 0.07) / 0.16); if (ki <= 0) return; ctx.save(); ctx.globalAlpha = ki; ctx.translate((1 - ki) * -90, 0); if (s.a) { ctx.fillStyle = ROUGE; ctx.shadowColor = "rgba(0,0,0,0.6)"; ctx.shadowBlur = 22; ctx.beginPath(); const h = taille * 0.64, e = taille * 0.12; ctx.moveTo(X + e, -h); ctx.lineTo(X + L[i] + e, -h); ctx.lineTo(X + L[i] - e, h); ctx.lineTo(X - e, h); ctx.fill(); ctx.shadowBlur = 0; ctx.fillStyle = "#fff"; ctx.fillText(s.t, X + taille * 0.2, taille * 0.05); } else { ctx.lineJoin = "round"; ctx.lineWidth = taille * 0.17; ctx.strokeStyle = "rgba(4,6,10,0.92)"; ctx.strokeText(s.t, X, taille * 0.05); ctx.fillStyle = "#fff"; ctx.fillText(s.t, X, taille * 0.05); } ctx.restore(); X += L[i] + g; });
  ctx.restore();
}
function habillage(p, u, d, t) {
  // étiquette de chapitre, discrète : tout l'écran reste au jeu
  if (cfg.chapitre) { ctx.save(); ctx.font = "italic 40px Anton"; ctx.textBaseline = "middle"; ctx.textAlign = "left"; const n = String(+cfg.chapitre || ""), s = String(cfg.titre || "").toUpperCase(), w1 = ctx.measureText(n).width + 34, w2 = ctx.measureText(s).width + 44; ctx.fillStyle = ROUGE; ctx.fillRect(56, 44, w1, 66); ctx.fillStyle = "rgba(5,7,12,0.88)"; ctx.fillRect(56 + w1, 44, w2, 66); ctx.fillStyle = "#fff"; ctx.fillText(n, 72, 79); ctx.fillText(s, 56 + w1 + 20, 79); ctx.restore(); }
  if (p.titre && u < 1.75 && !p.stats && !(p.choc && p._tc != null && p._tc < 1.9)) { const o = u > 1.5 ? 1 - (u - 1.5) / 0.25 : 1; ctx.save(); ctx.globalAlpha = o; const T = String(p.titre).trim(), M = T.includes("*") ? T : T.replace(/(\S+)$/, "*$1*"); motsChocs(M, 84, H - 170, 128, 1 + 0.35 * Math.exp(-u * 14), u, false); ctx.restore(); }
  if (p.choc && p._tc != null && u >= p._tc && u < p._tc + 1.9) { const v = u - p._tc, o = v > 1.65 ? 1 - (v - 1.65) / 0.25 : 1; ctx.save(); ctx.globalAlpha = 0.45 * o; ctx.fillStyle = "#03050a"; ctx.fillRect(0, H * 0.62, W, H * 0.38); ctx.globalAlpha = o; const e = 9 * Math.exp(-v * 9); motsChocs(p.choc, W / 2 + Math.sin(v * 80) * e, H - 190, 176, 1 + 0.6 * Math.exp(-v * 13), v, true); ctx.restore(); }
  if (p.stats && p.stats.length && u < 3.2) {
    const st = p.stats[0], v = String(st.valeur ?? ""), n = /^[\d.,]+$/.test(v) ? parseFloat(v.replace(",", ".")) : NaN, k = clamp((u - 0.1) / 0.7, 0, 1), an = !isNaN(n) && n > 1900 && n < 2100, s = isNaN(n) || an ? v : n % 1 ? (n * k).toFixed(1) : String(Math.round(n * k)), a = back(u / 0.35);
    ctx.save(); const g = ctx.createLinearGradient(W - 860, 0, W, 0); g.addColorStop(0, "rgba(3,5,10,0)"); g.addColorStop(0.55, "rgba(3,5,10,0.82)"); ctx.fillStyle = g; ctx.fillRect(W - 860, 0, 860, H); ctx.translate(W - 110, H * 0.5); ctx.scale(a, a); ctx.textAlign = "right"; ctx.textBaseline = "alphabetic"; ctx.font = "italic 330px Anton"; let z = 330; const m = ctx.measureText(s + (st.unite || "")).width; if (m > 640) { z = Math.floor(330 * 640 / m); ctx.font = `italic ${z}px Anton`; } lueur(ROUGE, -200, -z * 0.35, 460, 300, 0.4); ctx.fillStyle = "#fff"; ctx.fillText(s + (st.unite ? ` ${st.unite}` : ""), 0, 60); ctx.font = "italic 58px Anton"; const lb = String(st.label || "").toUpperCase(), lw = ctx.measureText(lb).width; ctx.fillStyle = ROUGE; ctx.fillRect(-lw - 26, 96, lw + 40, 84); ctx.fillStyle = "#fff"; ctx.fillText(lb, -4, 160); ctx.restore();
  }
  if (p.cta) sAbonner(u);
  const T = cfg.total ? (cfg.debut + t) / cfg.total : t / plans[plans.length - 1].e; ctx.fillStyle = "rgba(255,255,255,0.14)"; ctx.fillRect(0, H - 7, W, 7); ctx.fillStyle = ROUGE; ctx.fillRect(0, H - 7, W * clamp(T, 0, 1), 7);
}
function sAbonner(u) { const k = back((u - 0.15) / 0.35); if (k <= 0) return; const ok = u > 1.5, p = u > 1.32 && u < 1.52 ? 0.92 : 1; ctx.save(); ctx.translate(W / 2, H * 0.8); ctx.scale(k * p, k * p); lueur(ok ? "#9aa3b5" : ROUGE, 0, 0, 480, 200, 0.55); ctx.fillStyle = ok ? "#2b303b" : ROUGE; rr(ctx, -290, -66, 580, 132, 66); ctx.fill(); ctx.fillStyle = "#fff"; ctx.font = "italic 78px Anton"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(ok ? "SUBSCRIBED" : "SUBSCRIBE", 0, 5); if (!ok) { const m = easeOut((u - 0.5) / 0.7), x = lerp(520, 200, m), y = lerp(300, 34, m); ctx.beginPath(); for (const [a, b] of [[0, 0], [0, 58], [14, 46], [24, 70], [36, 65], [26, 41], [44, 41]]) ctx.lineTo(x + a, y + b); ctx.closePath(); ctx.lineWidth = 6; ctx.strokeStyle = "#0b0d12"; ctx.stroke(); ctx.fill(); } ctx.restore(); }
const chapitreJour = drawChapitre;
drawChapitre = function (p, u, d) {
  if (!NUIT()) return chapitreJour(p, u, d);
  ctx.fillStyle = "#07090e"; ctx.fillRect(0, 0, W, H); const z = 1 + 0.10 * u / d, r = rng(41 + (p.numero || 0));
  ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2); lueur(ROUGE, W * 0.24, H / 2, 780, 640, 0.6);
  for (let i = 0; i < 34; i++) { const y = r() * H, L = 200 + r() * 700, x = ((r() * W * 2 + u * (1800 + 2600 * r())) % (W + L * 2)) - L; ctx.fillStyle = `rgba(255,${i % 3 ? 43 : 225},${i % 3 ? 64 : 200},${0.05 + 0.13 * r()})`; ctx.fillRect(x, y, L, 2 + r() * 5); }
  const n = String(p.numero || ""), k = easeOut(u / 0.22); ctx.textBaseline = "middle"; ctx.textAlign = "left"; ctx.font = "italic 620px Anton"; const nw = ctx.measureText(n).width; ctx.lineWidth = 9; ctx.strokeStyle = ROUGE; ctx.strokeText(n, 150 - (1 - k) * 400, H / 2 + 20); ctx.fillStyle = "rgba(255,43,64,0.16)"; ctx.fillText(n, 150 - (1 - k) * 400, H / 2 + 20);
  const t = String(p.titre || "").toUpperCase(); ctx.font = "italic 190px Anton"; const L = wrapWords(ctx, t, W - nw - 420), s = Math.min(...L.map((l) => ajuste(l, (q) => `italic ${q}px Anton`, L.length > 2 ? 150 : 190, W - nw - 420)));
  L.forEach((l, i) => { const q = easeOut((u - 0.08 - i * 0.07) / 0.2); ctx.globalAlpha = q; ctx.font = `italic ${s}px Anton`; ctx.fillStyle = "#fff"; ctx.fillText(l, 150 + nw + 100 + (1 - q) * 500, H / 2 + (i - (L.length - 1) / 2) * s * 1.1 + 10); }); ctx.restore(); ambiance();
};
const listeJour = drawListe;
drawListe = function (p, u, d, t) {
  if (!NUIT()) return listeJour(p, u, d, t);
  const T = t ?? p.s + u, der = [...plans].reverse().find((q) => q.type === "terrain" && q.s <= p.s && q._vues);
  if (!p._fond) { if (der) solTele(der._vues[0].cm, T); else { ctx.fillStyle = "#07090e"; ctx.fillRect(0, 0, W, H); } const q = document.createElement("canvas"); q.width = W / 4; q.height = H / 4; const c = q.getContext("2d"); c.filter = "blur(3px) brightness(0.32)"; c.drawImage(canvas, 0, 0, q.width, q.height); p._fond = q; }
  const z = 1.05 + 0.05 * u / d; ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.drawImage(p._fond, -W / 2, -H / 2, W, H); ctx.restore(); const it = p.items || [], n = it.length || 1, h = Math.min(230, 760 / n);
  it.forEach((s, i) => { const a = (p._ti && p._ti[i] != null) ? p._ti[i] : (i / n) * d * 0.75, v = u - a; if (v <= 0) return; const k = easeOut(v / 0.2), y = H / 2 + (i - (n - 1) / 2) * h, cur = !(p._ti && p._ti[i + 1] != null ? u > p._ti[i + 1] : u > ((i + 1) / n) * d * 0.75), e = 1 + 0.25 * Math.exp(-v * 12); ctx.save(); ctx.globalAlpha = k * (cur ? 1 : 0.5); ctx.translate(210 - (1 - k) * 500, y); ctx.scale(e, e); if (cur) lueur(ROUGE, 60, 0, 230, 190, 0.6); ctx.textBaseline = "middle"; ctx.textAlign = "center"; ctx.font = `italic ${h * 0.86}px Anton`; ctx.fillStyle = ROUGE; ctx.fillText(i + 1, 60, 6); ctx.textAlign = "left"; const tx = String(s).replace(/^\s*\d+[.)]\s*/, "").toUpperCase(); ajuste(tx, (q) => `italic ${q}px Anton`, h * 0.56, W - 560); ctx.fillStyle = "#fff"; ctx.fillText(tx, 190, 6); ctx.restore(); });
  ambiance(); habillage({ ...p, titre: null, choc: null }, u, d, T);
};
// ------------------------------------------------------------------ image par image : coupes filées, coupes sèches
const _init = window.init, _frame = window.frame; let avant = null, dernierT = -1;
window.init = async (c) => { const r = await _init(c); if (NUIT()) { for (const k of ['A', 'B']) if (lum(CT[k]) < 85) CT[k] = CT[k].map((v, i) => Math.min(255, v * 1.45 + [14, 26, 62][i])); decouper(); avant = document.createElement("canvas"); avant.width = W; avant.height = H; for (const f of ["italic 40px Anton"]) try { await document.fonts.load(f); } catch (e) {} } return r; };
window.frame = (t) => {
  if (!NUIT()) return _frame(t);
  let idx = 0; for (let i = 0; i < plans.length; i++) if (t >= plans[i].s) idx = i;
  const p = plans[idx], u = t - p.s, pas = 1.5 / (cfg.fps || 30); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; drawPlan(p, t, idx);
  const C = cfg._cuts, i = C.findLastIndex((c) => c[0] <= t + 1e-6), v = i >= 0 ? t - C[i][0] : 9, D = 0.2;
  if (C[i + 1] && C[i + 1][0] - t <= pas) { const q = avant.getContext("2d"); q.clearRect(0, 0, W, H); q.drawImage(canvas, 0, 0); cfg._pret = true; }
  if (i > 0 && v < D && cfg._pret) {
    const k = easeOut(v / D), s = i % 2 ? 1 : -1;
    if (C[i][1]) {                                    // changement d'idée : panoramique filé
      const o = document.createElement("canvas"); o.width = W; o.height = H; o.getContext("2d").drawImage(canvas, 0, 0); ctx.fillStyle = "#04060a"; ctx.fillRect(0, 0, W, H); const x = s * W * k, f = Math.sin(Math.PI * Math.min(1, v / D)) * 150;
      for (let j = 0; j < 6; j++) { ctx.globalAlpha = 1 / (j + 1); const g = (j / 5 - 0.5) * f; ctx.drawImage(avant, -x + g, 0); ctx.drawImage(o, s * W - x + g, 0); } ctx.globalAlpha = 1;
    } else { ctx.globalAlpha = 0.5 * (1 - k); ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }   // changement d'angle : coupe sèche, éclat bref
  }
  dernierT = t; return canvas.toDataURL("image/jpeg", 0.92);
};
