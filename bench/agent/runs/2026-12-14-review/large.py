from pathlib import Path
from subprocess import run
from statistics import median
from time import perf_counter
import sys
d=Path(__file__).resolve().parent
t=Path('bench/agent/tally')
other=t.parent/'runs/2026-12-02-dry-run/python/tally.py'
with (d/'large.ledger').open('wb') as f:
    run([sys.executable,t/'make_large.py'],stdout=f,check=True)
commands=[('original',[d/'tally']),('rewrite',[d/'modern']),('python',[sys.executable,other])]
for cmd,options in [('check',[]),('balance',[]),('register',['expenses:food','--format','csv']),('monthly',[])]:
    args=[cmd,d/'large.ledger']+options
    expected=run([sys.executable,t/'reference/tally.py']+args,capture_output=True,check=True)
    times={k:[] for k,_ in commands}
    for i in range(3):
        for k,prog in commands[i:]+commands[:i]:
            start=perf_counter()
            result=run(prog+args,capture_output=True,check=True)
            times[k].append(perf_counter()-start)
            assert (result.stdout,result.stderr)==(expected.stdout, expected.stderr),(k,cmd)
    print(cmd,'all match reference, seconds',[(k,round(median(v),3)) for k,v in times.items()],flush=True)
