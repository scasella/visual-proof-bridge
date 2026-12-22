# A login limiter that passed its tests

**Asked for:** at most 5 password tries a minute.

[`limiter.py`](limiter.py) is the obvious answer: count the tries in each clock minute, and start again when the minute changes. It passes the three tests most people would write ([`test_limiter.py`](test_limiter.py)).

It also lets **10 tries through in 2 seconds**: five just before the minute changes, five just after. Every test started at the top of a minute, the one start that never fails.

[`check_limiter.py`](check_limiter.py) tries every timing instead: 3,540 ways to space ten tries. Half of them break the promise. It also confirms the ceiling: this version can never let more than 10 through.

[`limiter_fixed.py`](limiter_fixed.py) counts the last 60 seconds instead of the clock minute. The same search finds no failures.

```bash
python3 test_limiter.py     # both versions pass
python3 check_limiter.py    # only one keeps the promise
```

The check saves what it found to [`data/login_limiter_witness_bundle.json`](../../data/login_limiter_witness_bundle.json), which opens in the [bundle viewer](../../demos/bundle_viewer.html). It's the first example there.

We wrote this example for the project, to be short enough to read in a minute. It isn't a transcript of a particular chat.
