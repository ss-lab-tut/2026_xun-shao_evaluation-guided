"""Contract-time declaration with post-request opt-out. One jointly chosen lottery per report and public state."""
from functools import lru_cache
from itertools import product
from scipy.optimize import linprog
from scipy.sparse import block_diag,csr_matrix,hstack,vstack
from scipy.stats import binom
import numpy as np
from eps_model import endpoint
@lru_cache(maxsize=12)
def data(n,c,cut,r):
    sides=[];objs=[];ups=[];eq=[];co=[];pr=csr_matrix(binom.pmf(np.arange(n),n-1,.5)[None,:])
    for D in (n//4,3*n//4):
        A,W,E,wt,H=endpoint(n,c,cut,D,r)
        rows={};j=0
        for z in range(n+1):
            for t in (0,1):
                if (n-z,z)[t]:rows[z,t]=j;j+=2
        b=[]
        for t in (0,1):
            ids=[rows[j+t,t] for j in range(n)]
            ir=pr@A[ids];mis=pr@A[np.asarray(ids)+1]-ir
            b.append((ir,mis))
        co.append(b);eq.append(E);objs.append(.5*wt[H]*W);ups.append((H,wt,W))
    ir=block_diag([vstack([a for a,_ in b]) for b in co])
    ic=vstack([hstack([.5*(co[s][t][0]+flag*co[s][t][1]) for s,flag in enumerate(flags)]) for t in (0,1) for flags in product((0,1),repeat=2)])
    return vstack([ir,ic],format='csr'),np.concatenate(objs),block_diag(eq,format='csr'),ups
@lru_cache(maxsize=3000)
def design(n,c,cut,e,lo,hi,eps):
    A,o,E,_=data(n,c,cut,0);B,v,*_=data(n,c,cut,1)
    M=vstack([(1-r)*A+r*B for r in sorted(set([lo,hi]))],format='csr')
    sol=linprog(-((1-e)*o+e*v),A_ub=M,b_ub=np.full(M.shape[0],eps),A_eq=E,b_eq=np.ones(E.shape[0]),method='highs',options={'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
    if not sol.success:raise RuntimeError(sol.message)
    idx=np.flatnonzero(sol.x>1e-12)
    return idx,sol.x[idx]
def assess(n,c,cut,e,lo,hi,r,priv,eps):
    idx,x=design(n,c,cut,e,lo,hi,eps)
    A,o,E,ups=data(n,c,cut,0);B,v,_,vs=data(n,c,cut,1)
    upper=0
    for (H,wt,W),(_,_,V) in zip(ups,vs):
        w=(1-r)*W+r*V
        upper+=.5*sum(wt[z]*max(w[H==z]) for z in range(n+1))
    return ((1-r)*o[idx]+r*v[idx])@x,upper,max(0,((1-r)*(A[:,idx]@x)+r*(B[:,idx]@x)).max())
