// Format « conversation » : deux personnages (deux époques, deux objets…) qui s'écrivent dans une messagerie.
// Même interface que le plateau 3D : await init(cfg) puis frame(t) -> JPEG (dataURL), image par image.
// cfg = { W, H, seed, titre, accroche, participants: {A: {nom, statut, couleur, avatar}, B: {...}},
//         messages: [{de: "A"|"B"|"systeme", texte, image (url), reaction, s, e}] }   (s/e = voix de ce message)
"use strict";
const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
let W = 1080, H = 1920, cfg, L, imgs = {};
const FONT = "Inter, 'Noto Color Emoji', sans-serif";
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const easeOut = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
const back = (x) => { x = clamp(x, 0, 1); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const loadImage = (src) => new Promise((res) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; });

function rr(x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function wrap(text, maxW) {
  const out = [];
  // typographie française : espace insécable avant ? ! : ; » (jamais de « ? » seul en début de ligne)
  text = String(text || "").replace(/ ([?!:;»])/g, "\u00a0$1").replace(/« /g, "«\u00a0");
  for (const para of text.split("\n")) {
    let line = "";
    for (const w of para.split(/[ \t]+/)) {
      const t = line ? line + " " + w : w;
      if (ctx.measureText(t).width > maxW && line) { out.push(line); line = w; } else line = t;
    }
    out.push(line);
  }
  return out;
}

// ------------------------------------------------------------------ mise en page
function layout() {
  const land = W > H;
  const chat = land ? { x: W * 0.53, y: 0, w: W * 0.44, h: H } : { x: 0, y: 0, w: W, h: H };
  const k = chat.w / 1080 * (land ? 1.22 : 1);              // unité : 1 = 1 px d'un écran de 1080 de large
  // en vertical, tout est plus gros (lisible sur téléphone, l'écran se remplit) : k x 1,2
  if (!land) return { land, chat, k: k * 1.2, header: 210 * k, input: 250 * k, fs: 56 * k, pad: 40 * k,
                      gap: 22 * k, maxW: chat.w * 0.8, radius: 48 * k, sideM: 36 * k };
  return { land, chat, k, header: 190 * k, input: 150 * k, fs: 46 * k, pad: 34 * k,
           gap: 18 * k, maxW: chat.w * 0.74, radius: 40 * k, sideM: 34 * k };
}

function measure(m) {
  // hauteur de chaque bulle (texte + image éventuelle), calculée une seule fois
  ctx.font = `400 ${L.fs}px ${FONT}`;
  if (m.de === "systeme") { m.h = 70 * L.k; return; }
  const tw = L.maxW - 2 * L.pad;
  m.lines = m.texte ? wrap(m.texte, tw) : [];
  let w = 0; for (const l of m.lines) w = Math.max(w, ctx.measureText(l).width);
  const im = m.image && imgs[m.image];
  m.imgH = 0;
  if (im) {
    m.imgW = L.maxW; m.imgH = clamp(L.maxW * im.height / im.width, L.maxW * 0.55, L.maxW * 1.15);
    w = Math.max(w, L.maxW - 2 * L.pad);
  }
  m.w = Math.min(L.maxW, w + 2 * L.pad);
  if (im) m.w = L.maxW;
  m.h = (m.lines.length ? m.lines.length * L.fs * 1.28 + 2 * L.pad * 0.72 : 0) + m.imgH;
}

window.init = async (c) => {
  cfg = c; W = c.W; H = c.H;
  canvas.width = W; canvas.height = H;
  L = layout();
  const all = c.messages.map((m) => m.texte || "").join(" ") + (c.titre || "") + (c.accroche || "");
  await document.fonts.load(`400 40px Inter`, all); await document.fonts.load(`700 40px Inter`, all);
  await document.fonts.load(`40px 'Noto Color Emoji'`, all); await document.fonts.load(`100px Anton`);
  for (const m of c.messages) if (m.image && !imgs[m.image]) imgs[m.image] = await loadImage(m.image);
  for (const m of c.messages) measure(m);
  window.ready = true;
  return true;
};

// ------------------------------------------------------------------ dessin
function avatar(p, x, y, r) {
  ctx.save();
  const g = ctx.createLinearGradient(x - r, y - r, x + r, y + r);
  g.addColorStop(0, p.couleur || "#5b7cfa"); g.addColorStop(1, shade(p.couleur || "#5b7cfa", -0.35));
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
  ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  const txt = String(p.avatar || p.nom || "?").slice(0, 4);
  let fs = r * (txt.length > 2 ? 0.62 : 0.9); ctx.font = `700 ${fs}px ${FONT}`;
  while (ctx.measureText(txt).width > r * 1.6 && fs > 8) { fs -= 2; ctx.font = `700 ${fs}px ${FONT}`; }
  ctx.fillText(txt, x, y + r * 0.04); ctx.restore();
}
function shade(hex, amt) {
  const n = parseInt(hex.replace("#", ""), 16); let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  const f = (v) => clamp(Math.round(amt < 0 ? v * (1 + amt) : v + (255 - v) * amt), 0, 255);
  return `rgb(${f(r)},${f(g)},${f(b)})`;
}

function background(t) {
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, "#0d0e13"); g.addColorStop(1, "#15161d");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  if (L.land) {                                       // panneau gauche : dernière image partagée, en grand (Ken Burns)
    const shown = cfg.messages.filter((m) => m.image && imgs[m.image] && t >= m.s);
    const P = { x: W * 0.035, y: H * 0.07, w: W * 0.46, h: H * 0.86 };
    if (shown.length) {
      const m = shown[shown.length - 1], im = imgs[m.image];
      const k = clamp((t - m.s) / 0.5, 0, 1), z = 1.04 + 0.05 * clamp((t - m.s) / 12, 0, 1);
      ctx.save(); rr(P.x, P.y, P.w, P.h, 36); ctx.clip();
      const s = Math.max(P.w / im.width, P.h / im.height) * z;
      ctx.globalAlpha = k; ctx.drawImage(im, P.x + (P.w - im.width * s) / 2, P.y + (P.h - im.height * s) / 2, im.width * s, im.height * s);
      ctx.restore(); ctx.globalAlpha = 1;
    } else {
      ctx.fillStyle = "#1b1c24"; rr(P.x, P.y, P.w, P.h, 36); ctx.fill();
    }
    ctx.fillStyle = "rgba(255,255,255,0.92)"; ctx.font = `700 ${H * 0.045}px ${FONT}`; ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    const tl = wrap(cfg.titre || "", P.w - 60).slice(0, 2);
    const grd = ctx.createLinearGradient(0, P.y + P.h - 220, 0, P.y + P.h);
    grd.addColorStop(0, "rgba(0,0,0,0)"); grd.addColorStop(1, "rgba(0,0,0,0.75)");
    ctx.save(); rr(P.x, P.y, P.w, P.h, 36); ctx.clip(); ctx.fillStyle = grd; ctx.fillRect(P.x, P.y + P.h - 220, P.w, 220); ctx.restore();
    ctx.fillStyle = "#fff";
    tl.forEach((l, i) => ctx.fillText(l, P.x + 36, P.y + P.h - 40 - (tl.length - 1 - i) * H * 0.055));
  }
}

