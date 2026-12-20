"""Montage « documentaire illustré » (images.rendu: hybride).

La plupart du temps, l'écran montre EN PLEIN ÉCRAN l'image de ce qui est dit (vraie archive ou illustration
générée), avec un mouvement de caméra lent (poussée, recul, panoramique vers un visage, parallaxe 2.5D pour les
petites photos d'époque). Les plans s'enchaînent par des transitions douces choisies par la direction artistique
(fondu, zoom traversant, glissé avec flou de mouvement, fuite de lumière, flou, creux sombre).

Le bureau 3D (render3d/engine.js) n'apparaît que pour ce qu'il fait mieux : situer sur une carte, montrer un
document ou un chiffre, relier des preuves par un fil rouge (« tableau »). Les scènes de bureau consécutives forment
un seul bloc où la caméra 3D glisse d'un objet à l'autre ; on y entre et on en sort par les mêmes transitions.

Tout est calculé en uint8 avec OpenCV (warpAffine, addWeighted, flous au quart de la taille) : ~15-25 ms par image
en plein écran sur un runner GitHub ; seules les images du bureau passent par Chrome (~0,7 s chacune).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import cv2
import numpy as np

from .core import log

TABLE = ("document", "carte", "chiffre", "tableau")
_FACES = None


def _ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _soft(x: float) -> float:
    """Mouvement « caméra » : démarre et finit doucement mais ne s'arrête jamais (raccords fluides)."""
    x = min(1.0, max(0.0, x))
    return 0.35 * x + 0.65 * _ease(x)


def _read(path: str) -> np.ndarray | None:
    try:
        data = np.fromfile(path, np.uint8)
        im = cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:  # noqa: BLE001
        return None
    if im is None or min(im.shape[:2]) < 64:
        return None
    return im


def _focus(im: np.ndarray) -> tuple[float, float]:
    """Point d'intérêt (0-1) : le plus grand visage s'il y en a, sinon un peu au-dessus du centre."""
    global _FACES
    try:
        if _FACES is None:
            xml = Path(getattr(cv2, "data", None).haarcascades if hasattr(cv2, "data") else "") / "haarcascade_frontalface_default.xml"
            _FACES = cv2.CascadeClassifier(str(xml)) if xml.exists() else False
        if _FACES is False or _FACES.empty():
            return 0.5, 0.45
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        s = 640 / max(g.shape)
        small = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else g
        faces = _FACES.detectMultiScale(small, 1.15, 5, minSize=(24, 24))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            return (x + w / 2) / small.shape[1], (y + h / 2) / small.shape[0]
    except Exception:  # noqa: BLE001
        pass
    return 0.5, 0.45


