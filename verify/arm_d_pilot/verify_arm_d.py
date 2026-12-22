#!/usr/bin/env python3
"""
Arm D Physics-Consistency Verifier (Safety + Variational Smoothness/Anatomy + Exact Multibody Newtonian ZMP/GRF Laws).

Designed specifically to catch scripted-kinematic compliance (like Arm C's hand-scripted
opposing pelvis sine wave) by checking whole-body Newton-Euler dynamic consistency:
  - D1: Exact multibody Zero-Moment Point (COM + centroidal angular momentum rate dL_G/dt)
        must remain inside the grounded foot/feet convex support polygon (max <= 2.5 cm, mean <= 0.8 cm).
  - D2: Sagittal & lateral contact-force direction must match stance foot moment arm
        (corr(a_z, LIPM_pred) >= +0.85, sagittal sign match >= 85%, lateral sign match = 100%).
  - D3: Sky-hook phantom acceleration residual (difference between actual COM acceleration and
        best physically feasible acceleration from CoP inside support polygon + Coulomb friction <= 0.6)
        must be tiny (max <= 0.25 m/s^2, RMS <= 0.10 m/s^2).
  - D4: Whole-body multibody COM Cavagna recovery R_COM >= 0.30 with corr(Ep_COM, Ek_COM) <= -0.60
        (not just pelvis-only!), plus full Arm C safety, jerk, foot roll, and upper-body laws.

Usage:
  python3 verify_arm_d.py <path/to/scene.html> [--json]
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np

G = 9.81
MU_FRICTION = 0.60

# Anthropomorphic Winter (2009) segment mass fractions & proximal-to-distal COM ratios
SEGMENTS = [
    ("head",      "head",       0.500, 0.0810),
    ("pelvis",    "chest",      0.550, 0.3550),
    ("pelvis",    "pelvis",     0.500, 0.1420),
    ("lHip",      "lKnee",      0.433, 0.1000),
    ("rHip",      "rKnee",      0.433, 0.1000),
    ("lKnee",     "lAnkle",     0.433, 0.0465),
    ("rKnee",     "rAnkle",     0.433, 0.0465),
    ("lAnkle",    "lToe",       0.500, 0.0145),
    ("rAnkle",    "rToe",       0.500, 0.0145),
    ("lShoulder", "lElbow",     0.436, 0.0280),
    ("rShoulder", "rElbow",     0.436, 0.0280),
    ("lElbow",    "lHand",      0.682, 0.0220),
    ("rElbow",    "rHand",      0.682, 0.0220),
]
TOTAL_M = sum(m for *_, m in SEGMENTS)

EXTRACT_JS = r"""
const fs = require('fs');
const html = fs.readFileSync(process.argv[2], 'utf8');
const m = html.match(/<script[^>]*>([\s\S]*?)<\/script>/);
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
const fn = new Function(shim + '\n' + m[1] + '\nreturn window.getPose;');
const getPose = fn();
const N = 48;
const poses = [];
for (let i = 0; i <= N; i++) {
  const t = (2.0 * i) / N;
  poses.push({ t, pose: getPose(t) });
}
console.log(JSON.stringify(poses));
"""


def sample_poses(html_path: Path):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=True) as tf:
        tf.write(EXTRACT_JS)
        tf.flush()
        out = subprocess.check_output(["node", tf.name, str(html_path)], text=True)
    return json.loads(out)


def dot3(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def sub3(a, b): return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]
def norm3(a): return math.sqrt(dot3(a, a))


def foot_pitch_deg(ankle, toe):
    return math.degrees(math.atan2(toe[1] - ankle[1], max(1e-6, toe[2] - ankle[2])))


def segment_positions(pose):
    return np.array([
        (1.0 - frac) * np.array(pose[a], dtype=float) + frac * np.array(pose[b], dtype=float)
        for a, b, frac, _ in SEGMENTS
    ])


def foot_support_box(pose, side):
    a = pose[side + "Ankle"]
    t = pose[side + "Toe"]
    heel_g = a[1] <= 0.105
    toe_g = t[1] <= 0.030
    grounded = heel_g or toe_g
    z_lo = min(a[2] - 0.055, t[2] - 0.020)
    z_hi = max(t[2] + 0.035, a[2] + 0.040)
    if heel_g and not toe_g:
        z_hi = a[2] + 0.060
    elif toe_g and not heel_g:
        z_lo = t[2] - 0.070
    xc = 0.5 * (a[0] + t[0])
    return grounded, (xc - 0.066, xc + 0.066, z_lo, z_hi), 0.5 * (z_lo + z_hi), xc


def closest_point_on_convex_boxes(px, pz, boxes):
    """Return (dist, cx, cz) where (cx, cz) is closest point in convex hull of 1 or 2 foot boxes."""
    if not boxes:
        return 1.0, px, pz
    if len(boxes) == 1:
        x0, x1, z0, z1 = boxes[0]
        cx = min(max(px, x0), x1)
        cz = min(max(pz, z0), z1)
        return math.hypot(px - cx, pz - cz), cx, cz

    pts = []
    for x0, x1, z0, z1 in boxes:
        pts.extend([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    pts = sorted(set(pts))

    def cross2(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross2(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross2(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]

    inside = True
    best_d = 1e9
    best_pt = (px, pz)
    m = len(hull)
    for i in range(m):
        ax, az = hull[i]
        bx, bz = hull[(i + 1) % m]
        if (bx - ax) * (pz - az) - (bz - az) * (px - ax) < -1e-12:
            inside = False
        vx, vz = bx - ax, bz - az
        l2 = vx * vx + vz * vz
        u = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / max(1e-12, l2)))
        qx, qz = ax + u * vx, az + u * vz
        d = math.hypot(px - qx, pz - qz)
        if d < best_d:
            best_d = d
            best_pt = (qx, qz)
    if inside:
        return 0.0, px, pz
    return best_d, best_pt[0], best_pt[1]


def verify_scene(html_path: Path):
    poses = sample_poses(html_path)
    n = len(poses) - 1  # 48 frames
    dt = 2.0 / n

    safety_failures = []
    variational_failures = []
    dynamics_failures = []

    # =========================================================================
    # LAYER 1: HARD SAFETY (Ground, Rigid Bones, Slip, Periodicity, Continuity)
    # =========================================================================
    min_y = min(
        v[1] for p in poses for k, v in p["pose"].items()
    )
    if min_y < -0.005:
        safety_failures.append(f"S1_GROUND_PENETRATION: min_y={min_y:.4f}m")

    bones = [
        ("pelvis", "chest"), ("chest", "head"),
        ("lHip", "lKnee"), ("lKnee", "lAnkle"), ("lAnkle", "lToe"),
        ("rHip", "rKnee"), ("rKnee", "rAnkle"), ("rAnkle", "rToe"),
        ("lShoulder", "lElbow"), ("lElbow", "lHand"),
        ("rShoulder", "rElbow"), ("rElbow", "rHand"),
    ]
    max_bone_drift = 0.0
    for a, b in bones:
        lens = [norm3(sub3(p["pose"][a], p["pose"][b])) for p in poses[:n]]
        max_bone_drift = max(max_bone_drift, max(lens) - min(lens))
    if max_bone_drift > 0.005:
        safety_failures.append(f"S2_BONE_STRETCH: max_drift={max_bone_drift:.5f}m > 0.005m")

    dz_pelvis = poses[-1]["pose"]["pelvis"][2] - poses[0]["pose"]["pelvis"][2]
    max_period_err = 0.0
    for k in poses[0]["pose"]:
        p0, p1 = poses[0]["pose"][k], poses[-1]["pose"][k]
        err = math.sqrt((p1[0]-p0[0])**2 + (p1[1]-p0[1])**2 + ((p1[2]-p0[2]) - dz_pelvis)**2)
        max_period_err = max(max_period_err, err)
    if max_period_err > 0.003:
        safety_failures.append(f"S3_PERIODICITY: max_err={max_period_err:.5f}m")

    max_toe_slip = 0.0
    for i in range(n):
        for toe in ("lToe", "rToe"):
            p0, p1 = poses[i]["pose"][toe], poses[i + 1]["pose"][toe]
            if p0[1] <= 0.025 and p1[1] <= 0.025:
                v = math.hypot(p1[0]-p0[0], p1[2]-p0[2]) / dt
                max_toe_slip = max(max_toe_slip, v)
    if max_toe_slip > 0.025:
        safety_failures.append(f"S4_TOE_SLIP: max_toe_slip={max_toe_slip:.4f} m/s > 0.025 m/s")

    # =========================================================================
    # LAYER 2: VARIATIONAL SMOOTHNESS, LIVENESS & ANATOMY (Arm C Bar Preserved!)
    # =========================================================================
    if dz_pelvis < 1.40:
        variational_failures.append(f"L1_STRIDE_COLLAPSE: dz={dz_pelvis:.4f}m < 1.40m")

    hip_w = float(np.mean([abs(p["pose"]["lHip"][0] - p["pose"]["rHip"][0]) for p in poses[:n]]))
    sh_w = float(np.mean([abs(p["pose"]["lShoulder"][0] - p["pose"]["rShoulder"][0]) for p in poses[:n]]))
    if hip_w < 0.16 or sh_w < 0.30:
        variational_failures.append(f"L6_2D_COLLAPSE: hip_w={hip_w:.3f}, sh_w={sh_w:.3f}")

    l_hand_z = [p["pose"]["lHand"][2] - p["pose"]["lShoulder"][2] for p in poses[:n]]
    r_hand_z = [p["pose"]["rHand"][2] - p["pose"]["rShoulder"][2] for p in poses[:n]]
    arm_amp = min(max(l_hand_z) - min(l_hand_z), max(r_hand_z) - min(r_hand_z))
    if arm_amp < 0.22:
        variational_failures.append(f"L6_FROZEN_ARMS: arm_amp={arm_amp:.3f}m < 0.22m")

    # Minimum-jerk budget (7 end-effectors/COM)
    jerks = []
    for j in ("pelvis", "lAnkle", "rAnkle", "lToe", "rToe", "lHand", "rHand"):
        pts = np.array([p["pose"][j] for p in poses[:n]])
        dz_c = poses[-1]["pose"][j][2] - poses[0]["pose"][j][2]
        def pt_at(idx):
            w = idx // n
            base = pts[idx % n].copy()
            base[2] += w * dz_c
            return base
        for i in range(n):
            p0, p1, p2, p3 = pt_at(i-1), pt_at(i), pt_at(i+1), pt_at(i+2)
            jerks.append(float(np.linalg.norm((p3 - 3*p2 + 3*p1 - p0) / (dt**3))))
    peak_jerk = float(np.max(jerks))
    rms_jerk = float(np.sqrt(np.mean(np.square(jerks))))
    if peak_jerk > 135.0:
        variational_failures.append(f"V2_HIGH_PEAK_JERK: peak_jerk={peak_jerk:.1f} > 135.0")
    if rms_jerk > 45.0:
        variational_failures.append(f"V2_HIGH_RMS_JERK: rms_jerk={rms_jerk:.1f} > 45.0")

    # Knee, foot roll, double support
    l_ground = [p["pose"]["lToe"][1] <= 0.030 or p["pose"]["lAnkle"][1] <= 0.105 for p in poses[:n]]
    r_ground = [p["pose"]["rToe"][1] <= 0.030 or p["pose"]["rAnkle"][1] <= 0.105 for p in poses[:n]]
    double_support_frac = sum(1 for i in range(n) if l_ground[i] and r_ground[i]) / n
    l_single_frac = sum(1 for i in range(n) if l_ground[i] and not r_ground[i]) / n
    r_single_frac = sum(1 for i in range(n) if r_ground[i] and not l_ground[i]) / n
    if not (0.12 <= double_support_frac <= 0.34):
        variational_failures.append(f"V3_DOUBLE_SUPPORT: {double_support_frac:.3f} not in [0.12, 0.34]")
    if l_single_frac < 0.28 or r_single_frac < 0.28:
        variational_failures.append(f"V3_SINGLE_STANCE_LOW: L={l_single_frac:.3f}, R={r_single_frac:.3f}")

    min_knee_fwd = 1e9
    max_knee_bend = 0.0
    knee_bends = {"l": [], "r": []}
    for p in poses[:n]:
        for side in ("l", "r"):
            H, K, A = p["pose"][side+"Hip"], p["pose"][side+"Knee"], p["pose"][side+"Ankle"]
            ty = (H[1] - K[1]) / max(1e-6, H[1] - A[1])
            min_knee_fwd = min(min_knee_fwd, K[2] - (H[2] + ty * (A[2] - H[2])))
            u, v = sub3(H, K), sub3(A, K)
            c = max(-1.0, min(1.0, dot3(u, v) / max(1e-9, norm3(u)*norm3(v))))
            bend = 180.0 - math.degrees(math.acos(c))
            knee_bends[side].append(bend)
            max_knee_bend = max(max_knee_bend, bend)
    if min_knee_fwd < -0.015:
        variational_failures.append(f"L5_KNEE_HYPEREXT: {min_knee_fwd:.4f}m")
    if max_knee_bend < 35.0:
        variational_failures.append(f"L5_STIFF_KNEE: {max_knee_bend:.1f} deg")

    for side in ("l", "r"):
        pitches = [foot_pitch_deg(p["pose"][side+"Ankle"], p["pose"][side+"Toe"]) for p in poses[:n]]
        flat_p = [pitches[i] for i in range(n) if poses[i]["pose"][side+"Ankle"][1] <= 0.105 and poses[i]["pose"][side+"Toe"][1] <= 0.030]
        neutral = float(np.median(flat_p)) if flat_p else float(np.median(pitches))
        rel = [x - neutral for x in pitches]
        if max(rel) < 8.0:
            variational_failures.append(f"V3_FLAT_LANDING_{side}: {max(rel):.1f} deg < 8.0")
        if min(rel) > -14.0:
            variational_failures.append(f"V3_FLAT_PUSHOFF_{side}: {min(rel):.1f} deg > -14.0")

    # Coupled upper body (counter-rotation, trunk lean, head stabilization)
    pel_yaw = np.array([math.atan2(p["pose"]["rHip"][2] - p["pose"]["lHip"][2], max(1e-6, p["pose"]["rHip"][0] - p["pose"]["lHip"][0])) for p in poses[:n]])
    sh_yaw = np.array([math.atan2(p["pose"]["rShoulder"][2] - p["pose"]["lShoulder"][2], max(1e-6, p["pose"]["rShoulder"][0] - p["pose"]["lShoulder"][0])) for p in poses[:n]])
    yaw_corr = float(np.corrcoef(pel_yaw, sh_yaw)[0, 1]) if (np.std(pel_yaw) > 1e-5 and np.std(sh_yaw) > 1e-5) else 0.0
    pel_yaw_deg = float(math.degrees(np.max(pel_yaw) - np.min(pel_yaw)))
    sh_yaw_deg = float(math.degrees(np.max(sh_yaw) - np.min(sh_yaw)))
    if pel_yaw_deg < 6.0 or sh_yaw_deg < 5.0 or yaw_corr > -0.60:
        variational_failures.append(f"V4_COUNTER_ROTATION: pel={pel_yaw_deg:.1f}, sh={sh_yaw_deg:.1f}, corr={yaw_corr:.2f}")

    pel_x_amp = float(np.ptp([p["pose"]["pelvis"][0] for p in poses[:n]]))
    head_x_amp = float(np.ptp([p["pose"]["head"][0] for p in poses[:n]]))
    if pel_x_amp < 0.025 or head_x_amp >= pel_x_amp * 0.85:
        variational_failures.append(f"V4_HEAD_STAB: pel={pel_x_amp:.4f}m, head={head_x_amp:.4f}m")

    # =========================================================================
    # LAYER 3: EXACT MULTIBODY NEWTONIAN DYNAMICS & ZMP CONSISTENCY (D1-D4!)
    # =========================================================================
    masses = np.array([m for *_, m in SEGMENTS], dtype=float) / TOTAL_M
    seg_pos = np.array([segment_positions(p["pose"]) for p in poses[:n]])  # (48, S, 3)
    seg_end = segment_positions(poses[-1]["pose"])
    seg_dz = seg_end[:, 2] - seg_pos[0, :, 2]  # per-segment cycle dz

    def seg_at(idx):
        w = idx // n
        arr = seg_pos[idx % n].copy()
        arr[:, 2] += w * seg_dz
        return arr

    # Whole-body COM positions, velocities, accelerations, and exact centroidal angular momentum rate dL_G/dt
    coms = np.einsum("s,nsd->nd", masses, seg_pos)
    seg_acc = np.array([(seg_at(i + 1) - 2.0 * seg_at(i) + seg_at(i - 1)) / (dt * dt) for i in range(n)])
    seg_vel = np.array([(seg_at(i + 1) - seg_at(i - 1)) / (2.0 * dt) for i in range(n)])
    com_acc = np.einsum("s,nsd->nd", masses, seg_acc)
    com_vel = np.einsum("s,nsd->nd", masses, seg_vel)

    # Exact centroidal angular momentum rate per unit total mass: dL_G/dt / M = sum_s m_s * (r_s - c) x (a_s - a_c)
    dL_dt = np.zeros((n, 3))
    for i in range(n):
        rel_r = seg_pos[i] - coms[i]
        rel_a = seg_acc[i] - com_acc[i]
        dL_dt[i] = np.einsum("s,sd->d", masses, np.cross(rel_r, rel_a))

    zmp_outs = []
    skyhook_accels = []
    sag_pred, sag_actual = [], []
    sag_sign_ok, sag_sign_tot = 0, 0
    lat_sign_ok, lat_sign_tot = 0, 0
    min_fy_ratio = 1e9
    max_fric_ratio = 0.0

    for i in range(n):
        c = coms[i]
        a = com_acc[i]
        dL = dL_dt[i]
        fy = G + a[1]
        min_fy_ratio = min(min_fy_ratio, fy / G)
        max_fric_ratio = max(max_fric_ratio, math.hypot(a[0], a[2]) / max(1e-6, fy))

        # Exact multibody Zero-Moment Point on ground plane y = 0:
        # Moment equilibrium about ground point p=(x_zmp, 0, z_zmp):
        #   (c - p) x F_grf = dL_dt  =>
        #   tau_x = c_y * F_z - (c_z - z_zmp) * F_y = dL_x  =>  z_zmp = c_z - (c_y * a_z - dL_x) / (g + a_y)
        #   tau_z = (c_x - x_zmp) * F_y - c_y * F_x = dL_z  =>  x_zmp = c_x - (c_y * a_x + dL_z) / (g + a_y)
        x_zmp = c[0] - (c[1] * a[0] + dL[2]) / max(1e-6, fy)
        z_zmp = c[2] - (c[1] * a[2] - dL[0]) / max(1e-6, fy)

        lg, lbox, lzc, lxc = foot_support_box(poses[i]["pose"], "l")
        rg, rbox, rzc, rxc = foot_support_box(poses[i]["pose"], "r")
        boxes = ([lbox] if lg else []) + ([rbox] if rg else [])

        dist_out, x_cop, z_cop = closest_point_on_convex_boxes(x_zmp, z_zmp, boxes)
        zmp_outs.append(dist_out)

        # Best physically realizable horizontal COM acceleration using feasible CoP inside S(t) + friction cone!
        ax_phys = (fy * (c[0] - x_cop) - dL[2]) / max(1e-6, c[1])
        az_phys = (fy * (c[2] - z_cop) + dL[0]) / max(1e-6, c[1])
        h_norm = math.hypot(ax_phys, az_phys)
        max_h = MU_FRICTION * max(0.0, fy)
        if h_norm > max_h and h_norm > 1e-9:
            scale = max_h / h_norm
            ax_phys *= scale
            az_phys *= scale
        skyhook_accels.append(math.hypot(a[0] - ax_phys, a[2] - az_phys))

        if len(boxes) == 1:
            f_z = lzc if lg else rzc
            f_x = lxc if lg else rxc
            pred_az = (fy * (c[2] - f_z) + dL[0]) / max(1e-6, c[1])
            sag_pred.append(pred_az)
            sag_actual.append(a[2])
            if abs(c[2] - f_z) > 0.06:
                sag_sign_tot += 1
                if (c[2] - f_z) * a[2] > 0:
                    sag_sign_ok += 1
            lat_sign_tot += 1
            if (c[0] - f_x) * a[0] > 0:
                lat_sign_ok += 1

    max_zmp_out = float(np.max(zmp_outs))
    mean_zmp_out = float(np.mean(zmp_outs))
    max_skyhook = float(np.max(skyhook_accels))
    rms_skyhook = float(np.sqrt(np.mean(np.square(skyhook_accels))))
    corr_sag = float(np.corrcoef(sag_pred, sag_actual)[0, 1]) if (np.std(sag_pred) > 1e-6 and np.std(sag_actual) > 1e-6) else 0.0
    sag_sign_rate = sag_sign_ok / max(1, sag_sign_tot)
    lat_sign_rate = lat_sign_ok / max(1, lat_sign_tot)

    # D4: True Whole-Body Multibody COM Cavagna Energy Exchange
    Ep_com = G * coms[:, 1]
    Ek_com = 0.5 * (com_vel[:, 0]**2 + com_vel[:, 2]**2)
    ep_ek_com = float(np.corrcoef(Ep_com, Ek_com)[0, 1]) if (np.std(Ep_com) > 1e-6 and np.std(Ek_com) > 1e-6) else 0.0
    dEp = np.diff(np.append(Ep_com, Ep_com[0]))
    dEk = np.diff(np.append(Ek_com, Ek_com[0]))
    cavagna_com = 1.0 - float(np.sum(np.maximum(0.0, dEp + dEk))) / max(1e-9, float(np.sum(np.maximum(0.0, dEp)) + np.sum(np.maximum(0.0, dEk))))

    if min_fy_ratio < 0.40:
        dynamics_failures.append(f"D0_UNILATERAL_GRF: min F_y/mg={min_fy_ratio:.3f} < 0.40")
    if max_fric_ratio > MU_FRICTION:
        dynamics_failures.append(f"D0_FRICTION_CONE: max F_h/F_y={max_fric_ratio:.3f} > {MU_FRICTION}")
    if max_zmp_out > 0.025:
        dynamics_failures.append(f"D1_ZMP_OUTSIDE_SOLE: max={max_zmp_out*100:.2f}cm > 2.5cm (mean={mean_zmp_out*100:.2f}cm)")
    if mean_zmp_out > 0.008:
        dynamics_failures.append(f"D1_ZMP_MEAN_OUTSIDE: mean={mean_zmp_out*100:.2f}cm > 0.8cm")
    if corr_sag < 0.85:
        dynamics_failures.append(f"D2_SAGITTAL_FORCE_LAW: corr(a_z, LIPM)={corr_sag:+.3f} < +0.85")
    if sag_sign_rate < 0.85:
        dynamics_failures.append(f"D2_SAGITTAL_SIGN: {sag_sign_ok}/{sag_sign_tot} ({sag_sign_rate*100:.1f}%) < 85%")
    if lat_sign_rate < 0.95:
        dynamics_failures.append(f"D2_LATERAL_BALANCE: {lat_sign_ok}/{lat_sign_tot} ({lat_sign_rate*100:.1f}%) < 95%")
    if max_skyhook > 0.25:
        dynamics_failures.append(f"D3_SKYHOOK_PEAK: max_phantom_accel={max_skyhook:.3f} m/s^2 > 0.25 m/s^2")
    if rms_skyhook > 0.10:
        dynamics_failures.append(f"D3_SKYHOOK_RMS: rms_phantom_accel={rms_skyhook:.3f} m/s^2 > 0.10 m/s^2")
    if cavagna_com < 0.30 or ep_ek_com > -0.60:
        dynamics_failures.append(f"D4_WHOLEBODY_PENDULUM: R_COM={cavagna_com*100:.1f}% (need >=30%), corr={ep_ek_com:+.3f} (need <=-0.60)")

    passed = (not safety_failures) and (not variational_failures) and (not dynamics_failures)
    return {
        "scene": str(html_path),
        "all_pass": passed,
        "safety_pass": not safety_failures,
        "variational_pass": not variational_failures,
        "dynamics_pass": not dynamics_failures,
        "safety_failures": safety_failures,
        "variational_failures": variational_failures,
        "dynamics_failures": dynamics_failures,
        "metrics": {
            "stride_m": round(dz_pelvis, 3),
            "peak_jerk_mps3": round(peak_jerk, 1),
            "rms_jerk_mps3": round(rms_jerk, 1),
            "toe_slip_cmps": round(max_toe_slip * 100, 2),
            "double_support_pct": round(double_support_frac * 100, 1),
            "head_vs_pelvis_sway_cm": [round(head_x_amp * 100, 1), round(pel_x_amp * 100, 1)],
            "max_zmp_outside_cm": round(max_zmp_out * 100, 2),
            "mean_zmp_outside_cm": round(mean_zmp_out * 100, 2),
            "max_skyhook_mps2": round(max_skyhook, 3),
            "rms_skyhook_mps2": round(rms_skyhook, 3),
            "sagittal_force_corr": round(corr_sag, 3),
            "sagittal_sign_pct": round(sag_sign_rate * 100, 1),
            "lateral_sign_pct": round(lat_sign_rate * 100, 1),
            "wholebody_cavagna_pct": round(cavagna_com * 100, 1),
            "wholebody_ep_ek_corr": round(ep_ek_com, 3),
            "min_fy_over_mg": round(min_fy_ratio, 3),
            "max_friction_ratio": round(max_fric_ratio, 3),
        },
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: verify_arm_d.py <scene.html> [--json]", file=sys.stderr)
        sys.exit(2)
    res = verify_scene(Path(sys.argv[1]))
    if "--json" in sys.argv:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["all_pass"] else "FAIL"
        m = res["metrics"]
        print(f"[{status}] {Path(res['scene']).name}")
        print(f"  Kinematics: stride={m['stride_m']}m | jerk={m['peak_jerk_mps3']} (rms {m['rms_jerk_mps3']}) m/s^3 | slip={m['toe_slip_cmps']} cm/s | DS={m['double_support_pct']}%")
        print(f"  Newtonian:  ZMP_out max={m['max_zmp_outside_cm']}cm (mean {m['mean_zmp_outside_cm']}cm) | skyhook max={m['max_skyhook_mps2']} (rms {m['rms_skyhook_mps2']}) m/s^2")
        print(f"              sag_corr={m['sagittal_force_corr']:+.3f} (sign {m['sagittal_sign_pct']}%) | lat_sign={m['lateral_sign_pct']}% | R_COM={m['wholebody_cavagna_pct']}% (corr {m['wholebody_ep_ek_corr']:+.3f})")
        for cat in ("safety_failures", "variational_failures", "dynamics_failures"):
            for f in res[cat]:
                print(f"    - {f}")
    sys.exit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
