import subprocess, numpy as np,itertools as it,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
seeds=np.random.default_rng(261218).choice(900000,64,replace=False)+100000
def job(arg):
    m,seed,y=arg
    f=Path(f'cache/t{m}_{y}_{seed}.txt')
    if not f.exists():
        v=subprocess.check_output(['cache/game',str(y),str(seed),str(m),'0','16'])
        assert len(v.splitlines())==16
        f.write_bytes(v)
    return f.read_text()
with ThreadPoolExecutor(int(os.environ.get('WORKERS',6))) as pool:
    for m in (9,8):
        with open(f'results/matrix{m}.csv','w') as w:
            print('year,seed,rank,a,b,u,v,credit,full,sends,fail,pay,profit,grid',file=w)
            for i,s in enumerate(pool.map(job,it.product([m],seeds,[11,12]))):
                w.write(s)
                if i%8==7:w.flush();print(m,i+1,flush=True)
