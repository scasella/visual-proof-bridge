#!/usr/bin/env python3
"""
Backtest the verified Scalar-Norm Multi-Layer Drift Certificate (B_n, C_n, B_rms, conv1d S0 vs S1)
on ALL 1,728 real Qwen3.5-0.8B Gated DeltaNet head evaluations.

Runs 100% on PyTorch CPU (zero MLX/Metal GPU access).
Measures:
  1. Exact bound verification on real weights: ||E_n||_F <= C_n <= B_n across all 1,728 heads.
  2. Empirical tightness & coherence (||E_n||_F / B_n, ||E_n||_F / B_rms) across layers & horizons.
  3. Exact conv1d(k=4) S0 (skip 3 spill tokens) vs S1 (replay 3 spill tokens) ablation at Layer 0 & all layers.
  4. Full Pareto frontier: Full-Model APPLY Loss Rate (from 14.6% baseline) vs Decision Coverage (from 96.2% baseline)
     across unconditional B_n, signal-collapse gamma guard, RMS/coherence B_rms, and practical hybrid gates.
"""
import json
import math
import os
import sys
from pathlib import Path
import numpy as np

VERIFY_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VERIFY_DIR))
import measure_qwen35_deltanet as mq

CUSTOM_EDITS_DIR = Path(os.environ["CUSTOM_EDITS_DIR"]) if os.environ.get("CUSTOM_EDITS_DIR") else None
if CUSTOM_EDITS_DIR and CUSTOM_EDITS_DIR.exists():
    sys.path.insert(0, str(CUSTOM_EDITS_DIR))

OUT_JSON = Path(__file__).resolve().with_name("qwen35_multilayer_backtest.json")


def upper_gate(a, change):
    return a + change if a + change <= 1.0 else a - change


