"""Exact delayed consequences of a public ACK update, including on refusal."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import study as base

G=base.G
S=32
B=4  # fresh block, evidence for class 0, evidence for class 1, no evidence
N=S*B
IDX=np.arange(N)
A=np.arange(5)
EYE=np.eye(N)
CLASS=np.array([0,1,0,1])


def extend(physical,hi,learn):
    T,own,w,_=physical
    own=np.tile(own,(B,1,1))
    w=np.tile(w,(B,1))
    q=np.zeros((N,5))
    accept=np.zeros((N,5,N))
    refuse=np.zeros_like(accept)
    miss=np.zeros_like(accept)
    for b in range(B):
        rows=slice(b*S,(b+1)*S)
        posterior=[.5,hi,1-hi,.5][b] if learn else .5
        p0=posterior*hi+(1-posterior)*(1-hi)
        q[rows,1:]=np.where(CLASS==0,p0,1-p0)*base.X
        for a in A:
            if b==0 and a:
                success_state=1+CLASS[a-1]
                fail_state=3-success_state
            else:
                success_state=fail_state=3 if b==0 else 0
            dest=slice(success_state*S,(success_state+1)*S)
            accept[rows,a,dest]=T[:,a]
            refuse[rows,a,dest]=T[:,0]
            dest=slice(fail_state*S,(fail_state+1)*S)
            miss[rows,a,dest]=T[:,0]
    return accept,refuse,miss,own,w,q


def planner(m):
    yes,_,no,_,w,q=m
    T=no+q[:,:,None]*(yes-no)
    R=w[:,:1]+q*(w-w[:,:1])
    valid=(q>0)|(A==0)
    policy=np.zeros(N,int)
    for _ in range(80):
        v=np.linalg.solve(EYE-G*T[IDX,policy],R[IDX,policy])
        values=np.where(valid,R+G*(T@v),-np.inf)
        new=values.argmax(1)
        if np.all(values[IDX,new]-values[IDX,policy]<1e-9): return policy
        policy=new
    raise RuntimeError('planner')


def reduce_model(model,policy):
    yes,refuse,miss,own,w,q=model
    return (yes[IDX,policy],refuse[IDX,policy],miss[IDX,policy],
            own[:,0],own[IDX,policy],w[:,0],w[IDX,policy],q[IDX,policy],policy)


def chain(m,take):
    yes,refuse,miss,*_,q,pi=m
    return miss+q[:,None]*(np.where(take[:,None],yes,refuse)-miss)


def private(m,take,pay,i):
    _,_,_,r0,r1,_,_,q,pi=m
    return r0[:,i]+q*take*(r1[:,i]-r0[:,i]+(pi==i+1)*pay)


def tariff(m,margin):
    yes,refuse,_,r0,r1,_,_,q,pi=m
    pay=np.zeros(N)
    for i in range(4):
        ask=pi==i+1
        P=chain(m,~ask)
        v=np.linalg.solve(EYE-G*P,private(m,~ask,pay*0,i)+q*ask*margin)
        floor=r0[:,i]-r1[:,i]+G*((refuse-yes)@v)
        pay[ask]=(floor+margin)[ask]
    return np.clip(pay,0,55)


def best(m,others,pay,i):
    yes,refuse,_,r0,r1,_,_,_,pi=m
    ask=pi==i+1
    take=others.copy()
    for _ in range(60):
        v=np.linalg.solve(EYE-G*chain(m,take),private(m,take,pay,i))
        diff=r1[:,i]-r0[:,i]+pay+G*((yes-refuse)@v)
        new=take.copy()
        new[ask]=diff[ask]>=-1e-9
        if np.array_equal(new,take): return new,v
        take=new
    raise RuntimeError('best response')


def audit(m,pay,agents):
    *_,w0,w1,q,pi=m
    mu=np.zeros(N)
    mu[[15,31]]=.5
    occ=np.linalg.solve((EYE-G*chain(m,agents)).T,(1-G)*mu)
    all_yes=np.ones(N,bool)
    gap=[]
    for policy in [all_yes,agents]:
        gains=[]
        P=chain(m,policy)
        for i in range(4):
            v=np.linalg.solve(EYE-G*P,private(m,policy,pay,i))
            _,opt=best(m,policy,pay,i)
            gains.append(max(0.,np.max(opt-v)))
        gap.extend([sum(x>1e-7 for x in gains),max(gains)])
    return [occ@(w0+q*agents*(w1-w0)),occ@(q*agents),occ@(q*agents*pay),
            *gap,np.count_nonzero((pi>0)&~agents)]


def cell(seed,cell_id):
    rng=np.random.default_rng([seed,cell_id])
    h=rng.uniform(.1,.35,(2,4));h[1]+=.22
    r=rng.uniform(.32,.68,(2,4));r[1]*=.35
    params=(h,r,np.full((2,4),.5),np.array([.24,.77]))
    price=rng.uniform(28,45,4)
    physical=[base.model(p,price) for p in
              (params,base.estimates(rng,params),base.estimates(rng,params))]
    result=[]
    for hi in (.5,.85):
        truth,operator,house=(extend(p,hi,True) for p in physical)
        fixed=extend(physical[1],hi,False) if hi!=.5 else operator
        for mode in ('fixed','update','flat35','flat45','oracle'):
            design={'fixed':fixed,'oracle':truth}.get(mode,operator)
            pi=planner(design)
            pay=(np.full(N,35. if mode=='flat35' else 45.) if mode in ('flat35','flat45')
                 else tariff(reduce_model(design,pi),6))
            m=reduce_model(truth,pi)
            learner=reduce_model(truth if mode=='oracle' else house,pi)
            agents=np.ones(N,bool)
            for i in range(4):
                new,_=best(learner,np.ones(N,bool),pay,i)
                agents[pi==i+1]=new[pi==i+1]
            result.append([seed,cell_id,hi,mode,*audit(m,pay,agents),
                           np.count_nonzero(pi[S:2*S]!=pi[2*S:3*S]),pay.max()])
    return result


def region(seed):
    return [v for cell_id in range(64) for v in cell(seed,cell_id)]


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool,Path(__file__).with_name('public_cells.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow('seed cell hi mode welfare kWh paid obedience_count obedience_gap learned_count learned_gap refused switched maxpay'.split())
        for rows in pool.map(region,range(96,108)):
            writer.writerows(rows)
