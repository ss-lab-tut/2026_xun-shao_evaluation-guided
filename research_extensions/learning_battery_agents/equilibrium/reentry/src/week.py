"""Protect individual throughput across days, with a non-overlapping seven-day allowance."""
from pathlib import Path
s=Path('reentry/src/caps.py').read_text()
s=s.replace("Path('cache/caps.cpp').write_text(s)", """s=s.replace('double dayCap,alpha;', 'double weekUse[N],dayCap,alpha;')
s=s.replace('double total=0;', 'if(d>=119&&(d-119)%7==0)fill(weekUse,weekUse+N,0.);double total=0;')
s=s.replace('a[i].daily<dayCap','weekUse[i]<dayCap').replace('dayCap-h.daily','dayCap-weekUse[i]').replace('assert(warm||h.daily<=dayCap+EPS);','if(!warm){weekUse[i]+=u;assert(weekUse[i]<=dayCap+EPS);}')
assert s.count('weekUse')==7,s.count('weekUse')
Path('cache/caps.cpp').write_text(s)""")
s=s.replace('cache/caps','cache/weeks').replace('caps.csv','weeks.csv').replace('for c in [1,2]','for c in [3]').replace('1,2,4','1,2,4')
exec(compile(s,'weeks','exec'),{})
