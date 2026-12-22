# Formal Proof & Verifier Specification: Scalar-Norm-Aware Multi-Layer Drift Certificate for Gated Linear-Recurrent Excision

## Setup and Definitions

Fix integers $d \ge 2$, $n \ge 1$, and causal convolution width $w \ge 0$ (e.g., $w = 3$ for a depthwise causal `conv1d(k=4)`).

Let a contractive gated DeltaNet layer update a matrix state $S_t \in \mathbb{R}^{d \times d}$ for steps $t = 1, \dots, n$ via
$$S_t = \alpha_t S_{t-1} H_t + \beta_t v_t k_t^\top, \qquad H_t := I_d - \beta_t k_t k_t^\top,$$
where at every step $t \in \{1, \dots, n\}$:
- $\alpha_t \in (0, 1]$ is a scalar decay gate,
- $\beta_t \in (0, 1]$ is a contractive scalar write gate (so $0 \preceq H_t \preceq I_d$ and $\|H_t\|_2 \le 1$),
- $k_t \in \mathbb{R}^d$ is a unit key vector ($\|k_t\|_2 = 1$),
- $v_t \in \mathbb{R}^d$ is a value vector.

Consider three trajectories over the same suffix horizon $t = 1, \dots, n$:
1. **Unedited ("old") trajectory** $S^{\mathrm{old}}_t$: starts from $S^{\mathrm{old}}_0 \in \mathbb{R}^{d \times d}$ with inputs $(\alpha_t, \beta_t, k_t, v_t)$.
2. **Fixed-suffix ("ideal single-layer") trajectory** $S^{\mathrm{fix}}_t$: starts from edited initial state $\tilde{S}_0 = S^{\mathrm{old}}_0 + D$ (where $D \in \mathbb{R}^{d \times d}$, $\|D\|_F > 0$) with the **same** suffix inputs $(\alpha_t, \beta_t, k_t, v_t)$. By linearity,
   $$S^{\mathrm{fix}}_n - S^{\mathrm{old}}_n = \gamma D Q, \qquad \gamma := \prod_{t=1}^n \alpha_t, \qquad Q := H_1 H_2 \cdots H_n.$$
3. **True multi-layer ("perturbed-suffix") trajectory** $\tilde{S}_t$: starts from $\tilde{S}_0 = S^{\mathrm{old}}_0 + D$ with perturbed suffix inputs $(\tilde{\alpha}_t, \tilde{\beta}_t, \tilde{k}_t, \tilde{v}_t)$ satisfying $\tilde{\alpha}_t \in (0, 1]$, $\tilde{\beta}_t \in (0, 1]$, $\|\tilde{k}_t\|_2 = 1$, and per-step scalar perturbation bounds:
   $$\delta\alpha_t := |\tilde{\alpha}_t - \alpha_t|, \quad \delta\beta_t := |\tilde{\beta}_t - \beta_t|, \quad \delta k_t := \|\tilde{k}_t - k_t\|_2, \quad \delta v_t := \|\tilde{v}_t - v_t\|_2.$$

Define the **decay-only proxy state** $S^{\mathrm{proxy}}_n := S^{\mathrm{old}}_n + \gamma D$, the **cross-layer suffix drift matrix**
$$E_n := \tilde{S}_n - S^{\mathrm{fix}}_n,$$
and the normalized single-layer correlation and rank-$r_0$ sketch observables:
$$c := \frac{\langle D, D Q \rangle_F}{\|D\|_F^2}, \qquad \hat{c} := \frac{\langle D_{r_0}, D_{r_0} Q \rangle_F}{\|D_{r_0}\|_F^2}, \qquad \eta^2 := 1 - \frac{\|D_{r_0}\|_F^2}{\|D\|_F^2} \in [0, 1),$$
where $D = D_{r_0} + R$ is the exact rank-$r_0$ SVD split ($D_{r_0} \perp_F R$). Also define backward suffix decay factors
$$\gamma_{t:n} := \prod_{j=t+1}^n \alpha_j \quad (\gamma_{n:n} := 1), \qquad \tilde{\gamma}_{t:n} := \prod_{j=t+1}^n \tilde{\alpha}_j.$$

**Online Computational Model:** At runtime during suffix scanning ($t = 1, \dots, n$), the gate may only read per-step scalar observables from the unedited trajectory—such as $\alpha_t, \beta_t$, $\|S^{\mathrm{old}}_{t-1}\|_F$, $\|S^{\mathrm{old}}_{t-1} k_t\|_2$, $\|v_t\|_2$, $\|D\|_F$, $\gamma$, the rank-$r_0$ sketch $(\hat{c}, \eta)$, and scalar drift magnitudes $(\delta\alpha_t, \delta\beta_t, \delta k_t, \delta v_t)$—using $O(1)$ arithmetic per step (on top of the existing $O(r_0 d)$ sketch). It must NOT form $d \times d$ products or replay $\tilde{S}_t$.

