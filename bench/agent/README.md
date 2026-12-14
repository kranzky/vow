# The agent benchmark

The [dry run](RESULTS.md) compared one agent-written Vow program with one
agent-written Python program. Both were judged as commands against the same
test suite. The [1.0 launch plan](../../ROADMAP.md) uses this evidence and
defers the larger comparison across nine languages.

## The project: `tally`

`tally/TASK.md` is the whole specification, and is what an author is given: a
command-line program that reads a plain-text ledger of double-entry transactions and
reports on it (`check`, `balance`, `register`, `monthly`; text, CSV and JSON output;
exact error messages and exit statuses).

| File | What it is |
|---|---|
| `tally/TASK.md` | the specification |
| `tally/reference/tally.py` | the reference implementation: the expected results are what it does |
| `tally/make_tests.py` | writes `tests/full` (every case) and `tests/visible` (the third of them an author is given) from the reference |
| `tally/run_tests.py` | runs a program against one of those: `run_tests.py tests/full ./tally` |
| `tally/make_large.py` | writes a ledger of 200,000 transactions, for timing |
| `tally/judge.py` | the whole suite, then time and peak memory on the large ledger: `judge.py ./tally` |

## Giving it to an author

An author works in a directory that holds `TASK.md`, `run_tests.py`, `tests/` (a copy
of `tests/visible`) and, for Vow, the documents an author of Vow has (`docs/SPEC.md`,
`docs/VOW_FOR_LLMS.md`, `docs/STDLIB.md`, `examples/`, `std/`) and the compiler. The
author is told to stay in that directory, to write the program, and to hand in notes on
what cost the most attempts. For Vow the compiler is run through a script that records
each use (its arguments, exit status, output, and the source when it fails), so that
failed compiles and failed proofs can be counted afterwards.

## Results

`RESULTS.md` records each run: the model, the language, what the judge reported and
what the author's notes and the compiler's record showed.
