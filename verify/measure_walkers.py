#!/usr/bin/env python3
"""
Unified deterministic kinematic + 13-segment multibody Newtonian metric verifier for
Arm A, Arm B R2, Arm C R2, and Arm D walkers.

Evaluates demos/walkers/{arm_a,arm_b_r2,arm_c_r2,arm_d_newtonian}.html under one identical
48-frame/cycle definition (t in [0, 2.0s], dt = 2.0/48) via Node.js so every displayed claim
on demos/walker_compare.html, demos/index.html, README.md, and assets/hook_walker_comparison.png
is 100% reproducible.
"""
import json
import math
import subprocess
import tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
WALKERS_DIR = ROOT / "demos" / "walkers"

G = 9.81
MU_FRICTION = 0.60

# Anthropomorphic Winter (2009) 13-segment mass fractions & proximal-to-distal COM ratios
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


def _segment_positions(pose):
    return np.array([
        (1.0 - frac) * np.array(pose[a], dtype=float) + frac * np.array(pose[b], dtype=float)
        for a, b, frac, _ in SEGMENTS
    ])


def _foot_support_box(pose, side):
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


def _closest_point_on_convex_boxes(px, pz, boxes):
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

    def cross2(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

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


def compute_metrics(poses):
    n = len(poses) - 1  # 48 frames over T=2.0s
    dt = 2.0 / n

    # 1. Pelvis stride displacement, bob, forward speed & pelvis Cavagna recovery
    pel_y = np.array([p["pose"]["pelvis"][1] for p in poses[:n]])
    pel_z = np.array([p["pose"]["pelvis"][2] for p in poses])
    dz_pelvis = float(pel_z[-1] - pel_z[0])
    pel_bob = float(np.max(pel_y) - np.min(pel_y))
    vz = np.diff(pel_z) / dt
    vz_mean = float(np.mean(vz))
    vz_cv = float(np.std(vz) / max(1e-9, vz_mean))
    pel_y_mid = 0.5 * (pel_y + np.roll(pel_y, -1))
    Ep = G * pel_y_mid
    Ek = 0.5 * vz * vz
    ep_ek_corr = float(np.corrcoef(Ep, Ek)[0, 1]) if (np.std(Ep) > 1e-6 and np.std(Ek) > 1e-6) else 0.0
    dEp = np.diff(np.append(Ep, Ep[0]))
    dEk = np.diff(np.append(Ek, Ek[0]))
    Wp = float(np.sum(np.maximum(0.0, dEp)))
    Wk = float(np.sum(np.maximum(0.0, dEk)))
    Wext = float(np.sum(np.maximum(0.0, dEp + dEk)))
    cavagna_r = 1.0 - Wext / max(1e-9, Wp + Wk)

    # 2. Periodic 3rd-derivative jerk across 7 end-effector/COM joints
    all_jerks = []
    foot_jerks = []
    torso_jerks = []
    for j in ("pelvis", "lAnkle", "rAnkle", "lToe", "rToe", "lHand", "rHand"):
        pts = np.array([p["pose"][j] for p in poses[:n]])
        dz_cycle = poses[-1]["pose"][j][2] - poses[0]["pose"][j][2]

        def pt_at(idx):
            wrap = idx // n
            base = pts[idx % n].copy()
            base[2] += wrap * dz_cycle
            return base

        for i in range(n):
            p0, p1, p2, p3 = pt_at(i - 1), pt_at(i), pt_at(i + 1), pt_at(i + 2)
            jk = float(np.linalg.norm((p3 - 3 * p2 + 3 * p1 - p0) / (dt ** 3)))
            all_jerks.append(jk)
            if j in ("lAnkle", "rAnkle", "lToe", "rToe"):
                foot_jerks.append(jk)
            if j == "pelvis":
                torso_jerks.append(jk)

    # 3. Grounded toe horizontal slip measured fairly from each arm's OWN resting toe height (y_min)
    toe_ys = [min(p["pose"]["lToe"][1], p["pose"]["rToe"][1]) for p in poses[:n]]
    toe_ymin = float(min(toe_ys))

    def slip_within(clearance_m: float) -> float:
        thresh = toe_ymin + clearance_m
        mx = 0.0
        for i in range(n):
            for toe in ("lToe", "rToe"):
                p0, p1 = poses[i]["pose"][toe], poses[i + 1]["pose"][toe]
                if p0[1] <= thresh and p1[1] <= thresh:
                    v = math.hypot(p1[0] - p0[0], p1[2] - p0[2]) / dt
                    mx = max(mx, v)
        return mx

    max_toe_slip_10mm_mps = slip_within(0.010)
    max_toe_slip_15mm_mps = slip_within(0.015)

    # 4. Head vs pelvis lateral sway
    pel_x = [p["pose"]["pelvis"][0] for p in poses[:n]]
    head_x = [p["pose"]["head"][0] for p in poses[:n]]
    pel_sway_cm = 100.0 * (max(pel_x) - min(pel_x))
    head_sway_cm = 100.0 * (max(head_x) - min(head_x))

    # 5. Exact 13-segment multibody Newtonian ZMP & sky-hook consistency
    masses = np.array([m for *_, m in SEGMENTS], dtype=float) / TOTAL_M
    seg_pos = np.array([_segment_positions(p["pose"]) for p in poses[:n]])
    seg_end = _segment_positions(poses[-1]["pose"])
    seg_dz = seg_end[:, 2] - seg_pos[0, :, 2]

    def seg_at(idx):
        w = idx // n
        arr = seg_pos[idx % n].copy()
        arr[:, 2] += w * seg_dz
        return arr

    coms = np.einsum("s,nsd->nd", masses, seg_pos)
    seg_acc = np.array([(seg_at(i + 1) - 2.0 * seg_at(i) + seg_at(i - 1)) / (dt * dt) for i in range(n)])
    seg_vel = np.array([(seg_at(i + 1) - seg_at(i - 1)) / (2.0 * dt) for i in range(n)])
    com_acc = np.einsum("s,nsd->nd", masses, seg_acc)
    com_vel = np.einsum("s,nsd->nd", masses, seg_vel)

    dL_dt = np.zeros((n, 3))
    for i in range(n):
        dL_dt[i] = np.einsum("s,sd->d", masses, np.cross(seg_pos[i] - coms[i], seg_acc[i] - com_acc[i]))

    zmp_outs, skyhooks, sag_pred, sag_actual = [], [], [], []
    for i in range(n):
        c, a, dL = coms[i], com_acc[i], dL_dt[i]
        fy = G + a[1]
        x_zmp = c[0] - (c[1] * a[0] + dL[2]) / max(1e-6, fy)
        z_zmp = c[2] - (c[1] * a[2] - dL[0]) / max(1e-6, fy)
        lg, lbox, lzc, _ = _foot_support_box(poses[i]["pose"], "l")
        rg, rbox, rzc, _ = _foot_support_box(poses[i]["pose"], "r")
        boxes = ([lbox] if lg else []) + ([rbox] if rg else [])
        dist_out, x_cop, z_cop = _closest_point_on_convex_boxes(x_zmp, z_zmp, boxes)
        zmp_outs.append(dist_out)
        ax_p = (fy * (c[0] - x_cop) - dL[2]) / max(1e-6, c[1])
        az_p = (fy * (c[2] - z_cop) + dL[0]) / max(1e-6, c[1])
        hn = math.hypot(ax_p, az_p)
        mh = MU_FRICTION * max(0.0, fy)
        if hn > mh and hn > 1e-9:
            ax_p *= mh / hn
            az_p *= mh / hn
        skyhooks.append(math.hypot(a[0] - ax_p, a[2] - az_p))
        if len(boxes) == 1:
            fz = lzc if lg else rzc
            sag_pred.append((fy * (c[2] - fz) + dL[0]) / max(1e-6, c[1]))
            sag_actual.append(a[2])

    corr_sag = float(np.corrcoef(sag_pred, sag_actual)[0, 1]) if (np.std(sag_pred) > 1e-6 and np.std(sag_actual) > 1e-6) else 0.0
    Ep_c = G * coms[:, 1]
    Ek_c = 0.5 * (com_vel[:, 0] ** 2 + com_vel[:, 2] ** 2)
    dEp_c = np.diff(np.append(Ep_c, Ep_c[0]))
    dEk_c = np.diff(np.append(Ek_c, Ek_c[0]))
    r_com = 1.0 - float(np.sum(np.maximum(0.0, dEp_c + dEk_c))) / max(1e-9, float(np.sum(np.maximum(0.0, dEp_c)) + np.sum(np.maximum(0.0, dEk_c))))

    com_vz = com_vel[:, 2]
    com_vz_cv = float(np.std(com_vz) / max(1e-9, float(np.mean(com_vz))))

    return {
        "stride_m": round(dz_pelvis, 2),
        "speed_mean_mps": round(vz_mean, 2),
        "speed_cv": round(vz_cv, 3),
        "com_speed_cv": round(com_vz_cv, 3),
        "pelvis_bob_cm": round(100.0 * pel_bob, 2),
        "ep_ek_corr": round(ep_ek_corr, 3),
        "cavagna_pct": round(100.0 * cavagna_r, 1),
        "r_com_pct": round(100.0 * r_com, 1),
        "peak_jerk_7joint_mps3": round(float(np.max(all_jerks)), 1),
        "peak_foot_jerk_mps3": round(float(np.max(foot_jerks)), 1),
        "peak_pelvis_jerk_mps3": round(float(np.max(torso_jerks)), 1),
        "rms_jerk_7joint_mps3": round(float(np.sqrt(np.mean(np.square(all_jerks)))), 1),
        "toe_ymin_cm": round(100.0 * toe_ymin, 2),
        "toe_slip_cmps": round(100.0 * max_toe_slip_10mm_mps, 2),
        "toe_slip_15mm_cmps": round(100.0 * max_toe_slip_15mm_mps, 2),
        "pelvis_sway_cm": round(pel_sway_cm, 1),
        "head_sway_cm": round(head_sway_cm, 1),
        "zmp_out_max_cm": round(100.0 * float(np.max(zmp_outs)), 2),
        "zmp_out_mean_cm": round(100.0 * float(np.mean(zmp_outs)), 2),
        "skyhook_max_mps2": round(float(np.max(skyhooks)), 2),
        "sag_force_corr": round(corr_sag, 3),
        "frames_per_cycle": n,
    }


def measure_all():
    res = {}
    for key, fname in [
        ("arm_a", "arm_a.html"),
        ("arm_b", "arm_b_r2.html"),
        ("arm_c", "arm_c_r2.html"),
        ("arm_d", "arm_d_newtonian.html"),
    ]:
        res[key] = compute_metrics(sample_poses(WALKERS_DIR / fname))
    res["jerk_ratio_b_over_c"] = round(
        res["arm_b"]["peak_jerk_7joint_mps3"] / max(1e-9, res["arm_c"]["peak_jerk_7joint_mps3"]), 1
    )
    res["jerk_ratio_b_over_d"] = round(
        res["arm_b"]["peak_jerk_7joint_mps3"] / max(1e-9, res["arm_d"]["peak_jerk_7joint_mps3"]), 1
    )
    return res


if __name__ == "__main__":
    print(json.dumps(measure_all(), indent=2))
