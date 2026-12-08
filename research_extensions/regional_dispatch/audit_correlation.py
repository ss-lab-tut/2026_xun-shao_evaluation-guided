from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
rows=pd.read_csv(Path(__file__).with_name('correlation_results.csv'))
keys=['seed','change','adaptive','demand','method']
assert len(rows)==24*2*2*4*4 and not rows.duplicated(keys).any()
assert (rows.messages<=64).all() and (rows.kWh<=rows.activations).all()
assert np.allclose(rows.payout,35*rows.kWh)
assert (rows.excess<=rows.kWh).all() and (rows.excess>=0).all()
assert rows.groupby(keys[:-1]).messages.nunique().max()==1
def paired(label, a, b):
    diff=a-b
    half=t.ppf(.975,len(diff)-1)*diff.sem()
    print(label,*(round(x,3) for x in [diff.mean(),diff.mean()-half,diff.mean()+half]))
for change in (False,True):
    for demand in (12,24,40,64):
        group=rows[(rows.change==change)&(rows.demand==demand)]
        table=group[group.adaptive].pivot(index='seed',columns='method',values='welfare')
        print('change',change,'demand',demand)
        print(group[group.adaptive].groupby('method')[['welfare','kWh','excess','hurt']].mean().round(3).to_string())
        for method in ['iid_matched','iid_tuned','deterministic']:
            paired(method,table.joint,table[method])
        paired('B update',table.joint,group[(~group.adaptive)&(group.method=='joint')].set_index('seed').welfare)
