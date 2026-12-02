# Notes on writing tally in Vow

## Result

- `bin/vowc build tally.vow -o tally` succeeds with verification on. No `--no-verify`,
  no `extern fn`, no `check`, no `assert`, no other program run.
- `python3 run_tests.py tests ./tally`: 29 passed, 0 failed.
- `bin/vowc check tally.vow --totality`: "proved to terminate: 91 of 91 functions".
- One file, `tally.vow`, 751 lines after `vowc fmt` (30 functions, 7 structs).
- Compiler runs on `tally.vow`: 8 in all (check, build, check --totality, fmt, three
  more builds after formatting and at the end, and fmt --check).
  None of them reported an error. Two more runs were small probes written for these
  notes (below).
- 200,000 transactions (a 24 MB file): `check` 0.07 s, `balance` 0.08 s, `monthly` 0.10 s,
  `register` of 200,000 rows 0.34 s (text) on this machine.

Beyond the visible tests I wrote a second implementation in Python from TASK.md
(`mytests/ref.py`, which also passes the 29 cases) and compared the two on about
11,500 random ledgers and command lines (`mytests/fuzz.py`; roughly 2,200 of them ended
in a report, the rest in one of the errors): no differences in standard output,
standard error or status. `mytests/` also holds the small ledgers I tried by hand and
the two probe programs mentioned below; none of it is part of the program.

That comparison checks my Vow against my reading of the task, not my reading against
yours; the readings I was unsure of are listed at the end.

## What took the most attempts

Nothing took more than one. The first `vowc check` of the whole program answered `ok`
(in 0.26 s, which surprised me enough that I ran `--totality` to see that it had
proved something). So I have no compiler message from `tally.vow` to quote. I read the
whole guide and SPEC.md, STDLIB.md, `std/text.vow`, the start of `std/time.vow`,
`examples/report.vow` and `examples/wordfreq.vow` before writing a line, and wrote the
program against section 2 of the guide as a checklist. In candour, two things made
this easy that say little about harder programs:

- The contracts I wrote are only the ones bounds need: every scanning helper says
  `ensures (from <= result) and (result <= len(s))`, parameters carry
  `where (0 <= it) and (it <= len(s))`, and `date_of_line` says
  `(result >= 0) implies (len(line) >= 10)` so its caller may slice from 10. I proved
  nothing about what the program computes (that a transaction's amounts sum to zero,
  that the running total is the sum so far). The task did not ask for it and I did not
  try, so the trial did not exercise quantified invariants at all.
- The patterns the guide warns about were the ones I needed. "After a loop you know
  the invariants" and the `(a <= b)` example in section 4 are exactly `trim_blanks`;
  the `while (i < n) and is_alnum(src[i]) invariant start <= i invariant i <= n` line
  is exactly `skip_word`. I copied their shape.

The one compiler error I saw was from a probe, to learn what a conditional expression
would give:

```
let w = if t > 0 then t else 0
mytests/probe2.vow:11:11: error: expected an expression, found 'if'
```

Clear enough, though it could say that `if` is a statement only.

## Looked for and did not find, or had to work around

1. **A conditional expression.** Three times I wanted
   `let amt = if i == missing then 0 - total else posts[i].amount` and wrote

   ```
   var amt = posts[i].amount
   if i == missing then
     set amt = 0 - total
   end if
   ```

   and likewise `set known = cmd >= 1` inside an `if`/`elif` chain where a `match`
   or conditional value would have read better. The guide never says there is none; I
   inferred it from the grammar of expressions in SPEC.md.

2. **Returning two things.** No tuples, and "contracts cannot look inside an Option",
   so `parse_amount` returns a `struct Amount(ok, value)` and `parse_posting` a
   `struct PostingLine(err, account, amount, priced)`, and dates are an `Int` with -1
   for "not a date". It works, and the sentinel `Int` is the form the library itself
   uses (`find_byte`), but I declared seven structs for a 750-line program, three of
   them only to carry a result. `Option<Int>` would have been the natural type for
   `parse_amount`; I avoided it only because a `match` at each use is four lines
   where `if not amt.ok` is one.

