from pathlib import Path
import subprocess,numpy as np,pandas as pd,os,csv
from concurrent.futures import ThreadPoolExecutor
s=Path('cache/confirm.cpp').read_text().replace('double alpha;', 'double dayCap,alpha;').replace('init(y);world.build(seed);','dayCap=atof(argv[6]);init(y);world.build(seed);')
s=s.replace('if(!asked[i]){','if(!asked[i]&&(warm||a[i].daily<dayCap-EPS)){')
s=s.replace('if(u<step)continue;', 'if(!warm)u=min(u,dayCap-h.daily);if(u<step)continue;')
s=s.replace('h.daily+=u;', 'h.daily+=u;assert(warm||h.daily<=dayCap+EPS);')
assert 'dayCap=atof' in s and 'a[i].daily<dayCap' in s
Path('cache/caps.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/caps.cpp','-o','cache/caps'],check=True)
B=Path('reentry/results')
runs=pd.read_csv(B/'confirm.csv')
def job(t):
    y,z,m,cap=t
    name=40+m+10*int(cap)
    data=subprocess.check_output(['cache/caps',str(y),str(z),str(name),str(m),'.1',str(cap)])
    q=np.zeros(256)
    for l in data.decode().splitlines():
        if l.startswith('E '):
            _,t,i,u,b=l.split()
            q[int(i)]+=max(float(u),0)
    return ','.join(data.decode().splitlines()[-1].split()[1:])+','+','.join(map(str,[m,.1,cap,int((q>0).sum()),q.max(),np.sort(q)[-26:].sum()/q.sum()]))
with open(B/'caps.csv','w') as f,ThreadPoolExecutor(4) as p:
    print(open(B/'confirm.csv').readline().strip()+',cap,active,max_kwh,top26share',file=f)
    for out in p.map(job,[(r.year,r.seed,r.variant,c) for r in runs.itertuples() if r.variant in (1,2,4) for c in [1,2]]):print(out,file=f,flush=True)
