#!/usr/bin/env python3
"""
Enrich data/teff_gate_witness_bundle.json and data/stale_momentum_witness_bundle.json
with exact verified `surface_grid` matrices (25x25 and 37x25) so they open directly in the zero-code
Universal Bundle Viewer (demos/bundle_viewer.html) with 0 bound violations, then refresh the
copies embedded in that page.

The stale-momentum surface comes from the same rho() and bounds() that verify_stale_momentum.py
certifies, and must land on every pinned witness before it is written.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "skills" / "visual-witness-rig" / "scripts"))
sys.path.insert(0, str(ROOT / "verify" / "ood_stale_momentum"))
import validate_bundle as vb
import verify_stale_momentum as sm


def stale_hb_point(alpha: float, beta: float):
    """rho, best proved upper bound, proved lower bound and the no-momentum rate, one step late."""
    lower, b_quad, b_disc = sm.bounds(alpha, beta)
    return sm.rho(alpha, beta), min(b_quad, b_disc), lower, sm.rho(alpha, 0.0)


def check_pins(bundle: dict) -> None:
    """The surface and the pins must describe the same system."""
    for pin in bundle["pinned_witnesses"]:
        m = pin["metrics"]
        got = stale_hb_point(pin["coords"]["alpha"], pin["coords"]["beta"])
        want = (m["exact"], min(m["bound"], m["anchor_bound"]), m["lower_bound"], m["rho0"])
        err = max(abs(g - w) for g, w in zip(got, want))
        assert err < 1e-7, f"surface disagrees with pinned witness {pin['id']}: {got} vs {want}"


def embed(html: Path, script_id: str, bundle: dict) -> None:
    """Replace the copy of a sample bundle inside the viewer page."""
    text = html.read_text()
    body = json.dumps(bundle, sort_keys=True, separators=(",", ":")).replace("</", "<\\/")
    new, n = re.subn(rf'(<script id="{script_id}" type="application/json">).*?(</script>)',
                     lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
    assert n == 1, f"{script_id} not found once in {html.name}"
    html.write_text(new)


def enrich_teff():
    p = DATA / "teff_gate_witness_bundle.json"
    b = json.loads(p.read_text())
    xs = [round(2.0 * i / 24, 6) for i in range(25)]  # t in [0, 2]
    ys = [round(1.0 * j / 24, 6) for j in range(25)]  # eta in [0, 1]
    exact_grid, lower_grid, base_grid = [], [], []
    for eta in ys:
        er, lr, br = [], [], []
        for t in xs:
            c_head = (1.0 - t) / (1.0 + t)
            c_exact = (1.0 - eta * eta) * c_head
            c_lower = (1.0 - eta * eta) * c_head - eta * eta
            er.append(round(c_exact, 6))
            lr.append(round(c_lower, 6))
            br.append(0.5)
        exact_grid.append(er)
        lower_grid.append(lr)
        base_grid.append(br)
    b["surface_grid"] = {
        "x_vals": xs,
        "y_vals": ys,
        "exact": exact_grid,
        "lower_bound": lower_grid,
        "baseline": base_grid,
        "objective": "maximize",
        "z_label": "Correlation c = <D, DQ> / ||D||² (shortcut wins if > 0.5)",
        "exact_label": "Exact (tail-orthogonal c)",
        "bound_label": "Proved Lower Envelope",
        "baseline_label": "Win/Lose Cutoff (c = 0.5)",
    }
    errs = vb.validate_bundle(b)
    assert not errs, f"teff bundle invalid: {errs}"
    p.write_text(json.dumps(b, indent=2) + "\n")
    print(f"Enriched & validated {p.name} (25x25 grid, 0 violations)")


def enrich_stale_momentum():
    src = ROOT / "verify" / "ood_stale_momentum" / "stale_momentum_witness_bundle.json"
    dst = DATA / "stale_momentum_witness_bundle.json"
    b = json.loads(src.read_text())
    check_pins(b)
    # Make cegar_off_slice.hidden_axes concise while preserving all counterexample details in summary!
    if "summary" not in b.get("cegar_off_slice", {}):
        details = b["cegar_off_slice"].get("hidden_axes", [])
        b["cegar_off_slice"] = {
            "hidden_axes": ["curvature_schedule_alpha_t", "joint_alpha_tau_schedule", "delay_schedule_tau_t"],
            "summary": " ".join(details),
        }
    # Every row has a column exactly on the fold alpha = (1 - beta)^2 / 4, so the valley floor runs from grid point to
    # grid point and is drawn as sharp as it is. The grid also passes through every pinned witness.
    ys = sorted([0.025, 0.075, 0.925, 0.97, 0.99] + [round(0.05 * j, 6) for j in range(20)])
    xs = sorted(round((1.0 - beta) ** 2 / 4.0, 10) for beta in ys) + [0.3, 0.35, 0.4, 0.5, 0.6, 0.75, 0.9, 1.05, 1.2, 1.3, 1.4, 1.5]
    assert (len(xs), len(ys)) == (37, 25)
    assert all(p["coords"]["alpha"] in xs and p["coords"]["beta"] in ys for p in b["pinned_witnesses"])
    exact_grid, ub_grid, lb_grid, base_grid = [], [], [], []
    for beta in ys:
        er, ur, lr, br = [], [], [], []
        for alpha in xs:
            rho, ub, lb, rho0 = stale_hb_point(alpha, beta)
            er.append(round(rho, 6))
            ur.append(round(ub, 6))
            lr.append(round(lb, 6))
            br.append(round(rho0, 6))
        exact_grid.append(er)
        ub_grid.append(ur)
        lb_grid.append(lr)
        base_grid.append(br)
    b["surface_grid"] = {
        "x_vals": xs,
        "y_vals": ys,
        "exact": exact_grid,
        "bound": ub_grid,
        "lower_bound": lb_grid,
        "baseline": base_grid,
        "objective": "minimize",
        "z_label": "Spectral Radius ρ(α, β) (lower = faster; ≥ 1 diverges)",
        "exact_label": "Exact ρ(α, β)",
        "bound_label": "Certified Upper Bound",
        "baseline_label": "Stale GD (β = 0)",
    }
    errs = vb.validate_bundle(b)
    assert not errs, f"stale_momentum bundle invalid: {errs}"
    dst.write_text(json.dumps(b, indent=2) + "\n")
    print(f"Enriched & validated {dst.name} (37x25 grid, 0 violations)")


if __name__ == "__main__":
    enrich_teff()
    enrich_stale_momentum()
    viewer = ROOT / "demos" / "bundle_viewer.html"
    for sid, name in (("sample-stale-momentum", "stale_momentum"), ("sample-teff-gate", "teff_gate")):
        embed(viewer, sid, json.loads((DATA / f"{name}_witness_bundle.json").read_text()))
    print(f"Refreshed the samples embedded in {viewer.name}")
