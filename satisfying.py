"""Animations 'satisfaisantes' générées par code (0 €, 0 droit d'auteur, rendu net).

Chaque simulation produit : des images (via cairo) + des événements sonores (collisions)
qui servent à synthétiser des petits sons musicaux calés sur l'image.
"""
from __future__ import annotations

import colorsys
import math
import wave

import cairocffi as cairo
import numpy as np

TAU = 2 * math.pi
PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28, 31, 33, 36]

PALETTES = [  # (teinte de départ, amplitude de teinte, saturation, luminosité du fond)
    (0.55, 0.35, 0.75, 0.05), (0.85, 0.30, 0.70, 0.04), (0.08, 0.20, 0.85, 0.05),
    (0.40, 0.30, 0.65, 0.04), (0.62, 0.60, 0.70, 0.05), (0.95, 0.25, 0.75, 0.04),
]


def hsv(h, s, v, a=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (r, g, b, a)


class Sim:
    def __init__(self, W, H, rng: np.random.Generator):
        self.W, self.H, self.rng = W, H, rng
        self.pal = PALETTES[rng.integers(len(PALETTES))]
        self.cx, self.cy = W / 2, H * 0.40
        self.t = 0.0
        self.events: list[tuple[float, int, float]] = []

    def color(self, k, v=1.0, a=1.0):
        h0, hr, s, _ = self.pal
        return hsv(h0 + hr * k, s, v, a)

    def ev(self, note, vel=0.8):
        self.events.append((self.t, int(note) % len(PENTA), float(min(1.0, vel))))

    def step(self, dt):  # pragma: no cover
        raise NotImplementedError

    def draw(self, ctx):  # pragma: no cover
        raise NotImplementedError


# ------------------------------------------------------------------ anneaux
class Anneaux(Sim):
    """Une balle rebondit dans des anneaux qui tournent ; elle les brise en passant par la brèche."""
    name = "anneaux"

    def __init__(self, *a):
        super().__init__(*a)
        self.reset()

    def reset(self):
        n = int(self.rng.integers(11, 16))
        self.rings = [{"r": 90 + i * 32, "rot": self.rng.uniform(0, TAU),
                       "w": (1 if i % 2 else -1) * (0.9 + 0.04 * i), "i": i} for i in range(n)]
        self.n0 = n
        self.gap = 0.62
        self.p = np.array([self.cx + 5.0, self.cy - 10.0])
        self.v = np.array([self.rng.uniform(-260, 260), -100.0])
        self.br = 13.0
        self.shards = []
        self.done_t = None
        self.hue_shift = self.rng.uniform(0, 1)

    def step(self, dt):
        self.t += dt
        for r in self.rings:
            r["rot"] = (r["rot"] + r["w"] * dt) % TAU
        sub = 4
        h = dt / sub
        c = np.array([self.cx, self.cy])
        for _ in range(sub):
            self.v[1] += 1500 * h
            self.p += self.v * h
            d = self.p - c
            dist = float(np.hypot(*d))
            if self.rings:
                R = self.rings[0]
                if dist + self.br >= R["r"]:
                    ang = math.atan2(d[1], d[0]) % TAU
                    rel = (ang - R["rot"]) % TAU
                    if rel < self.gap:
                        self.break_ring(R)
                        self.rings.pop(0)
                    else:
                        n = d / dist
                        vn = float(self.v @ n)
                        if vn > 0:
                            self.v -= 2 * vn * n
                            self.v *= 1.015
                            sp = float(np.hypot(*self.v))
                            if sp < 520:
                                self.v *= 520 / sp
                            if sp > 1500:
                                self.v *= 1500 / sp
                            self.ev(R["i"], min(1, sp / 1200))
                        self.p = c + n * (R["r"] - self.br - 0.5)
            else:
                Rb = 520
                if dist + self.br >= Rb:
                    n = d / dist
                    vn = float(self.v @ n)
                    if vn > 0:
                        self.v -= 2 * vn * n
                    self.p = c + n * (Rb - self.br - 0.5)
                if self.done_t is None:
                    self.done_t = self.t
        for s in self.shards:
            s["p"] += s["v"] * dt
            s["v"][1] += 900 * dt
            s["life"] -= dt * 1.3
        self.shards = [s for s in self.shards if s["life"] > 0]
        if self.done_t is not None and self.t - self.done_t > 1.6:
            self.reset()

    def break_ring(self, R):
        self.ev(len(PENTA) - 1 - (R["i"] % 6), 1.0)
        self.ev(R["i"] + 2, 0.7)
        k = R["i"] / max(1, self.n0)
        for j in range(26):
            a = R["rot"] + self.gap + j * (TAU - self.gap) / 26
            pos = np.array([self.cx + R["r"] * math.cos(a), self.cy + R["r"] * math.sin(a)])
            vel = np.array([math.cos(a), math.sin(a)]) * self.rng.uniform(150, 420)
            self.shards.append({"p": pos, "v": vel, "a": a, "life": 1.0, "k": k})

    def draw(self, ctx):
        for r in self.rings:
            k = r["i"] / max(1, self.n0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgba(*self.color(k + self.hue_shift, 1.0, 0.18))
            ctx.set_line_width(22)
            ctx.arc(self.cx, self.cy, r["r"], r["rot"] + self.gap, r["rot"] + TAU)
            ctx.stroke()
            ctx.set_source_rgba(*self.color(k + self.hue_shift, 1.0, 1.0))
            ctx.set_line_width(8)
            ctx.arc(self.cx, self.cy, r["r"], r["rot"] + self.gap, r["rot"] + TAU)
            ctx.stroke()
        for s in self.shards:
            ctx.set_source_rgba(*self.color(s["k"] + self.hue_shift, 1.0, s["life"]))
            ctx.arc(s["p"][0], s["p"][1], 5 * s["life"] + 1, 0, TAU)
            ctx.fill()
        self.draw_ball(ctx)

    def draw_ball(self, ctx):
        x, y = self.p
        ctx.set_source_rgba(1, 1, 1, 0.25)
        ctx.arc(x, y, self.br * 1.9, 0, TAU)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 1)
        ctx.arc(x, y, self.br, 0, TAU)
        ctx.fill()

    def draw_trail(self, ctx):
        ctx.set_source_rgba(1, 1, 1, 0.9)
        ctx.arc(self.p[0], self.p[1], self.br * 0.8, 0, TAU)
        ctx.fill()


# ------------------------------------------------------------------ multiplication
class Multiplication(Sim):
    """Chaque rebond sur le cercle fait naître une nouvelle balle."""
    name = "multiplication"

    def __init__(self, *a):
        super().__init__(*a)
        self.R = 440.0
        self.cap = int(self.rng.integers(90, 140))
        self.reset()

    def reset(self):
        self.P = np.array([[self.cx, self.cy - 150.0]])
        self.V = np.array([[self.rng.uniform(-300, 300), 0.0]])
        self.K = np.array([self.rng.uniform()])
        self.full_t = None
        self.br = 12.0

    def step(self, dt):
        self.t += dt
        sub = 3
        h = dt / sub
        c = np.array([self.cx, self.cy])
        for _ in range(sub):
            self.V[:, 1] += 1300 * h
            self.P += self.V * h
            D = self.P - c
            dist = np.hypot(D[:, 0], D[:, 1])
            hit = dist + self.br >= self.R
            if hit.any():
                idx = np.where(hit)[0]
                N = D[idx] / dist[idx, None]
                vn = np.einsum("ij,ij->i", self.V[idx], N)
                out = vn > 0
                self.V[idx[out]] -= 2 * vn[out, None] * N[out]
                self.P[idx] = c + N * (self.R - self.br - 0.5)
                for j in idx[out][:3]:
                    self.ev(int(self.K[j] * 12), 0.6)
                if len(self.P) < self.cap and self.t - getattr(self, "last_spawn", -1) > 0.12:
                    self.last_spawn = self.t
                    new = idx[out][:1]
                    room = self.cap - len(self.P)
                    new = new[:room]
                    if len(new):
                        rot = self.rng.uniform(-0.5, 0.5, len(new))
                        Vn = self.V[new].copy()
                        cs, sn = np.cos(rot), np.sin(rot)
                        Vn = np.stack([Vn[:, 0] * cs - Vn[:, 1] * sn, Vn[:, 0] * sn + Vn[:, 1] * cs], 1)
                        self.P = np.vstack([self.P, self.P[new]])
                        self.V = np.vstack([self.V, Vn])
                        self.K = np.concatenate([self.K, (self.K[new] + 0.08) % 1.0])
            sp = np.hypot(self.V[:, 0], self.V[:, 1])
            fast = sp > 1400
            self.V[fast] *= (1400 / sp[fast])[:, None]
        if len(self.P) >= self.cap and self.full_t is None:
            self.full_t = self.t
        if self.full_t is not None and self.t - self.full_t > 4:
            self.reset()

    def draw(self, ctx):
        ctx.set_line_width(8)
        ctx.set_source_rgba(*self.color(0.0, 1.0, 0.9))
        ctx.arc(self.cx, self.cy, self.R + 4, 0, TAU)
        ctx.stroke()
        for (x, y), k in zip(self.P, self.K):
            ctx.set_source_rgba(*self.color(k, 1.0, 1.0))
            ctx.arc(x, y, self.br, 0, TAU)
            ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.9)
            ctx.set_line_width(2)
            ctx.stroke()

    def draw_trail(self, ctx):
        for (x, y), k in zip(self.P, self.K):
            ctx.set_source_rgba(*self.color(k, 1.0, 0.25))
            ctx.arc(x, y, self.br * 0.5, 0, TAU)
            ctx.fill()


