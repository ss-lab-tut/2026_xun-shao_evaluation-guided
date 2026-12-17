"""Regenerate corrected silent pilot rows from V3 closed-loop records."""
import pandas as pd,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
path=root/'evidence/pilot.csv'
df=pd.read_csv(path,float_precision='round_trip')
for i,row in df[df['mode']=='silent'].iterrows():
    p=root/'runs'/f'{row.year}_{row.seed}_Learned_silent_225.npz'
    with np.load(p) as z:
        d,f=z['d'],z['f']
        assert d[:,1].sum()==row.energy
        np.testing.assert_allclose([d[:,4].sum(),d[:,6].sum()],[row.payment,row.idle],atol=1e-7)
        assert (f[:,4]==-f[:,2]).all()
        assert (f[:,0:2]==0).all()
        df.loc[i,['tx','poll_days','polls']]=[d[:,2].sum(),0,0]
df.to_csv(path,index=False)
