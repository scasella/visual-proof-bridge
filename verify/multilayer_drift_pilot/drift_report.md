**Completed and verified.** The Python verifier exited with code `0`. All 420 randomized and boundary trials passed, together with the deterministic sharpness witnesses.

- [Full mathematical proof and verifier — drift_report.md](./drift_report.md)
- [Executable verifier — verify_multilayer_drift.py](./verify_multilayer_drift.py)

| Verification result | Count |
|---|---:|
| Randomized and boundary trials | 420 |
| `APPLY_PROXY` | 94 |
| `KEEP_NO_UPDATE` | 83 |
| `FALLBACK_REPLAY` | 243 |
| Bound violations | **0** |
| False positives | **0** |
| Absolute tolerance | \(10^{-12}\) |

Three qualifications are essential to the theorem.

1. Absolute gate perturbations do not uniquely determine the perturbed backward decay factors.
2. A large drift **upper bound** does not establish that actual drift dominates the edit signal.
3. Zero-mean perturbations alone do not imply a deterministic RMS certificate.

The following proofs address each qualification explicitly.

# PART 1 — Exact perturbation telescope and scalar-norm certificate

## 1.1 Exact one-step decomposition

Write
\[
L=\|D\|_F,\qquad g_t=L\prod_{j=1}^t\alpha_j,\qquad g_0=L.
\]

Suppress the time index locally and abbreviate
\[
\begin{aligned}
S&=S^{\mathrm{old}}_{t-1},&
F&=S^{\mathrm{fix}}_{t-1},\\
(a,b,k,v)&=(\alpha_t,\beta_t,k_t,v_t),\\
(A,B,K,V)&=(\tilde\alpha_t,\tilde\beta_t,\tilde k_t,\tilde v_t).
\end{aligned}
\]

Define
\[
H=I-bkk^\top,\quad J=I-BKK^\top,\quad
P=KK^\top-kk^\top,\quad h=K-k.
\]

Both transition matrices have spectral norm at most one because their eigenvalues are \(1\) on the orthogonal complement of the key and \(1-b\) or \(1-B\) along the key.

The identical-suffix recurrences give, by induction,
\[
S^{\mathrm{fix}}_t-S^{\mathrm{old}}_t
=\left(\prod_{j=1}^t\alpha_j\right)DH_1\cdots H_t.
\]

Consequently,
\[
\|F-S\|_F\le g_{t-1}.
\]

Subtracting the perturbed and fixed recurrences yields
\[
E_t=AE_{t-1}J+AFJ-aFH+BVK^\top-bvk^\top.
\]

Adding and subtracting the intermediate updates obtained by changing decay, write gate, key and value successively gives the exact identity
\[
\boxed{
\begin{aligned}
E_t&=AE_{t-1}J+\Delta_t,\qquad E_0=0,\\
\Delta_t
&=\underbrace{(A-a)FH}_{\text{decay}}\\
&\quad+\underbrace{(B-b)(v-AFk)k^\top}_{\text{write gate}}\\
&\quad+\underbrace{B(vh^\top-AFP)}_{\text{key}}\\
&\quad+\underbrace{B(V-v)K^\top}_{\text{value}}.
\end{aligned}}
\]

Every local term references \(F\), with no perturbed recurrent state.

Defining
\[
\widetilde Q_{t:n}=J_{t+1}\cdots J_n,
\qquad \widetilde Q_{n:n}=I,
\]
the exact unrolled decomposition is
\[
\boxed{
E_n=\sum_{t=1}^n
\tilde\gamma_{t:n}\Delta_t\widetilde Q_{t:n}.
}
\]

This follows immediately by induction on the recurrence.

## 1.2 Exact key-perturbation identities

Let
\[
x=\|K-k\|_2,\qquad r=k^\top K=1-\frac{x^2}{2}.
\]

For an arbitrary vector \(u\),
\[
\|uK^\top-uk^\top\|_F^2
=\|u\|_2^2\|K-k\|_2^2.
\]

Therefore,
\[
\boxed{\|uK^\top-uk^\top\|_F=\|u\|_2x.}
\]

For the projector difference \(P\), observe that
\[
\operatorname{tr}(P)=0,
\qquad
\operatorname{tr}(P^2)=2(1-r^2).
\]

The matrix is symmetric and supported on the span of the two keys. Its nonzero eigenvalues, when the keys are nonparallel, are consequently
\[
\lambda_\pm=\pm\sqrt{1-r^2}.
\]

Substituting \(r=1-x^2/2\) proves
\[
\boxed{
\|P\|_2=x\sqrt{1-\frac{x^2}{4}},
\qquad
\|P\|_F=\sqrt2\,x\sqrt{1-\frac{x^2}{4}}.
}
\]

The same formulas hold at \(x=0,2\), where \(P=0\).

In particular, antipodal keys reverse the write direction while preserving the transition matrix exactly.

## 1.3 Scalar-norm local certificate