# ------------------------------------------------------------------ pendules
class Pendules(Sim):
    """Vague de pendules : chaque passage au centre joue une note."""
    name = "pendules"

    def __init__(self, *a):
        super().__init__(*a)
        self.n = int(self.rng.integers(15, 21))
        self.T = float(self.rng.uniform(40, 60))
        self.base = int(self.rng.integers(28, 36))
        self.amp = 0.55
        self.top = self.cy - 430
        self.prev = None

    def angles(self, t):
        k = np.arange(self.n)
        return self.amp * np.cos(TAU * t * (self.base + k) / self.T)

    def pos(self):
        th = self.angles(self.t)
        L = 300 + np.arange(self.n) * (520 / self.n)
        x = self.cx + L * np.sin(th)
        y = self.top + L * np.cos(th)
        return x, y

    def step(self, dt):
        self.t += dt
        th = self.angles(self.t)
        if self.prev is not None:
            cross = np.where(np.sign(th) != np.sign(self.prev))[0]
            for i in cross:
                self.ev(i, 0.55)
        self.prev = th

    def draw(self, ctx):
        x, y = self.pos()
        ctx.set_line_width(2)
        for i in range(self.n):
            ctx.set_source_rgba(1, 1, 1, 0.18)
            ctx.move_to(self.cx, self.top)
            ctx.line_to(x[i], y[i])
            ctx.stroke()
        for i in range(self.n):
            ctx.set_source_rgba(*self.color(i / self.n, 1.0, 1.0))
            ctx.arc(x[i], y[i], 17, 0, TAU)
            ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.8)
        ctx.arc(self.cx, self.top, 8, 0, TAU)
        ctx.fill()

    def draw_trail(self, ctx):
        x, y = self.pos()
        for i in range(self.n):
            ctx.set_source_rgba(*self.color(i / self.n, 1.0, 0.7))
            ctx.arc(x[i], y[i], 9, 0, TAU)
            ctx.fill()


