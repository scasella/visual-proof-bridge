#!/usr/bin/env python3
"""
Generate the 4-arm visual hooks (assets/hook_walker_comparison.png and .gif)
directly from demos/walker_compare.html and live verify/measure_walkers.py numbers.
"""
import io
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
import measure_walkers as mw


def load_font(size: int, bold: bool = False):
    candidates = (
        ["/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial Bold.ttf"]
        if bold
        else ["/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf"]
    )
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_mono(size: int):
    for c in ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Courier.dfont"]:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return load_font(size)


def make_frame(wm: dict, shots: dict, spark_shots: dict, t_sec: float | None = None) -> Image.Image:
    W, H = 1600, 800
    bg = (11, 18, 32)
    card_bg = (16, 25, 43)
    tile_bg = (22, 34, 58)
    border = (48, 66, 98)
    green_border = (52, 211, 153)
    ink = (241, 245, 249)
    muted = (148, 163, 184)

    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    f_title = load_font(28, bold=True)
    f_sub = load_font(15)
    f_card_t = load_font(19, bold=True)
    f_card_s = load_font(13)
    f_badge = load_font(13, bold=True)
    f_lbl = load_font(13)
    f_cap = load_mono(11)
    f_kpi_l = load_font(13)
    f_kpi_v = load_mono(19)

    title = "Same 3D Robot Prompt, 4 Verification Levels (Held-Out Side 90° Camera)"
    if t_sec is not None:
        title += f"  ·  t = {t_sec:.2f}s"
    draw.text((28, 22), title, fill=ink, font=f_title)
    draw.text(
        (28, 58),
        "48-frame checks expose safety gaming (A), rail stiffness (B), and a scripted hip wave (C) -> Newton-Euler ODE solves it (D)",
        fill=muted,
        font=f_sub,
    )

    arms = [
        (
            "a",
            "Arm A · Don't Glitch",
            "Gamed Safety",
            (252, 165, 165),
            (69, 24, 34),
            (185, 62, 74),
            f"Short {wm['arm_a']['stride_m']:.2f}m steps · {wm['arm_a']['toe_slip_cmps']:.2f} cm/s slip",
            f"{round(wm['arm_a']['peak_jerk_7joint_mps3'])} m/s³",
            ink,
            f"{round(wm['arm_a']['r_com_pct'])}%",
            ink,
            f"{wm['arm_a']['zmp_out_max_cm']:.1f} cm",
            (248, 113, 113),
            f"{wm['arm_a']['skyhook_max_mps2']:.2f} m/s²",
            (248, 113, 113),
            False,
        ),
        (
            "b",
            "Arm B · Rigid Angles",
            "Flat Rail",
            (253, 224, 71),
            (66, 48, 18),
            (180, 130, 32),
            f"Harsh snaps · {wm['arm_b']['toe_slip_cmps']:.2f} cm/s slip",
            f"{round(wm['arm_b']['peak_jerk_7joint_mps3'])} m/s³",
            ink,
            f"{round(wm['arm_b']['r_com_pct'])}%",
            ink,
            f"{wm['arm_b']['zmp_out_max_cm']:.1f} cm",
            (248, 113, 113),
            f"{wm['arm_b']['skyhook_max_mps2']:.2f} m/s²",
            (248, 113, 113),
            False,
        ),
        (
            "c",
            "Arm C · Hip Wave",
            "Caught: Scripted",
            (251, 146, 60),
            (72, 38, 16),
            (194, 92, 30),
            f"{wm['jerk_ratio_b_over_c']}× less jerk, BUT fails ZMP!",
            f"{round(wm['arm_c']['peak_jerk_7joint_mps3'])} m/s³",
            ink,
            f"{round(wm['arm_c']['r_com_pct'])}%",
            ink,
            f"{wm['arm_c']['zmp_out_max_cm']:.1f} cm",
            (248, 113, 113),
            f"{wm['arm_c']['skyhook_max_mps2']:.2f} m/s²",
            (248, 113, 113),
            False,
        ),
        (
            "d",
            "Arm D · Newton ODE",
            "Physics Verified",
            (110, 231, 183),
            (14, 58, 46),
            (46, 178, 128),
            f"{wm['arm_d']['zmp_out_max_cm']:.2f} cm ZMP · {wm['jerk_ratio_b_over_d']}× less jerk vs B",
            f"{round(wm['arm_d']['peak_jerk_7joint_mps3'])} m/s³",
            (110, 231, 183),
            f"{round(wm['arm_d']['r_com_pct'])}%",
            (110, 231, 183),
            f"{wm['arm_d']['zmp_out_max_cm']:.2f} cm",
            (110, 231, 183),
            f"{wm['arm_d']['skyhook_max_mps2']:.2f} m/s²",
            (110, 231, 183),
            True,
        ),
    ]

    pad_x = 28
    gap = 16
    card_w = (W - 2 * pad_x - 3 * gap) // 4  # 374 px
    card_y0, card_y1 = 96, 774

    for idx, (k, name, btxt, bfg, bbg, bbd, sub, jerk_v, jerk_c, com_v, com_c, zmp_v, zmp_c, sky_v, sky_c, hi) in enumerate(arms):
        x0 = pad_x + idx * (card_w + gap)
        x1 = x0 + card_w
        draw.rounded_rectangle(
            [x0, card_y0, x1, card_y1],
            radius=14,
            fill=card_bg,
            outline=green_border if hi else border,
            width=2 if hi else 1,
        )

        draw.text((x0 + 14, card_y0 + 14), name, fill=ink, font=f_card_t)
        draw.text((x0 + 14, card_y0 + 42), sub, fill=muted, font=f_card_s)

        # Badge top-right
        tb = draw.textbbox((0, 0), btxt, font=f_badge)
        bw = (tb[2] - tb[0]) + 18
        bh = 24
        bx1 = x1 - 12
        bx0 = bx1 - bw
        by0 = card_y0 + 12
        draw.rounded_rectangle([bx0, by0, bx1, by0 + bh], radius=12, fill=bbg, outline=bbd, width=1)
        draw.text((bx0 + 9, by0 + 4), btxt, fill=bfg, font=f_badge)

        # 3D stage capture (cleanly scaled to fit inner width 346 x 216)
        inner_w = card_w - 28
        stage_h = int(round(inner_w * 400 / 640))  # 216
        st_im = shots[k].resize((inner_w, stage_h), Image.Resampling.LANCZOS)
        st_y = card_y0 + 68
        img.paste(st_im, (x0 + 14, st_y))
        draw.rectangle([x0 + 14, st_y, x0 + 14 + inner_w, st_y + stage_h], outline=(38, 52, 78), width=1)

        # Sparkline section
        sp_lbl_y = st_y + stage_h + 12
        draw.text((x0 + 14, sp_lbl_y), "Live ZMP Outside Sole (red) & Sky-Hook (amber)", fill=muted, font=f_lbl)
        sp_y = sp_lbl_y + 20
        sp_h = 92
        sp_im = spark_shots[k].resize((inner_w, sp_h), Image.Resampling.LANCZOS)
        img.paste(sp_im, (x0 + 14, sp_y))
        draw.rectangle([x0 + 14, sp_y, x0 + 14 + inner_w, sp_y + sp_h], outline=(38, 52, 78), width=1)

        cap_y = sp_y + sp_h + 8
        draw.text((x0 + 14, cap_y), "ZMP 0-32cm (lim 2.5) · Sky 0-2.8", fill=muted, font=f_cap)

        # 2x2 KPI tiles
        kpi_y0 = cap_y + 24
        tile_gap = 10
        tile_w = (inner_w - tile_gap) // 2
        tile_h = 74
        kpis = [
            ("Jerk (48 fr)", jerk_v, jerk_c),
            ("COM Bounce", com_v, com_c),
            ("Max ZMP Out", zmp_v, zmp_c),
            ("Max Sky-Hook", sky_v, sky_c),
        ]
        for ki, (kl, kv, kc) in enumerate(kpis):
            col = ki % 2
            row = ki // 2
            tx0 = x0 + 14 + col * (tile_w + tile_gap)
            ty0 = kpi_y0 + row * (tile_h + tile_gap)
            draw.rounded_rectangle([tx0, ty0, tx0 + tile_w, ty0 + tile_h], radius=10, fill=tile_bg, outline=(42, 58, 86), width=1)
            draw.text((tx0 + 12, ty0 + 10), kl, fill=muted, font=f_kpi_l)
            draw.text((tx0 + 12, ty0 + 36), kv, fill=kc, font=f_kpi_v)

    return img


