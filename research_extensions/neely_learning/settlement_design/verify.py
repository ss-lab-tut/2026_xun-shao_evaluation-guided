"""Check the priority reduction against explicit post-settlement payment variables."""
from itertools import product
from math import comb
import numpy as np
from scipy.optimize import linprog
from split import solve
def direct(cost,discount,q):
    n=4;h=2; profiles=list(product(range(2),range(3),range(3)))
    # x[state,low,high], then unconditional expected cash, by outcome and type
    payments=[(j,l,hg,t) for j,(_,a,b) in enumerate(profiles)
              for l in range(a+1) for hg in range(b+1) for t in range(2) if (l,hg)[t]>0]
    m=len(profiles);dim=m+len(payments)
    dev=np.zeros((4,dim));eq=np.zeros((2,dim));obj=np.zeros(dim)
    budget={}
    for j,(s,a,b) in enumerate(profiles):
        D=(1,3)[s];eq[s,j]=1;obj[j]=a*1.5+b*cost
        z=[q,1-q] if s==0 else [1-q,q]
        for t,y in product(range(2),repeat=2):dev[2*t+y,j]=z[y]*(a,b)[t]*(1.5,cost)[t]
        for l,hg in product(range(a+1),range(b+1)):
            d=l+hg
            p=comb(a,l)*comb(b,hg)*(.9**d)*(.1**(a+b-d))
            obj[j]-=p*6*min(d,D)
            if not d:continue
            row=np.zeros(dim);row[j]=-p*4*min(d,D)*(1-discount if d<D else 1)
            budget[j,l,hg]=row
    for v,(j,l,hg,t) in enumerate(payments,start=m):
        budget[j,l,hg][v]=1
        s=profiles[j][0]
        for y in range(2):dev[2*t+y,v]=-(q if y==s else 1-q)
    A=np.vstack([dev,*budget.values()])
    sol=linprog(obj,A_ub=A,b_ub=np.zeros(len(A)),A_eq=eq,b_eq=[.5,.5],bounds=(0,None))
    assert sol.success
    return -sol.fun
errors=[]
for c,d,q in product([2,3.5,4],[0,.75,1],[.5,.75,1]):
    _,(rec,_,_,up)=solve(4,c,d,q,'opt')
    errors.append(abs(direct(c,d,q)-rec*up))
assert max(errors)<1e-8
print('independent payment LP, 27 checks, maximum welfare discrepancy',max(errors))
