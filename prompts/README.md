# Copy-Paste Prompts (Web Chat, Cursor, Windsurf & Any Coding Agent)

Don't use Antigravity, Codex CLI, or Claude Code? You can use every **Visual Proof Bridge** workflow in **any** frontier reasoning or multimodal coding model (ChatGPT, Claude, Gemini, DeepSeek, Cursor, Windsurf, Cline, etc.)—zero installation required.

| File | Goal | Where to Paste |
|---|---|---|
| [`00_check_this_code.md`](00_check_this_code.md) | **"Check this code before I trust it"** — find where the code breaks a promise you state in plain words, fix it, and keep a script that checks it again | Any web chat or coding agent |
| [`01_formal_proof_compiler.md`](01_formal_proof_compiler.md) | **"Check my math or systems idea"** — turn a rough idea into a formal proof + local Python/SymPy/Z3/Lean verifier (+ optional `witness_bundle.json`) | Any web chat or IDE agent |
| [`02_visual_witness_rig.md`](02_visual_witness_rig.md) | **"Let me see and stress-test a verified proof"** — turn verified math or a `witness_bundle.json` into an interactive 3D + 2D explorer | Any coding agent (or drop the JSON straight into [`../demos/bundle_viewer.html`](../demos/bundle_viewer.html)) |
| [`03_visual_physics_ratchet.md`](03_visual_physics_ratchet.md) | **"Build a 3D/visual/physics thing without the AI cheating"** — safety + physical laws + Newton–Euler contact checks + held-out cameras + onion-skin review | Any multimodal coding agent |
| [`04_think_deeper_reframe.md`](04_think_deeper_reframe.md) | **"Tell me what I'm missing before I commit"** — high-dimensional blind-spot and hidden-axis audit | Any reasoning model |

## Quick Usage
- **Web chat (ChatGPT / Claude / Gemini):** Paste the contents of one prompt file into your first message (or Custom Instructions / Project Instructions), then add your problem at the bottom.
- **Cursor / Windsurf:** Copy any file into `.cursor/rules/` (with `.mdc` extension if desired) or append to `.windsurfrules`.
- **Antigravity / Codex CLI / Claude Code:** Run `./scripts/install_skills.sh` (macOS/Linux) or `.\scripts\install_skills.ps1` (Windows PowerShell) instead to install the native skill packages automatically.
