"""Exact minimum external or swap gain over mixtures of the audited pure policies."""
from itertools import product
from scipy.optimize import linprog
import pandas as pd, numpy as np
D=pd.read_csv('results/all_gaps.csv')
out=[]
for y in [11,12]:
    a=D.query('year==@y and step==0').sort_values('home')
    b=D.query('year==@y and step==1').sort_values('home')
    assert len(a)==len(b)==256
    x=a[['g0','g1','g2','g3']].to_numpy(); z=b[['g0','g1','g2','g3']].to_numpy()
    same=a.original.to_numpy()==b.original.to_numpy()
    for test in ['CCE','CE']:
        # Each row is the gain of a replacement rule on profile 0 and profile 1.
        G=np.array([(x[i,j],z[i,k]) for i,j,k in product(range(256),range(4),range(4))
                    if j==k or (test=='CE' and not same[i])])
        r=linprog([0,0,1],A_ub=np.c_[G,-np.ones(len(G))],b_ub=np.zeros(len(G)),A_eq=[[1,1,0]],b_eq=[1])
        assert r.success
        w=r.x[0];v=(x*w+z*(1-w)).max(1)
        if test=='CE':v[~same]=(w*x.max(1)+(1-w)*z.max(1))[~same]
        assert np.isclose(r.fun,v.max())
        out.append([y,test,w,1-w,r.fun,np.argmax(v),(v>1e-7).sum(),np.mean(v)])
pd.DataFrame(out,columns='year test p_original p_changed max_gain worst_home positive mean_gain'.split()).to_csv('results/mixture.csv',index=False,float_format='%.9f')
