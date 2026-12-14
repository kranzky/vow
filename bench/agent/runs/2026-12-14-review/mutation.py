from pathlib import Path
d=Path(__file__).parent
s=(d/'modern.vow').read_text()
def trial(source, bug, contract):
    line='      let amt = if i == missing then -total else posts[i].amount'
    assert source.count(line)==1
    new=line.replace("i == missing","(missing >= 0) and (i == (len(posts) - 1))") if bug else line
    if contract:
        new+='\n      assert (i == missing) implies ((total + amt) == 0)'
    return source.replace(line,new)
for name,bug,contract in [('mutant',True,False),('guarded',False,True),('guarded-mutant',True,True)]:
    (d/(name+'.vow')).write_text(trial(s,bug,contract))
(d/'first.ledger').write_text('2026-01-01\n  a\n  b 1.00\n')
