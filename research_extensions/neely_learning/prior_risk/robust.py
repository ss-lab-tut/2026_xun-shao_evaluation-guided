"""Bernstein certificate on the entire prior interval, affine common-shock uncertainty."""
from itertools import product
from functools import lru_cache
from scipy.stats import binom
from scipy.sparse import csr_matrix,hstack,vstack,block_diag
from scipy.optimize import linprog
import numpy as np
import pandas as pd
from eps_model import endpoint

def bern(n,lo,hi):
    m=n-1
    return [np.convolve(binom.pmf(np.arange(k+1),k,hi),binom.pmf(np.arange(m-k+1),m-k,lo)) for k in range(n)]

def design(n,c,cut,mode):
    P=np.array([binom.pmf(np.arange(n),n-1,.5)]) if mode=='rho' else np.array(sum([bern(n,l,l+.1) for l in [.3,.4,.5,.6]],[]))
    if mode in ('prior_grid','both_grid'):
        P=np.array([binom.pmf(np.arange(n),n-1,p) for p in np.linspace(.3,.7,9)])
    ends=[0] if mode.startswith('prior') else [0,1]
    @lru_cache(None)
    def groups(end):
        blocks=[];areas=[];objs=[];eq=[]
        for D in (n//4,3*n//4):
            A,W,E,weights,H=endpoint(n,c,cut,D,end);eq.append(E)
            objs.append(.5*weights[H]*W);areas.append((H,W))
            loc={};j=0
            for z in range(n+1):
                for t in (0,1):
                    if (n-z,z)[t]:loc[z,t]=j;j+=2
            pair=[]
            for t in (0,1):
                ids=np.array([loc[i+t,t] for i in range(n)])
                pair.append((A[ids],A[ids+1]-A[ids]))
            blocks.append(pair)
        coeff=[]
        for t in (0,1):
            for s in (0,1):
                term=blocks[s][t][0]
                coeff.append(hstack([term if j==s else term*0 for j in (0,1)]))
            for flags in product((0,1),repeat=2):
                coeff.append(hstack([.5*(blocks[s][t][0]+flags[s]*blocks[s][t][1]) for s in (0,1)]))
        return [a.tocsr() for a in coeff],np.concatenate(objs),block_diag(eq,format='csr'),areas
    base,obj,E,areas=groups(0)
    efit=0 if mode.startswith('prior') else .41
    obj=(1-efit)*obj+efit*groups(1)[1]
    cuts=[];seen=set(); states=[(e,i,a) for e in ends for i,a in enumerate(groups(e)[0])]
    for it in range(300):
        M=vstack(cuts,format='csr') if cuts else None
        sol=linprog(-obj,A_ub=M,b_ub=np.zeros(len(cuts)) if cuts else None,A_eq=E,b_eq=np.ones(E.shape[0]),bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
        assert sol.success,sol.message
        worst=0.
        for e,i,a in states:
            gains=P@(a@sol.x);worst=max(worst,gains.max())
            for j in np.argsort(gains)[-3:]:
                key=e,i,j
                if gains[j]>2e-8 and key not in seen:
                    seen.add(key);cuts.append(csr_matrix(P[j][None,:])@a)
        if worst<=2e-8:break
    assert worst<=2e-8,(it,worst)
    rows=[]
    for pi,rho in product([.3,.5,.7],[0.,.41,1.]):
        w=binom.pmf(np.arange(n+1),n,pi);pr=binom.pmf(np.arange(n),n-1,pi)
        W=upper=0
        for ((H,v),(_,v1),x) in zip(areas,groups(1)[3],np.array_split(sol.x,2)):
            value=(1-rho)*v+rho*v1
            W+=.5*(w[H]*value)@x;upper+=.5*sum(w[k]*max(value[H==k]) for k in range(n+1))
        g=max([0]+[pr@(((1-rho)*a+rho*b)@sol.x) for a,b in zip(base,groups(1)[0])])
        rows.append([n,c,cut,mode,pi,rho,W,100*W/upper,g,worst])
    return rows
if __name__=='__main__':
    rows=[]
    for n,c,cut in [(4,3.5,.75),(16,3.5,.75),(16,4.,1.)]:
        for mode in ['prior','rho','both']:
            rows+=design(n,c,cut,mode)
    pd.DataFrame(rows,columns='n cost cut mode pi rho welfare recovery gain certificate_max'.split()).to_csv('robust.csv',index=False)
