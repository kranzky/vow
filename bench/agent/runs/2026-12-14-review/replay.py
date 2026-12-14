"""Replay the ledger checks from this snapshot. Pass --large for the timing comparison."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
root = here.parents[3]
bench = root / "bench/agent"
trial = bench / "runs/2026-12-02-dry-run"
task = bench / "tally"
cc = root / "build/vowc"
py = sys.executable
os.chdir(root)
if (root / "build/z3/z3").exists():
    os.environ["VOW_Z3"] = str(root / "build/z3/z3")


def run(*args, status=0, contains=None):
    result = subprocess.run(args, capture_output=True, timeout=120)
    if result.returncode != status or (contains and contains not in result.stdout + result.stderr):
        raise RuntimeError((args, result.returncode, (result.stdout + result.stderr)[:1500]))
    return result.stdout, result.stderr


def suite(*program):
    out, _ = run(py, task / "run_tests.py", task / "tests/full", *program, contains=b"100 passed, 0 failed")
    print(Path(program[-1]).name, out.decode().strip())


with tempfile.TemporaryDirectory() as temp:
    d = Path(temp)
    os.environ["VOW_CACHE"] = str(d / "cache")
    for name in ["modern.vow", "extreme.py", "mutation.py", "large.py", "rule.vow"]:
        shutil.copyfile(here / name, d / name)
    print(run(cc, "version")[0].decode().strip())
    run(py, d / "mutation.py")
    run(py, d / "extreme.py")
    run(cc, "build", trial / "vow/tally.vow", "-o", d / "tally")
    for name in ["modern", "mutant"]:
        run(cc, "build", d / (name + ".vow"), "-o", d / name)
    for name in ["tally", "modern", "mutant"]:
        suite(d / name)
    suite(py, trial / "python/tally.py")
    for name in ["first", "boundary"]:
        args = ["balance", d / (name + ".ledger"), "--format", "csv"]
        expected = run(py, task / "reference/tally.py", *args)
        for prog in [[py, trial / "python/tally.py"], [d / "modern"]]:
            if run(*prog, *args) != expected:
                raise RuntimeError((prog, name))
        print(name, "matches the reference in Python and the rewrite")
        if name == "boundary":
            run(d / "tally", *args, status=101, contains=b"integer overflow")
            print("Original Vow exits 101 with an integer overflow as expected")
        else:
            if run(d / "tally", *args) != expected:
                raise RuntimeError("Original on first.ledger")
            wrong, _ = run(d / "mutant", *args, contains=b"total,-1.00")
            print("Deliberate error on first.ledger", wrong.decode().strip(), sep="\n")
    run(cc, "check", "--no-cache", d / "guarded.vow")
    run(cc, "check", "--no-cache", d / "guarded-mutant.vow", status=1, contains=b"cannot prove assertion")
    print("One added assertion verifies the correct branch and blocks the mutation")
    run(cc, "check", "--no-cache", d / "rule.vow")
    bad = (d / "rule.vow").read_text().replace("return if i == missing then", "return if (missing >= 0) and (i == (n - 1)) then")
    (d / "rule-bad.vow").write_text(bad)
    out, err = run(cc, "check", "--no-cache", d / "rule-bad.vow", status=1, contains=b"counterexample:")
    for line in (out + err).decode().splitlines():
        if "counterexample:" in line:
            print("Isolated rule", line.strip())
    if "--large" in sys.argv:
        print(run(py, d / "large.py")[0].decode().strip())
