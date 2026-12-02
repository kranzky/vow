#!/usr/bin/env python3
"""Runs a tally program against a test directory made by make_tests.py.

  run_tests.py <tests directory> <program> [arguments of the program ...]

For each case the program is run in the tests directory with the case's arguments; its
standard output, standard error and exit status must be exactly those recorded. Prints
each failure and a count, and exits with status 1 if any case failed."""
import json, os, subprocess, sys


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: run_tests.py <tests directory> <program> [arguments ...]")
    tests = os.path.abspath(sys.argv[1])
    # A path among the program's words is made absolute: the program runs elsewhere.
    program = [os.path.abspath(a) if os.path.exists(a) else a for a in sys.argv[2:]]
    with open(os.path.join(tests, "cases.json")) as f:
        cases = json.load(f)
    failed = 0
    for c in cases:
        try:
            p = subprocess.run(program + c["args"], cwd=tests, capture_output=True, timeout=30)
            got = (p.stdout.decode("latin-1"), p.stderr.decode("latin-1"), p.returncode)
        except subprocess.TimeoutExpired:
            got = ("", "(timed out)", -1)
        want = (c["stdout"], c["stderr"], c["status"])
        if got != want:
            failed += 1
            print("FAIL %s: tally %s" % (c["name"], " ".join(c["args"])))
            for what, g, w in zip(("stdout", "stderr", "status"), got, want):
                if g != w:
                    print("  %s: expected %r" % (what, w if len(repr(w)) < 400 else repr(w)[:400] + "..."))
                    print("  %s:      got %r" % (" " * len(what), g if len(repr(g)) < 400 else repr(g)[:400] + "..."))
    print("%d passed, %d failed" % (len(cases) - failed, failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
