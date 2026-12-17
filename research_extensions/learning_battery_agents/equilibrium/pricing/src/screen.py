from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,subprocess,os,itertools
from sys import argv
fields='year seed scheme price rank home action utility high low high_kwh low_kwh credit sends miss paid prep maxratio tight full profit'.split()
seeds=np.random.default_rng(261218).choice(900000,64,replace=False)+100000
def profile(y,old=False):
    p=list('0'*256)
    if old:p[11]='1';p[243]=str(int(y==11))
    return ''.join(p)
def invoke(y,seed,scheme,price,rank=9,start=0,end=0,n=1,p=None,prep=2300):
    cmd=[os.environ.get("ENGINE","cache/post"),y,seed,start,end,p or profile(y),scheme,price,n,rank,prep]
    return subprocess.check_output(list(map(str,cmd))).decode().splitlines()
def screen(job):
    y,seed,scheme,price,rank=job
    return invoke(*job)[0]
def write(name,js,worker=screen):
    with ThreadPoolExecutor(int(os.environ.get('WORKERS',6))) as pool,open('pricing/results/'+name+'.csv','w') as f:
        print(','.join(fields),file=f)
        for k,line in enumerate(pool.map(worker,js)):
            print(line,file=f)
            if k%32==31:f.flush();print(k+1,flush=True)
if __name__=='__main__':
    modes=[(0,0,9),(1,1.21,9),(1,1.18,9),(1,1.10,9),(1,1.18,8)]
    write('screen',[(y,z,*opt) for z in seeds for y in (11,12) for opt in modes])
