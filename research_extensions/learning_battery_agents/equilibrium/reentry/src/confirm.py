"""Locked follow-up, 32 further allocations, no new weather or load series."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,csv,subprocess,numpy as np
s=Path('cache/bandit.cpp').read_text().replace('armMode==2){','armMode>=2){').replace('local=armMode==2?3:0;', 'local=armMode==2?3:(armMode==4?1:(armMode==5?2:0));')
Path('cache/confirm.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/confirm.cpp','-o','cache/confirm'],check=True)
seeds=np.random.default_rng(7342211).choice(900000,32,replace=False)+2100000
def job(t):
    y,z,m=t
    data=subprocess.check_output(['cache/confirm',str(y),str(z),'21',str(m),'.1'])
    if m==2:Path(f'cache/paths/{y}_{z}_21_3_0').write_bytes(data)
    return ','.join(data.decode().splitlines()[-1].split()[1:])+','+str(m)+',0.1'
with open('reentry/results/confirm.csv','w') as f,ThreadPoolExecutor(4) as pool:
    f.write(open('reentry/results/bandit.csv').readline())
    for out in pool.map(job,[(y,z,m) for y in (11,12) for z in seeds for m in (1,2,3,4,5)]):print(out,file=f,flush=True)
def one(t):return subprocess.check_output(['cache/device',*map(str,t),'21','3']).decode()
with open('reentry/results/confirm_audit.csv','w') as f,ThreadPoolExecutor(4) as pool:
    f.write(open('reentry/results/audit.csv').readline())
    for out in pool.map(one,[(y,z) for y in (11,12) for z in seeds]):f.write(out)