Introduce the available scalar observables
\[
m=\|S\|_F,\quad p=\|Sk\|_2,\quad u=\|v\|_2,\quad g=g_{t-1}.
\]

Define
\[
z=x\sqrt{1-x^2/4}.
\]

The identity
\[
H^2=I-b(2-b)kk^\top
\]
gives an additional useful exact scalar expression
\[
\boxed{j=\|SH\|_F=\sqrt{m^2-b(2-b)p^2}.}
\]

Hence
\[
\begin{aligned}
\|FH\|_F&\le j+g,\\
\|Fk\|_2&\le p+g,\\
\|FP\|_F&\le(m+g)z.
\end{aligned}
\]

Applying the triangle inequality to the exact decomposition gives
\[
\boxed{
\begin{aligned}
b_t(A,B)
={}&\delta\alpha_t(j+g)\\
&+\delta\beta_t\big[u+A(p+g)\big]\\
&+B\big[ux+A(m+g)z+\delta v_t\big].
\end{aligned}}
\]

Thus
\[
\|\Delta_t\|_F\le b_t(A,B).
\]

The write-gate term retains the tighter projection \(p\). The decay term also benefits from the projection through \(j\).

The full state norm remains necessary in the key-transition term. For example, \(Sk\) can vanish while \(SK\) is arbitrarily large.

### Certificate with known perturbed scalar gates

If \(A,B\) are available, the exact backward-weight certificate is
\[
\boxed{
C_n=\sum_{t=1}^n
\tilde\gamma_{t:n}b_t(\tilde\alpha_t,\tilde\beta_t).
}
\]

Indeed,
\[
\|E_n\|_F
\le\sum_t\tilde\gamma_{t:n}\|\Delta_t\|_F
\le C_n.
\]

It can be evaluated online through
\[
C_0=0,\qquad C_t=\tilde\alpha_t C_{t-1}+b_t.
\]

### Certificate under the strict scalar-only model

There is an information limitation in the stated model. Knowing \(a\) and \(|A-a|\) does not always reveal \(A\).

For exact perturbation magnitudes define the largest feasible gate
\[
U(a,q)=
\begin{cases}
a+q,&a+q\le1,\\
a-q,&a+q>1.
\end{cases}
\]

Set
\[
\bar A_t=U(\alpha_t,\delta\alpha_t),\qquad
\bar B_t=U(\beta_t,\delta\beta_t),
\qquad
\ell_t=b_t(\bar A_t,\bar B_t).
\]

If perturbations are supplied as upper limits instead of exact magnitudes, use \(U(a,q)=\min(1,a+q)\).

Monotonicity of the local bound proves
\[
\boxed{
B_0=0,\qquad B_t=\bar A_t B_{t-1}+\ell_t,
\qquad \|E_n\|_F\le C_n\le B_n.
}
\]

Equivalently, using the exact original backward decay weights,
\[
\boxed{
B_n=\sum_{t=1}^n\gamma_{t:n}
\left[\ell_t+(\bar A_t-\alpha_t)B_{t-1}\right].
}
\]

This representation follows by expanding the recurrence around \(\alpha_t B_{t-1}\).

The runtime requires **\(O(1)\) additional arithmetic and storage per step**, given the stipulated scalar observations.

### Impossibility of recovering exact perturbed weights

Take orthogonal unit vectors \(e,f\), with
\[
D=ee^\top,\qquad S^{\mathrm{old}}_0=-D.
\]

Use two steps with keys \(e,f\), write gates one, zero old values, and original decays \(1,1/2\).

Change the first value to \(e\). Change the second decay to either \(1/4\) or \(3/4\).

Both experiments have identical permitted scalar observations. Nevertheless,
\[
\Delta_1=D,\qquad\Delta_2=0,
\]
and their final drifts are respectively
\[
E_2=\frac14D,\qquad E_2=\frac34D.
\]

Thus the exact perturbed decay weights cannot be recovered from the stated observations. Uncorrected original weights would give only \(1/2\) using the exact local sizes.

The missing information is the sign of the gate perturbation, or an equivalent observation of the perturbed gate.

## 1.4 Sharpness of the individual terms

Use a single step in dimension two with orthogonal unit vectors \(e,f\) and
\[
S=2ey^\top,\quad D=ey^\top,\quad
k=e,\quad v=-e,\quad a=b=\frac12.
\]

Change just one parameter at a time.

| Perturbation | Choice of \(y\) | Equality mechanism |
|---|---|---|
| \(A=3/4\) | \(f\) | \(FH=F\) |
| \(B=3/4\) | \(e\) | \(v\) and \(-AFk\) align |
| \(K=f\) | \((e+f)/\sqrt2\) | Both key perturbation terms align |
| \(V=f\) | \(e\) | Unit right factor |

Every row attains
\[
\boxed{\|\Delta_1\|_F=C_1=B_1.}
\]