# ------------------------------------------------------------------ galton
class Galton(Sim):
    """Planche de Galton : des billes tombent entre des clous et dessinent une cloche."""
    name = "galton"

    def __init__(self, *a):
        super().__init__(*a)
        self.rows = 13
        self.dx = 58.0
        self.dy = 50.0
        self.y0 = self.cy - 420
        self.pr = 6.0
        self.br = 9.0
        self.nbins = self.rows + 1
        self.bin_bottom = self.cy + 520
        self.reset()

    def reset(self):
        self.P = np.zeros((0, 2))
        self.V = np.zeros((0, 2))
        self.K = np.zeros(0)
        self.bins = np.zeros(self.nbins, int)
        self.settled: list[tuple[float, float, float]] = []
        self.spawn_acc = 0.0
        self.full_t = None
        self.k0 = self.rng.uniform()

    def peg_xy(self, r, j):
        return self.cx + (j - r / 2) * self.dx, self.y0 + r * self.dy

    def step(self, dt):
        self.t += dt
        if self.full_t is None:
            self.spawn_acc += dt * 9
            while self.spawn_acc >= 1:
                self.spawn_acc -= 1
                self.P = np.vstack([self.P, [self.cx + self.rng.uniform(-3, 3), self.y0 - 80]])
                self.V = np.vstack([self.V, [self.rng.uniform(-20, 20), 0]])
                self.K = np.append(self.K, (self.k0 + self.t * 0.02) % 1)
        sub = 3
        h = dt / sub
        for _ in range(sub):
            if not len(self.P):
                break
            self.V[:, 1] += 1400 * h
            self.V *= 0.998
            self.V[:, 0] = np.clip(self.V[:, 0], -120, 120)
            self.P += self.V * h
            r = np.clip(np.round((self.P[:, 1] - self.y0) / self.dy), 0, self.rows - 1)
            j = np.clip(np.round((self.P[:, 0] - self.cx) / self.dx + r / 2), 0, r)
            px = self.cx + (j - r / 2) * self.dx
            py = self.y0 + r * self.dy
            D = self.P - np.stack([px, py], 1)
            dist = np.hypot(D[:, 0], D[:, 1]) + 1e-6
            hit = (dist < self.pr + self.br) & (self.P[:, 1] < self.y0 + self.rows * self.dy)
            if hit.any():
                N = D[hit] / dist[hit, None]
                vn = np.einsum("ij,ij->i", self.V[hit], N)
                inward = vn < 0
                Vh = self.V[hit]
                Vh[inward] -= 1.55 * vn[inward, None] * N[inward]
                side = np.where(np.abs(N[:, 0]) < 0.35, self.rng.choice([-1, 1], len(Vh)), np.sign(N[:, 0]))
                Vh[:, 0] += side * self.rng.uniform(22, 42, len(Vh))
                self.V[hit] = Vh
                self.P[hit] = np.stack([px[hit], py[hit]], 1) + N * (self.pr + self.br + 0.3)
                for rr in r[hit][inward][:2]:
                    if self.rng.random() < 0.25:
                        self.ev(int(rr), 0.35)
        # billes qui arrivent dans les bacs
        if len(self.P):
            landed = self.P[:, 1] > self.y0 + self.rows * self.dy + 10
            if landed.any():
                for (x, _), k in zip(self.P[landed], self.K[landed]):
                    b = int(np.clip(round((x - self.cx) / self.dx + self.rows / 2), 0, self.nbins - 1))
                    hgt = self.bins[b]
                    yy = self.bin_bottom - self.br - hgt * (2 * self.br - 2)
                    if yy < self.y0 + self.rows * self.dy + 60:
                        self.full_t = self.full_t or self.t
                        continue
                    self.bins[b] += 1
                    self.settled.append((self.cx + (b - self.rows / 2) * self.dx, yy, k))
                    if self.rng.random() < 0.3:
                        self.ev(b, 0.3)
                keep = ~landed
                self.P, self.V, self.K = self.P[keep], self.V[keep], self.K[keep]
        if self.full_t is not None and self.t - self.full_t > 3:
            self.reset()

    def draw(self, ctx):
        ctx.set_source_rgba(1, 1, 1, 0.75)
        for r in range(self.rows):
            for j in range(r + 1):
                x, y = self.peg_xy(r, j)
                ctx.arc(x, y, self.pr, 0, TAU)
                ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.15)
        ctx.set_line_width(3)
        top = self.y0 + self.rows * self.dy + 20
        for b in range(self.nbins + 1):
            x = self.cx + (b - self.rows / 2 - 0.5) * self.dx
            ctx.move_to(x, top)
            ctx.line_to(x, self.bin_bottom)
        ctx.stroke()
        for x, y, k in self.settled:
            ctx.set_source_rgba(*self.color(k, 1.0, 1.0))
            ctx.arc(x, y, self.br, 0, TAU)
            ctx.fill()
        for (x, y), k in zip(self.P, self.K):
            ctx.set_source_rgba(*self.color(k, 1.0, 1.0))
            ctx.arc(x, y, self.br, 0, TAU)
            ctx.fill()

    def draw_trail(self, ctx):
        pass


