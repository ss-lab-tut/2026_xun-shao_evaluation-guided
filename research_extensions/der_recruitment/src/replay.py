import numpy as np, pandas as pd, os, sys
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import engine as m
from multiprocessing import get_context
from hashlib import sha256
BASE=Path(__file__).resolve().parent
DATA=Path(os.environ.get("DER_INPUTS",BASE.parent/'inputs')).resolve()
OUT=BASE.parent/'runs'
ARMS=['Learned','Math','CU10','CU40','UCB','TS','Mean','PB']
rank=np.loadtxt(BASE/'rank.txt')
@lru_cache(None)
def dataset(y):
    return dict(np.load(DATA/('y11.npz' if y==11 else 'measured.npz')))
def run(job,save=True):
    y,s,arm=job
    m.DB=dataset(y)
    m.ARM=arm
    m.DETAIL=[]
    m.PRICE=1
    m.KIND='split'
    m.PARAM=None
    rule='pretie'+('' if arm.startswith('CU') else 'v0012')+'goal11bank'
    theta=rank if arm in ('Learned','PB') else []
    u,d,_,_=m.simulate((256,s,'timeg','e14022524.main-21',10,rule,80,.06,'learn',theta,'none','largest'))
    assert d.shape==(245,19) and min(d[:,11])>=-1e-8 and max(d[:,3])<=20.98150001 and min(d[:,3]-d[:,4])>=-1e-8
    assert u.hours.max()<=20+1e-8 and np.isclose(u.payment.sum(),d[:,4].sum()) and u.fired.sum()==d[:,1].sum()
    if save:
        np.savez_compressed(OUT/f'{y}_{s}_{arm}.npz',days=d,users=u.values)
    return u,d
def worker(job):
    run(job)
    return job
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    jobs=[(y,s,a) for s in range(26001,26033) for y in (11,12) for a in ARMS]
    if 'smoke' in sys.argv: jobs=jobs[:8]
    with ProcessPoolExecutor(int(os.getenv('WORKERS','7')),mp_context=get_context('fork')) as pool:
        for i,j in enumerate(pool.map(worker,jobs),1):
            if i%32==0 or len(jobs)<=8:print(i,j,flush=True)
