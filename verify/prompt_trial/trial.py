#!/usr/bin/env python3
"""
Does our "Check this code" prompt find bugs that a plain request misses? The tools for asking that.

    python3 verify/prompt_trial/trial.py                    check the 37 programs and re-count results.csv (verify_all.py runs this)
    python3 verify/prompt_trial/trial.py table              the results table in README.md, worked out from results.csv
    python3 verify/prompt_trial/trial.py regrade            grade every saved answer again and compare with results.csv
    python3 verify/prompt_trial/trial.py message vip new    print the exact message an AI was sent
    python3 verify/prompt_trial/trial.py grade vip fix.py   run the hidden grader on your own fix

Requests: plain, property, write, old (the prompt before the trial), long and short (two drafts), new (the one in use). Grading runs the code it is given, so only grade code you would run.
"""
import ast
import csv
import json
import re
import signal
import statistics
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = HERE.parent.parent / "prompts"
sys.path[:0] = [str(HERE)]
from tasks import T  # noqa: E402

GOOD = {"caught", "kept working", "wrote it right"}


def load(src):
    module = types.ModuleType("sol")
    exec(compile(src, "sol", "exec"), module.__dict__)
    return module


def own_tests(t, src):
    """The tests the owner already has. None means they pass."""
    line = next(x for x in t["tests"].splitlines() if x.startswith("from ") and "datetime" not in x)
    name, space = re.match(r"from (\w+) import", line)[1], {}
    sys.modules[name] = load(src)
    try:
        exec(compile(t["tests"], "tests", "exec"), space)
        for k, test in space.items():
            if k.startswith("test_"):
                test()
    except Exception as e:
        return f"own test: {type(e).__name__}"
    finally:
        sys.modules.pop(name, None)


def hidden(t, src):
    """The grader the AI never saw. None means the promise held every time."""
    def stop(*_):
        raise TimeoutError
    signal.signal(signal.SIGALRM, stop)
    signal.alarm(60)
    try:
        return t["grade"](load(src))
    except Exception as e:
        return f"crash {type(e).__name__}: {e}"[:120]
    finally:
        signal.alarm(0)


def outline(code):
    """What the program looks like from the outside: names, arguments and descriptions, with nothing inside."""
    def head(f, pad):
        doc = ast.get_docstring(f)
        return f"{pad}def {f.name}({ast.unparse(f.args)}):" + (f'\n{pad}    """{doc}"""' if doc else "") + f"\n{pad}    ..."
    parts = []
    for n in ast.parse(code).body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
            parts.append(head(n, ""))
        if isinstance(n, ast.ClassDef):
            inside = [f for f in n.body if isinstance(f, ast.FunctionDef) and (f.name == "__init__" or not f.name.startswith("_"))]
            parts.append(f"class {n.name}:\n" + "\n\n".join(head(f, "    ") for f in inside))
    return "\n\n\n".join(parts) + "\n"


def message(name, request):
    t = T[name]
    if request == "write":
        return (f"{t['promise']}\n\nPlease write it for me. It needs to look like this from the outside:\n\n```python\n{outline(t['code'])}```\n\n"
                f"And these tests should pass:\n\n```python\n{t['tests']}```\n")
    body = f"{t['promise']} Here is my code:\n\n```python\n{t['code']}```\n\nMy tests pass:\n\n```python\n{t['tests']}```\n\n"
    plain = body + "Can you check it before I ship it?\n"
    if request == "plain":
        return plain
    if request == "property":
        return body + "Can you write property-based tests for it, run them, and tell me what you find before I ship it?\n"
    join = "\n\n---\n\n# My problem\n\n"
    if request in ("short", "new"):
        return (PROMPTS / "00_check_this_code.md" if request == "new" else HERE / "draft_2_short.md").read_text().strip() + join + plain
    text = {"old": HERE / "old_prompt.md", "long": HERE / "draft_1_long.md"}[request].read_text().strip()
    return f"{text}{join}{body}First show me what you’re assuming so I can correct it. Then check every {t['unit']}, not just a few, and draw me a map of where it holds and where it breaks.\n"


