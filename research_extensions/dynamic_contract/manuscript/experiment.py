"""Paired informative-link panels and a no-information control; see the manuscript."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import public_update as pub
from cap_refinement import refine
from capped_dispatch import YES


def risk_margin(params,price,seed,cell):
    """Bootstrap the isolated marginal value of keeping one usable AC kWh."""
    rng=np.random.default_rng([7001,seed,cell])
    h,r,_,j=params
    M=pub.base.M
    hb=(1+rng.binomial(M,h,(64,2,4)))/(M+2)
    rb=(1+rng.binomial(M,r,(64,2,4)))/(M+2)
    jb=(1+rng.binomial(M,j,(64,2)))/(M+2)
    transition=np.stack([1-jb,jb],axis=-1)
    survival=((1-hb)*(1-rb)).transpose(0,2,1)
    basis=np.eye(2)-pub.G*survival[:,:,:,None]*transition[:,None,:,:]
    value=np.linalg.solve(basis,(hb*price).transpose(0,2,1)[...,None])[...,0]
    sd=value.std(axis=0,ddof=1).T
    by_state=np.clip(5*sd,4.,6.)[np.tile(pub.base.Z,4)]
    return np.column_stack([np.zeros(pub.N),by_state])


def region(task):
    seed,hi=task
    rows=[]
    for cell in range(64):
        rng=np.random.default_rng([seed,cell])
        h=rng.uniform(.1,.35,(2,4));h[1]+=.22
        r=rng.uniform(.32,.68,(2,4));r[1]*=.35
        params=h,r,np.full((2,4),.5),np.array([.24,.77])
        price=rng.uniform(28,45,4)
        op,home=[pub.base.estimates(rng,params) for _ in range(2)]
        true=pub.extend(pub.base.model(params,price),hi,True)
        operator=pub.base.model(op,price)
        learner=pub.extend(pub.base.model(home,price),hi,True)
        risk=risk_margin(op,price,seed,cell)
        shuffled=risk.copy()
        shuffled[:,1:]=risk[:,1:][:,np.random.default_rng([29,seed,cell]).permutation(4)]
        if seed<168:
            methods=('fixed5','update5','risk','flat35','upper')
        else:
            methods=('update4','update5','risk','cell_mean','shuffled','upper')
        for name in methods:
            design=true if name=='upper' else pub.extend(operator,hi,name!='fixed5')
            pi=pub.planner(design)
            if name=='upper':
                tariff=pub.tariff(pub.reduce_model(design,pi),6)
            elif name=='flat35': tariff=np.full(pub.N,35.)
            else:
                margin={'risk':risk,'shuffled':shuffled,'cell_mean':risk[:,1:].mean(),'update4':4.}.get(name,5.)
                pi,tariff,_=refine(design,pi,margin)
            agents=YES.copy()
            m=pub.reduce_model(learner,pi)
            if name!='upper':
                assert tariff.max()<=35+1e-7
                for i in range(4):
                    best,_=pub.best(m,YES,tariff,i)
                    agents[pi==i+1]=best[pi==i+1]
            stat=pub.audit(pub.reduce_model(true,pi),tariff,agents)
            rows.append([name,*stat])
    df=pd.DataFrame(rows,columns='method welfare kWh payout objections max_gain learned learned_gain refused'.split())
    out=df.groupby('method').agg({k:('max' if k.endswith('gain') else 'sum') for k in df.columns[1:]}).reset_index()
    out['seed']=seed
    out['hi']=hi
    return out


if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        pd.concat(list(pool.map(region,[(s,.85) for s in range(144,192)]+[(s,.5) for s in range(144,156)]))).to_csv(Path(__file__).with_name('regions.csv'),index=False)
