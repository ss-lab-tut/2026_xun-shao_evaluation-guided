from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t

root=Path(__file__).parent
d=pd.read_csv(root/'cap_cells.csv')
assert len(d)==24*64*5 and not d.duplicated(['seed','cell','mode']).any()
assert (d[d['mode']!='reference'].max_pay<=35.00000001).all()
assert (d.paid<=d.max_pay*d.kWh+1e-7).all()
keys='welfare kWh paid objection learned_objection refused swap_days idle_days swap_states idle_states binding_states'.split()
s=d.groupby(['seed','mode']).agg({**dict.fromkeys(keys,'sum'),**dict.fromkeys(['max_gain','learned_gain','iterations','max_pay'],'max')}).reset_index()
old=pd.read_csv(root/'public_regions.csv').query("hi==.85 and mode=='update'").set_index('seed')
ref=s.query("mode=='reference' and seed<108").set_index('seed')
assert np.allclose(ref[['welfare','kWh','paid']],old[['welfare','kWh','paid']],rtol=0,atol=1e-8)
s.to_csv(root/'cap_regions.csv',index=False)
for fresh,g in s.groupby(s.seed>=108):
    print('new regions',fresh)
    print(g.groupby('mode')[keys[:8]].mean().round(3).to_string())
    print(g.groupby('mode')[['max_gain','learned_gain','max_pay']].max().round(4).to_string())
    p=g.pivot(index='seed',columns='mode',values='welfare')
    for base in ['hold','clip','flat','reference']:
        diff=p.reroute-p[base]
        half=t.ppf(.975,len(diff)-1)*diff.sem()
        print(base,*(round(x,3) for x in [diff.mean(),diff.mean()-half,diff.mean()+half]))

# Cross-check the repaired policies with scalar Bellman deviations and value
# iteration, separately from the main optimal-response policy iteration audit.
from capped_dispatch import models, design, MARGIN, CAP
import public_update as pub
min_adv=float('inf')
for seed in range(96,120):
    cell=seed-96
    truth,operator,_=models(seed,cell)
    pi=pub.planner(operator)
    pay0=pub.tariff(pub.reduce_model(operator,pi),MARGIN)
    pi,pay,_=design(operator,pi,pay0,'reroute',CAP)
    yes,ref,no,r0,r1,w0,w1,q,actions=pub.reduce_model(truth,pi)
    P=q[:,None]*yes+(1-q[:,None])*no
    gross=w0+q*(w1-w0)
    v=np.zeros(pub.N)
    for _ in range(800):
        v=gross+pub.G*(P@v)
    saved=d.query("seed==@seed and cell==@cell and mode=='reroute'").iloc[0].welfare
    assert abs((1-pub.G)*v[[15,31]].mean()-saved)<1e-8
    for i in range(4):
        offer=actions==i+1
        u=r0[:,i]+q*(r1[:,i]-r0[:,i]+offer*pay)
        v=np.zeros(pub.N)
        for _ in range(800):
            v=u+pub.G*(P@v)
        adv=pay+r1[:,i]-r0[:,i]+pub.G*(yes-ref)@v
        min_adv=min(min_adv,adv[offer].min(initial=np.inf))
assert min_adv>=-1e-7
print('24-cell minimum conditional obedience advantage',min_adv)
