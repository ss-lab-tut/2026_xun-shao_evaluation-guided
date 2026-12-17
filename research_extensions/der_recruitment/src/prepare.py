import pandas as pd,numpy as np,sys
from pathlib import Path
src=Path(sys.argv[1])
meta=pd.read_csv(src/'capacity_estimation_GG_pred.csv').set_index("Customer")
if (src/'both2.csv').exists():
 raw=pd.concat([pd.read_csv(f,header=None,index_col=0) for f in src.glob('both*.csv')])
else:
 pv=pd.read_csv(src/'pv_norm_cap_v2.csv',index_col=0)
 net=pd.read_csv(src/'nc_norm_maxexp_v2.csv',index_col=0)
 assert pv.index.equals(net.index)
 ids=pv.index.str.split('_').str[0].astype(int)
 norm=meta.reindex(ids)
 x=pv.values*norm.cap_real.values[:,None]*500
 y=x+net.values*norm.max_export.values[:,None]*500
 raw=pd.DataFrame(np.floor(np.hstack([x,y])+.5),index=pv.index).dropna()
excl=[1,2,3,6,7,8,9,11,22,24,26,29,41,57,61,79,91,92,94,97,103,115,116,135,138,146,150,158,187,190,203,229,231,234,245,249,250,252,265,266,275,286,300]
days=pd.date_range('2012-07-02',periods=364)
keys=[k for k in range(1,301) if k not in excl]
assert raw.index.is_unique
ix=[f"{k}_{d.strftime('%d/%m/%Y')}" for k in keys for d in days]
a=raw.reindex(ix).values.reshape(len(keys),364,96)
keep=np.isfinite(a).all((1,2))
print(raw.shape,len(keys),keep.sum(),'missing hh:',np.array(keys)[~keep])
a=a[keep];keys=np.array(keys)[keep];print('negative intervals', (a<0).sum(),'min Wh',np.min(a),'correction kWh',-a[a<0].sum()/1000)
gen=np.maximum(0,a[:,:,:48]);cons=np.maximum(0,a[:,:,48:])
print('unique pv',len(np.unique(gen.reshape(len(a),-1),axis=0)))
print('mean daily pv kWh, gross load kWh',gen.sum(2).mean()/1000,cons.sum(2).mean()/1000)
print('worst negative per home',sorted(a.min((1,2)))[:10])
if (src/'pv.csv').is_file():
 old=pd.read_csv(src/'pv.csv').set_index('customer').loc[keys]
 daily=old.iloc[:,5:].values*old.capacity_kWp.values[:,None]
 print('max daily difference vs original PV kWh',np.nanmax(abs(daily-gen.sum(2)/1000)))
links=[]
for l in open(src/'fit' if (src/'fit').exists() else src/'FIT-IoTLAB_dataset'):
 if ':' in l and ',' in l:
  tr=[list(map(int,x.split(','))) for x in l.split(':')[1].strip('|\n ').split('|')]
  links.append(np.array(tr)[:,2])
assert len(links)==267 and set(np.concatenate(links))=={0,1}
print('links',len(links),'packets',sum(map(len,links)),'mean loss unweighted',np.mean([1-v.mean() for v in links]))
lens=np.array(list(map(len,links)))
traces=np.zeros((len(links),max(lens)),bool)
for row,v in zip(traces,links):row[:len(v)]=v
assert len(keys)>=256
np.savez_compressed(src/'measured.npz',pv=gen.astype('int32'),use=cons.astype('int32'),id=keys,dates=days.values,cap=meta.loc[keys].cap_real.values,traces=traces,lens=lens)
