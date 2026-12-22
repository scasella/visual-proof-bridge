#!/usr/bin/env python3
"""
Checks what the pages say in plain words: the front page's story, the login example from start to finish, the cup's
three verdicts, and how the viewer labels a file it did not check itself.

    python3 verify/verify_pages.py

verify_all.py runs this too. Every number is worked out again here in Python before the page is asked for it.
"""
import copy
import html
import json
import math
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMOS, DATA, LOGIN = ROOT / "demos", ROOT / "data", ROOT / "examples" / "login_limiter"
sys.path[:0] = [str(LOGIN)]
import check_limiter  # noqa: E402

PAGES = {"home": "index.html", "grasp": "robot_grasp.html", "walkers": "walker_compare.html", "viewer": "bundle_viewer.html",
         "momentum": "stale_momentum_rig.html", "memory": "witness_rig.html"}
NAV = ["Cup", "Four robots", "Bundle viewer", "Momentum proof", "Memory proof"]


def allow_body(path: Path) -> str:
    """The allow() method as the page prints it: no indent, no docstring."""
    src = path.read_text()
    body = textwrap.dedent(src[src.index("    def allow"):])
    return re.sub(r'\n    """.*?"""', "", body, flags=re.S).strip()


def off_line(points) -> int:
    """How many measured heads land on the wrong side of the simplified model's line (one fixed gate, keys 55 degrees apart)."""
    wrong = 0
    for p in points:
        beta, mu, n = (p["coords"][k] for k in ("beta", "mu", "n"))
        row, side = [1.0, 0.0, 0.0], math.sqrt(1 - mu * mu)
        for j in range(n):
            key = [mu, side * math.cos(math.radians(55 * j)), side * math.sin(math.radians(55 * j))]
            pull = beta * sum(a * b for a, b in zip(row, key))
            row = [a - pull * b for a, b in zip(row, key)]
        wrong += (row[0] > .5) != bool(p["metrics"]["proxy_wins"])
    return wrong


