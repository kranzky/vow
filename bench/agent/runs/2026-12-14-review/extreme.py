from pathlib import Path
p=Path(__file__).parent/'boundary.ledger'
amount=10**14-1
n,last=divmod(2**63,amount)
print(n+1, 'transactions, residual cents', last)
with p.open('w') as f:
    for i in range(n+1):
        x=amount if i<n else last
        account='b' if i%2 else 'c'
        f.write(f"2026-01-01\n  a -{x//100}.{x%100:02}\n  {account}\n")
