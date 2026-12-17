"""Generate local counterfactual continuation labels. No labels reach the coordinator."""
from pathlib import Path
import numpy as np,sys,os
P=Path(__file__).resolve().parents[1]
N=256; D=364; K=13
def make(y):
    z=np.load(Path(os.environ.get('DER_INPUTS',P.parent/'der_recruitment'/'inputs'))/f'y{y}.npz')
    ids=z['id'][:N]
    pv=z['pv'][:N].astype(float)*.001
    load=z['use'][:N].astype(float)*.001
    # AC deliverable energy: 6 kWh DC at discharge efficiency sqrt(.9)
    net=(pv-load).transpose(1,2,0).copy()
    limit=6*np.sqrt(.9)
    prices=np.array([1. if 34<=t<42 else (.65 if 14<=t<34 else .4) for t in range(48)])
    g=np.minimum(np.arange(K)*.5,limit)
    # Each local value function: 24h operating bill saving versus initially empty.
    out=np.zeros((D,4,N,K))
    for j in range(4):
        b=np.zeros((D-1,N,K))+g
        c=np.zeros_like(b)
        for i in range(1,49):
            k=34+j+i
            a=net[k//48:k//48+D-1,k%48,:,None]
            use=np.minimum(b,np.clip(-a,0,1.5))
            store=np.minimum((limit-b)/.9,np.clip(a,0,1.5))
            c+=(prices[k%48]-.05)*use-.15*store
            b+=.9*store-use
        out[:-1,j]=c-c[:,:,:1]
    # Fixed 28-day empirical scenarios vs local regression on the same 28 labels.
    # On day d even the last slot of day d-2 has a complete 24-hour label.
    dts=z['dates'].astype('datetime64[D]').astype(int)
    wk=((dts+3)%7>=5)*1.
    pred=np.zeros((D,4,N,2,K))
    score=[]
    for j in range(4):
        h=34+j
        X=np.stack([np.broadcast_to(wk[None,:],(N,D)),load[:,:,h],load[:,:,h-4:h].mean(2),
                   load[:,:,:h].mean(2),pv[:,:,h-8:h].mean(2),np.roll(load[:,:,h:h+6].mean(2),1,axis=1),
                   np.roll(load[:,:,h:h+6].mean(2),7,axis=1)],axis=2).transpose(1,0,2)
        # Replace wraparound lags by zero on the first incomplete week.
        # Those rows affect only unused local model predictions during warm-up.
        X[:1,:,-2]=0; X[:7,:,-1]=0
        Y=out[:,j]
        for d in range(30,D):
            past=X[d-29:d-1]; targets=Y[d-29:d-1]
            mu=targets.mean(0)
            center=past.mean(0);sd=past.std(0)+.08
            xx=((past-center)/sd).transpose(1,0,2)
            xt=xx.transpose(0,2,1)
            zz=np.clip((X[d]-center)/sd,-3.,3.)
            model=np.linalg.solve(xt@xx+28*np.eye(7),xt@(targets-mu).transpose(1,0,2))
            est=mu+(zz[:,None,:]@model)[:,0,:]
            grad=np.diff(est,axis=1)/np.diff(g)
            pred[d,j,:,0]=mu
            pred[d,j,:,1,1:]=np.cumsum(np.clip(grad,0,.95)*np.diff(g),axis=1)
    assert np.isfinite(pred).all()
    for t in range(2):
        r=np.diff(pred[119:-1,:,:,t]-out[119:-1],axis=-1)
        score.append(float(np.sqrt((r*r).mean())))
    print(y,'local marginal RMSE, empirical/ridge',score,flush=True)
    # published daily flexible-load schedule tied to previous week's observed net demand
    e=np.maximum(-net[:,34:38].sum(2),0)
    target=np.array([np.zeros(4) if i<7 else np.clip(np.rint(e[i-7:i].mean(0)/25),2,8) for i in range(D)])
    wx=np.array([pv[:,:,t-6:t].sum(axis=(0,2))/N for t in range(34,38)]).T
    cache=P/'cache';cache.mkdir(exist_ok=True)
    with open(cache/f'{y}.bin','wb') as f:
        for v in [net,pred,target,wx]:np.ascontiguousarray(v,dtype='<f8').tofile(f)
        np.asarray(z['lens'],dtype='<i4').tofile(f)
        np.asarray(z['traces'],dtype='u1').tofile(f)
    print(y,target[119:].sum(1).mean()/2,target[119:].sum()/2,flush=True)
    np.savetxt(cache/f'{y}_rmse.txt',score)
if __name__=='__main__':
    for y in sys.argv[1:]:make(y)
