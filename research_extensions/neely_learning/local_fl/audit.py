import numpy as np
import pandas as pd

def table(game):
    if game==0: return np.array([[[2,50],[5,1],[4,2],[2,4],[3,3],[5,0]]],float)
    out=np.empty((2,4,2))
    for s in range(2):
        for a in range(4):
            x,y=divmod(a,2)
            b=(7 if x+y==2 else 2*(x+y)) if s else 5*min(1,x+y)
            out[s,a]=3+b-np.array([2*x,2.5*y])
    return out

def metrics(g):
    game=g.game.iloc[0];u=table(game)
    s,m,a=(g[col].to_numpy() for col in ['state','message','action'])
    p=g['count'].to_numpy()/g['count'].sum()
    av=p@u[s,a]; signal=[]; coarse=[]; ce=[]; follow=[]; obedience=[]
    for i,n in enumerate([u.shape[1]//2,2]):
        rec=m//2 if i==0 else m%2
        act=a//2 if i==0 else a%2
        alt=np.array([u[s,k*2+a%2 if i==0 else a//2*2+k,i] for k in range(n)])
        gains=(alt-u[s,a,i])*p
        def conditional(labels):
            return sum(gains[:,labels==k].sum(1).max() for k in range(n))
        signal.append(max(0,conditional(rec)))
        ce.append(max(0,conditional(act)))
        coarse.append(max(0,gains.sum(1).max()))
        obedience.append(sum(((alt[:,rec==k]-alt[k,rec==k])*p[rec==k]).sum(1).max() for k in range(n)))
        follow.append(p@(act==rec))
    return [av[0],av[1],np.dot([1 if game else 10,1],np.log1p(av)),np.mean(follow),max(coarse),max(ce),max(signal),max(obedience)]