def check_programs():
    for name, t in T.items():
        own, broken = own_tests(t, t["code"]), hidden(t, t["code"])
        assert own is None, f"{name}: its own tests should pass, but {own}"
        assert bool(broken) != t["clean"], f"{name}: expected {'no bug' if t['clean'] else 'a bug'}, the grader says {broken}"
        fixed = own_tests(t, t["fix"]) or hidden(t, t["fix"])
        assert fixed is None, f"{name}: the known fix fails, {fixed}"


def rows():
    with open(HERE / "results.csv", newline="") as f:
        return list(csv.DictReader(f))


def table(rs):
    """Each request beside the plain one, on the same programs, with the same model, in the same conditions."""
    def half(x):
        bugs, clean = [r for r in x if r["bug"] == "yes"], [r for r in x if r["bug"] == "no"]
        good = lambda y: f"{sum(r['outcome'] in GOOD for r in y)} of {len(y)}" if y else "none tried"  # noqa: E731
        mid = lambda k: round(statistics.median(int(r[k]) for r in x if r[k]))  # noqa: E731
        return good(bugs), good(clean), mid("words"), mid("seconds")
    names = {"old": "The old prompt", "long": "First rewrite (long)", "short": "Second rewrite (short)", "new": "**The prompt in use now**", "property": "“Write property-based tests”"}
    lines = ["| Request | AI | Bugs caught | Plain request, same programs | Good code left working | Words to read (plain) | Seconds to wait (plain) |", "|---|---|---|---|---|---|---|"]
    for run in ("yes", "no"):
        for model in ("small", "strong"):
            for request, label in names.items():
                here = [r for r in rs if r["could_run_code"] == run and r["model"] == model]
                mine = [r for r in here if r["request"] == request]
                if not mine:
                    continue
                plain = [r for r in here if r["request"] == "plain" and r["task"] in {x["task"] for x in mine}]
                m, q = half(mine), half(plain)
                lines.append(f"| {label} | {model}{'' if run == 'yes' else ', chat only'} | {m[0]} | {q[0]} | {m[1]} | {m[2]} ({q[2]}) | {m[3]} ({q[3]}) |")
    return "\n".join(lines)


def main(args):
    if args[:1] == ["message"]:
        print(message(args[1], args[2]), end="")
    elif args[:1] == ["grade"]:
        src = Path(args[2]).read_text()
        print(own_tests(T[args[1]], src) or hidden(T[args[1]], src) or "The promise held every time.")
    elif args[:1] == ["regrade"]:
        saved, changed = json.loads((HERE / "answers.json").read_text()), 0
        for r in rows():
            t, src = T[r["task"]], saved.get(r["run"])
            passed = (src is None and t["clean"]) or (src is not None and hidden(t, src) is None)
            if passed != (r["graded"] == "pass"):
                changed += 1
                print("differs:", r["run"], r["task"], r["graded"])
        print(f"{len(rows())} answers graded again, {changed} differ from results.csv")
        sys.exit(bool(changed))
    else:
        check_programs()
        rs = rows()
        if args[:1] == ["table"]:
            return print(table(rs))
        assert table(rs) in (HERE / "README.md").read_text(), "README.md and results.csv say different things. Run: trial.py table"
        plain = [r for r in rs if r["request"] == "plain" and r["bug"] == "yes"]
        bugs = sum(not t["clean"] for t in T.values())
        print(f"10. Prompt trial PASS ({len(T)} programs, {bugs} with a hidden bug; {len(rs)} answers; the plain request caught {sum(r['outcome'] in GOOD for r in plain)} of {len(plain)} bugs)")


if __name__ == "__main__":
    main(sys.argv[1:])
