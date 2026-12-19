"""Composition image par image (cairo) :

  ┌──────────────┐  0
  │  IMAGE de la │  illustre la phrase en cours (zoom lent + fondu, change toutes les 2-5 s)
  │  scène       │
  ├──── fondu ───┤  ~1180
  │ sous-titres  │  (dessinés ensuite par FFmpeg/ASS)
  │  animation   │  animation "satisfaisante" réduite = signature visuelle + sons
  └──────────────┘  1920   (bas couvert par l'interface des applis -> rien d'important)

Sans aucune image : retombe sur l'animation plein écran (ancien rendu).
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

import cairocffi as cairo
import numpy as np

from .satisfying import SIMS, hsv

PANEL_H = 1180          # hauteur de la zone image
SIM_SCALE = 0.60        # taille de l'animation sous l'image
SIM_CY = 1590           # centre vertical de l'animation réduite
OVER = 1.10             # l'image déborde de 10 % : marge pour le zoom/panoramique et coupe les bords
XFADE = 0.28            # fondu entre deux images (s)


def prepare_image(src: str, W: int, out_dir: Path) -> cairo.ImageSurface | None:
    """Recadre l'image (format 'cover') à la taille du panneau + marge, en PNG pour cairo."""
    tw, th = int(W * OVER), int(PANEL_H * OVER)
    png = out_dir / f"{Path(src).stem}_{tw}x{th}.png"
    if not png.exists():
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf",
                            f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,"
                            f"crop={tw}:{th},eq=contrast=1.06:saturation=1.12", "-frames:v", "1", str(png)])
        if r.returncode != 0 or not png.exists():
            return None
    try:
        return cairo.ImageSurface.create_from_png(str(png))
    except Exception:  # noqa: BLE001
        return None


