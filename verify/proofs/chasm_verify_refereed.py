#!/usr/bin/env python3

import itertools
import math
import numpy as np
import sympy as sp

TOL = 8e-13
rng = np.random.default_rng(20261222)
checks = 0


def check(condition, message="Assertion failed"):
    global checks
    if not bool(condition):
        raise AssertionError(message)
    checks += 1


def close(x, y, tol=TOL):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    err = float(np.max(np.abs(x - y)))
    check(err < tol, f"Absolute error {err}: {x} versus {y}")


def symzero(expr):
    if isinstance(expr, sp.MatrixBase):
        for item in expr:
            symzero(item)
    else:
        reduced = sp.simplify(sp.expand(expr))
        check(reduced == 0, f"Symbolic residual: {reduced}")


def unit(x):
    x = np.asarray(x, dtype=float)
    return x / np.linalg.norm(x)


def random_unit(d):
    return unit(rng.normal(size=d))


def H(k, beta):
    k = np.asarray(k, dtype=float)
    return np.eye(len(k)) - beta * np.outer(k, k)


def product(keys, gates):
    Q = np.eye(len(keys[0]))
    for k, beta in zip(keys, gates):
        Q = Q @ H(k, beta)
    return Q


def error(D, Q, norm="fro"):
    return np.linalg.norm(D @ (np.eye(Q.shape[0]) - Q), ord=norm)


def correlation(D, Q):
    return float(np.sum(D * (D @ Q)))


def summary(keys, gates, gamma=1.0):
    gates = np.asarray(gates, dtype=float)
    C = sum(
        b / (2 - b) * np.outer(k, k)
        for k, b in zip(keys, gates)
    )
    G = sum(
        b * np.outer(k, k)
        for k, b in zip(keys, gates)
    )
    return (
        gamma,
        len(keys),
        gates.sum(),
        np.prod(np.abs(1 - gates)),
        np.prod(1 - gates),
        C,
        G,
    )


def equal_summaries(A, B):
    for x, y in zip(A, B):
        close(x, y)


def two_key_formula(beta, p, q):
    a = 1 - beta / 2
    b = 1 - a * a
    S = p + q
    delta = (p - q) / S

    omega = math.hypot(
        1 - 2 * a * a,
        2 * delta * a * math.sqrt(b),
    )

    x2 = (1 - (1 - 2 * a * a) / omega) / (2 * b)
    x = math.sqrt(max(0.0, x2))

    maximum = beta**2 * S * (1 + omega) / (2 * b)
    flip_x = delta * a / beta
    flip_loss = beta * S + a**2 * (p - q)**2 / (2 * S)

    return maximum, x, flip_x, flip_loss


def attaining_keys(beta, x, v1, v2, rotate=True):
    h = 1 - beta * x * x / 2
    t = beta * x * math.sqrt(max(0, 1 - x * x)) / 2

    phi = 0.5 * math.atan2(t, h) if rotate else 0.0

    f = math.cos(phi) * v1 + math.sin(phi) * v2
    g = -math.sin(phi) * v1 + math.cos(phi) * v2

    c = math.sqrt((1 + x) / 2)
    s = math.sqrt((1 - x) / 2)

    return c * f + s * g, c * f - s * g


def worst_box(beta, delta):
    z = 1 - beta
    if abs(z) >= delta:
        smallest = (abs(z) - delta)**2
    else:
        smallest = z * z - delta * delta
    return 1 - smallest


def safe_bound(n, B, mu):
    value = n * B * mu**2 / (2 - B)
    return value, (1 - value) / (1 + value)


def anchor_bound(D, keys, gates, norm="fro"):
    P = np.outer(keys[0], keys[0])
    parity = 0
    budget = 0.0

    for k, beta in zip(keys, gates):
        if beta <= 1:
            budget += beta
        else:
            parity ^= 1
            distance = np.linalg.norm(np.outer(k, k) - P, ord=2)
            budget += 2 - beta + beta * distance

    dn = np.linalg.norm(D, ord=norm)
    return min(
        2 * dn,
        2 * parity * np.linalg.norm(D @ keys[0]) + budget * dn,
    )


# ------------------------------------------------------------
# 1. Symbolic algebra
# ------------------------------------------------------------

B, B1, B2, x = sp.symbols("B B1 B2 x", real=True)
a, p, q = sp.symbols("a p q", real=True)
s, T = sp.symbols("s T", real=True)
eps = sp.symbols("eps", positive=True)

