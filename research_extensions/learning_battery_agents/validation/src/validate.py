from pathlib import Path
import pandas as pd, numpy as np, json
root=Path('results')
base=pd.read_csv(root/'base.csv')
assert not base.duplicated(['year','seed','local','rank']).any()
for r in base.itertuples():
    stem=f'{r.year}_{r.seed}_{r.local}_{r.rank}_128_2_100_0_2300_-1_0'
    x=np.loadtxt('runs/'+stem+'.csv',delimiter=',')
    a=np.loadtxt('runs/'+stem+'_homes.csv',delimiter=',')
    delta=x[:,23]-(x[:,22]-x[:,5])
    assert np.isclose(np.clip(delta,0,x[:,2]).sum(),r.credit)
    assert (delta+1e-8<x[:,2]).reshape(-1,4).any(1).sum()==r.fail
    assert (x[:,9:13].sum()+x[:,25].sum())==r.tx
    assert np.isclose(a[:,2].sum(),r.pay)
    assert np.isclose((a[:,2]-a[:,3]+a[:,4]-a[:,5]+.4*(a[:,7]-a[:,6])).sum(),r.profit)
    if r.local==2:assert r.h0+r.h1+r.h2==245*256
    if r.rank==11:assert r.op0+r.op1+r.op2+r.op3==980
for name,i,m in [('confirm',2,11),('regconfirm',1,9)]:
    df=pd.read_csv(root/(name+'.csv'))
    for row in df.itertuples():
        for n,profit in [(-1,row.baseline),(row.home,row.deviation)]:
            path=Path(f'runs/{row.year}_{row.seed}_{i}_{m}_128_2_100_0_2300_{n}_{int(n!=-1)}_homes.csv')
            v=np.loadtxt(path,delimiter=',')[row.home]
            p=v[2]-v[3]+v[4]-v[5]+.4*(v[7]-v[6])
            assert abs(p-profit)<1e-6 and (n<0 or v[10]==0)
        assert abs(row.gain-row.deviation+row.baseline)<1e-6
w=pd.read_csv(root/'udp.csv')
assert w.unexpected.sum()==0
assert json.loads((root/'expected.json').read_text())[1]==2
print('Checked main trajectories, both sets of deviation retests and UDP counters.')
fx=pd.read_csv(root/'fixed.csv')
for a in fx.itertuples():
    for v,target in [(-1,a.baseline),(a.home,a.deviation)]:
        stem=f'cache/fixed_runs/runs/{a.year}_{a.seed}_1_9_128_2_100_0_2300_{v}_{int(v>=0)}'
        h=np.loadtxt(stem+'_homes.csv',delimiter=',')[a.home]
        assert abs(h[2]-h[3]+h[4]-h[5]+.4*(h[7]-h[6])-target)<1e-6
        if v<0:
            x=np.loadtxt(stem+'.csv',delimiter=',')
            assert int(x[:,8].reshape(-1,4).any(1).sum()<=24)==a.pass10
print('Checked daily price experiment.')