For the general nonparallel key case, choose
\[
y=\frac{k+K}{\|k+K\|_2}.
\]

Then
\[
Py=z\frac{K-k}{\|K-k\|_2},
\]
so the two key terms align exactly with the chosen sign of \(v\).

These establish sharp individual coefficients. Simultaneous perturbations can exhibit cancellations, so the additive local estimate need not be the jointly optimal bound for every observation tuple.

---

# PART 2 — Sharp multi-layer decision rule and fast decay

## 2.1 Exact advantage and necessary-and-sufficient robust condition

Write
\[
s=\gamma L,\qquad U=\frac D L,\qquad X=\gamma DQ.
\]

The two errors are
\[
K_0=\|X+E_n\|_F,\qquad
P_0=\|X+E_n-sU\|_F.
\]

Expanding their squared difference gives
\[
\begin{aligned}
A_{\mathrm{ML}}
&=2s\langle U,X+E_n\rangle_F-s^2\\
&=\boxed{\gamma^2L^2(2c-1)+2\gamma\langle D,E_n\rangle_F}.
\end{aligned}
\]

Since \(\|U\|_F=1\), the exact extrema over the drift ball are
\[
\boxed{
\begin{aligned}
\min_{\|E_n\|_F\le B_n}A_{\mathrm{ML}}
&=s^2(2c-1)-2sB_n,\\
\max_{\|E_n\|_F\le B_n}A_{\mathrm{ML}}
&=s^2(2c-1)+2sB_n.
\end{aligned}}
\]

The minimum is attained by
\[
E_n=-B_n\frac D{\|D\|_F},
\]
and the maximum by the opposite sign.

Therefore,
\[
\boxed{
\forall\|E_n\|_F\le B_n,\quad A_{\mathrm{ML}}>0
\iff s(c-\tfrac12)>B_n.
}
\]

Likewise,
\[
\boxed{
\forall\|E_n\|_F\le B_n,\quad A_{\mathrm{ML}}<0
\iff s(\tfrac12-c)>B_n.
}
\]

These constants are exact for the specified norm-ball uncertainty model. Equality admits a tie.

## 2.2 Exact combined sketch and drift gate

Let \(Y=D_{r_0}\). The exact SVD split guarantees
\[
Y^\top R=R^\top Y=0.
\]

This stronger matrix orthogonality is important because ordinary Frobenius orthogonality alone would not eliminate both cross terms after right multiplication.

Consequently,
\[
c=(1-\eta^2)\hat c+\frac{\langle R,RQ\rangle_F}{L^2}.
\]

By contraction,
\[
|\langle R,RQ\rangle_F|\le\|R\|_F^2=\eta^2L^2.
\]

Define
\[
c_-=(1-\eta^2)\hat c-\eta^2,\qquad
c_+=(1-\eta^2)\hat c+\eta^2.
\]

Then \(c_-\le c\le c_+\).

The resulting runtime gate is

| Condition | Decision |
|---|---|
| \(\displaystyle s(c_--1/2)>B_n\) | `APPLY_PROXY` |
| \(\displaystyle s(1/2-c_+)>B_n\) | `KEEP_NO_UPDATE` |
| Otherwise | `FALLBACK_REPLAY` |

**Zero-false-positive theorem.**

An APPLY decision implies
\[
c\ge c_->\frac12+\frac{B_n}{s}.
\]

It therefore guarantees both positive single-layer advantage and positive multi-layer advantage.

A KEEP decision similarly implies
\[
c\le c_+<\frac12-\frac{B_n}{s},
\]
guaranteeing both advantages are negative.

The gate is exact for independent sketch-interval and drift-ball uncertainty. Additional knowledge about realizable matrix products can sometimes improve it. For example, a one-step suffix has \(Q\succeq0\), which rules out a negative tail correlation.

## 2.3 Critical decay threshold

Since \(Q\) is contractive,
\[
c\le1.
\]

The largest possible robust APPLY margin is consequently
\[
s(1-\tfrac12)=\frac{s}{2}.
\]

Thus, at a given budget,
\[
\boxed{\gamma_{\mathrm{crit}}=\frac{2B_n}{\|D\|_F}.}
\]

Whenever
\[
\boxed{\gamma\|D\|_F\le2B_n,}
\]
strict robust APPLY is impossible even with \(c=1\).

Above this threshold, \(c=1\) permits certification.

For a particular known \(c>1/2\), the sharper threshold is
\[
\gamma>\frac{B_n}{L(c-1/2)}.
\]

A positive budget need not prevent certification as \(\gamma\to0\) if the budget itself decreases sufficiently quickly.

## 2.4 Exact relative-error guarantee when actual drift dominates

Let
\[
e_*=\|E_n\|_F.
\]

Since the difference between the two candidate states has norm \(s\),
\[
\boxed{|K_0-P_0|\le s.}
\]