I2 = sp.eye(2)
e1s = sp.Matrix([1, 0])
e2s = sp.Matrix([0, 1])

P1 = e1s * e1s.T
P2 = e2s * e2s.T

symzero(P1 * P2)
symzero(P1**2 - P1)
symzero(P2**2 - P2)

# Repeated-line product and parity.
lam = (1 - B1) * (1 - B2)

symzero(
    (I2 - B1 * P1) * (I2 - B2 * P1)
    - (I2 - (1 - lam) * P1)
)

symzero(1 - (1 - B)**2 - B * (2 - B))
symzero(1 - (1 - (2 - eps))**2 - (2 * eps - eps**2))

# Orthogonal-line commuting identity.
symzero(
    (I2 - B1 * P1) * (I2 - B2 * P2)
    - (I2 - B1 * P1 - B2 * P2)
)

# Norm-loss identity.
r1, r2, c, l = sp.symbols("r1 r2 c l", real=True)
row = sp.Matrix([[r1, r2]])

symzero(
    (row * (I2 - B * P1) * (I2 - B * P1).T * row.T)[0]
    - (r1**2 + r2**2 - B * (2 - B) * r1**2)
)

# Baseline correction.
symzero(
    (1 - (1 - B)**4) * 2 * B / (2 - B)
    - 2 * B**2 * (1 + (1 - B)**2)
)

# Two-key symbolic bisector matrix.
C = sp.sqrt((1 + x) / 2)
L = sp.sqrt((1 - x) / 2)
k1s = sp.Matrix([C, L])
k2s = sp.Matrix([C, -L])

A = I2 - (
    (I2 - B * k1s * k1s.T)
    * (I2 - B * k2s * k2s.T)
)

aa = 1 - B / 2
bb = 1 - aa**2
h = 1 - B * x**2 / 2
t = B * x * C * L

A_expected = B * sp.Matrix([
    [h + aa * x, t],
    [-t, h - aa * x],
])

symzero(A - A_expected)
symzero(h**2 + t**2 - (1 - bb * x**2))

# Singular values by trace and determinant.
R = 1 - bb * x**2
symzero(
    sp.trace(A * A.T)
    - 2 * B**2 * (R + aa**2 * x**2)
)
symzero(
    A.det() - B**2 * (R - aa**2 * x**2)
)

# Improvement-objective maximum.
S = p + q
U = p - q
xflip = U * aa / (S * B)

loss = B * (S * (1 - B * x**2 / 2) + U * aa * x)

symzero(sp.diff(loss, x).subs(x, xflip))
symzero(
    loss.subs(x, xflip)
    - (B * S + aa**2 * U**2 / (2 * S))
)

# Rayleigh quotient eigenvalue identity.
delta = sp.symbols("delta", real=True)
b0 = 1 - a**2
z = sp.symbols("z", real=True)

rayleigh = sp.Matrix([
    [1, delta * a / sp.sqrt(b0)],
    [delta * a / sp.sqrt(b0), a**2 / b0],
])

disc = (1 - 2 * a**2)**2 + 4 * delta**2 * a**2 * b0

symzero(
    sp.trace(rayleigh)**2 - 4 * rayleigh.det()
    - disc / b0**2
)

symzero(sp.trace(rayleigh) - 1 / b0)

# Heterogeneous-gate hyperbola.
symzero(
    (1 - lam)**2 - lam**2
    - (1 - 2 * lam)
)

symzero(
    (B1 - 1) * (B2 - 1)
    - (1 - B1) * (1 - B2)
)

# Safe-basin algebra.
symzero(
    (1 - s)**2 - T * (1 - s**2)
    - (1 - s) * ((1 - T) - (1 + T) * s)
)

symzero(
    2 * (1 - T) / (1 + T) - 1
    - (1 - 3 * T) / (1 + T)
)

# Reachability update.
v, h0, c0 = sp.symbols("v h0 c0", real=True)
symzero(
    h0 - 2 * B * v**2 + B**2 * v**2
    - (h0 - B * (2 - B) * v**2)
)

# Prefix Jacobian determinant.
J = sp.Matrix([[1, 1 - B1], [1 - B2, 1]])
symzero(J.det() - (1 - (1 - B1) * (1 - B2)))

# A direct two-key derivative check.
u, w = sp.symbols("u w", real=True)
ka = sp.Matrix([1, u])
kb = sp.Matrix([w, 1])

