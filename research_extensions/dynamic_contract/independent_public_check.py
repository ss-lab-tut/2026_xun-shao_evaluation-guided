"""Independently reconstruct and value a published policy on one cell per seed."""
from itertools import product
from pathlib import Path
import numpy as np
import pandas as pd
import public_update as impl

G=.95
BITS=np.array(list(product((0,1),repeat=4)))
STATES=list(product(range(4),range(2),range(16)))


def independently_value(h,r,j,price,hi,pi,pay,take):
    size=len(STATES)
    P=np.zeros((size,size))  # observed joint policy
    PF=np.zeros_like(P)      # always comply
    PD=np.zeros_like(P)      # refuse if called
    gross=np.zeros(size)
    rf=np.zeros((size,4))
    rd=np.zeros_like(rf)
    for s,(memory,z,x) in enumerate(STATES):
        a=pi[s]-1
        prior=[.5,hi,1-hi,.5][memory]
        for hidden,weight in enumerate((prior,1-prior)):
            prob=(hi if a%2==hidden else 1-hi) if a>=0 else 0.
            for ack,likelihood in [(0,1-prob),(1,prob)]:
                mass=weight*likelihood
                if mass==0: continue
                if memory: nxt=0
                elif a<0: nxt=3
                else: nxt=1+(a%2 if ack else 1-a%2)
                for follows in (False,True):
                    remaining=BITS[x].copy()
                    export=int(ack and follows)
                    if export: remaining[a]=0
                    full=r[z]+remaining*(1-h[z])*(1-r[z])
                    pr=np.prod(np.where(BITS,full,1-full),axis=1)
                    tr=mass*np.r_[(1-j[z])*pr,j[z]*pr]
                    dest=slice(nxt*32,nxt*32+32)
                    private=remaining*h[z]*price
                    welfare=private.sum()+export*((28,52)[z]-2)
                    if export: private[a]+=pay[s]-2
                    if follows:
                        PF[s,dest]+=tr
                        rf[s]+=mass*private
                    else:
                        PD[s,dest]+=tr
                        rd[s]+=mass*private
                    if follows==bool(take[s]):
                        P[s,dest]+=tr
                        gross[s]+=mass*welfare
    assert all(np.allclose(p.sum(1),1) for p in [P,PF,PD])
    # Contraction iteration, separate from the original policy iteration/flow solve.
    V=np.zeros((size,4)); W=V.copy(); U=np.zeros(size)
    chosen=pi[:,None]==np.arange(1,5)
    for _ in range(1200):
        f=rf+G*PF@V
        v1=np.where(chosen,np.maximum(f,rd+G*PD@V),f)
        w1=rf+G*PF@W
        u1=gross+G*P@U
        error=max(np.max(abs(v1-V)),np.max(abs(w1-W)),np.max(abs(u1-U)))
        V,W,U=v1,w1,u1
        if error<1e-11: break
    else: raise AssertionError('unconverged')
    gaps=(V-W).max(axis=0)
    return (1-G)*U[[15,31]].mean(),max(0,gaps.max()),sum(gaps>1e-7)


def main():
    ref=pd.read_csv(Path(__file__).with_name('public_cells.csv')).set_index(['seed','cell','hi','mode'])
    errors=[]
    for seed in range(96,108):
        cell=seed-96
        rng=np.random.default_rng([seed,cell])
        h=rng.uniform(.1,.35,(2,4)); h[1]+=.22
        r=rng.uniform(.32,.68,(2,4)); r[1]*=.35
        j=np.array([.24,.77]);params=h,r,np.full((2,4),.5),j
        price=rng.uniform(28,45,4)
        pB,pA=[impl.base.model(impl.base.estimates(rng,params),price) for _ in range(2)]
        for hi in (.5,.85):
            for mode in ('fixed','update','flat35','flat45','oracle'):
                design=impl.extend(impl.base.model(params,price) if mode=='oracle' else pB,hi,mode!='fixed')
                pi=impl.planner(design)
                pay=np.full(128,float(mode[4:])) if mode.startswith('flat') else impl.tariff(impl.reduce_model(design,pi),6)
                learner=impl.reduce_model(impl.extend(pA,hi,True),pi)
                take=np.ones(128,bool)
                if mode!='oracle':
                    for i in range(4):
                        response,_=impl.best(learner,np.ones(128,bool),pay,i)
                        take[pi==i+1]=response[pi==i+1]
                w,g,n=independently_value(h,r,j,price,hi,pi,pay,take)
                prev=ref.loc[(seed,cell,hi,mode)]
                assert n==prev.obedience_count
                errors.append((abs(w-prev.welfare),abs(g-prev.obedience_gap)))
    maxima=np.max(errors,axis=0)
    print('cases, max welfare and obedience-gap errors:',len(errors),maxima)
    assert max(maxima)<1e-7

if __name__=='__main__': main()
