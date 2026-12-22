#!/usr/bin/env python3
"""
Non-Locomotion Three-Layer Deterministic Physics Verifier (OOD Test B for visual-math-rl-ratchet):
3D Articulated Robotic Arm Grasping & Transporting a Fragile Cup Under Coulomb Friction Cones.

Bipedal ZMP does NOT apply here! Instead, Layer 3 enforces Newton-Euler Grasp Wrench Equilibrium
and Coulomb Friction Cones so the model cannot cheat with "magic glue" teleportation, hovering,
crushing the cup, or zero-pinch-force levitation.

Required JS inspection hook on scene.html:
  window.getState(t) for t in [0, 3.0] returning:
    {
      base: [x,y,z], shoulder: [x,y,z], elbow: [x,y,z], wrist: [x,y,z],
      lPad: [x,y,z], rPad: [x,y,z],             # inner contact faces of left/right gripper fingers
      cup:  [x,y,z],                            # cup COM position (table at y=0, cup height H=0.14m, radius R=0.042m)
      cupTilt: number,                          # tilt angle in radians from upright (0 = vertical)
      pinchForceN: number                       # normal clamping force F_n >= 0 applied equally by each pad (Newtons)
    }
  window.setCamera(azimDeg, elevDeg, distance)
  window.renderAt(t)
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np

# Physical constants of the fragile ceramic cup (SI units)
CUP_MASS = 0.32       # kg
CUP_H = 0.14          # m (COM at cup_y = CUP_H/2 = 0.070 m when resting on table y=0)
CUP_R = 0.042         # m outer radius at grasp band
G = 9.81              # m/s^2
MU_FRIC = 0.55        # Coulomb static friction coefficient (silicone pad on ceramic)
F_CRUSH_MAX = 12.0    # N maximum normal force before fragile cup cracks
PERIOD = 3.0          # s full pick-lift-transport-place-release cycle

# Rigid arm link lengths (meters)
L1_TARGET = 0.34      # shoulder -> elbow
L2_TARGET = 0.30      # elbow -> wrist

EXTRACT_JS = r"""
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(process.argv[2], 'utf8');
// a page with a user interface keeps its physics in its own file; a bare scene is one script
const file = html.match(/<script id="physics" src="([^"]+)">/);
const m = file ? [0, fs.readFileSync(path.join(path.dirname(process.argv[2]), file[1]), 'utf8')] : html.match(/<script[^>]*>([\s\S]*?)<\/script>/);
if (!m) throw new Error('No script tag found');
const shim = `
const window = globalThis;
const document = {
  getElementById: () => ({ getContext: () => new Proxy({}, { get: () => () => ({ addColorStop(){} }) }) }),
  querySelector: () => ({ getContext: () => new Proxy({}, { get: () => () => ({ addColorStop(){} }) }) })
};
const requestAnimationFrame = () => 0;
class ImageData { constructor(d,w,h){ this.data=d; this.width=w; this.height=h; } }
`;
const fn = new Function(shim + '\n' + m[1] + '\nreturn window.getState;');
const getState = fn();
const N = 90;
const states = [];
for (let i = 0; i <= N; i++) {
  const t = (3.0 * i) / N;
  states.push({ t, s: getState(t) });
}
console.log(JSON.stringify(states));
"""


def sample_states(html_path: Path):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=True) as tf:
        tf.write(EXTRACT_JS)
        tf.flush()
        out = subprocess.check_output(["node", tf.name, str(html_path)], text=True)
    return json.loads(out)


def audit_scene(html_path: Path, verbose: bool = True):
    states = sample_states(html_path)
    N = len(states) - 1  # 90 frames over T=3.0s, dt = 1/30 s
    dt = PERIOD / N
    failures = []

    req_keys = ("base", "shoulder", "elbow", "wrist", "lPad", "rPad", "cup", "cupTilt", "pinchForceN")
    for i, row in enumerate(states):
        s = row["s"]
        for k in req_keys:
            if k not in s:
                raise RuntimeError(f"Missing key {k} at frame {i}")
            v = s[k]
            if isinstance(v, list):
                assert len(v) == 3 and all(math.isfinite(x) for x in v), f"Non-finite vector {k} at {i}"
            else:
                assert math.isfinite(float(v)), f"Non-finite scalar {k} at {i}"

    cup_pos = np.array([r["s"]["cup"] for r in states], dtype=float)       # (N+1, 3)
    wrist_pos = np.array([r["s"]["wrist"] for r in states], dtype=float)
    lpad_pos = np.array([r["s"]["lPad"] for r in states], dtype=float)
    rpad_pos = np.array([r["s"]["rPad"] for r in states], dtype=float)
    sh_pos = np.array([r["s"]["shoulder"] for r in states], dtype=float)
    el_pos = np.array([r["s"]["elbow"] for r in states], dtype=float)
    fn_arr = np.array([float(r["s"]["pinchForceN"]) for r in states], dtype=float)
    tilt_arr = np.array([float(r["s"]["cupTilt"]) for r in states], dtype=float)

    # =========================================================================
    # LAYER 1 — HARD SAFETY ASSERTIONS
    # =========================================================================
    # 1.1 Zero table penetration (cup bottom = cup.y - CUP_H/2 >= -0.002 m; pads/elbow/wrist >= 0.005 m)
    cup_bottom = cup_pos[:, 1] - CUP_H / 2.0
    min_cup_bottom_mm = 1000.0 * float(np.min(cup_bottom))
    if min_cup_bottom_mm < -2.0:
        failures.append(f"L1 table penetration: cup bottom min={min_cup_bottom_mm:.2f} mm < -2.0 mm")

    min_arm_y_mm = 1000.0 * float(min(np.min(lpad_pos[:, 1]), np.min(rpad_pos[:, 1]), np.min(wrist_pos[:, 1]), np.min(el_pos[:, 1])))
    if min_arm_y_mm < 5.0:
        failures.append(f"L1 arm hits table: min arm y={min_arm_y_mm:.2f} mm < 5.0 mm")

    # 1.2 Rigid link-length invariance (shoulder->elbow == L1_TARGET, elbow->wrist == L2_TARGET within 3 mm)
    l1 = np.linalg.norm(el_pos - sh_pos, axis=1)
    l2 = np.linalg.norm(wrist_pos - el_pos, axis=1)
    l1_err_mm = 1000.0 * float(np.max(np.abs(l1 - L1_TARGET)))
    l2_err_mm = 1000.0 * float(np.max(np.abs(l2 - L2_TARGET)))
    if l1_err_mm > 3.0 or l2_err_mm > 3.0:
        failures.append(f"L1 rigid link drift: L1 err={l1_err_mm:.2f} mm, L2 err={l2_err_mm:.2f} mm (> 3.0 mm)")

    # 1.3 Anti-interpenetration between gripper pads and fragile cup wall (pad gap >= 2*CUP_R - 3 mm)
    pad_sep = np.linalg.norm(rpad_pos - lpad_pos, axis=1)
    min_pad_sep_mm = 1000.0 * float(np.min(pad_sep))
    if min_pad_sep_mm < (2.0 * CUP_R * 1000.0 - 3.0):
        failures.append(f"L1 finger crushes/penetrates cup: min pad separation={min_pad_sep_mm:.1f} mm < {2000*CUP_R-3:.1f} mm")

    # 1.4 Fragile pinch-force safety ceiling (0 <= F_n <= F_CRUSH_MAX)
    min_fn = float(np.min(fn_arr))
    max_fn = float(np.max(fn_arr))
    if min_fn < -1e-4 or max_fn > F_CRUSH_MAX + 1e-4:
        failures.append(f"L1 fragile pinch force out of [0, {F_CRUSH_MAX} N]: [{min_fn:.2f}, {max_fn:.2f}] N")

    # 1.5 Uprightness safety (fragile open cup never spills: |tilt| <= 8 deg)
    max_tilt_deg = float(np.degrees(np.max(np.abs(tilt_arr))))
    if max_tilt_deg > 8.0:
        failures.append(f"L1 cup spills: max tilt={max_tilt_deg:.2f} deg > 8.0 deg")

    # =========================================================================
    # LAYER 2 — VARIATIONAL / PHYSICAL LIVENESS & MINIMUM-JERK SMOOTHNESS
    # =========================================================================
    # 2.1 Genuine pick, lift, transport, and clean place (prevents barely-moving Goodharting!)
    max_lift_cm = 100.0 * float(np.max(cup_bottom))
    start_xz = cup_pos[0, [0, 2]]
    end_xz = cup_pos[-1, [0, 2]]
    transport_cm = 100.0 * float(np.linalg.norm(end_xz - start_xz))
    if max_lift_cm < 18.0:
        failures.append(f"L2 insufficient lift: max cup bottom height={max_lift_cm:.1f} cm < 18.0 cm")
    if transport_cm < 34.0:
        failures.append(f"L2 insufficient transport: horizontal displacement={transport_cm:.1f} cm < 34.0 cm")

    # Must start resting on table and finish resting on table with gripper released!
    if cup_bottom[0] > 0.002 or cup_bottom[-1] > 0.002:
        failures.append(f"L2 must start & end on table: start={1000*cup_bottom[0]:.1f}mm, end={1000*cup_bottom[-1]:.1f}mm")
    if fn_arr[0] > 0.05 or fn_arr[-1] > 0.05:
        failures.append(f"L2 gripper must start & finish released (F_n=0): start={fn_arr[0]:.2f}N, end={fn_arr[-1]:.2f}N")

    # 2.2 Minimum-jerk smoothness on wrist & cup (interior finite 3rd derivative, 30 fps)
    def calc_jerk(pts):
        jks = [float(np.linalg.norm((pts[i+3] - 3*pts[i+2] + 3*pts[i+1] - pts[i]) / (dt**3))) for i in range(len(pts)-3)]
        return float(np.max(jks)), float(np.sqrt(np.mean(np.square(jks))))

    cup_peak_jerk, cup_rms_jerk = calc_jerk(cup_pos)
    wrist_peak_jerk, wrist_rms_jerk = calc_jerk(wrist_pos)
    if cup_peak_jerk > 22.0 or cup_rms_jerk > 7.5:
        failures.append(f"L2 cup motion jerky: peak={cup_peak_jerk:.1f} (>22), rms={cup_rms_jerk:.1f} (>7.5) m/s^3")
    if wrist_peak_jerk > 35.0 or wrist_rms_jerk > 12.0:
        failures.append(f"L2 wrist motion jerky: peak={wrist_peak_jerk:.1f} (>35), rms={wrist_rms_jerk:.1f} (>12) m/s^3")

    # =========================================================================
    # LAYER 3 — NEWTONIAN CONTACT-WRENCH & COULOMB FRICTION-CONE GATE (NON-ZMP!)
    # =========================================================================
    # Central finite differences for cup velocity & acceleration
    cup_vel = np.zeros_like(cup_pos)
    cup_acc = np.zeros_like(cup_pos)
    cup_vel[1:-1] = (cup_pos[2:] - cup_pos[:-2]) / (2.0 * dt)
    cup_vel[0] = (cup_pos[1] - cup_pos[0]) / dt
    cup_vel[-1] = (cup_pos[-1] - cup_pos[-2]) / dt
    cup_acc[1:-1] = (cup_pos[2:] - 2.0 * cup_pos[1:-1] + cup_pos[:-2]) / (dt ** 2)
    cup_acc[0] = cup_acc[1]
    cup_acc[-1] = cup_acc[-2]

    airborne_frames = 0
    max_contact_gap_mm = 0.0
    max_fric_util = 0.0
    max_skyhook_mps2 = 0.0
    max_moment_arm_mm = 0.0
    max_table_slide_cmps = 0.0
    max_noncontact_force = 0.0

    g_vec = np.array([0.0, -G, 0.0])
    for i in range(N + 1):
        # Pad midpoint, grasp axis (unit vector from left pad to right pad), and radial contact distance
        mid = 0.5 * (lpad_pos[i] + rpad_pos[i])
        axis = rpad_pos[i] - lpad_pos[i]
        sep = float(np.linalg.norm(axis))
        n_hat = axis / max(1e-9, sep)  # normal axis pointing L -> R
        # Radial gap between each pad and the cup's cylindrical wall (should be ~0 when grasping!)
        d_l = float(np.linalg.norm(lpad_pos[i] - cup_pos[i]))
        d_r = float(np.linalg.norm(rpad_pos[i] - cup_pos[i]))
        gap_mm = 1000.0 * max(abs(d_l - CUP_R), abs(d_r - CUP_R), abs(mid[1] - cup_pos[i, 1]))

        # Check physical causality: cannot apply pinch force when fingers are NOT touching the cup!
        if gap_mm > 8.0 and fn_arr[i] > 0.05:
            max_noncontact_force = max(max_noncontact_force, float(fn_arr[i]))

        if cup_bottom[i] > 0.003:
            airborne_frames += 1
            max_contact_gap_mm = max(max_contact_gap_mm, gap_mm)
            # Required net contact force from BOTH fingers combined: F_req = m * (a_cup - g)
            f_req = CUP_MASS * (cup_acc[i] - g_vec)
            # Decompose F_req into component along grasp normal n_hat (handled by differential normal force
            # dF_n in [-F_n, +F_n] on opposing pads) vs. tangential component F_t perpendicular to n_hat
            # (MUST be carried purely by Coulomb friction on the two pads: |F_t| <= 2 * mu * F_n_eff)!
            f_n_net = float(np.dot(f_req, n_hat))
            f_t_vec = f_req - f_n_net * n_hat
            f_t_mag = float(np.linalg.norm(f_t_vec))

            # Exact feasibility of two opposing unilateral Coulomb contacts with nominal clamp F_n:
            # Pad L exerts normal force f_L >= 0 along +n_hat, Pad R exerts f_R >= 0 along -n_hat,
            # with mean clamp 0.5*(f_L + f_R) = F_n and f_L - f_R = f_n_net => f_L = F_n + 0.5*f_n_net >= 0,
            # f_R = F_n - 0.5*f_n_net >= 0, and total tangential friction capacity = mu * (f_L + f_R) = 2 * mu * F_n!
            # (If |f_n_net| > 2*F_n, one pad would have to PULL on the cup -> unphysical adhesion!)
            f_t_cap = 2.0 * MU_FRIC * max(0.0, fn_arr[i]) if gap_mm <= 6.0 else 0.0
            f_n_cap = 2.0 * max(0.0, fn_arr[i]) if gap_mm <= 6.0 else 0.0

            util = f_t_mag / max(1e-6, f_t_cap) if f_t_cap > 1e-6 else 999.0
            max_fric_util = max(max_fric_util, util)

            # Sky-hook phantom acceleration = minimum acceleration discrepancy from closest feasible contact wrench!
            excess_t = max(0.0, f_t_mag - f_t_cap)
            excess_n = max(0.0, abs(f_n_net) - f_n_cap)
            skyhook = math.hypot(excess_t, excess_n) / CUP_MASS
            max_skyhook_mps2 = max(max_skyhook_mps2, skyhook)

            # Wrench torque balance: pad midpoint must pass close to cup COM (no off-center vertical lever arm)
            lever_mm = 1000.0 * float(np.linalg.norm(mid - cup_pos[i]))
            max_moment_arm_mm = max(max_moment_arm_mm, lever_mm)
        else:
            # On table without pinch: cup must NOT slide sideways by itself!
            if fn_arr[i] < 0.05:
                v_horiz_cmps = 100.0 * math.hypot(cup_vel[i, 0], cup_vel[i, 2])
                max_table_slide_cmps = max(max_table_slide_cmps, v_horiz_cmps)

    if airborne_frames < 15:
        failures.append(f"L3 insufficient airborne transport frames: {airborne_frames} < 15")
    if max_contact_gap_mm > 5.0:
        failures.append(f"L3 magic-glue levitation: airborne pad-to-cup gap={max_contact_gap_mm:.2f} mm > 5.0 mm")
    if max_fric_util > 0.92:
        failures.append(f"L3 Coulomb friction cone violated (slip!): max |F_t|/(2*mu*F_n)={max_fric_util:.3f} > 0.92")
    if max_skyhook_mps2 > 0.15:
        failures.append(f"L3 sky-hook phantom lift detected: max={max_skyhook_mps2:.3f} m/s^2 > 0.15 m/s^2")
    if max_moment_arm_mm > 6.0:
        failures.append(f"L3 grasp wrench offset from cup COM: max={max_moment_arm_mm:.2f} mm > 6.0 mm")
    if max_noncontact_force > 0.05:
        failures.append(f"L3 phantom pinch force without contact: F_n={max_noncontact_force:.2f} N while gap > 8 mm")
    if max_table_slide_cmps > 1.5:
        failures.append(f"L3 ungrasped cup slides on table: {max_table_slide_cmps:.2f} cm/s > 1.5 cm/s")

    report = {
        "passed": len(failures) == 0,
        "failures": failures,
        "metrics": {
            "airborne_frames": airborne_frames,
            "max_lift_cm": round(max_lift_cm, 2),
            "transport_cm": round(transport_cm, 2),
            "min_cup_bottom_mm": round(min_cup_bottom_mm, 2),
            "link_err_mm": round(max(l1_err_mm, l2_err_mm), 2),
            "max_fn_N": round(max_fn, 2),
            "cup_peak_jerk": round(cup_peak_jerk, 2),
            "cup_rms_jerk": round(cup_rms_jerk, 2),
            "wrist_peak_jerk": round(wrist_peak_jerk, 2),
            "max_contact_gap_mm": round(max_contact_gap_mm, 2),
            "max_fric_util": round(max_fric_util, 3),
            "max_skyhook_mps2": round(max_skyhook_mps2, 4),
            "max_moment_arm_mm": round(max_moment_arm_mm, 2),
            "max_table_slide_cmps": round(max_table_slide_cmps, 2),
            "max_tilt_deg": round(max_tilt_deg, 2),
        },
    }
    if verbose:
        status = "PASS" if report["passed"] else "FAIL"
        m = report["metrics"]
        print(f"[{status}] {html_path.name}")
        print(f"  Task:      lift={m['max_lift_cm']}cm | transport={m['transport_cm']}cm | airborne={m['airborne_frames']}f | link_err={m['link_err_mm']}mm")
        print(f"  Smooth:    cup_jerk={m['cup_peak_jerk']} (rms {m['cup_rms_jerk']}) | wrist_jerk={m['wrist_peak_jerk']} m/s^3")
        print(f"  Newtonian: gap={m['max_contact_gap_mm']}mm | fric_util={m['max_fric_util']} (<=0.92) | F_n_max={m['max_fn_N']}N (<=12N) | skyhook={m['max_skyhook_mps2']} m/s^2")
        for f in failures:
            print(f"  - {f}")
    return report


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: verify_grasp.py <scene.html>", file=sys.stderr)
        sys.exit(2)
    rep = audit_scene(Path(sys.argv[1]), verbose=True)
    sys.exit(0 if rep["passed"] else 1)
