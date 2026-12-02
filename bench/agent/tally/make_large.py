#!/usr/bin/env python3
"""Writes a large valid ledger to standard output, for timing: make_large.py [N]
(200,000 transactions unless N is given). The same N gives the same file."""
import random, sys

n = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
random.seed(20261203)
expenses = ["expenses:food:groceries", "expenses:food:coffee", "expenses:food:restaurants", "expenses:housing:rent",
            "expenses:housing:utilities:electricity", "expenses:housing:utilities:gas", "expenses:transport:fuel",
            "expenses:transport:bus", "expenses:health", "expenses:misc"]
assets = ["assets:bank:checking", "assets:bank:savings", "assets:cash", "liabilities:card"]
shops = ["Market", "Corner shop", "Cafe", "Landlord", "Power company", "Garage", "Bus pass", "Pharmacy", "Bookshop, \"second hand\""]
out = []
day = 0
for i in range(n):
    day += random.randint(0, 1) if i % 3 else 0
    y, rest = 2000 + day // 336, day % 336
    date = "%04d-%02d-%02d" % (y, rest // 28 + 1, rest % 28 + 1)
    if i % 40 == 0:
        out.append("%s Salary\n  %s  %d.00\n  income:salary\n" % (date, assets[0], random.randint(2500, 4000)))
    else:
        cents = random.randint(100, 20000)
        out.append("%s %s number %d\n  %s  %d.%02d\n  %s\n" % (date, random.choice(shops), i, random.choice(expenses), cents // 100, cents % 100, random.choice(assets)))
    if i % 5 == 0:
        out.append("\n")
sys.stdout.write("".join(out))
