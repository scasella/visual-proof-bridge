#!/usr/bin/env python3
"""
Validator for the canonical witness_bundle/v1 handoff contract between
`astra-math-compiler` (producer) and `visual-witness-rig` (consumer).

Enforces structural, type, tolerance-cap, and bound-consistency checks for all
6 anti-false-confidence invariants with zero external dependencies (Python 3 stdlib).
Never raises unhandled exceptions on malformed files or hostile JSON inputs.
"""
import json
import math
import sys
from pathlib import Path

REQUIRED_TOP_LEVEL = [
    "schema_version",
    "theorem",
    "integrity_seal",
    "axes",
    "pinned_witnesses",
    "phase_boundaries",
    "cegar_off_slice",
    "thin_air_gap",
]

VALID_TOPOLOGIES = {"scalar_manifold_2d", "mechanical_flow", "slice_matrix_nd"}
VALID_PIN_KINDS = {"extremal", "operating_point", "singularity", "counterexample"}
MAX_ALLOWED_TOLERANCE = 1e-3


def _is_num(val) -> bool:
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        return False
    try:
        return math.isfinite(float(val))
    except (OverflowError, ValueError):
        return False


def _is_nonempty_str(val) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _check_metrics_dict(metrics, ctx: str, tol: float, errors: list[str], require_bound_pair: bool = True):
    if not isinstance(metrics, dict) or not metrics:
        errors.append(f"{ctx}.metrics must be a non-empty object")
        return

    # Reject NaN / Inf in any numeric metric field
    for k, v in metrics.items():
        if isinstance(v, float) and not math.isfinite(v):
            errors.append(f"{ctx}.metrics.{k} must be finite, got {v!r}")

    eps = max(tol, 1e-9)
    has_pair = False

    # Upper-bound family: exact <= bound (and exact <= anchor_bound if present)
    if "exact" in metrics or "bound" in metrics:
        has_pair = True
        if "exact" not in metrics or not _is_num(metrics["exact"]):
            errors.append(f"{ctx}.metrics.exact must be a finite number when 'bound' is present")
        if "bound" not in metrics or not _is_num(metrics["bound"]):
            errors.append(f"{ctx}.metrics.bound must be a finite number when 'exact' is present")
        if _is_num(metrics.get("exact")) and _is_num(metrics.get("bound")):
            if metrics["exact"] > metrics["bound"] + eps:
                errors.append(
                    f"{ctx}: exact ({metrics['exact']}) exceeds bound ({metrics['bound']}) beyond tolerance ({tol})"
                )

    if "anchor_bound" in metrics:
        if not _is_num(metrics["anchor_bound"]):
            errors.append(f"{ctx}.metrics.anchor_bound must be a finite number")
        elif _is_num(metrics.get("exact")):
            if metrics["exact"] > metrics["anchor_bound"] + eps:
                errors.append(
                    f"{ctx}: exact ({metrics['exact']}) exceeds anchor_bound ({metrics['anchor_bound']})"
                )

    # Lower-bound family (e.g. teff_gate_witness_bundle): lower <= c
    if "c" in metrics or "lower" in metrics:
        has_pair = True
        if "c" not in metrics or not _is_num(metrics["c"]):
            errors.append(f"{ctx}.metrics.c must be a finite number when 'lower' is present")
        if "lower" not in metrics or not _is_num(metrics["lower"]):
            errors.append(f"{ctx}.metrics.lower must be a finite number when 'c' is present")
        if _is_num(metrics.get("c")) and _is_num(metrics.get("lower")):
            if metrics["lower"] > metrics["c"] + eps:
                errors.append(
                    f"{ctx}: lower ({metrics['lower']}) exceeds actual c ({metrics['c']}) beyond tolerance ({tol})"
                )

    # Generic upper_bound / lower_bound pairs
    if "value" in metrics and "upper_bound" in metrics:
        has_pair = True
        if not (_is_num(metrics["value"]) and _is_num(metrics["upper_bound"])):
            errors.append(f"{ctx}.metrics value/upper_bound must be finite numbers")
        elif metrics["value"] > metrics["upper_bound"] + eps:
            errors.append(f"{ctx}: value ({metrics['value']}) exceeds upper_bound ({metrics['upper_bound']})")
    if "value" in metrics and "lower_bound" in metrics:
        has_pair = True
        if not (_is_num(metrics["value"]) and _is_num(metrics["lower_bound"])):
            errors.append(f"{ctx}.metrics value/lower_bound must be finite numbers")
        elif metrics["lower_bound"] > metrics["value"] + eps:
            errors.append(f"{ctx}: lower_bound ({metrics['lower_bound']}) exceeds value ({metrics['value']})")

    if require_bound_pair and not has_pair:
        errors.append(f"{ctx}.metrics must include a certified value/bound pair (e.g. exact+bound or c+lower)")