def main():
    # ---- the login example, as files
    tests = subprocess.run([sys.executable, "test_limiter.py"], cwd=LOGIN, capture_output=True, text=True)
    assert tests.returncode == 0 and tests.stdout.count("PASS") == 6, f"login tests: {tests.stdout}{tests.stderr}"
    check = subprocess.run([sys.executable, "check_limiter.py"], cwd=LOGIN, capture_output=True, text=True)
    assert check.returncode == 0 and "The saved bundle matches." in check.stdout, f"login check: {check.stdout}{check.stderr}"
    first, fixed = check_limiter.search()
    broken = sum(v > 5 for v in first.values())
    assert len(first) == 3540 and max(first.values()) == first[59, 2] == 10 and max(fixed.values()) == 5

    home, viewer, readme = (DEMOS / "index.html").read_text(), (DEMOS / "bundle_viewer.html").read_text(), (ROOT / "README.md").read_text()
    for tag, name in (("code-first", "limiter.py"), ("code-fixed", "limiter_fixed.py")):
        shown = html.unescape(re.search(rf'<code id="{tag}"[^>]*>(.*?)</code>', home, re.S).group(1))
        assert shown.strip() == allow_body(LOGIN / name), f"the front page's code is not {name}"
    login = json.loads((DATA / "login_limiter_witness_bundle.json").read_text())
    embedded = json.loads(re.search(r'<script id="sample-login-limiter" type="application/json">(.*?)</script>', viewer, re.S).group(1))
    assert embedded == login, "the viewer's login sample differs from data/"
    assert f"{len(first):,} timings" in readme and "Half of them break" in readme and broken * 2 == len(first)
    for name, text in (("demos/index.html", home), ("README.md", readme), ("index.html", (ROOT / "index.html").read_text())):
        assert "AI made it look right." in text and "Check that it is." in text, f"headline missing from {name}"
        assert "hantom" not in text, f"old wording 'phantom' in {name}"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(viewport={"width": 1360, "height": 960}, reduced_motion="reduce")
        errors = []

        def visit(name, query=""):
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(f"{name}: {e}"))
            page.on("console", lambda m: errors.append(f"{name}: {m.text}") if m.type == "error" else None)
            page.goto((DEMOS / PAGES[name]).as_uri() + query, wait_until="load")
            page.wait_for_function("() => document.fonts.status === 'loaded'")
            return page

        # ---- front page
        page = visit("home")
        for version, want in (("first", first), ("fixed", fixed)):
            got = page.evaluate("v => __home.grid(v)", version)
            assert got["most"] == [want[s, w] for w in range(1, 60) for s in range(60)], f"the page's '{version}' limiter disagrees with Python"
        page.evaluate("() => { __home.setVersion('first'); __home.setBurst(59, 2); }")
        assert "All ten get through" in page.inner_text("#burst-say") and f"{broken:,} break the promise" in page.inner_text("#timings-cap")
        page.click('[data-version="fixed"]')
        assert "All ten" not in page.inner_text("#burst-say") and page.is_visible("#code-fixed") and not page.is_visible("#code-first")

        # The page asks CupPhysics, so ask it separately at each grip and hold the sentence to the limits.
        for grip, verdict in ((.6, "It would slip."), (1, "This one would work."), (None, "It would crack.")):
            button = page.locator("[data-grip]").nth(2 if grip is None else (0 if grip == .6 else 1))
            button.click()
            a = page.evaluate("g => CupPhysics.audit(g)", float(button.get_attribute("data-grip")))
            truth = "It would slip." if a["used"] > 1 else "It would crack." if a["force"] > 12 else "This one would work."
            assert verdict == truth and verdict in page.inner_text("#grip-say"), f"cup at {grip}: {page.inner_text('#grip-say')} {a}"
            if grip == .6:
                share = f"only {round(100 / a['used'])}% of"
                assert share in page.inner_text("#grip-say") and share in readme, f"cup share {share}"

        heads = json.loads((DATA / "qwen35_deltanet_witness_bundle.json").read_text())["empirical_points"]
        assert page.inner_text("#map-miss") == f"{off_line(heads)} of the {len(heads)}", page.inner_text("#map-miss")
        order = page.evaluate("() => ['.motion', '#example', '#h-walk', '#try', '#map-miss'].map(s => document.querySelector(s).getBoundingClientRect().top)")
        assert order == sorted(order), f"front page order: {order}"

        # ---- every page: same menu, cup first, memory proof last
        for name in PAGES:
            p = page if name == "home" else visit(name)
            assert p.locator(".mast nav a").all_inner_texts() == NAV, f"menu on {name}"
            if name in ("momentum", "memory"):
                assert "Advanced" in p.inner_text("main"), f"{name} is not marked advanced"
            if name != "home":
                p.close()

        # ---- viewer: what this project checked, and what a file only claims
        page = visit("viewer", "?sample=teff_gate")
        assert "Energy-weighted excision" in page.inner_text("#hdr-title"), "?sample= ignored"
        page.click('[data-sample="login_limiter"]')
        assert page.inner_text("#seal-short") == "Checked by this project’s script"

        def upload(obj):
            with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
                json.dump(obj, f)
                f.flush()
                page.set_input_files("#bundle-file", f.name)
                page.wait_for_timeout(120)

        upload(login)  # the very same numbers, but now they came from a file
        assert page.inner_text("#seal-short") == "Claimed by this file" and "None were re-run here" in page.inner_text("#seal-text")
        assert "claims" in page.input_value("#fb-text"), "the prompt does not say the numbers are claims"
        bad = copy.deepcopy(login)
        bad["thin_air_gap"], bad["integrity_seal"]["bound_violations"], bad["pinned_witnesses"][0]["kind"] = "", 3, "nonsense"
        upload(bad)
        assert page.locator("#bundle-alert li").count() >= 3, f"one upload, one list of everything wrong: {page.inner_text('#bundle-alert')}"

        rig = visit("memory")
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            f.write((DATA / "qwen35_deltanet_witness_bundle.json").read_text())
            f.flush()
            rig.set_input_files("#bundle-file", f.name)
            rig.wait_for_timeout(200)
            assert "not re-run" in rig.inner_text("main") and "claimed by your file" in rig.inner_text("main"), "memory proof: an upload is not marked as claimed"
        assert not errors, errors
        browser.close()
    print(f"9. Plain-words checks PASS (login example {broken:,} of {len(first):,} broken, 0 after the fix; cup slips, holds, cracks; uploads marked as claims)")


if __name__ == "__main__":
    main()
