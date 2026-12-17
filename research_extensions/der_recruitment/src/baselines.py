"""Literature adapters and an engineering comparator. See docs/comparators.md."""
import numpy as np
from scipy.special import expit

def ucb(yes, pulls, t, alpha=2.5):
    assert np.all(pulls > 0)
    return np.minimum(1., yes/pulls + np.sqrt(alpha*np.log(t)/(2*pulls)))

def cucb_avg(yes, pulls, t, allowed, D):
    order = np.argsort(-ucb(yes,pulls,t),kind='stable')
    order = order[allowed[order]]
    if D < .5:
        return order[:0]
    j = np.searchsorted(np.cumsum((yes/pulls)[order]), D-.5, side='right')
    return order[:j+1]

class Posterior:
    """Per-home Gaussian logistic variational updates, Chen et al. (9)–(10)."""
    def __init__(self, n, dim, seed):
        self.mean = np.zeros((n,dim))
        self.cov = np.tile(np.eye(dim), (n,1,1))
        self.rng = np.random.default_rng(seed+510901)

    def moments(self,x,ids):
        v = np.einsum('ijk,ik->ij',self.cov[ids],x)
        return v, (x*self.mean[ids]).sum(1), (x*v).sum(1)

    def score(self,x,sample):
        # Only one context per home is ranked. Sample its scalar projection.
        _, mu, var = self.moments(x,slice(None))
        if sample:
            mu = self.rng.normal(mu,np.sqrt(np.maximum(var,0)))
        return expit(mu)

    def observe(self,ids,x,y):
        v,m,s = self.moments(x,ids)
        xi = np.sqrt(s+m*m)
        for _ in range(3):
            c = np.tanh(xi*.5)/(2*np.maximum(xi,1e-14))
            den = 1+c*s
            delta = (y-.5-c*m)/den
            xi = np.sqrt(s/den+(m+s*delta)**2)
        self.mean[ids] += v*delta[:,None]
        self.cov[ids] -= np.einsum('i,ij,ik->ijk',c/den,v,v)

def chance_prefix(p,need,level=.90):
    """First prefix with >= level probability of at least need replies."""
    if need<=0: return 0
    state=np.zeros(need)
    state[0]=1
    for j,q in enumerate(p):
        state[1:]=state[1:]*(1-q)+state[:-1]*q
        state[0]*=1-q
        if state.sum()<=1-level+1e-14: return j+1
    return len(p)