def validate_bundle(data) -> list[str]:
    errors = []
    if not isinstance(data, dict):
        return ["Top-level JSON must be an object"]

    for key in REQUIRED_TOP_LEVEL:
        if key not in data:
            errors.append(f"Missing required top-level field: '{key}'")

    if data.get("schema_version") != "witness_bundle/v1":
        errors.append(f"Expected schema_version='witness_bundle/v1', got {data.get('schema_version')!r}")

    # Theorem metadata & slice disclosure (Invariant 3 & 4)
    thm = data.get("theorem")
    if isinstance(thm, dict):
        for k in ("id", "title", "topology", "slice_disclosure"):
            if not _is_nonempty_str(thm.get(k)):
                errors.append(f"theorem.{k} must be a non-empty string")
        topo = thm.get("topology")
        if not isinstance(topo, str) or topo not in VALID_TOPOLOGIES:
            errors.append(f"theorem.topology must be one of {sorted(VALID_TOPOLOGIES)}, got {topo!r}")
    else:
        errors.append("theorem must be an object")

    # Integrity Seal (Invariant 1)
    seal = data.get("integrity_seal")
    tol = 1e-9
    if isinstance(seal, dict):
        if seal.get("verified") is not True:
            errors.append("integrity_seal.verified must be true (refuse unverified bundles!)")
        raw_tol = seal.get("tolerance")
        if not _is_num(raw_tol) or raw_tol <= 0 or raw_tol > MAX_ALLOWED_TOLERANCE:
            errors.append(
                f"integrity_seal.tolerance must be a finite number in (0, {MAX_ALLOWED_TOLERANCE}], got {raw_tol!r}"
            )
        else:
            tol = float(raw_tol)
        if "max_identity_residual" in seal:
            res = seal.get("max_identity_residual")
            if not _is_num(res) or res < 0 or res > max(tol, 1e-9):
                errors.append(
                    f"integrity_seal.max_identity_residual must be in [0, tolerance], got {res!r}"
                )
        bv = seal.get("bound_violations", 1)
        if isinstance(bv, bool) or not isinstance(bv, int) or bv != 0:
            errors.append(f"integrity_seal.bound_violations must be integer 0, got {bv!r}")
        cp = seal.get("checks_passed")
        if isinstance(cp, bool) or not isinstance(cp, int) or cp < 1:
            errors.append("integrity_seal.checks_passed must be an integer >= 1")
    else:
        errors.append("integrity_seal must be an object")

    # Axes
    axes = data.get("axes")
    if not isinstance(axes, list) or len(axes) < 2:
        errors.append("axes must be a list of >= 2 axis definitions")
    else:
        seen_names = set()
        for i, ax in enumerate(axes):
            if not isinstance(ax, dict):
                errors.append(f"axes[{i}] must be an object")
                continue
            if not _is_nonempty_str(ax.get("name")) or not _is_nonempty_str(ax.get("symbol")):
                errors.append(f"axes[{i}] must define non-empty string 'name' and 'symbol'")
            else:
                nm = ax["name"].strip().lower()
                if nm in seen_names:
                    errors.append(f"Duplicate axis name: {ax['name']!r}")
                seen_names.add(nm)
            dom = ax.get("domain")
            if not isinstance(dom, list) or len(dom) != 2 or not (_is_num(dom[0]) and _is_num(dom[1])) or dom[0] >= dom[1]:
                errors.append(f"axes[{i}].domain must be [lo, hi] of finite numbers with lo < hi")

    # Mandatory Dual Pinning (Invariant 2)
    pins = data.get("pinned_witnesses")
    if not isinstance(pins, list) or len(pins) < 2:
        errors.append("pinned_witnesses must contain at least 2 pins (extremal + operating_point)")
    else:
        kinds = set()
        for i, pin in enumerate(pins):
            if not isinstance(pin, dict):
                errors.append(f"pinned_witnesses[{i}] must be an object")
                continue
            for k in ("id", "label"):
                if not _is_nonempty_str(pin.get(k)):
                    errors.append(f"pinned_witnesses[{i}].{k} must be a non-empty string")
            kind = pin.get("kind")
            if not isinstance(kind, str) or kind not in VALID_PIN_KINDS:
                errors.append(f"pinned_witnesses[{i}].kind={kind!r} not in {sorted(VALID_PIN_KINDS)}")
            else:
                kinds.add(kind)
            coords = pin.get("coords")
            if not isinstance(coords, dict) or not coords or not all(_is_nonempty_str(ck) and _is_num(v) for ck, v in coords.items()):
                errors.append(f"pinned_witnesses[{i}].coords must be a non-empty mapping of names to finite numbers")
            _check_metrics_dict(pin.get("metrics"), f"pinned_witnesses[{i}]", tol, errors, require_bound_pair=True)
        if "extremal" not in kinds:
            errors.append("Invariant 2 violation: pinned_witnesses must include >= 1 kind='extremal'")
        if "operating_point" not in kinds:
            errors.append("Invariant 2 violation: pinned_witnesses must include >= 1 kind='operating_point'")

    # Phase boundaries (Invariant 5)
    pbs = data.get("phase_boundaries")
    if not isinstance(pbs, list) or len(pbs) < 1:
        errors.append("phase_boundaries must list at least 1 boundary/singularity curve")
    else:
        for i, pb in enumerate(pbs):
            if not isinstance(pb, dict):
                errors.append(f"phase_boundaries[{i}] must be an object")
                continue
            for k in ("id", "label", "formula"):
                if not _is_nonempty_str(pb.get(k)):
                    errors.append(f"phase_boundaries[{i}].{k} must be a non-empty string")

    # CEGAR off-slice disclosure (Invariant 4)
    ceg = data.get("cegar_off_slice")
    if not isinstance(ceg, dict) or not isinstance(ceg.get("hidden_axes"), list) or len(ceg.get("hidden_axes", [])) < 1:
        errors.append("cegar_off_slice.hidden_axes must be a non-empty list of unplotted dimensions")
    elif not all(_is_nonempty_str(h) for h in ceg["hidden_axes"]):
        errors.append("cegar_off_slice.hidden_axes must contain only non-empty strings")

    # Thin-air gap (Invariant 6)
    if not isinstance(data.get("thin_air_gap"), str) or len(data["thin_air_gap"].strip()) < 15:
        errors.append("thin_air_gap must explicitly state what real-world dynamics sit outside the proof")

    # Optional precomputed surface_grid validation (enables zero-code Universal Bundle Viewer!)
    if "surface_grid" in data:
        sg = data.get("surface_grid")
        if not isinstance(sg, dict):
            errors.append("surface_grid must be an object when present")
        else:
            xs = sg.get("x_vals")
            ys = sg.get("y_vals")
            if not isinstance(xs, list) or len(xs) < 2 or not all(_is_num(v) for v in xs):
                errors.append("surface_grid.x_vals must be a list of >= 2 finite numbers")
            if not isinstance(ys, list) or len(ys) < 2 or not all(_is_num(v) for v in ys):
                errors.append("surface_grid.y_vals must be a list of >= 2 finite numbers")
            if isinstance(xs, list) and isinstance(ys, list) and len(xs) >= 2 and len(ys) >= 2:
                nx, ny = len(xs), len(ys)
                ex_grid = sg.get("exact")
                if not isinstance(ex_grid, list) or len(ex_grid) != ny or not all(isinstance(r, list) and len(r) == nx and all(_is_num(v) for v in r) for r in ex_grid):
                    errors.append(f"surface_grid.exact must be a {ny}x{nx} matrix of finite numbers")
                else:
                    eps = max(tol, 1e-9)
                    for gkey, mode in (("bound", "upper"), ("upper_bound", "upper"), ("lower_bound", "lower"), ("lower", "lower"), ("baseline", "any")):
                        if gkey not in sg or sg[gkey] is None:
                            continue
                        mat = sg[gkey]
                        if not isinstance(mat, list) or len(mat) != ny or not all(isinstance(r, list) and len(r) == nx and all(_is_num(v) for v in r) for r in mat):
                            errors.append(f"surface_grid.{gkey} must be a {ny}x{nx} matrix of finite numbers")
                            continue
                        if mode == "upper":
                            for iy in range(ny):
                                for ix in range(nx):
                                    if ex_grid[iy][ix] > mat[iy][ix] + eps:
                                        errors.append(f"surface_grid[{iy}][{ix}]: exact ({ex_grid[iy][ix]}) exceeds {gkey} ({mat[iy][ix]})")
                                        break
                                if len(errors) > 25:
                                    break
                        elif mode == "lower":
                            for iy in range(ny):
                                for ix in range(nx):
                                    if mat[iy][ix] > ex_grid[iy][ix] + eps:
                                        errors.append(f"surface_grid[{iy}][{ix}]: {gkey} ({mat[iy][ix]}) exceeds exact ({ex_grid[iy][ix]})")
                                        break
                                if len(errors) > 25:
                                    break

    # Optional empirical points validation
    if "empirical_points" in data:
        emp = data.get("empirical_points")
        if not isinstance(emp, list):
            errors.append("empirical_points must be a list when present")
        else:
            for i, pt in enumerate(emp):
                if not isinstance(pt, dict) or not isinstance(pt.get("coords"), dict) or not isinstance(pt.get("metrics"), dict):
                    errors.append(f"empirical_points[{i}] must contain object 'coords' and object 'metrics'")
                    break
                if not pt["coords"] or not all(_is_nonempty_str(ck) and _is_num(v) for ck, v in pt["coords"].items()):
                    errors.append(f"empirical_points[{i}].coords must be non-empty with only finite numbers")
                    break
                _check_metrics_dict(pt["metrics"], f"empirical_points[{i}]", tol, errors, require_bound_pair=True)
                if len(errors) > 25:
                    break

    return errors


