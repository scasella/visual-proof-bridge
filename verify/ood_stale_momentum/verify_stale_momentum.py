#!/usr/bin/env python3
"""Deterministic certificates for stale heavy-ball. Run with Python 3 and NumPy."""
import json
import math
import random
from fractions import Fraction as Q
from pathlib import Path

import numpy as np

TOL = 1e-12
TRIALS = 1024
OUTPUT = Path(__file__).with_name("stale_momentum_witness_bundle.json")
checks = 0
worst = 0.0


def check(test, context):
    # Remain active under python -O.
    global checks
    if not test:
        raise AssertionError(context)
    checks += 1


def close(x, y, context):
    global worst
    error = float(np.max(np.abs(np.asarray(x, dtype=float) - np.asarray(y, dtype=float))))
    check(error < TOL, (context, error, x, y))
    worst = max(worst, error)


def matrix(a, b, lag=1):
    return np.array([[1 + b - (a if lag == 0 else 0),
                      -b - (a if lag == 1 else 0)], [Q(1), Q(0)]], dtype=object)


def radius(m):
    return float(max(abs(np.linalg.eigvals(m.astype(float)))))


def rho(a, b):
    # Compute discriminant exactly, including for non-dyadic cusp coordinates.
    disc = (1 - b)**2 - 4*a
    return (float(1+b) + math.sqrt(disc))/2 if disc >= 0 else math.sqrt(a+b)


def bounds(a, b):
    h, q = (1+b)/2, a+b
    d = h*h-q
    if d == 0:
        return (float(h),)*3  # sqrt(h^2) = h exactly before rounding
    return (max(float(h), math.sqrt(q)),
            math.sqrt(float(q) + 4*float(h)*math.sqrt(max(0, d))),
            float(h) + math.sqrt(abs(d)))


def frozen(a, b):
    s, q = 1+b, a+b
    disc = (1-b)**2-4*a
    r = rho(a, b)
    m = matrix(a, b)
    check(disc == s*s-4*q and s*s-disc == 4*q, "discriminant")
    check(np.array_equal(m@m-s*m+q*np.eye(2, dtype=int), np.zeros((2, 2))),
          "companion identity")
    close(np.poly(m.astype(float)), [1, -s, q], "characteristic coefficients")
    if disc == 0:
        nil = m - (s/2)*np.eye(2, dtype=int)
        check(nil[1, 0] == 1 and not (nil@nil).any(), "defective double root")
        close(r, s/2, "cusp")
    else:
        close(radius(m), r, ("frozen eigenvalues", a, b))
    check((r < 1) == (q < 1) and (r == 1) == (q == 1), "stability")
    lo, quad, db = bounds(a, b)
    check(lo <= r <= min(quad, db), "bounds")
    if disc <= 0:
        close([lo, quad], [r, r], "complex equality")
    if disc >= 0:
        close(db, r, "real equality")
    if disc == 0:
        check(lo == quad == db == r, "zero cusp residual")
    return r


def phase(a, b):
    r, base = frozen(a, b), rho(a, Q(0))
    if a < Q(1, 4):
        cut = base*base-float(a)
        close(cut, base*math.sqrt(1-4*a), "tie formula")
        opt = 1-2*math.sqrt(a)
        best = 1-math.sqrt(a)
        close(best**2, float(a)+opt, "optimal radius squared")
        check(0 < opt < cut < 1, "cutoff ordering")
        # Compare 2*b - u with sqrt(u) without a floating-point tie band.
        u = 1-4*a
        sign = max(Q(0), 2*b-u)**2-u
    else:
        sign, best = b, math.sqrt(a)
    if b == 0 or sign == 0:
        close(r, base, "tie")
    else:
        check((r < base) if sign < 0 else (r > base), ("phase", a, b))
    check(r >= best-TOL, "fixed-alpha optimum")
    return r


