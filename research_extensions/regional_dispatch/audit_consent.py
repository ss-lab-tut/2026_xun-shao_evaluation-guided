from pathlib import Path
import pandas as pd
from scipy.stats import t

root = Path(__file__).resolve().parent
d = pd.read_csv(root/'consent_results.csv')
prior = pd.read_csv(root/'replicas.csv')
old = d.query("seed < 12 and mode == 'original'").merge(prior.query("mode=='learning'"),on=['seed','scenario'])
assert len(old)==24 and (abs(old.kWh-old.daily_kWh)<1e-10).all()
assert (old.hurt == old.refuse).all() and (old.seen_x == old.seen_y).all()
assert len(d)==240 and not d.duplicated(['seed','scenario','mode']).any()
d['probes_day']=d.probes/240
d['adherence']=d.delivered/d.arrivals
for label, block in d.groupby(d.seed>=12):
    print('Independent seeds 12–23' if label else 'Original seeds 0–11')
    print(block.groupby(['scenario','mode'])[['kWh','hurt','seen','probes_day','yen','adherence']].mean().round(3).to_string())
    for s, group in block.groupby('scenario'):
        w = group.pivot(index='seed',columns='mode',values='kWh')
        for ref in ('original','certified_fixed'):
            diff = w.certified-w[ref]
            half = t.ppf(.975,len(diff)-1)*diff.sem()
            print(s,ref,round(diff.mean(),3),(round(diff.mean()-half,3),round(diff.mean()+half,3)),round(100*w.certified.mean()/w[ref].mean(),3))
