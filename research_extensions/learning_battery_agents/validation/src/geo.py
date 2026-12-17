"""Bidirectional postal-prefix transfer of the offline gate, with matched in-domain controls."""
from pathlib import Path
import numpy as np, pandas as pd,os,subprocess,itertools as it
from sklearn.ensemble import ExtraTreesRegressor
from concurrent.futures import ThreadPoolExecutor
root=Path(os.environ.get('DER_INPUTS','../../inputs'))
sites=np.load(root/'y11.npz')['id'][:256]
src=next(f for f in [root/'aus11.csv',root/'yr11_1.csv'] if f.exists())
post=pd.read_csv(src,skiprows=1,usecols=[0,2]).drop_duplicates().set_index('Customer')['Postcode'].loc[sites].to_numpy()
A,B=[np.flatnonzero(post//100==n)[:64] for n in (20,22)]
assert len(A)==64 and len(B)==64 and not set(post[A])&set(post[B])
Path('cache/geo_runs').mkdir(exist_ok=True)
for k in ['outputs','runs','cache']:Path('cache/geo_runs/'+k).mkdir(exist_ok=True)
binpath=Path('cache/geo').resolve()
folder=Path('cache/geo_runs')
features={}
def binary(y,area,ids):
    idx=area*100+y
    src=Path(f'../cache/{y}.bin')
    b=np.memmap(src,dtype='<f8',mode='r',shape=(364,48,256))
    v=np.memmap(src,dtype='<f8',mode='r',offset=b.nbytes,shape=(364,4,256,2,13))
    z=np.load(root/f'y{y}.npz')
    pv,load=[z[t][ids].mean(0)*.001 for t in ['pv','use']]
    net=b[:,:,ids]
    e=np.maximum(-net[:,34:38].sum(2),0)*4
    target=np.array([np.zeros(4) if i<7 else np.clip(np.rint(e[i-7:i].mean(0)/25),2,8)/4 for i in range(364)])
    wx=np.array([pv[:,t-6:t].sum(1) for t in range(34,38)]).T
    features[idx]=np.column_stack([a[:,k:33].sum(1) for k in (28,24,12,31) for a in (pv,load,pv-load)]+[.5*target.sum(1)])
    with open(folder/f'cache/{idx}.bin','wb') as f:
        for a in [net,v[:,:,ids],target,wx]:np.ascontiguousarray(a,dtype='<f8').tofile(f)
        np.asarray(z['lens'],dtype='<i4').tofile(f);np.asarray(z['traces'],dtype='u1').tofile(f)
def run(job):
    idx,s,i,m,f=job
    args=list(map(str,[idx,s,i,m,32,2,100,0,f]))
    subprocess.run([binpath]+args,cwd=folder,check=True,capture_output=True)
    key='_'.join(args)
    x=np.loadtxt(folder/('runs/'+key+'.csv'),delimiter=',')
    assert (x[:,14]<=x[:,15]+1e-8).all()
    if f==0:return x[:,8].reshape(-1,4).max(1)
    fail=x[:,8].reshape(-1,4).max(1).sum()
    paid=x[:,13]+.65*x[:,24]
    assert (paid.reshape(-1,4).sum(1)<=x[::4,15]+1e-8).all()
    net=x[:,23]-x[:,22]+x[:,5]
    assert np.allclose(x[:,7],np.clip(net,0,x[:,2]))
    return [idx,s,i,m,f,fail,int(fail<=24),x[:,2].sum(),x[:,7].sum(),x[:,9:13].sum()+x[:,25].sum(),paid.sum(),x[:,24].sum()]
with ThreadPoolExecutor(3) as ex:
    for area,ids in [(20,A),(22,B)]:
        for y in [10,11,12]:binary(y,area,ids)
    pred={}
    for area in [20,22]:
        idx=area*100+10
        labs=np.array(list(ex.map(run,it.product([idx],range(42001,42005),[0,1],[2,6],[0])))).mean(0)
        model=ExtraTreesRegressor(n_estimators=200,min_samples_leaf=5,random_state=621,n_jobs=1).fit(features[idx][119:],labs)
        cutoff=np.quantile(model.predict(features[idx][119:]),.85)
        pred[area]={k:model.predict(v)>cutoff for k,v in features.items()}
    jobs=[]
    for area,y in it.product([20,22],[11,12]):
        idx=area*100+y
        flags=np.zeros((364,18),int)
        flags[:,0]=pred[area][idx];flags[:,1]=pred[42-area][idx]
        np.savetxt(folder/f'outputs/triggers{idx}.txt',flags,fmt='%d')
        print(idx,'in vs transfer days',flags[119:,:2].sum(0),flush=True)
        for s,f in it.product(range(50001,50017),[1300,2300]):
            for i,m in [(1,8),(1,9),(2,11)]:jobs.append((idx,s,i,m,f))
    table=pd.DataFrame(list(ex.map(run,jobs)),columns='group seed local rank prep fail pass10 target credit tx pay additional'.split())
    table.to_csv('results/geo.csv',index=False,float_format='%.8f')
    print(table.groupby(['group','prep','local','rank'])[['fail','pass10','credit','tx']].mean().round(2).to_string())
