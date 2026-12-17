"""Derive assignment rows from 512 traces and reconstruct the offline energy envelope."""
from replay import BASE, OUT, ARMS, dataset, pd, np
from hashlib import sha256
def upper(d):
    soc=np.full(len(d['id']),3.)
    eff=np.sqrt(.9)
    r=[]
    for i,row in enumerate((d['pv']*.001-d['use']*.001).transpose(1,2,0)):
        for j,x in enumerate(row):
            if j==34 and i>=119:
                r.append(soc*eff>=1)
            soc=np.clip(soc+np.where(x>0,x*eff,x/eff),0,6)
    return np.array(r)
def collect():
    rows=[]
    for y in (11,12):
        z=dataset(y)
        bound=upper(z)
        for s in range(26001,26033):
            idx=np.random.default_rng(s).permutation(len(z['id']))[:256]
            available=bound[:,idx].sum(1)
            scarce=available<10
            for arm in ARMS:
                with np.load(OUT/f'{y}_{s}_{arm}.npz') as f:
                    d,u=f['days'],f['users']
                assert np.array_equal(z['id'][idx],u[:,0])
                assert d.shape==(245,19) and np.array_equal(d[:,0],np.arange(119,364))
                assert np.all((d[:,1]<=np.minimum(available,10))&(d[:,1]<=d[:,8]))
                np.testing.assert_allclose(d[:,[1,4,5,12,16]].sum(0),u[:,[3,8,4,1,2]].sum(0),rtol=0,atol=1e-7)
                assert (d[:,4]<=d[:,3]+1e-9).all() and d[:,3].max()<=20.98150001
                assert d[:,11].min()>=-1e-9 and u[:,4].max()<=20+1e-8
                miss=int((d[:,1]<10).sum())
                row=dict(year=y,seed=s,method=arm,miss=miss,pass10=int(miss<=24),full=10*(245-miss),
                    energy=d[:,1].sum(),tx=d[:,2].sum(),idle=d[:,6].sum(),total_hours=d[:,5].sum(),
                    max_hours=u[:,4].max(),payment=d[:,4].sum(),max_liability=d[:,3].max(),profit=u[:,5].sum(),
                    lower=int(scarce.sum()),scarce_tx=d[scarce,2].sum(),scarce_energy=d[scarce,1].sum(),
                    accept=(d[:,16]<10).sum(),reply=((d[:,16]>=10)&(d[:,15]<10)).sum(),
                    budget=((d[:,15]>=10)&(d[:,8]<10)).sum(),command=((d[:,8]>=10)&(d[:,1]<10)).sum())
                rows.append(row)
    pd.DataFrame(rows).to_csv(OUT/'assignments.csv',index=False,float_format='%.9f')
if __name__=='__main__':collect()
