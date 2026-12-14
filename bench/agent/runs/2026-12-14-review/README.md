# The review of 14 December 2026

The files behind the figures in [the follow-up](../../FOLLOWUP.md): an independent
assessment of Vow by OpenAI Codex at commit `f4fc57a`, made before the decision to
release 1.0 and pause development. The reviewer's scripts are as they were written,
except that `replay.py` finds the repository from where it now is.

- `modern.vow`: the dry run's ledger program rewritten with the language and library
  as they are now, by a reviewer who had seen the solution. A size observation, not a
  measure of what an author would spend.
- `count.py` and `source-counts.txt`: source tokens (`o200k_base`; needs `tiktoken`).
- `contract-count.py` and `contracts.txt`: functions, and how many state an `ensures`.
- `replay.py` and `replay.txt`: the two ledger cases (`python3
  bench/agent/runs/2026-12-14-review/replay.py`; `--large` adds the timings of
  `large.txt`). `extreme.py`, `mutation.py`, `first.ledger` and `rule.vow` are its
  inputs. [`followup.py`](../../followup.py) checks the same two cases from the saved
  submission alone.
- `test.log`, `fixpoint.log`, `fuzz.log`: the reviewer's runs of the test suite, the
  bootstrap and the generated-program fuzzing.
