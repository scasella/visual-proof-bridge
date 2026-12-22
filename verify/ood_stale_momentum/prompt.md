# Formal Proof & Verifier Specification: Stability, Sharp Convergence Rates & Off-Slice Switching Mirages for 1-Step Stale-Gradient Heavy-Ball Momentum

## Setup and Definitions

Fix a dimensionless curvature-step-size parameter $\alpha := \eta \lambda > 0$ and a momentum parameter $\beta \in [0, 1)$. Consider **1-step stale-gradient Heavy-Ball momentum** on a scalar quadratic objective $f(x) = \frac{1}{2}\lambda x^2$ ($\lambda > 0$), where the gradient evaluated at step $t$ is delayed by $\tau = 1$ step:
$$x_{t+1} = x_t - \eta \nabla f(x_{t-1}) + \beta(x_t - x_{t-1}) = (1 + \beta) x_t - (\alpha + \beta) x_{t-1}, \qquad t \ge 1,$$
with initial state $z_1 = (x_1, x_0)^\top \in \mathbb{R}^2 \setminus \{0\}$. Define its companion matrix $M(\alpha, \beta) \in \mathbb{R}^{2 \times 2}$ and asymptotic convergence factor (spectral radius) $\rho(\alpha, \beta)$:
$$M(\alpha, \beta) := \begin{pmatrix} 1 + \beta & -(\alpha + \beta) \\ 1 & 0 \end{pmatrix}, \qquad \rho(\alpha, \beta) := \max\{|\mu_1|, |\mu_2|\},$$
where $\mu_1, \mu_2 \in \mathbb{C}$ are the roots of the characteristic polynomial $P(\mu) = \mu^2 - (1 + \beta)\mu + (\alpha + \beta) = 0$.

Define the zero-momentum stale-gradient baseline $\rho_0(\alpha) := \rho(\alpha, 0)$ (for $\beta = 0$, $x_{t+1} = x_t - \alpha x_{t-1}$).

**Domain:** Plotted parameter box $(\alpha, \beta) \in (0, 1.5] \times [0, 0.99]$.

**Idealizations declared in Parts 1–3:** Parts 1–3 analyze constant scalar curvature $\alpha$, fixed unit staleness $\tau = 1$, and exact noiseless arithmetic. Part 4 relaxes these idealizations to test switching/time-varying curvature $\alpha_t$ and heterogeneous staleness $\tau_t \in \{0, 1, 2\}$.

**Behavioral Rules:**
- If any stated conjecture or model makes the requested claim impossible, prove the impossibility rigorously, identify the exact missing assumption, and present any result under a modified assumption separately rather than silently substituting it.
- If a proof strategy stalls, switch approaches within task scope and continue. If a genuine blocker prevents resolving one part, complete all remaining parts and state explicitly what could not be proved and why.
- If a follow-up check challenges your result, evaluate it on its merits: if your reasoning still holds, defend it; if you are unsure, investigate further; if you were wrong, acknowledge the exact mistake and repair it.

---

## PART 1 — Exact Stability Region & Contrast With Non-Stale Momentum ($\tau = 0$)

1. **Prove** the exact necessary and sufficient condition on $(\alpha, \beta) \in (0, \infty) \times [0, 1)$ for asymptotic stability $\rho(\alpha, \beta) < 1$:
   $$\alpha + \beta < 1 \quad \text{(i.e., } 0 < \alpha < 1 - \beta \text{)}.$$
2. **Prove** the exact closed-form piecewise formula for $\rho(\alpha, \beta)$ across all $(\alpha, \beta) \in (0, \infty) \times [0, 1)$, identifying the **critical-damping cusp parabola**
   $$\alpha_{\mathrm{crit}}(\beta) = \frac{(1 - \beta)^2}{4}$$
   where the discriminant $\Delta(\alpha, \beta) = (1+\beta)^2 - 4(\alpha+\beta)$ vanishes, the real-root regime ($\Delta \ge 0$), and the complex-conjugate regime ($\Delta < 0$, where $\rho(\alpha, \beta) = \sqrt{\alpha + \beta}$).
3. **Prove** the sharp stability collapse relative to non-stale Heavy-Ball ($\tau = 0$, stable for $\alpha < 2(1+\beta)$): show that adding a single step of gradient staleness reduces the maximum stable step size by factor $\frac{2(1+\beta)}{1-\beta}$, which diverges to $+\infty$ as $\beta \to 1^-$.

---

## PART 2 — When Does Momentum Actually Help vs. Hurt Under Staleness? (Exact Win/Lose Phase Boundary)

