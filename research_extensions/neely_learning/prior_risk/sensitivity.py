from nominal import calculate,profiles
from itertools import product
import pandas as pd
import numpy as np
from scipy.stats import binom

def audit(n,c,cut,pi,x,cases):
    H,l,h=profiles(n);m=len(H);wt=binom.pmf(np.arange(n+1),n,pi);others=binom.pmf(np.arange(n),n-1,pi);U=[];W=upper=0.
    for D,cv,z in zip((n//4,3*n//4),cases,np.array_split(x,2)):
        v=cv[2][:m]/binom.pmf(H,n,.5)
        W+=.5*(v*wt[H])@z[:m];upper+=.5*sum(wt[k]*max(v[H==k]) for k in range(n+1))
        ir=cv[4]@z;lies=cv[5]@z
        true=-ir.reshape(2,n)@others
        mis=(lies-ir).reshape(2,n)@others
        U.append((true,mis))
    true=np.array([s[0] for s in U]);mis=np.array([s[1] for s in U])
    options={f'refuse_{s}_{t}':-true[s,t] for s,t in product(range(2),repeat=2)}
    for t in (0,1):
        flags=mis[:,t]>0
        options['lie_%d_%d%d'%(t,*flags)]=np.mean(np.maximum(mis[:,t],0)-true[:,t])
    worst=max(options,key=options.get)
    return W,100*W/upper,max(0.,options[worst]),worst

rows=[]
for n,c,d in product([4,8,16,32],[2,2.5,3,3.5,4],[0,.25,.5,.75,1]):
    for eps in [0.,.05]:
        out,x,cases=calculate(n,c,d,eps)
        for pi in [.3,.5,.7]:
            rows.append([n,c,d,eps,pi,*audit(n,c,d,pi,x,cases)])
pd.DataFrame(rows,columns='n cost cut eps pi welfare recovery gain deviation'.split()).to_csv('sensitivity.csv',index=False)
