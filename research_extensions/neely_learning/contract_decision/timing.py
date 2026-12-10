"""Compare information structures with identical cash limits; two public shortage states."""
import numpy as np
import pandas as pd
from itertools import product
from scipy.sparse import csr_matrix,block_diag,hstack,vstack
from scipy.optimize import linprog
from scipy.stats import binom
from functools import lru_cache

@lru_cache(maxsize=2)
def profiles(n):
    H,l,h=np.array([(z,a,b) for z in range(n+1) for a,b in product(range(n-z+1),range(z+1))]).T
    return H,l,h

def problem(n,c,cut,D):
    H,l,h=profiles(n);k=l+h;m=len(k);types=np.arange(n+1)
    S=csr_matrix((np.ones(m),(H,np.arange(m))),shape=(n+1,m))
    zero=csr_matrix((n+1,2*(n+1)))
    norm=hstack((S,zero))
    d=types;pm=binom.pmf(d,np.arange(n+1)[:,None],.9)
    R=pm@(4*np.minimum(d,D)*np.where(d<D,1-cut,1))
    value=(pm@(6*np.minimum(d,D)))[k]-l*1.5-h*c
    prior=binom.pmf(types,n,.5)
    upper=sum(prior[z]*value[H==z].max() for z in types)
    objective=np.r_[prior[H]*value,np.zeros(2*(n+1))]
    budgets=[]
    for allow,cap in [([0],R[k]-.1**l*R[h]),([1],R[k]-.1**h*R[l]),([0,1],R[k])]:
        transfer=csr_matrix((np.ones(len(types)*len(allow)),(np.repeat(types,len(allow)),(2*types[:,None]+allow).ravel())),shape=zero.shape)
        budgets.append(hstack((-S.multiply(cap),transfer)))
    cash=[];ref=[];lies=[]
    for t in (0,1):
        cup=(1.5,c)[t]
        def subtotal(r):
            counts=(n-types if r==0 else types)
            den=np.where(counts,counts,1)
            pay=csr_matrix((1/den,(types,2*types+r)),shape=zero.shape)
            mat=hstack((-S.multiply((l,h)[r]*cup).multiply((1/den)[:,None]),pay)).tocsr()
            return mat[r:r+n]
        u=subtotal(t);v=subtotal(1-t)
        ref.append(-u);lies.append(v-u)
        weights=csr_matrix(binom.pmf(np.arange(n),n-1,.5)[None,:])
        cash.append((weights@u,weights@v))
    return norm,vstack(budgets),objective,upper,vstack(ref),vstack(lies),cash

def calculate(n,c,cut):
    cases=[problem(n,c,cut,D) for D in (n//4,3*n//4)]
    eq=block_diag([v[0] for v in cases]);bud=block_diag([v[1] for v in cases])
    obj=np.concatenate([v[2] for v in cases])*.5; upper=sum(v[3] for v in cases)*.5
    strongIR=block_diag([v[4] for v in cases]);strongIC=block_diag([v[5] for v in cases])
    weakIR=block_diag([vstack([-a for a,b in v[6]]) for v in cases])
    weakIC=block_diag([vstack([b-a for a,b in v[6]]) for v in cases])
    before=[]
    for t in (0,1):
        for accept in product((0,1),repeat=2):
            before.append(hstack([.5*(flag*case[6][t][1]-case[6][t][0]) for case,flag in zip(cases,accept)]))
    out=[n,c,cut,upper]
    for controls in ([strongIR],[strongIR,strongIC],[weakIR],[weakIR,weakIC],[weakIR,vstack(before)]):
        A=vstack([bud,*controls],format='csr')
        sol=linprog(-obj,A_ub=A,b_ub=np.zeros(A.shape[0]),A_eq=eq,b_eq=np.ones(eq.shape[0]),method='highs',options={'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
        assert sol.success,sol.message
        assert (A@sol.x).max()<2e-7
        out.append(-sol.fun)
    return out
if __name__=='__main__':
    rows=[calculate(n,c,d) for n,c,d in product([4,8,16,32],[2,2.5,3,3.5,4],[0,.25,.5,.75,1])]
    pd.DataFrame(rows,columns='n cost discount upper known_strong old known_interim after before'.split()).to_csv('timing.csv',index=False)