def main():
    if len(sys.argv) < 2:
        print("Usage: validate_bundle.py <path/to/witness_bundle.json>", file=sys.stderr)
        sys.exit(2)
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"WITNESS BUNDLE INVALID: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    if not path.is_file():
        print(f"WITNESS BUNDLE INVALID: path is not a regular file: {path}", file=sys.stderr)
        sys.exit(1)
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"WITNESS BUNDLE INVALID: failed to read file ({exc})", file=sys.stderr)
        sys.exit(1)
    if not raw.strip():
        print("WITNESS BUNDLE INVALID: file is empty", file=sys.stderr)
        sys.exit(1)
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, RecursionError, MemoryError, ValueError) as exc:
        print(f"WITNESS BUNDLE INVALID: malformed or unparseable JSON ({exc})", file=sys.stderr)
        sys.exit(1)

    errs = validate_bundle(data)
    if errs:
        print(f"WITNESS BUNDLE INVALID ({len(errs)} errors):")
        for e in errs:
            print(f"  - {e}")
        sys.exit(1)
    n_emp = len(data.get("empirical_points") or [])
    print(
        f"WITNESS BUNDLE VALID (witness_bundle/v1): "
        f"{data['theorem']['id']} | topology={data['theorem']['topology']} | "
        f"pins={len(data['pinned_witnesses'])} | empirical_pts={n_emp} | "
        f"checks={data['integrity_seal']['checks_passed']} | violations=0"
    )


if __name__ == "__main__":
    main()
