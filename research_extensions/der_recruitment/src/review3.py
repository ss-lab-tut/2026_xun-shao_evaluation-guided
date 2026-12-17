"""Recompute the review's three hand rules and compare a local copy of the independent tables if supplied."""
from pathlib import Path
import pandas as pd
import numpy as np
import sys
root=Path(__file__).resolve().parents[1]
def rules(traces):
    rows=[]
    for a in ['Learned','Root','TS']:
        for y in [11,12]:
            for s in range(36001,36033):
                with np.load(traces/f'{y}_{s}_{a}_yes_dense_225.npz') as z:
                    c=z['routes'][:,:12].reshape(245,4,3)
                    x=z['routes'][:,28:]
                    common=z['d'][:,2]-z['f'][:,2]
                for name,minimum,limit in [('A',1,256),('B',60,256),('C',60,5)]:
                    k=(x[:,0]>=minimum)&(x[:,2]>=7)&(x[:,3]>=3)&(x[:,3]<=limit)
                    t=c[np.arange(245),k.astype(int)]
                    rows.append((y,s,a,name,(common+t[:,0]).sum(),t[:,1].sum(),t[:,2].sum()))
    out=pd.DataFrame(rows,columns='year seed arm rule tx rounds polls'.split())
    out.to_csv(root/'v3/rules.csv',index=False)
    return out
def review(path,rl):
    df=pd.read_csv(root/'v3/base.csv')
    idx=['year','arm','seed']
    df['config']=df['mode'].replace({'pad0':'presume','pad1':'presume_m1','pad2':'presume_m2'})
    r=pd.concat([pd.read_csv(path/f'fb_{a}.csv') for a in ['learned','other']])
    k=idx+['config']
    f=df.merge(r,on=k,validate='one_to_one')
    assert len(f)==384
    for col in 'energy tx miss idle payment max_day_tx diff_vs_full_same_state lost_yes_days lost_yes_mass days_pay_over_bound days_pay_over_cap max_over_bound max_over_cap'.split():
        nz=f[col+'_y'].notna()
        err=(f[col+'_x']-f[col+'_y']).abs()[nz].max()
        print(col,int(nz.sum()),err)
        assert err<1e-7
    raw=pd.read_csv(path/'timing_alternatives.csv')
    raw['rule']=raw.schedule.str.extract(r'^rule ([ABC]):')
    m=rl.merge(raw.dropna(subset=['rule']),on=idx+['rule'],validate='one_to_one')
    assert len(m)==576
    for k in ['tx','rounds','polls']:assert m[k+'_x'].equals(m[k+'_y']) or (m[k+'_x']==m[k+'_y']).all()
    print('verified controls',len(f),'rule rows',len(m))
if __name__=='__main__':
    r=rules(Path(sys.argv[1]) if len(sys.argv)>1 else root/'runs')
    if len(sys.argv)>2:review(Path(sys.argv[2]),r)
