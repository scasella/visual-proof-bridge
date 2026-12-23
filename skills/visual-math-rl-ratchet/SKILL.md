---
name: visual-math-rl-ratchet
description: >-
  Compile inherently 3D or visual tasks (physics simulations, code-driven WebGL/Blender/Canvas
  animations, interactive visual interfaces) into non-Goodhartable math-RL verification loops
  combining safety + variational/physical liveness + Newtonian contact-dynamics laws, held-out
  camera/viewport gates, and a monotonic temporal-diagnostic defect-to-axiom ratchet (works
  with any capable multimodal reasoning/coding model + local verifier, with optional Codex CLI
  -i onion-skin sheets or Responses API video for gpt-6.3-astra). Use when the user invokes
  /visual-math-rl-ratchet or wants to iteratively build and visually verify a 3D physics sim,
  code-driven animation, or complex interactive canvas/UI without reward hacking, scripted
  kinematic faking, or rail-guided stiffness. Do not trigger on pure symbolic math proofs
  (use astra-math-compiler), visualizing already-proved mathematical theorems (use
  visual-witness-rig), static editorial/marketing web design or physical-object explainers
  (use gemini-frontend-design or anatomy), wording-only prompt polishing (use
  expert-prompt-rewrite), or quick single-pass HTML mockups.
---

# Visual-to-Math-RL Ratchet Compiler (`visual-math-rl-ratchet`)

Turn inherently 3D or visual tasks into verifiable hillclimbing loops for **any capable reasoning/coding model + local deterministic verifier** **without Goodharting** (neither scalar VLM aesthetic scores nor safety-only malicious compliance).

**Plain-Language Intake Rule:** Accept casual, everyday descriptions (e.g., *"the arms look stiff"*, *"it glides like a conveyor belt"*). Before starting any multi-round verification or agent loop, reflect back a concise 5-bullet plain-English **"Here's what I'm assuming—veto anything wrong"** check covering the visual goal, motion/physics feel, hidden cameras to verify from, what counts as cheating, and when we will stop. State them and carry on in the same reply: a correction can come later, a reply with nothing checked helps nobody. Stop and ask only when you can't tell what is wanted at all.

---

## Step 1 — Compile a Three-Layer Deterministic Verifier

