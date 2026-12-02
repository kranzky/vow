# Notes on tally.py

## Visible tests

29 of 29 pass.

## Test runs

I ran `python3 run_tests.py tests python3 tally.py` twice:

1. Straight after writing `tally.py` in one go: 29 passed, 0 failed.
2. After my own probing (no code changes in between) and removing my scratch files,
   as a final confirmation: 29 passed, 0 failed.

No failure cost me any tries; there were no failures. Most of the effort went into
reading TASK.md closely before writing, and then into about 60 hand-made probes
(command-line combinations, malformed ledgers, the `edge.ledger` file under every
command and format) whose output I compared with the specification by eye. Those
probes did not turn up anything to fix. They are not a substitute for expected
output, so a misreading of mine would have survived them.

I also generated a 200,000-transaction ledger (22 MB, 400,000 postings): each
command takes 0.8 to 1.3 seconds; `register` peaks at about 90 MB of memory because
it has to keep the matching postings to sort them by date. The file is read as a
stream; `balance` and `monthly` keep only their totals.

## Design choices worth knowing

- Everything is bytes (file contents and command-line arguments), so non-ASCII
  input is reproduced as it is, and only ASCII digits, space and tab are special.
  Python's `str.isdigit`, `str.split` and `\d` on text would all have accepted more
  than TASK.md allows.
- Nothing is written to standard output until the whole file has been read and
  checked, so an error anywhere in the file (also in a transaction outside the
  `--from`/`--to` range) leaves standard output empty.

## What was unclear in TASK.md, and what I guessed

Things I had to guess (none of them is settled by a visible test):

1. **A `\r` at the very end of a file with no final `\n`.** "A `\r` before the `\n`
   is dropped" - I took that literally, so a last line `  income\r` without a
   newline keeps its `\r` and is an `invalid account name`. An implementation that
   strips a trailing `\r` from every line would accept it.
2. **Year 0000.** Nothing restricts the year, so I accept `0000-..` and treat year 0
   as a leap year (the plain Gregorian rule). An implementation built on a date
   library (Python's `datetime` starts at year 1) would reject it.
3. **An unknown option before the command**, e.g. `tally --colour balance FILE`.
   Read literally, every `--x` argument takes the next argument as its value, known
   or not, so `balance` is swallowed, the command becomes `FILE`, and the result is
   the usage error rather than `unknown option: --colour`. I followed the literal
   reading. Likewise `tally --from` alone gives the usage error (command missing),
   and `tally balance --from --to FILE` gives `invalid date: --to`.
4. **A digit-led line with a bad date after a faulty transaction.** I treat any line
   whose first character is a digit as "the next transaction line", so the previous
   transaction is checked first and its error (too few postings, does not balance)
   wins over the `invalid date` of the new line. The text supports this ("checked
   then, before that next line is examined") but calls it a "transaction line",
   which one could read as requiring a valid date.
5. **Indented comments.** A line such as `  ; note` begins with a space, so by the
   rules it is a posting, and I report `invalid account name` (or `posting outside a
   transaction` if no transaction has started). Other ledger tools allow such
   comments; TASK.md does not say so, and I did not.
6. **`--depth` with leading zeros.** `000000001` (9 digits, value 1) is accepted;
   `0000000001` (10 digits) is rejected. "Digits only, at most 9 of them" reads that
   way, but it is a guess that leading zeros are fine.
7. **A file that cannot be read.** I report `cannot read file` for anything that
   fails to open or read (missing file, a directory, no permission, an empty FILE
   argument). Only the missing file is tested.
8. **Empty reports in csv and json.** TASK.md gives the empty case only for text.
   I print the header and `total,0.00` for `balance` csv, `{"accounts":[],"total":"0.00"}`
   for json, just the header for `register` csv and `[]` for `register` json.
9. **Bytes above ASCII in json and csv.** Written as they are, unescaped, on the
   strength of "other characters are written as they are".
10. **A byte-order mark** at the start of the file is `unexpected text` at line 1;
    nothing says to skip it.

Things that are specified but surprising, so worth a second look by whoever owns
the specification:

- The csv rule "begins or ends with a space" can never apply: descriptions have
  their spaces and tabs stripped when read. I implemented it anyway.
- Byte-string order puts `assets2` between `assets` and `assets:bank` (`2` sorts
  before `:`), so in the text balance report a child is not always directly under
  its parent, though the indentation suggests a tree.
- Columns "wider if needed" with "nothing between the columns but the padding" run
  together when an amount has 14 or more characters, e.g.
  `999999999999.99999999999900.00` in the register and `2024-03999999999999.99` in
  the monthly report. I followed the text.
- An amount left out can come to more than 12 digits before the point (the limit
  applies to amounts as written, not to totals); Python integers do not care.
- In `monthly`, a month with chosen transactions but no income or expenses postings
  is still listed, with three zero amounts.
