#!/usr/bin/env python3
"""
Regenerate every picture used by the README and the front page.

Each one is a photograph of the real pages, never a separate drawing, so the pictures cannot drift from
the demos and the numbers in them are the ones verify_all.py checks. Fonts are the ones in demos/system,
so the result is the same on macOS, Linux and Windows.

    python3 verify/generate_walker_hooks.py              # everything
    python3 verify/generate_walker_hooks.py banner gif   # only some
"""
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMOS, ASSETS = ROOT / "demos", ROOT / "assets"
THEMES = ("light", "dark")


class Camera:
    """One page at one size and theme, with extra CSS to frame the shot."""

    def __init__(self, page_name: str, theme: str, width: int, height: int, scale: float, css: str = ""):
        self.args = (page_name, theme, width, height, scale, css)

    def __enter__(self):
        name, theme, width, height, scale, css = self.args
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(channel="chrome", headless=True)
        ctx = self._browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=scale, reduced_motion="reduce")
        ctx.add_init_script(f"localStorage.setItem('visual-proof-bridge-theme', '{theme}')")
        page = ctx.new_page()
        page.goto((DEMOS / name).as_uri(), wait_until="load")
        page.add_style_tag(content=css + "\n*, *::before, *::after { transition: none !important; }")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(500)
        self.page = page
        return self

    def __exit__(self, *exc):
        self._browser.close()
        self._pw.stop()

    def shoot(self, first: str, last: str | None = None, pad: int = 0, full_width: bool = False) -> Image.Image:
        """Photograph from the top of one element to the bottom of another."""
        clip = self.page.evaluate("""([a, b, pad, wide]) => {
          const p = document.querySelector(a).getBoundingClientRect(), q = document.querySelector(b).getBoundingClientRect();
          const x0 = wide ? 0 : Math.min(p.left, q.left) - pad, x1 = wide ? document.documentElement.clientWidth : Math.max(p.right, q.right) + pad;
          return { x: x0, y: p.top + scrollY - pad, width: x1 - x0, height: q.bottom - p.top + 2 * pad };
        }""", [first, last or first, pad, full_width])
        return Image.open(io.BytesIO(self.page.screenshot(clip=clip, full_page=True))).convert("RGB")


def save_png(img: Image.Image, path: Path) -> None:
    # Flat colour and type survive a 256-colour palette untouched to the eye, at a third of the size.
    img.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True) if path.stem.startswith(("banner", "social")) else img.save(path, optimize=True)
    print(f"{path.relative_to(ROOT)}  {img.width}x{img.height}  {path.stat().st_size // 1024} KB")


def themed(stem: str, theme: str) -> Path:
    return ASSETS / (f"{stem}.png" if theme == "light" else f"{stem}-dark.png")


HERO = ".mast, .hero-row, .plate-cap, .grip-row, .gate .grip { display: none !important; }"
TOO_SOFT = "() => { __home.setGrip(.6); __home.setDivider(.5); __home.setTime(1.75); }"  # a grip that looks fine and would drop the cup


def banner(theme: str) -> None:
    css = HERO + " .hero-copy { padding: 34px 32px 26px !important; } .hero .plate-stage { height: 372px; }"
    with Camera("index.html", theme, 980, 900, 2, css) as cam:
        cam.page.evaluate(TOO_SOFT)
        cam.page.wait_for_timeout(200)
        save_png(cam.shoot(".hero", ".plate-stage", full_width=True), themed("banner", theme))


def social() -> None:
    """The card shown when someone shares a link to the site."""
    css = HERO + " .hero-copy { padding: 26px 32px 20px !important; } .hero h1 { font-size: 62px !important; } .hero .plate-stage { height: 330px; }"
    with Camera("index.html", "light", 1000, 900, 1.2, css) as cam:
        cam.page.evaluate(TOO_SOFT)
        cam.page.wait_for_timeout(200)
        img = cam.shoot(".hero", ".plate-stage", full_width=True)
        assert img.height >= 630, "social card is shorter than its crop"
        save_png(img.crop((0, 0, 1200, 630)), ASSETS / "social.png")


def example(theme: str) -> None:
    """The login limiter: ten tries around the minute, and the map of every timing."""
    css = """.mast { display: none !important; } .case-check { width: 860px; padding: 10px 22px; background: var(--bg); } .case-check > :not(#burst-say, #burst, #timings) { display: none !important; }
      #burst-say { margin: 0 0 6px !important; } #timings { height: 330px !important; }"""
    with Camera("index.html", theme, 1440, 1000, 2, css) as cam:
        cam.page.evaluate("() => { __home.setVersion('first'); __home.setBurst(59, 2); }")
        cam.page.wait_for_timeout(200)
        save_png(cam.shoot(".case-check"), themed("hook_login_limiter", theme))


FOUR_UP = """.mast, .motion, .controls, .tool-head, .notes { display: none !important; }
  main.wrap { padding: 0 !important; margin: 0 !important; max-width: none !important; }
  .bench { margin: 0 !important; border-radius: 0; grid-template-columns: repeat(4, minmax(0, 1fr)) !important; grid-template-rows: repeat(9, auto) !important; }
  .arm-card { border-left: 1px solid var(--line) !important; } .arm-card:first-child { border-left: 0 !important; }
  .arm-card .arm-head { border-top: 0 !important; }"""


