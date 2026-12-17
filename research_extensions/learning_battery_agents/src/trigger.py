"""Train one feeder-level trigger solely from y10 and keep it fixed."""
import numpy as np,os
from pathlib import Path
from sklearn.ensemble import ExtraTreesRegressor
P=Path(__file__).resolve().parents[1]
def features(y):
    z=np.load(Path(os.environ.get('DER_INPUTS',P.parent/'der_recruitment'/'inputs'))/f'y{y}.npz')
    pv,load=[z[k][:256].mean(0)*.001 for k in ('pv','use')]
    g=np.maximum(load[:,34:38]-pv[:,34:38],0)*256
    req=np.array([0 if i<7 else .5*np.clip(np.rint(g[i-7:i].mean(0)/25),2,8).sum() for i in range(len(g))])
    # Half-hour index 32 ends at 16:30. No evening samples used from today.
    a=[v[:,k:33].sum(1) for k in (28,24,12,31) for v in (pv,load,pv-load)]
    return np.column_stack(a+[req])
paths=[P/'runs'/f'10_{s}_{i}_{m}_128_2_100_0_0.csv' for s in range(42001,42005) for i in (0,1) for m in (2,6)]
labels=np.array([np.loadtxt(f,delimiter=',')[:,8].reshape(-1,4).max(1) for f in paths]).mean(0)
model=ExtraTreesRegressor(n_estimators=200,min_samples_leaf=5,random_state=621,n_jobs=1)
model.fit(features(10)[119:],labels)
scores=[]
for y in (10,11,12):
    x=features(y)
    scores.append(np.column_stack([-x[:,0],model.predict(x),-x[:,8],-x[:,6],-x[:,2],-x[:,3]]))
# Choose 15%, 25%, 10% alarm frequency on y10 for every trigger.
cuts=np.vstack([np.quantile(scores[0][119:],q,axis=0) for q in (.85,.75,.90)])
for y,r in zip([10,11,12],scores):
    flags=np.hstack([(r>cut).astype(int) for cut in cuts])
    print(y,flags[119:].sum(0))
    np.savetxt(P/'outputs'/f'triggers{y}.txt',flags,fmt='%d')
