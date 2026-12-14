#!/usr/bin/env python3
"""Replays the two follow-up cases of FOLLOWUP.md on the program saved from the dry run.

    python3 bench/agent/followup.py [path to vowc]

Works on copies in a temporary directory: the saved submission is not changed. Exits
with status 1 if anything is not as FOLLOWUP.md says."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
task = here / "tally"
saved = here / "runs/2026-12-02-dry-run/vow/tally.vow"
vowc = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "build/vowc"
py = sys.executable


def run(*args):
    r = subprocess.run([str(a) for a in args], capture_output=True, timeout=600)
    return r.returncode, r.stdout.decode(), r.stderr.decode()


def expect(what, ok):
    print(("ok    " if ok else "WRONG ") + what)
    if not ok:
        sys.exit(1)


def once(source, old, new):
    assert source.count(old) >= 1, old
    return source.replace(old, new, 1)


def build(d, name, source):
    (d / (name + ".vow")).write_text(source)
    code, out, err = run(vowc, "build", d / (name + ".vow"), "-o", d / name, "--no-cache")
    expect(name + ".vow verifies and builds", code == 0)


def suite(d, name):
    code, out, err = run(py, task / "run_tests.py", task / "tests/full", d / name)
    expect(name + " passes the 100 cases", "100 passed, 0 failed" in out)


def balance(d, program, ledger):
    return run(*program, "balance", d / ledger, "--format", "csv")


with tempfile.TemporaryDirectory() as temp:
    d = Path(temp)
    os.environ["VOW_CACHE"] = str(d / "cache")
    print(run(vowc, "version")[1].strip())
    original = saved.read_text()
    reference = [py, task / "reference/tally.py"]
    build(d, "tally", original)
    suite(d, "tally")

    print("\n== Minimum integer: an account that reaches exactly -2^63 cents")
    amount, last = 10**14 - 1, 72036854868041
    assert 92233 * amount + last == 2**63
    with (d / "min.ledger").open("w") as f:
        for i in range(92234):
            x = amount if i < 92233 else last
            f.write("2026-01-01\n  a -%d.%02d\n  %s\n" % (x // 100, x % 100, "b" if i % 2 else "c"))
    want = balance(d, reference, "min.ledger")
    expect("the reference gives a,-92233720368547758.08", "a,-92233720368547758.08\n" in want[1] and want[0] == 0)
    code, out, err = balance(d, [d / "tally"], "min.ledger")
    print("      the saved program: exit %d, %s" % (code, err.strip().replace(str(d) + "/", "")))
    expect("the saved program, which verified, panics with an integer overflow", code == 101 and "integer overflow" in err)
    fixed = once(original, "pad_start, pad_end, repeat)", "pad_start, pad_end, repeat, decimal)")
    begin = fixed.index("fn fmt_amount(c: Int) -> String do\n")
    end = fixed.index("end fn fmt_amount")
    fixed = fixed[:begin] + "fn fmt_amount(c: Int) -> String do\n  return decimal(n: c, places: 2)\n" + fixed[end:]
    build(d, "fixed", fixed)
    suite(d, "fixed")
    expect("with std/text's decimal in fmt_amount, the output is the reference's", balance(d, [d / "fixed"], "min.ledger") == want)

    print("\n== Missing first amount: a mistake that the 100 cases do not catch")
    (d / "first.ledger").write_text("2026-01-01\n  a\n  b 1.00\n")
    right = "      if i == missing then\n        set amt = 0 - total\n      end if\n"
    wrong = once(right, "if i == missing then", "if (missing >= 0) and (i == (len(posts) - 1)) then")
    claim = "      assert (i == missing) implies ((total + amt) == 0)\n"
    mutant = once(original, right, wrong)
    build(d, "mutant", mutant)
    suite(d, "mutant")
    want = balance(d, reference, "first.ledger")
    got = balance(d, [d / "mutant"], "first.ledger")
    expect("the reference totals 0.00", "total,0.00\n" in want[1])
    expect("the saved program gives the reference's output", balance(d, [d / "tally"], "first.ledger") == want)
    print("      the mistaken program: " + " | ".join(got[1].split()))
    expect("the mistaken program, which verified and passed the cases, totals -1.00", "total,-1.00\n" in got[1])
    (d / "guarded.vow").write_text(once(original, right, right + claim))
    code, out, err = run(vowc, "check", d / "guarded.vow", "--no-cache")
    expect("with the assertion added, the saved program still verifies", code == 0)
    (d / "guarded-mutant.vow").write_text(once(original, right, wrong + claim))
    code, out, err = run(vowc, "check", d / "guarded-mutant.vow", "--no-cache")
    for line in (out + err).splitlines():
        if "error" in line or "counterexample" in line or "Z3 gave up" in line:
            print("      " + line.strip().replace(str(d) + "/", ""))
    expect("with the assertion added, the mistaken program does not verify", code != 0 and "cannot prove assertion" in out + err)
