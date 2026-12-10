"""Anonymous binary reports; interim-in-selection, ex post in others' types and public demand."""
from functools import lru_cache
from itertools import product
from math import comb
import numpy as np
from scipy.sparse import csr_matrix,vstack
from scipy.optimize import linprog
from scipy.stats import binom

@lru_cache(maxsize=20)
def endpoint(n,high,cut,D,end):
    c=np.array([1.5,high])
    rows=[(H,a,b,m) for H in range(n+1) for a,b in product(range(n-H+1),range(H+1)) for m in range(5)]
    H,a,b,m=np.array(rows).T;k=a+b;d=np.arange(n+1)
    value=6*np.minimum(D,d);cash=4*np.minimum(D,d)*np.where(d<D,1-cut,1)
    pay=np.zeros((2,len(k)));W=-(a*c[0]+b*c[1])
    for weight,p in ([(1.,.9)] if end==0 else [(10/13,.99),(3/13,.60)]):
        mass=binom.pmf(d[None,:],np.arange(n+1)[:,None],p)
        R=mass@cash
        L=R[k]-(1-p)**a*R[b];G=R[k]-(1-p)**b*R[a]
        pay[0]+=weight*np.select([m==0,m==1,m==2],[L,R[k]-G,L],0)
        pay[1]+=weight*np.select([m==0,m==1,m==3],[R[k]-L,G,G],0)
        W+=weight*(mass@value)[k]
    def utility(z,r,t):
        return (H==z)*(pay[r]-(a,b)[r]*c[t])/(n-z,z)[r]
    cons=[]
    for z in range(n+1):
        for t in range(2):
            if (n-z,z)[t]:
                truthful=utility(z,t,t)
                cons.extend([-truthful,utility(z+1-2*t,1-t,t)-truthful])
    E=csr_matrix((np.ones(len(k)),(H,np.arange(len(k)))),shape=(n+1,len(k)))
    weights=np.array([comb(n,i)/2**n for i in range(n+1)])
    return csr_matrix(np.array(cons)),W,E,weights,H

@lru_cache(maxsize=2500)
def schedule(n,high,cut,D,est,lo,hi,private,epsilon):
    A,W,E,wt,H=endpoint(n,high,cut,D,0)
    B,V,*_=endpoint(n,high,cut,D,1)
    mats=[(1-r)*A+r*B for r in sorted(set((lo,hi)))]
    M=vstack(mats,format='csr')
    if not private:M=M[::2]
    obj=wt[H]*((1-est)*W+est*V)
    sol=linprog(-obj,A_ub=M,b_ub=np.full(M.shape[0],epsilon),A_eq=E,b_eq=np.ones(n+1),bounds=(0,None),method='highs',options={'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
    if not sol.success:
        sol=linprog(-obj,A_ub=M,b_ub=np.full(M.shape[0],epsilon),A_eq=E,b_eq=np.ones(n+1),method="highs-ipm",options={"presolve":False,"ipm_optimality_tolerance":1e-10,"primal_feasibility_tolerance":1e-9})
    assert sol.success,(n,high,cut,D,est,lo,hi,sol.message)
    assert np.max(M@sol.x)<epsilon+1e-7
    ids=np.flatnonzero(sol.x>1e-12)
    return ids,sol.x[ids]

def assess(n,h,c,est,lo,hi,truth,private=True,epsilon=0.):
    welfare=upper=0.; gap=0.
    for D in (n//4,3*n//4):
        ids,x=schedule(n,h,c,D,est,lo,hi,private,epsilon)
        A,W,E,wt,H=endpoint(n,h,c,D,0);B,V,*_=endpoint(n,h,c,D,1)
        w=(1-truth)*W+truth*V
        welfare+=(wt[H[ids]]*w[ids])@x/2
        upper+=sum(wt[i]*max(w[H==i]) for i in range(n+1))/2
        deviations=(1-truth)*(A[:,ids]@x)+truth*(B[:,ids]@x)
        gap=max(gap,max(deviations if private else deviations[::2]))
    return welfare,upper,gap