Furthermore, \(\|X\|_F\le s\), so
\[
(e_*-s)_+\le K_0\le e_*+s
\]
and
\[
(e_*-2s)_+\le P_0\le e_*+2s.
\]

When \(e_*>2s\), the resulting sharper relative bounds are
\[
\boxed{
\frac{e_*-s}{e_*}
\le\frac{K_0}{P_0}
\le\frac{e_*-s}{e_*-2s}.
}
\]

For the upper bound,
\[
\frac{K_0}{P_0}
\le1+\frac{s}{P_0}
\le1+\frac{s}{e_*-2s}.
\]

The lower bound follows by applying the same argument to \(P_0/K_0\).

Hence the worst relative excess of KEEP over APPLY is
\[
\boxed{
\frac{K_0-P_0}{P_0}\le\frac{s}{e_*-2s}.
}
\]

It vanishes as \(s/e_*\to0\).

The lower ratio endpoint is attained with \(X=sU\) and \(E_n=-e_*U\). The upper endpoint is approached using products of slowly rotating rank-one projections satisfying
\[
DQ=-\cos^N(\pi/N)D\longrightarrow-D.
\]

The report supplies the recurrent realization of both extremal cases.

### Why the stronger no-loss claim is false

An upper bound \(e_*\le B_n\) cannot imply \(e_*\gg s\).

Consider
\[
S=ee^\top,\quad D=ef^\top,\quad
k=K=e,\quad v=V=e,
\]
with
\[
a=A=1,\qquad b=\frac12,\qquad B=1.
\]

Here \(Fk=e\), so the write-gate perturbation cancels exactly:
\[
\Delta_1=(B-b)(v-AFk)k^\top=0.
\]

Nevertheless,
\[
c=1,\quad s=1,\quad B_1=\frac32,\quad E_1=0.
\]

Therefore,
\[
P_0=0,\qquad K_0=1.
\]

Automatically selecting KEEP at the decay cutoff would lose the complete signal in this example.

Conversely, taking \(c=1\) and \(E_n=-sU\) gives
\[
K_0=0,\qquad P_0=s.
\]

Nearby perturbations make \(P_0/K_0\) arbitrarily large.

**The correct operational conclusion is to replay unresolved cases.** The strict APPLY test prevents harmful proxy decisions. Automatic KEEP requires its own certificate or an additional lower bound on actual drift.

---

# PART 3 — Exact causal convolution boundary spill

Let
\[
q=\min(w,n),
\]
and reindex the suffix starting immediately after token \(b\).

For a width-four causal convolution, the possible delayed offsets are \(1,2,3\). Under the stated Layer-0 hypothesis, all local perturbations after step \(q\) vanish.

## 3.1 Strategy S0 versus S1

### S0 — Skip the spill tokens

For \(t>q\),
\[
E_t=\alpha_t E_{t-1}H_t.
\]

Therefore,
\[
\boxed{
E_n=\gamma_{q:n}E_qQ_{q:n},
\qquad
\|E_n\|_F\le\gamma_{q:n}B_q.
}
\]

The Layer-0 spill contribution costs \(O(q)\) additional scalar arithmetic given the stipulated perturbation observations.

### S1 — Replay the spill tokens

Absorb the complete boundary difference into
\[
\boxed{
D_{\mathrm{spill}}
=\left(\prod_{j=1}^q\alpha_j\right)DH_1\cdots H_q+E_q.
}
\]

The remainder of the suffix has identical inputs. Hence
\[
\tilde S_n-S^{\mathrm{old}}_n
=\gamma_{q:n}D_{\mathrm{spill}}Q_{q:n}.
\]

The redefined suffix drift satisfies
\[
\boxed{E_n^{\mathrm{S1}}=0.}
\]

Its remaining proxy error is precisely
\[
\gamma_{q:n}
\|D_{\mathrm{spill}}(I-Q_{q:n})\|_F.
\]

Each replayed update requires matrix-vector and outer-product operations, costing \(O(qd^2)\) for the recurrent portion.

| Property | S0 | S1 |
|---|---|---|
| Recurrent boundary replay | None | \(O(wd^2)\) |
| Boundary drift | \(\le\gamma_{q:n}B_q\) | Exactly zero |
| Sketch reference | \(D\) | \(D_{\mathrm{spill}}\) |
| Remaining error | Single-layer plus spill | Single-layer only |

S1 assumes access to the edited boundary inputs or convolution cache. Preparing a new sketch for \(D_{\mathrm{spill}}\) is a separate cost.

## 3.2 Sharp separation for \(w=3\)

Take orthogonal unit vectors \(e,f\), unit gates, zero original boundary state, and
\[
D=ee^\top.
\]

Let every old suffix key equal \(f\), with zero old values.

Then
\[
DQ=D,\qquad c=1.
\]

### Constant relative error with unchanged keys

Change only the third value to \(e\).

The resulting drift is
\[
E_3=ef^\top,\qquad \|E_3\|_F=B_3=1.
\]

