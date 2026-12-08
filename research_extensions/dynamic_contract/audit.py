from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import t

path=Path(__file__).resolve().parent
d=pd.read_csv(path/'results.csv')
assert len(d)==24*64*10 and not d.duplicated(['seed','cell','mode']).any()
assert (d.kWh<=d.received+1e-8).all() and (d.received<=1+1e-8).all()
assert (d.paid<=55*d.kWh+1e-8).all()
ref=d.query("mode=='oracle'").set_index(['seed','cell']).welfare
for name,g in d.groupby('mode'):
    assert (g.set_index(['seed','cell']).welfare<=ref+1e-8).all()
assert d.query("mode=='oracle'").strategic_gain.max()<1e-7
assert d.query("mode=='known3'").obedience_gain.max()<1e-7
sums='welfare kWh received paid strategic_homes nonobedient_homes refused_states offered_states reversals different'.split()
maxima=['strategic_gain','obedience_gain','max_tariff']
s=d.groupby(['seed','mode']).agg({**dict.fromkeys(sums,'sum'),**dict.fromkeys(maxima,'max')}).reset_index()
s.to_csv(path/'regions.csv',index=False)
for held,g in s.groupby(s.seed>=84):
    print('held out',held)
    print(g.groupby('mode')[['welfare','kWh','paid','strategic_homes','nonobedient_homes','refused_states','reversals']].mean().round(3).to_string())
    print(g.groupby('mode')[maxima].max().round(4).to_string())
    p=g.pivot(index='seed',columns='mode',values='welfare')
    print('ratio',100*p.estimated6.mean()/p.oracle.mean())
    for b in ['flat','flat45','myopic6','oracle']:
        diff=p.estimated6-p[b]
        half=t.ppf(.975,len(diff)-1)*diff.sem()
        print(b,diff.mean(),diff.mean()-half,diff.mean()+half)