def spectrum(k, a, b):
    # Normalize lambda_min to 1. Test optimal design and an arbitrary competitor.
    r = k/(k+1)
    amin, amax = r*(1-r), r*r
    check(k*amin == amax and r > Q(1, 2), "optimal endpoints")
    close([rho(amin, Q(0)), rho(amax, Q(0))], [r, r], "equalization")
    check(amin < Q(1, 4) < amax, "cusp bracket")
    for j in range(9):
        x = amin+(amax-amin)*j/8
        check(rho(x, Q(0)) <= float(r)+TOL, "optimal spectrum")
    R = max(rho(a, b), rho(k*a, b))
    check(R >= float(r)-TOL, "minimax lower bound")
    for j in range(1, 8):
        check(rho(a+(k-1)*a*j/8, b) <= R+TOL, "endpoint maximum")
    # Exact feasibility at target r, independent of floating point.
    L, U = (1-r)*(r-b), r*r-b
    check(k*L-U == b*(1-r), "minimax obstruction")
    check(r*r-(1+b)*r+a+b == a-L, "lower endpoint polynomial")
    if r >= (1+b)/2:
        close([rho(L, b), rho(U, b)], [r, r], "sublevel endpoints")
        if b > 0:
            check(rho(k*L, b) > float(r), "matching slow mode worsens fast mode")
    check((r >= (1+b)/2 and a >= L and k*a <= U) == (b == 0 and a == amin),
          "unique optimum")


def short_word(alphas, b):
    s = 1+b
    qs = [a+b for a in alphas]
    n = len(qs)
    prod = np.eye(2, dtype=int)
    for a in alphas:
        prod = matrix(a, b) @ prod
    t = s**n - s**(n-2)*sum(qs)
    d = math.prod(qs)
    check(np.trace(prod) == t and prod[0, 0]*prod[1, 1]-prod[0, 1]*prod[1, 0] == d,
          "short product coefficients")
    check(0 < d < 1 and 1-t+d > 0 and 1+t+d > 0, "short product Jury")
    if n == 2:
        x, y = qs
        check(1-t+d == (1+x)*(1+y)-s*s and 1+t+d == (1-x)*(1-y)+s*s,
              "period two identities")
    else:
        check(1+t+d > (s-1)**2*(s+2) and 1-t+d > 0, "period three margins")
    check(radius(prod) < 1, "short word eigenvalues")


def trials():
    rng = random.Random(73521)
    for _ in range(TRIALS):
        b = Q(rng.randrange(991), 1000)
        a = Q(rng.randint(1, 15000), 10000)
        phase(a, b)
        s = 1+b
        for offset in (-Q(1, 100000), Q(0), Q(1, 100000)):
            frozen(1-b+offset, b)
            c = 2*s+offset
            fresh = radius(matrix(c, b, 0))
            if offset == 0:
                close(fresh, 1, "fresh cliff")
            else:
                check((fresh < 1) if offset < 0 else (fresh > 1), "fresh stability")
        check(2*s/(1-b) == 4/(1-b)-2, "collapse ratio")
        cusp = (1-b)**2/4
        close(phase(cusp, b), 1-math.sqrt(cusp), "locked optimum")
        step = cusp/16
        close(rho(cusp-step, b)-rho(cusp, b), math.sqrt(step), "left cusp increment")
        close(rho(cusp+step, b)**2-rho(cusp, b)**2, step, "right cusp increment")
        # Win, tie and loss samples at rational parameters.
        z = Q(rng.randint(1, 999), 1000)
        x, tie = (1-z*z)/4, z*(1+z)/2
        for p in (tie/2, tie, (tie+1)/2):
            phase(x, p)
        k = 1+Q(rng.randint(1, 10000), rng.choice((1, 10, 100, 1000, 10000)))
        spectrum(k, a/k, b)
        word = [(1-b)*Q(rng.randint(1, 999), 1000) for _ in range(3)]
        short_word(word[:2], b)
        short_word(word, b)
    for k in (Q(1000001, 1000000), Q(2), Q(10), Q(100), Q(10**8)):
        spectrum(k, k/(k+1)**2, Q(0))
    for a in (Q(1, 10**6), Q(1, 4), Q(1), Q(3, 2)):
        for b in (Q(0), Q(1, 2), Q(99, 100)):
            phase(a, b)