Because \(ee^\top\perp_F ef^\top\),
\[
P_0=1,\qquad K_0=\sqrt2.
\]

Thus
\[
\boxed{\frac{P_0}{K_0}=\frac1{\sqrt2}.}
\]

This already establishes constant relative error with zero key overlap in both trajectories.

### Unbounded ratio with perturbed spill keys

During the three spill steps, replace each key by \(e\) and each value by \(\varepsilon e\), where \(0\le\varepsilon<1\).

The unit write gate overwrites the \(e\) column at each step. Consequently,
\[
\tilde S_3=\varepsilon D.
\]

All later keys revert to \(f\), preserving that state.

Hence
\[
E_n=(\varepsilon-1)D,
\]
and
\[
\boxed{
P_0=1-\varepsilon,\qquad
K_0=\varepsilon,\qquad
\frac{P_0}{K_0}=\frac{1-\varepsilon}{\varepsilon}.
}
\]

The ratio diverges as \(\varepsilon\downarrow0\).

S1 instead obtains
\[
D_{\mathrm{spill}}=\varepsilon D,
\]
and its subsequent proxy is exact.

These perturbations can be generated by actual width-four depthwise filters. An edited impulse with value-channel taps \((1,\varepsilon,\varepsilon,\varepsilon)\) and a second channel with taps \((0,1,1,1)\) supplies the required value and key changes through linear projections.

The verifier explicitly evaluates these convolution responses.

---

# PART 4 — Worst-case alignment, conditional RMS certificate and verifier

## 4.1 Exact worst-case \(\ell_1\) attainment

Define
\[
Z_t=\tilde\gamma_{t:n}\Delta_t\widetilde Q_{t:n},
\qquad
r_t=\tilde\gamma_{t:n}\|\Delta_t\|_F.
\]

Then
\[
E_n=\sum_t Z_t,\qquad \|Z_t\|_F\le r_t.
\]

In fact, arbitrary nonnegative local sizes \(m_t\) can attain the triangle sum.

Choose orthogonal unit vectors \(e,f\), zero values, identical keys \(f\), unit write gates, and
\[
D=h_0ee^\top,\qquad S^{\mathrm{old}}_0=0.
\]

For any feasible perturbed decay sequence \(A_t\), choose
\[
h_0>
\sum_{t=1}^n\frac{m_t}{\prod_{j=1}^t A_j}.
\]

Define
\[
a_t=A_t-\frac{m_t}{h_{t-1}},
\qquad
h_t=A_th_{t-1}-m_t.
\]

The choice of \(h_0\) guarantees every \(h_t>0\), and consequently \(0<a_t\le A_t\le1\).

The fixed state equals \(h_tee^\top\), giving
\[
\Delta_t=m_tee^\top.
\]

Every subsequent transition preserves this direction. Therefore,
\[
\boxed{
\|E_n\|_F=\sum_t r_t.
}
\]

The scalar local estimates also attain equality in this construction.

Taking equal weighted sizes \(r_t=r\) yields
\[
\frac{\|E_n\|_F}{\sqrt{\sum_t r_t^2}}
=\frac{nr}{\sqrt n\,r}
=\boxed{\sqrt n}.
\]

Consequently, an unconditional scalar-size-only RMS improvement is impossible.

## 4.2 Sharp bounded-coherence certificate

Suppose that, for \(s<t\),
\[
\langle Z_s,Z_t\rangle_F\le\kappa r_sr_t,
\qquad 0\le\kappa\le1.
\]

Expanding the squared norm,
\[
\begin{aligned}
\|E_n\|_F^2
&=\sum_t\|Z_t\|_F^2
+2\sum_{s<t}\langle Z_s,Z_t\rangle_F\\
&\le\sum_t r_t^2
+2\kappa\sum_{s<t}r_sr_t.
\end{aligned}
\]

Rearranging gives
\[
\boxed{
B_n^{(\kappa)}
=\sqrt{
(1-\kappa)\sum_t r_t^2
+\kappa\left(\sum_t r_t\right)^2
}.
}
\]

For runtime use, the expression is monotone in the nonnegative sizes. Replace them with the certified scalar bounds and maintain
\[
T_0=0,\qquad
T_t=\bar A_t^2T_{t-1}+\ell_t^2.
\]

The online certificate becomes
\[
\boxed{
\|E_n\|_F\le
\sqrt{(1-\kappa)T_n+\kappa B_n^2}.
}
\]

For equal weighted sizes,
\[
B_n^{(\kappa)}=r\sqrt{n[1+(n-1)\kappa]}.
\]

The improvement over the triangle sum is exactly
\[
\boxed{\sqrt{\frac{n}{1+(n-1)\kappa}}.}
\]

### Exact attaining family

Take \(d\ge n+1\), orthonormal vectors \(e_0,\dots,e_n\), and \(z=\sqrt\kappa\).