def walker_gif() -> None:
    """The four walkers over one full 2 s stride, in the side view the AI never saw."""
    n, first = 24, 4  # open on the frame where A is at its worst and B nearly so: some readers only ever see that one
    css = FOUR_UP + """ .bench { border: 0 !important; grid-template-rows: repeat(3, auto) !important; } .arm-card { grid-row: span 3 !important; }
      .arm-caption, .meters, .small-stats { display: none !important; } .stage-wrap { height: 330px !important; } .live { border: 0; padding-bottom: 6px; }"""
    with Camera("walker_compare.html", "dark", 920, 700, 1.3, css) as cam:
        frames = []
        for i in range(n):
            cam.page.evaluate(f"() => {{ __walkerDebug.setPlaying(false); __walkerDebug.setTime({2 * ((i + first) % n) / n}); }}")
            frames.append(cam.shoot("#walkers-grid"))
    # one palette for the whole loop, taken from frames across it, so colours never flicker
    w, h = frames[0].size
    sheet = Image.new("RGB", (w, h * 4))
    for k in range(4):
        sheet.paste(frames[k * n // 4], (0, k * h))
    palette = sheet.quantize(255, method=Image.Quantize.MEDIANCUT)
    out = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    path = ASSETS / "hook_walker_comparison.gif"
    # GIF time runs in hundredths of a second: 8, 8, 9 keeps 24 frames at exactly 2.00 s
    out[0].save(path, save_all=True, append_images=out[1:], duration=[80, 80, 90] * (n // 3), loop=0, optimize=True, disposal=1)
    print(f"{path.relative_to(ROOT)}  {w}x{h}  {n} frames  {path.stat().st_size // 1024} KB")


def walker_sheet(theme: str) -> None:
    css = FOUR_UP + " .stage-wrap { height: 350px !important; }"
    with Camera("walker_compare.html", theme, 1240, 900, 1.5, css) as cam:
        cam.page.evaluate("() => { __walkerDebug.setPlaying(false); __walkerDebug.setTime(.62); }")
        cam.page.wait_for_timeout(200)
        save_png(cam.shoot("#walkers-grid"), themed("hook_walker_comparison", theme))


def deltanet_sheet(theme: str) -> None:
    css = """.gap-grid { margin-top: 40px !important; grid-template-columns: minmax(0, 1.45fr) minmax(260px, 1fr) !important; gap: 24px 40px !important; }
      .maps { gap: 22px !important; } .gap-text .seg { display: none; } .mast { position: static !important; }"""
    with Camera("index.html", theme, 1000, 900, 1.75, css) as cam:
        save_png(cam.shoot(".maps", ".gap-grid", pad=30), themed("hook_witness_rig", theme))


def plates(theme: str) -> None:
    """Contact-sheet thumbnails for the front page."""
    css = """.cv-3d { width: 480px !important; height: 300px !important; flex: none !important; }"""
    jobs = [("momentum", "stale_momentum_rig.html", "__rigStep(1)"), ("viewer", "bundle_viewer.html", "__bundleViewer.loadSample('login_limiter')")]
    for stem, page_name, js in jobs:
        with Camera(page_name, theme, 1200, 1000, 2, css) as cam:
            cam.page.evaluate(f"() => {{ {js}; }}")
            cam.page.wait_for_timeout(400)
            path = ASSETS / "plates" / f"{stem}-{theme}.jpg"
            cam.shoot("#cv-3d").save(path, quality=88, optimize=True)
            print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


def grasp_plate() -> None:
    css = ".now, .key { display: none !important; } .stage-wrap, #scene, #forces { width: 960px !important; height: 600px !important; } main.wrap { max-width: none !important; }"
    with Camera("robot_grasp.html", "dark", 1500, 1000, 1, css) as cam:
        cam.page.evaluate("() => { const s = document.querySelector('#seek'); s.value = 1.35; s.dispatchEvent(new Event('input')); }")
        cam.page.wait_for_timeout(700)
        path = ASSETS / "plates" / "grasp.jpg"
        cam.shoot("#scene").save(path, quality=88, optimize=True)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


JOBS = {
    "gif": [(walker_gif,)],
    "banner": [(banner, t) for t in THEMES] + [(social,)],
    "walkers": [(walker_sheet, t) for t in THEMES],
    "example": [(example, t) for t in THEMES],
    "deltanet": [(deltanet_sheet, t) for t in THEMES],
    "plates": [(plates, t) for t in THEMES] + [(grasp_plate,)],
}

if __name__ == "__main__":
    unknown = [a for a in sys.argv[1:] if a not in JOBS]
    if unknown:
        sys.exit(f"Unknown: {', '.join(unknown)}. Choose from: {', '.join(JOBS)}")
    (ASSETS / "plates").mkdir(parents=True, exist_ok=True)
    todo = [job for name in (sys.argv[1:] or JOBS) for job in JOBS[name]]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for done in [pool.submit(fn, *args) for fn, *args in todo]:
            done.result()
