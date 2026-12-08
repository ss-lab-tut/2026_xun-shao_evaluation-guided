"""Sanity checks and summaries; shared model, not an independent replication."""
from pathlib import Path
import pandas as pd
from scipy.stats import t

root=Path(__file__).parent
for name,seeds,grid in [('sweep',range(108,120),range(7)),
                        ('holdout',range(120,132),range(7)),
                        ('confirmation',range(132,144),[5,6])]:
    frame=pd.read_csv(root/f'cap_margin_{name}.csv')
    assert set(zip(frame.seed,frame.margin))=={(s,m) for s in seeds for m in grid}
    assert len(frame)==len(seeds)*len(grid) and frame.max_pay.max()<=35+1e-7
    assert (frame.paid<=35*frame.kWh+1e-7).all()
    print(name)
    report=frame.groupby('margin').agg({'welfare':'mean','kWh':'mean','paid':'mean',
        'objections':'sum','learned_objections':'sum','refused':'sum','moves':'sum'})
    print(report.round(3).to_string())
    for field in ('kWh','welfare'):
        table=frame.pivot(index='seed',columns='margin',values=field)
        lower=4 if 4 in grid else 5
        diff=table[lower]-table[6]
        interval=t.ppf(.975,len(diff)-1)*diff.sem()
        print(field,f'{lower} minus 6',diff.mean(),diff.mean()-interval,diff.mean()+interval)