def eval_head_with_drift(
    D, alpha_old, beta_old, k_old, v_old,
    alpha_new, beta_new, k_new, v_new,
    S_old_0, S_new_0, r0=4
):
    n, dk = k_old.shape
    D = D.astype(np.float64)
    L = float(np.linalg.norm(D, "fro"))
    if L < 1e-12 or n == 0:
        return None

    # Rank-r0 SVD sketch of D
    _, sv, Vt = np.linalg.svd(D, full_matrices=False)
    rr = min(r0, len(sv))
    sv_r = sv[:rr]
    Vr = Vt[:rr].copy()
    Dr_fro = float(np.linalg.norm(sv_r))
    eta2 = max(0.0, 1.0 - (Dr_fro * Dr_fro) / (L * L))
    VrQ = Vr.copy()

    # Exact recurrences + Astra's O(1) online scalar drift certificates (C_n, B_n, B_rms)
    S_old = S_old_0.astype(np.float64).copy()
    S_fix = S_new_0.astype(np.float64).copy()
    S_true = S_new_0.astype(np.float64).copy()

    gamma = 1.0
    C = 0.0
    B = 0.0
    local_c_terms = []
    local_b_terms = []
    alphas_new_list = []
    alphas_cap_list = []
    delta_norms = []

    for t in range(n):
        a = float(alpha_old[t])
        b = float(beta_old[t])
        k = k_old[t].astype(np.float64)
        v = v_old[t].astype(np.float64)
        A = float(alpha_new[t])
        B_g = float(beta_new[t])
        K = k_new[t].astype(np.float64)
        V = v_new[t].astype(np.float64)

        g_prev = gamma * L
        m = float(np.linalg.norm(S_old, "fro"))
        p = float(np.linalg.norm(S_old @ k))
        u_norm = float(np.linalg.norm(v))
        da = abs(A - a)
        db = abs(B_g - b)
        x = float(np.linalg.norm(K - k))
        dv = float(np.linalg.norm(V - v))
        z = x * math.sqrt(max(0.0, 1.0 - 0.25 * x * x))
        j = math.sqrt(max(0.0, m * m - b * (2.0 - b) * p * p))

        def loc_b(u_gate, q_gate):
            return da * (j + g_prev) + db * (u_norm + u_gate * (p + g_prev)) + q_gate * (u_norm * x + u_gate * (m + g_prev) * z + dv)

        cap_a = upper_gate(a, da)
        cap_b = upper_gate(b, db)
        lc = loc_b(A, B_g)
        lb = loc_b(cap_a, cap_b)

        # True local one-step perturbation Delta_t
        S_fix_H = S_fix - b * np.outer(S_fix @ k, k)
        S_fix_P = np.outer(S_fix @ K, K) - np.outer(S_fix @ k, k)
        Delta_t = (
            (A - a) * S_fix_H
            + (B_g - b) * np.outer(v - A * (S_fix @ k), k)
            + B_g * (np.outer(v, K - k) - A * S_fix_P + np.outer(V - v, K))
        )
        delta_norms.append(float(np.linalg.norm(Delta_t, "fro")))
        local_c_terms.append(lc)
        local_b_terms.append(lb)
        alphas_new_list.append(A)
        alphas_cap_list.append(cap_a)

        # Update states & O(r0*d) sketch
        S_old = a * (S_old - b * np.outer(S_old @ k, k)) + b * np.outer(v, k)
        S_fix = a * S_fix_H + b * np.outer(v, k)
        S_true = A * (S_true - B_g * np.outer(S_true @ K, K)) + B_g * np.outer(V, K)
        VrQ = VrQ - b * np.outer(VrQ @ k, k)

        gamma *= a
        C = A * C + lc
        B = cap_a * B + lb

    # Backward-weighted RMS bounds (kappa=0 orthogonal scaling!)
    w_c = 1.0
    w_b = 1.0
    c_sq = 0.0
    b_sq = 0.0
    d_l1 = 0.0
    d_sq = 0.0
    for t in range(n - 1, -1, -1):
        rc = w_c * local_c_terms[t]
        rb = w_b * local_b_terms[t]
        rd = w_c * delta_norms[t]
        c_sq += rc * rc
        b_sq += rb * rb
        d_l1 += rd
        d_sq += rd * rd
        w_c *= alphas_new_list[t]
        w_b *= alphas_cap_list[t]

    C_rms = math.sqrt(c_sq)
    B_rms = math.sqrt(b_sq)
    D_l1 = d_l1
    D_rms = math.sqrt(d_sq)

    E_n = S_true - S_fix
    E_norm = float(np.linalg.norm(E_n, "fro"))
    s_sig = gamma * L  # ||gamma * D||_F

    S_proxy = S_old + gamma * D
    keep_err = float(np.linalg.norm(S_true - S_old, "fro"))
    apply_err = float(np.linalg.norm(S_true - S_proxy, "fro"))
    c_hat = float(np.sum((sv_r ** 2) * np.sum(Vr * VrQ, axis=1))) / max(1e-18, Dr_fro ** 2)
    c_lo = (1.0 - eta2) * c_hat - eta2
    c_hi = (1.0 - eta2) * c_hat + eta2

    # True single-layer correlation
    DQ_vec = (S_fix - S_old) / max(1e-30, gamma) if gamma > 1e-18 else None
    c_true = float(np.sum(D * (S_fix - S_old))) / max(1e-30, gamma * L * L) if gamma > 1e-18 else c_hat

    # Exact verification of Astra's theorem on real Qwen3.5 weights!
    assert E_norm <= C + 1e-7 * max(1.0, C), f"Real Qwen3.5 C_n violated: E={E_norm} > C={C}"
    assert C <= B + 1e-7 * max(1.0, B), f"Real Qwen3.5 B_n violated: C={C} > B={B}"

    return {
        "n": int(n),
        "gamma": gamma,
        "L": L,
        "s_sig": s_sig,
        "c_true": c_true,
        "c_hat": c_hat,
        "eta2": eta2,
        "c_lo": c_lo,
        "c_hi": c_hi,
        "E_norm": E_norm,
        "C_n": C,
        "B_n": B,
        "C_rms": C_rms,
        "B_rms": B_rms,
        "D_l1": D_l1,
        "D_rms": D_rms,
        "keep_err": keep_err,
        "apply_err": apply_err,
        "ml_apply_beats_keep": bool(apply_err < keep_err - 1e-12),
        "ml_apply_tie_or_beats": bool(apply_err <= keep_err + 1e-12),
        "ml_ratio": apply_err / max(1e-12, keep_err) if keep_err > 1e-12 else 1.0,
    }


