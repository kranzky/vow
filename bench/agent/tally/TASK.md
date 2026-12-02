# tally: a plain-text ledger

Build `tally`, a command-line program that reads a ledger file of double-entry
transactions and reports on it. The program is judged by a test suite that runs it as
a command and compares its standard output, standard error and exit status with what
this document specifies, byte for byte. Everything below is part of the specification.

## Running it

```
tally check    FILE
tally balance  FILE [--from DATE] [--to DATE] [--depth N] [--format text|csv|json]
tally register FILE ACCOUNT [--from DATE] [--to DATE] [--format text|csv|json]
tally monthly  FILE [--from DATE] [--to DATE]
```

Options may come before or after the other arguments, each as `--name value`. `FILE`
is the path of the ledger file.

Exit status: 0 on success; 1 if the ledger file cannot be read or is not valid; 2 if
the command line is wrong.

## The ledger file

The file is text, read line by line. A line ends with `\n`; a `\r` just before the
`\n` is dropped. The last line need not end with `\n` (and a `\r` at its end is then
part of it). Lines are numbered from 1.

- A line that is empty or holds only spaces and tabs is blank.
- A line whose first character is `#` or `;` is a comment and is ignored.
- A line whose first character is a digit starts a transaction: a date, then a
  description, which is the rest of the line with the spaces and tabs at both its
  ends removed. The description may be empty. Between the date and a description
  there is at least one space or tab.
- A line whose first character is a space or a tab (and that is not blank) is a
  posting of the transaction started most recently (also when what follows the
  spaces is a `#` or a `;`: only a line that begins with one is a comment): an account name, then
  optionally one or more spaces or tabs and an amount. Spaces and tabs at either end
  of the line are ignored.
- Any other line is an error.

```
# My accounts
2026-01-05 Groceries at the market
  expenses:food        42.50
  assets:bank         -42.50

2026-01-07 Salary
  assets:bank        3000.00
  income:salary
```

**Dates** are `YYYY-MM-DD`: exactly four, two and two digits, a month from 01 to 12
and a day that the month has in that year (the Gregorian calendar; February has 29
days in leap years). Any four digits are a year: 0000 is one, and a leap year.

**Account names** are one or more parts joined by `:`. Each part is one or more of the
characters `a`-`z`, `0`-`9`, `_` and `-`.

**Amounts** are an optional `-`, one or more digits, and optionally a `.` followed by
one or two digits: `42`, `42.5`, `42.50`, `-0.07`. An amount is a whole number of
cents: `42.5` is 4250 cents. There are at most 12 digits before the point (more is
not an amount), and every total in the tests fits in a signed 64-bit number of cents.

**Transactions.** A transaction has at least two postings. At most one posting may
leave its amount out; its amount is then whatever makes the transaction's amounts sum
to zero. A transaction in which every posting has an amount must sum to zero.
Transactions may appear in the file in any order.

### Errors in the file

The file is read line by line, and the first error met stops the program: it is
reported on standard error as

```
FILE:LINE: MESSAGE
```

where `FILE` is the path as it was given on the command line, and the program exits
with status 1, printing nothing on standard output.

Each line is examined when it is read. These are the errors of a line, reported at
that line:

| Message | When |
|---|---|
| `invalid date` | a line starting with a digit does not begin with a valid date followed by a space, a tab or the end of the line |
| `posting outside a transaction` | a posting line comes before any transaction line |
| `invalid account name` | the first word of a posting is not an account name |
| `invalid amount` | a posting has a second word that is not an amount, or has more than two words |
| `more than one posting without an amount` | a posting without an amount in a transaction that already has one |
| `unexpected text` | a line that is not blank, a comment, a transaction line or a posting |

The words of a posting are separated by one or more spaces or tabs. Of a posting's
errors, the first in the table's order is the one reported.

A transaction is complete when the next transaction line or the end of the file is
reached. It is checked then, before that next line is examined, and these are its
errors, reported at the line of its date:

| Message | When |
|---|---|
| `a transaction needs at least two postings` | it has fewer than two |
| `transaction does not balance (off by AMOUNT)` | every posting has an amount and the sum is not zero; `AMOUNT` is the sum, written as amounts are written in reports |

If the file cannot be opened or read (there is none, or it is a directory), the
message on standard error is `FILE: cannot read file`, and the status is 1.

## Amounts in reports

An amount is written as an optional `-`, the whole part without leading zeros (`0` if
it is zero), a `.`, and exactly two digits of cents: `42.50`, `-0.07`, `0.00`,
`3000.00`. Zero is never written with a `-`.

## Choosing transactions: --from and --to

`--from DATE` keeps the transactions dated on or after DATE; `--to DATE` those dated
on or before it. Both may be given. A report is made from the transactions kept, in
order of date, and for equal dates in the order they have in the file.

## tally check

Prints one line and exits with status 0:

```
ok: 2 transactions, 4 postings
```

(The numbers are those of the whole file, and the words are `transactions` and
`postings` whatever the numbers; `check` takes no options.)

## tally balance

The total of each account over the transactions chosen. An account's total includes
its sub-accounts: a posting to `expenses:food:fruit` counts towards
`expenses:food:fruit`, `expenses:food` and `expenses`. Every account that a chosen
posting names, and every parent of one, is listed, in ascending order of name (compare
the names as byte strings), including accounts whose total is zero.

