#!/usr/bin/env python3
"""tally: a plain-text ledger (see TASK.md).

Everything is handled as bytes, so that file contents and command-line arguments
are reproduced exactly and only ASCII digits, spaces and tabs are special."""
import os
import re
import sys

USAGE = b"usage: tally check|balance|register|monthly FILE [options]"

# The options of each command and the number of non-option arguments it takes
# (the command itself included).
COMMANDS = {
    b"check": ((), 2),
    b"balance": ((b"from", b"to", b"depth", b"format"), 2),
    b"register": ((b"from", b"to", b"format"), 3),
    b"monthly": ((b"from", b"to"), 2),
}

DATE_RE = re.compile(rb"([0-9]{4})-([0-9]{2})-([0-9]{2})")
ACCOUNT_RE = re.compile(rb"[a-z0-9_-]+(?::[a-z0-9_-]+)*")
AMOUNT_RE = re.compile(rb"(-?)([0-9]{1,12})(?:\.([0-9]{1,2}))?")
DEPTH_RE = re.compile(rb"[0-9]{1,9}")
WORDS_RE = re.compile(rb"[ \t]+")
BLANKS = b" \t"
DIGITS = frozenset(b"0123456789")
DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def valid_date(text):
    m = DATE_RE.fullmatch(text)
    if m is None:
        return False
    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if month < 1 or month > 12 or day < 1:
        return False
    days = DAYS[month - 1]
    if month == 2 and year % 4 == 0 and (year % 100 != 0 or year % 400 == 0):
        days = 29
    return day <= days


def parse_amount(text):
    """The amount in cents, or None if the text is not an amount."""
    m = AMOUNT_RE.fullmatch(text)
    if m is None:
        return None
    cents = int(m.group(2)) * 100
    frac = m.group(3)
    if frac:
        cents += int(frac) * 10 if len(frac) == 1 else int(frac)
    return -cents if m.group(1) else cents