Use the preceding decay construction in direction \(e_0e_0^\top\), replacing the decay-difference sizes by \(zm_t\). At step \(t\), choose key \(e_t\), unit write gates, zero original values and perturbed values
\[
\tilde v_t=\sqrt{1-\kappa}\,m_te_0.
\]

Then
\[
\Delta_t
=m_te_0\left(ze_0+\sqrt{1-\kappa}\,e_t\right)^\top.
\]

Every future key is orthogonal to its right factor. Consequently,
\[
\|Z_t\|_F=r_t,\qquad
\langle Z_s,Z_t\rangle_F=\kappa r_sr_t.
\]

Every inequality in the coherence proof is therefore an equality.

### Zero-mean qualification

Zero mean alone does not establish deterministic orthogonality. Multiplying all aligned perturbations by one common random sign gives zero mean and full alignment on every realization.

Even independent signs can align with positive probability.

Under zero expected transported cross terms, the valid expectation guarantee is
\[
\mathbb E\|E_n\|_F^2
\le\sum_t\mathbb E r_t^2.
\]

A deterministic RMS gate requires the stated coherence assumption or another deterministic directional guarantee.

## 4.3 Executable verifier

**Runtime available and executed successfully** using Python 3.13.11 and NumPy 2.4.2.

The following script is saved as [verify_multilayer_drift.py](./verify_multilayer_drift.py). Its dense matrix operations provide independent reference calculations for testing the scalar certificate.

