"""Audit the released 704 period traces without the simulator or source datasets."""
from pathlib import Path
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

def audit():
    homes={}
    n=0
    for name in ('assignments','equal'):
        df=pd.read_csv(ROOT/'results'/f'{name}.csv')
        for r in df.itertuples():
            key=str(r.year) if name=='assignments' else 'equal_'+r.dataset
            filename=f'{key}_{r.seed}_{r.method}.npz'
            with np.load(ROOT/'runs'/filename,allow_pickle=False) as f:
                d,u=f['days'],f['users']
            assert d.shape==(245,19) and u.shape==(256,10),filename
            assert np.isfinite(d).all() and np.isfinite(u).all(),filename
            assert np.array_equal(d[:,0],np.arange(119,364))
            assert np.unique(u[:,0]).size==256
            np.testing.assert_array_equal(homes.setdefault(r.seed,u[:,0]),u[:,0])
            assert (d[:,4]<=d[:,3]+1e-8).all() and d[:,3].max()<=20.98150001
            assert d[:,11].min()>=-1e-8 and u[:,4].max()<=20+1e-8
            assert (d[:,6]<=d[:,5]+1e-8).all() and (d[:,6]>=0).all()
            assert (d[:,1]<=d[:,8]).all() and (d[:,8]<=10).all()
            np.testing.assert_allclose(d[:,[1,4,5,12,16]].sum(0),u[:,[3,8,4,1,2]].sum(0),atol=1e-7,rtol=0)
            np.testing.assert_allclose(d[:,[1,2,6,4]].sum(0),[r.energy,r.tx,r.idle,r.payment],atol=1e-7,rtol=0)
            miss=int((d[:,1]<10).sum())
            assert miss==r.miss and int(miss<=24)==r.pass10
            if name=='assignments':
                assert r.full==10*(245-miss)
                np.testing.assert_allclose([d[:,5].sum(),u[:,4].max(),d[:,3].max(),u[:,5].sum()],
                    [r.total_hours,r.max_hours,r.max_liability,r.profit],atol=1e-7,rtol=0)
                remain=d[:,[16,15,8,1]]<10
                counts=np.bincount(remain[remain[:,-1]].argmax(axis=1),minlength=4)
                np.testing.assert_array_equal(counts,[r.accept,r.reply,r.budget,r.command])
            n+=1
    assert n==704
    print(f'Checked {n} traces, {245*n} scored days. The physical floor requires separate input data.')
if __name__=='__main__': audit()