SIMS = {c.name: c for c in (Anneaux, Multiplication, Pendules, Galton)}


# ------------------------------------------------------------------ rendu
def render_frames(sim_name: str, seed: int, duration: float, W: int, H: int, fps: int):
    """Génère les images BGRA (bytes) et remplit la liste d'événements sonores de la simulation."""
    rng = np.random.default_rng(seed)
    sim = SIMS[sim_name](W, H, rng)
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(bg)
    lum = sim.pal[3]
    grad = cairo.LinearGradient(0, 0, 0, H)
    grad.add_color_stop_rgb(0, *hsv(sim.pal[0], 0.5, lum * 2.2)[:3])
    grad.add_color_stop_rgb(1, *hsv(sim.pal[0] + 0.1, 0.6, lum)[:3])
    g.set_source(grad)
    g.paint()
    trail = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tctx = cairo.Context(trail)
    frame = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(frame)
    ctx.set_antialias(cairo.ANTIALIAS_GOOD)
    n = int(round(duration * fps))
    dt = 1.0 / fps
    for i in range(n):
        sim.step(dt)
        tctx.set_operator(cairo.OPERATOR_DEST_OUT)
        tctx.set_source_rgba(0, 0, 0, 0.10)
        tctx.paint()
        tctx.set_operator(cairo.OPERATOR_OVER)
        sim.draw_trail(tctx)
        ctx.set_source_surface(bg)
        ctx.paint()
        ctx.set_source_surface(trail)
        ctx.paint()
        sim.draw(ctx)
        # barre de progression (aide la rétention)
        ctx.set_source_rgba(1, 1, 1, 0.18)
        ctx.rectangle(0, 0, W, 10)
        ctx.fill()
        ctx.set_source_rgba(*sim.color(0.1, 1.0, 0.95))
        ctx.rectangle(0, 0, W * (i + 1) / n, 10)
        ctx.fill()
        frame.flush()
        yield bytes(frame.get_data())
    render_frames.last_events = sim.events  # type: ignore[attr-defined]


def synth_sfx(events, duration: float, path: str, sr: int = 44100, seed: int = 0):
    """Petits sons de 'marimba' calés sur les collisions (synthèse maison, aucun droit)."""
    rng = np.random.default_rng(seed)
    base = 330.0 * 2 ** (rng.integers(0, 5) / 12)
    out = np.zeros(int(duration * sr) + sr, np.float32)
    L = int(0.45 * sr)
    tt = np.arange(L) / sr
    env = np.exp(-tt * 9.0)
    last = {}
    for t, note, vel in events:
        if t - last.get(note, -1) < 0.06:
            continue
        last[note] = t
        f = base * 2 ** (PENTA[note] / 12)
        tone = (np.sin(TAU * f * tt) + 0.25 * np.sin(TAU * f * 3.0 * tt) * np.exp(-tt * 20)) * env
        s = int(t * sr)
        e = min(len(out), s + L)
        out[s:e] += (vel * 0.35 * tone[: e - s]).astype(np.float32)
    out = out[: int(duration * sr)]
    peak = float(np.max(np.abs(out))) or 1.0
    out = np.tanh(out / peak * 1.2) * 0.8
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