**Idealizations declared in Parts 1–3:** Parts 1–2 assume $\tilde{S}_0 - S^{\mathrm{old}}_0 = D$ already incorporates any $w$-token causal convolution boundary window; Part 3 explicitly analyzes the causal `conv1d` boundary window; Part 4 relaxes worst-case adversarial alignment to analyze $\ell_2$ vs. $\ell_1$ drift scaling and prove exact tightness/impossibility.

**Behavioral Rules:**
- If any stated conjecture or model makes the requested claim impossible, prove the impossibility rigorously, identify the exact missing assumption, and present any result under a modified assumption separately rather than silently substituting it.
- If a proof strategy stalls, switch approaches within task scope and continue. If a genuine blocker prevents resolving one part, complete all remaining parts and state explicitly what could not be proved and why.
- If a follow-up check challenges your result, evaluate it on its merits: if your reasoning still holds, defend it; if you are unsure, investigate further; if you were wrong, acknowledge the exact mistake and repair it.

---

## PART 1 — Exact One-Step Perturbation Telescope & Sharp Scalar-Norm Drift Certificate $B_n$

1. **Prove** the exact recursive decomposition of $E_t := \tilde{S}_t - S^{\mathrm{fix}}_t$ for $t = 1, \dots, n$:
   $$E_t = \tilde{\alpha}_t E_{t-1} \tilde{H}_t + \Delta_t, \qquad E_0 = 0,$$
   giving an explicit closed-form expression for the one-step local perturbation $\Delta_t$ split cleanly into $(\delta\alpha_t, \delta\beta_t, \delta k_t, \delta v_t)$ terms that reference ONLY the unedited/fixed state $S^{\mathrm{fix}}_{t-1}$ (or $S^{\mathrm{old}}_{t-1}$ plus $\|D\|_F$ via $\|S^{\mathrm{fix}}_{t-1} - S^{\mathrm{old}}_{t-1}\|_F \le \gamma_{0:t-1}\|D\|_F$)!
2. **Prove** a tight, computable scalar-norm upper bound $\|E_n\|_F \le B_n$ that:
   - Uses exact **backward contractive decay weights** $\tilde{\gamma}_{t:n}$ (or $\gamma_{t:n}$), NOT a crude $\max_t \alpha_t$,
   - Exploits the exact Frobenius norm of a rank-1 / rank-2 key-perturbation difference $\|u \tilde{k}^\top - u k^\top\|_F = \|u\|_2 \delta k$ and $\|\tilde{k}\tilde{k}^\top - k k^\top\|_2 = \delta k \sqrt{1 - \delta k^2/4} \le \delta k$ (prove the exact identity for unit vectors $\|k\|_2 = \|\tilde{k}\|_2 = 1$!),
   - Avoids replacing $\|S^{\mathrm{old}}_{t-1} k_t\|_2$ with $\|S^{\mathrm{old}}_{t-1}\|_F$ wherever the exact scalar projection norm $\|S^{\mathrm{old}}_{t-1} k_t\|_2$ (already computed during the forward pass!) is strictly tighter!
3. **Prove** whether the resulting per-step bound on $\|\Delta_t\|_F$ is sharp (construct an explicit attaining family in $d \ge 2$ achieving equality up to higher-order $O(\delta^2)$ terms, or exact equality for each single-parameter perturbation $\delta\alpha_t$, $\delta\beta_t$, $\delta k_t$, $\delta v_t$ individually).

---

## PART 2 — Sharp Multi-Layer Decision Rule (APPLY vs. KEEP vs. REPLAY) & The $\gamma \to 0$ Regime

Consider comparing the proxy error $\|S^{\mathrm{proxy}}_n - \tilde{S}_n\|_F = \|\gamma D(I - Q) - E_n\|_F$ against the do-nothing error $\|S^{\mathrm{old}}_n - \tilde{S}_n\|_F = \|\gamma D Q + E_n\|_F$ given $\|E_n\|_F \le B_n$.

1. **Prove or Disprove (Exact Necessary & Sufficient Certificate):** Express the exact Frobenius-squared advantage
   $$A_{\mathrm{ML}} := \|S^{\mathrm{old}}_n - \tilde{S}_n\|_F^2 - \|S^{\mathrm{proxy}}_n - \tilde{S}_n\|_F^2$$
   in closed form in terms of $\gamma$, $\|D\|_F$, $c$, and $\langle D, E_n \rangle_F$. Prove the exact **sharp sufficient condition** on $(c, \gamma \|D\|_F, B_n)$ guaranteeing $A_{\mathrm{ML}} > 0$ for all $\|E_n\|_F \le B_n$, AND construct an explicit attaining $E_n$ showing the threshold constant cannot be tightened using only $\|E_n\|_F \le B_n$.
