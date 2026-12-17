"""Full feedback, expectation-based regret matching on offline payoff tables.
One iteration is an arithmetic update, not a new season of observations.
"""
import numpy as np,pandas as pd
from games import *
from assess import load,metrics,cols,u,pack
from sys import argv
def probabilities(R):
    plus=np.maximum(R,0)
    k=len(R)
    if R.ndim==1:
        return plus/plus.sum() if plus.sum()>1e-12 else np.full(k,1/k)
    # Full transition flow: A x = 0, sum x = 1. Degeneracy is common.
    F=plus.T-np.diag(plus.sum(1))
    # Small teleport to uniform prevents an unstable nullspace in reducible cases.
    # Track imbalance; include it in the potential certificate.
    lam=1e-7
    v=np.linalg.solve(lam*np.eye(k)-F,np.ones(k)*(lam/k))
    v=v.clip(min=0);v/=v.sum()
    return v
def play(pay,method,T=10000):
    a,b=pay[:,:,0],pay[:,:,1].T
    k,l=a.shape
    reg=[np.zeros(i if method=='CCE' else (i,i)) for i in (k,l)]
    balance=np.zeros(2);s=np.zeros((k,l))
    for t in range(1,T+1):
        x,y=map(probabilities,reg)
        s+=np.outer(x,y)
        for j,(p,values) in enumerate(((x,a@y),(y,b@x))):
            if method=='CCE':change=values-p@values
            else:change=p[:,None]*(values[None,:]-values[:,None])
            balance[j]+=max(0.,2*np.sum(np.maximum(reg[j],0.)*change))
            reg[j]+=change
        if t in (10,100,1000,T):
            dist=s.ravel()/t; bound=0
            for j,n in enumerate([k,l]):
                C=np.ptp(pay[:,:,j])
                B=t*C*C*(n if method=='CCE' else n-1)+balance[j]
                assert np.sum(np.maximum(reg[j],0.)**2)<=B+1e-5
                bound=max(bound,np.sqrt(B*(1 if method=='CCE' else n))/t)
            assert audit(pay,dist)[int(method=='CE')]<bound+1e-6
            yield t,dist,bound
if __name__=='__main__':
    rows=[]
    for m,y in product(list(map(int,argv[1:])) if argv[1:] else [0,1,2,3,8,9],[11,12]):
        d=load(m,y);train,hold=d[:32],d[32:]
        for key in ['CCE','CE']:
            for t,p,b in play(u(train),key):
                for name,z in [('train',train),('test',hold)]:
                    rows.append([m,y,key,name,t,b,pack(p),*metrics(z,p)])
    df=pd.DataFrame(rows,columns=['mode','year','algorithm','sample','updates','train_bound','policy']+cols)
    df.to_csv('results/learning.csv',index=False,float_format='%.9f')
    print(df.query('updates==10000')[['mode','year','algorithm','sample','train_bound','ce','sends','fail']].round(5).to_string(index=False))
