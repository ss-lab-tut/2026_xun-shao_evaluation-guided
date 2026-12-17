"""Choose prompt vs on-demand negative feedback. No outcome from a wave enters its own features."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor

ROOT=Path(__file__).resolve().parents[1]
RUNS=ROOT/'runs'
EV=ROOT/'evidence'

def load(y,s,a):
    with np.load(RUNS/f'{y}_{s}_{a}_yes_dense_225.npz') as f:
        z=f['routes']
        assert z.shape==(245,44)
        cost=z[:,:12].reshape(245,4,3)
        np.testing.assert_array_equal(cost[:,0,0],f['f'][:,2]+np.where(f['f'][:,0]>0,f['f'][:,1],-f['f'][:,2]))
        common=f['d'][:,2]-f['f'][:,2]
        return cost,z[:,12:28],z[:,28:],common

def threshold(x2,x3,t):
    return 2*(x2[:,0]>=t).astype(int)+(x3[:,0]>=t).astype(int)

def reg(x,y):
    return ExtraTreesRegressor(n_estimators=64,min_samples_leaf=30,max_features=1.0,
                               random_state=1461,n_jobs=1).fit(x,y)
def action(model,x):
    return ((x[:,0]>0)&(model.predict(x)>0)).astype(int)

def fit():
    c,x2,x3,common=[np.concatenate(z) for z in zip(*(load(10,s,'Learned') for s in range(35001,35033)))]
    cost=c[:,:,0]
    rows=np.arange(len(x2))
    grid=range(1,258)
    t=min(grid,key=lambda t: cost[rows,threshold(x2,x3,t)].mean())
    # Learn cost saved in wave 3 conditional on the wave 2 decision.
    m3=[reg(x3,cost[:,j]-cost[:,j+1]) for j in [0,2]]
    # Cross-fit the continuation in contiguous four-week blocks so copies of
    # the same operating day in different assignments cannot straddle folds.
    gains=np.zeros(len(rows))
    fold=rows%245//28%4
    for k in range(4):
        test=fold==k
        q=[]
        for j in [0,2]:
            model=reg(x3[~test],(cost[:,j]-cost[:,j+1])[~test])
            q.append(cost[rows[test],j+action(model,x3[test])])
        gains[test]=q[0]-q[1]
    m2=reg(x2,gains)
    print('training-only threshold',t,flush=True)
    return t,m2,m3

def predict(policy,x2,x3):
    t,m2,m3=policy
    b=action(m2,x2)
    last=np.where(b==0,action(m3[0],x3),action(m3[1],x3))
    return 2*b+last
def summarize(policy,data):
    c,x2,x3,base=data
    n=len(c)
    idx=np.arange(n)
    routes=dict(deferred=np.zeros(n,int),wave3=np.full(n,1),wave2=np.full(n,2),both=np.full(n,3),
                threshold=threshold(x2,x3,policy[0]),learned=predict(policy,x2,x3),hindsight=c[:,:,0].argmin(1))
    results=[]
    for name,key in routes.items():
        chosen=c[idx,key]
        results.append([name,base.sum()+chosen[:,0].sum(),chosen[:,1].sum(),chosen[:,2].sum(),
                        int(((key>=2)&(x2[:,0]>0)).sum()),int(((key%2==1)&(x3[:,0]>0)).sum())])
    return results

if __name__=='__main__':
    import sys
    policy=fit()
    if 'fit' in sys.argv:
        stats=[summarize(policy,load(10,s,'Learned')) for s in range(35001,35033)]
        for i,r in enumerate(stats[0]):print(r[0],np.mean([item[i][1] for item in stats]))
    else:
        from thresholds import fit_stumps,pick
        train=[np.concatenate(v) for v in zip(*(load(10,s,'Learned') for s in range(35001,35033)))]
        stumps=fit_stumps(*train[:3])
        print(stumps)
        (EV/'splits.txt').write_text(str([(j,float(c),sgn) for j,c,sgn in stumps])+'\n')
        rows=[]
        for y in [11,12]:
            for a in ['Learned','Root','TS']:
                entries=[load(y,s,a) for s in range(36001,36033)]
                merged=[np.concatenate(v) for v in zip(*entries)]
                decisions=predict(policy,merged[1],merged[2]).reshape(32,-1)
                for j,(c,x2,x3,base) in enumerate(entries):
                    idx=np.arange(len(c))
                    schedules={'deferred':0,'wave3':1,'wave2':2,'both':3,'threshold':threshold(x2,x3,policy[0]),
                               'two_splits':2*pick(x2,stumps[0])+pick(x3,stumps[1]),'learned':decisions[j],'hindsight':c[:,:,0].argmin(1)}
                    for name,key in schedules.items():
                        chosen=c[idx,key]
                        rows.append([y,a,36001+j,name,base.sum()+chosen[:,0].sum(),chosen[:,1].sum(),chosen[:,2].sum(),policy[0]])
        df=pd.DataFrame(rows,columns='year arm seed schedule tx rounds polls threshold'.split())
        df.to_csv(EV/'timing.csv',index=False)
        print(df.groupby(['year','arm','schedule']).tx.mean().unstack().round(2))