`--depth N` (N is a whole number, 1 or more) lists only the accounts with at most N
parts. Totals are unchanged by it.

After the accounts comes the grand total: the sum of all chosen postings (which is
zero for a valid ledger).

**text** (the default). Each line is the amount, right-aligned in a column 14
characters wide (wider if the amount is longer), two spaces, then the account name
indented by two spaces for each part after its first. A line of 14 `-` characters
comes before the total line, which has the total in the same column and nothing
after it.

```
       2957.50  assets
       2957.50    assets:bank
         42.50  expenses
         42.50    expenses:food
      -3000.00  income
      -3000.00    income:salary
--------------
          0.00
```

If no postings are chosen, only the last two lines are printed.

**csv.** A header line `account,amount`, then a line for each account, then a line
`total,AMOUNT`.

```
account,amount
assets,2957.50
assets:bank,2957.50
```

If no postings are chosen, the header and the total line are printed.

**json.** One line: an object with the members `accounts` (an array of objects with
the members `account`, a string, and `amount`, a string as amounts are written in
reports) and `total` (a string). No spaces or line breaks inside it, then `\n`.

```
{"accounts":[{"account":"assets","amount":"2957.50"},{"account":"assets:bank","amount":"2957.50"}],"total":"0.00"}
```

If no postings are chosen, `accounts` is the empty array `[]`.

## tally register

The postings, of the transactions chosen, to `ACCOUNT` or to any of its sub-accounts
(`assets` matches `assets` and `assets:bank`, but not `assets2`), in the order of the
transactions and, within a transaction, of the file. With each posting comes the
running total of the amounts so far. `ACCOUNT` must be an account name; it need not
occur in the file.

**text.** For each posting: the date, two spaces, the description cut to its first 30
bytes and padded with spaces to 30, two spaces, the account name padded with
spaces to 24 bytes (longer names are written in full), then the amount and the
running total, each right-aligned in a column 14 characters wide (wider if needed),
with nothing between the columns but the padding. (Descriptions in the tests are
ASCII.)

```
2026-01-05  Groceries at the market         assets:bank                     -42.50        -42.50
2026-01-07  Salary                          assets:bank                    3000.00       2957.50
```

If there are no such postings, nothing is printed.

**csv.** A header line `date,description,account,amount,total`, then a line for each
posting (the header alone if there are none). A description is written as it is unless
it contains a comma or a double quote; then it is enclosed in double quotes, with each
double quote inside it written twice.

**json.** One line: an array of objects with the members `date`, `description`,
`account`, `amount` and `total`, all strings, in that order; then `\n` (`[]` if there
are no such postings). In a string,
`"` is written `\"` and `\` is written `\\`; a tab is written `\t`; other characters
are written as they are (descriptions hold no other control characters in the tests).

## tally monthly

For each month in which a chosen transaction falls, in order: the month as `YYYY-MM`,
the income, the expenses and the net result of that month. Income is the sum of the
postings to `income` and its sub-accounts with its sign reversed (income postings are
normally negative); expenses is the sum of the postings to `expenses` and its
sub-accounts; net is income minus expenses. Each amount is right-aligned in a column
14 characters wide (wider if needed) after the month. A header line comes first, and a
total line last, with `total` padded to the width of a month.

```
month          income      expenses           net
2026-01       3000.00         42.50       2957.50
total         3000.00         42.50       2957.50
```

The header is the word `month` padded to 7 characters, then `income`, `expenses` and
`net`, each right-aligned in 14. If no transactions are chosen, the header and the
total line (with three zero amounts) are printed.

## Errors on the command line

For a wrong command line the program prints one line on standard error and exits with
status 2, without reading the ledger file. The messages:

| Message | When |
|---|---|
| `usage: tally check|balance|register|monthly FILE [options]` | no command, an unknown command, no FILE, or (for `register`) no ACCOUNT, or too many arguments that are not options |
| `unknown option: --NAME` | an option the command does not take (written as it was given) |
| `option --NAME needs a value` | the option is the last argument |
| `invalid date: VALUE` | the value of `--from` or `--to` is not a valid date |
| `invalid depth: VALUE` | the value of `--depth` is not a whole number of 1 or more (digits only, at most 9 of them) |
| `invalid format: VALUE` | the value of `--format` is not `text`, `csv` or `json` |
| `invalid account: VALUE` | the ACCOUNT of `register` is not an account name |

An argument is an option if it begins with `--`; its name is what follows the `--`,
and the argument after it is its value, whatever that argument is. The arguments that
are neither options nor their values are the others: the command first, then `FILE`,
then (for `register`) `ACCOUNT`. So in `tally --colour balance FILE` the word `balance`
is the value of `--colour`, `FILE` is where the command should be, and the result is
the usage error.

If several things are wrong, report the first that applies in this order: the usage
error if the command is missing or unknown; then the options, from left to right (for
each: an unknown option, else a missing value, else an invalid value); then the usage
error for the wrong number of other arguments; then the invalid account. An option
given twice takes its last value (each value is still checked). The options of each
command are those shown for it under "Running it"; `check` has none.

## Size

The program must handle a ledger of 200,000 transactions in a few seconds and without
storing more than the file's contents and the totals call for.
