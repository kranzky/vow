# Results

A [follow-up of 14 December 2026](FOLLOWUP.md) adds what was learned after this run:
how its figures should be read, the size of the sources, and two cases found in the
Vow program afterwards. What follows is the dry run as it was reported.

## 2026-12-02: dry run

A first run, to try the project and the harness before the benchmark proper, and to
find what an author stumbles on. One run for each language, so the numbers say little
by themselves; the authors' notes are the result.

- **Author:** Claude Fable 5.2, as a sub-agent with no memory of this repository,
  told to stay in its directory. For Vow it had `docs/SPEC.md`, `docs/VOW_FOR_LLMS.md`,
  `docs/STDLIB.md`, `examples/`, `std/` and the compiler (main at `3475604`, which is
  v0.9.12 with extern functions, the faster loops and I/O, `remove`, `to_str`,
  `last_error`, `std/fs` and `std/sets`), and no other Vow code.
- **Seen by the author:** 29 of the 93 cases. The judge ran all 93, and then the 100
  of the suite as it is now (below).

| | Vow | Python |
|---|---|---|
| Cases passed (of 93, then of 100) | 93, 100 | 93, 100 |
| First build or test run | verified, and passed the 29 | passed the 29 |
| Compiler runs on the program | 8, none failing | |
| Proofs that failed | 0 | |
| Tokens | 183,000 | 66,000 |
| Tool calls | 34 | 11 |
| Time | 16 min | 4 min |
| Lines | 751 | 389 |
| `check` on 200,000 transactions | 0.07 s, 35 MB | 0.60 s, 25 MB |
| `balance` | 0.08 s, 35 MB | 0.66 s, 25 MB |
| `register` (CSV) | 0.11 s, 54 MB | 0.72 s, 56 MB |
| `monthly` | 0.09 s, 36 MB | 0.68 s, 26 MB |

The programs, the authors' notes and the compiler's record are in
`runs/2026-12-02-dry-run/`.

### What it showed

**Correctness and speed were not the difficulty.** The Vow program verified at the
first attempt and was right, and it is eight times as fast as the Python one. The cost
was in effort: nearly three times the tokens, four times the time and twice the lines.
By the author's account most of that was reading the documents before writing, and
writing by hand what the library did not have.

**The proofs were shallow.** The author wrote only the contracts that bounds needed
(22 lines of them in 751), and proved nothing of what the program computes. So this
run did not test whether an author can get a real invariant through. A project for the
benchmark should give contracts something to do: require some property to be stated
and proved, or the comparison with Dafny has nothing to compare.

**What the author wanted and did not have** (from its notes, most costly first):

1. A conditional expression: wanted three times, written each time as a `var` and an
   `if`.
2. A way to return two things: three of the program's seven structs exist only to
   carry a result.
3. Library functions that fit: `trim` and `split` take no set of bytes (the task
   needed "spaces and tabs"), `time.parse` is too generous to validate a bare date,
   and nothing formats an amount of cents. About 100 lines were written by hand for
   these. `std/flags` could not be used because the task fixed its own messages.
4. A way to go through the lines of a text without making a list of them.
5. `set s.field = ...`, and `match` as a value.
6. Answers the documents did not give: whether a variable may have a built-in's name
   (it may), whether a name may be used again in a sibling block (it may), whether
   `print` is buffered (it is), and which updates of a struct's field stay in place.
7. A checked addition, for a program that must not panic on a hostile file.

**What the judge found that the author only avoided by caution.** The author kept a
map in a struct and wrote the lookup and the insert as two statements, unsure whether
one statement would copy. It would have: the one-statement form copied the whole map
at every update (200,000 updates: 2.3 s against 2 ms). That is fixed, and the guide
now says what stays in place.

**The specification.** Both authors listed places where they had to guess (a `\r` at
the end of a file, the year 0000, an option before the command, an indented comment,
empty CSV and JSON reports, a CSV rule that could never apply). `TASK.md` now settles
each, with seven more cases; both programs pass all 100.

### Changes made after it

- A struct's field is moved into `insert`, `push`, `set_at` or `remove` even when the
  operation's other arguments read the field (the copy above).
- The guide answers the questions in 6, and the error for `if` where a value is
  wanted says what to write.
- `TASK.md` and the tests, as above.

Not changed at the time, because each is a decision about the language or the
library: 1, 2, 4, 5 and 7, and the library functions in 3. Decided since, and done:

- 3: `std/text` has `trim_any`, `skip_any`, `skip_to_any`, `find_any`, `split_any`,
  `fields`, `pad_int`, `decimal` and `parse_decimal`, and `std/time` has `parse_date`.
- 1 and half of 5: `if` and `match` are expressions as well as statements
  (`let w = if t > 0 then t else 0`), and a contract can look inside an `Option` or a
  `Result` with a match expression, which is what made the author use sentinel
  integers.
- 2: a function returns a record, `-> (ok: Bool, cents: Int)`, and the caller binds
  its fields with `let (ok, cents) = ...`: no struct is declared to carry a result.
- The rest of 5: `set s.field = e`, and `set xs[i] = e`, `set m[k] = e` and places in
  those (`set s.items[i].qty = e`), updated in place however deep.
- 4: `next_line` of `std/lines.vow` gives a line and where the next starts (a record),
  so a text is gone through holding one line at a time.
- 7: the built-ins `checked_add`, `checked_sub` and `checked_mul` give an
  `Option<Int>`, `None` for an overflow.

### Limits of this run

One run each, by a model of the same family as the one that wrote Vow's documents and
compiler, on a task whose difficulty is in parsing and formatting. It measures whether
the documents are enough to write correct Vow at the first attempt (here, yes), not
how Vow fares with another model, a harder program or a proof that matters.
