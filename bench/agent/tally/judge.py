#!/usr/bin/env python3
"""Judges a tally program: the whole test suite, then time and memory on a large ledger.

  judge.py <program> [arguments of the program ...]

Prints the number of cases passed, and for each of four commands on a ledger of 200,000
transactions whether its output is the reference's, the wall time (best of three) and
the peak memory."""
import hashlib, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))


def measure(cmd, cwd):
    best, mem, out = None, 0, b""
    for _ in range(3):
        t0 = time.time()
        p = subprocess.run(["/usr/bin/time", "-l"] + cmd, cwd=cwd, capture_output=True)
        dt = time.time() - t0
        out = p.stdout
        for line in p.stderr.decode("latin-1").splitlines():
            if "peak memory footprint" in line or "maximum resident set size" in line:
                mem = max(mem, int(line.split()[0]))
        if best is None or dt < best:
            best = dt
    return best, mem, hashlib.sha256(out).hexdigest()


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: judge.py <program> [arguments ...]")
    program = [os.path.abspath(a) if os.path.exists(a) else a for a in sys.argv[1:]]
    r = subprocess.run([sys.executable, os.path.join(HERE, "run_tests.py"), os.path.join(HERE, "tests", "full")] + program, capture_output=True, text=True)
    lines = r.stdout.strip().splitlines()
    for line in lines:
        if line.startswith("FAIL"):
            print(line)
    print("suite: " + (lines[-1] if lines else "no output"))
    with tempfile.TemporaryDirectory() as d:
        big = os.path.join(d, "big.ledger")
        with open(big, "wb") as f:
            subprocess.run([sys.executable, os.path.join(HERE, "make_large.py")], stdout=f, check=True)
        reference = [sys.executable, os.path.join(HERE, "reference", "tally.py")]
        for args in (["check", "big.ledger"], ["balance", "big.ledger"], ["register", "big.ledger", "expenses:food", "--format", "csv"], ["monthly", "big.ledger"]):
            want = hashlib.sha256(subprocess.run(reference + args, cwd=d, capture_output=True).stdout).hexdigest()
            secs, mem, got = measure(program + args, d)
            print("large %-8s %s  %.2f s  %.0f MB" % (args[0], "same" if got == want else "DIFFERENT", secs, mem / 1048576))


if __name__ == "__main__":
    main()