2. **Exact Combined Rank-$r_0$ Sketch + Drift 3-Way Gate:** Combine Part 2.1 with the exact contractive rank-$r_0$ sketch sandwich $(1-\eta^2)\hat{c} - \eta^2 \le c \le (1-\eta^2)\hat{c} + \eta^2$ to derive the exact **three-way multi-layer runtime gate** (`APPLY_PROXY`, `KEEP_NO_UPDATE`, `FALLBACK_REPLAY`) with **zero single-layer AND zero multi-layer false positives** whenever $\|E_n\|_F \le B_n$.
3. **The Fast-Decay / Signal-Collapse Regime ($\gamma \to 0$):** Prove the exact condition under which:
   - `APPLY_PROXY` can **never** be certified by any worst-case drift bound $B_n > 0$ (identify the exact critical decay threshold $\gamma_{\mathrm{crit}}$ in terms of $B_n / \|D\|_F$), AND
   - Prove the exact **relative-error bound** on `KEEP_NO_UPDATE` vs. `APPLY_PROXY` when $\gamma \|D\|_F \ll \|E_n\|_F$ (specifically bounding how much worse `KEEP_NO_UPDATE` can be than the exact multi-layer state $\tilde{S}_n$, and explaining why abstaining from `APPLY_PROXY` when $\gamma \|D\|_F \le 2 B_n$ eliminates catastrophic `ml_ratio` blowups without losing genuine signal).

---

## PART 3 — Exact `conv1d(k=4)` Causal Boundary Spill Bound ($w = 3$ Tokens)

Suppose a depthwise causal convolution of kernel width $k_{\mathrm{conv}} = w + 1$ ($w = 3$) precedes the projections $(k_t, v_t)$ so that an edit ending at token index $b$ alters the pre-projection states of the next $w$ tokens $t \in \{b+1, \dots, b+w\}$ even in **Layer 0** (where all tokens $t > b+w$ have $\delta\alpha_t = \delta\beta_t = \delta k_t = \delta v_t = 0$).

1. **Prove** the exact tradeoff between:
   - **Strategy S1 (Replay the $w$ spill tokens):** Absorbing $t \in \{b+1, \dots, b+w\}$ into $D_{\mathrm{spill}} := \tilde{S}_{b+w} - S^{\mathrm{old}}_{b+w}$ at cost $O(w d^2)$ (yielding $E_n = 0$ identically at Layer 0!), vs.
   - **Strategy S0 (Skip the $w$ spill tokens):** Starting at $b$ and bounding the spilled boundary error via the exact Layer-0 perturbation bound from Part 1.
2. Prove a sharp lower bound showing that for $w = 3$, Strategy S0 can suffer $O(1)$ relative error even when $c = 1$ (zero later key overlap), whereas Strategy S1 reduces Layer-0 multi-layer error to strictly single-layer error ($E_n = 0$).

---

## PART 4 — Worst-Case $\ell_1$ Triangle Blowup vs. Energy-Weighted / Orthogonal Drift Separation + Verifier

1. **Prove or Disprove (Can an $\ell_2$ bound beat the $\ell_1$ sum $B_n$ unconditionally?):**
   - For worst-case aligned perturbations $\Delta_t$, prove that $\|E_n\|_F$ can **attain** $\sum_{t=1}^n \tilde{\gamma}_{t:n} \|\Delta_t\|_F$ (or exact constant factor), proving it is **impossible** for any unconditional worst-case certificate depending only on scalar norms $(\|\Delta_t\|_F, \tilde{\gamma}_{t:n})$ to beat the $\ell_1$ sum by a factor of $\sqrt{n}$.
   - Conversely, under a **stated relaxation** where local perturbation directions satisfy bounded pairwise inner-product coherence $\langle \tilde{\gamma}_{s:n} \Delta_s \tilde{Q}_{s:n}, \tilde{\gamma}_{t:n} \Delta_t \tilde{Q}_{t:n} \rangle_F \le \kappa \|\Delta_s\|_F \|\Delta_t\|_F \tilde{\gamma}_{s:n} \tilde{\gamma}_{t:n}$ (e.g., $\kappa = 0$ orthogonal / zero-mean random drift), prove the exact tightened RMS certificate $B_n^{(\kappa)}$ showing the $\sqrt{n}$ separation cleanly.
2. **Executable Verifier Script:** Provide a single self-contained Python 3 script (`numpy`) that verifies:
   - Exact algebraic identities in Parts 1, 2, 3, and 4 (`< 1e-12`),
   - Sharpness / attaining families for every bound (unit-key rank-2 identity, one-step perturbations, Part 2.1 attaining $E_n$, Part 3 separation, Part 4 $\ell_1$ attainment + $\kappa$-coherence bound),
   - At least 300 random + extreme/boundary/singular trials ($d \in \{2,\dots,8\}$, $n \in \{1, 2, 5, 24, 64\}$, $\alpha_t \to 0^+$, $\beta_t \in \{0, 1\}$, $\delta k_t \in \{0, 2\}$) confirming zero bound violations and zero false positives of the 3-way gate,
   - Exiting with code `0` iff every assertion passes.
   State plainly whether a runtime was available to execute the script.

## Output Format
Provide numbered parts (`PART 1 — ...` through `PART 4 — ...`), one fenced `python` verification script block (`verify_multilayer_drift.py`), and a compact summary table of exact formulas and constants. Also save the verification script to `verify_multilayer_drift.py` in the current working directory and run it.
