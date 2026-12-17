"""Fixed-calendar assignment summaries. Do not count days as independent observations."""
import pandas as pd,numpy as np,os
from pathlib import Path
from scipy.stats import t
os.chdir(Path(__file__).resolve().parents[1])
phases='train main controls reserve sensitivity reach pilot final protected price holdout'.split()
data=pd.concat([pd.read_csv('outputs/'+p+'.csv').assign(phase=p) for p in phases],ignore_index=True)
names=data.columns[:9].tolist()
assert not data.duplicated(names).any()
data['importpass']=(data.importfail<=24)*1
data['n']=1
data['net_window']=data.net-data.pregrid
g=['phase']+[k for k in names if k!='seed']
table=data.groupby(g).mean(numeric_only=True).drop(columns=['n','seed','pass10','importpass'])
v=data.groupby(g)[['n','pass10','importpass']].sum().join(table)
v.to_csv('outputs/summary.csv',float_format='%.6f')
print(len(data),len(v))
details=[]
def pair(y,name,left,right):
    def at(values):
        phase,f,l,m,k=values
        a=data.query('phase==@phase and year==@y and storage==@f and local==@l and rank==@m and tariff==@k and slots==128').set_index('seed').sort_index()
        assert len(a)==32,values
        return a
    L,R=at(left),at(right)
    assert L.index.equals(R.index)
    both=(L.pass10==1)&(R.pass10==1)
    for metric in 'fail pass10 credit full net net_window pregrid sends asks pay profit neg importfail'.split():
        delta=L[metric]-R[metric]
        rad=t.ppf(.975,len(delta)-1)*delta.sem()
        details.append([y,name,metric,L[metric].mean(),R[metric].mean(),delta.mean(),delta.mean()-rad,delta.mean()+rad,(delta>0).sum(),(delta<0).sum(),both.sum(),delta[both].mean(),str(left),str(right)])
for y in [11,12]:
    def arm(f=2300,l=1,m=7,k=0,phase='final'):return (phase,f,l,m,k)
    def add(name,L,R):pair(y,name,L,R)
    for k in (0,20,30):
        def hold(i,m,f=2300):return arm(f,i,m,k,'holdout')
        for i in (0,1):
            for m in (8,10):add(f'new_home{i}_vs{m}_fee{k}',hold(i,9),hold(i,m))
        add(f'new_joint_fee{k}',hold(1,9),hold(0,8))
        add(f'new_local_fee{k}',hold(1,9),hold(0,9))
        if not k:add('new_total',hold(1,9),hold(0,8,4300))
    base=arm(2300,0,6)
    add('initial',arm(0,1,2,0,'main'),arm(0,0,6,0,'main'))
    add('joint_vs_no_prep',arm(),arm(0))
    add('joint_vs_fixed',arm(),arm(4300,0,6))
    add('gate_only',arm(),arm(4300))
    add('gate_only_history',base,arm(4300,0,6))
    add('rank_only',arm(2300,0,7),base)
    add('local_only',arm(),arm(2300,0,7))
    add('both',arm(),base)
    add('vs_daily',arm(),arm(19300))
    add('pre_ceiling',arm(2400,1,7,0,'protected'),arm())
    for m in (8,9):
        add(f'receipt_{m}',arm(2300,1,m,0,'price'),arm(2300,1,m-2))
    for k in (10,20,30):
        add('vs_fee'+str(k),arm(),arm(2300,0,6,k,'price'))
    add('receipt_rank',arm(2300,1,9,0,'price'),arm(2300,1,8,0,'price'))
    add('receipt_home',arm(2300,1,9,0,'price'),arm(2300,0,9,0,'price'))
pd.DataFrame(details,columns='year comparison metric left right delta low high larger smaller both_pass delta_both left_key right_key'.split()).to_csv('outputs/paired.csv',index=False,float_format='%.8f')

x=data.query('phase=="holdout"')
summary=[]
for (y,k,i),d in x.groupby(['year','tariff','local']):
    for comparator,local in ((8,i),(10,i),(8,0)) if i else ((8,i),(10,i)):
        L=d[d['rank']==9].set_index('seed')
        R=x[(x.year==y)&(x.tariff==k)&(x.local==local)&(x['rank']==comparator)&(x.storage==2300)].set_index('seed')
        retained=L.credit>=.995*R.credit
        good=retained&(L.pass10==1)&(L.sends<R.sends)
        summary.append([y,k,i,local,comparator,retained.sum(),good.sum(),(good&(R.pass10==1)).sum(),(good&(L.pay<=R.pay)).sum(),(good&(L.pay<=R.pay)&(R.pass10==1)).sum()]+[100*(L[m].mean()/R[m].mean()-1) for m in ['credit','full','sends','pay']])
pd.DataFrame(summary,columns='year tariff learned_home reference_home reference_rank retained good both_pass_good good_no_extra_cost both_good_no_extra_cost credit_pct full_pct sends_pct pay_pct'.split()).to_csv('outputs/retention.csv',index=False,float_format='%.6f')
