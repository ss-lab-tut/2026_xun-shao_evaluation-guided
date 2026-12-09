import numpy as np
import pandas as pd
from scipy.stats import t
from audit import metrics
df=pd.read_csv('counts.csv').assign(game=1)
records=[]
for key,g in df.groupby(['seed','period','shared','window']):
    assert g['count'].sum()==[10000,70000,20000][key[-1]]
    records.append([*key,*metrics(g)])
out=pd.DataFrame(records,columns='seed period shared window u1 u2 welfare follow cce ce signal_gain obey_gap'.split())
assert len(out)==864
out.to_csv('metrics.csv',index=False)
panel=out.query('window==2')
print(panel.groupby(['period','shared'])[['welfare','follow','obey_gap','signal_gain']].mean().round(5))
rows=[]
for period,g in panel.groupby('period'):
 for metric in ['welfare','follow','obey_gap','signal_gain']:
    wide=g.pivot(index='seed',columns='shared',values=metric)
    d=wide[1]-wide[0]
    ci=d.mean()+t.ppf([.025,.975],47)*d.sem()
    rows.append([period,metric,wide[0].mean(),wide[1].mean(),d.mean(),*ci])
summary=pd.DataFrame(rows,columns='period metric local federated diff lo hi'.split())
summary.to_csv('paired.csv',index=False)
print(summary.round(5).to_string(index=False))