function header(t) {
  const { chat, k } = L, h = L.header, A = cfg.participants.A, B = cfg.participants.B;
  ctx.fillStyle = "rgba(22,23,30,0.96)"; ctx.fillRect(chat.x, chat.y, chat.w, h);
  ctx.fillStyle = "rgba(255,255,255,0.08)"; ctx.fillRect(chat.x, chat.y + h - 2, chat.w, 2);
  ctx.strokeStyle = "#4f8cff"; ctx.lineWidth = 7 * k; ctx.lineCap = "round";          // retour
  ctx.beginPath(); ctx.moveTo(chat.x + 62 * k, chat.y + h * 0.36); ctx.lineTo(chat.x + 40 * k, chat.y + h * 0.56);
  ctx.lineTo(chat.x + 62 * k, chat.y + h * 0.76); ctx.stroke();
  avatar(A, chat.x + 150 * k, chat.y + h * 0.56, 52 * k);
  ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
  ctx.fillStyle = "#fff"; ctx.font = `700 ${44 * k}px ${FONT}`;
  ctx.fillText(String(A.nom || "").slice(0, 26), chat.x + 222 * k, chat.y + h * 0.53);
  const typingA = cfg.messages.some((m) => m.de === "A" && t >= m.s - m.tape && t < m.s);
  ctx.font = `400 ${32 * k}px ${FONT}`; ctx.fillStyle = typingA ? "#4f8cff" : "rgba(255,255,255,0.55)";
  ctx.fillText(typingA ? (cfg.txt_ecrit || "écrit…") : (A.statut || cfg.txt_en_ligne || "en ligne"), chat.x + 222 * k, chat.y + h * 0.78);
  // l'autre participant en petit à droite (on sait qui écrit à qui)
  avatar(B, chat.x + chat.w - 80 * k, chat.y + h * 0.56, 34 * k);
}

