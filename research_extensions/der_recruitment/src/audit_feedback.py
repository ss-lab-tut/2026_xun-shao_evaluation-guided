"""No C++ simulator import. Audit the closed-loop ledgers and the equality claim."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[1]
def key(y,s,a,l,m,h):
    return root/'runs'/f'{y}_{s}_{a}_{l}_{m}_{h}.npz'

def audit():
    pairs=0
    days=0
    for phase,count in [('pilot',256),('fit',32),('test',576),('adaptive',128),('price',128)]:
        rows=pd.read_csv(root/'evidence'/f'{phase}.csv')
        assert len(rows)==count and not rows.duplicated('year seed arm link mode high'.split()).any()
        for r in rows.itertuples():
            with np.load(key(r.year,r.seed,r.arm,r.link,r.mode,r.high)) as z:
                d,u,f=z['d'],z['u'],z['f']
                if r.mode=='adaptive':
                    assert z['routes'].shape==(245,44)
            assert d.shape==(245,19) and u.shape==(256,10) and f.shape==(245,13)
            assert (d[:,4]<=d[:,3]+1e-8).all() and (d[:,3]<=20.98150001).all()
            assert d[:,11].min()>=-1e-8 and u[:,4].max()<=20+1e-8
            assert np.array_equal(d[:,0],np.arange(119,364))
            assert (d[:,1]<=d[:,8]).all() and d[:,8].max()<=10
            np.testing.assert_allclose(d[:,[1,4,5,12,16]].sum(0),u[:,[3,8,4,1,2]].sum(0),atol=1e-7,rtol=0)
            np.testing.assert_allclose(d[:,[1,2,6,4]].sum(0),[r.energy,r.tx,r.idle,r.payment],atol=1e-7,rtol=0)
            assert r.miss==(d[:,1]<10).sum() and r.pass10==int(r.miss<=24)
            assert f[:,1].sum()==r.polls and f[:,0].sum()==r.poll_days
            if r.mode in ('defer','adaptive'):
                with np.load(key(r.year,r.seed,r.arm,r.link,'dense',r.high)) as z:
                    ref=z['d']
                    keep=np.delete(np.arange(19),[2,3,7])
                    np.testing.assert_array_equal(d[:,keep],ref[:,keep])
                    np.testing.assert_array_equal(u,z['u'])
                    np.testing.assert_array_equal(d[:,2]-ref[:,2],f[:,4])
                    if r.mode=='defer':
                        np.testing.assert_array_equal(f[:,4],np.where(f[:,0]>0,f[:,1],-f[:,2]))
                    if r.mode=='adaptive':
                        np.testing.assert_array_equal(z['routes'][:,:],np.load(key(r.year,r.seed,r.arm,r.link,r.mode,r.high))['routes'])
                assert f[:,8].sum()==0
                pairs+=1
            days+=len(d)
        print('verified',phase,len(rows),flush=True)
    print('checked',days,'scored days;',pairs,'paired periods;',pairs*245,'paired days')

if __name__=='__main__':audit()