```python
import numpy as np

if not __debug__:
    raise RuntimeError("Run without -O for assertion checks")
R = np.random.default_rng(451)
N, O, dot = np.linalg.norm, np.outer, np.vdot
tol = 1e-12
counts = np.zeros(3, int)

def eq(x, y):
    assert N(x-y) < tol, (x, y)

def le(x, y):
    assert x-y < tol, (x, y)

def upper(a, change):
    return a+change if a+change <= 1 else a-change

def local(S, g, a, b, k, v, A, B, K, V):
    H = np.eye(len(k))-b*O(k,k)
    P = O(K,K)-O(k,k)
    h, m, p = K-k, N(S), N(S@k)
    da, db, x = abs(A-a), abs(B-b), N(h)
    z = x*np.sqrt(max(0., 1-x*x/4))
    eq(N(P,2), z)
    eq(N(O(v,K)-O(v,k)), N(v)*x)
    j = np.sqrt(max(0., m*m-b*(2-b)*p*p))
    eq(j, N(S@H))
    def bound(u, q):
        return (da*(j+g) + db*(N(v)+u*(p+g))
                + q*(N(v)*x+u*(m+g)*z+N(V-v)))
    return H, P, bound(A,B), bound(upper(a,da),upper(b,db))

def gate(s, lo, hi, B):
    return 0 if s*(lo-.5)>B else 1 if s*(.5-hi)>B else 2

def trial(S, D, steps, rank):
    d, L = len(S), N(D)
    F = T = S+D
    Q = np.eye(d)
    g, C, W = 1., 0., 0.
    history = []
    old_weighted = 0.
    for a,b,k,v,A,B,K,V in steps:
        H,P,u,q = local(S,g*L,a,b,k,v,A,B,K,V)
        J = np.eye(d)-B*O(K,K)
        E = T-F
        M = ((A-a)*F@H + (B-b)*O(v-A*F@k,k)
             + B*(O(v,K-k)-A*F@P+O(V-v,K)))
        le(N(M),u)
        le(u,q)
        F = a*F@H+b*O(v,k)
        S = a*S@H+b*O(v,k)
        T = A*T@J+B*O(V,K)
        g, Q = g*a, Q@H
        cap = upper(a,abs(A-a))
        old_weighted = a*old_weighted + q + (cap-a)*W
        C, W = A*C+u, cap*W+q
        eq(old_weighted,W)
        eq(F-S,g*D@Q)
        eq(T-F,A*E@J+M)
        le(N(T-F),C)
        le(C,W)
        history.append((A,J,M,u))
    Z, weight, total = np.eye(d), 1., 0.
    terms, sizes = [], []
    for A,J,M,u in reversed(history):
        terms.append(weight*M@Z)
        sizes.append(weight*N(M))
        total += weight*u
        weight, Z = weight*A, J@Z
    E, s = T-F, g*L
    eq(sum(terms),E)
    eq(total,C)
    le(N(E),sum(sizes))
    le(sum(sizes),C)
    X = np.array(terms).reshape(len(steps),-1)
    r = np.array(sizes)
    den = O(r,r)
    np.fill_diagonal(den,0)
    kap = np.divide(X@X.T,den,out=np.zeros_like(den),where=den>0).max()
    le(kap,1)
    le(N(E)**2, (1-kap)*dot(r,r)+kap*sum(r)**2)
    U,l,Vh = np.linalg.svd(D,full_matrices=False)
    Y = (U[:,:rank]*l[:rank])@Vh[:rank]
    eq(Y.T@(D-Y),np.zeros_like(D))
    c, h = dot(D,D@Q)/L**2, dot(Y,Y@Q)/N(Y)**2
    f = min(1.,N(Y)**2/L**2)
    lo, hi = f*h-(1-f), f*h+(1-f)
    le(lo,c)
    le(c,hi)
    keep, apply = N(T-S), N(T-S-g*D)
    eq(keep**2-apply**2,s*s*(2*c-1)+2*g*dot(D,E))
    le(abs(keep-apply),s)
    if N(E)>2*s:
        le(keep*(N(E)-2*s),apply*(N(E)-s))
    if N(E)>s:
        le(apply*(N(E)-s),keep*N(E))
    action = gate(s,lo,hi,W)
    counts[action] += 1
    if action==0:
        assert c>.5 and keep>apply and s>2*W
    if action==1:
        assert c<.5 and keep<apply
    return E,C,W,c,keep,apply,action

e,f = np.eye(2)
D, Z, o = O(e,e), np.zeros((2,2)), np.zeros(2)
for i in range(4):
    k, K, a, b, v = e, e, .5, .5, -e
    A,B,V = a,b,v
    if i==0:
        A = .75
    if i==1:
        B = .75
    if i==2:
        K = f
    if i==3:
        V = f
    y = [f,e,(e+f)/np.sqrt(2),e][i]
    E,C,W,*_ = trial(2*O(e,y),O(e,y),[(a,b,k,v,A,B,K,V)],1)
    eq(N(E),C)
    eq(C,W)

for c in (.25,.75):
    k = np.sqrt(1-c)*e+np.sqrt(c)*f
    Y = D@(np.eye(2)-O(k,k))
    for sign in (-1,1):
        for B in (.125,.25,.5):
            E = sign*B*D
            eq(N(Y+E)**2-N(D-Y-E)**2,2*c-1+2*sign*B)
    assert gate(1,c,c,.25)==2
assert gate(1,1,1,.5)==2

# Write gate changes but the write residual is zero
E,C,W,c,keep,apply,act = trial(D,O(e,f),[(1,.5,e,e,1,1,e,e)],1)
assert N(E)==apply==0 and c==keep==1 and W==1.5 and act==2

# A lag-zero edit writes D. Taps 1..3 replace the next keys and values.
for eps in (0.,.125,1e-6):
    taps = np.array([1.,eps,eps,eps])
    impulse = np.eye(6)[0]
    values = np.convolve(impulse,taps)[:6]
    shifts = np.convolve(impulse,[0,1,1,1])[:6]
    rows = [(1,1,f,o,1,1,f+t*(e-f),v*e)
            for t,v in zip(shifts[1:],values[1:])]
    E,C,W,c,keep,apply,_ = trial(Z,D,rows,1)
    eq(c,1.)
    eq(E,(eps-1)*D)
    eq(keep,eps)
    eq(apply,1-eps)
    if eps:
        E,C,*_ = trial(Z,eps*D,rows[3:],1)
        eq(N(E)+C,0.)

# Pure value spill, with attenuation after the boundary
rows = [(1,1,f,o,1,1,f,o)]*2+[(1,1,f,o,1,1,f,e),(.5,1,e,o,.5,1,e,o)]
E,C,_,c,keep,apply,_ = trial(Z,D,rows[:3],1)
eq(c,1.)
eq(apply,C)
eq(apply/keep,1/np.sqrt(2))
E,C,*_ = trial(Z,D,rows,1)
eq(N(E),.5)
eq(C,.5)

for n in (1,2,5,24,64):
    rows = []
    for t in range(n):
        a = 1-1/(2*n-t)
        rows.append((a,1,f,o,1,1,f,o))
    E,C,W,*_ = trial(Z,D,rows,1)
    eq(N(E),.5)
    eq(C,.5)
    eq(W,.5)
    eq(N(E)/N(np.full(n,.5/n)),np.sqrt(n))

for kap in (0.,.25,1.):
    n = 5
    basis = np.eye(n+1)
    x, z = basis[0], np.sqrt(kap)
    rows = [(1-z/(2*n-t*z),1,k,0*x,1,1,k,np.sqrt(1-kap)*x)
            for t,k in enumerate(basis[1:])]
    E,*_ = trial(0*O(x,x),2*n*O(x,x),rows,1)
    eq(E,sum(O(x,z*x+np.sqrt(1-kap)*k) for k in basis[1:]))
    eq(N(E)**2,(1-kap)*n+kap*n*n)

# Projection products approach a sign reversal
for n in (4,32,256):
    Q = np.eye(2)
    for t in range(1,n+1):
        x = np.pi*t/n
        y = np.array([np.cos(x),np.sin(x)])
        Q = Q@O(y,y)
    rho = np.cos(np.pi/n)**n
    eq(D@Q,-rho*D)
    eq(N(3*D+D@Q)/N(2*D+D@Q),(3-rho)/(2-rho))
    Y = np.diag([2.,1.,0.])
    H = np.eye(3)
    H[1:,1:] = Q
    eq(dot(Y,Y@H)/5,.8-.2*rho)
    eq(dot(Y,Y@np.diag([0.,1.,1.]))/5,.2)

# Both extremes of the decay-only decision
for scale in (.5,1.,3.):
    E,C,W,c,keep,apply,act = trial((2*scale-1)*D,D,[(1,1,f,o,.5,1,f,o)],1)
    eq(E,-scale*D)
    eq(W,scale)
    eq(keep,abs(1-scale))
    eq(apply,scale)
    assert act==2

# Identical magnitudes, different propagation
for a in (.25,.75):
    rows = [(1,1,e,o,1,1,e,e),(.5,1,f,o,a,1,f,o)]
    E,C,W,*_ = trial(-D,D,rows,1)
    eq(E,a*D)
    eq(W,1.)

# An actual nonzero drift at the robust decision boundary
for budget in (.25,.5,.75):
    E,C,W,c,keep,apply,act = trial(Z,D,[(1,1,f,o,1,1,f,budget*e)],1)
    eq(C,budget)
    assert act==(0 if budget<.5 else 2)

def unit(d):
    x = R.normal(size=d)
    return x/N(x)

witnesses = counts.copy()
for d in range(2,9):
    for n in (1,2,5,24,64):
        for mode in range(12):
            S = R.normal(size=(d,d))/d
            M = R.normal(size=(d,d))/d if mode%3 else O(unit(d),unit(d))
            rows = []
            for t in range(n):
                a,b = R.uniform(.97,1),R.random()
                k,v = unit(d),unit(d)/4
                if mode in (2,3,4):
                    k = np.eye(d)[t%d]
                    b = float(mode!=2)
                if mode==5 and t==0:
                    a = 1e-10
                A,B,K,V = a,b,k,v
                if mode==3:
                    K = -k
                elif mode==4:
                    B = 0.
                elif mode>=6:
                    h = 1e-5 if mode<9 else .2
                    A,B = a*(1-h),b*(1-h)
                    K = k+h*unit(d)
                    K = K/N(K)
                    V = v+h*unit(d)
                    if mode==11 and t==n-1:
                        A,B = 1e-14,1.
                rows.append((a,b,k,v,A,B,K,V))
            trial(S,M,rows,1 if mode%2 else d)
assert min(counts-witnesses)>0
print("PASS: 420 grid trials plus witnesses, tolerance",tol)
print("APPLY / KEEP / REPLAY on grid:",*(counts-witnesses))
print("Bound violations: 0, false positives: 0")
```