function inputBar(t) {
  const { chat, k } = L, h = L.input, y = chat.y + chat.h - h;
  ctx.fillStyle = "rgba(22,23,30,0.96)"; ctx.fillRect(chat.x, y, chat.w, h);
  const fx = chat.x + 40 * k, fw = chat.w - 170 * k, fy = y + 30 * k, fh = 92 * k;
  ctx.fillStyle = "#23242d"; rr(fx, fy, fw, fh, fh / 2); ctx.fill();
  // B tape son message dans le champ avant de l'envoyer
  const mB = cfg.messages.find((m) => m.de === "B" && t >= m.s - m.tape && t < m.s);
  ctx.textAlign = "left"; ctx.textBaseline = "middle"; ctx.font = `400 ${38 * k}px ${FONT}`;
  if (mB && mB.texte) {
    const k2 = clamp((t - (mB.s - mB.tape)) / mB.tape, 0, 1);
    let txt = mB.texte.slice(0, Math.round(mB.texte.length * k2));
    while (ctx.measureText(txt).width > fw - 60 * k && txt.length > 1) txt = txt.slice(1);
    ctx.fillStyle = "#fff"; ctx.fillText(txt + (Math.floor(t * 3) % 2 ? "|" : ""), fx + 32 * k, fy + fh / 2);
  } else {
    ctx.fillStyle = "rgba(255,255,255,0.35)"; ctx.fillText("Message", fx + 32 * k, fy + fh / 2);
  }
  ctx.fillStyle = mB ? "#2f7bff" : "#3a3b46"; ctx.beginPath(); ctx.arc(chat.x + chat.w - 75 * k, fy + fh / 2, 44 * k, 0, 7); ctx.fill();
  ctx.fillStyle = "#fff"; ctx.beginPath();                                          // flèche d'envoi
  const cx = chat.x + chat.w - 75 * k, cy = fy + fh / 2;
  ctx.moveTo(cx - 18 * k, cy + 4 * k); ctx.lineTo(cx, cy - 18 * k); ctx.lineTo(cx + 18 * k, cy + 4 * k); ctx.lineTo(cx + 6 * k, cy + 4 * k);
  ctx.lineTo(cx + 6 * k, cy + 18 * k); ctx.lineTo(cx - 6 * k, cy + 18 * k); ctx.lineTo(cx - 6 * k, cy + 4 * k); ctx.closePath(); ctx.fill();
}

function bubble(m, x, y, t, speaking) {
  const { k } = L, right = m.de === "B";
  const ap = clamp((t - m.s) / 0.28, 0, 1), sc = 0.86 + 0.14 * back(ap);
  ctx.save();
  ctx.globalAlpha = easeOut(ap * 1.6);
  const ox = right ? x + m.w : x, oy = y + m.h;
  ctx.translate(ox, oy); ctx.scale(sc, sc); ctx.translate(-ox, -oy + (1 - easeOut(ap)) * 30 * k);
  if (speaking) { ctx.shadowColor = right ? "rgba(70,140,255,0.55)" : "rgba(255,255,255,0.25)"; ctx.shadowBlur = 34 * k; }
  if (right) {
    const g = ctx.createLinearGradient(x, y, x, y + m.h); g.addColorStop(0, "#3b8bff"); g.addColorStop(1, "#1463f3");
    ctx.fillStyle = g;
  } else ctx.fillStyle = "#26272f";
  rr(x, y, m.w, m.h, L.radius); ctx.fill(); ctx.shadowBlur = 0;
  let ty = y;
  const im = m.image && imgs[m.image];
  if (im) {
    ctx.save(); rr(x, y, m.w, m.imgH, L.radius); ctx.clip();
    const s = Math.max(m.w / im.width, m.imgH / im.height);
    ctx.drawImage(im, x + (m.w - im.width * s) / 2, y + (m.imgH - im.height * s) / 2, im.width * s, im.height * s);
    if (m.legende) {                                   // légende de l'archive (lieu, année) en bas de la photo
      const gl = ctx.createLinearGradient(0, y + m.imgH - 90 * k, 0, y + m.imgH);
      gl.addColorStop(0, "rgba(0,0,0,0)"); gl.addColorStop(1, "rgba(0,0,0,0.7)");
      ctx.fillStyle = gl; ctx.fillRect(x, y + m.imgH - 90 * k, m.w, 90 * k);
      ctx.fillStyle = "rgba(255,255,255,0.9)"; ctx.font = `600 ${28 * k}px ${FONT}`; ctx.textAlign = "left";
      ctx.fillText(String(m.legende).slice(0, 40), x + 24 * k, y + m.imgH - 24 * k);
    }
    ctx.restore(); ty += m.imgH;
  }
  ctx.fillStyle = "#fff"; ctx.font = `400 ${L.fs}px ${FONT}`; ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
  m.lines.forEach((l, i) => ctx.fillText(l, x + L.pad, ty + L.pad * 0.72 + L.fs * (0.98 + i * 1.28)));
  if (m.reaction && t > m.s + 0.9) {                    // réaction : petit badge qui « pop »
    const kr = back((t - m.s - 0.9) / 0.3), rx = right ? x + 18 * k : x + m.w - 18 * k, ry = y + m.h + 6 * k;
    ctx.globalAlpha = 1; ctx.fillStyle = "#30313b"; ctx.beginPath(); ctx.arc(rx, ry, 34 * k * kr, 0, 7); ctx.fill();
    ctx.strokeStyle = "#0d0e13"; ctx.lineWidth = 5 * k; ctx.stroke();
    ctx.font = `${38 * k * kr}px ${FONT}`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(m.reaction, rx, ry + 2 * k);
  }
  ctx.restore();
}

