# Follow-up to the dry run

**14 December 2026**, at commit `f4fc57a` (v0.9.12 with the changes since, which
became v1.0.0). The [dry run](RESULTS.md) of 2 December is as it was: its two
submissions, their authors' notes, the compiler's record and the 100 cases are kept
unchanged in `runs/2026-12-02-dry-run/` and `tally/`. This page adds what was learned
afterwards, when the project was assessed independently (by OpenAI Codex; its memo and
the files behind its figures are in `runs/2026-12-14-review/`) before the decision to
release 1.0 and pause.

Three things are kept apart here, because they are easily run together: how fast the
programs run, how large the finished source is, and what it cost an agent to write.

## What the dry run can and cannot say

One model wrote the project once in Vow and once in Python. Both programs passed all
100 cases, each at its first run of the tests.

| | Vow | Python |
|---|---|---|
| Effort of the one session | 183,000 tokens, 16 min | 66,000 tokens, 4 min |
| Finished source | 751 lines | 389 lines |
| Speed, 200,000 transactions | 0.07 to 0.11 s | 0.60 to 0.72 s |

- **It shows that it can be done.** A model that had never seen Vow wrote 751 lines of
  it from the documents, and the program verified and was right at the first attempt.
- **It does not show that Vow costs an agent less.** In this one trial it cost nearly
  three times the tokens and four times the time.
- **The sessions did different amounts of work.** The
  [Vow author](runs/2026-12-02-dry-run/vow/NOTES.md) also wrote the program a second
  time in Python, as an oracle, and compared the two on about 11,500 random ledgers.
  The [Python author](runs/2026-12-02-dry-run/python/NOTES.md) made about 60 probes by
  hand. The [compiler's record](runs/2026-12-02-dry-run/vow/compiler-log.txt) has the
  first successful check 4 minutes 39 seconds after the first command, so the 16
  minutes are not the time to a working build. There is no count of tokens up to that
  point, so no fairer figure can be given.
- **One run of one task by one model** of the family that wrote Vow's documents
  measures none of this with any confidence. A general advantage in productivity, in
  either direction, is not established.

## The size of the source

The reviewer counted source tokens (`o200k_base`, comments included) and rewrote the
saved Vow program with the language and library as they now are.

| Ledger program | Lines | Source tokens |
|---|---:|---:|
| Python, as submitted | 389 | 3,564 |
| Vow, as submitted | 751 | 7,342 |
| Vow, rewritten with today's features (`runs/2026-12-14-review/modern.vow`) | 518 | 5,271 |

The counts were made again for this page with the reviewer's script
(`runs/2026-12-14-review/count.py`, which needs `tiktoken`) and are the same. The
rewrite passes the 100 cases.

This is an observation about size and nothing more. The reviewer had seen the
solution, the cases and the author's notes, so the rewrite says nothing of what a
fresh author would spend. What it does say: the conditional expression, records,
`set` of a place and the library functions added since the dry run take 28% off the
source, and Vow still needs **48% more tokens than Python** for the same program. On
the six older [runtime benchmarks](../RESULTS.md) the Vow sources total 6,174 tokens
against 2,350 for Python, 3,047 for Go and 3,184 for Rust. Named arguments,
parentheses in place of precedence, labelled block ends and contracts are all tokens.
That is the price of the design, and it is paid on every program.

The documents an author is told to read grew as features were added: the guide, the
specification and the library reference together were 35,835 tokens at the dry run
and are 41,505 now.

## Two cases found afterwards

Both were found by the reviewer in the Vow program that verified and passed all 100
cases. `python3 bench/agent/followup.py` replays both on copies of the saved program
and checks every statement below; it takes a few seconds.

### Minimum integer: what verification did not cover

The task allows any total that fits in a signed 64-bit number of cents. A ledger of
92,234 transactions can bring one account to exactly −2⁶³ cents (92,233 postings of
−999,999,999,999.99 and one of −720,368,548,680.41). The right amount to print is
`-92233720368547758.08`. The saved program's formatter negates the number first:

```
vow: panic at tally.vow:390: integer overflow in '-'
```

and the program exits with status 101. It had verified, and its termination check had
passed. **This is what Vow documents and not a fault in the verifier**: overflow is
not proved absent, it traps, and a proof speaks only of runs that reach the point in
question ([SOUNDNESS.md](../../docs/SOUNDNESS.md), "The claim"). But a reader who took
"verified" to mean "cannot fail" would have been wrong about this program. The Python
program prints the right amount, because Python's integers do not overflow.

With `fmt_amount`'s body replaced by `return decimal(n: c, places: 2)`, a function
`std/text.vow` gained after the dry run, the program prints what the reference does
and still passes the 100 cases. `decimal` works on the digits `int_to_str` gives and
does no arithmetic on the number, so it cannot overflow. Its contract, though, proves
only how long its result is: that the result is exact for every `Int` is said in a
comment and checked by tests, which is the point made below.

### Missing first amount: what one line of contract is worth

A transaction may leave one posting's amount out; the program works it out so that
the transaction totals zero. Change the balance report so that it assumes the posting
without an amount is always the last one (`if i == missing then` becomes
`if (missing >= 0) and (i == (len(posts) - 1)) then`). **The mistaken program
verifies and passes all 100 cases**, because no case leaves out an amount that is not
last. On

```
2026-01-01
  a
  b 1.00
```

it reports a grand total of `-1.00` where the total must be `0.00`.

Add one line after that `if`:

```
assert (i == missing) implies ((total + amt) == 0)
```

The saved program verifies with it. The mistaken one does not:

```
error: cannot prove assertion: (i == missing) implies ((total + amt) == 0)
    Z3 gave up (it reached its work limit, or the theory is incomplete); add an assertion, invariant or check to help it
```

so the build is refused. Z3 gives no counterexample in the full program: the proof is
inconclusive, and an inconclusive proof blocks a build as a refuted one does. (The
reviewer put the same rule in a function of its own, `runs/2026-12-14-review/rule.vow`,
and there Z3 does produce the inputs that break the mistaken version.)

## What the two cases show

- **Nothing protected the rule until someone wrote it down.** The author wrote 22
  lines of contracts in 751, all of them for bounds. The program proved that it never
  indexes out of range, and proved nothing of what it computes. So the verifier did
  not notice a wrong total, and neither did 100 tests.
- **Once written, the rule is checked on every later edit, for every input.** A test
  for the three-line ledger above would also catch this mistake. The assertion catches
  every edit that breaks the rule, including those nobody thought to write a test
  for. That is the advantage Vow has, and it is conditional on a person or a model
  knowing the property and stating it.
- **The same holds in Vow's own code.** Of 725 functions in the compiler, 9 have an
  `ensures` clause; in the standard library, 76 of 157
  (`runs/2026-12-14-review/contracts.txt`). Types, bounds, refinements and effects are
  checked throughout, but what a function is *for* is mostly not stated, even here.
- **"Verified" needs its small print**: every stated contract holds on every run that
  gets there; overflow stops the program; termination is proved only where a measure
  is written; and a contract that says too little proves too little.

## What would be worth measuring

Nothing more is planned: development is paused after 1.0. If it resumes, the
comparison that would decide whether Vow is worth an agent's while is not one more
program written from nothing. It is changes to existing programs that have stated
invariants, against Python with property tests and against Dafny, with the
specification fixed beforehand, equal budgets, repeated runs, unseen tasks, and
everything counted: writing the contracts, failed attempts and a person's review as
well as generation. The reviewer's threshold for reopening development is a cost per
accepted change at least 20% lower at equal quality, or fewer consequential defects
at comparable cost, and that seems right.
