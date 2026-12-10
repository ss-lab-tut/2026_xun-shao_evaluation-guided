"""Budget-feasible contracts with a private binary pre-dispatch weather/shortage cue."""
from itertools import product
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.stats import binom
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

@lru_cache(None)
def model(n,delta,mix):
    h=n//2
    counts=np.array(list(product(range(h+1),repeat=2)))
    k=counts.sum(1)
    d=np.arange(n+1)
    # Conditional on a common hidden regime, trials are independent.
    weights=((1,.9),) if not mix else ((1-mix,.9),(mix*10/13,.99),(mix*3/13,.60))
    S=[]
    for target in [n//4,3*n//4]:
        accepted=np.minimum(d,target)
        receipt=4*accepted*np.where(d<target,1-delta,1.)
        revenue=np.zeros(len(k));cap=np.zeros_like(counts,dtype=float);valid=np.zeros(len(k)); met=valid.copy()
        indiv=np.zeros_like(cap)
        for w,p in weights:
            mass=binom.pmf(d[None,:],np.arange(n+1)[:,None],p)
            rev=mass@receipt
            revenue+=w*rev[k];valid+=w*(mass@accepted)[k];met+=w*mass[:,target:].sum(1)[k]
            for i in (0,1):
                # Expected receipts when at least one type-i unit succeeds.
                cap[:,i]+=w*(rev[k]-(1-p)**counts[:,i]*rev[k-counts[:,i]])
            floor=np.array([0]+[np.min(receipt[1:j+1]/d[1:j+1]) for j in range(1,n+1)])
            indiv+=w*counts*p*floor[k,None]
        share=counts/np.maximum(k[:,None],1)
        choices={'selected':revenue[:,None]*share,'unit':indiv}
        # Priority is internal randomization, never signaled to a household.
        L=np.stack([cap[:,0],revenue-cap[:,0]],axis=1)
        H=np.stack([revenue-cap[:,1],cap[:,1]],axis=1)
        choices['opt']=np.concatenate([L,H])
        S.append((valid,met,choices))
    return counts,S

def solve(n,c,delta,q,rule,mix=0.,apply=None,margin=0.,robust=False,rows_only=False):
    counts,S=model(n,delta,mix)
    if rule=='opt':counts=np.tile(counts,(2,1))
    costs=counts*np.array([1.5,c])
    net=[]; regret=[]; target=[]
    for val,met,choices in S:
        r=2 if rule=='opt' else 1
        net.append(6*np.tile(val,r)-costs.sum(1))
        regret.append((costs-choices[rule]).T)
        target.append(np.tile(met,r))
    net=np.array(net); reg=np.array(regret);target=np.array(target)
    K=len(counts)
    prob=np.array([[q,1-q],[1-q,q]])
    A=np.array([(prob[y,:,None]*(reg[:,i]+margin*counts[:,i])).ravel() for y,i in product(range(2),repeat=2)])
    if rows_only: return A
    if robust:
        A=np.vstack([solve(n,c,delta,q,rule,r,margin=margin,rows_only=True) for r in ((0.,1.) if robust is True else robust)])
    if apply is None:
        sol=linprog(-net.ravel(),A_ub=csr_matrix(A),b_ub=np.zeros(len(A)),A_eq=csr_matrix(np.repeat(np.eye(2),K,axis=1)),b_eq=[.5,.5],bounds=(0,None),method='highs')
        assert sol.success,sol.message
        x=sol.x.reshape(2,K)
    else:x=apply
    gap=0.
    for y,i in product(range(2),repeat=2):
        w=prob[y,:,None]*x
        freq=(w*counts[:,i]).sum()
        if freq>1e-10:gap=max(gap,(w*reg[:,i]).sum()/freq)
    top=net.max(1).mean()
    return x,[(x*net).sum()/top,gap,(x*target).sum(),top]

if __name__=='__main__':
    rows=[]
    for n,c,delta in product([4,8,16,32,64],[2,2.5,3,3.5,4],[0,.25,.5,.75,1]):
        for rule in ('unit','selected','opt'):
            for q in ([.5,.6,.7,.8,.9,.95,1.] if rule=='opt' else [.5,1.]):
                _,metrics=solve(n,c,delta,q,rule)
                assert metrics[1]<1e-7
                rows.append([n,c,delta,rule,q,*metrics])
    pd.DataFrame(rows,columns='n cost delta rule q recovery gap met upper'.split()).to_csv('grid.csv',index=False)