function typing(side, x, y, t) {
  const { k } = L, w = 150 * k, h = 92 * k;
  ctx.fillStyle = "#26272f"; rr(x, y, w, h, h / 2); ctx.fill();
  for (let i = 0; i < 3; i++) {
    const b = Math.sin(t * 9 - i * 0.9) * 0.5 + 0.5;
    ctx.fillStyle = `rgba(255,255,255,${0.35 + 0.5 * b})`;
    ctx.beginPath(); ctx.arc(x + 42 * k + i * 33 * k, y + h / 2 - b * 9 * k, 11 * k, 0, 7); ctx.fill();
  }
}

function systemLine(m, cx, y) {
  const { k } = L;
  ctx.font = `600 ${30 * k}px ${FONT}`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  const w = ctx.measureText(m.texte).width + 50 * k;
  ctx.fillStyle = "rgba(255,255,255,0.08)"; rr(cx - w / 2, y + 8 * k, w, 54 * k, 27 * k); ctx.fill();
  ctx.fillStyle = "rgba(255,255,255,0.6)"; ctx.fillText(m.texte, cx, y + 35 * k);
}

let scrollY = 0, scrollT = -1;
window.frame = (t) => {
  background(t);
  const { chat, k } = L;
  const top = chat.y + L.header + 20 * k, bottom = chat.y + chat.h - L.input - 24 * k;
  // pile des messages visibles (et bulle « écrit… » de A)
  const vis = cfg.messages.filter((m) => t >= m.s);
  const typA = cfg.messages.find((m) => m.de === "A" && t >= m.s - m.tape && t < m.s);
  let total = vis.reduce((a, m) => a + m.h + L.gap + (m.reaction ? 26 * k : 0), 0) + (typA ? 92 * k + L.gap : 0);
  // défilement doux : le dernier message reste juste au-dessus de la barre de saisie
  const target = Math.max(0, total - (bottom - top));
  scrollY = scrollT < 0 ? target : scrollY + (target - scrollY) * Math.min(1, (t - scrollT) * 9);
  scrollT = t;
  ctx.save(); ctx.beginPath(); ctx.rect(chat.x, top - 20 * k, chat.w, bottom - top + 20 * k); ctx.clip();
  let y = top - scrollY;
  const speakingIdx = cfg.messages.findIndex((m) => t >= m.s && t < m.e);
  for (const m of vis) {
    if (y + m.h > top - 300 * k && y < bottom + 50) {
      if (m.de === "systeme") systemLine(m, chat.x + chat.w / 2, y);
      else bubble(m, m.de === "B" ? chat.x + chat.w - L.sideM - m.w : chat.x + L.sideM, y, t, cfg.messages.indexOf(m) === speakingIdx);
    }
    y += m.h + L.gap + (m.reaction ? 26 * k : 0);
  }
  if (typA) typing("A", chat.x + L.sideM, y, t);
  ctx.restore();
  header(t);
  inputBar(t);
  // accroche (shorts) : énorme, sur fond assombri, pendant ~2,2 s
  if (cfg.accroche && t < 2.4) {
    const a = t < 2.0 ? 1 : 1 - (t - 2.0) / 0.4;
    ctx.fillStyle = `rgba(0,0,0,${0.55 * a})`; ctx.fillRect(0, 0, W, H);
    ctx.globalAlpha = a; ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    let fs = W * (L.land ? 0.06 : 0.13); ctx.font = `${fs}px Anton`;
    const lines = wrap(String(cfg.accroche).toUpperCase(), W * 0.84);
    const sc = 1 + 0.06 * (1 - easeOut(t / 0.5));
    ctx.save(); ctx.translate(W / 2, H * 0.42); ctx.scale(sc, sc);
    lines.forEach((l, i) => { ctx.lineWidth = fs * 0.12; ctx.strokeStyle = "rgba(0,0,0,0.85)"; ctx.strokeText(l, 0, (i - (lines.length - 1) / 2) * fs * 1.08);
      ctx.fillText(l, 0, (i - (lines.length - 1) / 2) * fs * 1.08); });
    ctx.restore(); ctx.globalAlpha = 1;
  }
  return canvas.toDataURL("image/jpeg", 0.92);
};