def _ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def render_composite(sim_name: str, seed: int, duration: float, W: int, H: int, fps: int,
                     scenes: list[dict], work: Path):
    """Générateur d'images BGRA. scenes = [{'s','e','img'}] (img = chemin ou None)."""
    rng = np.random.default_rng(seed)
    sim = SIMS[sim_name](W, H, rng)
    surfaces = {}
    for sc in scenes:
        if sc.get("img") and sc["img"] not in surfaces:
            surfaces[sc["img"]] = prepare_image(sc["img"], W, work)
    scenes = [dict(sc, surf=surfaces.get(sc.get("img"))) for sc in scenes]
    has_img = any(sc["surf"] for sc in scenes)

    # fond
    lum = sim.pal[3]
    top_c = hsv(sim.pal[0], 0.5, lum * 2.2)[:3]
    bot_c = hsv(sim.pal[0] + 0.1, 0.6, lum)[:3]
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(bg)
    grad = cairo.LinearGradient(0, 0, 0, H)
    grad.add_color_stop_rgb(0, *top_c)
    grad.add_color_stop_rgb(1, *bot_c)
    g.set_source(grad)
    g.paint()
    panel_bg = hsv(sim.pal[0] + 0.05, 0.55, lum * 1.4)[:3]  # couleur du fond au niveau du bas du panneau

    # couche animation (transparente) + traînées
    layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    lctx = cairo.Context(layer)
    lctx.set_antialias(cairo.ANTIALIAS_GOOD)
    trail = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tctx = cairo.Context(trail)

    frame = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(frame)
    ctx.set_antialias(cairo.ANTIALIAS_GOOD)

    def draw_scene(sc, idx, t, alpha):
        surf = sc["surf"]
        if surf is None:
            return
        span = max(0.5, sc["e"] - sc["s"])
        p = _ease((t - sc["s"]) / span)
        zoom_in = idx % 2 == 0
        z = (1.0 + 0.075 * p) if zoom_in else (1.075 - 0.075 * p)
        z += 0.035 * max(0.0, 1 - (t - sc["s"]) / 0.3)        # petit "punch" à l'apparition
        dx = (1 if idx % 3 else -1) * 22 * (p - 0.5)
        iw, ih = surf.get_width(), surf.get_height()
        # image préparée à (W, PANEL_H) x OVER : à z=1 elle déborde déjà de 5 % de chaque côté
        s = z * max(W * OVER / iw, PANEL_H * OVER / ih)
        ctx.save()
        ctx.rectangle(0, 0, W, PANEL_H)
        ctx.clip()
        ctx.translate(W / 2 + dx, PANEL_H / 2)
        ctx.scale(s, s)
        ctx.set_source_surface(surf, -iw / 2, -ih / 2)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(alpha)
        ctx.restore()

    n = int(round(duration * fps))
    dt = 1.0 / fps
    cur = 0
    for i in range(n):
        t = i * dt
        sim.step(dt)
        tctx.set_operator(cairo.OPERATOR_DEST_OUT)
        tctx.set_source_rgba(0, 0, 0, 0.10)
        tctx.paint()
        tctx.set_operator(cairo.OPERATOR_OVER)
        sim.draw_trail(tctx)

        ctx.set_source_surface(bg)
        ctx.paint()

        if has_img:
            while cur + 1 < len(scenes) and t >= scenes[cur + 1]["s"]:
                cur += 1
            sc = scenes[cur]
            since = t - sc["s"]
            if since < XFADE and cur > 0 and scenes[cur - 1]["surf"] is not None:
                draw_scene(scenes[cur - 1], cur - 1, t, 1.0)
                draw_scene(sc, cur, t, _ease(since / XFADE))
            else:
                draw_scene(sc, cur, t, 1.0)
            # fondu bas du panneau vers le fond + léger assombrissement en haut (barre, accroche)
            fb = cairo.LinearGradient(0, PANEL_H - 420, 0, PANEL_H)
            fb.add_color_stop_rgba(0, *panel_bg, 0.0)
            fb.add_color_stop_rgba(0.6, *panel_bg, 0.55)
            fb.add_color_stop_rgba(1, *panel_bg, 1.0)
            ctx.rectangle(0, PANEL_H - 420, W, 420)
            ctx.set_source(fb)
            ctx.fill()
            ft = cairo.LinearGradient(0, 0, 0, 240)
            ft.add_color_stop_rgba(0, 0, 0, 0, 0.45)
            ft.add_color_stop_rgba(1, 0, 0, 0, 0.0)
            ctx.rectangle(0, 0, W, 240)
            ctx.set_source(ft)
            ctx.fill()
            # sous le panneau : fond uni jusqu'au dégradé du bas
            sb = cairo.LinearGradient(0, PANEL_H, 0, H)
            sb.add_color_stop_rgb(0, *panel_bg)
            sb.add_color_stop_rgb(1, *bot_c)
            ctx.rectangle(0, PANEL_H, W, H - PANEL_H)
            ctx.set_source(sb)
            ctx.fill()

        # animation : réduite sous l'image, ou plein écran si aucune image
        lctx.set_operator(cairo.OPERATOR_CLEAR)
        lctx.paint()
        lctx.set_operator(cairo.OPERATOR_OVER)
        lctx.set_source_surface(trail)
        lctx.paint()
        sim.draw(lctx)
        layer.flush()
        if has_img:
            ctx.save()
            ctx.rectangle(0, PANEL_H - 40, W, H)
            ctx.clip()
            ctx.translate(W / 2 - sim.cx * SIM_SCALE, SIM_CY - sim.cy * SIM_SCALE)
            ctx.scale(SIM_SCALE, SIM_SCALE)
            ctx.set_source_surface(layer)
            ctx.paint_with_alpha(0.9)
            ctx.restore()
        else:
            ctx.set_source_surface(layer)
            ctx.paint()

        # barre de progression
        ctx.set_source_rgba(1, 1, 1, 0.18)
        ctx.rectangle(0, 0, W, 10)
        ctx.fill()
        ctx.set_source_rgba(*sim.color(0.1, 1.0, 0.95))
        ctx.rectangle(0, 0, W * (i + 1) / n, 10)
        ctx.fill()
        frame.flush()
        yield bytes(frame.get_data())


