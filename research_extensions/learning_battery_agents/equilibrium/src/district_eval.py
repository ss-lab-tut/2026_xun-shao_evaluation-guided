import numpy as np,pandas as pd
from pathlib import Path
def evaluate():
    all_deltas=[];regional=[]
    for st in (0,1):
        f=Path(f'results/audit{st}.csv')
        if not f.exists():continue
        for yr,z in pd.read_csv(f).groupby('year'):
            if len(z)!=1024:continue
            assert z.seed.nunique()==1
            assert not z.duplicated(['home','action']).any()
            default=z.query('action==advised').sort_values('home')
            assert len(default)==256 and all(default[k].nunique()==1 for k in ['credit','sends','fail','pay'])
            a=default.iloc[0];x=z.pivot(index='home',columns='action',values='u')
            gains=x.values-default.u.to_numpy()[:,None]
            for i,g in enumerate(gains):
                all_deltas.append([yr,st,i,default.advised.iloc[i],np.argmax(g),max(g),*g])
            delta=gains.max(1)
            regional.append([yr,st,int(a.seed),int((delta>1e-7).sum()),int((delta>.10).sum()),int((delta>1).sum()),delta.max(),np.argmax(delta),delta.mean(),a.credit,a.sends,a.fail,a.pay])
    pd.DataFrame(all_deltas,columns='year step home original best gap g0 g1 g2 g3'.split()).to_csv('results/all_gaps.csv',index=False,float_format='%.9f')
    df=pd.DataFrame(regional,columns='year step seed profitable over010 over1 maximum id mean credit sends miss pay'.split())
    df.to_csv('results/region.csv',index=False,float_format='%.9f')
    print(df.round(4).to_string(index=False))
if __name__=='__main__':evaluate()
