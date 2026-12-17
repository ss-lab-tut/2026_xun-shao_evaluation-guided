import sys,numpy as np,pandas as pd
from pathlib import Path
from scipy.stats import t
from itertools import product
def native():
 a=np.load('native.npz')['metrics']
 assert a.shape==(1000,2,122,4,4)
 x=pd.read_csv('targets.csv')
 ts=x[['fixed','daily']].values.T
 assert np.allclose(a[...,3],a[...,1]/ts[None,:,:,None]-1)
 rows=[];days=[]
 for j,scheme in enumerate(['fixed','daily']):
  for k,key in enumerate(['CUCB-Avg','CUCB','TS','oracle']):
   z=a[:,j,:,k];reg=z[:,:,0]-a[:,j,:,3,0]
   assert reg.min()>-1e-6
   total=reg.sum(1)
   rows.append([scheme,key,ts[j].mean(),total.mean(),total.std(ddof=1)/np.sqrt(len(total)),np.sqrt(z[:,:,0].mean()),z[:,:,2].mean(),np.abs(z[:,:,3]).mean()*100])
   for d in range(122):
    days.append([scheme,key,x.date.iloc[d],ts[j,d],reg[:,:d+1].sum(1).mean(),z[:,d,1].mean(),*np.percentile(z[:,d,3],[5,95])])
 b=pd.DataFrame(rows,columns='scheme policy target cumRegret SE RMS_kW invitations MAPE'.split());b.to_csv('native_summary.csv',index=False);print(b.round(3).to_string(index=False))
if __name__=='__main__':native()
