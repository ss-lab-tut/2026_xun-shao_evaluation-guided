"""Joint model-based learning in the repeated DER game. Run with OPENBLAS_NUM_THREADS=1."""
import math
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.stats import t

BATCH=250
BLOCKS=240
EVAL=80
MARGIN=.10

def benefit(n,s,d):
    return np.where(s==1,4*d/n+3*(d==n),5*np.minimum(d,n//2)/(n//2))

@lru_cache(None)
def actions(n):
    return (np.arange(2**n)[:,None]>>np.arange(n))&1

def tables(n,p,c):
    a=actions(n)
    k=a.sum(1)
    ben=np.zeros((2,n+1))
    met=ben.copy()
    for j in range(n+1):
        d=np.arange(j+1)
        w=np.array([math.comb(j,i)*p**i*(1-p)**(j-i) for i in d])
        for s in (0,1):
            ben[s,j]=w@benefit(n,s,d)
            met[s,j]=w@(d>=(n if s else n//2))
    u=ben[:,k,None]-c*a
    regret=[]
    for i,m in product(range(n),range(2)):
        flip=np.arange(len(a))^(1<<i)
        regret.append((u[:,flip,i]-u[:,:,i])*(a[:,i]==m))
    return met[:,k],np.array(regret)

def queue_tables(n,p,c,fair):
    met,r=tables(n,p,c)
    if not fair: return np.ascontiguousarray(met),np.ascontiguousarray(r)
    a=actions(n)
    k=a.sum(1)
    u=np.zeros((2,len(a),n))
    for j in range(n+1):
        d=np.arange(j+1)
        w=np.array([math.comb(j,i)*p**i*(1-p)**(j-i) for i in d])
        for s in (0,1): u[s,k==j]=3+w@benefit(n,s,d)-c*a[k==j]
    return np.ascontiguousarray(u),np.ascontiguousarray(r)

def planner(n,p,c,margin,fair=False,certificate=False):
    a=actions(n)
    met,r=tables(n,p,c)
    mask=np.array([a[:,i]==m for i,m in product(range(n),range(2))])
    A=(r+margin*mask[:,None,:]).reshape(2*n,-1)
    eq=np.repeat(np.eye(2),len(a),axis=1)
    sol=linprog(-met.ravel(),A_ub=A,b_ub=np.zeros(2*n),A_eq=eq,b_eq=[1,1],bounds=(0,None),method='highs')
    if not sol.success:
        if margin: return planner(n,p,c,0,fair,certificate)
        raise RuntimeError(sol.message)
    x=sol.x
    if fair:
        from scipy.optimize import minimize_scalar
        k=a.sum(1)
        gross=np.zeros((2,n+1))
        for j in range(n+1):
            d=np.arange(j+1)
            w=np.array([math.comb(j,i)*p**i*(1-p)**(j-i) for i in d])
            for state in (0,1): gross[state,j]=w@benefit(n,state,d)
        u=(3+gross[:,k,None]-c*a).reshape(-1,n)/2
        for _ in range(80):
            avg=x@u
            grad=(u/(1+avg)).mean(1)
            oracle=linprog(-grad,A_ub=A,b_ub=np.zeros(2*n),A_eq=eq,b_eq=[1,1],bounds=(0,None),method='highs')
            assert oracle.success
            direction=oracle.x-x
            gap=grad@direction
            if gap<1e-7: break
            t=minimize_scalar(lambda v:-np.log1p(avg+v*(direction@u)).mean(),bounds=(0.,1.),method='bounded').x
            x=x+t*direction
        if certificate:
            # Supporting hyperplane at final iterate gives an independent upper bound.
            grad=(u/(1+x@u)).mean(1)
            z=linprog(-grad,A_ub=A,b_ub=np.zeros(2*n),A_eq=eq,b_eq=[1,1],bounds=(0,None),method='highs')
            assert z.success
            return np.log1p(x@u).mean(),max(0.,grad@(z.x-x))
    pi=np.maximum(0,x.reshape(2,-1))
    return pi/pi.sum(1)[:,None]

def simulate(args):
    n,p,mode,seed,*audit=args
    rng=np.random.default_rng(seed)
    a=actions(n)
    c=np.linspace(2,2.5,n)
    # Same initial information for empirical controllers. Two pseudo-observations per home.
    trials=np.full(n,2.)
    costs=np.full(n,4.5)
    wins=1.5
    seen=2.
    diff=np.zeros((2,n))
    cnt=np.zeros((2,n))
    band_sum=np.zeros((2,2,n));band_count=np.zeros((2,2,n))
    gain=np.zeros((2,n))
    util=np.zeros(n)
    constant=np.zeros((2,n));by_signal=np.zeros((2,2,n));by_action=np.zeros((2,n))
    met=follow=service=high=highmet=0.
    if mode.startswith('queue'):
        from queue_test import make_queue
        schedule=make_queue(n,fair="fair" in mode)
        table=queue_tables(n,p,c,"fair" in mode)
    if mode in ('known+homes','known+obey'): pi=planner(n,p,c,0)
    for b in range(BLOCKS):
        s=rng.integers(0,2,BATCH)
        draw=rng.random(BATCH)
        coin=rng.random((BATCH,n))
        ok=rng.random((BATCH,n))<p
        cost=c+(rng.random((BATCH,n))-.5)*(p<1)
        if mode.startswith('learn') and b%10==0:
            pi=planner(n,wins/seen,costs/trials,MARGIN if mode in ('learn+margin','learn+forecast','learn+reset','learn+fair') else 0, fair=mode=='learn+fair')
        if mode in ('queue+forecast','queue+fairforecast','queue+fairknownforecast') and b%10==0:
            if mode!='queue+fairknownforecast': table=queue_tables(n,wins/seen,costs/trials,"fair" in mode)
            trial_state=np.random.default_rng(400000+seed+b).integers(0,2,4000)
            preview=schedule(trial_state,table,1000.,preview=True)
            pi=np.array([np.bincount(preview[trial_state==j],minlength=len(a))/(trial_state==j).sum() for j in (0,1)])
        if mode in ('learn+forecast','learn+reset','learn+reset0','learn+fair','queue+forecast','queue+fairforecast','queue+fairknownforecast') and b%10==0:
            # Operator sends expected marginal gross benefit per private signal.
            # Cost is subtracted at the edge. No future realized data enter the forecast.
            _,r=tables(n,p if mode=='queue+fairknownforecast' else wins/seen,np.zeros(n))
            gross=np.zeros((2,n))
            for i,m in product(range(n),range(2)):
                freq=(pi*(a[:,i]==m)).sum()
                if freq:
                    gross[m,i]=(1-2*m)*(pi*r[2*i+m]).sum()/freq
        if mode.startswith('queue'):
            if mode in ('queue+learn','queue+fairlearn','queue+fairbanditlearn') and b%10==0:
                table=queue_tables(n,wins/seen,costs/trials,"fair" in mode)
            msg=a[schedule(s,table,1000.)]
        else:
            msg=a[np.where(s,np.searchsorted(pi[1].cumsum(),draw),np.searchsorted(pi[0].cumsum(),draw)).clip(0,len(a)-1)]
        # Default: try the recommendation until evidence favors deviating.
        # Advantage summaries are discounted when the recommendation policy is refreshed.
        if b%10==0: diff*=.75;cnt*=.75
        if b%10==0 and mode in ('learn+reset','learn+reset0','learn+fair','queue+forecast','queue+fairforecast','queue+fairknownforecast'):
            diff.fill(0);cnt.fill(0)
        alt=(diff>0.06*cnt+8*np.sqrt(cnt+1))
        choice=msg^np.where(msg,alt[1],alt[0])
        if mode in ('learn+forecast','learn+reset','learn+reset0','learn+fair','queue+forecast','queue+fairforecast','queue+fairknownforecast'):
            # Mixture of model and experienced marginal gain; no obedience-default action.
            prior_gain=gross-costs/trials
            observed_gain=np.vstack((diff[0],-diff[1]))
            score=500*prior_gain+observed_gain
            choice=np.where(msg,score[1],score[0])>0
        if 'bandit' in mode:
            q=np.divide(band_sum,band_count,out=np.zeros_like(band_sum),where=band_count>0)
            advantage=np.where(msg,q[1,1]-q[1,0],q[0,1]-q[0,0])
            choice=(advantage>0)|((advantage==0)&(msg==1))
        x=choice^(coin<.004)
        if mode.endswith('+obey'): x=msg
        d=(x*ok).sum(1)
        if 'bandit' in mode:
            reward=3+benefit(n,s,d)[:,None]-cost*x
            for m,y in product(range(2),repeat=2):
                mask=(msg==m)&(x==y)
                band_sum[m,y]+=(mask*reward).sum(0)
                band_count[m,y]+=mask.sum(0)
        others=d[:,None]-x*ok
        # Edge estimates unilateral expected increment using disclosed ex-post shortage,
        # aggregate measured delivery, own attempted cost and own delivery probability.
        ph=wins/seen
        inc=ph*(benefit(n,s[:,None],others+1)-benefit(n,s[:,None],others))-costs/trials
        for m in (0,1):
            diff[m]+=((msg==m)*(1-2*m)*inc).sum(0)
            cnt[m]+=(msg==m).sum(0)
        trials+=x.sum(0);costs+=(cost*x).sum(0)
        seen+=x.sum();wins+=(ok*x).sum()
        if b>=BLOCKS-EVAL:
            target=np.where(s,n,n//2)
            met+=(d>=target).sum(); high+=s.sum(); highmet+=((d>=target)*s).sum()
            follow+=(msg==x).sum();service+=d.sum()
            util+=(3+benefit(n,s,d)[:,None]-cost*x).sum(0)
            trueinc=p*(benefit(n,s[:,None],others+1)-benefit(n,s[:,None],others))-c
            if audit:
                for y in (0,1):
                    delta=(y-x)*trueinc
                    constant[y]+=delta.sum(0)
                    for m in (0,1): by_signal[m,y]+=((msg==m)*delta).sum(0)
                    by_action[y]+=((x==y)*(1-2*y)*trueinc).sum(0)
            for m in (0,1):
                gain[m]+=((msg==m)*(1-2*m)*trueinc).sum(0)
    L=BATCH*EVAL
    core=n,p,mode,seed,met/L,highmet/high,follow/(L*n),np.log1p(util/L).mean(),np.maximum(0,gain).sum(0).max()/L,service/L

    if audit:
        return (*core,max(0,constant.max())/L,max(0,by_signal.max(1).sum(0).max())/L,np.maximum(0,by_action).sum(0).max()/L)
    return core

if __name__=='__main__':
    tasks=product((2,4,8),(1.,.9),('known+obey','known+homes','learn+zero','learn+margin'),range(820,836))
    with ProcessPoolExecutor(6) as pool: rows=list(pool.map(simulate,tasks,chunksize=2))
    df=pd.DataFrame(rows,columns='homes p mode seed met high follow welfare gap delivered'.split())
    df.to_csv('runs.csv',index=False)
    df.groupby(['homes','p','mode']).mean().drop(columns='seed').to_csv('means.csv')
