"""Original permanent-exclusion baseline; use cap_refinement.py for LP-first repair."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import public_update as pub

MARGIN = 6.
CAP = 35.
YES = np.ones(pub.N, bool)


def design(model, initial, original_pay, mode, cap, margin=MARGIN):
    pi = initial.copy()
    pay = original_pay.copy()
    blocked = np.zeros_like(model[-1], dtype=bool)
    yes, _, miss, _, welfare, q = model
    kernel = miss + q[:,:,None]*(yes-miss)
    reward = welfare[:,:1] + q*(welfare-welfare[:,:1])
    for steps in range(pub.N*4+1):
        bad = (pi!=0) & (pay>cap+1e-9)
        if not bad.any():
            return pi,np.minimum(pay,cap),steps
        if mode=='hold':
            pi[bad]=0
        else:
            blocked[pub.IDX[bad],pi[bad]]=True
            valid = ((q>0) | (pub.A==0)) & ~blocked
            # Re-optimize long-run welfare on the remaining state/action pairs.
            pi[bad]=0
            for _ in range(80):
                v=np.linalg.solve(pub.EYE-pub.G*kernel[pub.IDX,pi],reward[pub.IDX,pi])
                values=np.where(valid,reward+pub.G*(kernel@v),-np.inf)
                new=values.argmax(1)
                if np.max(values[pub.IDX,new]-values[pub.IDX,pi])<1e-9:
                    break
                pi=new
            else:
                raise RuntimeError('restricted planning failed')
        pay=pub.tariff(pub.reduce_model(model,pi),margin)
    raise RuntimeError('repair failed')


def models(seed,cell):
    rng=np.random.default_rng([seed,cell])
    h=rng.uniform(.1,.35,(2,4)); h[1]+=.22
    r=rng.uniform(.32,.68,(2,4)); r[1]*=.35
    params=(h,r,np.full((2,4),.5),np.array([.24,.77]))
    price=rng.uniform(28,45,4)
    return [pub.extend(pub.base.model(p,price),.85,True) for p in
            (params,pub.base.estimates(rng,params),pub.base.estimates(rng,params))]


def region(seed):
    rows=[]
    for cell in range(64):
        truth,operator,home=models(seed,cell)
        original=pub.planner(operator)
        pay0=pub.tariff(pub.reduce_model(operator,original),MARGIN)
        for mode in ('reference','flat','clip','hold','reroute'):
            pi=original.copy()
            iterations=0
            if mode in ('hold','reroute'):
                pi,pay,iterations=design(operator,pi,pay0,mode,CAP)
            elif mode=='flat':
                pay=np.full(pub.N,CAP)
            else:
                pay=pay0 if mode=='reference' else np.minimum(pay0,CAP)
            assert mode=='reference' or pay.max()<=CAP+1e-8
            estimated=pub.reduce_model(home,pi)
            agents=YES.copy()
            for i in range(4):
                best,_=pub.best(estimated,YES,pay,i)
                agents[pi==i+1]=best[pi==i+1]
            m=pub.reduce_model(truth,pi)
            stats=pub.audit(m,pay,agents)
            mu=np.zeros(pub.N); mu[[15,31]]=.5
            occ=np.linalg.solve((pub.EYE-pub.G*pub.chain(m,agents)).T,(1-pub.G)*mu)
            another=(pi!=original)&(pi>0)&(original>0)
            idle=(pi==0)&(original>0)
            rows.append([seed,cell,mode,*stats,occ@another,occ@idle,
                         int(another.sum()),int(idle.sum()),iterations,pay.max(),
                         int((pay0>CAP+1e-9).sum())])
    return rows


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool,Path(__file__).with_name('cap_cells.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('seed cell mode welfare kWh paid objection max_gain learned_objection learned_gain refused swap_days idle_days swap_states idle_states iterations max_pay binding_states'.split())
        for rows in pool.map(region,range(96,120)):
            w.writerows(rows)
