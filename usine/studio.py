"""Rendu « studio » : plateau 3D (render3d/engine.js, Three.js) dans Chrome headless, image par image.

Chaque scène de la narration devient un plan : la caméra glisse vers l'objet dont on parle (photo d'archive,
document, carte à épingles) ou passe en 2D plein écran pour un chiffre. Pas de GPU : rendu logiciel
(SwiftShader), ~0,2-0,3 s par image en 1080x1920.
"""
from __future__ import annotations

import base64
import shutil
from pathlib import Path

from .core import ROOT, log

ENGINE = ROOT / "render3d" / "engine.html"
CHROME_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
               "--allow-file-access-from-files", "--disable-web-security"]


def available() -> bool:
    return ENGINE.exists() and (ROOT / "render3d" / "node_modules" / "three").exists() and bool(_chrome())


def _chrome() -> str | None:
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


def build_plan(scenes: list[dict], seed: int) -> dict:
    """Scènes calées sur la voix -> objets du plateau + plans de caméra."""
    items, shots = {}, []
    for k, sc in enumerate(scenes):
        vid = sc.get("vid") or f"img{k}"
        kind = sc.get("kind")
        if vid not in items:
            if kind in ("archive", "reconstitution") and sc.get("img"):
                items[vid] = {"type": "photo", "src": Path(sc["img"]).resolve().as_uri(),
                              "archive": kind == "archive", "legende": (sc.get("spec") or {}).get("legende", "")}
            elif kind in ("document", "carte", "chiffre"):
                items[vid] = {"type": kind, **(sc.get("spec") or {})}
            else:
                continue
        shots.append({"s": round(sc["s"], 3), "e": round(sc["e"], 3), "item": vid, "variant": sc.get("variant", 0)})
    return {"items": items, "shots": shots, "seed": seed}


def render_frames(plan: dict, duration: float, W: int, H: int, fps: int):
    """Générateur d'images JPEG (bytes)."""
    from playwright.sync_api import sync_playwright

    n = int(round(duration * fps))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=_chrome(), args=CHROME_ARGS)
        page = browser.new_page(viewport={"width": 400, "height": 400})
        page.on("console", lambda m: m.type == "error" and log.warning("studio3d: %s", m.text))
        page.on("pageerror", lambda e: log.warning("studio3d (page): %s", e))
        page.goto(ENGINE.resolve().as_uri())
        page.wait_for_function("typeof window.init === 'function'", timeout=60000)
        page.evaluate("cfg => window.init(cfg)", {**plan, "W": W, "H": H, "fps": fps})
        log.info("Plateau 3D prêt : %d objets, %d plans, %d images à rendre", len(plan["items"]),
                 len(plan["shots"]), n)
        try:
            for i in range(n):
                url = page.evaluate(f"window.frame({i / fps:.4f})")
                yield base64.b64decode(url.split(",", 1)[1])
        finally:
            browser.close()
