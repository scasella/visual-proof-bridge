**Arm D passes all checks.** `python3 verify_arm_d.py scene.html` exits **0**.

Only `scene.html` was modified. The verifier, 640×400 canvas, inspection API, and raycast renderer remain unchanged.

### Final verifier metrics

| Metric | Arm C | Arm D |
|---|---:|---:|
| Stride | 1.42 m | 1.42 m |
| Peak jerk | 54.0 | 68.2 m/s³ |
| RMS jerk | 19.1 | 25.5 m/s³ |
| Grounded toe slip | 0.0 | 0.0 cm/s |
| Double support | 16.7% | 16.7% |
| Head / pelvis sway | — | 3.9 / 9.4 cm |
| Maximum ZMP outside | 15.58 cm | **0.00 cm** |
| Mean ZMP outside | 5.05 cm | **0.00 cm** |
| Peak phantom acceleration | 1.494 | **0.000 m/s²** |
| RMS phantom acceleration | 0.693 | **0.000 m/s²** |
| Sagittal force correlation | +0.412 | **+0.993** |
| Sagittal sign agreement | 75.0% | **100%** |
| Lateral sign agreement | 100% | **100%** |
| Whole-body Cavagna recovery | 24.8% | **59.5%** |
| Potential / kinetic energy correlation | −0.705 | **−0.930** |
| Minimum vertical force / body weight | — | 0.889 |
| Maximum friction ratio | — | 0.199 |

### Solver implementation

- Replaced both scripted horizontal pelvis sinusoids with a 400-knot periodic dynamics solver.
- Defined smooth heel-to-toe pressure progression and double-support load transfer.
- Performed four fixed-point iterations using all 13 segment masses, whole-body COM acceleration, and centroidal angular momentum rate.
- Solved the Newton–Euler equations using a cyclic tridiagonal system, then interpolated the resulting pelvis trajectory with periodic cubic splines.

Vertical hip motion and limb timing remain prescribed. Horizontal motion emerges from the contact-dynamics solution.

An additional **1 ms resolution sweep** confirmed approximately 0.51 mm maximum pressure-tracking error, at least 2 cm of support-polygon clearance, zero grounded toe slip, and finite joint coordinates throughout the cycle. The COM vaults 5.8 cm, with vertical force falling to 0.889 body weights near its peak and increasing during double support.

**Safety, smoothness, anatomy, and D0–D4 dynamics all pass.**