Qa = I2 - B1 * ka * ka.T / (ka.dot(ka))
Qb = I2 - B2 * kb * kb.T / (kb.dot(kb))
Qab = Qa * Qb

offdiag = sp.Matrix([Qab[0, 1], Qab[1, 0]])
J2 = offdiag.jacobian([u, w]).subs({u: 0, w: 0})

symzero(
    J2.det()
    - B1 * B2 * (B1 - B2)
)

# ------------------------------------------------------------
# 2. Exact symbolic summary collisions
# ------------------------------------------------------------

bs = (e1s + e2s) / sp.sqrt(2)
cs = (e1s - e2s) / sp.sqrt(2)


def symbolic_product(keys, beta):
    Q = sp.eye(2)
    for k in keys:
        Q = Q * (sp.eye(2) - beta * k * k.T)
    return Q


def symbolic_summary(keys, beta):
    G = sp.zeros(2)
    E = sp.zeros(2)
    for k in keys:
        G += beta * k * k.T
        E += beta / (2 - beta) * k * k.T
    return G, E, (1 - beta)**len(keys)


for K, M in [
    ([e1s, bs], [bs, e1s]),
    ([e1s, bs, cs], [bs, e1s, cs]),
]:
    for left, right in zip(
        symbolic_summary(K, B),
        symbolic_summary(M, B),
    ):
        symzero(left - right)

Q12 = symbolic_product([e1s, bs], 1)
Q21 = symbolic_product([bs, e1s], 1)

symzero(Q12 - sp.Matrix([[0, 0], [-sp.Rational(1, 2),
                                      sp.Rational(1, 2)]]))

symzero(Q21 - Q12.T)

for matrix, expected in [
    (Q12, sp.Integer(1)),
    (Q21, sp.Rational(5, 4)),
]:
    residual = e1s.T * (I2 - matrix)
    symzero((residual * residual.T)[0] - expected)

r = sp.symbols("r", real=True)

Q123 = symbolic_product([e1s, bs, cs], 1 + r)
Q213 = symbolic_product([bs, e1s, cs], 1 + r)

symzero(Q123 - sp.diag(r**2, -r))

Q213_expected = sp.Matrix([
    [-(r**3 - r**2 + 3*r + 1) / 4,
     -(1-r) * (1+r)**2 / 4],
    [(1-r) * (1+r)**2 / 4,
     (1 - r + 3*r**2 + r**3) / 4],
])

symzero(Q213 - Q213_expected)
symzero(Q123.subs(r, 1) - sp.diag(1, -1))
symzero(Q213.subs(r, 1) - sp.diag(-1, 1))

# ------------------------------------------------------------
# 3. Numerical witnesses and boundary values
# ------------------------------------------------------------

e1 = np.array([1.0, 0.0])
e2 = np.array([0.0, 1.0])
plus = unit(e1 + e2)
minus = unit(e1 - e2)

D1 = e1.reshape(1, 2)

beta = 1.85
Q = product([e1, e1], [beta, beta])

close(error(D1, Q), 0.2775)
close(error(D1, Q, 2), 0.2775)
close(np.linalg.norm(D1 @ Q), 0.7225)

baseline = min(
    2.0,
    2 * beta,
    beta * math.sqrt(2 * (1 + (beta - 1)**2)),
)

close(baseline, 2.0)
close(baseline / error(D1, Q), 7.207207207207207)
close(math.sqrt(2 * (1 + (1 - 1)**2)), math.sqrt(2))

for eps0 in [0.3, 0.1, 1e-3, 1e-6, 1e-10]:
    B0 = 2 - eps0
    for n in [2, 4, 6]:
        Q0 = product([e1] * n, [B0] * n)
        close(error(D1, Q0), 1 - (1 - eps0)**n)
        check(error(D1, Q0) <= n * eps0 + TOL)

    K = [e1, plus, minus]
    M = [plus, e1, minus]
    gates = [B0] * 3

    # Compare G directly. C is large near beta=2, so compare
    # its naturally rescaled version to avoid cancellation.
    S1 = summary(K, gates)
    S2 = summary(M, gates)

    for index in [0, 1, 2, 3, 4, 6]:
        close(S1[index], S2[index])

    close((2 - B0) * S1[5], (2 - B0) * S2[5])

    Q1 = product(K, gates)
    Q2 = product(M, gates)

    close(error(D1, Q1), 1 - (1 - eps0)**2)

    if eps0 <= 1e-6:
        check(error(D1, Q2) > 1.99999)

