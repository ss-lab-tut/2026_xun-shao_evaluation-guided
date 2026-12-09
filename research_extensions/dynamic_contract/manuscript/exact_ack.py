"""Enumerate every deterministic stationary two-home ACK dispatch. No sampled trajectories."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import public_update as pub
import cap_refinement as repair
from capped_dispatch import design
from study import model as physical

N=16
S=np.arange(N)
I=np.eye(N)
MU=I[3]
CAP=35.
MARGIN=5.
TOL=1e-8
ACTIONS=np.arange(5)

def example(seed, hi):
    """Restrict the original generator to two active homes and one stress level."""
    rng=np.random.default_rng(seed)
    z=seed%2
    h=rng.uniform(.1,.35,(2,4)); h[1]+=.22
    r=rng.uniform(.32,.68,(2,4)); r[1]*=.35
    r[:,2:]=0
    cost=rng.uniform(28,45,4)
    params=(h,r,np.full((2,4),.5),np.full(2,z))
    full=pub.extend(physical(params,cost),hi,True)
    ix=np.array([32*b+16*z+8*x+4*y for b,x,y in product(range(4),range(2),range(2))])
    yes,no,miss,own,w,q=full
    m=tuple(a[ix][:,:,ix] for a in (yes,no,miss))+(own[ix],w[ix],q[ix])
    for trans in m[:3]:
        np.testing.assert_allclose(trans[:,:3].sum(axis=2),1,atol=1e-12)
    return m

def full_prices(m,pi):
    """Separate feasibility oracle using value variables and prices, no matrix inverse."""
    yes,no,miss,own,_,q=m
    prob=q[S,pi]
    P=prob[:,None]*yes[S,pi]+(1-prob[:,None])*miss[S,pi]
    for i in range(2):
        asked=np.flatnonzero(pi==i+1)
        if not asked.size: continue
        reward=(1-prob)*own[:,0,i]+prob*own[S,pi,i]
        # Unknowns are all public-state continuation values and asked-state tariffs.
        E=I[:,asked]
        eq=np.column_stack([I-pub.G*P,-prob[:,None]*E])
        lower=MARGIN+own[asked,0,i]-own[asked,i+1,i]
        gain=np.column_stack([pub.G*(yes[asked,i+1]-no[asked,i+1]),np.eye(len(asked))])
        # Cheap rigorous row-wise infeasibility bound from componentwise max over price box
        F=np.linalg.solve(I-pub.G*P,np.column_stack([reward,prob[:,None]*E]))
        affine=gain[:,:N]@F
        coef=affine[:,1:]+gain[:,N:]
        if np.any(affine[:,0]+CAP*np.maximum(coef,0).sum(axis=1)<lower-TOL): return False
        ans=linprog(np.zeros(N+len(asked)),A_ub=-gain,b_ub=-lower,A_eq=eq,b_eq=reward,
                    bounds=[(None,None)]*N+[(0,CAP)]*len(asked),method='highs')
        if ans.status==2: return False
        if not ans.success: raise ArithmeticError(ans.message)
        assert np.min(gain@ans.x-lower)>-1e-6
    return True

def solve(task):
    seed,hi=task
    m=example(seed,hi)
    yes,_,miss,_,w,q=m
    valid=(q>0)|(ACTIONS==0)
    policies=np.array(list(product(*(np.flatnonzero(row) for row in valid))),dtype=np.int8)
    assert policies.shape==(20736,N)
    trans=miss+q[:,:,None]*(yes-miss)
    reward=w[:,:1]+q*(w-w[:,:1])
    def value(pi):
        return (1-pub.G)*np.linalg.solve(I-pub.G*trans[S,pi],reward[S,pi])[3]
    with patch.multiple(pub,N=N,IDX=S,EYE=I), patch.object(repair,'YES',np.ones(N,bool)):
        start=pub.planner(m)
        quote=pub.tariff(pub.reduce_model(m,start),MARGIN)
        old,_,_=design(m,start,quote,'reroute',CAP,margin=MARGIN)
        new,_,_=repair.refine(m,start,MARGIN,MU)
    assert full_prices(m,new) and full_prices(m,old)
    vals=[]
    for batch in np.array_split(policies,64):
        v=np.linalg.solve(I-pub.G*trans[S,batch],reward[S,batch][...,None])
        vals.extend((1-pub.G)*v[:,3,0])
    vals=np.array(vals)
    best=max(value(old),value(new))
    opts=[]
    tested=0
    for k in np.argsort(-vals,kind='stable'):
        if vals[k]<best-TOL: break
        tested+=1
        if full_prices(m,policies[k]):
            best=max(best,vals[k])
            opts.append(policies[k])
    assert opts and all(abs(value(p)-best)<2*TOL for p in opts)
    # Strong ACK-blind dispatch comparator on the very same informative kernel.
    # Prices may still use the public ACK. Only the second-day recipient is tied.
    blind=np.all(policies[:,4:8]==policies[:,8:12],axis=1)&np.all(policies[:,4:8]==policies[:,12:],axis=1)
    blind_ids=np.flatnonzero(blind)
    for k in blind_ids[np.argsort(-vals[blind_ids])]:
        if full_prices(m,policies[k]):
            blind_value=vals[k]
            break
    else: raise AssertionError("Idle is feasible")
    arr=np.stack(opts)
    forced=(start>0)&np.all((arr>0)&(arr!=start),axis=0)
    return dict(seed=seed,hi=hi,stress=seed%2,policies=len(vals),checked=tested,
                optimal_policies=len(opts),blind=blind_value,uncapped=value(start),old=value(old),new=value(new),exact=best,
                minimum_swaps=int((((arr>0)&(start>0)&(arr!=start)).sum(axis=1)).min()),start_infeasible=int(not full_prices(m,start)),forced_swaps=int(forced.sum()),
                forced_states=' '.join(map(str,np.flatnonzero(forced))),original=' '.join(map(str,start)),
                one_optimum=' '.join(map(str,arr[0])))
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=list(pool.map(solve,product(range(200,232),(.85,.5))))
    pd.DataFrame(rows).to_csv(Path(__file__).with_name('exact_ack.csv'),index=False)
