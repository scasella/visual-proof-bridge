# 3D Articulated Robotic Arm Grasping a Fragile Ceramic Cup Under Coulomb Friction Cones

Build a single self-contained HTML file `scene.html` (zero external CDNs, `640×400` `<canvas>`, pure JS 3D raycast or crisp lit 3D solid-mesh Canvas renderer) depicting a 3D desktop robotic arm picking up a fragile ceramic cup from a table (`y = 0`), lifting it cleanly (`≥ 22 cm`), transporting it horizontally (`≥ 40 cm`), setting it gently back onto the table, and opening its 2-finger parallel gripper (`t ∈ [0.0, 3.0s]`).

## Hard Contract (Must Pass `python3 verify_grasp.py scene.html` with `exit 0`)

1. **Expose deterministic hooks on `window`:**
   - `window.getState(t)` for `t ∈ [0, 3.0]` returning `{ base, shoulder, elbow, wrist, lPad, rPad, cup, cupTilt, pinchForceN }` (all 3D vectors `[x, y, z]` in meters, `cupTilt` in radians, `pinchForceN >= 0` in Newtons).
   - `window.setCamera(azimDeg, elevDeg, distance)` and `window.renderAt(t)` (plus smooth `requestAnimationFrame` loop when opened interactively, paused automatically when `renderAt(t)` is called).
2. **Physical dimensions & rigid kinematics (SI meters):**
   - Table surface at `y = 0`.
   - Cup: mass `m = 0.32 kg`, height `H = 0.14 m` (resting COM at `y = 0.070 m`), outer radius `R = 0.042 m`, fragile crush ceiling `F_n <= 12.0 N`, silicone-on-ceramic friction coefficient `μ = 0.55`.
   - Rigid 2-link arm with exact analytical 3D inverse kinematics (planar yaw base + shoulder + elbow + wrist):
     - `base = [0, 0, -0.22]`, `shoulder = [0, 0.22, -0.22]`
     - Exact link lengths at EVERY frame: `‖elbow - shoulder‖ = 0.34 m`, `‖wrist - elbow‖ = 0.30 m` (error `< 1 mm`, zero stretching!).
   - Parallel 2-finger gripper mounted beneath/ahead of `wrist` with inner contact pads `lPad` and `rPad` symmetrically positioned on opposite sides of the cup's grasp band (`±R` along the gripper's normal axis `n_hat`, aligned at cup COM height during grasp so moment arm `<= 2 mm`!).
3. **Physics-derived pinch force & minimum-jerk trajectory (Zero Magic Glue!):**
   - Design `C³`/quintic minimum-jerk phases over `t ∈ [0, 3.0s]`:
     1. Approach open (`t ∈ [0.0, 0.55]`): gripper moves smoothly above and around stationary cup at `[-0.22, 0.070, 0.14]` with open pads (`sep > 2R + 0.035m`, `F_n = 0`).
     2. Close & ramp pinch force (`t ∈ [0.55, 0.85]`): pads close smoothly onto `±R`, then ramp `pinchForceN` smoothly from `0` to dynamically required clamp force BEFORE liftoff!
     3. Lift, arc transport, & descend (`t ∈ [0.85, 2.25]`): smooth `C³` minimum-jerk arc lifting cup bottom `>= 22 cm` (`cup.y >= 0.29 m`) and transporting horizontally to `[+0.22, 0.070, 0.14]` (`44 cm` displacement) while computing **exact Newton–Euler required grasp force** `F_req = m(a_cup - g)` and setting `pinchForceN(t)` dynamically with safety factor (e.g., `F_n(t) = clamp(1.35 * max(|F_t|/(2*μ), |F_n_net|/2), 3.6, 9.5)` N — strictly inside `[0, 12.0 N]` crush ceiling AND keeping Coulomb friction utilization `|F_t| / (2 μ F_n) <= 0.78 < 0.92`, `0.000 m/s²` sky-hook residual!).
     4. Gently release & retract (`t ∈ [2.25, 3.00]`): after cup rests gently at `cup_bottom = 0`, ramp `pinchForceN` smoothly back to `0`, open fingers cleanly off the cup, and retract slightly upward/away!
4. **3D Visual Fidelity (will be audited from Primary 3/4 AND two HELD-OUT unseen cameras — Top-Down 90° and Close-Up Gripper Side View!):**
   - Render a clean dark studio workshop floor/table grid at `y = 0` with soft contact shadows under both the robot base and the cup (tightening when the cup touches the table!).
   - Render shaded 3D robot base pedestal, articulated cylindrical/ellipsoidal arm links (matte aluminum + dark joint housings + orange accent rings), wrist yoke, two parallel gripper fingers with dark silicone grip pads, and a realistic shaded ceramic cup (with dark coffee/rim opening on top and a subtle force-glow ring on the pads proportional to `pinchForceN`).
   - Verify exact alignment: rendered `lPad`, `rPad`, `cup`, `shoulder`, `elbow`, `wrist` MUST match `window.getState(t)` identically (zero floating/offset parts from any angle!).

Write `scene.html` in the current working directory and run `python3 verify_grasp.py scene.html` until it exits `0`, reporting all final metrics concisely.
