"""Conditional on the public weather state, PV indicators are independent."""
import json,itertools,sys
import numpy as np,pandas as pd
from scipy.stats import binom
from scipy.linalg import solve
from functools import lru_cache
from pathlib import Path
cal=json.loads(Path('fit.json').read_text())
p=np.array([cal['y'][g]['p'] for g in 'LH'])
corr=np.array([cal['y'][g]['mean_pairwise_corr'] for g in 'LH'])
pz=np.array(cal['P_Z']); price=[1.,cal['price_ratio']]
weather_mass=np.array([p[1],p[0]-p[1],1-p[0]])
def inputs(correlated):
    b=np.sqrt(corr)*correlated
    gen=p*(1-b)+np.array([[1,1],[1,0],[0,0]])*b
    T=np.kron(cal['persist']*correlated*np.eye(3)+(1-cal['persist']*correlated)*np.tile(weather_mass,(3,1)),pz)
    return gen,T
def solver(n,quota,alpha,g,correlated,conditional=None):
    gen,T=inputs(correlated);size=n//2;k=3*n//8
    reward=np.zeros(12);K=np.zeros((12,12));dev=[]; qs=[]
    d=(.05,.15)[g]
    for w in range(3):
        py=gen[w,g];mass=binom.pmf(np.arange(size),size-1,py); other=np.arange(size)
        chance=[]
        for y in (0,1):
            zeros=size-other-y
            first=(np.maximum(0,quota-zeros)/np.maximum(1,size-zeros) if y else np.minimum(1,quota/np.maximum(1,zeros)))
            chance.append((1-alpha)*quota/size+alpha*mass@first)
        if conditional is not None:chance=conditional[w]
        qs.append(chance)
        for x,z,y,m in itertools.product(range(2),repeat=4):
            s=6*x+2*w+z;e=2*w+z
            u=z*chance[y];weight=(py if y else 1-py)*(u if m else 1-u)
            if z==0 and m==1:continue
            def step(a):
                C=(k*z-m+a)/n
                r=(price[z]-.3*C-(d if x else 1.4) if a else .35)-.5*C*C
                dest=np.zeros(12);nx=int(not a and (x or y));dest[6*nx:6*nx+6]=T[e]
                return r,dest
            r,t=step(m);rr,tt=step(1-m)
            K[s]+=weight*t;reward[s]+=weight*r;dev.append((rr-r,tt-t))
    v=solve(np.eye(12)-.95*K,reward)
    M=K.T-np.eye(12);M[-1]=1;station=solve(M,[0]*11+[1])
    return station@reward,max(dr+.95*dt@v for dr,dt in dev),np.array(qs),v,station
def menu(n,cor):
    k=n*3//8
    rows=[]
    for frac in [.25,.375,.5,.625,.75]:
        l=round(k*frac)
        for a in [0,.5,1.]:
            r=[solver(n,slots,a,g,cor) for g,slots in enumerate([l,k-l])]
            rows.append((n,cor,len(rows),l,a,sum(v[0] for v in r)*n/2,max(v[1] for v in r)))
    return rows
if __name__=='__main__':
    rows=[r for n in (32,128,256) for cor in (0,1) for r in menu(n,cor)]
    z=pd.DataFrame(rows,columns='N weather arm quota alpha W pstar'.split());z.to_csv('rules.csv',index=False)
    print(z.groupby(['N','weather']).agg({'pstar':['min','max'],'W':['min','max']}))
