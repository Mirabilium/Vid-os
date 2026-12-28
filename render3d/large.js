// Films larges (16:9) en pixel : décors et objets propres au format, 320 x 180. Les Shorts (verticaux) ne passent jamais ici.
const _decor = decor;
decor = function (name, u, seed) {
  if (W <= H) return _decor(name, u, seed);
  const w = pw(), h = ph(), G = Math.round(h * 0.58), r = rng(seed);
  switch (name) {
    case "cuisine": {                                  // sous l'évier : meuble ouvert, tuyau, goutte
      P(0, 0, w, h, "#e7dcc6"); for (let x = 0; x < w; x += 16) for (let y = 0; y < 62; y += 10) P(x + ((y / 10) % 2) * 8, y, 15, 9, "#f3ecdc");
      P(0, 62, w, 7, "#b98a5a"); P(0, 69, w, h, "#a87848"); for (const x of [6, 84, 236]) { P(x, 75, 72, 74, "#c2935f"); P(x + 62, 108, 4, 10, "#5a3c22"); }
      P(160, 73, 74, 80, "#2c2019"); P(150, 46, 92, 16, "#cfd6dd"); P(156, 50, 80, 12, "#9aa5b0"); P(192, 26, 5, 22, "#aeb8c2"); P(178, 26, 18, 5, "#aeb8c2"); P(178, 31, 4, 6, "#aeb8c2");
      P(192, 73, 7, 26, "#8b97a3"); P(192, 96, 24, 7, "#8b97a3"); P(209, 96, 7, 40, "#8b97a3"); { const k = (u * 0.9) % 1; P(194, 104 + k * 40, 2, 4, "#7fd0ff"); }
      P(0, 153, w, h, "#7d8894"); for (let x = 0; x < w; x += 24) P(x, 153, 1, h, "#6a7581"); P(14, 12, 44, 34, "#9fd0f0"); P(35, 12, 2, 34, "#fff"); P(14, 28, 44, 2, "#fff"); break;
    }
    case "tunnel": {                                   // tunnel des joueurs : lumière du stade au bout
      P(0, 0, w, h, "#161c2c"); for (let i = 0; i < 7; i++) { const k = i / 7, a = k * 118, b = k * 44; P(a, b, w - 2 * a, h - 2 * b, ["#1a2236", "#1e2840", "#232f4b", "#293757", "#304065", "#3a4d78", "#4a608f"][i]); }
      const gl = 0.85 + 0.15 * Math.sin(u * 3); P(118, 50, 84, 60, `rgba(255,250,225,${gl})`); P(118, 92, 84, 18, "#58b74c"); for (let x = 120; x < 200; x += 3) if (r() < 0.8) P(x, 80 + r() * 8, 2, 2, ["#e6403c", "#3a7bff", "#ffd84a", "#fff"][(r() * 4) | 0]);
      for (let i = 0; i < 5; i++) { P(20 + i * 22, 6 + i * 8, 16, 3, "#fff6cf"); P(w - 36 - i * 22, 6 + i * 8, 16, 3, "#fff6cf"); }
      P(0, 128, w, h, "#2a3044"); for (let y = 128; y < h; y += 9) P(0, y, w, 1, "#343c54"); break;
    }
    case "hotel": {
      P(0, 0, w, h, "#7c2f3c"); for (let x = 0; x < w; x += 20) P(x, 0, 9, 112, "#87384a"); P(0, 0, w, 7, "#d9b45a"); for (const x of [40, 160, 280]) { P(x - 1, 7, 2, 14, "#d9b45a"); P(x - 14, 21, 28, 5, "#ffe9a8"); P(x - 9, 26, 18, 4, "#ffd76a"); }
      P(176, 66, 126, 48, "#5a3b22"); P(170, 60, 138, 7, "#8a5e36"); for (let i = 0; i < 4; i++) P(184 + i * 30, 74, 22, 32, "#6b4729"); P(196, 32, 84, 22, "#3b2616"); for (let i = 0; i < 12; i++) P(200 + (i % 6) * 13, 35 + (i / 6 | 0) * 9, 5, 6, "#d9b45a"); P(258, 53, 8, 6, "#d9b45a");
      P(0, 112, w, h, "#d8c7a0"); for (let y = 112, j = 0; y < h; y += 14, j++) for (let x = (j % 2) * 14; x < w; x += 28) P(x, y, 14, 14, "#c9b68a"); P(0, 112, w, 2, "#a98f5c"); break;
    }
    case "resto": {
      P(0, 0, w, h, "#28405c"); for (let i = 0; i < 4; i++) { P(16 + i * 78, 14, 56, 56, "#9fd0f0"); P(16 + i * 78, 50, 56, 20, "#6fae5a"); P(43 + i * 78, 14, 2, 56, "#e8edf5"); }
      P(0, 84, w, h, "#3a2c20"); for (let x = 0; x < w; x += 22) P(x, 84, 1, h, "#33261b"); break;
    }
    case "vestiaire": {
      P(0, 0, w, h, "#2b3e66"); for (let i = 0; i < 11; i++) { const x = 4 + i * 29; P(x, 12, 26, 90, "#22335a"); P(x + 2, 16, 22, 32, "#e8edf5"); P(x + 9, 24, 8, 8, "#d0302f"); P(x + 5, 54, 16, 22, "#d0302f"); }
      P(0, 102, w, 7, "#8a6a48"); P(0, 109, w, h, "#3a3f4a"); for (let x = 0; x < w; x += 12) P(x, 109, 1, h, "#333842"); break;
    }
    case "inondation": {
      _large("vestiaire", u, seed); P(0, 122, w, h, "rgba(90,170,230,0.72)"); for (let i = 0; i < 26; i++) P((r() * w + u * 12) % w, 124 + r() * 54, 12, 1, "rgba(255,255,255,0.55)");
      for (let i = 0; i < 40; i++) { const k = (u * 1.4 + r()) % 1, a = -0.9 + r() * 1.8; P(40 + a * k * 70, 40 + k * k * 96 - k * 26, 2, 3, "#bfe6ff"); } P(34, 36, 10, 8, "#aeb8c2"); break;
    }
    case "chambre": {
      P(0, 0, w, h, "#2f2a44"); P(24, 18, 62, 58, "#0d1530"); for (let i = 0; i < 14; i++) P(26 + r() * 56, 20 + r() * 52, 1, 1, "#fff"); P(54, 18, 2, 58, "#4a4366"); P(24, 46, 62, 2, "#4a4366"); P(150, 90, 120, 26, "#e8e1d4"); P(150, 80, 30, 12, "#fff"); P(262, 70, 8, 60, "#6d4a26"); P(180, 92, 90, 24, "#3a5b9a");
      P(0, 122, w, h, "#4a3a30"); break;
    }
    case "rue_nuit": {
      bands(0, G, ["#0a0e22", "#121836", "#1a2148"]); for (let i = 0; i < 14; i++) { const bx = i * 25 - 5, bh = 44 + (i * 41 % 46); P(bx, G - bh, 23, bh, "#161b30"); for (let wy = G - bh + 6; wy < G - 6; wy += 8) for (let wx = bx + 3; wx < bx + 20; wx += 6) if (r() < 0.45) P(wx, wy, 3, 4, "#f2d06a"); }
      P(0, G, w, h, "#2a2d36"); for (let x = 0; x < w; x += 20) P(x, G + 40, 10, 2, "#d9d9d9"); break;
    }
    case "dimanche": {                                 // terrain de quartier : grillage, immeubles, herbe usée
      bands(0, G, ["#b9c3cc", "#c5cdd4", "#d0d6da"]); for (let i = 0; i < 14; i++) { const bx = i * 25 - 6, bh = 26 + (i * 29 % 20); P(bx, G - bh, 24, bh, i % 2 ? "#8c6a5a" : "#7a5c50"); for (let wy = G - bh + 5; wy < G - 8; wy += 9) { P(bx + 4, wy, 4, 5, "#dfe6ec"); P(bx + 14, wy, 4, 5, "#dfe6ec"); } }
      for (let x = 0; x < w; x += 6) P(x, G - 14, 1, 14, "#8f979e"); P(0, G - 14, w, 1, "#8f979e"); grass(G); for (let i = 0; i < 26; i++) P(r() * w, G + 6 + r() * (h - G - 8), 10, 3, "#8a6d3f"); break;
    }
    case "entrainement": {                             // centre d'entraînement : grillage, plots, collines
      bands(0, G, ["#8fc7ec", "#a5d3f0", "#bfe1f4"]); for (let i = 0; i < 9; i++) P(i * 40 - 14, G - 34 - (i * 13 % 14), 54, 48, i % 2 ? "#5f9e63" : "#6cab6d"); for (let x = 0; x < w; x += 7) P(x, G - 26, 1, 26, "#dbe4ea"); P(0, G - 26, w, 1, "#dbe4ea"); P(0, G - 13, w, 1, "#dbe4ea");
      P(118, G - 40, 84, 26, "#c4202e"); P(122, G - 36, 76, 3, "#fff"); P(122, G - 29, 52, 3, "#fff"); grass(G); for (let i = 0; i < 9; i++) { const x = 24 + i * 34, y = G + 14 + (i % 3) * 20; P(x, y, 5, 3, "#ff8a2b"); P(x + 1, y - 3, 3, 3, "#ff8a2b"); } break;
    }
    case "infirmerie": {
      P(0, 0, w, h, "#d4ebe7"); for (let x = 0; x < w; x += 20) P(x, 0, 1, 112, "#c2dfda"); for (let y = 0; y < 112; y += 16) P(0, y, w, 1, "#c2dfda"); P(30, 18, 40, 40, "#fff"); P(46, 23, 8, 30, "#e23b3b"); P(35, 34, 30, 8, "#e23b3b");
      P(236, 14, 60, 74, "#fff"); for (let i = 0; i < 3; i++) { P(240, 20 + i * 22, 52, 17, "#e2edf0"); for (let j = 0; j < 5; j++) P(244 + j * 9, 26 + i * 22, 5, 11, ["#e6803c", "#3a7bff", "#58b74c", "#f2c230"][(i + j) % 4]); }
      P(0, 112, w, h, "#9dbcb8"); P(104, 118, 116, 9, "#fff"); P(104, 127, 116, 5, "#4aa3a0"); P(110, 132, 5, 24, "#7f8f94"); P(208, 132, 5, 24, "#7f8f94"); P(104, 110, 24, 8, "#eef6f8"); break;
    }
    case "avion": {                                    // cabine : hublots, nuages qui filent, rangées de sièges
      P(0, 0, w, h, "#e6e9ee"); P(0, 0, w, 16, "#cfd5de"); for (let i = 0; i < 7; i++) { const x = 12 + i * 45; P(x - 2, 30, 30, 38, "#c3cad4"); P(x, 32, 26, 34, "#6fb6ec"); const c = (x * 3 - u * 26) % 60; px.save(); px.beginPath(); px.rect(x, 32, 26, 34); px.clip(); P(x + ((c + 60) % 60) - 22, 50 + i % 3 * 4, 20, 5, "#fff"); P(x + ((c + 90) % 60) - 22, 42, 12, 3, "#eaf6ff"); px.restore(); }
      P(0, 88, w, h, "#8f98a8"); for (let i = 0; i < 9; i++) { P(i * 38 - 6, 84, 27, 44, "#b8283a"); P(i * 38 - 3, 80, 21, 9, "#f0ece2"); } P(0, 128, w, h, "#4b5468"); for (let x = 0; x < w; x += 10) P(x, 128, 1, h, "#444c5f"); break;
    }
    case "presse": {                                   // conférence : panneau, table, micros
      P(0, 0, w, h, "#1d2a4c"); for (let i = 0; i < 8; i++) for (let j = 0; j < 4; j++) { const x = 8 + i * 40, y = 8 + j * 26; P(x, y, 26, 14, (i + j) % 2 ? "#c4202e" : "#f4f0e6"); P(x + 5, y + 5, 16, 4, (i + j) % 2 ? "#f4f0e6" : "#1d2a4c"); }
      P(0, 114, w, h, "#141c33"); for (let i = 0; i < 4; i++) if (Math.floor(u * 7 + i * 1.7) % 5 === 0) { const fx = 20 + ((i * 97 + Math.floor(u * 7) * 41) % 280); P(fx - 7, 152, 14, 3, "#fff"); P(fx - 2, 146, 4, 14, "#fff"); } break;
    }
    case "banc_touche": {                              // l'abri des remplaçants, stade derrière
      _large("stade_nuit", u, seed); P(26, 40, 268, 74, "rgba(20,28,48,0.93)"); P(20, 34, 280, 8, "#dfe6ee"); P(26, 42, 268, 3, "#8fa0b8"); for (let i = 0; i < 9; i++) { P(32 + i * 29, 76, 24, 30, "#c4202e"); P(34 + i * 29, 70, 20, 10, "#8e1722"); } P(26, 106, 268, 6, "#39445c"); break;
    }
    case "cuisine_famille": {                          // la cuisine de la mère de l'autre Sam : chaude, guirlande, photos
      P(0, 0, w, h, "#f0c987"); for (let x = 0; x < w; x += 18) P(x, 0, 8, 110, "#f4d49b"); P(210, 16, 60, 50, "#ffe9b8"); P(210, 16, 60, 50, "rgba(120,190,240,0.75)"); P(239, 16, 2, 50, "#fff"); P(210, 40, 60, 2, "#fff"); P(204, 12, 14, 58, "#d8574a"); P(262, 12, 14, 58, "#d8574a");
      P(18, 58, 66, 54, "#e9e4da"); P(18, 84, 66, 1, "#b7b0a2"); P(76, 66, 3, 12, "#8d8778"); for (let i = 0; i < 4; i++) P(100 + i * 24, 26 + (i % 2) * 8, 15, 18, "#7a5230"), P(102 + i * 24, 28 + (i % 2) * 8, 11, 14, ["#9fd0f0", "#a8d59a", "#f0b0a0", "#d9c5f0"][i]);
      for (let i = 0; i < 21; i++) P(i * 16, 5 + Math.round(Math.sin(i * 0.9) * 2), 9, 7, ["#c4202e", "#fff", "#2a56b0"][i % 3]); P(0, 112, w, h, "#b98a5a"); for (let y = 112; y < h; y += 11) P(0, y, w, 1, "#a67a4e"); break;
    }
    case "tables_seules": case "tables_ensemble": {     // le dîner : 25 tables d'une personne, puis une seule grande
      _large("resto", u, seed); P(0, 84, w, h, "#4a382a"); for (let x = 0; x < w; x += 22) P(x, 84, 1, h, "#413124");
      if (name === "tables_ensemble") { P(12, 128, w - 24, 10, "#f4efe2"); P(12, 138, w - 24, 3, "#c9bfa8"); for (let i = 0; i < 11; i++) { P(24 + i * 26, 125, 12, 3, "#fff"); P(27 + i * 26, 123, 6, 3, ["#58b74c", "#e6803c", "#c4202e"][i % 3]); } for (const x of [18, 110, 204, 296]) P(x, 141, 5, 22, "#8a6a48"); }
      break;
    }
    case "porte4": {                                   // la porte 4 du stade, la nuit
      P(0, 0, w, h, "#0d1226"); for (let i = 0; i < 40; i++) P(r() * w, r() * 40, 1, 1, "#fff"); P(0, 34, w, 80, "#58627a"); for (let x = 0; x < w; x += 24) P(x, 34, 2, 80, "#4b546a"); P(116, 46, 88, 68, "#20283c"); P(122, 52, 76, 62, "#ffe9a8"); P(159, 52, 2, 62, "#d9b45a");
      P(126, 18, 68, 24, "#c4202e"); P(128, 20, 64, 20, "#d93a46"); { const X = 150; P(X, 24, 3, 8, "#fff"); P(X, 31, 13, 3, "#fff"); P(X + 9, 24, 3, 14, "#fff"); } P(0, 114, w, h, "#343b4e"); for (let y = 122; y < h; y += 12) P(0, y, w, 1, "#2c3243"); break;
    }
    case "route": {                                    // route de nuit pour le car
      bands(0, 74, ["#1b1f48", "#34306a", "#6a4480"]); for (let i = 0; i < 9; i++) P(((i * 47 - u * 14) % 380 + 380) % 380 - 40, 62 - (i * 17 % 18), 46, 44, "#1a2140"); P(0, 92, w, h, "#2b3a34"); P(0, 112, w, 46, "#33363f"); for (let i = 0; i < 9; i++) P(((i * 44 - u * 130) % 396 + 396) % 396 - 30, 134, 22, 3, "#f0e6c0"); break;
    }
    case "rue_jour": {                                 // rue de maisons, le matin
      bands(0, G, ["#8fc7ec", "#a9d6f2", "#c9e6f6"]); for (let i = 0; i < 6; i++) { const x = i * 58 - 12, c = ["#c98a6a", "#e2cfa8", "#a9b8c4"][i % 3]; P(x, G - 58, 54, 58, c); P(x - 2, G - 64, 58, 8, "#6a4a42"); P(x + 6, G - 70, 40, 7, "#6a4a42"); for (const k of [8, 32]) { P(x + k, G - 48, 13, 15, "#fff"); P(x + k + 1, G - 47, 11, 13, "#7fb4d8"); } P(x + 8, G - 24, 11, 24, ["#2f6fb0", "#c4202e", "#3f7a4c"][i % 3]); P(x + 30, G - 24, 16, 14, "#fff"); P(x + 31, G - 23, 14, 12, "#7fb4d8"); }
      P(0, G, w, 14, "#c3c7cc"); P(0, G + 13, w, 2, "#8d9298"); P(0, G + 15, w, h, "#4d525c"); for (let x = 6; x < w; x += 34) P(x, G + 58, 18, 3, "#e8e4d2"); break;
    }
    case "drain": {                                    // derrière le banc : la grille d'évacuation, vue sur le but
      _large("stade_nuit", u, seed); P(0, 142, w, h, "#4a5366"); P(0, 142, w, 2, "#6b7690"); P(112, 156, 96, 14, "#232a38"); for (let i = 0; i < 12; i++) P(115 + i * 8, 158, 4, 10, "#0f141e"); break;
    }
    default: return _decor(name, u, seed);
  }
};
const _large = decor;
const _objetPx = objetPx;
objetPx = function (type, x, y, u) {
  if (type === "caisse") { P(x - 15, y - 14, 30, 14, "#d0302f"); P(x - 15, y - 14, 30, 3, "#e85a50"); P(x - 7, y - 20, 14, 2, "#2a2f3c"); P(x - 7, y - 20, 2, 6, "#2a2f3c"); P(x + 5, y - 20, 2, 6, "#2a2f3c"); P(x - 2, y - 9, 4, 4, "#ffd84a"); }
  else if (type === "survet") { const R = "#d0302f", O = "#8e1722"; P(x - 21, y - 36, 8, 25, R); P(x + 13, y - 36, 8, 25, R); P(x - 21, y - 36, 2, 25, "#fff"); P(x + 19, y - 36, 2, 25, "#fff"); P(x - 13, y - 38, 26, 25, R); P(x - 13, y - 34, 1, 21, O); P(x + 12, y - 34, 1, 21, O); P(x - 1, y - 36, 2, 23, "#fff"); P(x - 6, y - 41, 12, 4, O); P(x + 4, y - 31, 5, 5, "#ffd84a"); P(x - 13, y - 14, 26, 2, O); P(x - 21, y - 12, 8, 2, O); P(x + 13, y - 12, 8, 2, O); P(x - 11, y - 11, 10, 12, "#1b1f2a"); P(x + 1, y - 11, 10, 12, "#1b1f2a"); P(x - 11, y - 11, 2, 12, "#fff"); P(x + 9, y - 11, 2, 12, "#fff"); { const k = Math.floor(u * 3) % 3; P(x - 26 + k * 24, y - 44 + (k % 2) * 6, 3, 3, "#fff6cf"); } }
  else if (type === "gateau") { P(x - 14, y - 12, 28, 12, "#f3d9b0"); P(x - 14, y - 15, 28, 4, "#ffffff"); P(x - 14, y - 7, 28, 2, "#e4574a"); P(x - 1, y - 22, 2, 7, "#3a7bff"); P(x - 1, y - 25 + (Math.sin(u * 14) > 0 ? 0 : 1), 2, 3, "#ffb43a"); }
  else if (type === "oeufs") { P(x - 14, y - 5, 28, 4, "#e8edf5"); P(x - 10, y - 9, 11, 5, "#ffffff"); P(x - 6, y - 10, 4, 4, "#ffb43a"); P(x + 1, y - 8, 9, 4, "#ffffff"); P(x + 4, y - 9, 3, 3, "#ffb43a"); }
  else if (type === "table") { P(x - 60, y - 16, 120, 5, "#b98a5a"); P(x - 54, y - 11, 5, 14, "#7a5230"); P(x + 49, y - 11, 5, 14, "#7a5230"); }
  else if (type === "mail") { P(x - 34, y - 60, 68, 46, "#f7f3e8"); P(x - 34, y - 60, 68, 9, "#d0302f"); P(x - 28, y - 46, 40, 3, "#2a2f3c"); P(x - 28, y - 39, 56, 2, "#9aa0aa"); P(x - 28, y - 34, 50, 2, "#9aa0aa"); P(x - 28, y - 29, 54, 2, "#9aa0aa"); P(x - 28, y - 22, 30, 4, "#2f9e6e"); }
  else if (type === "gateau2") { P(x - 16, y - 13, 32, 13, "#f3d9b0"); P(x - 16, y - 17, 32, 5, "#ffffff"); P(x - 16, y - 8, 32, 2, "#c4202e"); for (const k of [-7, 5]) { P(x + k, y - 25, 2, 8, "#3a7bff"); P(x + k, y - 28 + (Math.sin(u * 14 + k) > 0 ? 0 : 1), 2, 3, "#ffb43a"); } }
  else if (type === "gateau0") { P(x - 14, y - 12, 28, 12, "#c9b89a"); P(x - 14, y - 15, 28, 4, "#dfe3e8"); P(x - 14, y - 7, 28, 2, "#a5605a"); P(x - 1, y - 21, 2, 6, "#5f78a8"); }
  else if (type === "micros") { P(x - 74, y - 12, 148, 16, "#f4f0e6"); P(x - 74, y - 12, 148, 2, "#fff"); for (let i = 0; i < 9; i++) { const a = x - 56 + i * 14, b = (i * 5) % 7; P(a, y - 24 - b, 1, 13 + b, "#2a2f3c"); P(a - 2, y - 30 - b, 5, 7, ["#e6403c", "#3a7bff", "#1b1f2a", "#f2c230", "#58b74c"][i % 5]); } }
  else if (type === "journal") { P(x - 30, y - 62, 60, 54, "#f4efe2"); P(x - 30, y - 62, 60, 1, "#cfc6ae"); P(x - 26, y - 58, 52, 6, "#1b1f2a"); P(x - 26, y - 49, 30, 24, "#8fb7d8"); P(x - 15, y - 45, 8, 8, "#f2c6a0"); P(x - 15, y - 47, 8, 3, "#4a2e1c"); P(x - 18, y - 37, 14, 12, "#d0302f"); for (let i = 0; i < 6; i++) P(x + 7, y - 49 + i * 4, 18 - (i % 3) * 3, 1, "#7a7466"); for (let i = 0; i < 3; i++) P(x - 26, y - 21 + i * 4, 50 - i * 9, 1, "#7a7466"); }
  else if (type === "maillot23") { const n = (a, b) => { P(a, b, 7, 2, "#fff"); P(a + 5, b, 2, 7, "#fff"); }; P(x - 20, y - 54, 40, 48, "#d0302f"); P(x - 32, y - 54, 13, 17, "#d0302f"); P(x + 19, y - 54, 13, 17, "#d0302f"); P(x - 32, y - 40, 13, 3, "#fff"); P(x + 19, y - 40, 13, 3, "#fff"); P(x - 7, y - 54, 14, 3, "#8e1722");
    const L = { C: ["111", "100", "100", "100", "111"], A: ["010", "101", "111", "101", "101"], R: ["110", "101", "110", "101", "101"], T: ["111", "010", "010", "010", "010"], E: ["111", "100", "110", "100", "111"], 2: ["111", "001", "111", "100", "111"], 3: ["111", "001", "111", "001", "111"] }, W1 = (t, x0, y0, k) => [...t].forEach((c, i) => L[c].forEach((row, j) => [...row].forEach((q, z) => { if (q === "1") P(x0 + (i * 4 + z) * k, y0 + j * k, k, k, "#fff"); }))); W1("CARTER", x - 11.5, y - 48, 1); W1("23", x - 10, y - 38, 3); }
  else if (type === "robinet") { P(x - 22, y - 26, 44, 7, "#aeb8c2"); P(x - 22, y - 26, 44, 2, "#dfe6ec"); P(x - 5, y - 36, 10, 24, "#c79a3a"); { const k = Math.min(1, u / 0.7); px.save(); px.translate(x, y - 40); px.rotate(k * Math.PI / 2); P(-13, -3, 26, 6, "#d0302f"); P(-13, -3, 26, 2, "#f06a5a"); px.restore(); } }
  else if (type === "micro_onde") { P(x - 10, y - 20, 20, 18, "#30364a"); P(x - 6, y - 14, 12, 4, "#e85a50"); P(x - 4, y - 8, 8, 6, "#fff"); }
  else if (type === "fuite") { for (let i = 0; i < 5; i++) { const k = (u * 1.3 + i / 5) % 1; P(x - 2 + Math.sin(i * 9) * 4 * k, y - 60 + k * 60, 2, 5, "#7fd0ff"); } }
  else if (type === "camion") { P(x - 46, y - 44, 64, 38, "#f4f0e6"); P(x + 18, y - 34, 24, 28, "#f4f0e6"); P(x + 22, y - 31, 15, 12, "#9fd0f0"); P(x - 46, y - 12, 88, 4, "#c4202e"); { const L = { S: ["111", "100", "111", "001", "111"], A: ["010", "101", "111", "101", "101"], M: ["101", "111", "101", "101", "101"], C: ["111", "100", "100", "100", "111"], R: ["110", "101", "110", "101", "101"], T: ["111", "010", "010", "010", "010"], E: ["111", "100", "110", "100", "111"], " ": ["000", "000", "000", "000", "000"] }; [..."SAM CARTER"].forEach((c, i) => L[c].forEach((row, j) => [...row].forEach((q, z) => { if (q === "1") P(x - 37 + i * 4.6 + z, y - 36 + j * 1.6, 1, 1.6, "#1d2a4c"); }))); } P(x - 30, y - 22, 14, 3, "#2f6fb0"); P(x - 18, y - 25, 3, 9, "#2f6fb0"); for (const k of [-32, 22]) { P(x + k, y - 11, 13, 13, "#15171f"); P(x + k + 4, y - 7, 5, 5, "#9aa3b5"); } }
  else if (type === "car") { const b = Math.floor(u * 9) % 2; P(x - 74, y - 48 - b, 148, 40, "#2f6fb0"); P(x - 74, y - 48 - b, 148, 4, "#5b98d8"); for (let i = 0; i < 6; i++) P(x - 68 + i * 22, y - 40 - b, 17, 14, i === 2 ? "#ffe9a8" : "#bfe1f4"); P(x - 56 + 32, y - 36 - b, 6, 7, "#f2c6a0"); P(x - 56 + 32, y - 38 - b, 6, 3, "#e0b85a"); P(x + 66, y - 20 - b, 8, 5, "#fff3b8"); for (const k of [-54, 34]) { P(x + k, y - 14, 17, 17, "#15171f"); P(x + k + 5, y - 9, 7, 7, "#9aa3b5"); } }
  else if (type === "avion_vol") { const b = Math.round(Math.sin(u * 2) * 2); P(x - 44, y - 40 + b, 84, 14, "#f4f6fa"); P(x + 40, y - 37 + b, 8, 9, "#f4f6fa"); P(x - 50, y - 56 + b, 14, 20, "#c4202e"); P(x - 12, y - 30 + b, 34, 5, "#aeb8c6"); P(x - 20, y - 25 + b, 24, 4, "#8f9bab"); for (let i = 0; i < 10; i++) P(x - 32 + i * 7, y - 36 + b, 3, 3, "#3a5a8c"); }
  else if (type === "main_note") { P(x - 22, y - 60, 44, 44, "#f2c6a0"); for (let i = 0; i < 4; i++) P(x - 22 + i * 11.4, y - 84 + [8, 0, 2, 10][i], 9, 28, "#f2c6a0"); P(x + 22, y - 46, 14, 10, "#f2c6a0"); P(x - 22, y - 60, 5, 44, "#d9a27e"); P(x - 14, y - 16, 28, 14, "#d0302f"); const n = "#2a56b0"; P(x - 14, y - 52, 9, 1, n); P(x - 14, y - 52, 1, 9, n); P(x - 14, y - 44, 9, 1, n); P(x - 6, y - 48, 1, 5, n); P(x + 1, y - 52, 1, 5, n); P(x + 1, y - 48, 7, 1, n); P(x + 5, y - 52, 1, 9, n); for (let i = 0; i < 3; i++) P(x - 14, y - 38 + i * 6, [26, 20, 28][i], 1, n); }
  else if (type === "tv_score") { P(x - 40, y - 50, 80, 34, "#11151f"); P(x - 38, y - 48, 76, 30, "#0b2f1a"); }
  else if (type === "couverts") { P(x - 9, y - 5, 18, 4, "#fff"); P(x - 4, y - 8, 8, 3, "#58b74c"); P(x - 13, y - 6, 1, 6, "#cfd6dd"); }
  else if (type === "petite_table") { P(x - 17, y - 14, 34, 4, "#f4efe2"); P(x - 17, y - 10, 34, 2, "#c9bfa8"); P(x - 2, y - 8, 4, 10, "#8a6a48"); P(x - 7, y - 17, 13, 3, "#fff"); P(x - 3, y - 19, 6, 2, "#58b74c"); }
  else if (type === "cafe") { P(x - 16, y - 42, 32, 38, "#2a2f3c"); P(x - 13, y - 39, 26, 8, "#c4202e"); P(x - 7, y - 27, 14, 3, "#9aa3b5"); P(x - 5, y - 14, 10, 8, "#fff"); P(x - 13, y - 6, 26, 2, "#9aa3b5"); for (let i = 0; i < 3; i++) P(x - 3 + i * 3, y - 20 - ((u * 14 + i * 5) % 10), 1, 3, "rgba(255,255,255,0.6)"); }
  else if (type === "affiche") { P(x - 23, y - 66, 46, 62, "#f7f3e8"); P(x - 20, y - 63, 40, 56, "#2a56b0"); P(x - 20, y - 63, 40, 12, "#3a6fd0"); P(x - 8, y - 52, 16, 15, "#8a5a3c"); P(x - 5, y - 46, 3, 3, "#111"); P(x + 2, y - 46, 3, 3, "#111"); P(x - 4, y - 40, 8, 1, "#f4f4f4"); P(x - 14, y - 37, 28, 20, "#d0302f"); P(x - 2, y - 33, 4, 9, "#fff"); P(x - 20, y - 15, 40, 8, "#ffd84a"); P(x - 26, y - 68, 6, 4, "#d8d0b4"); P(x + 20, y - 68, 6, 4, "#d8d0b4"); }
  else if (type === "tel_mort") { P(x - 13, y - 9, 26, 9, "#1d212c"); P(x - 11, y - 8, 22, 6, "#0a0d14"); P(x - 9, y - 7, 6, 1, "#39445c"); }
  else if (type === "drapeau") { const v = Math.round(Math.sin(u * 5) * 2); P(x - 1, y - 66, 2, 66, "#cfd6dd"); P(x + 1, y - 66 + v, 34, 8, "#c4202e"); P(x + 1, y - 58 + v, 34, 8, "#f4f0e6"); P(x + 1, y - 50 + v, 34, 8, "#2a56b0"); }
  else _objetPx(type, x, y, u);
};
// Tableau de score, photo sur téléphone et carton de chapitre : réservés aux films larges
const _drawPixelL = drawPixel;
drawPixel = function (p, u, d, t, idx) {
  _drawPixelL(p, u, d, t, idx);
  if (W <= H || !(p.photo || p.score || p.carton)) return;
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0);
  if (p.photo) {                                     // la scène devient une photo : cadre blanc, tout le reste s'éteint
    ctx.save(); ctx.fillStyle = "rgba(6,8,18,0.86)"; const x = W * 0.1, y = H * 0.035, a = W * 0.8, b = H * 0.82; ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.rect(x, y, a, b); ctx.fill("evenodd"); ctx.strokeStyle = "#f7f5ee"; ctx.lineWidth = 26; ctx.strokeRect(x, y, a, b); ctx.restore();
  }
  if (p.score) {
    const [g, m] = p.score; ctx.save(); ctx.font = `54px "Press Start 2P", Anton`; ctx.textBaseline = "middle"; const pw_ = 430, x = W - 490, y = 52; ctx.fillStyle = "#0b1020"; ctx.fillRect(x, y, pw_, 92); ctx.fillStyle = "#c4202e"; ctx.fillRect(x, y, 14, 92); ctx.fillStyle = "#ffd84a"; ctx.fillRect(x + pw_ - 170, y, 170, 92);
    ctx.font = "58px Anton"; ctx.fillStyle = "#fff"; ctx.textAlign = "center"; ctx.fillText(g, x + 14 + (pw_ - 184) / 2, y + 50); ctx.fillStyle = "#0b1020"; ctx.fillText(m, x + pw_ - 85, y + 50); ctx.restore();
  }
  if (p.carton) {                                      // petit titre en haut à gauche : où et quand
    const k = clamp(u / 0.25, 0, 1); ctx.save(); ctx.font = "50px Anton"; ctx.textBaseline = "middle"; const q = ctx.measureText(p.carton.toUpperCase()).width + 60; ctx.fillStyle = "#ffd84a"; ctx.fillRect(0, 60, q * k, 80); if (k > 0.9) { ctx.fillStyle = "#0b1020"; ctx.fillText(p.carton.toUpperCase(), 30, 102); } ctx.restore();
  }
  ctx.restore();
};
// cheveux longs (réceptionniste, mère, sœur)
const _personnageL = personnage;
personnage = function (c, x, y, act, ph, s = 2) {
  _personnageL(c, x, y, act, ph, s);
  if (W > H && c.long && act !== "tombe") { const h = PALS.cheveux[c.cheveux] || "#4a2e1c", b = act === "triste" ? 2 : 0; if (act === "celebre") y -= Math.round(Math.abs(Math.sin(ph * 0.8)) * 4) * s; P(x - 4 * s, y + (-22 + b) * s, 2 * s, 9 * s, h); P(x + 3 * s, y + (-22 + b) * s, s, 9 * s, h); P(x - 4 * s, y + (-23 + b) * s, 8 * s, 2 * s, h); }
};
