from concurrent.futures import ThreadPoolExecutor
from itertools import product
import subprocess
import pandas as pd
from scipy.stats import t
def run(pair):return subprocess.check_output(['./trial',*map(str,pair)],text=True)
with ThreadPoolExecutor(6) as pool,open('runs.csv','w') as f:
 f.write('seed,mode,welfare,follow,gap,units,met\n');f.writelines(pool.map(run,product(range(400,496),range(3))))
x=pd.read_csv('runs.csv');assert len(x)==288
print(x.groupby('mode').mean().round(5))
for k in ['welfare','follow','gap','units','met']:
 w=x.pivot(index='seed',columns='mode',values=k);d=w[2]-w[1]
 print(k,d.mean(),d.mean()+d.sem()*t.ppf([.025,.975],95))
