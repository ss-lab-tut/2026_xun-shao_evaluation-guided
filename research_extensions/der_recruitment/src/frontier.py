"""Post-hoc countercheck. Give every pair of batch thresholds access to evaluation averages."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
root=Path(__file__).resolve().parents[1]
def build():
    tab=pd.read_csv(root/'evidence/timing.csv')
    rows=[]
    for (y,a),df in tab.groupby(['year','arm']):
        arrays=[]
        for s in range(36001,36033):
            with np.load(root/'runs'/f'{y}_{s}_{a}_yes_dense_225.npz') as d:
                q=d['routes']
                common=d['d'][:,2]-d['f'][:,2]
                costs=q[:,:12].reshape(-1,4,3).copy()
                costs[:,:,0]+=common[:,None]
                arrays.append((q[:,12].astype(int),q[:,28].astype(int),costs))
        u,v,c=[np.concatenate(vs) for vs in zip(*arrays)]
        # route 2*I(u>=i)+I(v>=j), i,j=1,...,257. Vectorized via suffix sums.
        def suffix(w):
            b=np.zeros((258,258,3))
            np.add.at(b,(u,v),w)
            return b[::-1,::-1].cumsum(0).cumsum(1)[::-1,::-1]
        m=c[:,0].sum(0)+suffix(c[:,2]-c[:,0])[1:,:1]+suffix(c[:,1]-c[:,0])[:1,1:]+suffix(c[:,3]-c[:,1]-c[:,2]+c[:,0])[1:,1:]
        m=m.reshape(-1,3)/32
        base=df.groupby('schedule')[['tx','rounds','polls']].mean()
        np.testing.assert_allclose([m[0],m[-1],m[256],m[-257]],base.loc[['both','deferred','wave2','wave3']],atol=1e-7)
        z=np.vstack([m,base.loc['two_splits'].values])
        goal=base.loc['learned'].values
        # Only the cheapest entry for any (rounds,polls) can enter the envelope.
        z=np.unique(z,axis=0)
        values=[]
        for j in (1,2):
            out=linprog(z[:,0],A_ub=z[:,1:1+j].T,b_ub=goal[1:1+j],A_eq=np.ones((1,len(z))),b_eq=[1])
            assert out.success
            values.append(out.fun)
        rows.append([y,a,*goal,m[:,0].min(),*values])
    t=pd.DataFrame(rows,columns='year arm learned rounds polls unrestricted_threshold matched_rounds matched_both'.split())
    t.to_csv(root/'evidence/frontier.csv',index=False)
    print(t.round(2).to_string(index=False))
if __name__=='__main__':build()
