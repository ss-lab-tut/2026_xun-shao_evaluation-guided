from pathlib import Path
import itertools as it,sys,os,subprocess
from concurrent.futures import ProcessPoolExecutor
import numpy as np,pandas as pd
P=Path(__file__).resolve().parents[1]
os.chdir(P)
cols='year seed local rank slots radio scale tariff storage'.split()
def batch(stage):
    if stage=='holdout':
        for y,s in it.product([11,12],range(48001,48033)):
            for k,m,i in it.product([0,20,30],[8,9,10],[0,1]):
                yield y,s,i,m,128,2,100,k,2300
            yield y,s,0,8,128,2,100,0,4300
    if stage=='price':
        for y,s in it.product([11,12],range(47001,47033)):
            for k in [10,20,30]:
                yield y,s,0,6,128,2,100,k,2300
            for m in [8,9]:
                for i in [0,1]:yield y,s,i,m,128,2,100,0,2300
    if stage=='protected':
        for y,s in it.product([11,12],range(47001,47033)):
            for f in [4400,2400,19400]:
                for i,m in [(0,6),(1,7)]:yield y,s,i,m,128,2,100,0,f
            for i,m in [(1,6),(0,7)]:yield y,s,i,m,128,2,100,0,2400
            for i,m in [(0,6),(1,7)]:yield y,s,i,m,128,2,100,2,2400
    if stage=='final':
        for y,s in it.product([11,12],range(47001,47033)):
            for f in [0,4300,2300,19300,10300,8300]:
                for i,m in [(0,6),(1,7)]:yield y,s,i,m,128,2,100,0,f
            for i,m in [(1,6),(0,7)]:yield y,s,i,m,128,2,100,0,2300
            for m in [6,7]:yield y,s,0,m,128,2,100,1,2300
    if stage=='pilot':
        yield from it.product([10],range(46001,46005),[1],[7],[128],[2],[100],[0],[0]+[k*1000+n*100 for k in (1,2,3,4,5,6,8,14,19) for n in (1,2,3)])
    if stage=='reach':
        yield from it.product([11,12],range(45001,45009),[1],[6,7],[128,256],[2],[100],[0],[0,100])
    if stage=='train':
        yield from it.product([10],range(42001,42005),[0,1],[0,1,2,6],[32,64,96,128],[2],[100],[0,1])
    if stage=='main':
        yield from it.product([11,12],range(43001,43033),[0,1],[1,2,6],[128],[2],[100],[0,1])
        yield from it.product([11,12],range(43001,43017),[0,1],[1,2,6],[32,64],[2],[100],[0,1])
    if stage=='reserve':
        yield from it.product([11,12],range(44001,44017),[0,1],[2,6,7],[64,128],[2],[100],[0],[2])
    if stage=='sensitivity':
        yield from it.product([11,12],range(44001,44017),[1],[2,6,7],[128],[2],[100],[0],[0,1,12])
        yield from it.product([11,12],range(44001,44017),[0],[2,6,7],[128],[2],[100],[1],[2])
    if stage=='controls':
        for y,s in it.product([11,12],range(43001,43017)):
            for r in [0,1]:
                for m in [1,2,6]:yield y,s,1,m,64,r,100,0
            for m in [0,3,4,5]:yield y,s,1,m,64,2,100,0
            for scale in [75,150]:
                for m in [1,2,6]:yield y,s,1,m,64,2,scale,0
def jobs(stage):
    for a in batch(stage):yield a if len(a)==9 else (*a,0)
def run(a):
    key='_'.join(map(str,a))
    if not os.getenv('READONLY'):
        subprocess.run(['cache/runner',*map(str,a)],check=True)
    x=np.loadtxt('runs/'+key+'.csv',delimiter=',')
    u=np.loadtxt('runs/'+key+'_homes.csv',delimiter=',')
    prep=x[:,24] if x.shape[1]==26 else np.zeros(980)
    messages=x[:,25] if x.shape[1]==26 else np.zeros(980)
    x[:,13]+=.65*prep
    assert x.shape==(980,26 if a[-1]>=1000 else 24) and u.shape==(256,10)
    assert np.allclose(x[:,5]-x[:,3],x[:,6])
    assert np.allclose(np.clip(x[:,6],0,x[:,2]),x[:,7])
    assert np.allclose(u[:,1].sum(),x[:,5].sum()) and np.allclose(x[:,13].sum(),u[:,2].sum())
    assert np.allclose(x[:,22]-x[:,23],x[:,3])
    assert (x[:,9]<=a[4]).all() and (x[:,14]<=x[:,15]+1e-7).all()
    assert (x[:,13].reshape(-1,4).sum(1)<=x[::4,15]+1e-7).all()
    assert np.array_equal((x[:,6]+1e-8<x[:,2]).astype(int),x[:,8].astype(int))
    assert (x[:,4]>=x[:,5]-1e-7).all()
    bad=x[:,8].reshape(-1,4).any(1)
    imp=np.maximum(0,x[:,23])-np.maximum(0,x[:,22]-x[:,5])
    return dict(zip(cols,a))|dict(fail=bad.sum(),pass10=int(bad.sum()<=24),miss=x[:,8].sum(),target=x[:,2].sum(),imports=np.clip(imp,0,x[:,2]).sum(),importfail=(imp+1e-8<x[:,2]).reshape(-1,4).any(1).sum(),credit=x[:,7].sum(),net=x[:,6].sum(),full=x[:,2].reshape(-1,4)[~bad].sum(),gross=x[:,5].sum(),rebound=x[:,3].sum(),pregrid=prep.sum(),pretx=messages.sum(),sends=x[:,9:13].sum()+messages.sum(),asks=x[:,9].sum(),pay=x[:,13].sum(),profit=u[:,8].sum(),neg=(u[:,8]<-1e-7).sum(),inactive=(u[:,1]==0).sum(),house_max=u[:,1].max(),stale=x[:,19].sum(),outage=x[:,18].sum(),floor=(x[:,4]+1e-8<x[:,2]+x[:,3]).sum(),upper=(x[:,14]-x[:,15]).max(),first_state=u[:,6].sum())
if __name__=='__main__':
    stage=sys.argv[1]
    jobs0=list(jobs(stage));assert len(jobs0)==len(set(jobs0))>0
    with ProcessPoolExecutor(int(os.getenv('WORKERS',6))) as w:
        data=[]
        for i,v in enumerate(w.map(run,jobs0)):
            data.append(v)
            if not (i+1)%100:print(i+1,len(jobs0),flush=True)
    df=pd.DataFrame(data)
    df.to_csv('outputs/'+stage+'.csv',index=False,float_format='%.8f')
    print(df.groupby(['year','slots','tariff','rank'])[['fail','pass10','credit','sends','pay','profit']].mean().round(2).to_string())