def unstable_product(steps, t, d):
    p = np.eye(2, dtype=int)
    for a, b, lag in steps:
        m = matrix(a, b, lag)
        check(radius(m) < 1, "frozen factor")
        p = m@p
    check(np.trace(p) == t and p[0, 0]*p[1, 1]-p[0, 1]*p[1, 0] == d,
          "exact switched trace and determinant")
    check(1+t+d < 0, "P(-1) negative")
    factor = ((float(-t)+math.sqrt(t*t-4*d))/2)**(1/len(steps))
    close(radius(p)**(1/len(steps)), factor, "switched per-step radius")
    check(factor > 1, "switching divergence")
    return factor


def off_slice():
    b, low, high = Q(1, 4), Q(1, 20), Q(7, 10)
    check(0 < low < high < 1-b, "stable interval")
    short_word([low, high], b)
    t, d = -Q(331, 256), Q(20577, 80000)
    check(1+t+d == -Q(5721, 160000), "four-step margin")
    four = unstable_product([(a, b, 1) for a in (low, high, high, high)], t, d)
    two = unstable_product([(Q(3, 2), b, 0), (high, b, 1)], -Q(121, 80), Q(19, 80))
    # Constant curvature, all three delays. State is (x_t,x_{t-1},x_{t-2}).
    a = Q(3, 5)
    check(a < 1 and a < 1-a*a, "lag-two Schur reduction")
    p = np.eye(3, dtype=int)
    for lag in (1, 2, 2, 0):
        m = np.array([[Q(1), Q(0), Q(0)], [1, 0, 0], [0, 1, 0]], dtype=object)
        m[0, lag] -= a
        check(radius(m) < 1, "stable constant delay")
        p = m@p
    check(np.array_equal(p, [[Q(4,25), -Q(12,25), 0], [Q(2,5), -Q(6,5), 0],
                             [1, -Q(6,5), 0]]), "delay-only product")
    close(np.poly(p.astype(float)), [1, Q(26,25), 0, 0], "delay-only polynomial")
    close(radius(p), Q(26,25), "delay-only radius")
    return four, two, (26/25)**0.25


def pin(pid, kind, label, a, b, expected, baseline):
    check(0 < a <= Q(3, 2) and 0 <= b <= Q(99, 100), "plot coordinates")
    r, base = phase(a, b), frozen(a, Q(0))
    close([r, base], [expected, baseline], pid)
    lo, quad, db = bounds(a, b)
    if kind == "singularity":
        check((1-b)**2 == 4*a and r == quad == db == lo, "singular pin")
    elif kind == "extremal":
        check(r == 1 and a+b == 1, "cliff pin")
    elif kind == "operating_point":
        check(r < base < 1, "winning pin")
    else:
        check(base < r < 1, "losing pin")
    return dict(id=pid, kind=kind, label=label, coords=dict(alpha=float(a), beta=float(b)),
                metrics=dict(exact=r, bound=quad, anchor_bound=db, B_quad=quad, B_disc=db,
                             value=r, lower_bound=lo, rho0=base, rho_minus_rho0=r-base,
                             quad_residual=quad-r, disc_residual=db-r))


