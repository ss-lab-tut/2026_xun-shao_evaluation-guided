import numpy as np,pandas as pd,json
from pathlib import Path
prices=pd.read_csv('daily_price.csv'); pv=pd.read_csv('daily_pv_yield.csv')
values=pv.iloc[:,5:].to_numpy(float); assert list(prices.date)==list(pv.columns[5:])
eligible=np.isfinite(values[:,:275]).all(axis=1)
# Complete monitoring required also in replay; check count separately.
print('complete train/full',eligible.sum(),np.isfinite(values).all(axis=1).sum())
v=values[eligible];assert np.isfinite(v).all()
order=np.argsort(-v[:,:275].mean(1),kind='stable');v=v[order];y=(v>=3).astype(int)
cut=(len(v)+1)//2
pi=prices.evening_rrp.to_numpy();th=np.median(pi[:275]);z=(pi>=th).astype(int)
tar=[pi[:275][z[:275]==i].mean() for i in (0,1)]
pz=[[np.mean(z[1:275][z[:274]==i]==j) for j in (0,1)] for i in (0,1)]
ys={};persistence=[]
for name,G in zip('LH',[y[:cut,:275],y[cut:,:275]]):
    p=G.mean();cor=np.corrcoef(G);c=np.nanmean(cor[np.triu_indices(len(G),1)])
    lag=np.mean((G[:,1:]-p)*(G[:,:-1]-p))/(p*(1-p))
    ys[name]=dict(p=p,mean_pairwise_corr=c);persistence.append(lag/c)
cal=dict(P_Z=pz,price_ratio=tar[1]/tar[0],threshold=th,y=ys,persist=float(np.clip(np.mean(persistence),0,1)))
Path('fit.json').write_text(json.dumps(cal,indent=2))
np.savetxt('trace.txt',np.column_stack([z,y.T]),fmt='%d')
print(cal,len(y),cut)
