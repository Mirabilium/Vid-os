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
    default: return _decor(name, u, seed);
  }
};
const _large = decor;
const _objetPx = objetPx;
objetPx = function (type, x, y, u) {
  if (type === "caisse") { P(x - 15, y - 14, 30, 14, "#d0302f"); P(x - 15, y - 14, 30, 3, "#e85a50"); P(x - 7, y - 20, 14, 2, "#2a2f3c"); P(x - 7, y - 20, 2, 6, "#2a2f3c"); P(x + 5, y - 20, 2, 6, "#2a2f3c"); P(x - 2, y - 9, 4, 4, "#ffd84a"); }
  else if (type === "survet") { P(x - 13, y - 34, 26, 22, "#d0302f"); P(x - 19, y - 34, 7, 18, "#d0302f"); P(x + 12, y - 34, 7, 18, "#d0302f"); P(x - 1, y - 34, 2, 22, "#fff"); P(x - 19, y - 34, 2, 18, "#fff"); P(x + 17, y - 34, 2, 18, "#fff"); P(x - 11, y - 11, 10, 11, "#1b1f2a"); P(x + 1, y - 11, 10, 11, "#1b1f2a"); { const k = Math.floor(u * 3) % 3; P(x - 24 + k * 22, y - 40 + (k % 2) * 6, 3, 3, "#fff6cf"); } }
  else if (type === "gateau") { P(x - 14, y - 12, 28, 12, "#f3d9b0"); P(x - 14, y - 15, 28, 4, "#ffffff"); P(x - 14, y - 7, 28, 2, "#e4574a"); P(x - 1, y - 22, 2, 7, "#3a7bff"); P(x - 1, y - 25 + (Math.sin(u * 14) > 0 ? 0 : 1), 2, 3, "#ffb43a"); }
  else if (type === "oeufs") { P(x - 14, y - 5, 28, 4, "#e8edf5"); P(x - 10, y - 9, 11, 5, "#ffffff"); P(x - 6, y - 10, 4, 4, "#ffb43a"); P(x + 1, y - 8, 9, 4, "#ffffff"); P(x + 4, y - 9, 3, 3, "#ffb43a"); }
  else if (type === "table") { P(x - 60, y - 16, 120, 5, "#b98a5a"); P(x - 54, y - 11, 5, 14, "#7a5230"); P(x + 49, y - 11, 5, 14, "#7a5230"); }
  else if (type === "mail") { P(x - 34, y - 60, 68, 46, "#f7f3e8"); P(x - 34, y - 60, 68, 9, "#d0302f"); P(x - 28, y - 46, 40, 3, "#2a2f3c"); P(x - 28, y - 39, 56, 2, "#9aa0aa"); P(x - 28, y - 34, 50, 2, "#9aa0aa"); P(x - 28, y - 29, 54, 2, "#9aa0aa"); P(x - 28, y - 22, 30, 4, "#2f9e6e"); }
  else _objetPx(type, x, y, u);
};
