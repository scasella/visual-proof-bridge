---
name: visual-witness-rig
description: >-
  Compile machine-verified mathematical proofs, sharp bounds, counterexamples, phase
  boundaries, or witness_bundle/v1 JSON outputs into interactive mathematical witness rigs
  (3D/2.5D manifolds paired with linked 2D slices, or mechanical/flow rigs) enforcing six
  anti-false-confidence invariants, live algebraic integrity seals, and a CEGAR off-slice
  adversary. Use ONLY when visually inspecting or stress-testing already-verified mathematical
  theorems, bounds, or formal proofs (including Astra proofs or /visual-witness-rig). Do not
  trigger for conceptual/editorial physical-object explainers or "test rig" illustrations
  without verified proof bounds (use anatomy), product web apps/dashboards (use
  gemini-frontend-design), iteratively building & verifying generative 3D animations/physics
  sims (use visual-math-rl-ratchet), unverified speculative math (verify first via
  astra-math-compiler or falsify-first), or simple 1D charts.
---

# Visual Witness Rig Compiler (`visual-witness-rig`)

Bridge machine-verified high-dimensional math to human spatial judgment **without manufacturing visual false confidence**. If `generative_ui` is installed in the current environment, follow its guidelines when emitting an `.html` artifact; otherwise default to zero-CDN standalone CSS with semantic theme tokens + light/dark `file://` fallbacks and live `themechange` redraw.

**Unverified-Math Guardrail:** If asked to plot an unverified formula or speculative bound, pause warmly and explain why before rendering: *"Let me check if this bound actually holds first so the 3D plot doesn't give false confidence."* (Verify via `astra-math-compiler` or `falsify-first`—or directly with an executable verifier script if neither peer skill is installed.)

---

## Step 1 — Choose Topology & Default to the Two-Layer "Guided Instrument" Layout

Before writing code, classify the theorem's geometry:

- **Scalar height field / competing bounds over 2+ continuous axes** (`z = f(x, y; params)`):
  → Build an **Interactive 3D Manifold** paired **mandatorily** with a **Linked Zero-Occlusion 2D Cross-Section** and a **Linked Orthographic 2D Regime Map** sharing one live probe.
- **Sequential, causal, topological, or discrete state-machine theorem** (e.g., cache-write contamination, protocol transitions, graph parity):
  → Build an **Interactive Mechanical / Flow Test Rig** (animated state slots, toggleable interventions, live invariant LEDs) instead of a contrived 3D surface.
- **4+ continuous axes with competing quantitative curves and no dominant 2D ridge:**
  → Build **Linked Brushable 2D Slice Matrices** with synchronized probe crosshairs.

**Zero-Code Universal Viewer Option:** When the verifier emits a `witness_bundle/v1` JSON with an optional `surface_grid` (`{x_vals, y_vals, exact, bound?, baseline?, lower_bound?, objective?, z_label?}`), the bundle opens directly in `demos/bundle_viewer.html` (or `demos/witness_rig.html` via **Choose JSON**) with full 3D manifold, linked 2D slice/map, pinned witnesses, phase boundaries, off-slice disclosure, and copy-prompt export—no custom HTML generation required. To make the picture readable by someone who hasn't read the proof, also fill in the optional plain-word labels: `exact_label`, `baseline_label`, `better_label` and `worse_label` in `surface_grid` (e.g., *"Tries let through"*, *"the promise"*, *"Keeps the promise"*, *"Breaks the promise"*), a one-sentence `theorem.statement`, and a one-sentence `summary` on each pinned witness. The viewer labels an opened file's numbers as claimed, because it never re-runs the verifier, so always name the verifier command in `integrity_seal.verifier_cmd`.

**Guided-Instrument Default (Two-Layer Progressive Disclosure):** Unless the user requests a dense raw dashboard, default every new custom rig to a calm two-layer layout that preserves all six invariants below:
- **Always visible on load:** (1) a 2–3 sentence plain-English **"What you're looking at"** problem explainer (explicitly clarifying whether lower or higher values are better and where divergence/instability occurs), (2) a **3-Step Guided Tour Bar** opening on the real operating point first when empirical data exist (`1. Real-World Case` → `2. Where It Breaks` → `3. Worst / Theory Corner`) or on the realistic operating point when pure-math (`1. Typical Operating Point` → `2. Sharp Singularity / Optimum` → `3. Instability Cliff / Off-Slice Mirage`), with smooth camera glides, 2-sentence data-backed callouts, and automatic exit to *"Exploring freely"* whenever the user drags a slider, (3) a live **Plain-English Takeaway Banner** above the main view, (4) primary sliders + paired zero-occlusion views (supporting upper, lower, or two-sided certified bounds cleanly), and (5) permanent human-readable header & cards—**Math Verified (`0` errors, distinguishing live vs. recorded checks)** + **Displayed Slice**, **Shake Hidden Assumptions** (`Safe` / `Fragile` / `Mirage`, using neutral `Stable` rather than green `Safe` on losing probes), **What This Doesn't Model**, and **Copy Prompt for AI**.
- **One click away in collapsed `<details>` drawers:** exact equations, individual layer checkboxes, raw bound tables, secondary parameters, empirical dataset tables, and custom `bundle.json` upload (opening any valid `witness_bundle/v1` JSON cleanly and rejecting malformed or violated bundles with atomic rollback).

