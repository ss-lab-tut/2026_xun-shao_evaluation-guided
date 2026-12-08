"""Infinite-horizon four-home feeder cells; exact policy iteration and deviation audits."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import csv
import numpy as np

G=.95
S=np.array(list(product(range(2),repeat=5))) # public stress, four reserve states
I=np.eye(len(S))
Z=S[:,0]
X=S[:,1:]
RANGE=np.arange(len(S))
GRID=np.arange(5)
WEAR=2.
CAP=55.
VALUE=np.array([28.,52.])
M=480


def model(params, price):
    h,r,q,j=params
    demand=h[Z]
    recharge=r[Z]
    next_stress=j[Z]
    # Executed action 0 means retain; actions 1..4 export one usable AC kWh.
    remaining=np.broadcast_to(X[:,None,:],(32,5,4)).copy()
    for i in range(4):
        remaining[:,i+1,i]=0
    own=remaining*demand[:,None,:]*price
    for i in range(4):
        own[:,i+1,i]-=WEAR
    prob=recharge[:,None,:]+(1-recharge[:,None,:])*remaining*(1-demand[:,None,:])
    trans=np.prod(np.where(X[None,None,:,:],prob[:,:,None,:],1-prob[:,:,None,:]),axis=-1)
    trans*=np.where(Z,next_stress[:,None,None],1-next_stress[:,None,None])
    assert np.allclose(trans.sum(-1),1)
    welfare=own.sum(-1)+VALUE[Z,None]*(GRID>0)
    delivery=np.column_stack([np.zeros(32),q[Z]*X])
    return trans,own,welfare,delivery


def delivered_model(m):
    trans,_,w,q=m
    return trans[:,0:1]+q[:,:,None]*(trans-trans[:,0:1]),w[:,0:1]+q*(w-w[:,0:1])


def planner(m, farsighted):
    T,R=delivered_model(m)
    valid=(m[3]>0)|(GRID==0)
    policy=np.where(valid,R,-np.inf).argmax(1)
    if farsighted:
        for _ in range(100):
            V=np.linalg.solve(I-G*T[RANGE,policy],R[RANGE,policy])
            Q=R+G*(T@V)
            new=np.where(valid,Q,-np.inf).argmax(1)
            if np.array_equal(new,policy): break
            policy=new
        else: raise ArithmeticError('planner failed')
    return policy


def system(m,pi,obey,tariff=None,i=None):
    T,own,w,q=m
    p=q[RANGE,pi]*obey
    mix=T[:,0]+p[:,None]*(T[RANGE,pi]-T[:,0])
    if i is None:
        return mix,w[:,0]+p*(w[RANGE,pi]-w[:,0])
    R=own[:,:,i]
    return mix,R[:,0]+p*(R[RANGE,pi]-R[:,0]+(pi==i+1)*tariff)


def contract(m,pi,margin):
    T,own,_,q=m
    pay=np.zeros(32)
    for i in range(4):
        asked=pi==i+1
        # Others obey; this home always waits in the reference chain.
        P,R=system(m,pi,~asked,np.zeros(32),i)
        V=np.linalg.solve(I-G*P,R+q[RANGE,pi]*asked*margin)
        floor=own[:,0,i]-own[:,i+1,i]+G*((T[:,0]-T[:,i+1])@V)
        pay[asked]=floor[asked]+margin
    return np.clip(pay,0,CAP)


def best(m,pi,others,pay,i):
    T,own,_,_=m
    asked=pi==i+1
    take=others.copy()
    for _ in range(100):
        P,R=system(m,pi,take,pay,i)
        V=np.linalg.solve(I-G*P,R)
        adv=pay+own[:,i+1,i]-own[:,0,i]+G*((T[:,i+1]-T[:,0])@V)
        new=take.copy()
        new[asked]=adv[asked]>=-1e-10
        if np.array_equal(new,take): return new,V
        take=new
    raise ArithmeticError('response failed')


def household_policy(m,pi,pay):
    all_yes=np.ones(32,bool)
    policy=all_yes.copy()
    for i in range(4):
        asked=pi==i+1
        policy[asked]=best(m,pi,all_yes,pay,i)[0][asked]
    return policy


def estimates(rng,params):
    return [(1+rng.binomial(M,p))/(M+2) for p in params]


def test(m,pi,pay,take):
    T,own,_,q=m
    P,R=system(m,pi,take)
    mu=np.zeros(32)
    mu[[15,31]]=.5
    occ=np.linalg.solve((I-G*P).T,(1-G)*mu)
    rate=q[RANGE,pi]
    gaps=[]
    comply_gaps=[]
    all_yes=np.ones(32,bool)
    reversals=0
    for i in range(4):
        for policy,output in ((take,gaps),(all_yes,comply_gaps)):
            p,reward=system(m,pi,policy,pay,i)
            v=np.linalg.solve(I-G*p,reward)
            if output is comply_gaps:
                immediate=pay+own[:,i+1,i]-own[:,0,i]
                dynamic=immediate+G*((T[:,i+1]-T[:,0])@v)
                reversals+=((pi==i+1)&(immediate>0)&(dynamic < -1e-7)).sum()
            _,opt=best(m,pi,policy,pay,i)
            output.append(max(0.,(opt-v).max()))
    return np.array([occ@R,occ@(rate*take),occ@(rate*take*pay),occ@rate,
                     sum(x>1e-7 for x in gaps),max(gaps),sum(x>1e-7 for x in comply_gaps),max(comply_gaps),
                     np.count_nonzero((pi>0)&~take),np.count_nonzero(pi>0),reversals])


def replicate(seed):
    rng=np.random.default_rng(seed)
    rows=[]
    for cell in range(64):
        h=rng.uniform([.10]*4,[.35]*4,(2,4))
        h[1]+= .22
        r=rng.uniform(.32,.68,(2,4))
        r[1]*=.35
        q=rng.uniform(.62,.96,(2,4))
        j=np.array([.24,.77])
        price=rng.uniform(28,45,4)
        params=(h,r,q,j)
        true=model(params,price)
        B=model(estimates(rng,params),price)
        A=model(estimates(rng,params),price)
        dynamic=planner(B,True)
        greedy=planner(B,False)
        exact=planner(true,True)
        for mode,pi in [('oracle',exact),('flat',dynamic),('estimated0',dynamic),
                        ('estimated3',dynamic),('estimated6',dynamic),('flat45',dynamic),('cap35',dynamic),('myopic3',greedy),('myopic6',greedy),('known3',dynamic)]:
            pay=(np.full(32,45. if mode=='flat45' else 35.) if mode.startswith('flat') else contract(true if mode in ('oracle','known3') else B,pi,{'estimated0':0, 'estimated6':6,'myopic6':6,'cap35':6}.get(mode,3)))
            if mode=='cap35': pay=np.minimum(pay,35.)
            take=household_policy(true if mode=='oracle' else A,pi,pay)
            result=test(true,pi,pay,take)
            # In the limit of known dynamics, guaranteed margin holds before clipping.
            rows.append([seed,cell,mode,*result,(pi!=greedy).sum(),pay.max()])
    return rows


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool, Path(__file__).with_name('results.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow('seed cell mode welfare kWh paid received strategic_homes strategic_gain nonobedient_homes obedience_gain refused_states offered_states reversals different max_tariff'.split())
        for batch in pool.map(replicate,range(72,96)):
            writer.writerows(batch)
