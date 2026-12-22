**Parts 1–3 are proved. Part 4’s proposed two-step counterexample is mathematically impossible.** The shortest destabilizing curvature sequence under fixed unit staleness has period four. I proved minimality and constructed an exact rational witness.

The executable verifier and JSON bundle are complete and validated.

## Deliverables

- [verify_stale_momentum.py](./verify_stale_momentum.py) — self-contained NumPy verifier
- [stale_momentum_witness_bundle.json](./stale_momentum_witness_bundle.json) — validated `witness_bundle/v1`
- [stale_momentum_report.md](./stale_momentum_report.md) — complete numbered proofs and certificates

## 1. Exact stability and convergence factor

Write \(s=1+\beta\), \(q=\alpha+\beta\), and
\[
\Delta=(1-\beta)^2-4\alpha.
\]

The quadratic formula gives
\[
\boxed{
\rho(\alpha,\beta)=
\begin{cases}
\dfrac{1+\beta+\sqrt{\Delta}}2,&\Delta\ge0,\\[5pt]
\sqrt{\alpha+\beta},&\Delta<0.
\end{cases}}
\]

The real roots are positive by their sum and product. Complex-conjugate roots have squared modulus \(q\).

The critical-damping cusp is therefore
\[
\boxed{\alpha_{\rm crit}(\beta)=\frac{(1-\beta)^2}{4}}.
\]

By the quadratic Jury criterion, stability requires
\[
1-s+q>0,\quad 1+s+q>0,\quad 1-q>0.
\]

The first two hold automatically. Consequently,
\[
\boxed{\rho<1\iff \alpha+\beta<1.}
\]

For fresh Heavy-Ball, the characteristic polynomial is
\[
\mu^2-(1+\beta-\alpha)\mu+\beta.
\]
The same criterion yields \(0<\alpha<2(1+\beta)\).

Thus the ratio of stable step-size suprema is
\[
\boxed{\frac{2(1+\beta)}{1-\beta}\longrightarrow+\infty.}
\]

## 2. Exact momentum tradeoffs

### 2.1 Win, tie and loss

For \(0<\alpha<1/4\), differentiation on the real-root branch gives
\[
\frac{\partial\rho}{\partial\beta}
=\frac12\left(1-\frac{1-\beta}
{\sqrt{(1-\beta)^2-4\alpha}}\right)<0.
\]

The complex branch is strictly increasing. Its unique positive crossing with the baseline satisfies
\[
\sqrt{\alpha+\beta_{\rm tie}}=\rho_0.
\]

Hence
\[
\boxed{\beta_{\rm tie}(\alpha)
=\frac{1-4\alpha+\sqrt{1-4\alpha}}{2}.}
\]

| Curvature | Positive momentum | Verdict |
|---|---|---|
| \(0<\alpha<1/4\) | \(\beta<\beta_{\rm tie}\) | Strict win |
| \(0<\alpha<1/4\) | \(\beta=\beta_{\rm tie}\) | Tie |
| \(0<\alpha<1/4\) | \(\beta>\beta_{\rm tie}\) | Strict loss |
| \(\alpha\ge1/4\) | Any \(\beta>0\) | Strict loss |

Zero momentum always ties the baseline.

### 2.2 Unique fixed-curvature optimum

The decreasing and increasing branches meet at the cusp. Therefore
\[
\boxed{
\beta^*(\alpha)=
\begin{cases}
1-2\sqrt\alpha,&\alpha<1/4,\\
0,&\alpha\ge1/4,
\end{cases}}
\]

and
\[
\boxed{
\rho^*(\alpha)=
\begin{cases}
1-\sqrt\alpha,&\alpha<1/4,\\
\sqrt\alpha,&\alpha\ge1/4.
\end{cases}}
\]

Your proposed expression is correct because
\[
\sqrt{1-2\sqrt\alpha+\alpha}=1-\sqrt\alpha
\]
on the specified interval.

### 2.3 Global spectral minimax optimum

Let \(a=\eta\lambda_{\min}\) and \(\kappa=\lambda_{\max}/\lambda_{\min}>1\).

For \(r\ge(1+\beta)/2\), the exact radius sublevel set is
\[
\rho(\alpha,\beta)\le r
\iff
(1-r)(r-\beta)\le\alpha\le r^2-\beta.
\]

This follows from \(P(r)\ge0\) and \(q\le r^2\), using the two root regimes.

Covering the entire spectral interval requires
\[
\kappa(1-r)(r-\beta)\le r^2-\beta.
\]

Set \(r=\kappa/(\kappa+1)\). The difference between the left and right sides becomes
\[
\beta(1-r)\ge0.
\]

Feasibility forces \(\beta=0\), and then both endpoints must attain equality.

Therefore the unique global optimum is
\[
\boxed{
\eta^*=\frac{\lambda_{\max}}
{(\lambda_{\min}+\lambda_{\max})^2},
\qquad\beta^*=0,
\qquad\rho^*_{\rm worst}=\frac{\kappa}{\kappa+1}.}
\]

**Positive momentum provides no minimax acceleration over optimally tuned stale GD**, despite its strict advantage at individual low curvatures.

## 3. Certified sharp bounds

Define
\[
h=\frac{1+\beta}{2},\qquad
d=h^2-q,\qquad d_+=\max(d,0).
\]

