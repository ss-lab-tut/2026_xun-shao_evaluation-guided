from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t

data=pd.read_csv(Path(__file__).with_name('welfare_results.csv'))
assert len(data)==240 and not data.duplicated(['seed','scenario','mode']).any()
assert np.allclose(data.query("mode=='known'").expected,data.query("mode=='known'").optimum)
assert (data.payout<=64*35).all() and (data.max_regret_bound>=0).all()
for scenario,group in data.groupby('scenario'):
    print(scenario)
    summary=group.groupby('mode')[['expected','optimum','realized','kWh','payout','harmed','reached','max_regret_bound']].mean()
    summary['percent']=100*summary.expected/summary.optimum
    print(summary.round(4).to_string())
    print('max across regions',group.groupby('mode').max_regret_bound.max().to_dict())
    scores=group.pivot(index='seed',columns='mode',values='expected')
    for baseline in ('volume','welfare','frozen','known'):
        diff=scores.certified-scores[baseline]
        half=t.ppf(.975,len(diff)-1)*diff.sem()
        print(baseline,round(diff.mean(),3),round(diff.mean()-half,3),round(diff.mean()+half,3))
