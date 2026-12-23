#!/usr/bin/env python3
"""
Anti-mutation, parity, pixel-parity, contrast, mobile & UX verification gate for visual-proof-bridge:
1. Validates witness_bundle/v1 JSON (embedded + data/*.json) AND runs 9 hostile/crash mutation checks
   against validate_bundle.py (including missing bound, lower>c, list kind/topology, empty/malformed JSON).
2. Recomputes all Arm A/B/C walker metrics via measure_walkers.py and all Qwen3.5/Chasm stats from
   data/qwen35_deltanet_witness_bundle.json, verifying displayed copy in HTML + README matches truth.
3. Checks zero external CDNs + node --check JS syntax on all 3 HTML pages.
4. Verifies 65-case JS-vs-Python math parity (< 1e-12) on demos/witness_rig.html.
5. Audits ALL P0/P1 interactive behaviors in real headless Chrome:
   - P0: All 72/72 real Qwen3.5 heads satisfy displayed measured error <= displayed proven ceiling!
   - P0-2 / 5px drag threshold: Clicking + 2px micro-drag on losing head L9_H13 keeps selection intact.
   - Step 2 consistency: auto-selects median head L2_H2 (1.71x worse, zero >100x contradiction).
   - L9_H7 shows 1.05x worse (not 1.0x), explains true T_eff=0.594 > 1/3, and shows inline map readout.
   - Preset highlight clears when moving a slider; slider step at n=264 < 30ms.
   - Hostile bundle uploads (wrong axes, exact>bound, tol=1e9) rejected with nearby alert; minimal valid
     DeltaNet bundle clears stale Qwen percentages.
   - Exact Arm B pixel parity: #cv-b in walker_compare.html vs demos/walkers/arm_b_r2.html == 0 max diff
     across t={0.34, 1.10} x 3 cameras!
   - WCAG >= 4.5 contrast in BOTH light & dark mode (including accent text & homepage goal tiles).
   - Min font >= 12px & zero horizontal overflow at 390x844 mobile across all 3 pages.
"""
import base64
import copy
import io
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMOS = ROOT / "demos"
DATA = ROOT / "data"
SHOTS = ROOT / "verify" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)

SKILLS_SCRIPTS = ROOT / "skills" / "visual-witness-rig" / "scripts"
sys.path.insert(0, str(SKILLS_SCRIPTS))
sys.path.insert(0, str(ROOT / "verify"))
import validate_bundle as vb
import measure_walkers as mw


def py_eval(beta, mu, n, phi_deg, gamma):
    phi = math.radians(phi_deg)
    sin_t = math.sqrt(max(0.0, 1.0 - mu * mu))
    Q = np.eye(3)
    keys = []
    for j in range(n):
        ang = j * phi
        k = np.array([mu, sin_t * math.cos(ang), sin_t * math.sin(ang)], dtype=float)
        keys.append(k)
        Q = Q @ (np.eye(3) - beta * np.outer(k, k))
    rQ = Q[0]
    e0 = np.array([1.0, 0.0, 0.0])
    proxy_err = gamma * float(np.linalg.norm(e0 - rQ))
    noup_err = gamma * float(np.linalg.norm(rQ))
    rho = abs(1.0 - beta) ** n
    lin_b = gamma * n * beta * mu
    eng_b = gamma * math.sqrt(max(0.0, (1.0 - rho * rho) * n * (beta / max(1e-12, 2.0 - beta)) * mu * mu))
    astra_b = min(2.0 * gamma, lin_b, eng_b)

    P0 = np.outer(keys[0], keys[0])
    parity = 0
    budget = 0.0
    for k in keys:
        if beta <= 1.0:
            budget += beta
        else:
            parity ^= 1
            dist = float(np.linalg.norm(np.outer(k, k) - P0, ord=2))
            budget += (2.0 - beta) + beta * dist
    anchor_b = gamma * min(2.0, 2.0 * parity * mu + budget)
    T_val = n * (beta / max(1e-12, 2.0 - beta)) * mu * mu
    eq35 = 2.0 * float(Q[0, 0]) - 1.0
    return {
        "proxyErr": proxy_err,
        "noUpdateErr": noup_err,
        "astraBound": astra_b,
        "anchorBound": anchor_b,
        "Tval": T_val,
        "eq35Margin": eq35,
    }


def check_js_syntax(html_path: Path):
    html = html_path.read_text()
    js_blocks = re.findall(r"<script(?![^>]*type=)[^>]*>([\s\S]*?)</script>", html)
    assert js_blocks, f"No inline JS found in {html_path}"
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=True) as tf:
        tf.write("\n".join(js_blocks))
        tf.flush()
        proc = subprocess.run(["node", "--check", tf.name], capture_output=True, text=True)
        assert proc.returncode == 0, f"JS syntax error in {html_path.name}: {proc.stderr}"


def check_wcag_contrast(page, selectors, label):
    """Compute WCAG 2.1 contrast ratio for every matched element of specified selectors."""
    ratios = page.evaluate("""(sels) => {
      function parseRGB(str) {
        const m = str.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
        return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null;
      }
      function blend(fg, bg) {
        const a = fg[3];
        return [fg[0]*a + bg[0]*(1-a), fg[1]*a + bg[1]*(1-a), fg[2]*a + bg[2]*(1-a)];
      }
      function effectiveBg(el) {
        const stack = [];
        let cur = el;
        while (cur) {
          const c = parseRGB(getComputedStyle(cur).backgroundColor);
          if (c && c[3] > 0) stack.push(c);
          cur = cur.parentElement;
        }
        let rgb = [255, 255, 255];
        for (let i = stack.length - 1; i >= 0; i--) rgb = blend(stack[i], rgb);
        return rgb;
      }
      function lum(rgb) {
        const c = rgb.map(v => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4); });
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
      }
      const out = [];
      for (const s of sels) {
        const els = document.querySelectorAll(s);
        els.forEach((el, idx) => {
          if (!el.offsetParent) return;
          const cs = getComputedStyle(el);
          const bg = effectiveBg(el);
          const fg = blend(parseRGB(cs.color) || [0,0,0,1], bg);
          const L1 = Math.max(lum(fg), lum(bg)), L2 = Math.min(lum(fg), lum(bg));
          out.push({ sel: els.length > 1 ? `${s}[${idx}]` : s, ratio: +((L1 + 0.05) / (L2 + 0.05)).toFixed(2) });
        });
      }
      return out;
    }""", selectors)
    assert ratios, f"No visible elements matched {selectors} on {label}"
    for r in ratios:
        assert r["ratio"] >= 4.5, f"WCAG contrast FAIL ({label}) {r['sel']}: {r['ratio']} < 4.5"
    return ratios