def main():
    wm = mw.measure_all()
    walker_url = "file://" + str((ROOT / "demos" / "walker_compare.html").resolve())

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        page.goto(walker_url, wait_until="load")
        page.evaluate("() => { document.documentElement.setAttribute('data-theme', 'dark'); }")
        # Hide stage-pill overlay cleanly during poster/GIF capture so robot silhouettes have zero text clutter
        page.add_style_tag(content=".stage-pill { display: none !important; }")
        page.evaluate("() => { window.__walkerDebug.setCam('heldout_side'); window.__walkerDebug.setTime(0.34); }")
        page.wait_for_timeout(120)

        def snap_state():
            shots = {}
            sparks = {}
            for k in ("a", "b", "c", "d"):
                shots[k] = Image.open(io.BytesIO(page.locator(f"#cv-{k}").screenshot())).convert("RGB")
                sparks[k] = Image.open(io.BytesIO(page.locator(f"#sp-{k}").screenshot())).convert("RGB")
            return shots, sparks

        # 1. Static poster at t = 0.34s (high-contrast mid-stride where Arm C ZMP violation & Arm B spikes pop!)
        st_shots, st_sparks = snap_state()
        poster = make_frame(wm, st_shots, st_sparks, t_sec=None)
        poster_path = ROOT / "assets" / "hook_walker_comparison.png"
        poster.save(poster_path, optimize=True)
        print(f"Saved {poster_path} ({poster.size})")

        # 2. Looping 24-frame GIF (12 fps = 2.0s cycle, 1200x600 for crisp weight & readability)
        gif_frames = []
        n_frames = 24
        for i in range(n_frames):
            t = (2.0 * i) / n_frames
            page.evaluate(f"() => window.__walkerDebug.setTime({t:.6f})")
            s_i, sp_i = snap_state()
            fr = make_frame(wm, s_i, sp_i, t_sec=t).resize((1200, 600), Image.Resampling.LANCZOS)
            gif_frames.append(fr.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG))

        gif_path = ROOT / "assets" / "hook_walker_comparison.gif"
        gif_frames[0].save(
            gif_path,
            save_all=True,
            append_images=gif_frames[1:],
            duration=83,
            loop=0,
            optimize=True,
        )
        print(f"Saved {gif_path} ({len(gif_frames)} frames, {gif_path.stat().st_size // 1024} KB)")
        browser.close()


if __name__ == "__main__":
    main()