# ---------------------------------------------------------------------------
#  Rendu plein écran (défaut) : une image 9:16 par plan, mouvement de caméra lent,
#  coupes franches avec petit "punch", vignette + dégradé bas pour la lisibilité des sous-titres.
# ---------------------------------------------------------------------------
FS_OVER = 1.14          # marge pour le zoom/panoramique


def _prepare_full(src: str, W: int, H: int, out_dir: Path) -> cairo.ImageSurface | None:
    tw, th = int(W * FS_OVER), int(H * FS_OVER)
    png = out_dir / f"{Path(src).stem}_fs{tw}x{th}.png"
    if not png.exists():
        # léger étalonnage commun à toutes les images (cohérence) : contraste, saturation contenue, netteté
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf",
                            f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},"
                            f"eq=contrast=1.05:saturation=0.96:gamma=0.98,unsharp=5:5:0.45",
                            "-frames:v", "1", str(png)])
        if r.returncode != 0 or not png.exists():
            return None
    try:
        return cairo.ImageSurface.create_from_png(str(png))
    except Exception:  # noqa: BLE001
        return None


PRINT_BOX = (940, 900)   # taille max du "tirage" d'archive
PRINT_CY = 0.40          # centre vertical du tirage (au-dessus des sous-titres)


def _prepare_archive(src: str, W: int, H: int, out_dir: Path):
    """Archive -> (fond flouté plein écran, tirage photo à bord clair). Une archive n'est jamais
    déformée ni recadrée brutalement : on la montre entière, comme un document posé devant la caméra."""
    tw, th = int(W * FS_OVER), int(H * FS_OVER)
    bg = out_dir / f"{Path(src).stem}_abg.png"
    pr = out_dir / f"{Path(src).stem}_apr.png"
    if not bg.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf",
                        f"scale={tw // 4}:{th // 4}:force_original_aspect_ratio=increase,crop={tw // 4}:{th // 4},"
                        f"boxblur=12:3,eq=brightness=-0.20:saturation=0.55,scale={tw}:{th}",
                        "-frames:v", "1", str(bg)])
    if not pr.exists():
        bw, bh = PRINT_BOX
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf",
                        f"scale={bw - 44}:{bh - 44}:force_original_aspect_ratio=decrease:flags=lanczos,"
                        f"eq=contrast=1.06:gamma=0.98,unsharp=5:5:0.4,"
                        f"pad=iw+44:ih+44:22:22:color=0xEFE9DC", "-frames:v", "1", str(pr)])
    try:
        return cairo.ImageSurface.create_from_png(str(bg)), cairo.ImageSurface.create_from_png(str(pr))
    except Exception:  # noqa: BLE001
        return None


def _overlay(W: int, H: int) -> cairo.ImageSurface:
    ov = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(ov)
    # dégradé bas (zone des sous-titres et de l'interface des applis)
    g = cairo.LinearGradient(0, H * 0.50, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(0.45, 0, 0, 0, 0.38)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.72)
    c.rectangle(0, H * 0.50, W, H * 0.50)
    c.set_source(g)
    c.fill()
    # haut légèrement assombri (barre de progression, accroche)
    g = cairo.LinearGradient(0, 0, 0, 300)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.35)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.0)
    c.rectangle(0, 0, W, 300)
    c.set_source(g)
    c.fill()
    # vignette douce
    rg = cairo.RadialGradient(W / 2, H * 0.45, H * 0.30, W / 2, H * 0.45, H * 0.78)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0.0)
    rg.add_color_stop_rgba(1, 0, 0, 0, 0.42)
    c.rectangle(0, 0, W, H)
    c.set_source(rg)
    c.fill()
    return ov