def check_min_font(page, label):
    bad = page.evaluate("""() => {
      const bad = [];
      for (const el of document.querySelectorAll('*')) {
        if (!el.offsetParent) continue;
        const txt = Array.from(el.childNodes).filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' ');
        if (!txt) continue;
        const fs = parseFloat(getComputedStyle(el).fontSize);
        if (fs < 11.9) bad.push({ tag: el.tagName, id: el.id, cls: el.className, fs, txt: txt.slice(0, 30) });
      }
      return bad;
    }""")
    assert not bad, f"Sub-12px font violation on {label}: {bad[:5]}"


def read_canvas(page, selector: str) -> np.ndarray:
    """Exact RGBA bytes of a 640x400 canvas. Base64 rather than a JSON list of a million numbers: same bytes, far quicker."""
    b64 = page.evaluate("""(sel) => {
      const d = document.querySelector(sel).getContext('2d').getImageData(0, 0, 640, 400).data;
      let s = '';
      for (let i = 0; i < d.length; i += 32768) s += String.fromCharCode.apply(null, d.subarray(i, i + 32768));
      return btoa(s);
    }""", selector)
    return np.frombuffer(base64.b64decode(b64), dtype=np.uint8).astype(np.int16)


def main():
    # 1. Validate bundles + 9 hostile/crash mutation tests on validate_bundle.py
    rig_path = DEMOS / "witness_rig.html"
    rig_html = rig_path.read_text()
    bm = re.search(r'<script\s+id="witness-bundle-json"\s+type="application/json">\s*([\s\S]*?)\s*</script>', rig_html)
    assert bm, "Missing embedded witness-bundle-json"
    emb_bundle = json.loads(bm.group(1))
    assert not vb.validate_bundle(emb_bundle), f"Embedded bundle invalid: {vb.validate_bundle(emb_bundle)}"
    teff_bundle = json.loads((DATA / "teff_gate_witness_bundle.json").read_text())
    for bf in sorted(DATA.glob("*.json")):
        b = json.loads(bf.read_text())
        assert not vb.validate_bundle(b), f"Data bundle {bf.name} invalid: {vb.validate_bundle(b)}"

    # Hostile mutations (none may pass OR raise unhandled exceptions!)
    m1 = copy.deepcopy(emb_bundle); m1["pinned_witnesses"][0]["metrics"]["exact"] = 99.0; m1["pinned_witnesses"][0]["metrics"]["bound"] = 1.0
    assert vb.validate_bundle(m1), "Failed to reject exact=99 > bound=1"
    m2 = copy.deepcopy(emb_bundle); del m2["pinned_witnesses"][0]["metrics"]["bound"]; m2["pinned_witnesses"][0]["metrics"]["exact"] = 99.0
    assert vb.validate_bundle(m2), "Failed to reject exact=99 with bound deleted"
    m3 = copy.deepcopy(teff_bundle); m3["pinned_witnesses"][0]["metrics"]["lower"] = 0.9; m3["pinned_witnesses"][0]["metrics"]["c"] = 0.1
    assert vb.validate_bundle(m3), "Failed to reject teff lower=0.9 > c=0.1"
    m4 = copy.deepcopy(emb_bundle); m4["integrity_seal"]["tolerance"] = 1e9
    assert vb.validate_bundle(m4), "Failed to reject tolerance=1e9"
    m5 = copy.deepcopy(emb_bundle); m5["pinned_witnesses"][0]["coords"]["beta"] = "not-a-number"
    assert vb.validate_bundle(m5), "Failed to reject string-typed coordinate"
    m6 = copy.deepcopy(emb_bundle); m6["pinned_witnesses"][0]["kind"] = ["extremal"]
    assert vb.validate_bundle(m6), "Failed to reject list-typed kind without crashing"
    m7 = copy.deepcopy(emb_bundle); m7["theorem"]["topology"] = ["scalar_manifold_2d"]
    assert vb.validate_bundle(m7), "Failed to reject list-typed topology without crashing"
    m8 = copy.deepcopy(emb_bundle); m8["empirical_points"] = None
    assert vb.validate_bundle(m8), "Failed to reject empirical_points=None without crashing"
    m9 = copy.deepcopy(emb_bundle); m9["integrity_seal"]["tolerance"] = 10 ** 500
    assert vb.validate_bundle(m9), "Failed to reject huge integer tolerance without OverflowError"
    m10 = copy.deepcopy(teff_bundle); m10["surface_grid"]["lower_bound"][0][0] = 99.0
    assert vb.validate_bundle(m10), "Failed to reject surface_grid lower_bound > exact!"

    # A surface can respect its own bounds and still be the wrong surface. Recompute both sample grids from
    # their theorems, and check that the stale-momentum grid and its pinned witnesses describe one system.
    stale_bundle = json.loads((ROOT / "data" / "stale_momentum_witness_bundle.json").read_text())
    sg, worst = stale_bundle["surface_grid"], 0.0
    def one_step_late(a, b):
        return float(np.max(np.abs(np.roots([1.0, -(1.0 + b), a + b]))))
    for pin in stale_bundle["pinned_witnesses"]:
        assert abs(one_step_late(**{"a": pin["coords"]["alpha"], "b": pin["coords"]["beta"]}) - pin["metrics"]["exact"]) < 1e-7, f"stale pin {pin['id']} off model"
    for j, b_ in enumerate(sg["y_vals"]):
        for i, a_ in enumerate(sg["x_vals"]):
            worst = max(worst, abs(one_step_late(a_, b_) - sg["exact"][j][i]), abs(one_step_late(a_, 0.0) - sg["baseline"][j][i]))
    assert worst < 2e-6, f"stale_momentum surface_grid is not the one-step-late system (max error {worst:.3g})"
    sg = teff_bundle["surface_grid"]
    for j, e_ in enumerate(sg["y_vals"]):
        for i, t_ in enumerate(sg["x_vals"]):
            c_ = (1.0 - e_ * e_) * (1.0 - t_) / (1.0 + t_)
            assert abs(c_ - sg["exact"][j][i]) < 2e-6 and abs(c_ - e_ * e_ - sg["lower_bound"][j][i]) < 2e-6, "teff surface_grid off model"
    viewer_src = (DEMOS / "bundle_viewer.html").read_text()
    for sid, want in (("sample-stale-momentum", stale_bundle), ("sample-teff-gate", teff_bundle)):
        got = json.loads(re.search(rf'<script id="{sid}" type="application/json">(.*?)</script>', viewer_src, re.S).group(1))
        assert got == want, f"{sid} embedded in bundle_viewer.html differs from data/"

    # CLI crash checks (empty file, bad JSON, deep nesting, empirical_points=null must exit 1 with zero Traceback)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as empty_f, \
         tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as bad_f, \
         tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as deep_f, \
         tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as null_f:
        bad_f.write("{broken json")
        bad_f.flush()
        deep_f.write("[" * 3000 + "]" * 3000)
        deep_f.flush()
        json.dump(m8, null_f)
        null_f.flush()
        for tf_path in (empty_f.name, bad_f.name, deep_f.name, null_f.name):
            pr = subprocess.run([sys.executable, str(SKILLS_SCRIPTS / "validate_bundle.py"), tf_path], capture_output=True, text=True)
            assert pr.returncode == 1 and "Traceback" not in pr.stderr, f"CLI crash on {tf_path}: rc={pr.returncode} stderr={pr.stderr}"
    print("1. witness_bundle/v1 validation + 13 hostile/crash mutation checks PASS")

    # 2. Anti-mutation data-to-copy checks computed directly from scripts & bundle JSON
    wm = mw.measure_all()
    w_html = (DEMOS / "walker_compare.html").read_text()
    idx_html = (DEMOS / "index.html").read_text()
    readme = (ROOT / "README.md").read_text()

    reg = emb_bundle["regime_summaries"]
    n8_1l = round(0.5 * (reg["abc_late_short_n8"]["single_layer_proxy_win_pct"] + reg["abc_early_long_n8"]["single_layer_proxy_win_pct"]), 1)
    n264_loss = round(100.0 - reg["abc_early_long_n264"]["multilayer_proxy_win_pct"], 1)
    g4 = emb_bundle["r0_gate_backtest"]["4"]
    chasm = [w for w in emb_bundle["pinned_witnesses"] if w["id"] == "chasm_n2"][0]["metrics"]
    tighten_ratio = round(chasm["bound"] / chasm["anchor_bound"], 1)  # 6.7

    for tok in [
        f"{round(wm['arm_a']['peak_jerk_7joint_mps3'])} m/s³",
        f"{round(wm['arm_b']['peak_jerk_7joint_mps3'])} m/s³",
        f"{round(wm['arm_c']['peak_jerk_7joint_mps3'])} m/s³",
        f"{round(wm['arm_d']['peak_jerk_7joint_mps3'])} m/s³",
        f"{wm['jerk_ratio_b_over_c']}×",
        f"{wm['jerk_ratio_b_over_d']}×",
        f"{wm['arm_a']['toe_slip_cmps']:.2f} cm/s",
        f"{wm['arm_b']['toe_slip_cmps']:.2f} cm/s",
        f"{wm['arm_c']['toe_slip_cmps']:.2f} cm/s",
        f"{wm['arm_d']['toe_slip_cmps']:.2f} cm/s",
        f"{wm['arm_a']['zmp_out_max_cm']:.1f} cm",
        f"{wm['arm_b']['zmp_out_max_cm']:.1f} cm",
        f"{wm['arm_c']['zmp_out_max_cm']:.1f} cm",
        f"{wm['arm_d']['zmp_out_max_cm']:.2f} cm",
        f"{wm['arm_a']['skyhook_max_mps2']:.2f} m/s²",
        f"{wm['arm_b']['skyhook_max_mps2']:.2f} m/s²",
        f"{wm['arm_c']['skyhook_max_mps2']:.2f} m/s²",
        f"{wm['arm_d']['skyhook_max_mps2']:.2f} m/s²",
        f"{wm['arm_d']['sag_force_corr']:+.3f}",
        f"{round(wm['arm_d']['r_com_pct'])}%",
        f"{wm['arm_a']['stride_m']:.2f} m",
        f"{wm['arm_c']['stride_m']:.2f} m",
        "48 frames",
    ]:
        assert tok in w_html, f"Anti-mutation FAIL: '{tok}' missing from walker_compare.html"
        assert tok in readme, f"Anti-mutation FAIL: '{tok}' missing from README.md"

    # Anti-mutation on index.html walker copy (every displayed Arm A-D claim!)
    for tok in [
        f"{wm['arm_a']['stride_m']:.2f} m",
        f"{wm['arm_a']['toe_slip_cmps']:.2f} cm/s",
        f"{round(wm['arm_b']['peak_jerk_7joint_mps3'])} m/s³",
        f"{round(wm['arm_c']['peak_jerk_7joint_mps3'])} m/s³",
        f"{wm['jerk_ratio_b_over_c']}× at 48 frames",
        f"{wm['arm_c']['zmp_out_max_cm']:.1f} cm",
        f"{wm['arm_c']['skyhook_max_mps2']:.2f} m/s²",
        f"{wm['arm_d']['zmp_out_max_cm']:.2f} cm",
        f"{wm['arm_d']['skyhook_max_mps2']:.2f} m/s²",
        f"{round(wm['arm_d']['r_com_pct'])}%",
        f"{round(wm['arm_d']['peak_jerk_7joint_mps3'])} m/s³",
        f"{wm['jerk_ratio_b_over_d']}×",
    ]:
        assert tok in idx_html, f"Anti-mutation FAIL: '{tok}' missing from index.html"

    # Verify zero wrong '48 fps' label anywhere in user-facing pages/README/hook generator
    for name, txt in [
        ("walker_compare.html", w_html),
        ("index.html", idx_html),
        ("README.md", readme),
        ("generate_walker_hooks.py", (ROOT / "verify" / "generate_walker_hooks.py").read_text()),
    ]:
        assert "48 fps" not in txt, f"Inaccurate '48 fps' found in {name} (48 frames over 2s is 24 fps!)"

    # Verify portable install_skills.sh works in empty HOME AND replaces pre-existing real directories
    for script_rel in ("verify/measure_qwen35_deltanet.py", "verify/multilayer_drift_pilot/backtest_multilayer_qwen35.py", "verify/arm_d_pilot/arm_d_prompt.md"):
        stxt = (ROOT / script_rel).read_text()
        assert "/Users/" not in stxt and "/home/" not in stxt, f"Hardcoded user path found in {script_rel}"
    with tempfile.TemporaryDirectory() as td:
        # Pre-populate a real directory in ~/.claude/skills/astra-math-compiler to verify replacement
        pre_dir = Path(td) / ".claude" / "skills" / "astra-math-compiler"
        pre_dir.mkdir(parents=True)
        (pre_dir / "STALE.txt").write_text("stale")
        inst = subprocess.run([str(ROOT / "scripts" / "install_skills.sh")], env={"HOME": td, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
        assert inst.returncode == 0, f"install_skills.sh failed in clean HOME: {inst.stderr}"
        assert pre_dir.is_symlink() and not (pre_dir / "STALE.txt").exists(), "install_skills.sh failed to replace pre-existing real directory!"
        for sk in ("check-this-code", "astra-math-compiler", "think-deeper-reframe", "visual-witness-rig", "visual-math-rl-ratchet"):
            assert (Path(td) / ".agents" / "skills" / sk / "SKILL.md").exists()
            assert (Path(td) / ".claude" / "skills" / sk / "SKILL.md").exists()

    for tok in [f"{tighten_ratio}×", f"{g4['decided_without_replay_pct']}%", "32×", "1 in 7", f"{int(round(n8_1l))}%", f"{int(round(n264_loss))}%"]:
        assert tok in idx_html, f"Anti-mutation FAIL: '{tok}' missing from index.html"
    for tok in [f"{tighten_ratio}×", f"{g4['decided_without_replay_pct']}%", "32×", "1 in 7", f"{n8_1l}%", f"{n264_loss}%"]:
        assert tok in readme, f"Anti-mutation FAIL: '{tok}' missing from README.md"
    late = reg["abc_early_long_n264"]
    for tok in [f"loses **{100 - late['single_layer_proxy_win_pct']:.1f}%**", f"loses **{n264_loss}%**", f"**{late['median_proxy_err'] / late['median_noup_err']:.1f}×**", f"**{late['in_T_eff_third_pct']}%**, with `{late['T_eff_third_proxy_losses']}`"]:
        assert tok in readme, f"Anti-mutation FAIL: '{tok}' missing from README.md"
    for pic in set(re.findall(r'(?:src|srcset)="([^"]+)"|!\[[^\]]*\]\(([^)]+)\)', readme)):
        assert (ROOT / (pic[0] or pic[1])).exists(), f"README picture missing: {pic}"
    for tok in [f"{tighten_ratio}×", "32×", "1 in 7"]:
        assert tok in rig_html, f"Anti-mutation FAIL: '{tok}' missing from witness_rig.html"
    assert "const val = (2 - beta) / (3 * n * beta);" in rig_html, "Safe-zone curve formula altered in witness_rig.html!"
    assert "Worst Case (0.04)" not in rig_html
    assert "3.17 cm/s" not in w_html and "3.17 cm/s" not in idx_html and "3.17 cm/s" not in readme, "Stale fixed-2.5cm slip number leaked!"
    print(f"2. Anti-mutation data-to-copy checks PASS (6.7x={tighten_ratio}x, n8={n8_1l}%, n264_loss={n264_loss}%, r0=4 {g4['decided_without_replay_pct']}%)")

    # Reconcile Arm D whole-body COM speed CV against visual-math-rl-ratchet [0.03, 0.25] gate!
    assert 0.03 <= wm["arm_d"]["com_speed_cv"] <= 0.25, f"Arm D com_speed_cv out of [0.03, 0.25]: {wm['arm_d']['com_speed_cv']}"

    # Verify zero model lock-in ('gpt-6.3-astra') in public UI HTML + root redirect + copy-paste prompts exist!
    assert "demos/index.html" in (ROOT / "index.html").read_text(), "Root index.html missing redirect to demos/index.html"
    for pfile in ("README.md", "00_check_this_code.md", "01_formal_proof_compiler.md", "02_visual_witness_rig.md", "03_visual_physics_ratchet.md", "04_think_deeper_reframe.md"):
        pp = ROOT / "prompts" / pfile
        assert pp.exists() and not pp.read_text().startswith("---\n"), f"Missing or frontmatter-polluted prompt: {pfile}"
    assert (ROOT / "LICENSE").exists() and (ROOT / "requirements.txt").exists() and (ROOT / "scripts" / "install_skills.ps1").exists()

    # Verify zero external CDNs + JS syntax check across ALL 6 demo HTML pages
    for name in ["witness_rig.html", "walker_compare.html", "index.html", "bundle_viewer.html", "stale_momentum_rig.html", "robot_grasp.html"]:
        p = DEMOS / name
        txt = p.read_text()
        assert "http://" not in txt and "https://" not in txt, f"External URL found in {name}!"
        assert "gpt-6.3-astra" not in txt, f"Model lock-in string 'gpt-6.3-astra' found in {name}!"
        check_js_syntax(p)
    for p in sorted((DEMOS / "system").glob("*.*s")):  # shared .css and .js
        # the masthead's link to the source repo is the only address allowed: a place to go, not something loaded
        urls = set(re.findall(r"https?://[\w.-]*", p.read_text())) - {"https://github.com"}
        assert not urls, f"External URL found in system/{p.name}: {urls}"
        if p.suffix == ".js":
            subprocess.run(["node", "--check", str(p)], check=True, capture_output=True, text=True)
    grasp = subprocess.run([sys.executable, str(ROOT / "verify" / "ood_robot_grasp" / "verify_grasp.py"), str(DEMOS / "robot_grasp.html")], capture_output=True, text=True)
    assert grasp.returncode == 0 and "[PASS]" in grasp.stdout, f"Robot grasp physics FAIL:\n{grasp.stdout}{grasp.stderr}"
    print("3. Zero external CDNs + zero model lock-in + node --check PASS across all 6 demo pages")

    # 4. 65-case exact math parity + full Chrome interactive/visual/contrast/mobile/pixel-parity audit
    rng = np.random.default_rng(20261222)
    cases = [
        (1.9802, 1.0, 1, 0, 1.0), (1.85, 1.0, 2, 0, 1.0), (1.85, 0.85, 2, 25, 1.0),
        (0.35, 0.22, 1, 0, 0.85), (0.35, 0.22, 6, 55, 0.85), (1.0, 1.0, 1, 0, 1.0),
        (0.5, 1.0, 1, 0, 1.0), (1.35, 0.65, 4, 42, 0.90), (1.92, 0.72, 3, 18, 0.95),
        (0.45, 0.35, 8, 60, 0.92),
    ]
    for _ in range(55):
        cases.append((
            float(rng.uniform(0.02, 1.99)), float(rng.uniform(0.0, 1.0)),
            int(rng.integers(1, 13)), float(rng.uniform(0.0, 90.0)), float(rng.uniform(0.15, 1.0)),
        ))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)

        # --- AUDIT A: demos/witness_rig.html ---
        rig_errs = []
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda e: rig_errs.append(f"PAGEERROR: {e}"))
        page.on("console", lambda m: rig_errs.append(f"CONSOLE_ERR: {m.text}") if m.type == "error" else None)
        page.goto("file://" + str(rig_path.resolve()), wait_until="load")
        page.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
        page.wait_for_timeout(180)

        js_res = page.evaluate("(cases) => cases.map(([b,m,n,p,g]) => window.__rigEval(b,m,n,p,g))", cases)
        # Live numerical check on safeBasinMu(beta, n) across 12 (beta, n) points
        safe_pts = [(0.1, 8), (0.3, 8), (0.8, 8), (1.5, 8), (0.3, 24), (0.5, 56), (0.3, 264), (1.85, 2), (0.01, 1), (1.99, 1), (0.5, 1), (0.99, 264)]
        js_safe = page.evaluate("(pts) => pts.map(([b,n]) => window.__rigSafeMu(b,n))", safe_pts)
        for (b, n), got_mu in zip(safe_pts, js_safe):
            exp_mu = min(1.0, math.sqrt(max(0.0, (2.0 - b) / (3.0 * n * b))))
            assert abs(got_mu - exp_mu) < 1e-12, f"safeBasinMu mismatch at ({b},{n}): got {got_mu}, exp {exp_mu}"
        max_err = 0.0
        for idx, (args, got) in enumerate(zip(cases, js_res)):
            exp = py_eval(*args)
            for k in exp:
                e = abs(float(got[k]) - exp[k])
                max_err = max(max_err, e)
                assert e < 1e-12, f"Parity mismatch case {idx} {args} {k}: err={e}"
        print(f"4. Math parity PASS across {len(cases)} cases: max_err={max_err:.3e}")

        # Step 1 checks
        seal_text = page.locator("#seal-text").inner_text()
        assert "1,201 checked live + 1,728 recorded" in seal_text and "0 viol" in seal_text
        assert page.locator("#map-dots-label").inner_text().startswith("Qwen3.5 (n=8, 24")
        check_min_font(page, "witness_rig light")
        c_light = check_wcag_contrast(page, ["#verdict-pill", "#cegar-status", "#btn-copy", ".tour-btn.active", ".tour-btn.active .tour-num", ".tour-next-btn", ".slider-val"], "witness_rig light")
        page.screenshot(path=str(SHOTS / "rig_step1.png"), full_page=True)

        # Step 2 consistency check (auto-selects median head L2_H2: 1.71x worse, NO >100x contradiction!)
        page.click('[data-tour="2"]')
        page.wait_for_timeout(420)
        assert "1.71×" in page.locator("#stat-ratio").inner_text(), f"Step 2 ratio mismatch: {page.locator('#stat-ratio').inner_text()}"
        assert page.locator("#map-inline-readout").is_visible(), "Inline map readout not visible on Step 2"
        page.screenshot(path=str(SHOTS / "rig_step2.png"), full_page=True)

        # P0 CHECK ACROSS ALL 72 REAL HEADS: measured err MUST NEVER exceed displayed Proven Ceiling!
        n_to_idx = {8: 3, 24: 5, 56: 6, 264: 7}
        checked_heads = 0
        for n_val, sl_idx in n_to_idx.items():
            page.evaluate(f"() => {{ const s = document.getElementById('sl-n-idx'); s.value = '{sl_idx}'; s.dispatchEvent(new Event('input')); }}")
            ids = [ep["id"] for ep in emb_bundle["empirical_points"] if ep["coords"]["n"] == n_val]
            for hid in ids:
                page.select_option("#head-picker", hid)
                meas = float(page.locator("#stat-proxy").inner_text())
                ceil = float(page.locator("#stat-best").inner_text())
                lbl = page.locator("#lbl-stat-best").inner_text()
                assert "Proven Ceiling for This Head" in lbl, f"Wrong ceiling label on {hid}: {lbl}"
                assert meas <= ceil + 1e-4, f"P0 FAIL on {hid}: measured {meas} > displayed ceiling {ceil}!"
                checked_heads += 1
        assert checked_heads == 72, f"Expected 72 heads checked, got {checked_heads}"

        # L9_H7 specific check: 1.05x worse (not 1.0x), inline readout + T_eff > 1/3 note + light-mode warning contrast!
        page.select_option("#head-picker", "L9_H7_abc_early_long_n264")
        assert "1.05× worse" in page.locator("#takeaway-text").inner_text(), f"L9_H7 wording: {page.locator('#takeaway-text').inner_text()}"
        assert "0.594" in page.locator("#mh-body").inner_text(), "L9_H7 missing T_eff=0.594 explanation"
        check_wcag_contrast(page, ["#map-inline-readout span[style*='warn']", "#mh-body span[style*='warn']"], "witness_rig L9_H7 warn")
        assert "Stable (0% flips)" in page.locator("#cegar-status").inner_text() or "flips" in page.locator("#cegar-status").inner_text()
        assert "Safe (0% flips)" not in page.locator("#cegar-status").inner_text(), "Losing head should not show green 'Safe (0% flips)'"

        # 5px drag threshold test on losing head L9_H13 dot (clear head first, then click+2px jitter MUST select & KEEP L9_H13!)
        page.click("#btn-clear-head")
        page.locator("#canvas-map").scroll_into_view_if_needed()
        page.wait_for_timeout(80)
        l9 = [ep for ep in emb_bundle["empirical_points"] if ep["id"] == "L9_H13_abc_early_long_n264"][0]
        box = page.locator("#canvas-map").bounding_box()
        pw_map = box["width"] - 42 - 14
        ph_map = box["height"] - 16 - 46
        dot_x = box["x"] + 42 + (l9["coords"]["beta"] / 2.0) * pw_map
        dot_y = box["y"] + 16 + (1.0 - l9["coords"]["mu"]) * ph_map
        page.mouse.move(dot_x, dot_y)
        page.mouse.down()
        page.mouse.move(dot_x + 2, dot_y + 1)
        page.mouse.up()
        page.wait_for_timeout(80)
        assert "SKIP" in page.locator("#verdict-pill").inner_text().upper() and "0.798" in page.locator("#stat-proxy").inner_text(), \
            f"5px drag threshold FAIL: 2px jitter dropped L9_H13! pill={page.locator('#verdict-pill').inner_text()} proxy={page.locator('#stat-proxy').inner_text()}"

        # Slider speed benchmark at n=264 (< 30ms per step!)
        sl_ms = page.evaluate("""() => {
          const el = document.getElementById('sl-beta');
          const ts = [];
          for (let i = 0; i < 6; i++) {
            el.value = (0.20 + i * 0.05).toFixed(3);
            const t0 = performance.now();
            el.dispatchEvent(new Event('input'));
            ts.push(performance.now() - t0);
          }
          ts.sort((a,b) => a-b);
          return ts[Math.floor(ts.length/2)];
        }""")
        assert sl_ms < 30.0, f"n=264 slider too slow: {sl_ms:.1f}ms >= 30ms"

        # Preset highlight clears when moving slider
        page.evaluate("() => document.getElementById('drawer-math').open = true")
        page.click('[data-preset="chasm"]')
        assert page.locator(".preset-btn.active").count() == 1
        page.evaluate("() => { const el = document.getElementById('sl-beta'); el.value = '1.20'; el.dispatchEvent(new Event('input')); }")
        assert page.locator(".preset-btn.active").count() == 0, "Stale preset highlight after slider move"
        assert page.locator(".tour-btn.active").count() == 0 and "Exploring freely" in page.locator("#tour-callout-text").inner_text()

        # Hostile bundle uploads (teff lower>c, exact>bound, tol=1e9) rejected with alert right next to Choose JSON button!
        for bad_label, bad_obj in [
            ("teff_lower_gt_c", m3),
            ("exact_gt_bound", m1),
            ("tol_1e9", m4),
        ]:
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as bf:
                json.dump(bad_obj, bf)
                bf.flush()
                page.set_input_files("#bundle-file", bf.name)
                page.wait_for_timeout(100)
                assert page.locator("#bundle-alert").is_visible(), f"Alert hidden for {bad_label}"
                # Alert must sit close to #bundle-file (within 150px vertically, NOT 1100px away!)
                btn_y = page.locator("#bundle-file").locator("..").bounding_box()["y"]
                al_y = page.locator("#bundle-alert").bounding_box()["y"]
                assert abs(al_y - btn_y) < 150, f"Alert too far from button: dy={abs(al_y - btn_y)}"
                assert "NaN" not in page.locator("#stat-proxy").inner_text()

        # Minimal valid DeltaNet bundle with NO Qwen data clears ALL stale Qwen percentages across tour, prompt, and drawer!
        min_bundle = {
            "schema_version": "witness_bundle/v1",
            "theorem": emb_bundle["theorem"],
            "integrity_seal": {"verified": True, "tolerance": 1e-9, "checks_passed": 100, "bound_violations": 0},
            "axes": emb_bundle["axes"],
            "pinned_witnesses": emb_bundle["pinned_witnesses"],
            "phase_boundaries": emb_bundle["phase_boundaries"],
            "cegar_off_slice": emb_bundle["cegar_off_slice"],
            "thin_air_gap": "Minimal synthetic bundle with zero Qwen measurements.",
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as mf:
            json.dump(min_bundle, mf)
            mf.flush()
            page.set_input_files("#bundle-file", mf.name)
            page.wait_for_timeout(120)
            page.evaluate("() => document.getElementById('drawer-qwen').open = true")
            for step_i in (1, 2):
                page.click(f'[data-tour="{step_i}"]')
                page.wait_for_timeout(120)
                for stale in ("92.0%", "91.0%", "71.7%", "96.2%", "14.6%", "86.1%", "L2 H2"):
                    assert stale not in page.locator("#tour-callout-text").inner_text(), f"Stale Qwen '{stale}' in tour step {step_i}!"
                    assert stale not in page.locator("#fb-text").input_value(), f"Stale Qwen '{stale}' in prompt step {step_i}!"
                    assert stale not in page.locator("#drawer-qwen").inner_text(), f"Stale Qwen '{stale}' in drawer step {step_i}!"

        # Empirical point WITHOUT meta must load cleanly without freezing sliders or throwing!
        nometa_bundle = copy.deepcopy(min_bundle)
        nometa_bundle["empirical_points"] = [{
            "id": "custom_pt_1",
            "coords": {"beta": 0.4, "mu": 0.3, "n": 8},
            "metrics": {"exact": 0.25, "bound": 0.45, "baseline": 0.60},
        }]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as nf:
            json.dump(nometa_bundle, nf)
            nf.flush()
            page.set_input_files("#bundle-file", nf.name)
            page.wait_for_timeout(120)
            assert not page.locator("#bundle-alert").is_visible(), f"nometa bundle rejected: {page.locator('#bundle-alert').inner_text()}"
            page.evaluate("() => { const el = document.getElementById('sl-beta'); el.value = '1.20'; el.dispatchEvent(new Event('input')); }")
            assert float(page.locator("#stat-proxy").inner_text()) != 0.2976, "Error card froze after nometa bundle upload!"

        # Uploading a VALID non-DeltaNet bundle (teff_gate_witness_bundle.json) seamlessly hands off to bundle_viewer.html!
        page.set_input_files("#bundle-file", str((DATA / "teff_gate_witness_bundle.json").resolve()))
        page.wait_for_url("**/bundle_viewer.html?from=upload", timeout=5000)
        page.wait_for_timeout(140)
        assert "Energy-weighted excision" in page.locator("#hdr-title").inner_text(), f"Handoff failed: {page.locator('#hdr-title').inner_text()}"
        assert "32,734 checks" in page.locator("#seal-text").inner_text()

        # Navigate back to witness_rig.html for Step 3, Dark contrast, and Mobile checks
        page.goto("file://" + str(rig_path.resolve()), wait_until="load")
        page.click('[data-tour="3"]')
        page.wait_for_timeout(420)
        assert "no Qwen3.5 dots" in page.locator("#map-dots-label").inner_text()
        assert "1.000" in page.locator("#pin-peak-val").text_content()
        page.screenshot(path=str(SHOTS / "rig_step3.png"), full_page=True)

        # Dark mode contrast check (explicitly checking .slider-val and .tour-next-btn!)
        page.click('[data-tour="1"]')
        page.wait_for_timeout(420)
        page.evaluate("() => { document.documentElement.setAttribute('data-theme', 'dark'); document.getElementById('drawer-math').open = true; document.getElementById('drawer-qwen').open = true; }")
        page.wait_for_timeout(180)
        c_dark = check_wcag_contrast(page, ["#verdict-pill", "#cegar-status", "#btn-copy", ".tour-btn.active", ".tour-btn.active .tour-num", ".tour-next-btn", ".slider-val"], "witness_rig dark")
        page.screenshot(path=str(SHOTS / "rig_dark_expanded.png"), full_page=True)

        # Mobile 390x844 overflow check
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(180)
        ovf = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert ovf <= 1, f"Mobile 390px overflow={ovf}px on witness_rig.html!"
        page.screenshot(path=str(SHOTS / "rig_mobile_390.png"), full_page=True)
        assert not rig_errs, f"witness_rig.html errors: {rig_errs}"
        page.close()
        print(f"5. demos/witness_rig.html PASS (0 errors, 72/72 head bounds OK, 2px drag OK, n=264 slider={sl_ms:.1f}ms, dark contrast={c_dark}, mobile={ovf}px)")

        # --- AUDIT B: demos/walker_compare.html + EXACT ARM B PIXEL PARITY ---
        walk_errs = []
        wpage = browser.new_page(viewport={"width": 1440, "height": 980})
        wpage.on("pageerror", lambda e: walk_errs.append(f"PAGEERROR: {e}"))
        wpage.on("console", lambda m: walk_errs.append(f"CONSOLE_ERR: {m.text}") if m.type == "error" else None)
        wpage.goto("file://" + str((DEMOS / "walker_compare.html").resolve()), wait_until="load")
        wpage.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
        wpage.wait_for_timeout(180)

        check_min_font(wpage, "walker_compare light")
        check_wcag_contrast(wpage, [".badge-bad", ".badge-warn", ".badge-ok", "#btn-play"], "walker_compare light")

        # Verify per-card walker DOM metrics match measure_walkers.py (catches single-card tampering!)
        card_checks = [
            (0, wm["arm_a"], False),
            (1, wm["arm_b"], False),
            (2, wm["arm_c"], False),
            (3, wm["arm_d"], True),
        ]
        for idx, arm_m, is_d in card_checks:
            ctext = wpage.locator("article.arm-card").nth(idx).inner_text()
            assert f"{round(arm_m['peak_jerk_7joint_mps3'])} m/s³" in ctext, f"Card {idx} jerk mismatch"
            assert f"{round(arm_m['r_com_pct'])}%" in ctext, f"Card {idx} COM mismatch"
            zfmt = f"{arm_m['zmp_out_max_cm']:.2f} cm" if is_d else f"{arm_m['zmp_out_max_cm']:.1f} cm"
            assert zfmt in ctext, f"Card {idx} ZMP mismatch: expected {zfmt}"
            assert f"{arm_m['skyhook_max_mps2']:.2f} m/s²" in ctext, f"Card {idx} sky-hook mismatch"
            assert f"{arm_m['toe_slip_cmps']:.2f} cm/s" in ctext, f"Card {idx} slip mismatch"
            if is_d:
                assert f"{arm_m['sag_force_corr']:+.3f}" in ctext, "Card 3 missing +0.993 force corr"

        # Verify ALL FOUR walker canvases (cv-a, cv-b, cv-c, cv-d) render non-empty robot bodies!
        wpage.evaluate("() => { window.__walkerDebug.setCam('heldout_side'); window.__walkerDebug.setTime(0.34); }")
        for cv_id in ("cv-a", "cv-b", "cv-c", "cv-d"):
            arr = read_canvas(wpage, f"#{cv_id}")
            rgb = arr.reshape(400, 640, 4)[:, :, :3]
            body_px = int(np.sum((rgb[:, :, 0] > 110) & (rgb[:, :, 1] > 115)))
            assert body_px > 1200, f"{cv_id} body missing/invisible: body_px={body_px}"

        # Exact Arm B AND Arm D pixel parity vs standalone demos/walkers/*.html across 6 (t, camera) pairs!
        cam_angles = {
            "primary_3q": (35, 18, 4.2),
            "heldout_side": (90, 8, 4.2),
            "heldout_rear_high": (215, 38, 4.6),
        }
        max_px_diff = 0
        for cv_id, ref_name in [("cv-b", "arm_b_r2.html"), ("cv-d", "arm_d_newtonian.html")]:
            ref_page = browser.new_page(viewport={"width": 640, "height": 400})
            ref_page.goto("file://" + str((DEMOS / "walkers" / ref_name).resolve()), wait_until="load")
            for t_val in (0.34, 1.10):
                for cname, (az, el, dist) in cam_angles.items():
                    wpage.evaluate(f"() => {{ window.__walkerDebug.setCam('{cname}'); window.__walkerDebug.setTime({t_val}); }}")
                    ref_page.evaluate(f"() => {{ window.setCamera({az}, {el}, {dist}); window.renderAt({t_val}); }}")
                    a1 = read_canvas(wpage, f"#{cv_id}")
                    a2 = read_canvas(ref_page, "canvas")
                    diff = int(np.max(np.abs(a1 - a2)))
                    max_px_diff = max(max_px_diff, diff)
                    assert diff == 0, f"{cv_id} pixel parity FAIL at t={t_val}, cam={cname}: max_diff={diff}"
                    rgb = a1.reshape(400, 640, 4)[:, :, :3]
                    body_px = int(np.sum((rgb[:, :, 0] > 110) & (rgb[:, :, 1] > 115)))
                    assert body_px > 1200, f"{cv_id} body missing/invisible at t={t_val}, cam={cname}: body_px={body_px}"
            ref_page.close()

        # Verify live JS Newtonian ZMP/sky-hook stats match Python measure_walkers.py!
        js_newt = wpage.evaluate("() => window.__walkerDebug.getNewtonianStats()")
        for k, py_k in [("a", "arm_a"), ("b", "arm_b"), ("c", "arm_c"), ("d", "arm_d")]:
            assert abs(js_newt[k]["maxZmpCm"] - wm[py_k]["zmp_out_max_cm"]) < 0.05, f"ZMP JS/Py mismatch on {k}: {js_newt[k]} vs {wm[py_k]}"
            assert abs(js_newt[k]["maxSky"] - wm[py_k]["skyhook_max_mps2"]) < 0.05, f"Sky-hook JS/Py mismatch on {k}: {js_newt[k]} vs {wm[py_k]}"

        # Verify chart mode toggle (Newtonian <-> Kinematic)
        wpage.click('[data-chart="kinematic"]')
        assert wpage.evaluate("() => window.__walkerDebug.getState().chartMode") == "kinematic"
        wpage.click('[data-chart="newton"]')
        assert wpage.evaluate("() => window.__walkerDebug.getState().chartMode") == "newton"

        # Steady-state benchmark across all 4 arms
        bench = wpage.evaluate("""() => {
          for (let i = 0; i < 10; i++) window.__walkerDebug.benchmarkFrame();
          const runs = [];
          for (let i = 0; i < 10; i++) runs.push(window.__walkerDebug.benchmarkFrame());
          const med = arr => { const s = arr.slice().sort((a,b)=>a-b); return s[Math.floor(s.length/2)]; };
          return {
            totalMs: med(runs.map(r => r.totalMs)),
            perArm: { a: med(runs.map(r => r.perArm.a)), b: med(runs.map(r => r.perArm.b)), c: med(runs.map(r => r.perArm.c)), d: med(runs.map(r => r.perArm.d)) }
          };
        }""")
        assert bench["perArm"]["b"] < 7.0 and bench["totalMs"] < 22.0, f"4-arm walker render too slow: {bench}"

        # Scrub to end holds 2.00s / 2.00s
        wpage.evaluate("() => { const s = document.getElementById('sl-time'); s.value='2.00'; s.dispatchEvent(new Event('input')); }")
        assert wpage.locator("#val-time").inner_text() == "2.00s / 2.00s"

        # Verify zero toolbar overlap between #val-time and .cam-bar at 1440px and 1280px
        for vw in (1440, 1280):
            wpage.set_viewport_size({"width": vw, "height": 980})
            wpage.wait_for_timeout(60)
            vt = wpage.locator("#val-time").bounding_box()
            cb = wpage.locator(".cam-bar").first.bounding_box()
            same_row = abs(vt["y"] - cb["y"]) < 24
            if same_row:
                assert vt["x"] + vt["width"] <= cb["x"] - 4, f"Toolbar overlap at {vw}px: val-time={vt}, cam-bar={cb}"
        wpage.set_viewport_size({"width": 1440, "height": 980})
        wpage.wait_for_timeout(60)

        wpage.evaluate("() => { window.__walkerDebug.setCam('heldout_side'); window.__walkerDebug.setTime(0.34); }")
        wpage.wait_for_timeout(120)
        wpage.screenshot(path=str(SHOTS / "walker_compare_side.png"), full_page=True)

        wpage.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
        wpage.click('[data-cam="heldout_rear_high"]')
        wpage.wait_for_timeout(140)
        check_wcag_contrast(wpage, [".badge-bad", ".badge-warn", ".badge-ok", ".cam-btn[aria-pressed='true']"], "walker_compare dark")
        wpage.screenshot(path=str(SHOTS / "walker_compare_dark_rear.png"), full_page=True)

        wpage.set_viewport_size({"width": 390, "height": 844})
        wpage.wait_for_timeout(140)
        wovf = wpage.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert wovf <= 1, f"Mobile 390px overflow={wovf}px on walker_compare.html!"
        # Phone readout bar must sit BELOW canvas (0% foot overlap!)
        cv_box = wpage.locator("#cv-a").bounding_box()
        pill_box = wpage.locator("#live-a").bounding_box()
        assert pill_box["y"] >= cv_box["y"] + cv_box["height"] - 1.5, f"Phone readout overlaps canvas feet: cv={cv_box}, pill={pill_box}"
        wpage.screenshot(path=str(SHOTS / "walker_mobile_390.png"), full_page=True)
        assert not walk_errs, f"walker_compare.html errors: {walk_errs}"
        wpage.close()
        print(f"6. demos/walker_compare.html PASS (0 errors, Arm B & D pixel_diff={max_px_diff} across 12 pairs, Arm B={bench['perArm']['b']:.1f}ms / total={bench['totalMs']:.1f}ms, mobile={wovf}px)")

        # The plain-words checks have their own browser. Start them only now, after the two speed tests above.
        words = subprocess.Popen([sys.executable, str(ROOT / "verify" / "verify_pages.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        # --- AUDIT C: demos/index.html ---
        idx_errs = []
        ipage = browser.new_page(viewport={"width": 1360, "height": 960})
        ipage.on("pageerror", lambda e: idx_errs.append(f"PAGEERROR: {e}"))
        ipage.on("console", lambda m: idx_errs.append(f"CONSOLE_ERR: {m.text}") if m.type == "error" else None)
        ipage.goto("file://" + str((DEMOS / "index.html").resolve()), wait_until="load")
        ipage.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
        ipage.wait_for_timeout(200)
        broken_imgs = ipage.evaluate("() => Array.from(document.images).filter(i => i.id !== 'lb-img' && (!i.complete || i.naturalWidth === 0)).map(i => i.src)")
        assert not broken_imgs, f"Broken images on index.html: {broken_imgs}"
        check_min_font(ipage, "index light")
        check_wcag_contrast(ipage, [".btn-primary", ".eyebrow", ".goal-num"], "index light")
        # Test click-to-zoom lightbox open & close!
        ipage.click("#walker-hook-img")
        ipage.wait_for_timeout(100)
        assert ipage.evaluate("() => document.getElementById('lightbox').open === true && document.getElementById('lb-img').naturalWidth > 1000"), "Lightbox failed to open full-res poster!"
        ipage.click("#lb-close")
        ipage.wait_for_timeout(80)
        assert ipage.evaluate("() => document.getElementById('lightbox').open === false"), "Lightbox failed to close!"
        ipage.screenshot(path=str(SHOTS / "index_page.png"), full_page=True)

        ipage.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
        ipage.wait_for_timeout(140)
        idark = check_wcag_contrast(ipage, [".btn-primary", ".eyebrow", ".goal-num"], "index dark")
        ipage.screenshot(path=str(SHOTS / "index_dark.png"), full_page=True)

        ipage.set_viewport_size({"width": 390, "height": 844})
        ipage.wait_for_timeout(140)
        iovf = ipage.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert iovf <= 1, f"Mobile 390px overflow={iovf}px on index.html!"
        assert not idx_errs, f"index.html errors: {idx_errs}"
        ipage.close()
        print(f"7. demos/index.html PASS (0 errors, lightbox OK, light & dark contrast OK {idark}, mobile={iovf}px)")

        # --- AUDIT D: Universal Bundle Viewer + Both Promoted OOD Demos ---
        for demo_name, check_universal in [
            ("bundle_viewer.html", True),
            ("stale_momentum_rig.html", False),
            ("robot_grasp.html", False),
        ]:
            derrs = []
            dp = browser.new_page(viewport={"width": 1360, "height": 960})
            dp.on("pageerror", lambda e, arr=derrs: arr.append(f"PAGEERROR: {e}"))
            dp.on("console", lambda m, arr=derrs: arr.append(f"CONSOLE_ERR: {m.text}") if m.type == "error" else None)
            dp.goto("file://" + str((DEMOS / demo_name).resolve()), wait_until="load")
            dp.wait_for_timeout(180)
            if check_universal:
                dp.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
                dp.wait_for_timeout(100)
                check_min_font(dp, "bundle_viewer light")
                check_wcag_contrast(dp, ["#verdict-pill", "#btn-copy", ".sample-btn.active", ".sval"], "bundle_viewer light")
                dp.screenshot(path=str(SHOTS / "bundle_viewer_light.png"), full_page=True)
                # Switch sample to teff_gate & verify live readout updates
                dp.click('[data-sample="teff_gate"]')
                dp.wait_for_timeout(100)
                assert "Energy-weighted excision" in dp.locator("#hdr-title").inner_text()
                # Reject hostile surface_grid upload
                with tempfile.NamedTemporaryFile("w", suffix=".json", delete=True) as badf:
                    json.dump(m10, badf)
                    badf.flush()
                    dp.set_input_files("#bundle-file", badf.name)
                    dp.wait_for_timeout(100)
                    assert dp.locator("#bundle-alert").is_visible(), "bundle_viewer failed to reject violated surface_grid!"
                dp.evaluate("() => document.documentElement.setAttribute('data-theme', 'dark')")
                dp.wait_for_timeout(100)
                check_wcag_contrast(dp, ["#verdict-pill", "#btn-copy", ".sample-btn.active", ".sval"], "bundle_viewer dark")
                dp.screenshot(path=str(SHOTS / "bundle_viewer_dark.png"), full_page=True)
            else:
                dp.screenshot(path=str(SHOTS / f"{demo_name.replace('.html', '')}.png"), full_page=True)
            dp.set_viewport_size({"width": 390, "height": 844})
            dp.wait_for_timeout(140)
            dovf = dp.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            assert dovf <= 1, f"Mobile 390px overflow={dovf}px on {demo_name}!"
            assert not derrs, f"{demo_name} errors: {derrs}"
            dp.close()
        print("8. demos/{bundle_viewer, stale_momentum_rig, robot_grasp}.html PASS (0 errors, universal upload/reject OK, contrast OK, mobile=0px)")

        browser.close()

    said = words.communicate(timeout=180)[0]
    assert words.returncode == 0, f"verify_pages.py FAIL:\n{said}"
    print(said.strip())

    trial = subprocess.run([sys.executable, str(ROOT / "verify" / "prompt_trial" / "trial.py")], capture_output=True, text=True, timeout=180)
    assert trial.returncode == 0, f"prompt_trial FAIL:\n{trial.stdout}{trial.stderr}"
    print(trial.stdout.strip().splitlines()[-1])
    skill = (ROOT / "skills" / "check-this-code" / "SKILL.md").read_text()
    assert skill.endswith((ROOT / "prompts" / "00_check_this_code.md").read_text()), "The check-this-code skill and prompt say different things"

    print(f"\nALL ANTI-MUTATION, PARITY, EXACT PIXEL-PARITY, CONTRAST, MOBILE & UX GATES PASSED! Shots in {SHOTS}")


if __name__ == "__main__":
    main()
