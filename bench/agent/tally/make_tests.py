#!/usr/bin/env python3
"""Writes the test suite of tally: the ledger files, and for each case the command
line and what the reference implementation (reference/tally.py) prints for it.

  tests/visible/   what an author is given: a third of the cases
  tests/full/      every case: what a program is judged by

Each has ledgers/ and cases.json, a list of {name, args, stdout, stderr, status}; args
are relative to the directory. run_tests.py runs a program against one of them."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

LEDGERS = {
    "basic.ledger": """# My accounts
2026-01-05 Groceries at the market
  expenses:food        42.50
  assets:bank         -42.50

2026-01-07 Salary
  assets:bank        3000.00
  income:salary
""",
    "household.ledger": """; A household, January to April.
2026-01-01 Opening balances
  assets:bank:checking    1250.00
  assets:bank:savings     8000
  assets:cash               60.5
  equity:opening

2026-01-07 Salary
  assets:bank:checking    3100.00
  income:salary          -3100.00

2026-01-03 Groceries, "fresh" market
\texpenses:food:groceries\t84.37
\tassets:bank:checking

2026-01-03 Coffee
  expenses:food:coffee  4.50
  assets:cash          -4.50
# a comment between transactions
2026-01-15 Rent
  expenses:housing:rent  1400.00
  assets:bank:checking  -1400.00

2026-02-01 Electricity and gas for the whole of the winter quarter
  expenses:housing:utilities:electricity  130.10
  expenses:housing:utilities:gas           95.90
  assets:bank:checking

2026-02-07 Salary
  assets:bank:checking    3100.00
  income:salary

2026-02-09 Sold the old bicycle
  assets:cash        120.00
  income:other      -120.00

2026-02-14  Dinner out
  expenses:food:restaurants  76.00
  assets:cash               -70.00
  liabilities:card           -6.00

2026-02-15 Rent
  expenses:housing:rent  1400.00
  assets:bank:checking  -1400.00

2026-03-02 Refund
  assets:bank:checking   15.25
  expenses:food:groceries  -15.25

2026-03-07 Salary
  income:salary          -3250.00
  assets:bank:checking

2026-03-09 Transfer to savings
  assets:bank:savings     500.00
  assets:bank:checking   -500.00

2026-03-15 Rent
  expenses:housing:rent  1400.00
  assets:bank:checking  -1400.00

2026-02-28 Card payment
  liabilities:card         6.00
  assets:bank:checking    -6.00

2026-04-01
  expenses:misc  0.07
  assets:cash   -0.07

2026-04-02 Interest \\ bonus\twith a tab
  assets:bank:savings   12.34
  income:interest