def render_fullscreen(duration: float, W: int, H: int, fps: int, scenes: list[dict], work: Path,
                      accent=(1.0, 0.85, 0.1)):
    """Générateur d'images BGRA. scenes = [{'s','e','img','variant'}] jointives, toutes avec image."""
    surfaces = {}
    for sc in scenes:
        if sc.get("img") and sc["img"] not in surfaces:
            if sc.get("kind") == "archive":
                pair = _prepare_archive(sc["img"], W, H, work)
                surfaces[sc["img"]] = pair[0] if pair else None
                surfaces[sc["img"] + "#print"] = pair[1] if pair else None
            else:
                surfaces[sc["img"]] = _prepare_full(sc["img"], W, H, work)
    plans = [dict(sc, surf=surfaces.get(sc.get("img")), prn=surfaces.get(f"{sc.get('img')}#print"))
             for sc in scenes if surfaces.get(sc.get("img"))]
    if not plans:
        raise RuntimeError("aucune image exploitable pour le rendu plein écran")
    ov = _overlay(W, H)
    frame = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(frame)

    def draw(sc, idx, t):
        surf = sc["surf"]
        iw, ih = surf.get_width(), surf.get_height()
        span = max(0.6, sc["e"] - sc["s"])
        p = min(1.0, max(0.0, (t - sc["s"]) / span))
        var = sc.get("variant", 0)
        base = 1.0 if var == 0 else 1.22                      # variante = recadrage serré (nouveau plan)
        zoom_in = (idx + var) % 2 == 0
        z = base * ((1.0 + 0.06 * p) if zoom_in else (1.06 - 0.06 * p))
        z *= 1.0 + 0.045 * max(0.0, 1 - (t - sc["s"]) / 0.22) ** 2   # "punch" à la coupe
        # point de cadrage : centre, ou décalé pour la variante
        fx = [0.0, 0.18, -0.18][(idx + var) % 3] if var else 0.0
        fy = -0.08 if var else 0.0
        drift = (1 if idx % 2 else -1) * 0.035 * W * (p - 0.5)
        s = z * max(W / iw, H / ih) * FS_OVER
        ctx.save()
        ctx.translate(W / 2 - fx * W * (z - 0.9) - drift, H / 2 - fy * H * (z - 0.9))
        ctx.scale(s, s)
        ctx.set_source_surface(surf, -iw / 2, -ih / 2)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.restore()
        if sc.get("prn") is not None:
            draw_print(sc, idx, p, var, t)

    def draw_print(sc, idx, p, var, t):
        """Tirage d'archive posé de travers, ombre douce, lente poussée ; variante = détail en gros plan."""
        prn = sc["prn"]
        pw, ph = prn.get_width(), prn.get_height()
        ang = (-1.6, 1.1, -0.7, 1.5)[idx % 4] * math.pi / 180
        z = (1.0 + 0.05 * p) * (1.0 + 0.03 * max(0.0, 1 - (t - sc["s"]) / 0.25) ** 2)
        cx, cy = W / 2, H * PRINT_CY
        if var:                       # plan serré sur un détail de l'archive
            z *= 1.28
            cx += (0.07 if idx % 2 else -0.07) * pw * (1 - p * 0.3)
            cy += 0.03 * ph
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(ang)
        ctx.scale(z, z)
        for k, a in ((26, 0.10), (16, 0.14), (8, 0.20)):   # ombre portée diffuse (sans flou coûteux)
            ctx.set_source_rgba(0, 0, 0, a)
            ctx.rectangle(-pw / 2 - k + 14, -ph / 2 - k + 22, pw + 2 * k, ph + 2 * k)
            ctx.fill()
        ctx.set_source_surface(prn, -pw / 2, -ph / 2)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.restore()

    n = int(round(duration * fps))
    cur = 0
    for i in range(n):
        t = i / fps
        while cur + 1 < len(plans) and t >= plans[cur + 1]["s"]:
            cur += 1
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        draw(plans[cur], cur, t)
        ctx.set_source_surface(ov)
        ctx.paint()
        # flash très bref à chaque coupe (dynamise sans agresser)
        since = t - plans[cur]["s"]
        if cur > 0 and since < 0.08:
            ctx.set_source_rgba(1, 1, 1, 0.10 * (1 - since / 0.08))
            ctx.paint()
        # barre de progression fine
        ctx.set_source_rgba(1, 1, 1, 0.16)
        ctx.rectangle(0, 0, W, 8)
        ctx.fill()
        ctx.set_source_rgba(*accent, 0.95)
        ctx.rectangle(0, 0, W * (i + 1) / n, 8)
        ctx.fill()
        frame.flush()
        yield bytes(frame.get_data())
