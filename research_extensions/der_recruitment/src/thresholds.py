"""Simple two-split control. Train one one-dimensional threshold per wave."""
import numpy as np

def fit_stumps(c,x2,x3):
    # Find the best coordinate + cut in each block. Try both block orders
    # and all four constant starting actions. Ties follow loop order.
    z=c[:,:,0]
    n=len(z)
    idx=np.arange(n)
    vectors=[x2,x3]
    def cuts(x):
        for j in range(x.shape[1]):
            raw=np.unique(x[:,j])
            grid=raw if raw.size<=32 else np.unique(np.quantile(x[:,j],np.linspace(0,1,33)))
            for f in grid:
                for s in [1,-1]:
                    yield (j,f,s)
    desc=[[(0,1,1),(0,1,-1),*cuts(x)] for x in vectors]
    masks=[np.array([pick(x,q) for q in qs],dtype=float) for x,qs in zip(vectors,desc)]
    best=np.inf
    for order in [[0,1],[1,0]]:
        for i in [0,1]:
            for j in [0,1]:
                k=[i,j]
                for _ in range(3):
                    for side in order:
                        prev=1-side
                        base=(2 if prev==0 else 1)*masks[prev][k[prev]].astype(int)
                        diff=z[idx,base+(2 if side==0 else 1)]-z[idx,base]
                        k[side]=int(np.argmin(masks[side]@diff))
                loss=z[idx,(2*masks[0][k[0]]+masks[1][k[1]]).astype(int)].sum()
                if loss<best:
                    best=loss
                    winner=[desc[u][k[u]] for u in [0,1]]
    return winner

def pick(x,spec):
    j,c,sgn=spec
    return (x[:,0]>0)&((x[:,j]>=c) if sgn==1 else (x[:,j]<c))
