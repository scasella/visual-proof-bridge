# Visual Proof Bridge

**AI models shine when they can check their own math. Humans judge fastest with their eyes. This open-source toolkit connects both—model-agnostic, zero-install demos, and drop-in JSON verification.**

**[▶ Open Live Interactive Playground](https://scasella.github.io/visual-proof-bridge/)** · [4-Arm Walker Demo](https://scasella.github.io/visual-proof-bridge/demos/walker_compare.html) · [DeltaNet Proof Explorer](https://scasella.github.io/visual-proof-bridge/demos/witness_rig.html) · [Universal Proof Bundle Viewer](https://scasella.github.io/visual-proof-bridge/demos/bundle_viewer.html)

---

## See It in 5 Seconds

### 1. Stop AI from Cheating 3D & Visual Tasks
The exact same 3D walking robot prompt, built across four escalating verification levels ("Arm A" → "Arm D") and measured under one unified 48-frame kinematic + 13-segment multibody Newtonian metric script ([verify/measure_walkers.py](verify/measure_walkers.py)):

![Looping side-by-side comparison of Arm A, Arm B, Arm C, and Arm D 3D walkers](assets/hook_walker_comparison.gif)

![Detailed 4-arm physics breakdown showing live Newtonian ZMP and sky-hook waveforms](assets/hook_walker_comparison.png)

- **Arm A ("Don't glitch")** — Passed the `< 2 cm/s` grounded toe-slip safety check (`1.96 cm/s` within `+1.0 cm` of its own resting toe height) by gaming the gait: slower, shorter steps (`1.12 m` stride vs `1.42 m`), flat `0.56 m/s` speed, `156 m/s³` peak jerk, `27.6 cm` ZMP outside sole, and `2.71 m/s²` sky-hook phantom thrust.
- **Arm B ("Hit exact angles")** — Hit stride (`1.44 m`) and slip (`0.01 cm/s`) targets, but stacking rigid angle rules spiked peak foot jerk to `275 m/s³` (at 48 frames/cycle) on a dead-flat `0.72 m/s` speed rail with `31.3 cm` ZMP error and `2.45 m/s²` sky-hook thrust.
- **Arm C ("Smoothness + Hip Wave" — Caught!)** — Swapping rigid angle thresholds for smoothness and hip energy laws cut peak foot jerk **5.1× vs Arm B at 48 frames/cycle** (`54 m/s³`; `3.1–10.0×` across `24–480` frames) with `0.00 cm/s` slip and a `61%` hip wave—**but live 13-segment Newtonian ZMP checks caught a scripted pelvis sine wave** pushing `15.6 cm` outside the support sole (`1.49 m/s²` sky-hook thrust, only `25%` whole-body COM recovery).
- **Arm D ("Newtonian Contact Dynamics ✓")** — Replacing the scripted pelvis wave with a 400-knot periodic 13-segment Newton–Euler ZMP solver drives ZMP error to **`0.00 cm`**, sky-hook thrust to **`0.00 m/s²`**, sagittal force correlation to **`+0.993`**, whole-body COM energy recovery to **`60%`**, whole-body COM speed CV to **`0.212`** (inside the `[0.03, 0.25]` LIPM band), and peak jerk to **`68 m/s³`** (**4.0×** smoother than Arm B at 48 frames/cycle = 24 fps) with `0.00 cm/s` toe slip (honest scope: horizontal pelvis/COM dynamics emerge from the ODE while vertical hip height and limb timing remain prescribed).

### 2. See Where a Fast Memory Shortcut Works—and Where It Breaks
Some AI models (like `Qwen3.5-0.8B`'s DeltaNet layers) keep a running memory instead of rereading every word. To delete an earlier passage, replaying all later tokens is exact but slow, while subtracting the passage's contribution is fast but approximate. Plotting the verified proof alongside real model measurements (`288 heads × 6 conditions = 1,728 tests`) tells two distinct stories:

![Two-panel Proof Explorer visual showing real Qwen3.5 n=8 on the left and the theory-only beta=1.85 6.7x ceiling tightening on the right](assets/hook_witness_rig.png)

- **On real `Qwen3.5-0.8B` weights (`β < 1` strictly):** At `n = 8` later tokens, the shortcut beat doing nothing in **92.0%** of single-layer tests (**91.0%** full-model), with **71.7%** mathematically guaranteed safe (`0` single-layer errors). At `n = 264` later tokens, it loses **86.1%** of the time (typically **1.7×** worse than skipping). A rank-4 runtime switch decides **96.2%** of tests using **32× fewer operations (est.)** with `0` single-layer errors (~**1 in 7** / `14.6%` of "run" picks still lose in the full multi-layer model without a drift margin).
- **Closing the multi-layer gap ([verify/multilayer_drift_pilot/](verify/multilayer_drift_pilot/)):** Backtesting the scalar-norm cross-layer drift certificate (`0` bound violations across all 1,728 real heads) shows replaying the 3 `conv1d(k=4)` spill tokens cuts Layer-0 drift to exact `0.0`. Across the full model, genuine `> 0.1%` APPLY degradations drop **`6.87% → 6.41%`** under a zero-cost tiny-decay guard (`γ < 0.05 → skip`, which also clears near-ties—reducing strict ties-included `<` losses from **`14.6% → 6.41%`**—and lifts coverage to **`97.9%`**), then drop **~10×** further to **`0.66%`** (`0.33%` severe `> 1.05×`; ~22× vs strict ties-included) at **`87.9%`** coverage with a calibrated scalar RMS drift margin (`0.05 × B_rms`), or **`0.00%`** loss at **`72.5%`** coverage (`0.20 × B_rms`, vs `74.9%` oracle ceiling).
- **In a theory-only corner (`β = 1.85`, which Qwen3.5's gate cannot reach):** Plotting exposed a generic `2.00` safety ceiling hovering `7×` above the actual `0.28` error valley. Feeding that exact spot back produced a second proof tightening the ceiling **6.7×** to `0.30`. For real Qwen3.5 settings (`β < 1`), the first ceiling remains tighter.

---

## Try the Live Playground (Zero Install, Works Offline or on GitHub Pages)

Everything is static HTML/JS with zero build step and zero external CDNs. Open `index.html` locally (auto-redirects to `demos/index.html`) or deploy directly via the included GitHub Pages workflow (`.github/workflows/pages.yml`):

```bash
open index.html    # macOS (or double-click demos/index.html on Windows/Linux)
```

Direct links to all five interactive demos:
- **[demos/index.html](demos/index.html)** — Front door with click-to-zoom full-resolution posters, starter prompts, and links to every demo.
- **[demos/walker_compare.html](demos/walker_compare.html)** — Scrub **Arm A, Arm B, Arm C, and Arm D** in lockstep (`t ∈ [0.00s, 2.00s]`), switch to hidden **Side 90°** and **Rear 215°** cameras, and watch live **Newtonian ZMP & Sky-Hook** waveforms expose Arm C's scripted sine wave vs Arm D's flat `0.00 cm`.
- **[demos/witness_rig.html](demos/witness_rig.html)** — **3-Step Guided Tour** over real `Qwen3.5-0.8B` weights, clickable real heads, deterministic **Shake Hidden Assumptions** off-slice adversary, and automatic handoff to the Universal Viewer when you upload any non-DeltaNet `witness_bundle/v1` JSON.
- **[demos/bundle_viewer.html](demos/bundle_viewer.html)** — **Universal `witness_bundle/v1` Viewer**: drag & drop your own verified proof bundle JSON (or test `Stale Heavy-Ball Momentum` & `T_eff Sketch Gate` in 1 click) for instant 3D + 2D inspection with zero custom HTML.
- **[demos/stale_momentum_rig.html](demos/stale_momentum_rig.html)** & **[demos/robot_grasp.html](demos/robot_grasp.html)** — Two out-of-distribution demos showing the method generalizes beyond DeltaNet and bipedal walkers: (1) a stale-gradient heavy-ball proof exposing a minimal period-4 curvature-switching mirage (`ρ = 1.0116 > 1`), and (2) a 3D robotic arm grasping a fragile ceramic cup under Coulomb friction cones (`73.8%` utilization, `5.40 N ≤ 12 N` crush ceiling, `0.00 mm` gap, `0.000 m/s²` sky-hook).

---

## How I Actually Use It (3-Step Walkthrough)

Works with **any frontier reasoning or coding model** (Claude Opus, `o3`, Gemini Pro, DeepSeek-R1, `gpt-6.3-astra`, etc.) paired with local Python/SymPy/Z3/Lean verification:

**Step 1 — Start in plain English** (no formalism needed):
> *"My async trainer uses 1-step stale gradients with heavy-ball momentum. Does positive momentum actually speed up convergence across an ill-conditioned loss, or can switching curvatures blow it up?"*

**Step 2 — Review the 5-bullet assumption check before burning compute:**
> *"Here's what I'm assuming—veto anything wrong:*
> 1. *Goal: Find the exact worst-case spectral radius `ρ(α, β)` and test whether any `β > 0` beats stale GD (`β = 0`).*
> 2. *Inputs: Scalar quadratic steps `α ∈ (0, 1.5]`, momentum `β ∈ [0, 1)`, fixed 1-step delay `τ = 1`.*
> 3. *Relaxation check: Also test periodic curvature switching `(α_t)` to see if frozen stability hides switching instability.*
> 4. *Verifier: Self-contained Python script checking exact cubic roots, bounds (`< 1e-12`), and emitting `witness_bundle.json`.*
> 5. *Outside the math: Mini-batch noise, non-quadratic curvature, and finite-precision rounding."*

**Step 3 — Run the verifier locally and inspect visually:**
> The solver proves **`β* = 0`** (positive momentum gives zero minimax speedup under 1-step staleness!) and proves **period-4 switching is minimal** (`(1/20, 7/10, 7/10, 7/10)` at `β = 1/4` gives `ρ = 1.0116 > 1` while every frozen step has `ρ ≤ 0.9747 < 1`). Its verifier passes `124,303` checks with `0` violations and emits `witness_bundle.json`—drop that JSON straight into **[demos/bundle_viewer.html](demos/bundle_viewer.html)** to orbit the cliff and export follow-up prompts for any spot you want tightened.

---

## Use It Anywhere (Web Chat, IDE Agents, macOS/Linux, Windows)

1. **Plain Web Chat, Cursor, or Windsurf (Zero Install):**
   Open [`prompts/`](prompts/README.md) and paste any of the four self-contained, model-agnostic prompts straight into ChatGPT, Claude, Gemini, `.cursor/rules/`, or `.windsurfrules`:
   - [`prompts/01_formal_proof_compiler.md`](prompts/01_formal_proof_compiler.md) — *"Check my math or systems idea"*
   - [`prompts/02_visual_witness_rig.md`](prompts/02_visual_witness_rig.md) — *"Let me see and stress-test a verified proof"*
   - [`prompts/03_visual_physics_ratchet.md`](prompts/03_visual_physics_ratchet.md) — *"Build a 3D/visual/physics thing without cheating"*
   - [`prompts/04_think_deeper_reframe.md`](prompts/04_think_deeper_reframe.md) — *"Tell me what I'm missing before I commit"*

2. **macOS / Linux (Antigravity, Codex CLI, Claude Code):**
   ```bash
   ./scripts/install_skills.sh
   ```

3. **Windows PowerShell (Antigravity, Codex CLI, Claude Code):**
   ```powershell
   .\scripts\install_skills.ps1
   ```

---

## Reproducing Benchmarks & Local Verification

Install the lightweight verification dependencies (Python 3.10+, Node.js, and Chrome/Chromium):

```bash
pip install -r requirements.txt
python3 verify/measure_walkers.py
python3 verify/verify_all.py
```

To reproduce the `Qwen3.5-0.8B` DeltaNet empirical bundle from Hugging Face weights alone on CPU (no private repos required; uses a built-in deterministic span-excision workload generator and emits the full `r0_gate_backtest` table automatically—optionally set `QWEN35_4BIT_DIR` or `CUSTOM_EDITS_DIR` to point to local 4-bit weights or custom edits):

```bash
pip install torch transformers safetensors
python3 verify/measure_qwen35_deltanet.py
```

---

## Project Layout

```text
visual-proof-bridge/
├── index.html                             # Zero-flash redirect -> demos/index.html (GitHub Pages ready)
├── LICENSE                                # MIT License
├── requirements.txt                       # Python dependencies for verification & hook generation
├── README.md                              # Plain-English entry guide + 3-step walkthrough
├── .github/workflows/pages.yml            # One-click GitHub Pages static deployment workflow
├── prompts/                               # Model-agnostic copy-paste prompts for web chat / Cursor / Windsurf
│   ├── README.md
│   ├── 01_formal_proof_compiler.md
│   ├── 02_visual_witness_rig.md
│   ├── 03_visual_physics_ratchet.md
│   └── 04_think_deeper_reframe.md
├── scripts/
│   ├── install_skills.sh                  # Portable macOS/Linux installer for the 4 bundled skills
│   └── install_skills.ps1                 # Portable Windows PowerShell installer
├── skills/                                # Self-contained canonical agent skills + validate_bundle.py
│   ├── astra-math-compiler/SKILL.md
│   ├── think-deeper-reframe/SKILL.md
│   ├── visual-witness-rig/{SKILL.md, scripts/validate_bundle.py}
│   └── visual-math-rl-ratchet/SKILL.md
├── assets/
│   ├── hook_walker_comparison.gif         # Looping 4-arm walker comparison (2.0s stride)
│   ├── hook_walker_comparison.png         # Static 4-arm Newtonian ZMP/sky-hook breakdown
│   └── hook_witness_rig.png               # Two-panel real Qwen3.5 vs theory-only poster
├── data/
│   ├── qwen35_deltanet_witness_bundle.json # Verified Qwen3.5-0.8B measurements + r0 gate backtest
│   ├── teff_gate_witness_bundle.json      # Verified energy-weighted safe-basin theorem + 25x25 surface_grid
│   └── stale_momentum_witness_bundle.json # Verified stale heavy-ball proof + 25x25 surface_grid
├── demos/
│   ├── index.html                         # 30-second zero-install playground hub + click-to-zoom lightbox
│   ├── bundle_viewer.html                 # Universal witness_bundle/v1 drag-and-drop 3D + 2D explorer
│   ├── witness_rig.html                   # Guided-Instrument 3D Proof Explorer (DeltaNet + Qwen3.5)
│   ├── walker_compare.html                # Synchronized 4-arm (A/B/C/D) viewer + live ZMP/sky-hook strip
│   ├── stale_momentum_rig.html            # OOD Proof Rig: stale heavy-ball momentum & period-4 mirage
│   ├── robot_grasp.html                   # OOD Physics Demo: 3D robot fragile-cup grasp (Coulomb cones)
│   └── walkers/                           # Standalone reference copies of Arm A, B R2, C R2, and D
└── verify/
    ├── verify_all.py                      # Anti-mutation parity, pixel-parity (B & D), WCAG, mobile & UX gate
    ├── measure_walkers.py                 # Unified 48-frame kinematic + 13-segment Newtonian verifier
    ├── measure_qwen35_deltanet.py         # Self-contained CPU script reproducing Qwen3.5 + r0_gate_backtest
    ├── enrich_sample_bundles.py           # Deterministic 25x25 surface_grid generator for sample bundles
    ├── generate_walker_hooks.py           # Reproducible 4-arm PNG/GIF hook generator
    ├── arm_d_pilot/                       # Newtonian 13-segment ZMP/GRF verifier + Arm D solver report
    ├── multilayer_drift_pilot/            # Multi-layer drift certificate B_n + 1,728-head Qwen3.5 Pareto backtest
    ├── ood_stale_momentum/                # Cold OOD Test A: stale heavy-ball proof & verifier
    ├── ood_robot_grasp/                   # Cold OOD Test B: 3D robot fragile-cup grasp verifier
    └── proofs/                            # Shipped Python proof verifiers referenced by bundles
```

---

<details>
<summary><strong>How it works under the hood (4 canonical skills & verification suite)</strong></summary>

| Plain-English Goal | Underlying Skill(s) | Key Internal Mechanism |
|---|---|---|
| *"Check my math/systems idea and let me see it"* | `astra-math-compiler` → `visual-witness-rig` | **Stage-Gated triage** (empirical measurements before formalization), executable verifier scripts emitting certified **`witness_bundle/v1`** JSON (with optional `surface_grid` for the zero-code Universal Viewer), six anti-false-confidence invariants, permanent live+recorded integrity seal, strict slice-matched overlays, and deterministic **CEGAR off-slice shaking**. Optional execution-tier notes included for `gpt-6.3-astra` / Codex CLI / Persistent mode. |
| *"Build a 3D/visual/physics thing without cheating"* | `visual-math-rl-ratchet` | Three-layer deterministic verifier combining hard safety guards, **variational/physical liveness laws** (whole-body COM Cavagna recovery, multi-rate `≥ 10×` smoothness checks, phase-window contact), and **Newton–Euler contact-wrench & friction-cone closure** (ZMP for locomotion, Coulomb cones for manipulation), plus **held-out cameras** and a **monotonic defect-to-axiom ratchet** driven by onion-skin + telemetry sheets. |
| *"Tell me what I'm missing before I commit"* | `think-deeper-reframe` | Clean-framing exit check followed by a 5-lens high-dimensional reframing audit (orthogonal hidden axes, 3+ variable corners, 1-to-1 cross-domain mechanisms, anti-anchoring inversion, and thin-air check). |

</details>