---

## Step 2 — Enforce All Six Anti-False-Confidence Invariants

Every rig MUST satisfy all six invariants—no exceptions:

1. **Zero-Hallucination Binding + Live Algebraic Integrity Seal (`witness_bundle/v1`):**
   - Compute every rendered surface, curve, and metric directly from the exact verified equations or a certified `witness_bundle/v1` JSON validated first with `python3 scripts/validate_bundle.py <bundle.json>` (requiring `theorem`, `integrity_seal.verified == true` with `bound_violations == 0`, `axes`, `pinned_witnesses`, `phase_boundaries`, `cegar_off_slice`, and `thin_air_gap`, plus optional `surface_grid` and `empirical_points`). Never approximate with hand-drawn splines.
   - Display a permanent **Integrity Seal** directly in the header (not hidden in a popover) reporting live identity residuals (e.g., `< 1e-12`) and bound-violation count, explicitly separating **live-checked grid/off-slice points** from **recorded empirical evaluations**.
2. **Mandatory Dual Pinning & Strict Slice-Matching:**
   - Pin **both** the proved extremal/adversarial witness **and** a realistic operating point so the eye calibrates worst-case vs. typical scale immediately.
   - **Slice-Matching Rule:** Pins and empirical dots plotted on a surface MUST match the displayed slice (same horizon/parameters), or be hidden / explicitly labeled with their own slice. Never recompute an `n=1` extremal witness at another `n` while still calling it `"Worst Case"`, never overlay mismatched-horizon losing dots inside a safe-basin curve, and whenever a user clicks a real empirical point, drive the primary verdict and KPI cards from its **measured** metrics rather than the simplified slice model.
3. **Paired Zero-Occlusion Views:**
   - Never ship perspective 3D alone. Provide individual surface layer toggles (cutaway/anti-occlusion) plus linked orthographic 2D slice/map views where clicking or dragging moves the live 3D probe.
4. **Explicit Slice Disclosure + CEGAR Off-Slice Adversary:**
   - Permanently display every fixed/collapsed assumption of the displayed slice in the header (e.g., `Displayed slice: n=8, φ=55°, γ=0.95, rank≤3`).
   - Include a deterministic **CEGAR Off-Slice Adversary** (**Shake Hidden Assumptions**, seeded PRNG + explicit corner probes) that hunts over the **unplotted dimensions** (heterogeneous parameters, higher rank, off-slice perturbations), reports the **Verdict Flip Rate** (`Safe 0%` / `Fragile` / `Mirage >= 35%`), and projects the worst off-slice error jump visually onto the rig above the active probe.
5. **Singularity-Locked Sampling:**
   - Lock presets, reference markers, or grid nodes directly onto known algebraic singularities, tie boundaries, and boundary limits so mesh interpolation never paints smoothly over cliffs.
6. **Reverse-Projection Exporter (*Copy Prompt for AI*) + Thin-Air Check:**
   - Wire a live exporter that turns the currently probed point or CEGAR off-slice witness into a copy-ready follow-up prompt for any reasoning model (`TIGHTEN BOUND`, `CEGAR OFF-SLICE COUNTEREXAMPLE`, `ADD REGIME AXIOM`, or canonical `CHECK FAILED` template).
   - State clearly what model-to-world gap remains outside the verified math (the rig certifies *internal theorem geometry*, not unmodeled real-world dynamics).

---

## Step 3 — Mandatory Verification Before Delivery

1. **Exact Math Parity Check:** Cross-check the rig's JavaScript evaluation function in `node` against the authoritative Python/SymPy verifier across all presets + ≥50 random multi-axis points (`max_err < 1e-12`).
2. **Headless Render & Visual Inspection:** Syntax-check JS (`node --check`), verify every DOM ID binds cleanly, render in headless Chrome (`0` console/page errors), and inspect a screenshot to confirm zero overlapping labels, legible `>= 12px` text, and clear visual separation of pins.
