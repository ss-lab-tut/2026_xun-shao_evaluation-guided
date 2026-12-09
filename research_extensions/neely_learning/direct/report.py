from audit import metrics
import pandas as pd
from scipy.stats import t
df=pd.read_csv('counts.csv');rows=[]
for key,g in df.groupby(['seed','operator_learns','homes_learn','window']):
 assert g['count'].sum()==[10000,70000,20000][key[-1]]
 rows.append([*key,*metrics(g)])
x=pd.DataFrame(rows,columns='seed B H window u1 u2 welfare follow coarse ce signal_gain obey_gap'.split());x.to_csv('metrics.csv',index=False)
for name,p in [('first48',x.seed<48),('new48',x.seed>=48)]:
 y=x[p & x.window.eq(2)].copy()
 y['high']=y.follow>.95
 print(name,y.groupby(['B','H'])[['welfare','follow','high','signal_gain','obey_gap']].mean().round(4))
 for h in [1,2]:
  a=y.query('B==3 and H==@h');print(h,'n_high',(a.follow>.95).sum(),'worst',a.follow.min())