1. **Prove or Disprove:** For fixed $\alpha \in (0, 1)$, determine the exact set of $(\alpha, \beta)$ with $\beta \in (0, 1)$ where stale momentum strictly beats stale GD ($\rho(\alpha, \beta) < \rho(\alpha, 0)$), ties it ($\rho(\alpha, \beta) = \rho(\alpha, 0)$), or strictly loses ($\rho(\alpha, \beta) > \rho(\alpha, 0)$).
2. **Sharp Minimax Optimum for Fixed $\alpha$:** For any fixed $\alpha \in (0, 1)$, find the exact optimal momentum $\beta^*(\alpha) \in [0, 1)$ minimizing $\rho(\alpha, \beta)$ and the exact minimum rate $\rho^*(\alpha)$. In particular, prove that for $\alpha \ge \frac{1}{4}$, $\beta^*(\alpha) = 0$ (any positive momentum strictly hurts!), while for $0 < \alpha < \frac{1}{4}$, positive momentum helps up to a sharp closed-form cutoff $\beta_{\mathrm{tie}}(\alpha)$ and achieves its unique minimum right on the critical-damping cusp $\beta^*(\alpha) = 1 - 2\sqrt{\alpha}$ with $\rho^*(\alpha) = \sqrt{1 - 2\sqrt{\alpha} + \alpha} = 1 - \sqrt{\alpha}$ (verify or disprove this exact expression!).
3. **Global Minimax Optimum Across an Ill-Conditioned Spectrum $\alpha \in [\alpha_{\min}, \alpha_{\max}]$ ($\kappa = \alpha_{\max}/\alpha_{\min} > 1$):** Derive the exact closed-form optimal $(\eta^*, \beta^*)$ minimizing $\max_{\lambda \in [\lambda_{\min}, \lambda_{\max}]} \rho(\eta \lambda, \beta)$ for $\tau = 1$, and prove its exact optimal contraction rate as a function of $\kappa$ (comparing directly against $\tau = 1$ stale GD with $\beta = 0$!).

---

## PART 3 — Exact Certified Spectral-Radius Upper & Lower Bounds

For downstream visual witness verification, define two elementary analytical upper bounds $B_{\mathrm{quad}}(\alpha, \beta)$ and $B_{\mathrm{disc}}(\alpha, \beta)$ and prove sharp inequalities certifying $\rho(\alpha, \beta) \le B(\alpha, \beta)$ everywhere on the domain (with equality attained on explicit extremal/singularity loci, and exact residual $= 0$ on the critical-damping cusp). Explicitly certify:
1. An **extremal** pin (e.g., stability cliff / optimal cusp boundary),
2. A realistic **operating point** pin (e.g., $\alpha = 0.09, \beta = 0.30$ inside the momentum-win pocket),
3. A **singularity** pin right on the critical-damping cusp $\alpha = (1-\beta)^2/4$ where $\partial\rho/\partial\alpha$ blows up,
4. A **counterexample** pin in the momentum-hurts zone ($\alpha = 0.35, \beta = 0.40$ where $\beta > 0$ strictly worsens convergence relative to $\beta = 0$ despite $\alpha + \beta < 1$).

---

## PART 4 — Off-Slice Relaxation: Time-Varying Curvature / Switching Instability Mirage + Verifier + `witness_bundle/v1`

1. **Prove by Explicit Minimal Constructive Witness (Joint Spectral Radius Mirage):** Show that even when $(\alpha_0, \beta)$ sits strictly inside the constant-curvature stable region ($\rho(\alpha, \beta) < 1$ for every $\alpha \in [\alpha_0 - \Delta\alpha, \alpha_0 + \Delta\alpha]$), an alternating 2-step curvature sequence $\alpha_t \in \{\alpha_0 - \Delta\alpha, \alpha_0 + \Delta\alpha\}$ can achieve $\rho(M(\alpha_1, \beta) M(\alpha_2, \beta))^{1/2} > 1$ (exponential divergence despite every frozen snapshot being strictly stable!). Give an explicit exact rational witness $(\alpha_1, \alpha_2, \beta)$ and verify $\max(\rho(M(\alpha_1,\beta)), \rho(M(\alpha_2,\beta))) < 1 < \rho(M(\alpha_1,\beta) M(\alpha_2,\beta))^{1/2}$.
2. **Executable Verifier Script + `witness_bundle/v1` JSON:** Write a single self-contained Python 3 script (`verify_stale_momentum.py` using `numpy`) that:
   - Verifies all algebraic identities, stability boundaries, win/lose phase boundary, optimal cusp rate, ill-conditioned minimax theorem, and the Part 4 switching-instability counterexample (`< 1e-12`),
   - Runs $\ge 500$ random + boundary/singularity numerical trials across $(\alpha, \beta, \kappa)$ exiting `0` iff every assertion passes,
   - Emits a deterministic `stale_momentum_witness_bundle.json` conforming strictly to `schema_version: "witness_bundle/v1"` with exact top-level keys: `theorem` (`id`, `title`, `topology` in `{scalar_manifold_2d, mechanical_flow, slice_matrix_nd}`, `slice_disclosure`), `integrity_seal` (`verified: true`, `tolerance`, `checks_passed`, `bound_violations: 0`), `axes` (`[{name, symbol, domain}]`), `pinned_witnesses` (`>=1 kind:"extremal"` + `>=1 kind:"operating_point"`, each with `id, kind, label, coords, metrics`), `phase_boundaries` (`[{id, label, formula}]`), `cegar_off_slice` (`{hidden_axes: [...]}`), and `thin_air_gap` (string). All entries must be certified by the same passing assertions.
   - State plainly whether a runtime was available to execute the script.

Save `verify_stale_momentum.py` in the current working directory, run it so it produces `stale_momentum_witness_bundle.json`, and provide your concise numbered proof + summary table.
