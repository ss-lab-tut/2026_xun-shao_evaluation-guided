import numpy as np
import pandas as pd
from scipy.stats import t
from audit import metrics
df=pd.concat([pd.read_csv(f) for f in ('counts.csv','release.csv','default.csv')])
rows=[]
for key,g in df.groupby(['seed','homes_learn','window']):
 assert g['count'].sum()==[10000,70000,20000][key[-1]]
 rows.append([*key,*metrics(g)])
x=pd.DataFrame(rows,columns='seed mode window u1 u2 welfare follow cce ce signal_gain obey_gap'.split())
assert len(x)==288*5*3
x.to_csv('metrics.csv',index=False)
ev=x.query('window==2').copy()
ev['pass95']=ev.follow>.95
for name,g in [('prior failures',ev[ev.seed.isin([58,60,68,74,77])]),('fresh',ev[ev.seed>=96])]:
 print(name,g.groupby('mode')[['welfare','follow','pass95','signal_gain','obey_gap']].mean().round(6))
 print(g.groupby('mode').follow.agg(['min','max']))
fresh=ev[ev.seed>=96]
for k in ['welfare','follow','obey_gap']:
 wide=fresh.pivot(index='seed',columns='mode',values=k);d=wide[4]-wide[1]
 print('release minus baseline',k,d.mean(),d.mean()+t.ppf([.025,.975],len(d)-1)*d.sem())
for fn in ('negative.csv','release_negative.csv'):
 g=pd.read_csv(fn).query('window==2')
 assert g.message.eq(3).all()
 print('dominated export test: fraction home 2 rejects',fn,g.assign(reject=(g.action%2==0)*g['count']).groupby('homes_learn').apply(lambda a:a.reject.sum()/a['count'].sum(),include_groups=False))

for fn in ('negative.csv','release_negative.csv','default_negative.csv'):
 g=pd.read_csv(fn).query('window==0')
 print('initial 10k dominated rejection',fn,g.assign(reject=(g.action%2==0)*g['count']).groupby('homes_learn').apply(lambda a:a.reject.sum()/a['count'].sum(),include_groups=False))