3. **`std/flags.vow` could not be used**, though the guide points command-line
   programs to it. It accepts `-name` and `--name=value`, has switches, and words its
   errors its own way (`unknown option --x`), and TASK.md fixes different rules and
   messages (`unknown option: --x`, an option's value is the next argument "whatever
   that argument is", errors in a fixed order). So `parse_cli` is 100 lines by hand.
   That is the task's doing, not the library's, but it means the trial did not test
   `flags`.

4. **`trim` trims too much for this task.** `std/text.vow`'s `trim` and `is_space`
   count `\r` and `\n`; the task says spaces and tabs only. I wrote `is_blank`,
   `trim_blanks`, `skip_blanks` and `skip_word`. A `trim` that takes the set of bytes
   (or a predicate, if there were function values) would have saved 40 lines. Same
   for `split`: it splits on one byte, and I needed "one or more spaces or tabs".

5. **`time.parse` is too generous to validate `YYYY-MM-DD`** (it takes times, zones,
   a space for the `T`), so I checked the ten bytes by hand and used only
   `time.is_date(year:, month:, day:)`, which was exactly right. A
   `time.parse_date(s) -> Option<...>` for a bare date, or a `str_to_int` on a slice,
   would have replaced 15 lines of `(s[0] - '0') * 1000 + ...`.

6. **Formatting money.** There is `float_to_fixed` but nothing for an `Int` of cents,
   and nothing like `pad_start` with a number (`int_to_str` padded with zeros). I
   wrote `fmt_amount` and `two`. Small, but every program that prints money or dates
   will write them.

7. **Whether a local may have a built-in's name.** The guide lists the built-ins and
   the keywords but does not say whether `ln`, `exp`, `keys`, `has`, `args`, `run`,
   `round` may name a variable. I assumed not and renamed `ln` (my first name for the
   current line), `exp` and `keys` before the first compile. A probe afterwards
   (`let ln = len(s)`) verified without complaint, so the care was wasted. One
   sentence in rule 6 would settle it.

8. **Whether sibling blocks may reuse a name.** Rule 5 ("no shadowing ... including
   in nested blocks and loop variables") left me unsure whether two `for i` loops one
   after the other, or `var amt` in each of three `elif` branches, count. I wrote
   `i`, `j`, `k` and `amt`, `amt2`, `amt3` to be safe (they are still in `finish`).
   The probe showed that siblings may reuse names; `std/text.vow`'s `lines` does it
   with `stop`, which I noticed only later. The rule could say "a name is free again
   after the block that declared it ends".

9. **Is `print` buffered?** Nothing says whether many small `print`s are slow. I
   built each report as one `String` with `++` and printed once, relying on the
   guide's promise that `set s = s ++ x` is linear. It was fast (16 MB of JSON in
   0.18 s), but I do not know whether printing line by line would have been as good
   and used less memory.

10. **In-place updates through `inout` and `with`.** The guide is specific about
    `set s = s with (items: push(list: s.items, item: x))` reading `s.items` once.
    I was unsure about three variations and found no statement on them:
    a `with` that sets two fields at once; the same update when `s` is an `inout`
    parameter rather than a local; and a `lookup` on `a.totals` just before the
    `insert` into it. I wrote the lookup as a separate `let before = ...` statement
    and one field per `with`, and measured rather than reasoned: 400,000 hash-map
    updates in 0.08 s says it was in place. A way to *ask* (a compiler flag listing
    the updates that copy) would beat measuring.

11. **Overflow.** The guide is clear that overflow is not proved and traps. An amount
    has at most 12 digits before the point, so one is below 10^14 cents and sums of
    any real ledger fit; a hostile file with 100,000 postings of 999999999999.99
    would end the program with status 101 and a panic rather than a tally error. I
    left it: there is no checked addition returning an `Option`, and no bound in the
    task to test against.

12. **The guide refers to files that are not here.** `compiler/`, `tools/vowsite/`
    and `tests/run/...` are cited as the sources of patterns. Nothing was lost, but I
    did look for `compiler/codegen.vow` to see a larger `inout` state in use.

13. **`exit` in a branch.** Rule 15 says code after `exit` in the same block is an
    error, and `examples/report.vow` wraps `exit` in `fail` and then writes `return`.
    I was not sure a `match` arm ending in `exit(2)` would satisfy "returns on every
    path" in `main`; it did (main returns `Unit`, so the question may not arise). For
    a function that returns a value, I do not know whether `exit` or `panic` as the
    last statement of a branch counts as returning.

## What I wished I could write

```
let amt = if i == missing then -total else posts[i].amount     // conditional value
let (ok, cents) = parse_amount(...)                             // two results
for line in lines_of(text) do ... end for                       // lines without building a list
set a.grand = a.grand + amt                                     // field update
case "check" then 0 case "balance" then 1 ...                  // match as a value
```

`for line in lines(text)` exists, but it builds the whole list of lines first, and the
task asked not to store more than the file and the totals, so the main loop walks the
text with `find_byte` and `slice` and handles `\r` itself (12 lines). An iterator, or
a documented `next_line(s, from) -> (line, next)`, is what I wanted.

## Pleasantly easy

- **The first check passed.** Bounds proofs for hand-written scanners went through
  with the obvious invariants, including `parse_amount`, which moves an index through
  an optional sign, a digit loop, a point and one or two digits, and `parse_date`,
  whose `where len(it) >= 10` on the parameter made ten constant indexes free.
- **Parameter refinements that name earlier parameters**
  (`to: Int where (from <= it) and (it <= len(s))`) are the right tool for
  "this function works on `s[from..to]`": callers proved them from `skip_blanks` and
  `skip_word`'s `ensures` with no help.
- **`try` on a `Result<Unit, String>` call with an `inout` argument** inside a loop
  (`try finish(a: inout a, ...)`) did what I hoped, and made "the first error stops
  the program" one word.
- **`starts_with` being transparent**: testing `starts_with(s: a, p: "--")` proved the
  field refinement `arg: String where len(it) >= 2`, which later made
  `slice(of: op.arg, from: 2, to: len(op.arg))` free. I did not have to think.
- **`sort_by` with a list of keys, stable**, was exactly "in order of date, and for
  equal dates in the order of the file". `keys` of a map being sorted by bytes was
  exactly the balance report's order.
- **`HashMap` and `Map` sharing operations**, with a clear rule for choosing.
- **`pad_start` and `pad_end`** did every column, "wider if needed" included.
- **Character literals as `Int`s** (`'0'`, `'\t'`, `'"'`) made the byte tests short.
- **`vowc fmt`** just worked, and the labelled `end`s meant I never lost my place in
  nested `match`/`if` blocks, which I expected to dislike and did not.
- **`--totality`** proving all 91 functions with the measures I had written by habit
  from the guide's examples.

## Readings of TASK.md I was unsure of

- A `\r` is dropped only when the `\n` follows it. A last line ending in `\r` with no
  `\n` keeps it (and is then an invalid account name, or unexpected text).
- An amount with more than 12 digits before the point is `invalid amount`.
- `check` always says `transactions` and `postings`, also for one.
- Year `0000` is a year (and a leap year); dates are not otherwise limited.
- `--` alone is an option with an empty name, so `unknown option: --`, and it takes
  the next argument as its value like any other.
- The description is trimmed of spaces and tabs only, so the CSV rule about a leading
  or trailing space can never apply; it is implemented all the same.
