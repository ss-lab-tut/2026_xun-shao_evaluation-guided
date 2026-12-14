"""Exactly-three scheduler: mix uniform with non-generating-first, ties uniform."""
import numpy as np
from itertools import product
from math import comb
def model(alpha,g,cap):
    d=[.05,.15][g];py=[.6,.4][g];P=np.array([[.8,.2],[.35,.65]])
    sell=[]
    for y in [0,1]:
        pr=0
        for l in range(5-int(g==0)):
            for h in range(5-int(g==1)):
                nl=4-int(g==0);nh=7-nl
                p=comb(nl,l)*.6**l*.4**(nl-l)*comb(nh,h)*.4**h*.6**(nh-h)
                n0=8-l-h-y
                pr+=p*(max(0,3-n0)/(8-n0) if y else min(1,3/n0))
        sell.append(alpha*pr+(1-alpha)*3/8)
    T=np.zeros((4,4));u=np.zeros(4);delta=[]
    def cash(x,z,a,b):
        C=a+b
        return ((1+1.6*z-.3*C/8-(d if x else 1.4)) if a else .35)-.5*(C/8)**2
    for x,z,y,m in product(range(2),repeat=4):
        prob=z*sell[y];wt=(py if y else 1-py)*(prob if m else 1-prob)
        if wt==0:continue
        s=2*x+z; nx=int(not m and (x or y)); nxt=int(m and (x or y));b=3*z-m
        T[s,2*nx:2*nx+2]+=wt*P[z];u[s]+=wt*cash(x,z,m,b)
        delta.append((cash(x,z,1-m,b)-cash(x,z,m,b),nx,nxt,z))
    M=T.T-np.eye(4);M[-1]=1
    mass=np.linalg.solve(M,[0,0,0,1]);V=np.linalg.solve(np.eye(4)-.95*T,u).reshape(2,2)
    pstar=max(dr+.95*(V[nxt]-V[nx])@P[z] for dr,nx,nxt,z in delta)
    ref=mass@u
    cond=mass.reshape(2,2);cond/=cond.sum(axis=0)
    table=np.zeros((2,2,2,2,8,5))
    for z,y,m,a,b in product(range(2),range(2),range(2),range(2),range(8)):
        for x in range(2):
            gain=[]
            for alt in (0,1):
                nx=int(not alt and (x or y))
                gain.append(cash(x,z,alt,b)-cap*(alt!=m)+.95*V[nx]@P[z])
            table[z,y,m,a,b,0]+=cond[x,z]*cash(x,z,a,b)
            table[z,y,m,a,b,1+2*x+m]=cond[x,z]*(gain[1-a]-gain[a])
    return ref,pstar,table,np.array(sell)
if __name__=='__main__':
    for alpha in [0,.5,1]:
        print(alpha,[(w,p) for w,p,*_ in [model(alpha,g,1) for g in (0,1)]])
    import csv
    with open('eight.bin','wb') as f,open('eight_reference.csv','w') as out:
        wr=csv.writer(out);wr.writerow(['cap','arm','W','pstar'])
        for cap in [1.66,1.8]:
            for j in range(11):
                v=[model(j/10,g,cap) for g in (0,1)]
                W=4*sum(x[0] for x in v);p=max(x[1] for x in v)
                wr.writerow([cap,j,W,p])
                for g in (0,1):
                    np.r_[v[g][3],v[g][2].ravel()].astype('d').tofile(f)
                np.array([W,p]).tofile(f)
