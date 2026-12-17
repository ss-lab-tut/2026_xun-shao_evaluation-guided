"""Audit every exported trajectory without importing the simulator or ranking code."""
from pathlib import Path
import numpy as np,os,sys,pandas as pd
from concurrent.futures import ProcessPoolExecutor
os.chdir(Path(__file__).resolve().parents[1])
def one(path):
    key=path.stem
    y,s,l,m,S,r,c,t,f=map(int,key.split('_'))
    x=np.loadtxt(path,delimiter=',')
    u=np.loadtxt(path.with_name(key+'_homes.csv'),delimiter=',')
    assert x.shape==(980,26 if f>=1000 else 24) and u.shape==(256,10)
    assert (x[:,0]==np.repeat(np.arange(119,364),4)).all()
    assert (x[:,1]==np.tile(np.arange(4),245)).all()
    prep=x[:,24] if f>=1000 else np.zeros(980)
    assert not np.any(prep.reshape(-1,4)[:,1:])
    paid=x[:,13]+.65*prep
    budget=x[:,2].reshape(-1,4).sum(1)*1.65
    assert np.allclose(np.repeat(budget,4),x[:,15])
    auth=x[:,14].reshape(-1,4)
    increments=np.diff(auth,axis=1,prepend=0).ravel()
    assert np.all(paid>=0) and np.all(paid<=increments+1e-7)
    assert np.max(auth[:,-1]-budget)<1e-7
    assert np.all((x[:,9]<=S)&(x[:,10]<=x[:,9])&(x[:,12]<=x[:,11]))
    assert np.all((x[:,13]+1e-7>=.86*x[:,5])&(x[:,13]<=1.21*x[:,5]+1e-7))
    if t%10:assert np.allclose(x[:,13],(1.21 if t==1 else .86)*x[:,5])
    if f//100%10==4:
        assert np.all(.65*prep[::4]+1.21*budget/1.65<=budget+1e-7)
    net=x[:,23]-(x[:,22]-x[:,5])
    assert np.allclose(x[:,6],net,atol=1e-7)
    assert np.allclose(x[:,7],np.minimum(x[:,2],np.maximum(0,net)),atol=1e-7)
    miss=(net+1e-8<x[:,2])
    assert np.array_equal(miss,x[:,8])
    events=miss.reshape(-1,4).any(1)
    asks=x[:,9].reshape(-1,4).sum(1)
    for col,difference in [(20,events-.10),(21,asks-2*S)]:
        walk=np.cumsum(np.r_[0,difference])
        assert np.allclose(np.repeat((walk-np.minimum.accumulate(walk))[:-1],4),x[:,col],atol=1e-7)
    assert np.allclose(u[:,8],u[:,2]+u[:,4]-u[:,3]-u[:,5]+.4*(u[:,7]-u[:,6]),atol=1e-7)
    assert abs(u[:,2].sum()-paid.sum())<1e-6
    assert abs(u[:,1].sum()-x[:,5].sum())<1e-6
    assert (u[:,5]+1e-7>=.07*u[:,1]).all() and (u[:,5]<=.23*u[:,1]+1e-7).all()
    tx=x[:,9:13].sum()+(x[:,25].sum() if f>=1000 else 0)
    return [key,events.sum(),x[:,7].sum(),tx,paid.sum(),prep.sum(),net.sum(),x[:,5].sum(),u[:,8].sum()]
if __name__=='__main__':
    phases=sys.argv[1:] or 'train main controls reserve sensitivity reach pilot final protected price holdout'.split()
    table=pd.concat([pd.read_csv('outputs/'+p+'.csv') for p in phases],ignore_index=True)
    keys=table.iloc[:,:9].astype(str).agg('_'.join,axis=1)
    assert keys.is_unique
    with ProcessPoolExecutor(int(os.getenv('WORKERS',4))) as ex:
        records=list(ex.map(one,[Path('runs/'+k+'.csv') for k in keys],chunksize=6))
    for idx,k in enumerate(keys):
        assert k==records[idx][0]
    for i,field in enumerate('fail credit sends pay pregrid net gross profit'.split()):
        assert np.allclose([a[i+1] for a in records],table[field],rtol=0,atol=1e-6),field
    print('Checked',len(keys),'runs,',len(keys)*245,'simulated days,',len(keys)*980,'intervals.')
