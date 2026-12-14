"""Replay on measured PV and prices. Loads and storage are scenarios, not measurements."""
import numpy as np,pandas as pd
from pathlib import Path
from model import inputs,cal
data=pd.read_csv('daily_pv_yield.csv')
v=data.iloc[:,5:].to_numpy(float);use=np.isfinite(v[:,:275]).all(1);ordering=np.argsort(-v[use,:275].mean(1),kind='stable')
v=v[use][ordering];capacity=data.capacity_kWp.to_numpy()[use][ordering]
pv=(v*capacity[:,None]).T
z=(pd.read_csv('daily_price.csv').evening_rrp.to_numpy()>=cal['threshold'])
rules=pd.read_csv('rules.csv').query('weather==1')
eta=.9**.5
gen,_=inputs(1)
def run(n):
 rows=[]
 policies=Path(f'pol{n}_1.txt').read_text().splitlines()
 assert len(policies)==192,(n,len(policies))
 for s in policies:
    seed,cap,b,h,days,arm,*rest=s.split();seed,b,h,days,arm=map(int,(seed,b,h,days,arm))
    ids=np.array(rest[::2],int)-1;bits=np.array(rest[1::2],dtype=np.int64)
    assert len(ids)==n and len(set(ids))==n
    assert np.all(np.array([int(x) for x in rest[1::2]])<(1<<48))
    r=rules[(rules.N==n)&(rules.arm==arm)].iloc[0];k=3*n//8
    assert r.pstar<=float(cap)+1e-9
    rng=np.random.default_rng(seed+42)
    keys=rng.random((120,n));mix=rng.random(120)<r.alpha
    # Daily household load is unobserved. Fix household and day effects across policy comparisons.
    home_scale=rng.uniform(.75,1.25,n);day_scale=rng.uniform(.85,1.15,(120,n))
    loads=np.array([6.,12.,18.])
    soc=np.full((3,n),3.); supply=np.zeros(3); requested=np.zeros(3);att=np.zeros(3)
    success=np.zeros(3);possible=np.zeros(3);oracle=np.zeros(3);uninv=np.zeros(3);highdays=0
    for t,day in enumerate(range(245,365)):
        amount=loads[:,None]*home_scale*day_scale[t]; yy=(v[ids,day]>=3).astype(int)
        weather=abs(gen.mean(1)-yy.mean()).argmin();zz=int(z[day]);e=weather*2+zz
        # Before event, use generation for simultaneous consumption, then charge the battery.
        balance=pv[day,ids]-.65*amount
        soc=np.clip(soc+eta*np.maximum(balance,0)+np.minimum(balance,0)/eta,0,6.)
        can=soc*eta>=1;m=np.zeros(n,int)
        if zz:
            rank=keys[t]+mix[t]*yy
            for g,num in enumerate([int(r.quota),k-int(r.quota)]):
                off=g*n//2;sel=np.argpartition(rank[off:off+n//2],num-1)[:num];m[off+sel]=1
        key=can.astype(int)*24+e*4+yy*2+m
        a=(bits>>key)&1
        sent=can*a
        if t>=30 and zz:
            highdays+=1
            contracted=(sent*m).sum(1)
            supply+=contracted;requested+=k;success+=contracted==k;att+=(a*m).sum(1)
            possible+=(can*m).sum(1);oracle+=np.minimum(k,can.sum(1));uninv+=(sent*(1-m)).sum(1)
        soc=np.clip(soc-(sent+.35*amount)/eta,0,6.)
    for j,l in enumerate(loads):
        rows.append((n,seed,float(cap),b,h,days,arm,l,highdays,requested[j],att[j],possible[j],supply[j],success[j],oracle[j],uninv[j]))
 return rows
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool: results=pool.map(run,[32,128,256])
 df=pd.DataFrame(sum(results,[]),columns='N seed cap B H horizon arm demand highdays requested attempted available delivered full_days instant_ceiling uninvited'.split())
 df.to_csv('physical.csv',index=False)