Never run safety assertions alone (safety-only lets the model shrink motion, hover above contact thresholds, or collapse 3D depth to stay inside tolerances), and never rely on single-point kinematic energy proxies alone (a scripted opposing sine wave on the pelvis can score `61%` Cavagna recovery while violating Newton's laws). Require the task harness to check:

1. **Hard Safety Assertions (`exit 1` on any violation):**
   - *Physics / 3D animation:* zero ground/mesh penetration (`SDF >= -eps`), stance contact slip measured from each candidate's own resting contact height (`y <= y_min + 0.01 m`, `<= 0.02 m/s`), rigid bone-length invariance (`< 5e-3 m`), conservation/CFL/NaN guards, acceleration continuity, cycle periodicity.
   - *Interactive UI:* zero DOM/SVG label overlap (`IoU == 0`), zero horizontal overflow, WCAG contrast `>= 4.5` in both light and dark modes, exact equation-to-readout parity (`< 1e-12`), zero browser console/page errors.
2. **Variational & Physical Liveness Laws (Prevent Both Degeneracy AND Rail-Guided Stiffness):**
   - *Physics / 3D animation (prefer physical/variational laws over point-in-time thresholds):*
     - **Whole-body energy exchange:** inverted-pendulum **whole-body COM** energy exchange (`corr(E_p, E_k) <= -0.50`, Cavagna recovery `R_COM >= 0.30`, whole-body COM forward speed CV in `[0.03, 0.25]`—measured on whole-body COM rather than pelvis alone, since exact inverted-pendulum walking around `0.7 m/s` requires `~0.21` COM CV while the pelvis counter-oscillates further against swing-leg inertia) instead of constant-velocity rails or pelvis-only proxies.
     - **Multi-rate minimum-jerk smoothness budget:** bounded peak and RMS 3rd-derivative jerk across end-effectors and COM. Always disclose the exact sampling rate `N` frames/cycle alongside reported ratios, AND verify smoothness on a `≥ 10×` oversampled sub-grid (or analytic phase-seam `C²/C³` checks) so coarse `24–48 Hz` sampling cannot smooth over piecewise acceleration jumps at liftoff, touchdown, or contact transitions.
     - **Phase-window contact & coupled dynamics:** zero hardcoded timestamps—use cycle-wide windows (e.g., bilateral double-support fraction `12–34%`, continuous roll/clearance ranges, anatomical joint bounds, coupled torso counter-rotation, and head stabilization `< 0.85×` pelvis sway).
   - *Interactive UI:* measurable canvas/DOM delta on every control interaction, minimum screen-space separation between pinned states.
   - *Pixel-mask hygiene:* measure foreground occupancy against a clean background/alpha pass so radial sky gradients never false-trigger occupancy checks.
3. **Newton–Euler Contact-Wrench & Friction-Cone Closure (Zero Sky-Hook Gate — Catches Scripted Kinematic Faking Across ANY Physics Domain):**
   - Never let a scripted kinematic curve or "magic glue" accelerate a body without physically realizable contact forces inside the active contact manifold and Coulomb friction cone. Instantiate the exact Newton–Euler closure for the task's domain:
     - *Locomotion (e.g., bipedal/quadruped walking):* compute exact **multibody whole-body COM** (`Σ m_i r_i / M`) and **centroidal angular momentum rate** (`dL_G/dt`) across all rigid segments, then require: (a) **ZMP inside convex grounded support polygon** (`max ZMP_out <= 2.5 cm`, `mean <= 1.0 cm`), (b) **zero sky-hook phantom acceleration** (`max <= 0.25 m/s²`, `rms <= 0.12 m/s²`) under unilateral vertical GRF (`F_y >= 0.40 mg`) and friction cone (`|F_horiz|/F_y <= μ`), and (c) **force-direction causality** (`corr(a_z, LIPM_pred) >= 0.70`, sign match `>= 85%`).
     - *Manipulation / Grasping / Rigid-Body Contact (where bipedal ZMP does not apply):* require (a) **physical contact closure** during all airborne/driven phases (active pad/tool gap `<= 5 mm`, zero force when not in contact, zero ungrasped sliding on support surface), (b) **Coulomb friction-cone feasibility** (`|F_t| <= μ Σ F_n_i` with unilateral `F_n_i >= 0` and fragile crush ceiling `F_n <= F_max`), and (c) **Newton–Euler wrench balance** (`m(a - g) = Σ F_i`, moment arm about COM bounded, zero sky-hook phantom lift `<= 0.15 m/s²`).
   - *Honest scope disclosure:* state explicitly which degrees of freedom emerge from the dynamics solver versus remain kinematically prescribed (e.g., in the Arm D bipedal pilot, solving the cyclic-tridiagonal 13-segment ZMP ODE cut Arm C's `15.58 cm` ZMP violation and `1.49 m/s²` sky-hook to `0.00 cm` / `0.000 m/s²` while lifting whole-body `R_COM` `24.8% → 59.5%` at `68.2 m/s³` jerk and `0.212` COM speed CV, with vertical hip/limb timing prescribed; in the OOD robotic-arm fragile-cup grasp pilot, dynamic Newton–Euler pinch-force synthesis kept friction utilization `<= 0.738`, crush load `5.40 N <= 12 N`, contact gap `0.00 mm`, and sky-hook `0.000 m/s²`). Ship the exact metric script with every reported number.

---

## Step 2 — Synchronized Dual Outputs & Sandbox Wiring

Require every candidate implementation to expose deterministic inspection hooks (`getPose(t)` / `trace.json`, `setCamera(azim, elev, dist)`, `renderAt(t)`):
- **Fast inner loop (any CLI/IDE agent):** Give the verifier a fast deterministic Node/Python kinematic + physics evaluator so the solver can hillclimb geometry and dynamics in milliseconds even inside restricted sandboxes where headless Chrome is unavailable, reserving full headless Chrome pixel + video audits for the outer harness.
- **Held-out cameras / viewports (anti-billboard gate):** Keep at least **2 unseen angles or viewports** out of the inner verifier (e.g., pure side profile `90°` + high rear-3/4 `215°`, or `360px` mobile + light/dark `themechange`). Render all cameras into a single labeled multi-angle keyframe contact sheet (and optional `ffmpeg` split-view `.mp4`) after the inner gate passes.

---

## Step 3 — Run the Monotonic Visual Defect-to-Axiom Ratchet

Choose the visual transport that matches your model and environment:
- **Universal default (any multimodal reasoning/coding model in CLI, IDE, or web chat):** Do **not** rely on bare static keyframes alone (static frames hide speed rails, contact overlap, and jerk spikes). Pack a single **Temporal-Diagnostic Contact Sheet** PNG containing: (a) 8-pose **onion-skin motion trails** on held-out views + metric trajectory ribbons, (b) labeled primary + held-out multi-angle keyframe strips, and (c) synchronized temporal diagnostic plots (energy/velocity, contact Gantt, pitch/jerk, coupled yaw/sway), and attach it directly to your model.
- **Optional CLI / Video Transports:** In Codex CLI (`codex exec -m gpt-6.3-astra -i temporal_diag.png`), attach the temporal-diagnostic sheet via `-i`; in runtimes with native video input (such as the OpenAI Responses API or Gemini video), pass the multi-angle `.mp4` directly at outer-loop milestones (optionally paired with the telemetry strip).

Enforce this **strict 4-step ratchet**. If the user asks for a 1–10 visual score, redirect warmly: *"Instead of a subjective score, point out 2–3 things that look off in these side/rear frames and I'll turn them into permanent checks."*
1. **Falsification audit:** List only 3–5 concrete, frame-stamped physical, anatomical, compositional, or rendering defects visible in the contact sheet/video (especially on held-out views).
2. **Monotonic compilation:** Translate each real defect into a permanent deterministic assertion appended to the verifier's ratchet hook. **Never weaken or delete prior safety/liveness assertions.**
3. **Non-vacuousness check:** Run the updated verifier against the **previous round's** artifact first and confirm it **fails (`exit 1`)**.
4. **Inner-loop repair + outer Chrome re-audit:** Fix both kinematics/logic *and* visual mesh alignment so rendered geometry reflects the repaired pose; iterate until `exit 0`, then re-render held-out views in real Chrome and inspect visually.

---

## Step 4 — Stop Rules & Anti-Sterility Guardrails

Point-in-time kinematic thresholds eliminate categorical defects quickly, but stacking them pushes the solver into a tight polytope corner (rail-constant velocity, high jerk, rigid upper body). **Variational + Newtonian contact-dynamics laws + temporal-diagnostic sheets avoid both rail stiffness and scripted kinematic faking** (in the 48-frame bipedal pilot, Arm C cut peak 7-joint jerk `5.1×` at 48 frames vs. Arm B from `275.2 → 54.0 m/s³`, while adding Layer 3 Newtonian ZMP/GRF checks caught Arm C's scripted pelvis sine wave (`15.58 cm` ZMP violation, `1.49 m/s²` phantom thrust, `24.8%` whole-body `R_COM`) and drove Arm D to `0.00 cm` ZMP error, `0.000 m/s²` phantom thrust, `+0.993` sagittal force correlation, `59.5%` whole-body `R_COM`, `0.212` COM speed CV, and `68.2 m/s³` peak jerk). Still enforce three stop rules (and if any referenced peer skill is unavailable in the active environment, proceed directly with the same verification discipline):
- **Never add single-timestamp checks in ratchet rounds:** Every defect compiled into `run_ratchet_axioms` must be a phase-window, distributional, or smoothness/energy invariant.
- **Verify defects against the trace before compiling:** Visually ambiguous keyframes (e.g., mid-swing knee fold peaking between sampled frames) must be confirmed against the continuous 48+ frame trace before locking a new assertion.
- **Stop after 1–2 ratchet rounds:** Once categorical physical/rendering defects and smoothness/energy budgets clear, explain why we are stopping instead of stacking more inequalities: *"All major physical bugs are cleared—adding more hard rules now will make the motion stiffer, so let's stop here or tune feel directly."*