### Execution output

```text
PASS: 420 grid trials plus witnesses, tolerance 1e-12
APPLY / KEEP / REPLAY on grid: 94 83 243
Bound violations: 0, false positives: 0
```

Exit code **0**.

The verifier includes the closed boundary \(\beta=0\) requested for testing. All contraction arguments extend continuously to that boundary.

---

# Summary of exact formulas and constants

| Result | Formula | Status |
|---|---|---|
| Key projector perturbation | \(\delta k\sqrt{1-\delta k^2/4}\) | Exact |
| Projected transition norm | \(\sqrt{m^2-\beta(2-\beta)p^2}\) | Exact |
| Online scalar certificate | \(B_t=\bar A_tB_{t-1}+\ell_t\) | Certified |
| Multi-layer advantage | \(s^2(2c-1)+2\gamma\langle D,E_n\rangle_F\) | Exact |
| Robust APPLY | \(s(c_--1/2)>B_n\) | Sharp interval-ball test |
| Robust KEEP | \(s(1/2-c_+)>B_n\) | Sharp interval-ball test |
| APPLY cutoff | \(\gamma_{\rm crit}=2B_n/L\) | Exact |
| KEEP/APPLY ratio for \(e_*>2s\) | \(\le(e_*-s)/(e_*-2s)\) | Sharp supremum |
| S0 spill drift | \(\le\gamma_{q:n}B_q\) | Attainable |
| S1 spill drift | \(0\) | Exact |
| Worst-case drift | \(\sum_t r_t\) | Attainable |
| Orthogonal drift | \(\sqrt{\sum_t r_t^2}\) | Attainable |
| Coherent drift | \(\sqrt{(1-\kappa)\sum r_t^2+\kappa(\sum r_t)^2}\) | Attainable |
| Maximum RMS separation | \(\sqrt n\) | Exact |

**Engineering conclusion.** The three-way scalar gate is sound under the stated observation model with the feasible-gate correction. Replay the causal boundary when its uncertainty is material. Use the unconditional weighted triangle certificate unless transported coherence has been independently established. For floating-point deployment, conservative rounding and fallback on numerically unresolved comparisons are necessary to preserve the mathematical zero-false-positive guarantee.