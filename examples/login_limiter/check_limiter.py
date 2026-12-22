#!/usr/bin/env python3
"""
Does the login limiter keep its promise at every timing, or only the ones the tests tried?

Promise:  at most 5 tries get through in any 60 seconds.
Attack:   10 tries, evenly spaced. Vary when the first lands (s, seconds past the minute) and how long
          the ten take from first to last (w, seconds).
Proved:   the clock-minute version never lets more than 10 through in 60 seconds, because any 60-second
          stretch touches at most two clock minutes and each lets at most 5 through.
Searched: every whole-second timing, then random bursts that aren't evenly spaced.

Times are exact fractions, so a try that lands on the minute is never misplaced by rounding.

    python3 check_limiter.py           # check, and compare with the saved bundle
    python3 check_limiter.py --write   # check, and rewrite the bundle
"""
import json
import random
import re
import sys
from fractions import Fraction
from pathlib import Path

import limiter
import limiter_fixed

PROMISE, TRIES = 5, 10
BUNDLE = Path(__file__).resolve().parents[2] / "data" / "login_limiter_witness_bundle.json"
checks = 0


def hold(claim, why):
    """Count a check, and stop at the first one that fails."""
    global checks
    checks += 1
    assert claim, why


def burst(s, w):
    return [s + Fraction(i * w, TRIES - 1) for i in range(TRIES)]


def most_in_60s(Limiter, times):
    """The most tries let through in any 60 seconds: [t, t + 60) for the best t."""
    door = Limiter()
    through = [t for t in times if door.allow(t)]
    return max((sum(t <= u < t + 60 for u in through) for t in through), default=0)


def formula(s, w):
    """The same count in closed form: 5 from each side of the minute, or fewer if fewer were sent."""
    before = sum(t < 60 for t in burst(s, w))
    return min(PROMISE, before) + min(PROMISE, TRIES - before)


def search():
    """Every whole-second start and length. Returns what each version let through."""
    first, fixed = {}, {}
    for s in range(60):
        for w in range(1, 60):
            times = burst(s, w)
            first[s, w] = most_in_60s(limiter.LoginLimiter, times)
            fixed[s, w] = most_in_60s(limiter_fixed.LoginLimiter, times)
            hold(first[s, w] <= 2 * PROMISE, f"more than 10 at {s}, {w}")
            hold(first[s, w] == formula(s, w), f"formula off at {s}, {w}")
            hold(fixed[s, w] <= PROMISE, f"the fix breaks at {s}, {w}")
    rng = random.Random(5)
    for _ in range(4000):  # bursts with no pattern to them, over up to five minutes
        times = sorted(Fraction(rng.randrange(0, 300_000), 1000) for _ in range(rng.randrange(6, 40)))
        hold(most_in_60s(limiter.LoginLimiter, times) <= 2 * PROMISE, f"more than 10 at {times}")
        hold(most_in_60s(limiter_fixed.LoginLimiter, times) <= PROMISE, f"the fix breaks at {times}")
    return first, fixed


def bundle(first):
    xs, ys = [*range(0, 60, 2), 59, 60], [1, *range(2, 60, 2), 59]  # the pins below sit on these
    exact = [[formula(s, w) for s in xs] for w in ys]
    broken = sum(v > PROMISE for v in first.values())

    def pin(pid, label, kind, s, w, summary):
        return {"id": pid, "label": label, "kind": kind, "coords": {"s": s, "w": w},
                "metrics": {"exact": formula(s, w), "bound": 2 * PROMISE, "baseline": PROMISE}, "summary": summary}

    return {
        "schema_version": "witness_bundle/v1",
        "theorem": {
            "id": "login_limiter_clock_minute",
            "title": "Login limiter: how many tries get through?",
            "statement": "A limiter that restarts its count each clock minute lets at most 10 tries through in any 60 seconds, and 10 do get through when a burst straddles the minute.",
            "topology": "scalar_manifold_2d",
            "slice_disclosure": "ten evenly spaced tries against a limiter that promises 5 in any 60 seconds",
        },
        "integrity_seal": {
            "verified": True, "tolerance": 1e-9, "checks_passed": checks, "bound_violations": 0,
            "verifier_script": "examples/login_limiter/check_limiter.py",
        },
        "axes": [
            {"name": "First try, seconds past the minute", "symbol": "s", "domain": [0, 60]},
            {"name": "Seconds from first try to last", "symbol": "w", "domain": [1, 59]},
        ],
        "pinned_witnesses": [
            pin("two_seconds", "Ten tries in two seconds", "extremal", 59, 2, "Five land just before the minute and five just after."),
            pin("where_tests_ran", "Where the tests ran", "operating_point", 0, 4, "Every test started at the top of a minute, the one start that never fails."),
            pin("slow_burst", "A slow burst", "counterexample", 40, 30, "No hurry needed: spread over half a minute, nine still get through."),
            pin("inside_one_minute", "Inside one minute", "operating_point", 20, 30, "The minute never ticks over, so the limit holds."),
        ],
        "phase_boundaries": [
            {"id": "crosses", "label": "The last try reaches the next minute", "formula": "s + w = 60"},
            {"id": "worst", "label": "Half before the minute, half after", "formula": "s + w/2 = 60"},
        ],
        "cegar_off_slice": {
            "hidden_axes": ["number of tries", "uneven spacing", "several attackers", "clock changes"],
            "summary": f"All {len(first):,} whole-second timings were run, and {broken:,} let more than 5 through. 4,000 random bursts never passed 10. Counting the last 60 seconds instead of the clock minute gave 0 failures in both searches.",
        },
        "surface_grid": {
            "x_vals": xs, "y_vals": ys, "exact": exact,
            "bound": [[2 * PROMISE] * len(xs) for _ in ys], "baseline": [[PROMISE] * len(xs) for _ in ys],
            "objective": "minimize", "z_label": "tries let through in 60 seconds",
            "exact_label": "Tries let through", "baseline_label": "the promise",
            "better_label": "Keeps the promise", "worse_label": "Breaks the promise",
        },
        "thin_air_gap": "One login page with one clock. Several servers that each keep their own count would let more through, and nothing here models that.",
    }


if __name__ == "__main__":
    first, fixed = search()
    broken = sum(v > PROMISE for v in first.values())
    print(f"Timings tried:           {len(first):,}")
    print(f"First version, broken:   {broken:,} ({100 * broken / len(first):.0f}%), worst {max(first.values())} tries in 60 seconds")
    print(f"Fixed version, broken:   {sum(v > PROMISE for v in fixed.values())}, worst {max(fixed.values())}")
    print(f"Checks passed:           {checks:,}")
    text = json.dumps(bundle(first), indent=1, ensure_ascii=False) + "\n"
    text = re.sub(r"\[[\d,\s]+\]", lambda m: re.sub(r"\s+", " ", m[0]).replace("[ ", "[").replace(" ]", "]"), text)  # one row per line
    if "--write" in sys.argv:
        BUNDLE.write_text(text)
        print(f"Wrote data/{BUNDLE.name}")
    else:
        assert BUNDLE.read_text() == text, "data/login_limiter_witness_bundle.json is out of date: run with --write"
        print("The saved bundle matches.")
