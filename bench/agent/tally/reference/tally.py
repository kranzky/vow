#!/usr/bin/env python3
"""The reference implementation of tally (see ../TASK.md). The expected results of
the test suite are what this program does."""
import sys

USAGE = "usage: tally check|balance|register|monthly FILE [options]"
OPTIONS = {"check": [], "balance": ["from", "to", "depth", "format"], "register": ["from", "to", "format"], "monthly": ["from", "to"]}
OTHERS = {"check": 1, "balance": 1, "register": 2, "monthly": 1}


def fail(code, msg):
    sys.stderr.write(msg + "\n")
    sys.exit(code)


def is_digits(s):
    return len(s) > 0 and all("0" <= c <= "9" for c in s)


def valid_date(s):
    if len(s) != 10 or s[4] != "-" or s[7] != "-":
        return False
    y, m, d = s[0:4], s[5:7], s[8:10]
    if not (is_digits(y) and is_digits(m) and is_digits(d)):
        return False
    y, m, d = int(y), int(m), int(d)
    if m < 1 or m > 12 or d < 1:
        return False
    days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    if m == 2 and (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)):
        days = 29
    return d <= days


def valid_account(s):
    parts = s.split(":")
    return all(len(p) > 0 and all(c in "abcdefghijklmnopqrstuvwxyz0123456789_-" for c in p) for p in parts)


def parse_amount(s):
    neg = s.startswith("-")
    body = s[1:] if neg else s
    whole, dot, frac = body.partition(".")
    if not is_digits(whole) or len(whole) > 12:
        return None
    if dot:
        if not is_digits(frac) or len(frac) > 2:
            return None
        frac = (frac + "0")[:2]
    else:
        frac = "00"
    cents = int(whole) * 100 + int(frac)
    return -cents if neg else cents


def money(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)


