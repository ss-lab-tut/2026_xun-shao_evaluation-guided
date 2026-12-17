import numpy as np
from scipy.optimize import linear_sum_assignment

def assign(scores, high):
    """Maximum-weight integral assignment for a fixed number of high offers."""
    n=len(scores); k=96
    if high==0:
        return np.argsort(-scores[:,0],kind='stable')[:k],np.zeros(k,bool)
    h=np.arange(k)<high
    _,ids=linear_sum_assignment(-scores[:,h.astype(int)].T)
    return ids,h

class Actor:
    """Direct offline policy gradient. Actions are idle, ordinary, priority.
    Optimize expected delivered energy of the constrained soft policy against logged DR rewards."""
    def __init__(self):
        r=np.random.default_rng(419)
        self.proj=r.normal(0,.65,(8,12))
        self.bias=r.normal(0,.45,12)
        self.theta=np.zeros((20,2))
        self.days=[]
    def features(self,x):
        z=np.clip((x-np.array([2,6,6,.5,0,0,0,3]))/np.array([1.5,5,4,.28,1,2,.5,3]),-3,3)
        return np.column_stack([z,np.tanh(z@self.proj+self.bias)])
    def fit(self,budget_only=False):
        # Full deterministic recent samples, no validation or use of test outcomes.
        hist=self.days[-70::2]
        if len(hist)<7:return
        x,p,r=(np.stack(b) for b in zip(*hist))
        tau=.18
        for _ in range(4):
            v=np.concatenate([np.zeros_like(p[:,:,:1]),p+x@self.theta],axis=2)/tau
            v-=v.max(2,keepdims=True)
            e=np.exp(v)
            # Iterative proportional fitting: expected daily capacity by action = 160,84,12.
            prices=np.array([0.,1.1,1.5])
            if budget_only:
                # Single budget dual per day; both number of offers and premium share are free.
                lo=np.zeros(len(x));hi=np.full(len(x),24.)
                for _ in range(12):
                    mid=(lo+hi)/2
                    w=e*np.exp(-mid[:,None,None]*prices);w/=w.sum(2,keepdims=True)
                    excess=(w@prices).sum(1)>100.8*(x.shape[1]/256)
                    lo=np.where(excess,mid,lo);hi=np.where(excess,hi,mid)
                e=w
            else:
                for _ in range(10):
                    e/=e.sum(2,keepdims=True)
                    e*=np.array([160,84,12])[None,None,:]/e.sum(1,keepdims=True)
                e/=e.sum(2,keepdims=True)
            target=np.concatenate([np.zeros_like(p[:,:,:1]),r],axis=2)
            adv=target-(e*target).sum(2,keepdims=True)
            # Derivative accounting for the column multipliers.
            a=e[:,:,1:]
            if budget_only:
                mean_price=e@prices
                var=(e@(prices**2)-mean_price**2).sum(1)
                beta=(e*adv*prices).sum((1,2))/(var+1e-8)
                adv-=beta[:,None,None]*(prices-mean_price[:,:,None])
            else:
                cov=-np.einsum('dni,dnj->dij',a,a)
                cov[:,0,0]+=a[:,:,0].sum(1);cov[:,1,1]+=a[:,:,1].sum(1)
                b=np.linalg.solve(cov+1e-7*np.eye(2),(a*adv[:,:,1:]).sum(1)[...,None])[...,0]
                adv[:,:,1:]-=b[:,None,:]; adv+=(a*b[:,None,:]).sum(2,keepdims=True)
            grad=np.einsum('dnf,dna->fa',x,a*adv[:,:,1:])/(tau*x.shape[0]*x.shape[1])
            self.theta+=.05*(grad-.12*self.theta)