def _blur_q(im: np.ndarray, k: float) -> np.ndarray:
    """Flou doux calculé au quart de la taille (rapide), k = 0..1."""
    if k <= 0.02:
        return im
    h, w = im.shape[:2]
    small = cv2.resize(im, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    r = max(1, int(1 + k * 9)) * 2 + 1
    small = cv2.GaussianBlur(small, (r, r), 0)
    big = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    return big if k >= 0.98 else cv2.addWeighted(im, 1 - k, big, k, 0)


def _hblur(im: np.ndarray, k: float) -> np.ndarray:
    """Flou de mouvement horizontal (glissé), au quart de la taille."""
    if k <= 0.03:
        return im
    h, w = im.shape[:2]
    small = cv2.resize(im, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    n = max(3, int(k * 21)) | 1
    small = cv2.blur(small, (n, 1))
    big = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.addWeighted(im, 1 - min(1.0, k * 1.4), big, min(1.0, k * 1.4), 0)


def _transform(im: np.ndarray, W: int, H: int, zoom: float = 1.0, dx: float = 0.0) -> np.ndarray:
    """Zoom centré + décalage horizontal (en pixels) appliqués à une image déjà au format W x H."""
    if abs(zoom - 1) < 1e-3 and abs(dx) < 0.5:
        return im
    M = np.float32([[zoom, 0, (1 - zoom) * W / 2 + dx], [0, zoom, (1 - zoom) * H / 2]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)


# ------------------------------------------------------------------ un plan plein écran
class Still:
    """Une image en plein écran avec son mouvement. variant=1 : plan serré (gros plan sur le détail / visage)."""

    def __init__(self, path: str, s: float, e: float, W: int, H: int, rng: random.Random, variant: int = 0,
                 archive: bool = False, decor: str = "bureau"):
        self.s, self.e, self.W, self.H = s, e, W, H
        im = _read(path)
        if im is None:
            im = np.full((H, W, 3), 24, np.uint8)
        if decor == "horreur":                       # plus sombre, plus sourd
            im = cv2.convertScaleAbs(im, alpha=0.9, beta=-8)
        h, w = im.shape[:2]
        fx, fy = _focus(im)
        cover = max(W / w, H / h)
        dur = max(0.8, e - s)
        # petite photo d'époque ou très panoramique trop agrandie : tirage posé sur son propre fond flouté (2.5D)
        self.card = cover > 2.3 or (archive and w > h * 1.3 and rng.random() < 0.65)
        if self.card:
            self._prep_card(im, archive, rng)
            return
        tight = 1.28 if variant else 1.0
        zmax = 1.0 + min(0.16, 0.035 * dur + 0.05)
        moves = ["in", "out", "pan"] if w / h > 0.75 else ["in", "out"]
        self.move = rng.choice(moves) if not variant else "in"
        base = cover * tight
        self.src = cv2.resize(im, None, fx=base * zmax, fy=base * zmax,
                              interpolation=cv2.INTER_AREA if base * zmax < 1 else cv2.INTER_CUBIC)
        self.k = base * zmax              # échelle de self.src par rapport à l'image d'origine
        sw = w * base                     # largeur de l'image au zoom 1 (couvre l'écran)
        # centre de cadrage (pixels de l'image d'origine), contraint pour ne jamais montrer de bord
        def clampc(cx, cy, z):
            hw, hh = W / 2 / (base * z), H / 2 / (base * z)
            return min(max(cx, hw), w - hw), min(max(cy, hh), h - hh)
        f = (fx * w, fy * h)
        if self.move == "pan":
            span = min((sw - W) / base, W / base * min(0.55, 0.12 * dur + 0.12))
            side = 1 if fx < 0.5 else -1
            c0 = (f[0] + side * span * 0.5 * -1, f[1])
            c1 = (f[0] + side * span * 0.5, f[1])
            self.z0, self.z1 = 1.04, 1.07
        elif self.move == "in":
            c0 = (w / 2 * 0.6 + f[0] * 0.4, h / 2 * 0.6 + f[1] * 0.4)
            c1 = f
            self.z0, self.z1 = 1.0, zmax
        else:
            c0, c1 = f, (w / 2 * 0.5 + f[0] * 0.5, h / 2 * 0.5 + f[1] * 0.5)
            self.z0, self.z1 = zmax, 1.0
        self.c0, self.c1 = clampc(*c0, self.z0), clampc(*c1, self.z1)
        self._clamp = clampc
        self.base, self.w, self.h = base, w, h

    def _prep_card(self, im, archive, rng):
        W, H = self.W, self.H
        h, w = im.shape[:2]
        cover = max(W / w, H / h)
        bg = cv2.resize(im, None, fx=cover * 1.18 / 4, fy=cover * 1.18 / 4, interpolation=cv2.INTER_AREA)
        bg = cv2.GaussianBlur(bg, (0, 0), 6)
        bg = cv2.resize(bg, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
        self.bg = cv2.convertScaleAbs(bg, alpha=0.42, beta=0)
        fit = min(W * 0.88 / w, H * 0.6 / h)
        fw, fh = int(w * fit), int(h * fit)
        fg = cv2.resize(im, (fw, fh), interpolation=cv2.INTER_AREA if fit < 1 else cv2.INTER_CUBIC)
        b = 16 if archive else 0                     # bord de tirage photo pour les archives
        if b:
            fg = cv2.copyMakeBorder(fg, b, b, b, b, cv2.BORDER_CONSTANT, value=(222, 232, 238))
        pad = 60
        card = np.zeros((fg.shape[0] + 2 * pad, fg.shape[1] + 2 * pad, 4), np.uint8)
        a = np.zeros(card.shape[:2], np.uint8)
        a[pad + 18:pad + 18 + fg.shape[0], pad + 8:pad + 8 + fg.shape[1]] = 150       # ombre portée douce
        a = cv2.GaussianBlur(a, (0, 0), 22)
        card[..., 3] = a
        card[pad:pad + fg.shape[0], pad:pad + fg.shape[1], :3] = fg
        card[pad:pad + fg.shape[0], pad:pad + fg.shape[1], 3] = 255
        self.fg = card
        self.drift = rng.choice([-1, 1])
        self.tilt = rng.uniform(-1.2, 1.2)

    def frame(self, t: float, zoom: float = 1.0, dx: float = 0.0) -> np.ndarray:
        W, H = self.W, self.H
        p = _soft((t - self.s) / max(0.8, self.e - self.s))
        if self.card:
            # fond flouté qui dérive dans un sens, tirage qui avance dans l'autre : effet de profondeur (2.5D)
            zb = (1.0 + 0.06 * p) * zoom
            bh, bw = self.bg.shape[:2]
            M = np.float32([[zb, 0, W / 2 - zb * bw / 2 + self.drift * (p - 0.5) * 50 + dx * 0.6],
                            [0, zb, H / 2 - zb * bh / 2]])
            out = cv2.warpAffine(self.bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
            zf = (0.97 + 0.07 * p) * zoom
            fh, fw = self.fg.shape[:2]
            ang = math.radians(self.tilt * (1 - p * 0.5))
            M = cv2.getRotationMatrix2D((fw / 2, fh / 2), math.degrees(ang), zf)
            M[0, 2] += W / 2 - fw / 2 - self.drift * (p - 0.5) * 30 + dx
            M[1, 2] += H * 0.47 - fh / 2
            layer = cv2.warpAffine(self.fg, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
            a = layer[..., 3]
            ys, xs = np.nonzero(a[::8, ::8])
            if len(ys):
                y0, y1 = max(0, ys.min() * 8 - 8), min(H, ys.max() * 8 + 16)
                x0, x1 = max(0, xs.min() * 8 - 8), min(W, xs.max() * 8 + 16)
                al = cv2.merge([a[y0:y1, x0:x1]] * 3)
                roi = out[y0:y1, x0:x1]
                inv = cv2.bitwise_not(al)
                # ombre : le noir (rgb nul) assombrit le fond ; le tirage le recouvre (alpha 255)
                out[y0:y1, x0:x1] = cv2.add(cv2.multiply(roi, inv, scale=1 / 255),
                                            cv2.multiply(layer[y0:y1, x0:x1, :3], al, scale=1 / 255))
            return out
        z = (self.z0 + (self.z1 - self.z0) * p)
        cx = self.c0[0] + (self.c1[0] - self.c0[0]) * p
        cy = self.c0[1] + (self.c1[1] - self.c0[1]) * p
        cx, cy = self._clamp(cx, cy, z)
        zz = z * zoom
        s = self.base * zz / self.k                 # échelle de self.src vers l'écran
        M = np.float32([[s, 0, W / 2 - cx * self.k * s + dx], [0, s, H / 2 - cy * self.k * s]])
        return cv2.warpAffine(self.src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)


# ------------------------------------------------------------------ bloc « bureau 3D »
class Desk:
    """Scènes de bureau consécutives : une seule session Chrome pour toute la vidéo, images à la demande."""

    def __init__(self, session, s: float, e: float, W: int, H: int):
        self.session, self.s, self.e, self.W, self.H = session, s, e, W, H

    def frame(self, t: float, zoom: float = 1.0, dx: float = 0.0) -> np.ndarray:
        im = self.session.frame(t)
        if im.shape[1] != self.W or im.shape[0] != self.H:
            im = cv2.resize(im, (self.W, self.H), interpolation=cv2.INTER_AREA)
        return _transform(im, self.W, self.H, zoom, dx)


def _leak(W: int, H: int, side: int) -> np.ndarray:
    """Fuite de lumière chaude (pellicule) pour la transition « lumière »."""
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    cx = (W // 4) * (0.1 if side < 0 else 0.9)
    d = np.sqrt((xx - cx) ** 2 * 0.6 + (yy - H // 8 * 3) ** 2) / (H // 4)
    a = np.clip(1.15 - d * 1.6, 0, 1) ** 1.6
    im = np.dstack([a * 120, a * 190, a * 255]).astype(np.uint8)
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_LINEAR)


def blocks_from_scenes(scenes: list[dict]) -> list[dict]:
    """Plans plein écran (un bloc chacun) + scènes de bureau consécutives (un bloc). Deux plans de suite sur la même
    image = un seul plan (le mouvement continue au lieu de recommencer)."""
    out = []
    for sc in scenes:
        table = sc.get("kind") in TABLE or not sc.get("img")
        if out and table and out[-1]["table"]:
            out[-1]["e"] = sc["e"]
            out[-1]["scenes"].append(sc)
            continue
        if out and not table and not out[-1]["table"] and out[-1]["img"] == sc.get("img") and sc.get("effet") != "choc":
            out[-1]["e"] = sc["e"]
            continue
        out.append({"table": table, "s": sc["s"], "e": sc["e"], "img": sc.get("img"), "kind": sc.get("kind"),
                    "variant": sc.get("variant", 0), "effet": sc.get("effet", ""), "scenes": [sc]})
    return out


def desk_plan_scenes(blocks: list[dict], half: list[tuple[float, float]]) -> list[dict]:
    """Scènes de bureau envoyées au moteur 3D, bords de blocs élargis pour couvrir les transitions."""
    res = []
    for b, (hin, hout) in zip(blocks, half):
        if not b["table"]:
            continue
        scs = [dict(x) for x in b["scenes"]]
        scs[0]["s"] = max(0.0, scs[0]["s"] - hin)
        scs[-1]["e"] = scs[-1]["e"] + hout
        res += scs
    return res


def render(scenes: list[dict], duration: float, W: int, H: int, fps: int, seed: int, direction: dict):
    """Générateur d'images BGR (bytes bruts, W x H x 3) pour FFmpeg."""
    from . import studio
    dr = direction or {}
    rng = random.Random(seed)
    blocks = blocks_from_scenes(scenes)
    if not blocks:
        raise ValueError("aucune scène")
    blocks[0]["s"] = 0.0
    blocks[-1]["e"] = max(blocks[-1]["e"], duration)
    T0 = float(dr.get("trans_s", 0.6))
    pool = dr.get("transitions") or ["fondu", "zoom", "lumiere", "glisse"]
    # transitions entre blocs : type + durée (jamais plus de 40 % du plus court des deux plans)
    trans = []
    last = None
    for a, b in zip(blocks, blocks[1:]):
        if b.get("effet") == "choc":
            trans.append({"t": b["s"], "d": 0.0, "type": "choc"})
            continue
        choices = [x for x in pool if x != last] or pool
        typ = rng.choice(choices)
        if a["table"] or b["table"]:              # entrer sur le bureau / en sortir : zoom traversant ou fondu
            typ = rng.choice(["zoom", "fondu"]) if dr.get("nom") != "horreur" else "noir"
        last = typ
        d = min(T0, 0.4 * (a["e"] - a["s"]), 0.4 * (b["e"] - b["s"]))
        trans.append({"t": b["s"], "d": max(0.18, d), "type": typ, "side": rng.choice([-1, 1])})
    half = []
    for i in range(len(blocks)):
        hin = trans[i - 1]["d"] / 2 if i > 0 else 0.0
        hout = trans[i]["d"] / 2 if i < len(trans) else 0.0
        half.append((hin, hout))
    desk_scenes = desk_plan_scenes(blocks, half)
    session = None
    if desk_scenes:
        session = studio.DeskSession(studio.build_plan(desk_scenes, seed, dr), W, H, fps)
    decor = dr.get("decor", "bureau")
    clips = []
    for b in blocks:
        if b["table"]:
            clips.append(Desk(session, b["s"], b["e"], W, H))
        else:
            clips.append(Still(b["img"], b["s"], b["e"], W, H, rng, b["variant"], b["kind"] == "archive", decor))
    leaks = {}
    n = int(round(duration * fps))
    log.info("Montage hybride : %d plans (%d plein écran, %d blocs de bureau), %d transitions",
             len(blocks), sum(1 for b in blocks if not b["table"]), sum(1 for b in blocks if b["table"]), len(trans))
    flash_at = [x["t"] for x in trans if x["type"] == "choc"]
    try:
        k = 0
        for fi in range(n):
            t = fi / fps
            while k < len(blocks) - 1 and t >= blocks[k]["e"] + half[k][1]:
                k += 1
            tr = trans[k] if k < len(trans) else None
            out = None
            if tr and tr["d"] > 0 and t >= tr["t"] - tr["d"] / 2:
                p = (t - (tr["t"] - tr["d"] / 2)) / tr["d"]
                out = _mix(clips[k], clips[k + 1], t, p, tr, W, H, leaks)
            elif k > 0 and trans[k - 1]["d"] > 0 and t < trans[k - 1]["t"] + trans[k - 1]["d"] / 2:
                tp = trans[k - 1]
                p = (t - (tp["t"] - tp["d"] / 2)) / tp["d"]
                out = _mix(clips[k - 1], clips[k], t, p, tp, W, H, leaks)
            if out is None:
                cur = k
                if tr and tr["d"] == 0 and t >= tr["t"]:
                    cur = k + 1
                out = clips[cur].frame(t)
            for tf in flash_at:                   # choc : coupe sèche + éclair qui s'éteint en 0,15 s
                if 0 <= t - tf < 0.2:
                    out = cv2.addWeighted(out, 1.0, out, 0, 255 * math.exp(-(t - tf) * 16) * 0.55)
            yield np.ascontiguousarray(out).tobytes()
    finally:
        if session:
            session.close()


def _mix(A, B, t: float, p: float, tr: dict, W: int, H: int, leaks: dict) -> np.ndarray:
    p = min(1.0, max(0.0, p))
    e = _ease(p)
    typ = tr["type"]
    if typ == "zoom":                                # on traverse l'image : elle grossit et floute, la suivante se pose
        a = _blur_q(A.frame(t, zoom=1 + 0.22 * e), e * 0.8)
        b = _blur_q(B.frame(t, zoom=1.14 - 0.14 * e), (1 - e) * 0.8)
        return cv2.addWeighted(a, 1 - e, b, e, 0)
    if typ == "glisse":                              # poussée latérale avec flou de mouvement
        sd = tr.get("side", 1)
        m = math.sin(math.pi * p)
        a = _hblur(A.frame(t, dx=-sd * W * e), m)
        b = _hblur(B.frame(t, dx=sd * W * (1 - e)), m)
        x = int(round(W * (1 - e)))
        out = a.copy()
        if sd > 0:
            out[:, x:] = b[:, x:]
        else:
            out[:, :W - x] = b[:, :W - x]
        return out
    if typ == "flou":
        m = math.sin(math.pi * p)
        return cv2.addWeighted(_blur_q(A.frame(t), m), 1 - e, _blur_q(B.frame(t), m), e, 0)
    if typ == "noir":                                # creux sombre (jamais du noir complet : contrôle « écran noir »)
        m = math.sin(math.pi * p)
        mixed = cv2.addWeighted(A.frame(t, zoom=1 + 0.04 * e), 1 - e, B.frame(t, zoom=1.04 - 0.04 * e), e, 0)
        return cv2.convertScaleAbs(mixed, alpha=1 - 0.55 * m)
    mixed = cv2.addWeighted(A.frame(t), 1 - e, B.frame(t), e, 0)
    if typ == "lumiere":
        key = tr.get("side", 1)
        if key not in leaks:
            leaks[key] = _leak(W, H, key)
        mixed = cv2.addWeighted(mixed, 1.0, leaks[key], 0.9 * math.sin(math.pi * p), 0)
    return mixed


def coverage(scenes: list[dict]) -> float:
    """Part de la durée montrée en plein écran (contrôle qualité : le bureau ne doit pas dominer)."""
    tot = sum(sc["e"] - sc["s"] for sc in scenes) or 1.0
    return sum(sc["e"] - sc["s"] for sc in scenes if sc.get("img") and sc.get("kind") not in TABLE) / tot