equal_summaries(
    summary([e1, plus], [1, 1]),
    summary([plus, e1], [1, 1]),
)

close(error(D1, product([e1, plus], [1, 1])), 1)
close(error(D1, product([plus, e1], [1, 1])),
      math.sqrt(5) / 2)

D2 = np.eye(2) / math.sqrt(2)
Qorth = product([e1, e2], [beta, beta])

close(error(D2, Qorth), 1.85)
close(np.linalg.norm(D2 @ Qorth, ord="fro"), 0.85)
close(2 * correlation(D2, Qorth), -1.70)
close(error(D2, Q), 0.2775 / math.sqrt(2))
close(2 * correlation(D2, Q), 1.7225)

close(0.85 - 1 / math.sqrt(2), 0.1428932188134525)

# Safe-basin numerical regimes.
T1, lb1 = safe_bound(6, 0.55, 0.37)
close(T1, 0.3115655172413793)
close(lb1, 0.5248952291812363)
check(lb1 > 0.5)

threshold = math.sqrt((2 - 0.55) / (3 * 6 * 0.55))
close(threshold, 0.3827069981913663)

T2, lb2 = safe_bound(4, 1.75, 0.70)
close(T2, 13.72)
check(lb2 < 0.5)

last = np.array([0.70, math.sqrt(0.51)])
Qbad = product([e2, e2, e2, last], [1.75] * 4)

close(correlation(D1, Qbad), 0.1425)
close(2 * correlation(D1, Qbad), 0.285)

for mu, expected in [
    (0.37, 0.539317215816089),
    (0.392, 0.4991172663990327),
]:
    K = [
        np.array([mu, (-1)**i * math.sqrt(1 - mu**2)])
        for i in range(6)
    ]
    Q0 = product(K, [0.55] * 6)
    close(correlation(D1, Q0), expected)

# Sharp universal constant.
for n in range(1, 13):
    d = max(2, n)
    K = list(np.eye(d)[:n])
    row0 = np.zeros(d)
    row0[:n] = 1 / math.sqrt(n)
    DD = row0.reshape(1, d)
    Q0 = product(K, [0.5] * n)

    close(correlation(DD, Q0), 0.5)
    close(safe_bound(n, 0.5, 1 / math.sqrt(n))[0], 1 / 3)

# ------------------------------------------------------------
# 4. Random commuting products and spectral envelopes
# ------------------------------------------------------------

for _ in range(150):
    d = int(rng.integers(2, 9))
    m = int(rng.integers(1, 8))
    rank = int(rng.integers(1, d + 1))
    n = int(rng.integers(rank, rank + 10))

    U, _ = np.linalg.qr(rng.normal(size=(d, d)))
    D = rng.normal(size=(m, d))
    D /= np.linalg.norm(D, ord="fro")

    lines = list(range(rank))
    lines += list(rng.integers(0, rank, size=n-rank))
    rng.shuffle(lines)

    gates = rng.uniform(0.001, 1.999, size=n)
    keys = [rng.choice([-1.0, 1.0]) * U[:, i] for i in lines]

    lambdas = np.ones(rank)
    for i, gate in zip(lines, gates):
        lambdas[i] *= 1 - gate

    Q0 = product(keys, gates)
    Qexact = np.eye(d)
    weights = []

    for i in range(rank):
        u0 = U[:, i]
        Qexact -= (1 - lambdas[i]) * np.outer(u0, u0)
        weights.append((1 - lambdas[i]) * np.linalg.norm(D @ u0))

    close(Q0, Qexact)
    close(error(D, Q0), np.linalg.norm(weights))

    observed = error(D, Q0, 2)
    lower = max(max(weights), np.linalg.norm(weights)/math.sqrt(m))
    upper = np.linalg.norm(weights)

    check(observed + TOL >= lower)
    check(observed <= upper + TOL)

    # Exact Gram output identity.
    residual = np.eye(d) - Q0
    K = residual @ residual.T

    close(error(D, Q0)**2, np.trace(D @ K @ D.T))
    close(
        error(D, Q0, 2)**2,
        np.linalg.eigvalsh(D @ K @ D.T)[-1],
    )

# ------------------------------------------------------------
# 5. Random noncommuting products and baseline refinements
# ------------------------------------------------------------

