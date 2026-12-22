"""Rendu « studio » : plateau 3D (render3d/engine.js, Three.js) dans Chrome headless, image par image.

Chaque scène de la narration devient un plan : la caméra glisse vers l'objet dont on parle (photo d'archive,
document, carte à épingles) ou passe en 2D plein écran pour un chiffre. Pas de GPU : rendu logiciel
(SwiftShader), ~0,2-0,3 s par image en 1080x1920.
"""
from __future__ import annotations

import base64
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .core import CFG, ROOT, log

ENGINE = ROOT / "render3d" / "engine.html"
CHAT = ROOT / "render3d" / "chat.html"          # format conversation (messagerie animée en 2D)
CHROME_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
               "--allow-file-access-from-files", "--disable-web-security"]


# Dessin 2D sans accélération émulée : sur certaines machines GitHub, le GPU logiciel coûte ~3 s par image de plateau.
ARGS_2D = ["--disable-gpu", "--disable-accelerated-2d-canvas", "--allow-file-access-from-files", "--disable-web-security"]


def mode_rapide(plan: dict, duree: float, W: int, H: int, fps: int, page: Path) -> tuple[list[str], float]:
    """Mesure chaque façon de dessiner sur un extrait et rend (options Chrome, secondes par image) de la plus rapide."""
    import time
    res = []
    for nom, args in (("2D logiciel", ARGS_2D), ("GPU émulé", CHROME_ARGS)):
        try:
            gen, n, t0 = render_frames(plan, duree, W, H, fps, page, args), 0, None
            for _ in gen:                                      # la 1re image (chargement) n'est pas comptée
                if t0 is None:
                    t0 = time.time()
                    continue
                n += 1
                if n >= 90 or time.time() - t0 > 45:
                    break
            gen.close()
            res.append(((time.time() - t0) / max(1, n), nom, args))
            log.info("Vitesse de rendu (%s) : %.3f s par image", nom, res[-1][0])
        except Exception as e:
            log.warning("Mode de rendu « %s » indisponible : %s", nom, str(e)[:160])
    if not res:
        return CHROME_ARGS, 1.0
    v, _, args = min(res, key=lambda r: r[0])
    return args, v


def available() -> bool:
    return ENGINE.exists() and (ROOT / "render3d" / "node_modules" / "three").exists() and bool(_chrome())


def _chrome() -> str | None:
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


def build_plan(scenes: list[dict], seed: int, direction: dict | None = None) -> dict:
    """Scènes calées sur la voix -> objets du plateau + plans de caméra. direction = usine.direction (décor,
    rythme des raccords) ; chaque plan garde son effet (« choc ») et chaque objet son fil rouge (« lien »)."""
    items, shots = {}, []
    for k, sc in enumerate(scenes):
        vid = sc.get("vid") or f"img{k}"
        kind = sc.get("kind")
        if vid not in items:
            if kind in ("archive", "reconstitution") and sc.get("img"):
                items[vid] = {"type": "photo", "src": Path(sc["img"]).resolve().as_uri(),
                              "archive": kind == "archive", "legende": (sc.get("spec") or {}).get("legende", ""),
                              "lien": (sc.get("spec") or {}).get("lien")}
            elif kind in ("document", "carte", "chiffre"):
                items[vid] = {"type": kind, **(sc.get("spec") or {})}
            elif kind == "tableau":
                # relier les preuves : les images déjà montrées tombent sur le bureau une à une, reliées par un fil rouge
                pieces, prev = [], None
                for j, pc in enumerate((sc.get("spec") or {}).get("pieces", [])):
                    pid = f"piece:{pc['id']}"
                    if pid not in items:
                        items[pid] = {"type": "photo", "src": Path(pc["src"]).resolve().as_uri(),
                                      "archive": bool(pc.get("archive")), "legende": pc.get("legende", ""),
                                      "t0": round(sc["s"] + 0.1 + j * 0.45, 3), "lien": prev}
                    pieces.append(pid)
                    prev = pid
                if len(pieces) < 2:
                    continue
                items[vid] = {"group": pieces}
            else:
                continue
        if kind == "tableau" or "group" in items.get(vid, {}):
            grp = items[vid]["group"]
            shots.append({"s": round(sc["s"], 3), "e": round(sc["e"], 3), "item": grp[0], "group": grp,
                          "variant": sc.get("variant", 0), "fx": sc.get("effet") or ""})
            continue
        shots.append({"s": round(sc["s"], 3), "e": round(sc["e"], 3), "item": vid, "variant": sc.get("variant", 0),
                      "fx": sc.get("effet") or ""})
    d = direction or {}
    items = {k: v for k, v in items.items() if "group" not in v}        # un tableau n'est pas un objet du plateau
    return {"items": items, "shots": shots, "seed": seed, "decor": d.get("decor", "bureau"), "trans": d.get("trans", 0.6),
            "motionBlur": CFG["video"].get("flou_mouvement", True)}


