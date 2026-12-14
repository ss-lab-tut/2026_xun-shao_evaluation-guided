"""Sendai two-home benchmark. x,z states, public iid y, private x."""
import numpy as np
from functools import lru_cache
from itertools import product
def solve(q,py=.5,up=.2,down=.35):
    # q: probability of selecting non-generating home when generation differs
    P=np.array([[1-up,up],[down,1-down]])
    U=np.zeros(4); T=np.zeros((4,4)); actions=[]
    for x,z,y in product(range(2),repeat=3):
        s=x*2+z
        prob=z*((py*.5+(1-py)*(1-q)) if y else ((1-py)*.5+py*q))
        for m in range(2):
            w=(py if y else 1-py)*(prob if m else 1-prob)
            if w<1e-14:continue
            def step(a):
                count=z-m+a
                cash=( (1+1.6*z)-.15*count-(.1 if x else 1.4) if a else .35)-.125*count**2
                tr=np.zeros(4); nxt=int(not a and (x or y))
                tr[2*nxt:2*nxt+2]=P[z]
                return cash,tr
            r,t=step(m); d,b=step(1-m)
            T[s]+=w*t;U[s]+=w*r; actions.append((d-r,b-t))
    V=np.linalg.solve(np.eye(4)-.95*T,U)
    M=T.T-np.eye(4);M[-1]=1
    stat=np.linalg.solve(M,[0,0,0,1])
    return 2*stat@U,max(0,max(d+.95*b@V for d,b in actions))
if __name__=='__main__':
    for q in [0,.5,.75,1]: print(q,solve(q))
