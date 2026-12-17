"""Serialize conservative schedules on a dedicated, collision-free TDMA channel."""
from pathlib import Path
import pandas as pd
import numpy as np
from results3 import load,root,v

def build():
    allruns=load()
    screens=[]
    # All invitations and all request+ack slots fit into one 5 s interval
    # if this upper bound fits. The actual protocol has three separate waves.
    for r in allruns.query("block in ['holdout','front']").itertuples():
        with np.load(root/'runs'/f'{r.year}_{r.seed}_{r.arm}_{r.mode}_{r.high}.npz') as z:
            d,l=z['d'],z['l']
        worst=d[:,12]*9+l[:,0]*6
        assert (worst>=d[:,12]+l[:,3]+l[:,4]).all()
        for k in (100,250,500,1000):
            seconds=worst*(96*8/(k*1000)+.00025)
            screens.append([r.year,r.mode,r.seed,k,seconds.max(),(seconds>5).sum()])
    df=pd.DataFrame(screens,columns='year mode seed kbps max_s uncertified_days'.split())
    df.groupby(['year','mode','kbps']).agg(worst_s=('max_s','max'),uncertified=('uncertified_days','sum')).reset_index().to_csv(v/'slots.csv',index=False,float_format='%.6f')
    print('Upper bounds for 256 invitations including all retries and gaps')
    for k in (100,250,500,1000):
        slot=96*8/(1000*k)+.00025
        # V2: one invitation, four immediate status slots, one poll, four deferred status slots.
        print(k,round(256*10*slot,4),round(256*15*slot,4))
if __name__=='__main__':build()