def fmt(cents):
    if cents < 0:
        cents = -cents
        return b"-%d.%02d" % (cents // 100, cents % 100)
    return b"%d.%02d" % (cents // 100, cents % 100)


class LedgerError(Exception):
    def __init__(self, line, message):
        Exception.__init__(self, message)
        self.line = line
        self.message = message


def read_ledger(stream, emit):
    """Reads and checks the ledger. Calls emit(date, description, postings) for
    each transaction as it is completed, postings being a list of
    (account, cents) in the order of the file. Returns the numbers of
    transactions and postings. Raises LedgerError at the first error."""
    n_transactions = 0
    n_postings = 0
    dates = {}        # date text -> validity, so each distinct date is checked once
    accounts = set()  # account names already known to be valid

    in_transaction = False
    t_line = 0
    t_date = b""
    t_desc = b""
    t_postings = []
    t_missing = -1    # index of the posting without an amount, or -1

    def complete():
        if len(t_postings) < 2:
            raise LedgerError(t_line, b"a transaction needs at least two postings")
        total = 0
        for _, cents in t_postings:
            if cents is not None:
                total += cents
        if t_missing < 0:
            if total != 0:
                raise LedgerError(
                    t_line, b"transaction does not balance (off by %s)" % fmt(total))
        else:
            t_postings[t_missing] = (t_postings[t_missing][0], -total)
        emit(t_date, t_desc, t_postings)

    number = 0
    for line in stream:
        number += 1
        if line.endswith(b"\n"):
            line = line[:-2] if line.endswith(b"\r\n") else line[:-1]
        if not line:
            continue
        first = line[0]
        if first == 32 or first == 9:
            words = line.strip(BLANKS)
            if not words:
                continue
            if not in_transaction:
                raise LedgerError(number, b"posting outside a transaction")
            words = WORDS_RE.split(words)
            account = words[0]
            if account not in accounts:
                if ACCOUNT_RE.fullmatch(account) is None:
                    raise LedgerError(number, b"invalid account name")
                accounts.add(account)
            count = len(words)
            if count == 1:
                if t_missing >= 0:
                    raise LedgerError(
                        number, b"more than one posting without an amount")
                t_missing = len(t_postings)
                t_postings.append((account, None))
            else:
                cents = parse_amount(words[1])
                if cents is None or count > 2:
                    raise LedgerError(number, b"invalid amount")
                t_postings.append((account, cents))
            n_postings += 1
        elif first in DIGITS:
            # The transaction before this one is complete: check it first.
            if in_transaction:
                complete()
            date = line[:10]
            ok = dates.get(date)
            if ok is None:
                ok = dates[date] = valid_date(date)
            if not ok or (len(line) > 10 and line[10] != 32 and line[10] != 9):
                raise LedgerError(number, b"invalid date")
            in_transaction = True
            t_line = number
            t_date = date
            t_desc = line[10:].strip(BLANKS)
            t_postings = []
            t_missing = -1
            n_transactions += 1
        elif first == 35 or first == 59:    # '#' or ';'
            continue
        else:
            raise LedgerError(number, b"unexpected text")
    if in_transaction:
        complete()
    return n_transactions, n_postings


def csv_field(text):
    if (b"," in text or b'"' in text
            or text.startswith(b" ") or text.endswith(b" ")):
        return b'"' + text.replace(b'"', b'""') + b'"'
    return text


def json_string(text):
    return (b'"' + text.replace(b"\\", b"\\\\").replace(b'"', b'\\"')
            .replace(b"\t", b"\\t") + b'"')


def report_balance(totals, grand, depth, form):
    """totals: the sum of the postings made to each account itself."""
    full = {}
    for account, cents in totals.items():
        full[account] = full.get(account, 0) + cents
        end = account.rfind(b":")
        while end >= 0:
            account = account[:end]
            full[account] = full.get(account, 0) + cents
            end = account.rfind(b":")
    rows = []
    for account in sorted(full):
        parts = account.count(b":") + 1
        if depth is None or parts <= depth:
            rows.append((account, parts, fmt(full[account])))
    total = fmt(grand)
    out = []
    if form == b"csv":
        out.append(b"account,amount\n")
        for account, _, amount in rows:
            out.append(b"%s,%s\n" % (account, amount))
        out.append(b"total,%s\n" % total)
    elif form == b"json":
        out.append(b'{"accounts":[')
        out.append(b",".join(
            b'{"account":%s,"amount":"%s"}' % (json_string(account), amount)
            for account, _, amount in rows))
        out.append(b'],"total":"%s"}\n' % total)
    else:
        for account, parts, amount in rows:
            out.append(b"%s  %s%s\n" % (amount.rjust(14), b"  " * (parts - 1), account))
        out.append(b"-" * 14 + b"\n")
        out.append(total.rjust(14) + b"\n")
    return out


def report_register(rows, form):
    """rows: (date, description, account, cents), already in file order."""
    rows.sort(key=lambda row: row[0])   # stable: equal dates keep the file's order
    out = []
    running = 0
    if form == b"csv":
        out.append(b"date,description,account,amount,total\n")
        for date, desc, account, cents in rows:
            running += cents
            out.append(b"%s,%s,%s,%s,%s\n" % (
                date, csv_field(desc), account, fmt(cents), fmt(running)))
    elif form == b"json":
        items = []
        for date, desc, account, cents in rows:
            running += cents
            items.append(
                b'{"date":"%s","description":%s,"account":%s,"amount":"%s","total":"%s"}'
                % (date, json_string(desc), json_string(account), fmt(cents),
                   fmt(running)))
        out.append(b"[" + b",".join(items) + b"]\n")
    else:
        for date, desc, account, cents in rows:
            running += cents
            out.append(b"%s  %s  %s%s%s\n" % (
                date, desc[:30].ljust(30), account.ljust(24),
                fmt(cents).rjust(14), fmt(running).rjust(14)))
    return out


def report_monthly(months):
    """months: month -> [sum of income postings, sum of expenses postings]."""
    out = [b"month  " + b"income".rjust(14) + b"expenses".rjust(14)
           + b"net".rjust(14) + b"\n"]
    all_income = 0
    all_expenses = 0
    for month in sorted(months):
        income, expenses = months[month]
        income = -income
        all_income += income
        all_expenses += expenses
        out.append(b"%s%s%s%s\n" % (
            month.ljust(7), fmt(income).rjust(14), fmt(expenses).rjust(14),
            fmt(income - expenses).rjust(14)))
    out.append(b"%s%s%s%s\n" % (
        b"total".ljust(7), fmt(all_income).rjust(14), fmt(all_expenses).rjust(14),
        fmt(all_income - all_expenses).rjust(14)))
    return out


class CommandLineError(Exception):
    pass


def parse_command_line(args):
    """Returns (command, file, account or None, options). Raises
    CommandLineError with the message to print."""
    # Split the arguments into options (with their values) and the others.
    others = []
    options = []    # (name, value or None if there is no argument after it)
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith(b"--"):
            options.append((arg[2:], args[i + 1] if i + 1 < len(args) else None))
            i += 2
        else:
            others.append(arg)
            i += 1

    if not others or others[0] not in COMMANDS:
        raise CommandLineError(USAGE)
    command = others[0]
    allowed, n_others = COMMANDS[command]

    values = {}
    for name, value in options:
        if name not in allowed:
            raise CommandLineError(b"unknown option: --" + name)
        if value is None:
            raise CommandLineError(b"option --" + name + b" needs a value")
        if name == b"from" or name == b"to":
            if not valid_date(value):
                raise CommandLineError(b"invalid date: " + value)
            values[name] = value
        elif name == b"depth":
            if DEPTH_RE.fullmatch(value) is None or int(value) < 1:
                raise CommandLineError(b"invalid depth: " + value)
            values[name] = int(value)
        else:
            if value not in (b"text", b"csv", b"json"):
                raise CommandLineError(b"invalid format: " + value)
            values[name] = value

    if len(others) != n_others:
        raise CommandLineError(USAGE)
    account = None
    if command == b"register":
        account = others[2]
        if ACCOUNT_RE.fullmatch(account) is None:
            raise CommandLineError(b"invalid account: " + account)
    return command, others[1], account, values


def main(argv):
    stdout = sys.stdout.buffer
    stderr = sys.stderr.buffer
    try:
        command, path, account, options = parse_command_line(
            [os.fsencode(a) for a in argv])
    except CommandLineError as e:
        stderr.write(e.args[0] + b"\n")
        return 2

    date_from = options.get(b"from")
    date_to = options.get(b"to")
    form = options.get(b"format", b"text")

    def chosen(date):
        return ((date_from is None or date >= date_from)
                and (date_to is None or date <= date_to))

    if command == b"check":
        def emit(date, desc, postings):
            pass
    elif command == b"balance":
        totals = {}
        grand = [0]

        def emit(date, desc, postings):
            if chosen(date):
                for name, cents in postings:
                    totals[name] = totals.get(name, 0) + cents
                    grand[0] += cents
    elif command == b"register":
        rows = []
        prefix = account + b":"

        def emit(date, desc, postings):
            if chosen(date):
                for name, cents in postings:
                    if name == account or name.startswith(prefix):
                        rows.append((date, desc, name, cents))
    else:
        months = {}

        def emit(date, desc, postings):
            if chosen(date):
                month = months.get(date[:7])
                if month is None:
                    month = months[date[:7]] = [0, 0]
                for name, cents in postings:
                    if name == b"income" or name.startswith(b"income:"):
                        month[0] += cents
                    elif name == b"expenses" or name.startswith(b"expenses:"):
                        month[1] += cents

    try:
        with open(path, "rb", buffering=1 << 20) as stream:
            n_transactions, n_postings = read_ledger(stream, emit)
    except LedgerError as e:
        stderr.write(b"%s:%d: %s\n" % (path, e.line, e.message))
        return 1
    except (OSError, ValueError):
        stderr.write(path + b": cannot read file\n")
        return 1

    if command == b"check":
        out = [b"ok: %d transactions, %d postings\n" % (n_transactions, n_postings)]
    elif command == b"balance":
        out = report_balance(totals, grand[0], options.get(b"depth"), form)
    elif command == b"register":
        out = report_register(rows, form)
    else:
        out = report_monthly(months)
    stdout.write(b"".join(out))
    stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
