"""Two-player direct recommendation devices and independent deviation audit."""
from itertools import product
import numpy as np
from scipy.optimize import linprog,minimize
def gains(u):
    """Regret if a fixed action is used; for CE also mask by recommendation."""
    m,n,_=u.shape
    for i,k in enumerate((m,n)):
        for b in range(k):
            yield i,b,((u[b,:,i][None,:] if i==0 else u[:,b,i,None])-u[:,:,i]).ravel()
def matrix(u,kind,eps=0):
    if kind=='free':return np.empty((0,np.prod(u.shape[:2])))
    masks=np.indices(u.shape[:2]).reshape(2,-1)
    out=[]
    for i,b,g in gains(u):
        if kind=='CCE':out.append(g-eps)
        else:
            for a in range(u.shape[i]):
                if a!=b:out.append((masks[i]==a)*(g-eps))
    return np.array(out)
def audit(u,p):
    # Maximize over all signal-to-action maps by separability (incl. constants).
    dist=np.asarray(p).reshape(u.shape[:2])
    assert abs(dist.sum()-1)<1e-6 and dist.min()>=-1e-7
    cce=ce=conditional=0.
    for i in (0,1):
        a,b=(u[:,:,0],dist) if i==0 else (u[:,:,1].T,dist.T)
        z=b@a.T
        z=z-z.diagonal()[:,None]
        cce=max(cce,z.sum(0).max())
        ce=max(ce,z.max(1).sum())
        mass=b.sum(1)
        valid=mass>1e-8
        conditional=max(conditional,(z[valid].max(1)/mass[valid]).max())
        # Best single replacement for each signal can be selected independently.
    return np.maximum([cce,ce,conditional],0.)
def solve(u,kind,cost,extra=None,eps=0):
    G=matrix(u,kind,eps); k=np.prod(u.shape[:2])
    if extra is not None:G=np.vstack((G,extra))
    a=linprog(cost,A_ub=G,b_ub=np.zeros(len(G)),A_eq=np.ones((1,k)),b_eq=[1],method='highs',
              options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if a.status==2:return None
    assert a.success,a.message
    p=np.maximum(a.x,0);p/=p.sum()
    if kind!='free':assert audit(u,p)[int(kind=='CE')]<eps+1e-6
    return p
def fair(x):return 10*np.log1p(x[0])+np.log1p(x[1])
def neely(u,kind):
    # Conditional gradient, exact one-dimensional bisection. Works on CE faces.
    p=solve(u,kind,np.zeros(6)); v=u.reshape(6,2)
    for i in range(500):
        x=p@v; g=np.array([10,1])/(1+x)
        q=solve(u,kind,-v@g)
        diff=(q-p)@v
        if g@diff<1e-10:break
        l,r=0.,1.
        for _ in range(55):
            h=(l+r)/2
            if sum(diff*[10,1]/(1+x+h*diff))>0:l=h
            else:r=h
        p=p+(q-p)*l
    assert g@diff<1e-7
    return p