def read_ledger(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        fail(1, "%s: cannot read file" % path)
    text = data.decode("latin-1")
    # A '\r' is dropped only where a '\n' follows it.
    lines = [l[:-1] if l.endswith("\r") else l for l in text.split("\n")[:-1]]
    if not text.endswith("\n") and text != "":
        lines.append(text.split("\n")[-1])
    txns = []  # (date, description, line, [(account, cents)])
    cur = None

    def finish():
        if cur is None:
            return
        date, desc, line, posts = cur
        if len(posts) < 2:
            fail(1, "%s:%d: a transaction needs at least two postings" % (path, line))
        missing = [i for i, p in enumerate(posts) if p[1] is None]
        total = sum(p[1] for p in posts if p[1] is not None)
        if missing:
            posts[missing[0]] = (posts[missing[0]][0], -total)
        elif total != 0:
            fail(1, "%s:%d: transaction does not balance (off by %s)" % (path, line, money(total)))
        txns.append((date, desc, line, posts))

    for n, line in enumerate(lines, 1):
        if line.strip(" \t") == "":
            continue
        first = line[0]
        if first in "#;":
            continue
        if "0" <= first <= "9":
            finish()
            cur = None
            date = line[:10]
            if not valid_date(date) or (len(line) > 10 and line[10] not in " \t"):
                fail(1, "%s:%d: invalid date" % (path, n))
            cur = (date, line[10:].strip(" \t"), n, [])
        elif first in " \t":
            if cur is None:
                fail(1, "%s:%d: posting outside a transaction" % (path, n))
            words = [w for w in line.replace("\t", " ").split(" ") if w]
            if not valid_account(words[0]):
                fail(1, "%s:%d: invalid account name" % (path, n))
            amount = None
            if len(words) > 2:
                fail(1, "%s:%d: invalid amount" % (path, n))
            if len(words) == 2:
                amount = parse_amount(words[1])
                if amount is None:
                    fail(1, "%s:%d: invalid amount" % (path, n))
            elif any(p[1] is None for p in cur[3]):
                fail(1, "%s:%d: more than one posting without an amount" % (path, n))
            cur[3].append((words[0], amount))
        else:
            fail(1, "%s:%d: unexpected text" % (path, n))
    finish()
    return txns


def chosen(txns, opts):
    lo, hi = opts.get("from"), opts.get("to")
    kept = [t for t in txns if (lo is None or t[0] >= lo) and (hi is None or t[0] <= hi)]
    kept.sort(key=lambda t: t[0])  # stable: file order for equal dates
    return kept


def json_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\t", "\\t") + '"'


def csv_field(s):
    if "," in s or '"' in s:
        return '"' + s.replace('"', '""') + '"'
    return s


def cmd_check(txns):
    print("ok: %d transactions, %d postings" % (len(txns), sum(len(t[3]) for t in txns)))


def cmd_balance(txns, opts):
    totals = {}
    grand = 0
    for t in chosen(txns, opts):
        for account, cents in t[3]:
            grand += cents
            parts = account.split(":")
            for k in range(1, len(parts) + 1):
                name = ":".join(parts[:k])
                totals[name] = totals.get(name, 0) + cents
    names = sorted(totals, key=lambda s: s.encode("latin-1"))
    depth = opts.get("depth")
    if depth is not None:
        names = [a for a in names if a.count(":") + 1 <= depth]
    fmt = opts.get("format", "text")
    out = []
    if fmt == "text":
        for a in names:
            out.append("%14s  %s%s" % (money(totals[a]), "  " * a.count(":"), a))
        out.append("-" * 14)
        out.append("%14s" % money(grand))
    elif fmt == "csv":
        out.append("account,amount")
        for a in names:
            out.append("%s,%s" % (a, money(totals[a])))
        out.append("total,%s" % money(grand))
    else:
        items = ",".join('{"account":%s,"amount":%s}' % (json_str(a), json_str(money(totals[a]))) for a in names)
        out.append('{"accounts":[%s],"total":%s}' % (items, json_str(money(grand))))
    sys.stdout.write("\n".join(out) + "\n")


def cmd_register(txns, account, opts):
    fmt = opts.get("format", "text")
    rows = []
    running = 0
    for t in chosen(txns, opts):
        for a, cents in t[3]:
            if a == account or a.startswith(account + ":"):
                running += cents
                rows.append((t[0], t[1], a, money(cents), money(running)))
    out = []
    if fmt == "text":
        for d, desc, a, amt, tot in rows:
            out.append("%s  %-30s  %-24s%14s%14s" % (d, desc[:30], a, amt, tot))
    elif fmt == "csv":
        out.append("date,description,account,amount,total")
        for d, desc, a, amt, tot in rows:
            out.append("%s,%s,%s,%s,%s" % (d, csv_field(desc), a, amt, tot))
    else:
        items = ",".join('{"date":%s,"description":%s,"account":%s,"amount":%s,"total":%s}' % tuple(json_str(x) for x in r) for r in rows)
        out.append("[%s]" % items)
    if out:
        sys.stdout.write("\n".join(out) + "\n")


def cmd_monthly(txns, opts):
    months = {}
    order = []
    for t in chosen(txns, opts):
        m = t[0][:7]
        if m not in months:
            months[m] = [0, 0]
            order.append(m)
        for a, cents in t[3]:
            if a == "income" or a.startswith("income:"):
                months[m][0] -= cents
            if a == "expenses" or a.startswith("expenses:"):
                months[m][1] += cents
    out = ["%-7s%14s%14s%14s" % ("month", "income", "expenses", "net")]
    ti = te = 0
    for m in order:
        inc, exp = months[m]
        ti += inc
        te += exp
        out.append("%-7s%14s%14s%14s" % (m, money(inc), money(exp), money(inc - exp)))
    out.append("%-7s%14s%14s%14s" % ("total", money(ti), money(te), money(ti - te)))
    sys.stdout.write("\n".join(out) + "\n")


def main(argv):
    others = []
    options = []  # (name, value or None)
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            options.append((a[2:], argv[i + 1] if i + 1 < len(argv) else None))
            i += 2
        else:
            others.append(a)
            i += 1
    if not others or others[0] not in OPTIONS:
        fail(2, USAGE)
    command = others[0]
    opts = {}
    for name, value in options:
        if name not in OPTIONS[command]:
            fail(2, "unknown option: --%s" % name)
        if value is None:
            fail(2, "option --%s needs a value" % name)
        if name in ("from", "to"):
            if not valid_date(value):
                fail(2, "invalid date: %s" % value)
            opts[name] = value
        elif name == "depth":
            if not is_digits(value) or len(value) > 9 or int(value) < 1:
                fail(2, "invalid depth: %s" % value)
            opts[name] = int(value)
        else:
            if value not in ("text", "csv", "json"):
                fail(2, "invalid format: %s" % value)
            opts[name] = value
    if len(others) - 1 != OTHERS[command]:
        fail(2, USAGE)
    if command == "register" and not valid_account(others[2]):
        fail(2, "invalid account: %s" % others[2])
    txns = read_ledger(others[1])
    if command == "check":
        cmd_check(txns)
    elif command == "balance":
        cmd_balance(txns, opts)
    elif command == "register":
        cmd_register(txns, others[2], opts)
    else:
        cmd_monthly(txns, opts)


if __name__ == "__main__":
    main(sys.argv[1:])