for _ in range(250):
    d = int(rng.integers(2, 9))
    m = int(rng.integers(1, 7))
    n = int(rng.integers(2, 15))

    D = rng.normal(size=(m, d))
    D /= np.linalg.norm(D, ord="fro")

    keys = [random_unit(d) for _ in range(n)]
    gates = rng.uniform(0.001, 1.999, size=n)

    Q0 = product(keys, gates)
    check(np.linalg.norm(Q0, ord=2) <= 1 + TOL)

    rho = np.prod(np.abs(1 - gates))
    L0 = sum(g * np.linalg.norm(D @ k)
             for k, g in zip(keys, gates))
    E0 = sum(g / (2-g) * np.linalg.norm(D @ k)**2
             for k, g in zip(keys, gates))

    for norm in ["fro", 2]:
        observed = error(D, Q0, norm)
        base = min(
            2 * np.linalg.norm(D, ord=norm),
            L0,
            math.sqrt(max(0, (1 - rho**2) * E0)),
        )

        check(observed <= base + TOL)
        check(observed <= anchor_bound(D, keys, gates, norm) + TOL)

    # Exact Frobenius comparison.
    lhs = error(D, Q0)**2 - np.linalg.norm(D @ Q0, ord="fro")**2
    rhs = np.linalg.norm(D, ord="fro")**2 - 2 * correlation(D, Q0)

    close(lhs, rhs)

    # Norm-loss telescoping.
    xx = random_unit(d)
    yy = xx.copy()
    loss0 = 0.0

    for k, gate in zip(keys, gates):
        value = yy @ k
        loss0 += gate * (2 - gate) * value**2
        yy = yy @ H(k, gate)

    close(1 - yy @ yy, loss0)

    # Zero detection on a deliberately deficient span.
    V, _ = np.linalg.qr(rng.normal(size=(d, d)))
    defective_keys = [
        V[:, :d-1] @ random_unit(d-1) for _ in range(n)
    ]
    Qdef = product(defective_keys, gates)
    annihilator = V[:, -1].reshape(1, d)

    close(error(annihilator, Qdef), 0.0)

# ------------------------------------------------------------
# 6. Two-key sharp extrema and witnesses
# ------------------------------------------------------------

gate_cases = [
    1 + 1e-8,
    1.01,
    1.4,
    1.85,
    1.99,
    2 - 1e-8,
]

for trial in range(300):
    d = int(rng.integers(2, 9))
    rank = int(rng.integers(2, d + 1))

    V, _ = np.linalg.qr(rng.normal(size=(d, d)))

    values = np.sort(rng.uniform(0.01, 1, size=rank))[::-1]
    if trial % 7 == 0:
        values[:] = 1

    values /= np.linalg.norm(values)
    D = np.diag(values) @ V[:, :rank].T

    beta0 = (
        gate_cases[trial]
        if trial < len(gate_cases)
        else float(rng.uniform(1.00001, 1.99999))
    )

    p0, q0 = values[0]**2, values[1]**2
    maximum, xstar, xflip0, maxloss = two_key_formula(
        beta0, p0, q0
    )

    Kstar = attaining_keys(
        beta0, xstar, V[:, 0], V[:, 1], rotate=True
    )

    Qstar = product(Kstar, [beta0, beta0])
    close(error(D, Qstar)**2, maximum)

    Kflip = attaining_keys(
        beta0, xflip0, V[:, 0], V[:, 1], rotate=False
    )

    Qflip = product(Kflip, [beta0, beta0])
    close(1 - correlation(D, Qflip), maxloss)

    Qwin = product([V[:, 1], V[:, 1]], [beta0, beta0])
    check(2 * correlation(D, Qwin) > 1 - TOL)

    for _ in range(8):
        k1 = V[:, :rank] @ random_unit(rank)
        k2 = V[:, :rank] @ random_unit(rank)
        Qtest = product([k1, k2], [beta0, beta0])

        check(error(D, Qtest)**2 <= maximum + TOL)
        check(1 - correlation(D, Qtest) <= maxloss + TOL)

        # Check exact singular-value formula independently.
        x0 = abs(float(k1 @ k2))
        a0 = 1 - beta0 / 2
        b0 = 1 - a0**2
        root = math.sqrt(max(0, 1 - b0 * x0**2))

        observed = np.linalg.svd(
            np.eye(d) - Qtest, compute_uv=False
        )[:2]

        predicted = beta0 * np.array([
            root + a0*x0,
            root - a0*x0,
        ])

        close(observed, predicted)

