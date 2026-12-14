from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import t
z=pd.concat([pd.read_csv(p) for p in sorted(Path('.').glob('valid*.csv'))],ignore_index=True)
assert len(z)==2304 and not z.iloc[:,:8].duplicated().any()
rules=pd.read_csv('rules.csv')
j=z.merge(rules,on=['N','weather','arm'],suffixes=('','_audit'),validate='many_to_one')
assert np.max(abs(j.rule_W-j.W_audit))<.0001 and (j.pstar_audit<=j.cap).all()
assert (z.query('H==0').actual_quota==1).all()
for n in (32,128,256):
    repeat=Path(f'final{n}_1.csv')
    if repeat.exists():assert repeat.read_bytes()==Path(f'valid{n}_1.csv').read_bytes()
z['all_homes']=z.all_table==z.N
z.groupby(['N','weather','cap','B','H','horizon','test']).agg(W=('W','mean'),follow=('follow','mean'),quota_match=('actual_quota','mean'),complete_homes=('all_table','mean'),all_pass=('all_homes','sum'),trials=('seed','size')).to_csv('strategic_summary.csv')
p=pd.read_csv('physical.csv');assert len(p)==1728 and (p.delivered<=p.available).all() and (p.delivered<=p.attempted).all()
a=pd.read_csv('forecast.csv')
assert len(a)==96
pairs=[]
for n,x in a.groupby('N'):
    x=x.pivot(index='seed',columns='method',values='delivered')
    for name in ['pv_kwh','physics','one_bit']:
        d=x.learned-x[name];m=d.mean();h=t.ppf(.975,7)*d.sem()
        pairs.append([n,name,m,m-h,m+h])
pd.DataFrame(pairs,columns='N baseline learned_minus_base low95 high95'.split()).to_csv('paired.csv',index=False)
print(z.query('N==256 and cap==1.15 and horizon==32768 and weather==1 and test==1').groupby(['B','H']).W.mean())