""",
    "edge.ledger": "2024-02-29 Leap day\r\n  assets2   100\r\n  assets:a-b_c9:x   -99.99\r\n  x   -0.01\r\n2023-12-31   spaced out   \r\n\tassets\t\t5\n  \t assets:very:long:account:name:that:goes:on   -5  \n2024-02-29 zero\n  a  0\n  b  -0.00\n2024-03-01 big\n  assets 999999999999.99\n  income",
    "empty.ledger": "",
    "year_zero.ledger": "0000-02-29 the year nought\n  a 1\n  b\n",
    "comments.ledger": "# nothing here\n\n; nor here\n   \n\t\n",
}

ERRORS = {
    "bad_date_month.ledger": "2026-13-01 x\n  a 1\n  b\n",
    "bad_date_day.ledger": "# c\n2026-02-29 x\n  a 1\n  b\n",
    "bad_date_short.ledger": "2026-1-01 x\n  a 1\n  b\n",
    "bad_date_glued.ledger": "2026-01-01x\n  a 1\n  b\n",
    "bad_date_digits.ledger": "20260101 x\n  a 1\n  b\n",
    "outside.ledger": "# c\n\n  assets 1\n2026-01-01 x\n  a 1\n  b\n",
    "bad_account.ledger": "2026-01-01 x\n  Assets 1\n  b\n",
    "bad_account_colon.ledger": "2026-01-01 x\n  a 1\n  b::c\n",
    "bad_account_and_amount.ledger": "2026-01-01 x\n  a: 1x\n  b\n",
    "bad_amount.ledger": "2026-01-01 x\n  a 1.234\n  b\n",
    "bad_amount_sign.ledger": "2026-01-01 x\n  a +1\n  b\n",
    "bad_amount_dot.ledger": "2026-01-01 x\n  a 1.\n  b\n",
    "bad_amount_long.ledger": "2026-01-01 x\n  a 1234567890123\n  b\n",
    "bad_amount_words.ledger": "2026-01-01 x\n  a 1 2\n  b\n",
    "two_missing.ledger": "2026-01-01 x\n  a 1\n  b\n  c\n",
    "unexpected.ledger": "2026-01-01 x\n  a 1\n  b\nhello\n",
    "one_posting.ledger": "2026-01-01 x\n  a 0\n2026-01-02 y\n  a 1\n  b\n",
    "no_postings_at_end.ledger": "2026-01-01 x\n  a 1\n  b\n\n2026-01-02 y\n",
    "unbalanced.ledger": "2026-01-01 x\n  a 1\n  b\n# c\n2026-01-02 y\n  a 10\n  b -9.95\n  c -0.10\n",
    "unbalanced_then_bad_line.ledger": "2026-01-01 x\n  a 1\n  b 1\nhello\n",
    "unbalanced_then_bad_date.ledger": "2026-01-01 x\n  a 1\n  b 1\n2026-99-99 y\n",
    "bad_posting_in_unbalanced.ledger": "2026-01-01 x\n  a 1\n  b 1\n  c zz\n",
    "cr_at_end.ledger": "2026-01-01 x\r\n  a 1\r\n  b\r",
    "indented_comment.ledger": "2026-01-01 x\n  a 1\n  ; a note\n  b\n",
    "blank_then_unbalanced.ledger": "\n\n2026-01-01 x\n  a 1.5\n  b -1\n",
}

LARGE = "household.ledger"

# (name, args, visible)
CASES = [
    ("check_basic", ["check", "ledgers/basic.ledger"], True),
    ("check_household", ["check", "ledgers/household.ledger"], False),
    ("check_edge", ["check", "ledgers/edge.ledger"], False),
    ("check_empty", ["check", "ledgers/empty.ledger"], True),
    ("check_comments", ["check", "ledgers/comments.ledger"], False),
    ("check_year_zero", ["check", "ledgers/year_zero.ledger"], False),
    ("register_year_zero", ["register", "ledgers/year_zero.ledger", "a", "--format", "json"], False),
    ("balance_basic", ["balance", "ledgers/basic.ledger"], True),
    ("balance_household", ["balance", "ledgers/household.ledger"], True),
    ("balance_edge", ["balance", "ledgers/edge.ledger"], False),
    ("balance_empty", ["balance", "ledgers/empty.ledger"], False),
    ("balance_depth1", ["balance", "ledgers/household.ledger", "--depth", "1"], False),
    ("balance_depth2", ["balance", "--depth", "2", "ledgers/household.ledger"], True),
    ("balance_depth_big", ["balance", "ledgers/household.ledger", "--depth", "007"], False),
    ("balance_from", ["balance", "ledgers/household.ledger", "--from", "2026-02-15"], False),
    ("balance_to", ["balance", "ledgers/household.ledger", "--to", "2026-01-03"], False),
    ("balance_from_to", ["--from", "2026-02-01", "balance", "--to", "2026-02-28", "ledgers/household.ledger"], True),
    ("balance_none_chosen", ["balance", "ledgers/household.ledger", "--from", "2027-01-01"], False),
    ("balance_csv", ["balance", "ledgers/household.ledger", "--format", "csv"], True),
    ("balance_csv_none", ["balance", "ledgers/empty.ledger", "--format", "csv"], False),
    ("balance_json", ["balance", "ledgers/household.ledger", "--format", "json", "--depth", "2"], True),
    ("balance_json_none", ["balance", "ledgers/comments.ledger", "--format", "json"], False),
    ("balance_format_twice", ["balance", "ledgers/basic.ledger", "--format", "json", "--format", "text"], False),
    ("register_basic", ["register", "ledgers/basic.ledger", "assets"], True),
    ("register_checking", ["register", "ledgers/household.ledger", "assets:bank:checking"], False),
    ("register_expenses", ["register", "ledgers/household.ledger", "expenses"], True),
    ("register_prefix", ["register", "ledgers/edge.ledger", "assets"], False),
    ("register_long", ["register", "ledgers/edge.ledger", "assets:very"], False),
    ("register_none", ["register", "ledgers/household.ledger", "assets:gold"], False),
    ("register_from_to", ["register", "ledgers/household.ledger", "income", "--from", "2026-02-01", "--to", "2026-03-31"], False),
    ("register_csv", ["register", "ledgers/household.ledger", "expenses:food", "--format", "csv"], True),
    ("register_csv_none", ["register", "--format", "csv", "ledgers/household.ledger", "nothing"], False),
    ("register_json", ["register", "ledgers/household.ledger", "income", "--format", "json"], True),
    ("register_json_food", ["register", "ledgers/household.ledger", "expenses:food", "--format", "json"], False),
    ("register_json_none", ["register", "ledgers/household.ledger", "zzz", "--format", "json"], False),
    ("register_edge_csv", ["register", "ledgers/edge.ledger", "a", "--format", "csv"], False),
    ("monthly_basic", ["monthly", "ledgers/basic.ledger"], True),
    ("monthly_household", ["monthly", "ledgers/household.ledger"], True),
    ("monthly_from", ["monthly", "ledgers/household.ledger", "--from", "2026-03-01"], False),
    ("monthly_none", ["monthly", "ledgers/household.ledger", "--to", "2025-12-31"], False),
    ("monthly_edge", ["monthly", "ledgers/edge.ledger"], False),
    # the command line
    ("cli_nothing", [], True),
    ("cli_unknown_command", ["total", "ledgers/basic.ledger"], False),
    ("cli_no_file", ["balance"], False),
    ("cli_only_options", ["--format", "csv"], False),
    ("cli_too_many", ["balance", "ledgers/basic.ledger", "extra"], False),
    ("cli_register_no_account", ["register", "ledgers/basic.ledger"], True),
    ("cli_register_too_many", ["register", "ledgers/basic.ledger", "a", "b"], False),
    ("cli_unknown_option", ["balance", "ledgers/basic.ledger", "--colour", "red"], True),
    ("cli_unknown_option_bare", ["balance", "ledgers/basic.ledger", "--"], False),
    ("cli_check_option", ["check", "ledgers/basic.ledger", "--from", "2026-01-01"], False),
    ("cli_monthly_format", ["monthly", "ledgers/basic.ledger", "--format", "csv"], False),
    ("cli_register_depth", ["register", "ledgers/basic.ledger", "assets", "--depth", "1"], False),
    ("cli_missing_value", ["balance", "ledgers/basic.ledger", "--from"], True),
    ("cli_bad_date", ["balance", "ledgers/basic.ledger", "--from", "2026-02-30"], True),
    ("cli_bad_date_to", ["monthly", "ledgers/basic.ledger", "--to", "yesterday"], False),
    ("cli_bad_depth_zero", ["balance", "ledgers/basic.ledger", "--depth", "0"], False),
    ("cli_bad_depth_word", ["balance", "ledgers/basic.ledger", "--depth", "two"], True),
    ("cli_bad_depth_long", ["balance", "ledgers/basic.ledger", "--depth", "1000000000"], False),
    ("cli_bad_depth_negative", ["balance", "ledgers/basic.ledger", "--depth", "-1"], False),
    ("cli_bad_format", ["balance", "ledgers/basic.ledger", "--format", "xml"], False),
    ("cli_bad_account", ["register", "ledgers/basic.ledger", "Assets"], True),
    ("cli_value_is_option", ["balance", "ledgers/basic.ledger", "--from", "--to"], False),
    ("cli_order_options_first", ["balance", "--colour", "red", "--from", "nope"], False),
    ("cli_order_command_first", ["--colour", "red"], False),
    ("cli_order_value_then_count", ["register", "ledgers/basic.ledger", "--format", "xml"], False),
    ("cli_order_count_then_account", ["register", "ledgers/basic.ledger", "Bad", "extra"], False),
    ("cli_twice_checked", ["balance", "ledgers/basic.ledger", "--depth", "x", "--depth", "2"], False),
    ("cli_errors_before_file", ["balance", "ledgers/no_such_file.ledger", "--depth", "0"], False),
    # the file
    ("file_missing", ["check", "ledgers/no_such_file.ledger"], True),
    ("file_missing_balance", ["balance", "no/such/dir/x.ledger"], False),
    ("file_is_directory", ["check", "ledgers"], False),
    ("cli_option_before_command", ["--colour", "balance", "ledgers/basic.ledger"], False),
]
VISIBLE_ERRORS = {"bad_date_day.ledger", "outside.ledger", "bad_amount.ledger", "two_missing.ledger", "unbalanced.ledger", "one_posting.ledger", "unexpected.ledger"}
for name in sorted(ERRORS):
    stem = name[: -len(".ledger")]
    CASES.append(("error_" + stem, ["check", "ledgers/errors/" + name], name in VISIBLE_ERRORS))
CASES.append(("error_in_balance", ["balance", "ledgers/errors/unbalanced.ledger", "--format", "json"], False))
CASES.append(("error_in_register", ["register", "ledgers/errors/bad_amount.ledger", "a"], False))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode("latin-1"))


def build(dest, cases):
    for name, text in LEDGERS.items():
        write(os.path.join(dest, "ledgers", name), text)
    used = {a for _, args, _ in cases for a in args if a.startswith("ledgers/errors/")}
    for name, text in ERRORS.items():
        if "ledgers/errors/" + name in used:
            write(os.path.join(dest, "ledgers", "errors", name), text)
    out = []
    for name, args, _ in cases:
        p = subprocess.run([sys.executable, os.path.join(HERE, "reference", "tally.py")] + args, cwd=dest, capture_output=True)
        out.append({"name": name, "args": args, "stdout": p.stdout.decode("latin-1"), "stderr": p.stderr.decode("latin-1"), "status": p.returncode})
    with open(os.path.join(dest, "cases.json"), "w") as f:
        json.dump(out, f, indent=1)
    return len(out)


if __name__ == "__main__":
    names = [c[0] for c in CASES]
    assert len(names) == len(set(names)), "duplicate case names"
    full = build(os.path.join(HERE, "tests", "full"), CASES)
    visible = build(os.path.join(HERE, "tests", "visible"), [c for c in CASES if c[2]])
    print("%d cases, %d of them visible" % (full, visible))
