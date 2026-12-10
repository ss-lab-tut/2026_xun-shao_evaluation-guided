"""Separate cash-variable formulation for aggregate expected transfers."""
from itertools import product
from math import comb
import numpy as np
import pandas as pd
from scipy.stats import binom
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

def cash_lp(n,high,cut,D,private,margin=0):
    c=[1.5,high]
    profiles=np.array([(z,l,h) for z in range(n+1) for l,h in product(range(n-z+1),range(z+1))])
    H,l,h=profiles.T; k=l+h;d=np.arange(n+1)
    E=binom.pmf(d,np.arange(n+1)[:,None],.9)
    R=E@(4*np.minimum(d,D)*np.where(d<D,1-cut,1))
    W=E@(6*np.minimum(d,D))
    m=len(H);nvar=m+2*(n+1)
    welfare=W[k]-l*c[0]-h*c[1]
    coef=np.zeros(nvar);coef[:m]=welfare*np.array([comb(n,int(z))/2**n for z in H])
    A=[];b=[];Q=[]
    def cash(z,t):return m+2*z+t
    def util(z,r,t):
        a=np.zeros(nvar);count=(n-z,z)[r]
        a[cash(z,r)]=1/count
        a[:m]=-c[t]*(l,h)[r]*(H==z)/count
        return a
    for z in range(n+1):
        select=(H==z)
        norm=np.zeros(nvar);norm[:m]=select;Q.append(norm)
        for group,cap in [([0],R[k]-.1**l*R[h]),([1],R[k]-.1**h*R[l]),([0,1],R[k])]:
            a=np.zeros(nvar);a[[cash(z,t) for t in group]]=1;a[:m]=-select.astype(float)*cap
            A.append(a);b.append(0.)
        for t in range(2):
            if (n-z,z)[t]:
                truth=util(z,t,t);extra=margin if (n,D,z)==(4,3,2) else 0
                A.append(-truth);b.append(-extra)
                if private:A.append(util(z+1-2*t,1-t,t)-truth);b.append(-extra)
    sol=linprog(-coef,A_ub=csr_matrix(A),b_ub=b,A_eq=csr_matrix(Q),b_eq=np.ones(n+1),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    assert sol.success
    return -sol.fun,np.bincount(H,sol.x[:m]*welfare)
if __name__=='__main__':
    grid=pd.read_csv('sweep.csv');worst=0
    for row in grid.itertuples():
        for priv,key in [(True,'declared'),(False,'known')]:
            v=sum(cash_lp(row.homes,row.high,row.discount,D,priv)[0] for D in (row.homes//4,3*row.homes//4))/2
            worst=max(worst,abs(v-getattr(row,key)))
    assert worst<1e-7
    print('max discrepancy in 150 aggregate objectives',worst)
    for margin in [0,.1]:
        print('large shortage H=0..4',margin,cash_lp(4,3.5,.75,3,True,margin))
