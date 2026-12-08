from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t

path=Path(__file__).resolve().parent
d=pd.read_csv(path/'public_cells.csv')
ids=['seed','cell','hi','mode']
assert len(d)==12*64*2*5 and not d.duplicated(ids).any()
assert (d.kWh<=1+1e-8).all() and (d.paid<=55*d.kWh+1e-8).all()
pivot=d.pivot(index=ids[:-1],columns='mode',values='welfare')
assert (pivot.max(axis=1)<=pivot.oracle+1e-7).all()
control=pivot.xs(.5,level='hi')
assert np.allclose(control.fixed,control['update'])
assert d.query("mode=='fixed'").switched.max()==0
assert d.query("mode=='oracle'").obedience_gap.max()<1e-7
cols='welfare kWh paid obedience_count learned_count refused switched'.split()
maxcols='obedience_gap learned_gap maxpay'.split()
summary=d.groupby(['seed','hi','mode']).agg({**dict.fromkeys(cols,'sum'),**dict.fromkeys(maxcols,'max')}).reset_index()
summary.to_csv(path/'public_regions.csv',index=False)
for hi,g in summary.groupby('hi'):
    print('high-link probability',hi)
    print(g.groupby('mode')[cols].mean().round(4).to_string())
    print(g.groupby('mode')[maxcols].max().round(5).to_string())
    x=g.pivot(index='seed',columns='mode',values='welfare')
    diff=x['update']-x.fixed
    half=t.ppf(.975,len(diff)-1)*diff.sem()
    print('welfare difference',diff.mean(),diff.mean()-half,diff.mean()+half)
    print('oracle percentage',100*x['update'].mean()/x.oracle.mean())
