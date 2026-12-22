Created [scene.html](scene.html) with a self-contained 640×400 software-rendered 3D scene, interactive cameras, playback controls, and all three deterministic hooks.

**`python3 verify_grasp.py scene.html` passed with exit code 0.**

| Verifier metric | Result |
|---|---:|
| Lift | 22.02 cm |
| Horizontal transport | 44.00 cm |
| Airborne frames | 38 |
| Link-length error | 0.00 mm |
| Peak pinch force | 5.40 N |
| Friction utilization | 0.738 |
| Contact gap / moment arm | 0.00 mm |
| Sky-hook residual | 0.000 m/s² |
| Cup peak / RMS jerk | 21.49 / 7.48 m/s³ |
| Wrist peak jerk | 21.49 m/s³ |
| Cup tilt / table slide | 0° / 0 cm/s |

Verified the primary, overhead, and close-up views in Chromium, including deterministic rendering and automatic pause.

**Smoothness caveat:** The exact 0.85–2.25 s flight window passes the verifier’s 30 Hz jerk measurements. Higher-frequency testing revealed brief jerk peaks of approximately 593 m/s³ near liftoff and touchdown. Contact forces remained within the specified safety limits.