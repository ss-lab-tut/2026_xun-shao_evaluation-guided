"""Cost sensitivity for the coupled replay only. Not a multicast network replay."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t

def interval(v):
    margin=t.ppf(.975,len(v)-1)*np.std(v,ddof=1)/np.sqrt(len(v))
    return v.mean()-margin,v.mean()+margin

def compute():
    ev=Path(__file__).resolve().parents[1]/'evidence'
    df=pd.read_csv(ev/'timing.csv')
    rows=[]
    for (year,arm),g in df.groupby(['year','arm']):
        k=g.set_index(['schedule','seed']).sort_index()
        a=k.loc['deferred']
        b=k.loc['learned']
        assert a.index.equals(b.index) and len(a)==32
        extra=b.tx-a.tx
        avoided=a.polls-b.polls
        rounds=a['rounds']-b['rounds']
        assert avoided.mean()>0 and rounds.mean()>0
        cost_a=a.tx-a.polls+a['rounds']
        cost_b=b.tx-b.polls+b['rounds']
        for price in (1,1.25,1.5,2):
            delta=extra-(price-1)*avoided
            rows.append([year,arm,price,1+extra.mean()/avoided.mean(),cost_a.mean(),cost_b.mean(),
                         delta.mean(),*interval(delta),int((delta<0).sum())])
    out=pd.DataFrame(rows,columns='year arm poll_weight break_even ideal_group_late ideal_group_timed delta lo hi wins'.split())
    out.to_csv(ev/'poll_cost.csv',index=False,float_format='%.8f')
    print(out.query("poll_weight==1.5").round(3).to_string(index=False))
if __name__=='__main__':compute()
