"""Apply the same ex-post contract and measure concentration on all ranking algorithms."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd,subprocess
B=Path('reentry/results')
runs=pd.read_csv(B/'confirm.csv')
def work(r):
    y,z,m=int(r.year),int(r.seed),int(r.variant)
    name=30+m
    t=subprocess.check_output(['cache/confirm',str(y),str(z),str(name),str(m),'.1'])
    payload=t.decode().splitlines()
    last=payload[-1].split()
    assert abs(float(last[4])-r.credit)<1e-7 and int(last[5])==r.sends and int(last[6])==r.miss
    path=Path(f'cache/paths/{y}_{z}_{name}')
    path.write_bytes(t)
    q=np.zeros(256)
    for l in payload:
        if l.startswith('E '):
            _,t,i,u,b=l.split()
            q[int(i)]+=max(float(u),0)
    d=subprocess.check_output(['cache/device',str(y),str(z),str(name),'0']).decode()
    act=[l.split(',') for l in d.splitlines() if ',envelope,' in l][0]
    assert int(act[6])==0
    path.unlink();Path(str(path)+'.prices').unlink()
    return [y,z,m,float(act[5]),int((q>0).sum()),q.max(),np.sort(q)[-26:].sum()/q.sum(),1/np.sum((q/q.sum())**2)]
with ThreadPoolExecutor(5) as pool:
    a=list(pool.map(work,runs.itertuples()))
pd.DataFrame(a,columns=['year','seed','variant','paid','active','max_kwh','top26share','effective']).to_csv(B/'fair.csv',index=False)
