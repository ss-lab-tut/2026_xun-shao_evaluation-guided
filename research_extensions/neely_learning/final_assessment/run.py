from concurrent.futures import ThreadPoolExecutor
from itertools import product
import subprocess
import numpy as np
import pandas as pd
from scipy.stats import t
def run(args):return subprocess.check_output(['./study',*map(str,args)],text=True)
with ThreadPoolExecutor(8) as pool,open('runs.csv','w') as f:
 f.write('homes,noise,mode,seed,welfare,follow,gap,met,highmet,delivered,requested\n')
 f.writelines(pool.map(run,product([2,4,8],[0,1],range(3),range(700,724))))
x=pd.read_csv('runs.csv');assert len(x)==432 and np.isfinite(x).all().all()
g=x.groupby(['homes','noise','mode']).mean().drop(columns='seed')
g.to_csv('means.csv');print(g.round(3).to_string())
rows=[]
for (n,noise),a in x.groupby(['homes','noise']):
 for m in ['welfare','follow','gap','met','highmet','delivered']:
  d=a.pivot(index='seed',columns='mode',values=m)
  diff=d[1]-d[0];ci=diff.mean()+t.ppf([.025,.975],23)*diff.sem()
  rows.append([n,noise,m,diff.mean(),*ci])
pd.DataFrame(rows,columns='homes noise metric difference lower upper'.split()).to_csv('paired.csv',index=False)
