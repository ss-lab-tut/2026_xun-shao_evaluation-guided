from screen import *
import pandas as pd
from scipy.stats import t
P=Path('pricing/results')
d=pd.read_csv(P/'carry.csv')
assert len(d)==448 and d.minbalance.min()>=-1e-7 and d.maxratio.max()<1+1e-7
d['pass24']=d.miss<=24
keys=['year','price','rank','roll','rebate']
a=d.groupby(keys)
assert len(a)==14 and a.size().eq(32).all()
stats=a[['credit','full','sends','miss','paid','extraDays','balance','profit']].mean()
stats['passes']=a.pass24.sum()
stats['max_excess']=a.excess.max()
stats.to_csv(P/'carry_stats.csv',float_format='%.9f')
print(stats.round(2).to_string())
def sel(y,fee,cap,rank=9):
    return d.query('year==@y and roll==@cap and price==@fee and rank==@rank').set_index('seed').loc[seeds[32:]]
out=[]
for y in [11,12]:
    b=sel(y,1.18,0)
    prev=pd.read_csv(P/'split.csv').query('year==@y and price==1.18 and rank==9').set_index('seed').loc[seeds[32:]]
    assert np.allclose(prev[fields[5:]],b[fields[5:]],atol=1e-7,rtol=0)
    v=sel(y,1.18,2.36)
    for label,x in [('same_price_no_carry',b),('dual',sel(y,0.,2.36)),('mid',sel(y,1.10,2.36)),('math_rank',sel(y,1.18,2.36,8))]:
        for c in ['credit','full','sends','miss','paid','profit','extraDays']:
            diff=v[c]-x[c]; m=diff.mean(); h=t.ppf(.975,31)*diff.sem()
            out.append([y,label,c,m,m-h,m+h,100*m/x[c].mean() if x[c].mean() else None])
pd.DataFrame(out,columns='year comparator metric diff lo hi pct'.split()).to_csv(P/'carry_delta.csv',index=False,float_format='%.8f')
a=pd.read_csv(P/'exits_carry.csv')
assert len(a)==64
for yr in [11,12]:
    h=a[a.year==yr].set_index('seed').loc[seeds[32:]]
    base=sel(yr,1.18,2.36)
    c=['credit','sends','miss','paid']
    assert np.allclose(base[c],h[c],rtol=0,atol=1e-7)
    assert h.maximum.max()<1e-7
    print('roll',yr,h.actions.sum(),h.profitable.sum())
