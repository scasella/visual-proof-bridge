<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png" />
  <img src="assets/banner.png" alt="AI checks the math. Your eyes catch what math hides. Two walking robots shown first as repeated photographs, where both look natural, then as force diagrams, where Arm C is 15.6 cm off balance with 1.49 m/s² of push from nowhere and Arm D holds itself up." />
</picture>

# Visual Proof Bridge

**AI models do their best work when they can check their own math. People judge fastest with their eyes. This open-source toolkit connects the two.** It works with any model, the demos need no install, and any proof saved as JSON can be dropped straight in.

**[▶ Open the live playground](https://scasella.github.io/visual-proof-bridge/)** · [Four walkers](https://scasella.github.io/visual-proof-bridge/demos/walker_compare.html) · [DeltaNet proof explorer](https://scasella.github.io/visual-proof-bridge/demos/witness_rig.html) · [Bundle viewer](https://scasella.github.io/visual-proof-bridge/demos/bundle_viewer.html)

---

## See it in 5 seconds

### 1. From eye to math: stop AI from cheating on 3D and visual tasks

One walking-robot prompt, built four times under stricter and stricter checks. All four are measured by the same script ([verify/measure_walkers.py](verify/measure_walkers.py)): 48 frames per cycle for the motion, and a 13-segment Newtonian body for the forces.

![Four robots walking in step, seen from the side. Below each, two live traces: how far its balance point strays off the sole, and how much unexplained push it needs. Arms A, B and C spike red; Arm D stays flat at zero](assets/hook_walker_comparison.gif)

| | **Arm A**<br>“Don’t glitch” | **Arm B**<br>“Hit exact angles” | **Arm C**<br>“Be smooth, with a hip wave” | **Arm D**<br>“Obey Newton” |
|---|---|---|---|---|
| **Verdict** | Gamed the check | Stiff conveyor belt | Caught: scripted sine | **Physics verified** |
| **Balance point off the sole, at worst** | `27.6 cm` | `31.3 cm` | `15.6 cm` | **`0.00 cm`** |
| **Phantom push, at worst** | `2.71 m/s²` | `2.45 m/s²` | `1.49 m/s²` | **`0.00 m/s²`** |
| **Peak foot jerk** | `156 m/s³` | `275 m/s³` | `54 m/s³` | `68 m/s³` |
| **Energy recovered, whole body** | `6%` | `11%` | `25%` | **`60%`** |
| **Stride** | `1.12 m` | `1.44 m` | `1.42 m` | `1.42 m` |
| **Toe slip** | `1.96 cm/s` | `0.01 cm/s` | `0.00 cm/s` | `0.00 cm/s` |

*Phantom push* is acceleration that no foot on the ground could have caused, as if an invisible hand were holding the robot up. The *balance point* is the zero-moment point (ZMP): a body that really stands on its feet keeps it inside the sole.

- **Arm A passed by barely walking.** It met the `< 2 cm/s` toe-slip limit (`1.96 cm/s`, measured within `+1.0 cm` of its own resting toe height) with slower, shorter steps at a flat `0.56 m/s`.
- **Arm B hit every target and still looked wrong.** Stacked angle rules made the feet snap at `275 m/s³`, on a dead-flat `0.72 m/s` speed rail.
- **Arm C looked right, and the forces said otherwise.** Swapping angle rules for smoothness and hip-energy laws cut peak jerk **5.1× against Arm B at 48 frames** per cycle (`3.1–10.0×` across `24–480` frames), with a `61%` hip wave. Then the 13-segment force check found the pelvis was a scripted sine wave.
- **Arm D had to earn its sway.** A 400-knot periodic Newton–Euler solver replaced the script. Sagittal force correlation is `+0.993`, whole-body speed variation is `0.212` (inside the `[0.03, 0.25]` band for a walking pendulum), and jerk is **4.0×** lower than Arm B. *Honest scope: horizontal pelvis and body motion come out of the equations; vertical hip height and limb timing are still prescribed.*

<details>
<summary><strong>Open the full measurement sheet</strong></summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hook_walker_comparison-dark.png" />
  <img src="assets/hook_walker_comparison.png" alt="Measurement sheet for Arms A to D: 3D render, balance-point and phantom-push traces over one stride, and meters for each number in the table above" />
</picture>

</details>

### 2. From math to eye: see where a fast memory shortcut works, and where it breaks

Some models (like `Qwen3.5-0.8B`, in its DeltaNet layers) keep a running memory instead of rereading every word. To delete an earlier passage you can replay everything after it, which is exact but slow, or subtract its contribution, which is fast but approximate. We plotted the verified proof against real model measurements: `288 heads × 6 conditions = 1,728 tests`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hook_witness_rig-dark.png" />
  <img src="assets/hook_witness_rig.png" alt="Top: four maps of real Qwen3.5 heads. The region where the shortcut wins shrinks from 92% of tests after 8 tokens to 57%, 32% and 19% after 24, 56 and 264. Bottom: a proven ceiling of 2.00 hovering far above an actual error of 0.28, with the empty space between them shaded" />
</picture>

**On real `Qwen3.5-0.8B` weights** (`β < 1` strictly):

| | After 8 later tokens | After 264 later tokens |
|---|---|---|
| **Shortcut against doing nothing**, one layer at a time | wins **92.0%** | loses **80.9%**, with a typical error **1.7×** that of skipping |
| **The same, through the full model** | wins **91.0%** | loses **86.1%** |
| **Proved safe in advance** | **71.7%**, with `0` single-layer errors | **2.4%**, with `0` single-layer errors |

- **A cheap switch makes the call.** A rank-4 runtime test decides **96.2%** of cases with **32× fewer operations (est.)** and `0` single-layer errors. In the full multi-layer model, about **1 in 7** of its “run” picks (`14.6%`) still lose without a drift margin.
- **The proof was right, and seven times too loose.** In a theory-only corner (`β = 1.85`, which Qwen3.5’s gate cannot reach), the plot showed a `2.00` ceiling hovering `7×` above a real error of `0.28`. Sending that one spot back produced a second proof, **6.7×** tighter, at `0.30`. For real Qwen3.5 settings (`β < 1`) the first ceiling is still the tighter one.

<details>
<summary><strong>Closing the multi-layer gap</strong>: from <code>6.87%</code> bad picks down to <code>0.66%</code></summary>

<br>

From [verify/multilayer_drift_pilot/](verify/multilayer_drift_pilot/), a backtest of the scalar-norm cross-layer drift certificate, with `0` bound violations across all 1,728 real heads. Replaying the 3 `conv1d(k=4)` spill tokens cuts Layer-0 drift to exactly `0.0`.

| Guard | Genuine `> 0.1%` losses, full model | Coverage |
|---|---|---|
| None | `6.87%` | `96.2%` |
| Skip tiny decay (`γ < 0.05`), no cost | `6.41%` | `97.9%` |
| Calibrated drift margin, `0.05 × B_rms` | **`0.66%`**, about **10×** lower | `87.9%` |
| Calibrated drift margin, `0.20 × B_rms` | **`0.00%`** | `72.5%`, against a `74.9%` oracle ceiling |

The tiny-decay guard also clears near-ties: counting ties as losses, the rate falls from **`14.6%` to `6.41%`**. At the `0.05` margin, severe losses (`> 1.05×`) are `0.33%`, and the total is about 22× lower than the strict ties-included rate.

</details>

---

## Try the live playground

Everything is static HTML and JavaScript: no build step, no external requests, and it works offline. Open `index.html`, or deploy it with the included GitHub Pages workflow (`.github/workflows/pages.yml`).

```bash
open index.html    # macOS (or double-click demos/index.html on Windows/Linux)
```

| Demo | What you can do there |
|---|---|
| **[Front page](demos/index.html)** | Drag a divider between what you see and what the forces say. Starter prompts and links to everything else. |
| **[Four walkers](demos/walker_compare.html)** | Scrub Arms A to D in step over one stride (`0.00 s` to `2.00 s`), switch to the **side** and **rear** cameras the AI never saw, and watch the live force traces catch Arm C while Arm D stays at `0.00 cm`. |
| **[DeltaNet proof explorer](demos/witness_rig.html)** | Take a three-step tour over real `Qwen3.5-0.8B` weights, click any real head, and shake the hidden assumptions to hunt for a counterexample. |
| **[Bundle viewer](demos/bundle_viewer.html)** | Drop in any `witness_bundle/v1` file and get a 3D surface, a map, a slice and pinned counterexamples. No code, and the file never leaves your machine. |
| **[Stale momentum](demos/stale_momentum_rig.html)** | See one step of staleness erase momentum’s advantage, then cycle four individually stable settings and watch them diverge (`ρ = 1.0116 > 1`). |
| **[Robot grasp](demos/robot_grasp.html)** | Squeeze a fragile cup hard enough to lift and gently enough not to crush: `5.40 N` of a `12 N` limit, `73.8%` of available friction, `0.00 mm` gap, `0.000 m/s²` of phantom lift. |

The last two were built cold, in fields the method had never been tried on.

<table>
  <tr>
    <td width="33%"><a href="https://scasella.github.io/visual-proof-bridge/demos/robot_grasp.html"><img src="assets/plates/grasp.jpg" alt="Robot arm holding a ceramic cup" /></a></td>
    <td width="33%"><a href="https://scasella.github.io/visual-proof-bridge/demos/stale_momentum_rig.html"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/plates/momentum-dark.jpg" /><img src="assets/plates/momentum-light.jpg" alt="Convergence rate as a 3D surface over step size and momentum, coloured by outcome" /></picture></a></td>
    <td width="33%"><a href="https://scasella.github.io/visual-proof-bridge/demos/bundle_viewer.html"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/plates/viewer-dark.jpg" /><img src="assets/plates/viewer-light.jpg" alt="A verified surface with its baseline and pinned points in the bundle viewer" /></picture></a></td>
  </tr>
</table>

---

## How I actually use it

Works with **any frontier reasoning or coding model** (Claude Opus, `o3`, Gemini Pro, DeepSeek-R1, `gpt-6.3-astra`, etc.) paired with local Python/SymPy/Z3/Lean verification:

**Step 1 — Start in plain English** (no formalism needed):
> *"My async trainer uses 1-step stale gradients with heavy-ball momentum. Does positive momentum actually speed up convergence across an ill-conditioned loss, or can switching curvatures blow it up?"*

**Step 2 — Review the 5-bullet assumption check before burning compute:**
> *"Here's what I'm assuming—veto anything wrong:*
> 1. *Goal: Find the exact worst-case spectral radius `ρ(α, β)` and test whether any `β > 0` beats stale GD (`β = 0`).*
> 2. *Inputs: Scalar quadratic steps `α ∈ (0, 1.5]`, momentum `β ∈ [0, 1)`, fixed 1-step delay `τ = 1`.*
> 3. *Relaxation check: Also test periodic curvature switching `(α_t)` to see if frozen stability hides switching instability.*
> 4. *Verifier: Self-contained Python script checking exact characteristic roots, bounds (`< 1e-12`), and emitting `witness_bundle.json`.*
> 5. *Outside the math: Mini-batch noise, non-quadratic curvature, and finite-precision rounding."*

**Step 3 — Run the verifier locally and inspect visually:**
> The solver proves **`β* = 0`** (positive momentum gives zero minimax speedup under 1-step staleness!) and proves **period-4 switching is minimal** (`(1/20, 7/10, 7/10, 7/10)` at `β = 1/4` gives `ρ = 1.0116 > 1` while every frozen step has `ρ ≤ 0.9747 < 1`). Its verifier passes `124,303` checks with `0` violations and emits `witness_bundle.json`—drop that JSON straight into **[demos/bundle_viewer.html](demos/bundle_viewer.html)** to orbit the cliff and export follow-up prompts for any spot you want tightened.

---

## Use it anywhere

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

## Reproduce the numbers

Install the lightweight verification dependencies (Python 3.10+, Node.js, and Chrome/Chromium):

```bash
pip install -r requirements.txt
python3 verify/measure_walkers.py
python3 verify/verify_all.py
```

Every picture in this README is photographed from the live demos, so it can’t drift from them. To retake them after a change:

```bash
python3 verify/generate_walker_hooks.py              # all of them, about 20 seconds
python3 verify/generate_walker_hooks.py banner gif   # or just some
```

To reproduce the `Qwen3.5-0.8B` DeltaNet empirical bundle from Hugging Face weights alone on CPU (no private repos required; uses a built-in deterministic span-excision workload generator and emits the full `r0_gate_backtest` table automatically—optionally set `QWEN35_4BIT_DIR` or `CUSTOM_EDITS_DIR` to point to local 4-bit weights or custom edits):

```bash
pip install torch transformers safetensors
python3 verify/measure_qwen35_deltanet.py
```

---

## Project layout

```text
visual-proof-bridge/
├── index.html                             # Redirect -> demos/index.html, with the link-preview card
├── LICENSE                                # MIT License
├── requirements.txt                       # Python dependencies for verification & pictures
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
│   ├── banner{,-dark}.png                 # README banner
│   ├── social.png                         # Link-preview card
│   ├── hook_walker_comparison.gif         # Looping 4-arm walker comparison (2.0s stride)
│   ├── hook_walker_comparison{,-dark}.png # Full 4-arm measurement sheet
│   ├── hook_witness_rig{,-dark}.png       # Real Qwen3.5 maps + the theory-only gap
│   └── plates/                            # Front-page thumbnails
├── data/
│   ├── qwen35_deltanet_witness_bundle.json # Verified Qwen3.5-0.8B measurements + r0 gate backtest
│   ├── teff_gate_witness_bundle.json      # Verified energy-weighted safe-basin theorem + 25x25 surface_grid
│   └── stale_momentum_witness_bundle.json # Verified stale heavy-ball proof + 25x25 surface_grid
├── demos/
│   ├── index.html                         # Front page
│   ├── walker_compare.html                # Four walkers in step + live balance and phantom-push traces
│   ├── witness_rig.html                   # Guided 3D proof explorer (DeltaNet + Qwen3.5)
│   ├── bundle_viewer.html                 # Universal witness_bundle/v1 drag-and-drop viewer
│   ├── stale_momentum_rig.html            # OOD Proof Rig: stale heavy-ball momentum & period-4 mirage
│   ├── robot_grasp.html                   # OOD Physics Demo: 3D robot fragile-cup grasp (Coulomb cones)
│   ├── system/                            # Shared design system: type, colour, 3D plots, robot figures
│   └── walkers/                           # Standalone reference copies of Arm A, B R2, C R2, and D
└── verify/
    ├── verify_all.py                      # Anti-mutation parity, pixel-parity (B & D), WCAG, mobile & UX gate
    ├── measure_walkers.py                 # Unified 48-frame kinematic + 13-segment Newtonian verifier
    ├── measure_qwen35_deltanet.py         # Self-contained CPU script reproducing Qwen3.5 + r0_gate_backtest
    ├── enrich_sample_bundles.py           # Deterministic 25x25 surface_grid generator for sample bundles
    ├── generate_walker_hooks.py           # Retakes every README and front-page picture from the live demos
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
