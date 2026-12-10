"""Readiness reports, consumed only before dispatch in a stable block; no future outcomes."""
import numpy as np
import pandas as pd
from functools import lru_cache
from scipy.special import logsumexp
from scipy.stats import binom,beta,t
from numpy.polynomial.legendre import leggauss
from eps_model import assess
import argparse
parser=argparse.ArgumentParser()
parser.add_argument("eps",type=float)
parser.add_argument("--pre",action="store_true")
args=parser.parse_args()
prefix=("pre_" if args.pre else "")+f"eps_{args.eps}_"
if args.pre:
    from pre_eps import assess
N=16
budgets=(32,64,128); alpha=.05/10
d=np.arange(5)
p0=binom.pmf(d,4,.9);p1=10/13*binom.pmf(d,4,.99)+3/13*binom.pmf(d,4,.60)
z,w=leggauss(66); z=(z+1)/2;w=w/2
grid=np.arange(21)/20
def logs(r):return np.log(p0+np.asarray(r)[:,None]*(p1-p0))
quad=logs(z);disc=logs(grid)
def bin_ci(k,n):
    u=beta.ppf(alpha/2,k,n-k+1) if k else 0.
    v=beta.ppf(1-alpha/2,k+1,n-k) if k<n else 1.
    lo,hi=np.clip([(p0[3]-v)/(p0[3]-p1[3]),(p0[3]-u)/(p0[3]-p1[3])],0,1)
    return np.floor(20*lo)/20,np.ceil(20*hi)/20
def interval(counts):
    lik=disc@counts
    est=grid[lik.argmax()]
    threshold=logsumexp(quad@counts+np.log(w))+np.log(alpha)
    keep=np.flatnonzero(lik>=threshold)
    # Concavity gives a single interval. If no grid point accepted, use full range.
    if not len(keep):return est,0.,1.
    return est,grid[max(0,keep[0]-1)],grid[min(len(grid)-1,keep[-1]+1)]
@lru_cache(None)
def evaluate(h,c,est,lo,hi,r):
    return assess(N,h,c,est,lo,hi,r,True,args.eps)
rows=[]
for seed in range(48):
    rng=np.random.default_rng(61000+seed)
    a=rng.integers(2,5);b=rng.integers(a+2,10)
    levels=[rng.choice([.05,.15,.25]),rng.choice([.65,.8,.95]),rng.choice([.05,.15,.25])]
    for blk in range(10):
        r=levels[0 if blk<a else (1 if blk<b else 2)]
        counts=np.zeros(5,int)
        for n in budgets:
            counts+=rng.multinomial(n-counts.sum(),p0+r*(p1-p0))
            e,l,u=interval(counts);bl,bu=bin_ci(counts[3],n)
            for h,c in [(3.5,.75),(4.,1.)]:
                for name,est,lo,hi in [('oracle',r,r,r),('full',e,0.,1.),('zero',.41,0.,1.),('point',e,e,e),('hist',e,l,u)]:
                    welfare,upper,gap=evaluate(h,c,est,lo,hi,r)
                    rows.append([seed,blk,n,h,c,r,name,lo,hi,100*welfare/upper,gap])
df=pd.DataFrame(rows,columns='seed block reports cost discount rho method lo hi recovery gap'.split())
df['violation']=df.gap>args.eps+1e-7;df['width']=df.hi-df.lo
df.to_csv(prefix+'report_runs.csv.gz',index=False)
df.groupby(['reports','cost','method'])[['violation','recovery','gap','width']].mean().to_csv(prefix+'summary.csv')
rows=[]
for (n,h),g in df.groupby(['reports','cost']):
    p=g.groupby(['seed','method']).recovery.mean().unstack()
    for method in ('hist',):
        d=p[method]-p.full
        rows.append([n,h,method,d.mean(),*(d.mean()+t.ppf([.025,.975],47)*d.sem())])
pd.DataFrame(rows,columns='reports cost method gain_pp lo hi'.split()).to_csv(prefix+'paired.csv',index=False)
