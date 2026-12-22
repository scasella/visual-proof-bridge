# Task: Upgrade `scene.html` From Scripted Sine Wave (Arm C) to Dynamically Consistent Newtonian Walking (Arm D)

You are in `verify/arm_d_pilot/`.
- `scene.html` currently holds Arm C R2 (a clean articulated 3D walker that passed kinematic smoothness and pelvis-only energy checks by scripting a hand-tuned opposing sine wave on `pelvis.z`).
- `verify_arm_d.py` is the **authoritative, read-only verifier** (do NOT edit `verify_arm_d.py`). It adds exact multibody Newton-Euler contact-dynamics & Zero-Moment-Point (ZMP) checks (`D0–D4`) on top of all safety, smoothness, foot-roll, and upper-body checks.

## Why Arm C Fails `verify_arm_d.py`
Run `python3 verify_arm_d.py scene.html` first. You will see Arm C fails all 7 Newtonian checks:
- `ZMP_out max = 15.58 cm` outside the grounded sole (`mean = 5.05 cm`),
- `sky-hook phantom accel = 1.494 m/s^2` (`rms = 0.693 m/s^2`),
- `sag_corr = +0.412` (`sign match = 75.0%`),
- `Whole-body COM Cavagna R = 24.8%` (`< 30%`).

## Your Objective
Modify ONLY `scene.html` so that:
1. **True Newtonian Contact-Dynamics Closure (Zero Scripted COM Sine):**
   - Replace the hand-scripted `pelvis.x` and `pelvis.z` sinusoids with a **self-contained periodic forward-dynamics / LIPM+multibody solver** initialized once at load time (precomputing a smooth periodic trajectory over the 2.0s cycle, interpolated smoothly via periodic cubic/Fourier or ODE integration inside `getPose(t)`):
     - Define a smooth, continuous Center-of-Pressure trajectory `(x_CoP(t), z_CoP(t))` that travels strictly inside the grounded sole polygon from heel to toe during single stance and transfers smoothly between feet during double support.
     - Integrate / solve the exact periodic Newtonian ODE
       $$\ddot{c}_x = \frac{(g + \ddot{c}_y)(c_x - x_{\mathrm{CoP}}) - \dot{L}_{G,z}/M}{c_y}, \qquad \ddot{c}_z = \frac{(g + \ddot{c}_y)(c_z - z_{\mathrm{CoP}}) + \dot{L}_{G,x}/M}{c_y}$$
       (using 2–4 fixed-point multibody iterations over the periodic cycle so that the **actual whole-body COM + centroidal angular momentum rate** `dL_G/dt` of the full articulated robot — pelvis, chest, head, swinging thighs/shanks/feet/arms — satisfies Newton-Euler balance with `ZMP` strictly inside the grounded sole polygon!).
   - Keep realistic **inverted-pendulum COM vaulting**: hip/COM rises smoothly over single-stance mid-vault (slowing down naturally as `c_z < z_CoP`, accelerating naturally as `c_z > z_CoP`, unweighting vertically at peak `F_y < mg`, loading during double-support trough `F_y > mg`) so whole-body `R_COM >= 35%` (ideally `40–60%`) emerges directly from real stance-foot contact forces!
2. **Preserve Smoothness, Aesthetics & Visual Integrity:**
   - Keep the exact canvas size `640x400`, exact inspection API (`window.getPose(t)`, `window.setCamera(azimDeg, elevDeg, dist)`, `window.renderAt(t)`), and clean raycasted robot rendering (zero NaNs, no over-stretched knees, natural arm swing, clean heel-to-toe foot roll, zero grounded toe slip, steady head stabilization, and low jerk `peak_jerk <= 95 m/s^3` if achievable while staying comfortably `<= 135 m/s^3`).
   - Do **not** modify `verify_arm_d.py`.
3. **Iterate Until `python3 verify_arm_d.py scene.html` Exits 0:**
   - Run `python3 verify_arm_d.py scene.html` after edits and inspect every metric.
   - Report the final `verify_arm_d.py` metrics table and briefly explain the forward-dynamics/ZMP formulation you implemented.