def bundle(factors):
    four, two, delays = factors
    pins = [
        pin("cliff", "extremal", "Marginal stability", Q(3,4), Q(1,4), 1, math.sqrt(.75)),
        pin("win", "operating_point", "Stable momentum gain", Q(9,100), Q(3,10),
            (13+math.sqrt(13))/20, .9),
        pin("cusp", "singularity", "Unique optimal momentum at alpha = 0.09",
            Q(9,100), Q(2,5), .7, .9),
        pin("loss", "counterexample", "Stable momentum slowdown", Q(7,20), Q(2,5),
            math.sqrt(.75), math.sqrt(.35)),
    ]
    curves = [
        ("stability", "Unit spectral radius", "alpha + beta = 1"),
        ("critical", "Double root", "alpha = (1-beta)^2/4"),
        ("baseline", "Baseline cusp", "alpha = 1/4"),
        ("tie", "Positive momentum ties stale GD",
         "beta = (1-4*alpha + sqrt(1-4*alpha))/2, 0 < alpha < 1/4"),
        ("zero", "Zero momentum", "beta = 0"),
    ]
    hidden = [
        "Curvature schedule alpha_t at beta=1/4 and tau=1. Period two is stable for "
        "all stable pairs. Repeating (1/20,7/10,7/10,7/10) gives per-step radius "
        f"{four:.14f}.",
        "Joint (alpha_t,tau_t) schedule at beta=1/4. Repeating ((3/2,0),(7/10,1)) "
        f"gives per-step radius {two:.14f}.",
        "Delay schedule tau_t at alpha=3/5 and beta=0. Repeating (1,2,2,0) gives "
        f"per-step radius {delays:.14f}.",
    ]
    return dict(
        schema_version="witness_bundle/v1",
        theorem=dict(id="stale_heavy_ball_unit_delay",
                     title="Frozen spectral radius of one-step stale heavy-ball momentum",
                     topology="scalar_manifold_2d",
                     slice_disclosure="Constant scalar alpha in (0,1.5], beta in [0,0.99], "
                     "unit delay, exact noiseless dynamics. Zero is an excluded alpha limit. "
                     "The rate is the worst asymptotic state factor."),
        integrity_seal=dict(verified=True, tolerance=TOL, checks_passed=checks, bound_violations=0),
        axes=[dict(name="alpha", symbol="α", domain=[0, 1.5]),
              dict(name="beta", symbol="β", domain=[0, .99])],
        pinned_witnesses=pins,
        phase_boundaries=[dict(id=i, label=l, formula=f) for i, l, f in curves],
        cegar_off_slice=dict(hidden_axes=hidden),
        thin_air_gap="Frozen rates do not certify arbitrary schedules, noisy gradients, "
                     "finite precision, nonquadratic losses or finite-time transients.")


def validate(data):
    check(set(data) == {"schema_version", "theorem", "integrity_seal", "axes",
                       "pinned_witnesses", "phase_boundaries", "cegar_off_slice", "thin_air_gap"}
          and data["schema_version"] == "witness_bundle/v1", "bundle keys")
    th = data["theorem"]
    check(set(th) == {"id", "title", "topology", "slice_disclosure"} and all(th.values())
          and th["topology"] == "scalar_manifold_2d", "theorem")
    check(data["integrity_seal"] == dict(verified=True, tolerance=TOL,
          checks_passed=data["integrity_seal"]["checks_passed"], bound_violations=0)
          and data["integrity_seal"]["checks_passed"] >= TRIALS, "seal")
    check([ax["domain"] for ax in data["axes"]] == [[0, 1.5], [0, .99]]
          and all(set(ax) == {"name", "symbol", "domain"} for ax in data["axes"]), "axes")
    pins = data["pinned_witnesses"]
    check({p["kind"] for p in pins} == {"extremal", "operating_point", "singularity",
                                       "counterexample"}, "pin kinds")
    for p in pins:
        check(set(p) == {"id", "kind", "label", "coords", "metrics"} and all(p.values()), "pin")
        a, b = (Q(str(p["coords"][ax["name"]])) for ax in data["axes"])
        m = p["metrics"]
        close([m["lower_bound"], m["bound"], m["anchor_bound"]], bounds(a,b), "pin bounds")
        close([m["exact"], m["rho0"]], [rho(a,b), rho(a,Q(0))], "pin values")
    check(all(set(c) == {"id", "label", "formula"} and all(c.values())
              for c in data["phase_boundaries"]) and len(data["phase_boundaries"]) == 5, "curves")
    check(set(data["cegar_off_slice"]) == {"hidden_axes"}
          and all(data["cegar_off_slice"]["hidden_axes"]) and data["thin_air_gap"], "disclosures")


def main():
    global checks, worst
    checks, worst = 0, 0.0
    trials()
    factors = off_slice()
    data = bundle(factors)
    validate(data)
    data["integrity_seal"]["checks_passed"] = checks
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)+"\n"
    if json.loads(encoded) != data:
        raise AssertionError("JSON round trip")
    OUTPUT.write_text(encoded, encoding="utf-8")
    print(f"PASS | {TRIALS} seeded trial groups | {checks} checks | max error {worst:.4g}")
    print("Fixed unit delay: periods 2 and 3 stable for stable snapshots.")
    print("Per-step radii (period 4, joint period 2, delays only):", *factors)
    print(OUTPUT)


if __name__ == "__main__":
    main()
