"""Held-out, model-based planning diagnostic, four metered reference trials per round."""
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.stats import binom,t
from split import solve
ks=np.arange(5)
ind=binom.pmf(ks,4,.9)
cloud=10/13*binom.pmf(ks,4,.99)+3/13*binom.pmf(ks,4,.60)
grid=np.arange(21)/20
ll=np.log(ind+grid[:,None]*(cloud-ind))

@lru_cache(None)
def evaluate(n,c,delta,fit,true,robust):
    policy=solve(n,c,delta,1,'opt',fit,robust=robust)[0]
    _,(rec,gap,met,upper)=solve(n,c,delta,1,'opt',true,apply=policy)
    return rec,gap,met

rows=[]
for seed in range(48):
    rng=np.random.default_rng(20000+seed)
    for scenario,series in [('stable',[.15]*10),('shift',[.15]*3+[.85]*4+[.15]*3)]:
        hist=rng.multinomial(512,ind+.15*(cloud-ind))
        last=hist
        for block,true in enumerate(series):
            for mode,fit in [('known',true),('fixed',grid[np.argmax(ll@hist)]),('updated',grid[np.argmax(ll@last)]),('safe-fixed',grid[np.argmax(ll@hist)]),('safe-updated',grid[np.argmax(ll@last)]),('independent',0.)]:
                for n,c,delta in [(16,3.5,.75),(16,4.,1.)]:
                    rec,gap,met=evaluate(n,c,delta,float(fit),true,mode.startswith("safe"))
                    rows.append([seed,scenario,block,c,delta,mode,fit,true,rec,gap,met])
            last=rng.multinomial(512,ind+true*(cloud-ind))
df=pd.DataFrame(rows,columns='seed scenario block cost discount mode fitted true recovery gap met'.split())
df.to_csv('drift.csv',index=False)
g=df.groupby(['scenario','cost','mode'])[['recovery','gap','met']].mean()
print(g.round(5))
