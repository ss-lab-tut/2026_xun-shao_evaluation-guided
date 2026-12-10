"""Named agents, explicit random selections, individual outcomes, report and refusal deviations."""
from itertools import product,combinations
import numpy as np
import pandas as pd
from declaration import build,solve
df=build(); x,g,a=solve(df,.1,True)
a.to_csv('local_margin.csv',index=False)
df.assign(probability=x).query('probability>1e-10').to_csv('policy_local_margin.csv',index=False)
p=pd.read_csv('policy_0.csv')
def cash(D,types,i,claim):
    reported=list(types);reported[i]=claim
    H=sum(reported)
    net=0.
    for row in p[(p.D==D)&(p.H==H)].itertuples():
        pool=[[j for j,v in enumerate(reported) if v==t] for t in (0,1)]
        groups=list(product(combinations(pool[0],row.l),combinations(pool[1],row.h)))
        for lo,hi in groups:
            asked=lo+hi
            if i not in asked: continue
            net-=row.probability*(1.5,3.5)[types[i]]/len(groups)
            for ok in product((0,1),repeat=len(asked)):
                good=[j for j,y in zip(asked,ok) if y]
                d=len(good)
                R=4*min(d,D)*(1 if d>=D else .25)
                order=((0,1),(1,0),(0,),(1,),())[row.priority]
                paid=next(([j for j in good if reported[j]==t] for t in order if any(reported[j]==t for j in good)),[])
                transfers=[R/len(paid) if j in paid else 0 for j in range(4)]
                assert sum(transfers)<=R+1e-10
                net+=row.probability/len(groups)*(.9**d)*(.1**(len(ok)-d))*transfers[i]
    return net
worst=0
for types,D,i in product(product((0,1),repeat=4),(1,3),range(4)):
    true=cash(D,types,i,types[i]);lie=cash(D,types,i,1-types[i])
    worst=max(worst,max(lie,0)-true)
print('128 named state/type/identity checks; worst profitable deviation:',worst)
assert worst<1e-9
equal=df[df.priority==0].copy()
total=equal.payL+equal.payH
equal.payL=total*equal.l/(equal.l+equal.h).clip(lower=1)
equal.payH=total-equal.payL
zero=equal.copy();zero.payL=zero.payH=0
_,g,_=solve(pd.concat([equal,zero],ignore_index=True))
g.to_csv('equal_private.csv')
