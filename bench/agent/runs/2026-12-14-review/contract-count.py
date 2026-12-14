# Count declarations, separating explicit postconditions from implicit checks.
from pathlib import Path
import re
for group, files in [('compiler',sorted(p for p in Path('compiler').glob('*.vow') if not p.name.startswith(('runtime_h.', 'std_')))),('std',sorted(Path('std').glob('*.vow'))),('tools',list(Path('tools').glob('**/*.vow')))]:
    total=[]
    for p in files:
        src='\n'.join(line.split('//')[0] for line in p.read_text().splitlines())
        sigs=re.findall(r'^(?:private )?fn (.*?)\bdo\b',src,re.M|re.S)
        assert len(sigs)==len(re.findall(r'^end fn ',src,re.M)),p
        row=[len(src.splitlines()),len(sigs)]+[sum(bool(re.search(x,sig)) for sig in sigs) for x in [r'\bensures\b',r'\brequires\b',r'->[^\n]*\bwhere\b',r'\buses\b']]
        print(p,*row)
        total=[sum(col) for col in zip(total,row)] if total else row
    print(group,'lines functions ensures requires return-where uses',*total)
