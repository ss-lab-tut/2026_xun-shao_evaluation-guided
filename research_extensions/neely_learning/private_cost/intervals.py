"""Fixed pilot budgets. Each seed is a different ten-block regime path."""
import numpy as np
import pandas as pd
from functools import lru_cache
from scipy.stats import beta,binom,t
from settlement import solve
p0=binom.pmf(3,4,.9)
p1=10/13*binom.pmf(3,4,.99)+3/13*binom.pmf(3,4,.6)
budgets=[512,4096,32768]
def bounds(k,n):
    tail=.05/(2*10*len(budgets))
    low=beta.ppf(tail,k,n-k+1) if k else 0
    high=beta.ppf(1-tail,k+1,n-k) if k<n else 1
    # Invert decreasing affine map, clip then round outwards.
    lo,hi=np.clip([(p0-high)/(p0-p1),(p0-low)/(p0-p1)],0,1)
    return np.floor(40*lo)/40,np.ceil(40*hi)/40
@lru_cache(None)
def policy(c,delta,est,lo,hi):
    return solve(16,c,delta,1,'opt',est,robust=(lo,hi))[0]
@lru_cache(None)
def test(c,de,e,l,h,r):
    x=policy(c,de,e,l,h)
    return solve(16,c,de,1,'opt',r,apply=x)[1][:2]
rows=[]
for seed in range(48):
    rng=np.random.default_rng(51000+seed)
    first=rng.integers(2,5);last=rng.integers(first+2,10)
    levels=[float(rng.choice([.05,.15,.25])),float(rng.choice([.65,.8,.95])),float(rng.choice([.05,.15,.25]))]
    for b in range(10):
        r=levels[0 if b<first else (1 if b<last else 2)]
        k=old=0
        for n in budgets:
            k+=rng.binomial(n-old,p0+(p1-p0)*r);old=n
            lo,hi=bounds(k,n)
            est=round(40*np.clip((p0-k/n)/(p0-p1),0,1))/40
            for c,de in [(3.5,.75),(4,1.)]:
                for name,e,l,h in [('oracle',r,r,r),('full',est,0.,1.),('CI',est,lo,hi),('point',est,est,est)]:
                    rec,gap=test(c,de,e,l,h,r)
                    rows.append([seed,b,n,r,lo,hi,c,name,rec,gap])
df=pd.DataFrame(rows,columns='seed block n rho lo hi cost method recovery gap'.split())
df.to_csv('interval_runs.csv.gz',index=False,compression='gzip')
df['violation']=df.gap>1e-7
df['width']=df.hi-df.lo
print(df.groupby(['n','cost','method'])[['recovery','gap','violation','width']].mean().round(5))
rows=[]
for (n,c),g in df.groupby(['n','cost']):
    z=g.groupby(['seed','method']).recovery.mean().unstack()
    d=100*(z.CI-z.full)
    rows.append([n,c,d.mean(),*(d.mean()+t.ppf([.025,.975],47)*d.sem()),100*(z.oracle-z.CI).mean()])
pd.DataFrame(rows,columns='n cost gain lower upper remaining'.split()).to_csv('paired.csv',index=False)
df.groupby(['n','cost','method'])[['recovery','gap','violation','width']].mean().to_csv('interval_summary.csv')