Choose the elementary bounds
\[
\boxed{
\begin{aligned}
L&=\max(h,\sqrt q),\\
B_{\rm quad}&=\sqrt{q+4h\sqrt{d_+}},\\
B_{\rm disc}&=h+\sqrt{|d|}.
\end{aligned}}
\]

Then
\[
\boxed{L\le\rho\le\min(B_{\rm quad},B_{\rm disc})=\rho.}
\]

**Proof.** The root sum and product give the lower bound. For \(d\ge0\),
\[
\rho=B_{\rm disc},\qquad
\rho^2=q+2\rho\sqrt d\le q+4h\sqrt d.
\]

For \(d<0\),
\[
\rho=L=B_{\rm quad}
=\sqrt{h^2+|d|}<B_{\rm disc}.
\]

All bounds coincide at \(d=0\), giving exactly zero residual.

The cusp is singular from the real-root side because
\[
\frac{\partial\rho}{\partial\alpha}
=-\frac1{2\sqrt d}\longrightarrow-\infty.
\]

### Certified witness pins

| Pin | \((\alpha,\beta)\) | \(\rho_0\) | \(\rho\) | \(B_{\rm quad}\) | \(B_{\rm disc}\) |
|---|---|---:|---:|---:|---:|
| Extremal cliff | (0.75, 0.25) | 0.866025 | 1.000000 | 1.000000 | 1.405625 |
| Operating point | (0.09, 0.30) | 0.900000 | **0.830278** | 0.926672 | 0.830278 |
| Singular optimum | (0.09, 0.40) | 0.900000 | **0.700000** | 0.700000 | 0.700000 |
| Counterexample | (0.35, 0.40) | 0.591608 | **0.866025** | 0.866025 | 1.209902 |

## 4. Switching instability and impossibility certificate

### 4.1 Requested period-two witness — impossible

Let \(q_i=\alpha_i+\beta\in(\beta,1)\).

The two-step product has trace and determinant
\[
T=s^2-q_1-q_2,\qquad D=q_1q_2<1.
\]

Its remaining Jury margins are
\[
1-T+D=(1+q_1)(1+q_2)-s^2>0,
\]
\[
1+T+D=s^2+(1-q_1)(1-q_2)>0.
\]

Therefore
\[
\boxed{\rho(M_1M_2)^{1/2}<1}
\]
for every admissible pair.

No rational or real witness satisfying the original request exists.

### 4.2 Period three is also impossible

For three steps,
\[
T=s^3-s(q_1+q_2+q_3),\qquad D=q_1q_2q_3.
\]

The margin \(1-T+D\) increases strictly in every \(q_i\), attaining zero at the excluded corner \(q_i=\beta\).

The other margin decreases in every \(q_i\), with limiting minimum
\[
2+s^3-3s=(s-1)^2(s+2)\ge0.
\]

Both margins are strictly positive in the admissible interior.

### 4.3 Minimal corrected witness — period four

Relax only the period restriction. Choose
\[
\boxed{\beta=\frac14,\quad
\alpha_L=\frac1{20},\quad
\alpha_H=\frac7{10}.}
\]

Every frozen curvature in this interval is strictly stable:
\[
\max_{\alpha\in[\alpha_L,\alpha_H]}\rho
=\sqrt{\frac{19}{20}}
\approx0.9746794345<1.
\]

Repeat the sequence \((L,H,H,H)\). For \(W=M_H^3M_L\), exact multiplication gives
\[
\operatorname{tr}W=-\frac{331}{256},
\qquad
\det W=\frac{20577}{80000}.
\]

Consequently,
\[
P_W(-1)=-\frac{5721}{160000}<0.
\]

A real eigenvalue lies below \(-1\), proving exponential divergence along its eigenvector.

\[
\boxed{0.9746794345<1<\rho(W)^{1/4}
=1.0116438653.}
\]

This proves the switching instability phenomenon and establishes **period four as minimal**.

### 4.4 Additional heterogeneous-delay witnesses

The verifier separately certifies two further relaxations.

| Modified model | Repeating sequence | Per-step factor |
|---|---|---:|
| Changing curvature and delay, \(\beta=1/4\) | \((\alpha,\tau)=(3/2,0),(7/10,1)\) | 1.155221 |
| Changing delay alone, \(\alpha=3/5,\ \beta=0\) | \(\tau=(1,2,2,0)\) | 1.009853 |

Every participating frozen system is stable at its respective delay. Exact product certificates appear in the report.

## 5. Executed verification

**A Python runtime was available.** I executed the verifier successfully using Python 3.13.11 and NumPy 2.4.2.

| Verification item | Result |
|---|---:|
| Seeded random trial groups | 1,024 |
| Passing checks | 124,303 |
| Maximum numerical residual | \(9.992\times10^{-15}\) |
| Required tolerance | \(10^{-12}\) |
| Bound violations | **0** |
| External bundle validator | **PASS** |
| Deterministic byte-for-byte regeneration | **PASS** |
| Exit code | **0** |

Reproduce with:

```bash
python3 verify_stale_momentum.py
```

The integrity seal certifies the proved statements, including the period-two impossibility and corrected period-four witness. All four requested frozen-slice pins are included in the JSON bundle.