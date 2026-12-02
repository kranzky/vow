#!/usr/bin/env python3
"""Summarises the record a compiler wrapper kept of an author's run (see README.md):

  compiler_log.py <log directory>

How many times the compiler was run, how many of those failed, and the kinds of error
it reported, most frequent first: a proof that did not go through ("cannot prove ...")
apart from the errors of syntax and types."""
import collections, os, re, sys


def kind(msg):
    msg = re.sub(r"'[^']*'", "'_'", msg)
    msg = re.sub(r"\b\d+\b", "N", msg)
    if msg.startswith("cannot prove"):
        m = re.match(r"cannot prove ([a-z_ ]+?)(:| of | is | satisfies |$)", msg)
        return "proof: " + (m.group(1).strip() if m else msg[:40])
    return msg[:90]


def main():
    d = sys.argv[1]
    runs = [l.split(" ", 4) for l in open(os.path.join(d, "log.txt")).read().splitlines()]
    failed = [r for r in runs if r[2] != "status=0"]
    by_cmd = collections.Counter((r[4].split("=", 1)[1].split(" ")[0] if "=" in r[4] else "?") for r in runs)
    print("%d compiler runs, %d failed; by command: %s" % (len(runs), len(failed), dict(by_cmd)))
    kinds = collections.Counter()
    proofs = other = 0
    for r in failed:
        seen = set()
        path = os.path.join(d, r[0] + ".err")
        for line in open(path, errors="replace").read().splitlines():
            m = re.match(r"\S+:\d+:\d+: error: (.*)", line)
            if m:
                k = kind(m.group(1))
                kinds[k] += 1
                seen.add(k.startswith("proof:"))
        if True in seen:
            proofs += 1
        elif seen:
            other += 1
    print("failed runs with a proof failure: %d; with only other errors: %d" % (proofs, other))
    for k, n in kinds.most_common(40):
        print("%4d  %s" % (n, k))


if __name__ == "__main__":
    main()