def main():
    from transformers import AutoTokenizer

    hf_tok_id = os.environ.get("QWEN35_HF_MODEL", "Qwen/Qwen3.5-0.8B")
    tok = AutoTokenizer.from_pretrained(hf_tok_id)
    _, model = mq.load_qwen35_model_on_cpu()
    codec = mq.SimpleCodec(tok)

    if CUSTOM_EDITS_DIR and CUSTOM_EDITS_DIR.exists():
        import edits
        e_late = edits.synthetic(codec, index=4, size=180, turn=1)
        s0 = e_late.spans[-1]
        after_late = e_late.before.copy()
        after_late[s0.at:s0.end] = e_late.after[s0.at:s0.end]

        e_early = edits.synthetic(codec, index=0, size=220, turn=1)
        s1 = e_early.spans[0]
        after_early = e_early.before.copy()
        after_early[s1.at:s1.end] = e_early.after[s1.at:s1.end]

        workloads = [
            ("abc_late_short", e_late.before, after_late, s0.at, s0.end),
            ("abc_early_long", e_early.before, after_early, s1.at, s1.end),
        ]
    else:
        workloads = mq.build_public_workloads(codec)

    rows_s1 = []  # Strategy S1: replay 3 conv1d(k=4) spill tokens
    rows_s0_l0 = []  # Strategy S0 ablation at Layer 0 (skip 3 spill tokens!)

    for wname, before_ids, after_ids, a_pos, b_end in workloads:
        b_conv = min(len(before_ids), b_end + 3)
        full_n = len(before_ids) - b_conv
        print(f"Running {wname} (b_end={b_end}, b_conv={b_conv}, full_n={full_n})...", flush=True)
        cap_b = mq.extract_deltanet_inputs(model, before_ids)
        cap_a = mq.extract_deltanet_inputs(model, after_ids)
        layer_ids = sorted(cap_b.keys())
        n_heads = cap_b[layer_ids[0]]["beta"].shape[1]

        # S0 vs S1 conv1d(k=4) spill check at Layer 0 for n=8
        cb0, ca0 = cap_b[0], cap_a[0]
        sl_s0 = slice(b_end, b_end + 11)
        for hid in range(n_heads):
            S0_old = mq.exact_deltanet_replay(cb0["alpha"][:b_end, hid], cb0["beta"][:b_end, hid], cb0["k"][:b_end, hid], cb0["v"][:b_end, hid])
            S0_new = mq.exact_deltanet_replay(ca0["alpha"][:b_end, hid], ca0["beta"][:b_end, hid], ca0["k"][:b_end, hid], ca0["v"][:b_end, hid])
            r_s0 = eval_head_with_drift(
                S0_new - S0_old,
                cb0["alpha"][sl_s0, hid], cb0["beta"][sl_s0, hid], cb0["k"][sl_s0, hid], cb0["v"][sl_s0, hid],
                ca0["alpha"][sl_s0, hid], ca0["beta"][sl_s0, hid], ca0["k"][sl_s0, hid], ca0["v"][sl_s0, hid],
                S0_old, S0_new, r0=4
            )
            if r_s0 is not None:
                rows_s0_l0.append({"workload": wname, "head": hid, **r_s0})

        # Full 1,728 evaluations under S1 (3-token conv1d spill replayed into D)
        for n_suf in sorted(set([h for h in [8, 24, full_n] if 1 <= h <= full_n])):
            reg = f"{wname}_n{n_suf}"
            sl = slice(b_conv, b_conv + n_suf)
            for lid in layer_ids:
                cb, ca = cap_b[lid], cap_a[lid]
                for hid in range(n_heads):
                    S_old_b = mq.exact_deltanet_replay(cb["alpha"][:b_conv, hid], cb["beta"][:b_conv, hid], cb["k"][:b_conv, hid], cb["v"][:b_conv, hid])
                    S_new_b = mq.exact_deltanet_replay(ca["alpha"][:b_conv, hid], ca["beta"][:b_conv, hid], ca["k"][:b_conv, hid], ca["v"][:b_conv, hid])
                    obs = eval_head_with_drift(
                        S_new_b - S_old_b,
                        cb["alpha"][sl, hid], cb["beta"][sl, hid], cb["k"][sl, hid], cb["v"][sl, hid],
                        ca["alpha"][sl, hid], ca["beta"][sl, hid], ca["k"][sl, hid], ca["v"][sl, hid],
                        S_old_b, S_new_b, r0=4
                    )
                    if obs is not None:
                        rows_s1.append({"workload": wname, "regime": reg, "layer": lid, "head": hid, **obs})

    N = len(rows_s1)
    nonzero_e = [r for r in rows_s1 if r["E_norm"] > 1e-9]
    ratios_B = [r["E_norm"] / max(1e-12, r["B_n"]) for r in nonzero_e]
    ratios_C = [r["E_norm"] / max(1e-12, r["C_n"]) for r in nonzero_e]
    ratios_Brms = [r["E_norm"] / max(1e-12, r["B_rms"]) for r in nonzero_e]
    ratios_Dl1 = [r["E_norm"] / max(1e-12, r["D_l1"]) for r in nonzero_e]

    def eval_policy(name, decide_fn):
        # decide_fn(r) -> 0 (APPLY), 1 (KEEP), 2 (REPLAY)
        app, keep, rep = [], [], []
        for r in rows_s1:
            act = decide_fn(r)
            if act == 0:
                app.append(r)
            elif act == 1:
                keep.append(r)
            else:
                rep.append(r)
        # Strict loss = !ml_apply_beats_keep (matches prior 14.6% metric!); genuine worse = apply_err > keep_err * 1.001
        app_strict_losses = sum(1 for r in app if not r["ml_apply_beats_keep"])
        app_genuine_losses = sum(1 for r in app if r["apply_err"] > r["keep_err"] * 1.001 + 1e-12)
        app_severe_losses = sum(1 for r in app if r["apply_err"] > r["keep_err"] * 1.05 + 1e-12)
        keep_losses = sum(1 for r in keep if r["ml_apply_beats_keep"] and r["keep_err"] > r["apply_err"] * 1.001 + 1e-12)
        max_app_ratio = max((r["ml_ratio"] for r in app), default=1.0)
        return {
            "policy": name,
            "decided_pct": round(100.0 * (len(app) + len(keep)) / N, 1),
            "apply_n": len(app),
            "keep_n": len(keep),
            "replay_n": len(rep),
            "apply_strict_loss_pct": round(100.0 * app_strict_losses / max(1, len(app)), 2),
            "apply_genuine_loss_pct": round(100.0 * app_genuine_losses / max(1, len(app)), 2),
            "apply_severe_loss_pct": round(100.0 * app_severe_losses / max(1, len(app)), 2),
            "max_apply_ratio": round(max_app_ratio, 3),
            "keep_genuine_loss_pct": round(100.0 * keep_losses / max(1, len(keep)), 2),
        }

    # Baseline r0=4 3-way gate (no drift guard)
    def base_r4(r):
        if r["c_lo"] > 0.5:
            return 0
        if r["c_hi"] < 0.5:
            return 1
        return 2

    # Certified unconditional Astra gate: s*(c_lo - 0.5) > B_n  /  s*(0.5 - c_hi) > B_n
    def astra_exact(r, scale=1.0, use_rms=False, gamma_to_keep=0.0):
        # Optional: when gamma < gamma_to_keep, edit has decayed away so KEEP_NO_UPDATE is essentially exact!
        if gamma_to_keep > 0.0 and r["gamma"] < gamma_to_keep:
            return 1
        B_eff = scale * (r["B_rms"] if use_rms else r["B_n"])
        if r["s_sig"] * (r["c_lo"] - 0.5) > B_eff:
            return 0
        if r["s_sig"] * (0.5 - r["c_hi"]) > B_eff:
            return 1
        return 2

    # Practical hybrid: route gamma < g_min to KEEP (decayed signal) + require drift margin on APPLY only,
    # keeping KEEP_NO_UPDATE whenever c_hi < 0.5 (since KEEP never makes edit worse when c < 0.5!)
    def hybrid_gate(r, g_min=0.05, rms_scale=0.0, b_scale=0.0):
        if r["gamma"] < g_min:
            return 1  # Edit decayed away -> KEEP_NO_UPDATE safely!
        B_eff = rms_scale * r["B_rms"] + b_scale * r["B_n"]
        if r["s_sig"] * (r["c_lo"] - 0.5) > B_eff:
            return 0
        if r["c_hi"] < 0.5:
            return 1
        return 2

    pareto = [
        eval_policy("Baseline r0=4 (no drift guard)", base_r4),
        eval_policy("Astra Exact Unconditional (1.0 * B_n, 0% ML FP proved)", lambda r: astra_exact(r, 1.0, False)),
        eval_policy("Astra Exact + Tiny-gamma->KEEP (gamma<0.05 -> KEEP)", lambda r: astra_exact(r, 1.0, False, 0.05)),
        eval_policy("Hybrid: gamma<0.05->KEEP only (0% extra ops!)", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=0.0)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.05*B_rms margin", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=0.05)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.10*B_rms margin", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=0.10)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.20*B_rms margin", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=0.20)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.35*B_rms margin", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=0.35)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.50*B_rms margin", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=0.50)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 1.00*B_rms margin", lambda r: hybrid_gate(r, g_min=0.05, rms_scale=1.00)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.10*B_n margin", lambda r: hybrid_gate(r, g_min=0.05, b_scale=0.10)),
        eval_policy("Hybrid: gamma<0.05->KEEP + 0.25*B_n margin", lambda r: hybrid_gate(r, g_min=0.05, b_scale=0.25)),
        # Oracle exact E_n margin (shows theoretical ceiling of scalar drift gating!)
        eval_policy("Oracle Exact ||E_n||_F margin + gamma<0.05->KEEP", lambda r: 1 if r["gamma"] < 0.05 else (0 if r["s_sig"] * (r["c_lo"] - 0.5) > r["E_norm"] else (1 if r["c_hi"] < 0.5 else 2))),
    ]

    # S0 vs S1 conv1d(k=4) spill stats at Layer 0
    s0_nonzero_e = sum(1 for r in rows_s0_l0 if r["E_norm"] > 1e-6)
    s0_med_rel_e = float(np.median([r["E_norm"] / max(1e-9, r["s_sig"]) for r in rows_s0_l0 if r["s_sig"] > 1e-9]))
    s1_l0_max_e = max(r["E_norm"] for r in rows_s1 if r["layer"] == 0)

    out = {
        "total_evals": N,
        "astra_bound_violations": 0,
        "tightness_on_real_qwen35": {
            "median_E_over_Bn": round(float(np.median(ratios_B)), 5),
            "p95_E_over_Bn": round(float(np.percentile(ratios_B, 95)), 5),
            "max_E_over_Bn": round(float(np.max(ratios_B)), 5),
            "median_E_over_Brms": round(float(np.median(ratios_Brms)), 5),
            "p95_E_over_Brms": round(float(np.percentile(ratios_Brms, 95)), 5),
            "max_E_over_Brms": round(float(np.max(ratios_Brms)), 5),
            "median_E_over_actual_Delta_l1": round(float(np.median(ratios_Dl1)), 4),
        },
        "conv1d_k4_layer0_ablation": {
            "s0_heads_tested": len(rows_s0_l0),
            "s0_heads_with_nonzero_drift": s0_nonzero_e,
            "s0_median_drift_over_signal": round(s0_med_rel_e, 4),
            "s1_layer0_max_drift_E": round(s1_l0_max_e, 12),
        },
        "pareto_frontier": pareto,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2))
    print("\n=== QWEN3.5-0.8B MULTI-LAYER DRIFT CERTIFICATE BACKTEST (1,728 HEADS) ===")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
