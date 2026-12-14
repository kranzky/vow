import subprocess, tiktoken
from pathlib import Path
e=tiktoken.get_encoding("o200k_base")
def count(s): return len(e.encode_ordinary(s))
def table():
    b=Path('bench')
    cols='py js go rs c vow'.split()
    totals=[0]*len(cols)
    print('case',*cols,sep='\t')
    for name in sorted(p.parent.name for p in b.glob('*/*.vow')):
        toks=[count((b/name/(name+'.'+lang)).read_text()) for lang in cols]
        totals=[x+y for x,y in zip(totals,toks)]
        print(name,*toks,sep='\t')
    print('TOTAL',*totals,sep='\t')
    print('Vow ratio',[round(totals[-1]/t,3) for t in totals])
table()
for p in [*sorted(Path('bench/agent/runs/2026-12-02-dry-run').glob('*/tally.*')),Path('bench/agent/tally/TASK.md'),Path(__file__).parent/'modern.vow']:
    if p.exists():
        s=p.read_text()
        print(p.name,len(s.splitlines()),count(s),'tokens',count(''.join(t for t in s.splitlines(True) if t.strip() and not t.lstrip().startswith(('//','#')))),'excluding blank & line comments')
for rev in ['3475604','f4fc57a']:
    docs=['docs/VOW_FOR_LLMS.md','docs/SPEC.md','docs/STDLIB.md']
    toks=[count(subprocess.check_output(['git','show',rev+':'+x],text=True)) for x in docs]
    print(rev, list(zip(docs,toks)),sum(toks))
