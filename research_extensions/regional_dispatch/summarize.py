"""Summarize household audits and paired differences across independent regions."""
import sys
from pathlib import Path
import pandas as pd
from scipy.stats import t

out = Path(sys.argv[1])
d = pd.read_csv(out/'households.csv')
assert len(d)==12*2*4*256 and not d.duplicated(['seed','scenario','mode','home']).any()
d['seen'] = d.arrivals>0
d['refuse'] = d.max_gain_refuse>1e-9
d['switch'] = d.max_gain_switch>1e-9
d['regular'] = d.max_gain_refuse_regular>1e-9
d['one_yen'] = d.max_gain_refuse>1
s = d.groupby(['scenario','mode','seed']).agg(
    daily_kWh=('kWh_day','first'), seen=('seen','sum'), refuse=('refuse','sum'),
    switch=('switch','sum'), regular=('regular','sum'), one_yen=('one_yen','sum'),
    largest_yen=('max_gain_refuse','max'), messages=('total_requested','first'),
    received=('total_received','first'), arrivals=('arrivals','sum')).reset_index()
assert (s.received==s.arrivals).all() and (s.daily_kWh*240<=s.received+1e-8).all()
assert (s.messages<=240*64).all()
s['compliance']=s.daily_kWh*240/s.received
s.to_csv(out/'replicas.csv',index=False)
print(s.groupby(['scenario','mode'])[['daily_kWh','seen','refuse','switch','regular','one_yen','largest_yen','compliance']].mean().round(3))
for scenario,rows in s.groupby('scenario'):
    paired=rows.pivot(index='seed',columns='mode',values='daily_kWh')
    for ref in ('physical','calibrated','oracle'):
        diff=paired.learning-paired[ref]
        half=t.ppf(.975,len(diff)-1)*diff.sem()
        print(scenario,ref,*(round(x,3) for x in (diff.mean(),diff.mean()-half,diff.mean()+half)))
