"""Exact stationary direct-signal CE benchmark with known distribution and literal best responses."""
import math
from itertools import product
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.stats import binom
def solve(n,noisy):
 p=.9 if noisy else 1.
 cost=np.linspace(2,2.5,n)
 a=np.array([[(j>>i)&1 for i in range(n)] for j in range(1<<n)])
 count=a.sum(1); S=len(a)
 base=np.zeros((2,S));met=np.zeros_like(base)
 for s,k in product(range(2),range(n+1)):
  d=np.arange(k+1);mass=binom.pmf(d,k,p)
  v=4*d/n+3*(d==n) if s else 5*np.minimum(d,n//2)/(n//2)
  base[s,count==k]=mass@v
  met[s,count==k]=mass@(d>=(n if s else n//2))
 u=3+base[:,:,None]-cost*a
 constraints=[]
 for i,m in product(range(n),range(2)):
  other=np.arange(S)^(1<<i)
  constraints.append(((u[:,other,i]-u[:,:,i])*(a[:,i]==m)).ravel())
 eq=np.repeat(np.eye(2),S,axis=1)
 sol=linprog(-met.ravel(),A_ub=constraints,b_ub=np.zeros(2*n),A_eq=eq,b_eq=[.5,.5],bounds=(0,None),method='highs')
 assert sol.success and np.max(np.array(constraints)@sol.x)<1e-7
 return [n,noisy,-sol.fun,met.max(1).mean(),2*sol.x.reshape(2,-1)[1]@met[1]]
pd.DataFrame([solve(n,b) for n,b in product([2,4,8],range(2))],columns='homes noise ce_max_service physical_max high_at_one_optimum'.split()).to_csv('oracle.csv',index=False)
