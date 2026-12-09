"""LP before exclusion; bounded re-entry; regional sweep on an integer yen grid."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import public_update as pub
from capped_dispatch import CAP, YES, models


def prices(model, pi, margin, initial_distribution=None):
    """A fixed policy is feasible iff all four independent price systems are feasible."""
    m=pub.reduce_model(model,pi)
    yes,no,_,r0,r1,_,_,q,_=m
    P=pub.chain(m,YES)
    F=np.linalg.inv(pub.EYE-pub.G*P)
    target=margin[pub.IDX,pi] if isinstance(margin,np.ndarray) and margin.ndim==2 else margin
    target=np.broadcast_to(target,pi.shape)
    pay=pub.tariff(m,target)
    mu=initial_distribution
    if mu is None:
        mu=np.zeros(pub.N); mu[[15,31]]=.5
    occ=(1-pub.G)*mu@F
    for i in range(4):
        states=np.flatnonzero(pi==i+1)
        if not len(states): continue
        # r1 includes other households' exports on states where they are selected.
        v=F@(r0[:,i]+q*(r1[:,i]-r0[:,i]))
        delta=pub.G*(yes[states]-no[states])
        offset=r1[states,i]-r0[states,i]+delta@v
        slopes=np.eye(len(states))+(delta@F[:,states])*q[states]
        current=pay[states]
        if current.max()<=CAP and np.all(offset+slopes@current>=target[states]-1e-8):
            continue
        sol=linprog(occ[states]*q[states],A_ub=-slopes,b_ub=offset-target[states],
                    bounds=(0,CAP),method='highs')
        if sol.status==2: return None
        if not sol.success: raise RuntimeError(sol.message)
        pay[states]=sol.x
        assert np.all(offset+slopes@sol.x>=target[states]-2e-7)
    return pay


def refine(model,initial,margin,initial_distribution=None):
    yes,_,miss,_,w,q=model
    T=miss+q[:,:,None]*(yes-miss)
    R=w[:,:1]+q*(w-w[:,:1])
    valid=(q>0)|(pub.A==0)
    pi=initial.copy()
    blocked=np.zeros_like(valid)
    while True:
        pay=prices(model,pi,margin,initial_distribution)
        if pay is not None: break
        target=margin[pub.IDX,pi] if isinstance(margin,np.ndarray) and margin.ndim==2 else margin
        constructed=pub.tariff(pub.reduce_model(model,pi),target)
        bad=(pi>0)&(constructed>CAP+1e-9)
        if not bad.any(): raise RuntimeError('no exclusion despite infeasibility')
        blocked[pub.IDX[bad],pi[bad]]=True
        pi[bad]=0
        for _ in range(80):
            V=np.linalg.solve(pub.EYE-pub.G*T[pub.IDX,pi],R[pub.IDX,pi])
            Q=np.where(valid & ~blocked,R+pub.G*(T@V),-np.inf)
            new=Q.argmax(1)
            if (Q[pub.IDX,new]-Q[pub.IDX,pi]).max()<1e-9: break
            pi=new
        else: raise RuntimeError('planning')
    # Reconsider previously excluded pairs. Cap work deterministically, no claim
    # of local optimality. Positive advantage implies nondecreasing state value.
    moves=0
    tried=set()
    for _ in range(5):
        V=np.linalg.solve(pub.EYE-pub.G*T[pub.IDX,pi],R[pub.IDX,pi])
        adv=R+pub.G*(T@V)-V[:,None]
        mask=blocked & (adv>1e-8)
        for pair in tried: mask[pair]=False
        if not mask.any(): break
        s,a=np.unravel_index(np.where(mask,adv,-np.inf).argmax(),adv.shape)
        trial=pi.copy();trial[s]=a
        newpay=prices(model,trial,margin,initial_distribution)
        if newpay is None: tried.add((s,a))
        else:
            pi,pay=trial,newpay
            tried.clear()
            moves+=1
    return pi,pay,moves


def region(args):
    seed,margins=args
    rows=[]
    for cell in range(64):
        true,op,home=models(seed,cell)
        pi0=pub.planner(op)
        for margin in margins:
            pi,pay,moves=refine(op,pi0,margin)
            m=pub.reduce_model(home,pi)
            agents=YES.copy()
            for i in range(4):
                resp,_=pub.best(m,YES,pay,i)
                agents[pi==i+1]=resp[pi==i+1]
            stats=pub.audit(pub.reduce_model(true,pi),pay,agents)
            assert pay.max()<=CAP+1e-7
            rows.append([seed,cell,margin,*stats,moves,pay.max()])
    cols='seed cell margin welfare kWh paid objections max_gain learned_objections learned_gain refused moves max_pay'.split()
    frame=pd.DataFrame(rows,columns=cols)
    return frame.groupby(['seed','margin']).agg({**dict.fromkeys(['welfare','kWh','paid','objections','learned_objections','refused','moves'],'sum'),**dict.fromkeys(['max_gain','learned_gain','max_pay'],'max')}).reset_index()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--first',type=int,default=108)
    parser.add_argument('--last',type=int,default=119)
    parser.add_argument('--margins',nargs='+',type=int,default=list(range(7)))
    parser.add_argument('--out',default='cap_margin_sweep.csv')
    args=parser.parse_args()
    with ProcessPoolExecutor(6) as pool:
        results=list(pool.map(region,[(s,args.margins) for s in range(args.first,args.last+1)]))
    pd.concat(results).to_csv(Path(__file__).with_name(args.out),index=False)