def render_frames(plan: dict, duration: float, W: int, H: int, fps: int, page: Path | None = None, args: list[str] | None = None):
    """Générateur d'images JPEG (bytes). page = engine.html (plateau 3D) ou chat.html (conversation)."""
    import time

    from playwright.sync_api import sync_playwright

    n = int(round(duration * fps))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=_chrome(), args=args or CHROME_ARGS)
        page_path = page
        page = browser.new_page(viewport={"width": 400, "height": 400})
        page.on("console", lambda m: m.type == "error" and log.warning("studio3d: %s", m.text))
        page.on("pageerror", lambda e: log.warning("studio3d (page): %s", e))
        page.goto((page_path or ENGINE).resolve().as_uri())
        page.wait_for_function("typeof window.init === 'function'", timeout=60000)
        page.evaluate("cfg => window.init(cfg)", {**plan, "W": W, "H": H, "fps": fps})
        log.info("Rendu prêt (%s) : %d images à rendre", (page_path or ENGINE).stem, n)
        t0 = time.time()
        try:
            for i in range(n):
                if i and i % 600 == 0:
                    log.info("Rendu : %d/%d images (%.3f s par image)", i, n, (time.time() - t0) / i)
                url = page.evaluate(f"window.frame({i / fps:.4f})")
                yield base64.b64decode(url.split(",", 1)[1])
        finally:
            browser.close()


class DeskSession:
    """Bureau 3D piloté image par image, à la demande (montage hybride : seuls les passages au bureau sont rendus)."""

    def __init__(self, plan: dict, W: int, H: int, fps: int):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(executable_path=_chrome(), args=CHROME_ARGS)
        self.page = self._browser.new_page(viewport={"width": 400, "height": 400})
        self.page.on("pageerror", lambda e: log.warning("studio3d (page): %s", e))
        self.page.goto(ENGINE.resolve().as_uri())
        self.page.wait_for_function("typeof window.init === 'function'", timeout=60000)
        self.page.evaluate("cfg => window.init(cfg)", {**plan, "W": W, "H": H, "fps": fps})
        self.n = 0

    def frame(self, t: float):
        import cv2
        import numpy as np
        url = self.page.evaluate(f"window.frame({t:.4f})")
        self.n += 1
        return cv2.imdecode(np.frombuffer(base64.b64decode(url.split(",", 1)[1]), np.uint8), cv2.IMREAD_COLOR)

    def close(self):
        try:
            self._browser.close()
        finally:
            self._pw.stop()
        log.info("Bureau 3D : %d images rendues", self.n)


GRADE = "noise=alls=5:allf=t,vignette=angle=PI/4.6"   # grain pellicule + vignette légère


def _render_job(job: dict) -> str:
    """Un plateau (ex. un chapitre) -> une vidéo muette. Exécuté dans un processus à part (son propre Chrome)."""
    W, H, fps = job["W"], job["H"], job["fps"]
    out = Path(job["out"])
    if out.exists() and out.stat().st_size > 1000:
        return str(out)                                   # déjà rendu (reprise après interruption)
    tmp = out.with_suffix(".part.mp4")
    grade = GRADE.replace("alls=5", f"alls={job.get('grain', 5)}").replace("PI/4.6", job.get("vignette", "PI/4.6"))
    if job.get("grade"):
        grade = f"{job['grade']},{grade}"
    cine = f"{job['cine']},format=yuv420p," if job.get("cine") else ""
    vf = f"scale={job.get('outW', W)}:{job.get('outH', H)}:flags=lanczos,{cine}{grade}"
    if job.get("ass"):
        vf += f",ass={Path(job['ass']).as_posix()}:fontsdir={(ROOT / 'assets' / 'fonts').as_posix()}"
    if job.get("fade_in"):
        vf += f",fade=t=in:st=0:d={job['fade_in']}"
    if job.get("fade_out"):
        vf += f",fade=t=out:st={max(0.0, job['duration'] - job['fade_out']):.3f}:d={job['fade_out']}"
    vf += ",format=yuv420p"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg",
           "-i", "-", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", str(job.get("crf", 18)),
           "-r", str(fps), "-an", str(tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fr in render_frames(job["plan"], job["duration"], W, H, fps):
            proc.stdin.write(fr)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg (segment {out.name}) code {rc}")
    tmp.replace(out)
    return str(out)


def render_segments(jobs: list[dict], workers: int | None = None) -> list[str]:
    """Rend plusieurs plateaux EN PARALLÈLE (un Chrome par processus). Les runners GitHub des repos publics ont
    4 cœurs : 3 rendus simultanés ≈ 2,5x plus rapide qu'un seul. Renvoie les chemins dans l'ordre des jobs."""
    workers = max(1, min(len(jobs), workers or max(1, (os.cpu_count() or 2) - 1)))
    log.info("Rendu 3D de %d segments sur %d processus", len(jobs), workers)
    if workers == 1:
        return [_render_job(j) for j in jobs]
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i]["duration"])   # les plus longs d'abord
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {i: ex.submit(_render_job, jobs[i]) for i in order}
        return [futs[i].result() for i in range(len(jobs))]
