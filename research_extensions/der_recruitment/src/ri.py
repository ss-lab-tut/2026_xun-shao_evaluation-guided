"""Li, Hu & Li arXiv:2003.09505, experiment 6.1, Fig.1/2. No household battery or extra constraints here."""
from pathlib import Path
import sys
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
from annual import verify
def targets():
 p=Path('../inputs/rhode.xlsx')
 verify(p,'d8b5595b3a0acf28edb25ee8eeec18d81dab35f9')
 d=pd.read_excel(p,sheet_name='RI');d=d[d.Date.dt.month.between(6,9)]
 x=d.pivot(index='Date',columns='Hr_End',values='RT_Demand')
 assert x.shape==(122,24) and x.notna().all().all()
 def gap(y):
  j=np.argmax(y,axis=1);assert j.min()>0
  return (y[np.arange(len(y)),j]-y[np.arange(len(y)),j-1])*50
 daily=gap(x.values);fixed=gap(x.values.mean(0,keepdims=True))[0]
 out=pd.DataFrame(dict(date=x.index,fixed=fixed,daily=daily))
 out.to_csv('targets.csv',index=False)
 return out[['fixed','daily']].values.T
def top(o,w,d):
 if d<.5:return o[:0]
 return o[:1+np.searchsorted(np.cumsum(w[o]),d-.5,side='right')]
def trial(seed):
 rng=np.random.default_rng(seed+52112);ts=np.random.default_rng(seed+96010)
 p=rng.random(3000);actual=rng.random((122,len(p)))<p
 pred=np.argsort(-p)
 out=np.empty((2,122,4,4))
 for b,D in enumerate(ds):
  sums=np.zeros((3,len(p)));nums=sums.copy();next_i=0
  for ix,d in enumerate(D):
   if next_i<len(p):
    n=min(len(p),int(np.ceil(2*d)));aa=cc=np.arange(next_i,next_i+n)%len(p);next_i+=n
   else:
    mu=sums[:2]/nums[:2];ucb=np.minimum(1,mu+np.sqrt((1.25*np.log(ix+1))/nums[:2]))
    aa=top(np.argsort(-ucb[0],kind='stable'),mu[0],d)
    cc=top(np.argsort(-ucb[1],kind='stable'),ucb[1],d)
   samp=ts.beta(1+sums[2],1+nums[2]-sums[2])
   ss=top(np.argsort(-samp),samp,d)
   oracle=top(pred,p,d)
   for j,ids in enumerate([aa,cc,ss,oracle]):
    y=actual[ix,ids]
    if j<3:
     sums[j,ids]+=y;nums[j,ids]+=1
    pr=p[ids];el=(pr.sum()-d)**2+pr@(1-pr)
    out[b,ix,j]=[el,y.sum(),len(ids),(y.sum()-d)/d]
 assert (out[:,:,:3,0]-out[:,:,3:,0]).min()>-1.e-7
 return out
if __name__=='__main__':
 ds=targets()
 from multiprocessing import get_context
 with ProcessPoolExecutor(4,mp_context=get_context('fork')) as pool:
  rows=[]
  for i,res in enumerate(pool.map(trial,range(int(sys.argv[1])))):
   rows.append(res)
   if i%100==99:print(i+1,flush=True)
 np.savez_compressed('native.npz',metrics=np.array(rows))