# ------------------------------------------------------------
# 7. Heterogeneous gates and box extrema
# ------------------------------------------------------------

for _ in range(300):
    b1, b2 = rng.uniform(0.001, 1.999, size=2)
    lam0 = (1 - b1) * (1 - b2)

    Q0 = product([e1, e1], [b1, b2])

    close(error(D1, Q0), 1 - lam0)
    close(error(D1, Q0, 2), 1 - lam0)
    close(np.linalg.norm(D1 @ Q0), abs(lam0))

    if abs(lam0 - 0.5) > TOL:
        check(((1 - lam0) < abs(lam0)) == (lam0 > 0.5))

    beta0 = float(rng.uniform(0.001, 1.999))
    delta0 = float(rng.uniform(0, min(beta0, 2-beta0)))

    corners = itertools.product(
        [beta0-delta0, beta0+delta0], repeat=2
    )

    corner_values = [
        1 - (1-u0) * (1-v0)
        for u0, v0 in corners
    ]

    close(max(corner_values), worst_box(beta0, delta0))

    if abs(max(corner_values) - 0.5) > TOL:
        check(
            (max(corner_values) < 0.5)
            == (abs(1-beta0) - delta0 > 1/math.sqrt(2))
        )

for b1 in [0.1, 0.2, 0.4, 1.6, 1.8, 1.99]:
    b2 = 1 + 0.5 / (b1 - 1)
    close((1-b1) * (1-b2), 0.5)

# ------------------------------------------------------------
# 8. Multi-rank safe-basin verification and scalar recursion
# ------------------------------------------------------------

for _ in range(350):
    d = int(rng.integers(2, 9))
    rank = int(rng.integers(1, d))
    n = int(rng.integers(1, 12))
    B0 = float(rng.uniform(0.02, 1.98))
    mu0 = float(rng.uniform(0.001, 0.999))

    V, _ = np.linalg.qr(rng.normal(size=(d, d)))

    vals = rng.uniform(0.01, 1.0, size=rank)
    vals /= np.linalg.norm(vals)

    D = np.diag(vals) @ V[:, :rank].T

    keys = []
    gates = rng.uniform(0.001 * B0, B0, size=n)

    for i in range(n):
        c0 = float(rng.uniform(0, mu0))
        inside = V[:, :rank] @ random_unit(rank)
        outside = V[:, rank:] @ random_unit(d-rank)

        k = c0 * inside + math.sqrt(1-c0**2) * outside
        keys.append(k)

        close(np.linalg.norm(k), 1.0)
        check(np.linalg.norm(V[:, :rank].T @ k) <= mu0 + TOL)

    Q0 = product(keys, gates)
    Tactual = mu0**2 * sum(g / (2-g) for g in gates)
    predicted = (1 - Tactual) / (1 + Tactual)

    corr = correlation(D, Q0)
    check(corr >= predicted - TOL)

    if 3 * n * B0 * mu0**2 < 2 - B0:
        check(2 * corr > 1 - TOL)

    # Verify exact scalar-state transitions.
    initial = V[:, 0]
    current = initial.copy()
    s0 = 1.0
    h0 = 1.0

    for k, gate in zip(keys, gates):
        if initial @ k < 0:
            k = -k

        c0 = float(initial @ k)
        v0 = float(current @ k)

        lhs = (v0 - c0 * s0)**2
        rhs = (1 - c0**2) * (h0 - s0**2)

        check(lhs <= rhs + TOL)

        if d == 2:
            close(lhs, rhs)

        s0 -= gate * c0 * v0
        h0 -= gate * (2-gate) * v0**2
        current = current @ H(k, gate)

        close(s0, initial @ current)
        close(h0, current @ current)

# ------------------------------------------------------------
# 9. Representative register-count identities
# ------------------------------------------------------------

for d in range(2, 101):
    grassmann = max(r0 * (d-r0) for r0 in range(d+1))

    check(grassmann == d*d // 4)
    check(d+1 < d*d)
    check(d*(d+1)//2 <= d*(d-1)+1)

    for r0 in range(d+1):
        check(r0*(d-r0) + r0*r0 == r0*d)

print(f"PASS: {checks} assertions")
print(f"Absolute numerical tolerance: {TOL}")
