from pathlib import Path
import pandas as pd,numpy as np
B=Path('reentry/results')
def read(name,n):
    d=pd.read_csv(B/(name+'.csv'));assert len(d)==n,(name,len(d));return d
def save(d,name):d.to_csv(B/(name+'.csv'),index=False,float_format='%.10g')
p=read('plans',256)
c=pd.read_csv('pricing/results/carry.csv').query('scheme==1 & price==1.18 & rebate==0.50 & roll==2.36')
u=c.merge(p,on=['year','seed','rank'],suffixes=('_old',''),validate='1:1')
assert len(u)==128
for k in ['credit','sends','miss','full','profit']:assert np.allclose(u[k],u[k+'_old'],rtol=0,atol=1e-6)
assert np.allclose(u.paid,u.pay)
v=read('confirm',320).merge(read('fair',320),on=['year','seed','variant'],validate='1:1')
assert len(v)==320
save(v.assign(passes=v.miss<=24).groupby(['year','variant']).agg({k:'sum' if k=='passes' else 'mean' for k in ['passes','credit','sends','fields','full','miss','pay','paid','max_kwh','top26share','active','effective']}).reset_index(),'main')
comp=[]
for y,q in v.groupby('year'):
    for alt in [1,3,4,5]:
        l=q.query("variant==2").set_index('seed');r=q.query("variant==@alt").set_index('seed')
        assert len(l)==len(r)==32 and (l.index==r.index).all()
        for k in ['sends','credit','miss','paid','full','max_kwh','top26share']:
            diff=l[k]-r[k]
            ci=np.quantile(np.random.default_rng(12).choice(diff,(20000,32)).mean(1),[.025,.975])
            comp.append([y,alt,k,diff.mean(),*ci,100*diff.mean()/r[k].mean(),sum(diff<0),sum(l.credit>=.995*r.credit)])
save(pd.DataFrame(comp,columns=['year','vs','metric','new_minus_old','lo','hi','pct','below','retain']),'pairs')
a=read('confirm_audit',384);h=a.query("method=='envelope'").merge(read('confirm_slots',64),on=['year','seed']).merge(v.query('variant==2'),on=['year','seed'],suffixes=('','_r'))
assert len(h)==64 and (abs(h.paid-h.paid_r)<1e-7).all() and h.positive.sum()==0
assert np.all(h.slotpay>=h.paid-1e-6)
assert a.query("method in ['linear','upper','envelope']").positive.sum()==0
a.loc[a.method=='floor_bound','paid']+=a.sumgain
t=a.pivot(index=['year','seed'],columns='method',values='paid').join(h.set_index(['year','seed'])[['slotpay','lp','days']]).reset_index()
assert (t.envelope+1e-6>=t.floor_bound).all() and (t.linear+1e-6>=t.slotpay).all()
save(t,'payments')
s=read('confirm_stress',256);r=read('confirm_rescue',256)
for i,u in enumerate([s,r]):
    assert (u.query('pct==0').sort_values(['year','seed']).miss.to_numpy()==v.query('variant==2').sort_values(['year','seed']).miss.to_numpy()).all()
    u['handover']=i;u['passes']=u.miss<=24
b=pd.concat([s,r]);save(b.groupby(['year','pct','handover']).agg({'passes':'sum','credit':'mean','miss':'mean','extraTx':'mean','full':'mean'}).reset_index(),'handover')
d=pd.concat([read('weeks',192),read('caps',384)])
save(d.assign(passes=d.miss<=24).groupby(['year','cap','variant']).agg({'passes':'sum','sends':'mean','miss':'mean','credit':'mean','top26share':'mean','max_kwh':'mean'}).reset_index(),'limits')
print('OK. Enrollment totals, past 128 paths, reference payouts and deviations, paired year-by-year results.')
