"""Brute force independent check of all two-home LP devices and physical outputs."""
from assess import *
import subprocess
def exhaustive(z,p):
    mix=p.reshape(4,4)
    table=z.mean(0)[:,:2].reshape(4,4,2)
    ret=np.zeros(2)
    for i in range(2):
        a,w=(table[:,:,0],mix) if not i else (table[:,:,1].T,mix.T)
        x=np.array(list(product(range(4),repeat=4)))
        v=((a[x]-a)*w).sum((1,2))
        ret=np.maximum(ret,[v[np.ptp(x,axis=1)==0].max(),v.max()])
    return ret
df=pd.read_csv('results/performance.csv')
for (m,y),d in df.groupby(['mode','year']):
    z=load(m,y)
    for r in d.itertuples():
        fit={'train':z[:32],'test':z[:32],'test_oracle':z[32:],'all':z}[r.sample]
        ev=z[32:] if r.sample=='test' else fit
        p=np.eye(16)[0] if r.device=='unchanged' else select(fit,r.device)
        assert np.allclose(exhaustive(ev,p),[r.cce,r.ce],atol=1e-7)
        assert np.allclose(ev.mean(0).T@p,[getattr(r,k) for k in fields],rtol=1e-9,atol=1e-7)
        if r.device!='unchanged':
            assert np.max(np.asarray(constraints(fit))@p)<1e-6
d=pd.read_csv('results/audit0.csv')
for y in [11,12]:
    a=d.query('year==@y and action==0').set_index('home')
    z=load(9,y)[32,0]
    assert np.allclose(z[[0,1,2,4,5,6]],[a.u[11],a.u[243],a.credit[0],a.sends[0],a.fail[0],a.pay[0]],rtol=0,atol=1e-7)
    for i,j in [(11,4),(243,1)]:
        for b in range(4):
            row=d.query('year==@y and action==@b and home==@i').iloc[0]
            assert np.allclose(load(9,y)[32,j*b,[int(i==243),2,4,5,6]],row[['u','credit','sends','fail','pay']].values,atol=1e-7,rtol=0)
print(len(df),'LP evaluations verified by exhaustive maps, both district baselines and unilateral paths agree')
prefix=Path('../validation/runs/11_49001_1_9_128_2_100_0_2300_-1_0.csv')
if prefix.exists() and Path('cache/game').exists():
    z=np.loadtxt(prefix,delimiter=',')
    h=np.loadtxt(str(prefix)[:-4]+'_homes.csv',delimiter=',')
    r=np.fromstring(subprocess.check_output(['cache/game','11','49001','9','0','1']).decode(),sep=',')[5:]
    targets=z[:,2].reshape(-1,4)
    miss=z[:,8].reshape(-1,4).max(1)
    v=[h[11,8],h[243,8],z[:,7].sum(),targets[miss==0].sum(),z[:,9:13].sum()+z[:,25].sum(),miss.sum(),z[:,13].sum()+.65*z[:,24].sum(),h[:,8].sum(),z[:,24].sum()]
    print('previous raw trace residuals',r-v)
    assert np.max(abs(r-v))<1e-6
for m in (1,2,3,9):
    f=pd.read_csv('results/fleet.csv' if m==2 else f'results/fleet{m}.csv')
    assert len(f)==2048 and not f.duplicated(['year','home','action']).any()
    for y in (11,12):
        a=f.query('year==@y and advised==action').sort_values('home')
        d=load(2,y)
        p=select(d[:32],'CE')
        v=load(m,y)[32,p.argmax()]
        assert len(a)==256 and np.allclose(a[['credit','sends','fail','pay']].values,v[[2,4,5,6]],atol=1e-7,rtol=0)
        assert np.isclose(a.u.sum(),v[7],atol=1e-7,rtol=0)
ch=pd.read_csv('results/choose.csv')
assert len(ch)==11
candidates=ch.groupby('mode').filter(lambda q:len(q)==2).groupby('mode')['observed'].max()
assert candidates.idxmin()==2
for y in (11,12):
    x=ch.query('mode==2 and year==@y').iloc[0]
    z=load(2,y)
    p=select(z[:32],'CE')
    assert pack(p)==x.rule and np.max(exhaustive(z[32:],p))<1e-7
    assert abs(x.observed-max(audit(u(h),p)[2] for h in np.array_split(z[:32],2)))<1e-7
print('All four fleet exports and M2 selection verified.')
