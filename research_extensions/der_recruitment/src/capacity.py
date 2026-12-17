"""Exploratory cap on the number of unicast challenges requested at the last round."""
import numpy as np
import pandas as pd
from pathlib import Path
from train_timing import fit,predict
root=Path(__file__).resolve().parents[1]

def guard(z,plans,limit):
    # Wave 1 is always deferred. Bound unpolled families before each decision.
    # z[:,13] is the size of the first batch. Subtracting received affirmatives
    # would also be valid. Use plain counts to cover missing data conservatively.
    one=z[:,13]
    assert np.all(one<=limit)
    e2=(plans>=2)|(one+z[:,12]>limit)
    e3=(plans%2==1)|(one+z[:,12]*(~e2)+z[:,28]>limit)
    return 2*e2+e3

def collect():
    rows=[]
    policy=fit()
    for y in (11,12):
        blocks=[]
        for seed in range(36001,36033):
            with np.load(root/'runs'/f'{y}_{seed}_Learned_yes_dense_225.npz') as h:
                blocks.append([h[t] for t in ['routes','d','f']])
        z,d,f=[np.vstack(v) for v in zip(*blocks)]
        routes=predict(policy,z[:,12:28],z[:,28:])
        for name,plan in [('deferred',np.zeros(len(z),int)),('learned',routes)]:
            for cap in [32,64,96,128,160,192,224,256]:
                sched=guard(z,plan,cap)
                cost=z[:,:12].reshape(-1,4,3)[np.arange(len(z)),sched]
                polls=cost[:,2]
                assert max(polls)<=cap
                tx=d[:,2]-f[:,2]+cost[:,0]
                if cap==256:
                    mode='defer' if name=='deferred' else 'adaptive'
                    for i,seed in enumerate(range(36001,36033)):
                        with np.load(root/'runs'/f'{y}_{seed}_Learned_yes_{mode}_225.npz') as h:
                            np.testing.assert_array_equal(tx.reshape(-1,245)[i],h['d'][:,2])
                rows.append([y,name,cap,tx.sum()/32,100*(1-tx.sum()/d[:,2].sum()),max(tx),np.percentile(tx,99),
                             polls.max(),(polls>100).sum(),(polls>0).sum(),polls.sum()/32])
    df=pd.DataFrame(rows,columns='year method limit tx saving peak p99 max_polls over100 days polls'.split())
    df.to_csv(root/'evidence/capacity.csv',index=False,float_format='%.6f')
    print(df[df.limit.isin([32,128,256])].round(2).to_string(index=False))
if __name__=='__main__':collect()
