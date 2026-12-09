import pandas as pd
import numpy as np
from scipy.stats import t
x=pd.concat([pd.read_csv(f) for f in ['runs.csv','dqn.csv','targets.csv','startup.csv']])
assert len(x)==1056 and not x.duplicated(['homes','noisy','seed','mode']).any() and np.isfinite(x).all().all()
summary=x.groupby(['noisy','homes','mode']).mean().drop(columns='seed')
summary.to_csv('means.csv')
print(summary.loc[1][['follow','gap','units','met','welfare']].round(3).to_string())
rows=[]
for (noise,n),g in x.groupby(['noisy','homes']):
 for field in ['follow','welfare','gap','units','met']:
  w=g.pivot(index='seed',columns='mode',values=field)
  for left,right in [(2,1),(4,6),(7,4),(7,8),(5,4),(9,4),(9,10)]:
   d=w[left]-w[right]
   ci=d.mean()+d.sem()*t.ppf([.025,.975],11)
   rows.append([noise,n,field,left,right,d.mean(),*ci])
pd.DataFrame(rows,columns='noisy homes metric left right diff low high'.split()).to_csv('paired.csv',index=False)
