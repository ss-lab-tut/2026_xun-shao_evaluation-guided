import numpy as np,os,subprocess,pandas as pd
from itertools import product
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from sys import argv
stage=int(argv[1])
seed=int(np.random.default_rng(261218).choice(900000,64,replace=False)[32]+100000)
def profile(year):
    if stage==0:return '0'*256
    d=pd.read_csv(f'results/audit{stage-1}.csv')
    out=[]
    for i,g in d[d.year==year].groupby('home'):
        old=int(g.advised.iloc[0]); u=g.u.to_numpy();new=int(np.argmax(u))
        out.append(str(new if u[new]-u[old]>1e-7 else old))
    return ''.join(out)
prof={y:profile(y) for y in (11,12)}
def evaluate(pair):
    y,i=pair
    p=prof[y];f=Path(f'cache/full{stage}_{y}_{i}.txt')
    if not f.exists():
        raw=subprocess.check_output(['cache/district',str(y),str(seed),str(i),str(i+4),p])
        assert len(raw.splitlines())==16
        f.write_bytes(raw)
    return ''.join(line+','+p[int(line.split(',')[2])]+'\n' for line in f.read_text().splitlines())
with ThreadPoolExecutor(int(os.environ.get('WORKERS',5))) as pool:
    with open(f'results/audit{stage}.csv','w') as w:
        print('year,seed,home,action,u,credit,sends,fail,pay,advised',file=w)
        for i,s in enumerate(pool.map(evaluate,product([11,12],range(0,256,4)))):
            w.write(s)
            if i%16==15:w.flush();print(stage,i+1,flush=True)
