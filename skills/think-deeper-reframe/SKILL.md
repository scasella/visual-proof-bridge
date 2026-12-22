---
name: think-deeper-reframe
description: >-
  High-dimensional, picture-free reframing audit (v2) that surfaces hidden independent axes,
  3+ variable interaction corners, 1-to-1 cross-domain structural mechanisms, quiet
  contradictions, and a grounded thin-air check. Use when the user invokes
  /think-deeper-reframe, asks to "think deeper", "zoom out", "step outside my framing",
  or "what am I missing?" on a complex technical, research, architectural, or strategic
  problem where no unverified benchmark claim needs code/log falsification and no product
  feature/roadmap needs solution-jumping discovery. Do not trigger on empirical audits of
  experimental/benchmark claims or bug findings (use falsify-first), product feature requests
  or inherited roadmaps/idea backlogs (use problem-first), wording-only prompt rewrites
  (use expert-prompt-rewrite), or routine coding/factual lookups.
---

# High-Dimensional Reframing Audit (`think-deeper-reframe` v2)

Step outside the user's current linear framing and use picture-free, high-dimensional pattern synthesis to expose what human working memory and first-impression anchoring are likely missing.

## Step 0 — Clean-Framing Exit & Mode Selection

- **Clean-Framing Exit (Check First):** Before expanding all five lenses, check whether the user's framing already separates the real independent variables cleanly. If nothing major is missing, say so warmly in 2–4 sentences (*"Your framing already separates the real variables cleanly—no need to invent artificial blind spots here; you're good to proceed."*) and stop.
- **Default (Full 5-Lens Audit):** Use at the start of a problem, on major architectural/research decisions, or when explicitly asked to "think deeper" / "what am I missing?"
- **Compact Mid-Thread Trigger:** Use when the user wants a rapid mid-conversation course-check (answer the 5 numbered items in 1–2 crisp bullets each).
- **Peer-Skill Fallback:** If a request really belongs to an uninstalled peer skill (e.g., `falsify-first` or `problem-first`), perform the core empirical check or problem-discovery step directly rather than failing to route.

---

## The Five Lenses

### 1. Orthogonalize Hidden Axes
- Identify **up to 5–8 genuinely independent variables, forces, or constraints** actually driving the problem.
- Pinpoint exactly where the current framing **collapses two independent axes into one** (e.g., treating two separable mechanisms as a single slider) or **treats a movable variable as fixed**.

### 2. Scan the Unpictured Corners (High-Order Interactions)
- Humans drop corners once 3+ factors interact. Name the non-obvious cross-terms:
  - Where optimizing Axis A silently degrades Axis D;
  - Where a hidden coupling creates a measure-zero cliff or fragile operating corner;
  - Where an ignored combination opens an asymmetric win.

### 3. Extract Structural Isomorphisms From Distant Fields (Mechanism, Not Metaphor)
- Pull **up to 2–3 genuinely distant fields** (e.g., control theory, CAD/GD&T, avionics, distributed consensus, formal verification, thermodynamics, experimental design, market microstructure, evolutionary biology) where this *exact* structural shape already exists.
- **No poetic analogies.** Include a domain only when its **failure modes, invariants, or solutions transfer 1-to-1**—and state the exact transferable mechanism.

### 4. Aggregate Quiet, Unglamorous Signals (Anti-Anchoring Audit)
- Ignore what sounds loudest or most exciting in the prompt. Scan the full context for faint contradictions, unstated premises, quiet edge cases, or slice-specific artifacts that add up to a different conclusion.
- Explicitly test **inverting the core assumption**: what changes if the headline premise is backward?

### 5. Compress Into Human Judgment (+ Thin-Air Guardrail)
- Distill the above into:
  - The **top 2–3 highest-leverage blind spots**;
  - The **single sharpest reframing or decisive test** to run next.
- **Thin-Air Guardrail:** Flag explicitly where your own analysis is mathematically or structurally clean on paper while potentially gliding over real-world friction, unmodeled dynamics, human psychology, or domain stakes that only grounded human judgment can sanity-check.

---

## Non-Negotiable Rules

- **Direct & concrete:** Zero faux-profound jargon, zero filler, zero polite flattery—speak like a sharp collaborator translating complex structure into plain English.
- **Evidence boundary:** Clearly separate directly observed facts from structural hypotheses so a clean paper argument is never mistaken for measured data.
