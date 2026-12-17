from lease import assign,exchange,confirm,adaptive as lease_adaptive
from sizing import block
from packed import route
from feedback import authorize, decide, score_routes
FEEDBACK=None
from baselines import Posterior, cucb_avg, chance_prefix
"""Paired replay of DER standby procurement. One unit = 1 kWh per accepted and dispatched device."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import ctypes, sys, time
import numpy as np
import pandas as pd
from scipy.special import expit
from actor import Actor
from cert import recruit
from split_policy import refine

HERE=Path(__file__).resolve().parent
library=ctypes.CDLL(str(HERE/'extended.so'))
prefix=library.prefix
prefix.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_double]
prefix.restype=ctypes.c_int
allocate=library.allocate
allocate.restype=None
allocate.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
networks={'clean':(0.,0.),'loss':(0.,.1),'regional':(.06,.10),'normal':(.015,.025)}
staged={'feedback','two','blind','once','nohome','noqueue','nodiscount','simple3','equal3','joint','chance3'}
columns='n seed network method day demand delivered complete miss pay hold idle_hold accepted invited high outage timeout lost command_repeats unknown early_packets saved ceiling refusals blocked short idle_short quick idle_quick ideal rel_tries rel_open expired_idle cmd_tries ack_tries idleN home_less lostfee capped_short mode90 costly fired_costly exp_utility ex_loss ex_pay short_sav min_short status_tx minprofit totalprofit lossusers'.split()
def plan(score):
    score=np.ascontiguousarray(score,dtype=float)
    a=np.zeros(len(score),dtype=np.int32)
    allocate(score.ctypes.data,len(a),1008*len(a)//256,a.ctypes.data)
    return a

def logit(history,coef):
    # Rolling binomial model, three warm-started Newton steps per week.
    x,y=(np.concatenate(h) for h in zip(*history[-112:]))
    reg=np.eye(x.shape[1])*2
    for _ in range(3):
        p=expit(x@coef)
        info=x.T@((p*(1-p))[:,None]*x)+reg
        step=np.linalg.solve(info,x.T@(y-p)-reg@coef)
        coef+=step/max(1,np.max(abs(step))/2)
    return coef

def trials(draw,p,attempts):
    # Return successful transmissions and attempts consumed, including terminal losses.
    ok=draw[:attempts]>=p
    return ok.any(axis=0),1+np.cumprod(~ok[:-1],axis=0).sum(axis=0)

def acquire(order,probs,eligible,early,quota,mode):
    # First decide a prefix from past observations. Only actually contacted households can respond.
    total=len(order)
    if mode not in staged:
        return order,np.zeros(total,int),0
    forecast=np.cumsum(probs[order])
    first=min(total,1+np.searchsorted(forecast,quota))
    if mode=='equal3':first=(total+2)//3
    acknowledged=np.count_nonzero(eligible[order[:first]] & early[order[:first]])
    if acknowledged>=quota or first==total:
        return order[:first],np.zeros(first,int),first
    if mode=='two':
        return order,np.r_[np.zeros(first,int),np.full(total-first,60)],first
    # In the second wave use the first-wave confirmation ratio to scale the residual demand.
    scale=np.clip((acknowledged+2)/(forecast[first-1]+2),.25,1.25)
    if mode=='simple3':scale=1.
    need=forecast[first-1]+(quota-acknowledged)/scale
    second=min(total,1+np.searchsorted(forecast,need))
    if mode=='equal3':second=(2*total+2)//3
    mid=order[first:second]
    acknowledged+=np.count_nonzero(eligible[mid]&early[mid])
    end=second if acknowledged>=quota else total
    starts=np.r_[np.zeros(first,int),np.full(second-first,30),np.full(end-second,60)]
    return order[:end],starts,second

def cucb(day,target,total,hits,alpha=2.0):
    # Li, Hu and Li, Alg. 2. Cyclic batches cover every arm before UCB.
    n=len(total); b=min(n,int(np.ceil(2*target)))
    if day*b<n:return np.arange(day*b,day*b+b)%n
    assert np.min(total)>0
    p=hits/total
    order=np.argsort(-np.minimum(1,p+np.sqrt(alpha*np.log(day+1)/(2*total))),kind='stable')
    return order[:1+np.searchsorted(np.cumsum(p[order]),target-.5,side='right')]

def transition(z,delta):
    # Composition of saturating half-hour energy changes in [0,6].
    for step in delta:z=np.clip(z+step,0,6)
    return z


def controlled(order,probs,eligible,early,q,depth,mult):
    if depth==1:return order,np.zeros(len(order),int),0
    total=len(order)
    forecast=np.cumsum(probs[order]); first=min(total,1+np.searchsorted(forecast,q))
    hit=(eligible & early)[order]
    confirmed=np.count_nonzero(hit[:first])
    if confirmed>=q or first==total:return order[:first],np.zeros(first,int),first
    def end(i,seen,mul):
        if mul==0:return total
        ratio=np.clip((seen+2)/(forecast[i-1]+2),.25,1.25)
        if mul>=4:
            beta=1-mul/10
            prob=np.ascontiguousarray(np.minimum(1.,ratio*probs[order[i:]]),dtype=np.float64)
            return i+prefix(prob.ctypes.data,len(prob),q-seen,beta)
        return min(total,1+np.searchsorted(forecast,forecast[i-1]+mul*(q-seen)/ratio))
    if depth==2:
        k=end(first,confirmed,mult)
        return order[:k],np.r_[np.zeros(first,int),np.full(k-first,60)],first
    mid=end(first,confirmed,1)
    confirmed+=np.count_nonzero(hit[first:mid])
    k=mid if confirmed>=q else end(mid,confirmed,mult)
    return order[:k],np.r_[np.zeros(first,int),np.full(mid-first,30),np.full(k-mid,60)],mid

def simulate(task,rule="trained",agent=0,allhomes=False):
    n,seed,net,name,unit,method,limit,weight,home,policy,deviate,who=task
    traj=[]; sched=[]
    aid=0
    theta=np.array(policy,dtype=float)
    def adjust(c):
        if deviate=='none':return
        if deviate=='yes':c[aid]=-1.
        elif deviate=='high':c[aid]=max(c[aid],1.401)
        elif deviate=='greedy':c[aid]=estimate[aid]
        elif deviate=='late':c[aid]+= .35 if day<280 else 0.
        elif deviate.startswith('plus'):c[aid]+=int(deviate[4:])/100
        elif deviate.startswith('minus'):c[aid]-=int(deviate[5:])/100
        else:raise ValueError(deviate)
    pricecode,_,method=method.rpartition('X')
    premium0=method.startswith("pre")
    if premium0:method=method[3:]
    uplift=method.startswith("boost")
    if uplift:method=method[5:]
    clip_last=method.startswith("clip")
    if clip_last:method=method[4:]
    if pricecode:name=pricecode+'.'+name.split('.')[1]
    fade=method.startswith('fade')
    if fade: method=method[4:]
    fence=method.startswith('fence')
    if fence:method=method[5:]
    reliable=method.startswith('rel')
    if reliable:method=method[3:]
    fairtie=method.startswith('tie')
    if fairtie:method=method[3:]
    noedge=method.startswith('noai')
    if noedge:method=method[4:]
    variable=method.startswith("v")
    if variable:
        cutoff=int(method[1:3])
        firstsize=int(method[3:5])
        method=method[5:]
    ucb=method.startswith("ucb")
    if ucb:method=method[3:]
    response_goal=11
    if method.startswith("goal"):
        response_goal=int(method[4:6]);method=method[6:]
    assert method.removesuffix("H") in ('orig','rr','bank','hcap','pace','token','hard')
    Q=np.zeros(n)
    ttl=np.zeros(n)
    hours=np.zeros(n)
    guard=.0185 if net.endswith('g') else 0.
    net=net.removesuffix('g')
    changing=net.startswith('time')
    log=[]
    # family R: response-based, L: link reliability, H: learned home forecast removed
    # Conditional replays and independently varied factors
    tag,bnum=name.split('-')
    capday=float(bnum)-guard
    price,_,tag=tag.rpartition(".")
    variant,base="23","d3101"
    if tag in ("two14","two20","two10","two12","two16","two18","two30"):base='d2'+tag[-2:]+'1'
    if tag.startswith('two'):base='d2'+tag[-2:]+'1'
    if tag=='flat':base="a3101"
    if tag=='flat22':base="w3101"
    if tag=='flat21':base="h3101"
    if method.endswith('H'):method=method[:-1];base='f3101'
    if tag=='history':base="f3101"
    if tag=='nolink':base="r3101"
    if tag=='solo':base="d1001"
    hybrid=tag.startswith('band') or tag.startswith('hybrid')
    fixed=tag.startswith(('batch','pair','trim'))
    certificate=tag.startswith(("cert","base"))
    perday=[]
    diag=[] if fixed and tag=="batch3f" else None
    executions=np.zeros(n)
    rates=np.zeros((2,n));samples=np.zeros((2,n))
    extra_fields='cap bound affected fewer reranked rounds unknown_holds lowcmd highcmd'.split()
    assert capday>=3
    family,depth,mult,reserve=base[0],int(base[1]),int(base[2:4])/10,int(base[4])
    special=family.islower()
    family0=family
    if special:
        # stratum of offers is determined without access to its responses.
        family={'T':'C','c':'C','n':'N','g':'G','k':'K','r':'A','s':'C'}.get(family0,'B')
    exact=family in 'ABCEFGIKNOSTVWXYZ'
    # all offers priority except the initial common training period
    linkrank=family in 'BCEFGKNSVWXYZ'
    stat=family in 'CS' or family0=='f'
    if family0 in ('r','y'):linkrank=False
    if variant in ('dispatch','neither'):linkrank=False
    hazard=np.random.default_rng(seed+846).random(365)
    userlog=np.zeros((n,9))
    # bit mask: single binding report=1, waiting cover=2, local solvency=4, adaptive rank=8
    featureset=int(variant)
    standby_rate=.26 if featureset&2 else .2
    credit=np.zeros(n)
    priority_only=family not in 'W'
    label={'M':'max80wavePlus','H':'nohomePlus','N':'nohomePlus','J':'jointPlus','U':'ucb3Plus'}.get(family,'bufferPlus')
    mode=label.split('-')[0]
    timing=label.split('-')[-1] if '-' in label else 'late3'
    # In the confirmation sample apply a common household rule and a common tie break within offers.
    relaxed=label.endswith("Plus")
    if relaxed:mode=label[:-4]
    backup=mode=="buffer" or mode.startswith("extra")
    if mode.startswith("extra"): mode=mode[5:]
    backup=reserve
    recovery=np.random.default_rng(seed+8723)
    early_start=np.random.default_rng(seed+9837).random(365)<.5
    probe_rng=np.random.default_rng(seed+610901)
    receipt_rng=np.random.default_rng(seed+610902)
    rng=np.random.default_rng(seed)
    ids=rng.permutation(len(DB['id']))[:n]
    assert len(set(DB['id'][ids]))==n
    cap=DB['cap'][ids]
    load48=DB['use'][ids].transpose(1,2,0)*.001
    pv48=DB['pv'][ids].transpose(1,2,0)*.001
    pv=pv48.sum(1)
    gross=load48.sum(1)
    net48=pv48-load48
    eta=np.sqrt(.9)
    changes=np.where(net48>0,net48*eta,net48/eta)
    evening=np.maximum(0,-net48[:,34:].sum(1))
    def after(s,fired):return np.clip(s-fired/eta,0,6)
    trng=np.random.default_rng(seed+9981)
    links=trng.permutation(len(DB['lens']))[:n]
    trng_probe_links=links
    count=np.zeros(n);hits=np.zeros(n)
    methods={'cucb','cucb25','ucbguard','ucb3'}
    use_ucb=False
    sub=mode.startswith(('avg','max'))
    wave='feedback' if mode=='ucb3' or mode=='aware' else mode
    if mode in ('buffer','max80wave','max50wave'):
        wave='feedback'
        if mode!='buffer': mode=mode[:-4]
        else:mode='feedback'
    if label=='aware':mode='feedback'
    premium=rng.uniform(.05,.45,n)+dict(costup=.15,costdown=-.15).get(net,0.)
    wait=rng.uniform(.04,.26,n)
    noise=rng.normal(size=(365,n,2))
    weather=np.random.default_rng(seed+2000).normal(0,.15,365)
    exploration=np.zeros(365,bool)
    if label.endswith('prod4'):
        exploration[:]=False
        timing='mixed4'
    mask=np.argsort(rng.random((365,n)),axis=1)
    outage_rate,per=(0.,0.)
    outages=np.random.default_rng(seed+4539).random(365)<outage_rate
    radio=np.random.default_rng(seed+5489)
    factor=n//256
    target=unit*factor
    soc=np.full(n,3.)
    eta=np.sqrt(.9)
    wins=np.ones(n)
    counts=wins*2
    gram=np.tile(.1*np.eye(3),(n,1,1))
    rhs=np.zeros((n,3))
    value=np.zeros((n,7))
    levels=np.arange(7)[None,:]
    rows=np.arange(n)[:,None]
    ai_home=mode not in ('history','math','nohome')
    if noedge:ai_home=False
    actor=Actor()
    coef=np.zeros(14+3*PRICE)
    history=[]
    reached=np.zeros(n);observations=np.zeros(n)
    ratios=[]
    loads=[]
    debt=0.
    results=[]
    def interp(z):
        left=z.astype(int)
        return value[rows,left]*(1-z+left)+value[rows,np.minimum(left+1,6)]*(z-left)
    raw_yes=np.zeros(n);raw_trials=np.zeros(n)
    one=ARM.startswith("CU")
    posterior=Posterior(n,17,seed) if ARM in ("TS","Mean") else None
    okHist=np.ones(n)*2
    totHist=np.ones(n)*3
    for day,date in enumerate(pd.to_datetime(DB['dates'])):
        phase=np.cos(2*np.pi*(date.dayofyear-20)/365)
        yesterday=pv[day-1] if day else np.zeros(n)
        week=pv[max(0,day-7):day].mean(0) if day else yesterday
        fr=wins/counts
        lag=loads[-7] if len(loads)>=7 else np.zeros(n)
        x=np.column_stack([cap,yesterday,week,fr,np.full(n,phase),cap*phase,fr*phase,yesterday*fr])
        phi=actor.features(x)
        ordinary=np.column_stack([np.ones(n),phi[:,:8],lag/6,np.zeros((n,4))])
        priority=ordinary.copy()
        priority[:,10:]=np.column_stack([np.ones(n),fr,yesterday/6,np.full(n,phase)])
        random=np.zeros(n,int)
        random[mask[day,:87*factor]]=1
        random[mask[day,:12*factor]]=2
        pilot=day<119
        if day>=49 and day%7==0:
            coef=logit(history,coef)
            if mode in ('dual','joint'):actor.fit(budget_only=True)
        p=np.column_stack([expit(ordinary@coef[:14]),expit(priority@coef[:14])])
        if day<49:p[:]=.4
        actions=random
        if use_ucb and (pilot or mode in ("cucb","cucb25")):
            order=cucb(day,target,count,hits,2.5 if mode=="cucb25" else 2.)
            actions=np.zeros(n,int);actions[order[:91]]=1
            order=order[:91]
        if exact and not pilot:
            # daily limit in tenths of a reward unit, no ownership of the actuator above k
            # tight even if every invite is accepted and wait reaches 30 min
            budget={'V':200,'X':250,'Y':300,'Z':400}.get(family,1008)
            assert target<=10
            max_size=min(n,budget-14*target)
            choice=2 if priority_only else 1
            if stat:
                pred=fr
            else:
                pred=p[:,choice-1]
            wt=okHist/totHist
            if day==119:
                if who=='leader':aid=np.argmax(fr*wt**2)
                elif who=='largest':aid=np.argmax(cap)
                elif who.startswith('idx'):aid=int(who[3:])
                else:aid=np.argmax(ids==int(who)) if int(who) in ids else np.argmax(cap)
            if len(theta):
                # Log score delta per household; same observed histories as the baseline.
                past=(executions>0).astype(float)
                feats=np.column_stack([np.clip((cap-2)/2,-1,2),np.clip((lag-6)/6,-1,2),
                    np.clip((yesterday-6)/6,-1,2),np.clip((week-6)/6,-1,2),
                    (wt-1)*3,(fr-.5)*2,phase*(fr-.5)*2,
                    np.clip(Q/8,0,3),hours/limit,past,phase*past,
                    (pred-.5)*2])
                residual=np.clip(feats@theta,-1.5,1.5)
            score=pred*(wt**2 if linkrank else 1)
            if ARM=="Root":score=np.sqrt(pred)*wt**2
            if ARM=="UCB":
                from baselines import ucb as ucb_rank
                score=ucb_rank(raw_yes,raw_trials,day+1)*wt**2
            elif posterior is not None:
                score=posterior.score(np.column_stack((priority,np.zeros((n,3)))),ARM=="TS")*wt**2
            if ucb:
                assert min(totHist)>3
                score=np.minimum(1,raw_yes/raw_trials+np.sqrt(2.5*np.log(day+1)/(2*raw_trials)))
                p[:,choice-1]=raw_yes/raw_trials
            if family=='G':score=wt
            if family=='K':
                # use previous week's maximum to order every household
                score=-load48[day-7].max(0)
            if family=='I':score=fr
            # Public feedback only. Q and hours are measured in 15-minute equivalents.
            if method in ('queue','hist','both','select','gated','basket','avoid'):
                pressure=Q
                if method=='avoid':pressure=np.clip(hours-limit*(day-119)/245.,0.,1.e3)
                if method not in ('select','basket'):score=score*np.exp(-weight*np.minimum(pressure,300))
            if method=='rate':score=score*np.exp(-weight*hours)
            if method=='rr':score=-executions+score*.01
            if method=='rotate':score=-hours+score*.001
            order=np.argsort(-score,kind='stable')[:max_size]
            if method in ('bank','adaptive','fair','reserve','flat','token','stop'):
                # Limit total time and update a virtual queue at settlement.
                if method=='token':pressure=np.maximum(hours-(day-119)*limit/245.,0.)
                else: pressure=Q
                if fade:pressure=np.maximum(0,hours-(day-119)*limit/245.+limit*.15)
                if fence:pressure=Q+np.maximum(0,hours-limit*.8)*2
                score*=np.exp(-weight*np.minimum(pressure,300))
                if len(theta):score*=np.exp(residual)
                order=np.argsort(-score,kind='stable')
                order=order[hours[order]+1<=limit]
            if method=='hard':order=order[executions[order]<limit]
            if method=='hcap':order=order[hours[order]+1<=limit]
            if method=='pace':order=order[hours[order]+1<=weight+(limit-weight)*(day-119)/245.]
            assert len(order)>0
            actions=np.zeros(n,int);actions[order]=choice
            if stat or family=='I':p[:,choice-1]=fr
            if variant=='frorder':order=np.argsort(-fr*wt**2,kind='stable')
            if family0=='y':order=np.argsort(-pred,kind='stable')
            if family0=='j':pass
            if variant=='frsize':p[:,choice-1]=fr
            if variant in ('smooth','smooth2'):
                z=.5 if variant=='smooth' else .75
                adj=z*fr+(1-z)*p[:,choice-1]
                order=np.argsort(-adj*wt**2,kind='stable')
                p[:,choice-1]=adj
            if variant=='cyclic':order=np.roll(np.arange(n),day*31%n)
            if variant=='ucb':
                q=np.minimum(1, (wins/counts)+np.sqrt(np.log(day+1)/counts))
                order=np.argsort(-q*wt**2,kind='stable')
            if variant=='simple':
                # only historical per-home rates, fixed sizes in controlled()
                order=np.argsort(-fr*wt**2,kind='stable')
                p[:,choice-1]=.5
        offers=np.flatnonzero(actions)
        if (pilot or exploration[day]) and not use_ucb:order=mask[day,:87*factor]
        if not pilot and hybrid:
            assert min(count)>0
            empirical=hits/count
            ucb=np.minimum(1,empirical+np.sqrt(2.5*np.log(day+1)/(2*count)))
            order=np.argsort(-ucb,kind='stable')
            if tag.startswith("hybrid"):
                order=np.argsort(-ucb*(okHist/totHist)**2,kind='stable')
            else:
                p[:,1]=empirical
            if tag.startswith("band") and len(tag)==6:
                nominal=int(tag[-2:])
                end=min(n,1+np.searchsorted(np.cumsum(empirical[order]),nominal-.5,side='right'))
                order=order[:end]
        else:order=order[:len(offers)]
        predicted=p[np.arange(n),np.maximum(actions-1,0)]
        # Household state is available to its own controller only.
        if one and not pilot:
            order=cucb_avg(raw_yes,raw_trials,day+1,hours+1<=limit,int(ARM[2:]))
            actions[:]=0
            actions[order]=2
        loads.append(gross[day])
        demand=evening[day-7] if day>=7 else np.full(n,2.)
        delta=changes[day,:34]
        soc_start=soc
        soc=transition(soc,delta)
        tight=np.clip(demand+1-soc*eta,0,3)
        priv=np.column_stack([np.ones(n),tight,np.full(n,max(0,phase))])

        structural=.36+premium+.48*tight
        observed=structural+.12*noise[day,:,1]
        cost=structural
        if ai_home or pilot:
            cost=(priv*np.linalg.solve(gram,rhs[...,None])[...,0]).sum(1)
            if mode!='nodiscount':
                cost+=.98*(interp(after(soc[:,None],0))-interp(after(soc[:,None],1))).ravel()
        if not pilot:
            estimate=(priv*np.linalg.solve(gram,rhs[...,None])[...,0]).sum(1)
            cont=.98*(interp(after(soc[:,None],0))-interp(after(soc[:,None],1))).ravel()
            if home=='formula':cost=structural.copy()
            elif home=='formulaV':cost=structural+cont
            elif home=='estimate':cost=estimate.copy()
            elif home=='learn':assert np.allclose(cost,estimate+cont)
            else:raise ValueError(home)
            normal_cost=cost[aid]
            adjust(cost)
        fee=1+.4*(actions==2)
        if special and not pilot:
            high_price={'z':2.25,'p':1.9,'q':1.95,'i':2.05,'h':2.1,'j':1.85,'u':1.8,'v':2.0,'w':2.2,'x':2.6,'t':2.2}.get(family0,2.4)
            # fixed split: 1st 48 bids at the old price, subsequent bids at emergency price
            cut=0 if family0 in "ausvwpqihjz" else (24 if family0 not in ('e','b') else (96 if family0=='e' else 48))
            if family0 in "lmo":
                cut=0 if pred.sum()<dict(l=20,m=30,o=40)[family0] else n
            fee[order[cut:]]=high_price
            if price:
                lo,hi,offset=int(price[1:4])/100,int(price[4:7])/100,int(price[7:])
                if price[0]=='p':
                    low=order[:offset]
                else:
                    assert price[0] in "es"
                    # Discount offers go only to previously dispatched homes.
                    low=order[executions[order]>0][:offset]
                    if not one:order=np.r_[low,order[~np.isin(order,low)]]
                fee[order]=hi
                fee[low]=lo
                if price[0]=='s':
                    idx=(fee>lo).astype(int)
                    predicted=(rates[idx,np.arange(n)]+4*predicted)/(samples[idx,np.arange(n)]+4)
        if variable and not pilot and day>119:
            assert changing
            first=min(firstsize,len(order))
            seen=(soc*eta>=1)&(cost<=fee)&(wait<=standby_rate)&(credit+fee>=.36+premium+1.44-1e-10)
            provisional=order[:first]
        if not pilot and premium0 and day==119:
            fee[order]=np.floor((capday/10-.1)*100)/100
        if not pilot and uplift and day>119:
            # One price for repeat vs new suppliers. Discount only the most promising homes.
            fee[order]=hi
            lead=order[:24]
            fee[lead[executions[lead]>0]]=lo
        if not pilot and method in ('adaptive','reserve','fair','flat','stop'):
            # Separate the invitation price from the activation budget. Never read private credits.
            seenprice=np.where(executions[order]>0,lo,hi)
            if method=='flat':fee[order]=seenprice
            if method=='adaptive':
                fee[order]=np.where(executions[order]>=1,lo,hi)
                order=order[np.argsort(-score[order],kind="stable")]
            if method in ('fair','reserve','stop'):
                order=order[np.argsort(-score[order],kind='stable')]
                fee[order]=np.where(executions[order]>=1,lo,hi)
                if method=='reserve':
                    fee[order[24:]]=hi
                if method=='stop':
                    fee[order[32:]]=hi
        eligible=(soc*eta>=1)&(cost<=fee)&(wait<=.2)
        if relaxed:
            eligible|=(soc*eta>=1)&(fee-cost>=.15)
        if not pilot and featureset&2:
            eligible=(soc*eta>=1)&(cost<=fee)&(wait<=standby_rate)
        if not pilot and featureset&4:
            assert featureset&2
            floor=.36+premium+1.44 if featureset&16 else (2.4 if net=='costup' else 2.25)
            eligible &= (credit+fee >= floor-1e-10)
        if not pilot and (allhomes or rule=="margin"):
            alt=(wait>.2)&(soc*eta>=1)&(fee-cost>=.15)
            if rule=="margin":
                if relaxed:eligible[agent]&=~alt[agent]
                else:eligible[agent]|=alt[agent]
        if net in ('shuffle','timeshuffle'):links=trng.permutation(len(DB['lens']))[:n]
        attempts=3 if net=='trace3' else 4
        if net=='clean':draws=np.ones((5,attempts,n),bool)
        else:
            start=trng.integers(0,DB['lens'][links]-20+1)
            r=DB['traces'][links,start+np.arange(20)[:,None]]
            # Reserved slots in order: early, ready, (command,ack)*R, release.
            draws=np.stack([r[:attempts],r[4:4+attempts],r[16:16+attempts],r[8:8+2*attempts:2],r[9:9+2*attempts:2]])
        if not pilot and net in ('before','after') and hazard[day]<.03:
            if net=='before':draws[3:]=False
            else:draws[2]=False;draws[4]=False
        if net=='offerloss':
            # first four slots for the downlink, next four for both binding reply and early count
            received=draws[0].any(0)
            eligible&=received
            draws[0]=draws[1].copy()
        per=.5
        leased=not pilot and bool(FEEDBACK) and FEEDBACK.startswith('L_')
        if leased:
            _,kind,radio=FEEDBACK.split('_')
            offset=probe_rng.integers(0,DB['lens'][links]-4)
            ack_marks=DB['traces'][links[None,:],offset+np.arange(4)[:,None]]>=.5
            if radio=='perfect':ack_marks[:]=True
            if radio=='burst':ack_marks[:,np.arange(n)%10==day%10]=False
        if FEEDBACK=='adaptive_loss' and not pilot:
            probe_window=DB['traces'][links[:,None],probe_rng.integers(0,DB['lens'][links]-4)[:,None]+np.arange(5)]
        if changing:
            assert not certificate and not hybrid and tag=='main'
            if net=='timeblack' and not pilot and hazard[day]<.03:r[12:20]=False
            draws[3]=r[12:20:2];draws[4]=r[13:20:2]
            if not pilot:
                # Evaluate each potential reply at its own wave. No later outcome seen until its wave.
                s0=trials(r[0:4],per,4)[0]

                if variable and day>119:
                    assert np.array_equal(seen,eligible)
                    hits0=eligible[provisional]&s0[provisional]
                    # Purchase the remaining capacity at the higher price if enough cheap replies arrived
                    # Liquidity test for a reference envelope of 5K unresolved extra homes in later waves.
                    # The final authorization always uses the true worst-case liabilities.
                    cutoff_eff=cutoff
                    if cutoff==0:
                        allowance=standby_rate*(target*900+5*target*120+first*150)/3600
                        cutoff_eff=max(0,int(np.ceil((target*hi+allowance-capday)/(hi-lo))))
                    if np.count_nonzero(hits0&(fee[provisional]==lo))>=cutoff_eff:
                        fee[order[first:]]=hi
                        tail=order[first:]
                        eligible[tail]=((soc[tail]*eta>=1)&(cost[tail]<=hi)&(wait[tail]<=standby_rate)&(credit[tail]+hi>=.36+premium[tail]+1.44-1e-10))
                    if PRICE:
                        premium_rate=np.maximum(0.,(fee-1.4)/.85)
                        predicted=expit(priority@coef[:14]+premium_rate*(coef[14]+coef[15]*(fr-.5)+coef[16]*phase))
                    size=block(predicted[order],fee[order],wt[order],Q[order],hours[order],response_goal,KIND,PARAM)
                    def custom(received):
                        hit=eligible&received
                        firstcount=int(hit[provisional].sum())
                        firstlow=int((hit[provisional]&(fee[provisional]==lo)).sum())
                        second=size(first,firstcount,firstlow,0)
                        secondcount=int(hit[order[:second]].sum())
                        secondlow=int((hit[order[:second]]&(fee[order[:second]]==lo)).sum())
                        last=size(second,secondcount,secondlow,1)
                        if ARM=="PB":
                            ratio=np.clip((secondcount+2)/(predicted[order[:second]].sum()+2),.25,1.25)
                            q=np.minimum(1.,ratio*predicted[order[second:]])
                            last=second+chance_prefix(q,target-secondcount)
                        return order[:last],np.r_[np.zeros(first,int),np.full(second-first,30),np.full(last-second,60)],0
                    t0,times0,_=custom(s0)
                elif one:t0,times0=order,np.zeros(len(order),int)
                else:t0,times0,_=controlled(order,predicted,eligible,s0,target+backup,depth,mult)
                t1=t0[times0==30]
                draws[0]=r[8:12].copy()
                draws[0][:,t1]=r[4:8][:,t1]
                t0=t0[times0==0]
                draws[0][:,t0]=r[0:4][:,t0]
        early,early_count=trials(draws[0],per,attempts)
        status,status_count=trials(draws[1],per,attempts)
        release,release_count=trials(draws[2],per,attempts)
        if not pilot and featureset&1:
            # one binding reply. Reuse successful early report; never ask twice
            status=early.copy();status_count=early_count.copy()
        down=outages[day]
        # Supplement: same events and offers, but issue a time-triggered dispatch at t=90s.
        # Outages start at 75s (after the last recruitment wave) or at 14 min.
        # All dispatches execute at t=900s. Unused homes are released at t=900s.
        blocked=down and (timing.startswith('late') or (timing.startswith('mixed') and early_start[day]))
        if pilot or exploration[day]:
            sel,starts,queried=order,np.zeros(len(order),int),0
        else:
            if tag.startswith("band") and len(tag)==6:
                sel,starts,queried=order,np.zeros(len(order),int),0
            elif one:sel,starts,queried=order,np.zeros(len(order),int),0
            elif variable and day>119:sel,starts,queried=custom(early)
            elif certificate:
                sel,starts,queried,fullcheck,steps=recruit(tag,order,predicted,eligible,early,target,status_count,fee,okHist/totHist,capday)
            elif tag.startswith(('pair','trim')):
                sel,starts,queried=refine(tag,order,predicted,eligible,early,target,status_count,fee,okHist/totHist)
            elif fixed:
                sel,starts,queried=fixed_list(tag,order,predicted,eligible,early,target,day,seed,status_count,fee,capday,okHist/totHist,diag)
            else:
                sel,starts,queried=controlled(order,predicted,eligible,early,target+backup,depth,mult)
        if clip_last and not pilot:
            m1=np.count_nonzero(starts<60)
            if len(sel)>m1:
                pos1=np.count_nonzero(eligible[sel[:m1]]&early[sel[:m1]])
                length=min(len(sel),m1+max(target-pos1,2)*10)
                sel=sel[:length];starts=starts[:length]
        if changing and not pilot:
            assert np.array_equal(sel[starts==0],t0) and np.array_equal(sel[starts==30],t1)
        if not pilot and featureset&1:queried=0
        assert np.all(actions[sel]>0)
        reserved=(11*len(sel)+4*np.sum(actions[sel]==2))
        if exact and not pilot:
            reserved=len(sel)+int(np.ceil(10*np.sort(fee[sel])[-target:].sum()-1.e-8))
            assert reserved<=budget
        assert reserved<=1008*factor
        if not pilot:
            sched.append(np.pad(order[:12],(0,max(0,12-len(order))),constant_values=-1))
            if day>119 and not one:
                DETAIL.append([day,int(hits0.sum()),int(np.sum(starts==30)),int(np.sum(starts==60)),int(np.sum(status[sel[starts<60]]&eligible[sel[starts<60]])),predicted[sel].sum(),np.sum((fee[sel]>1.5)),np.sum((fee[sel]>1.5)&status[sel]&eligible[sel])])
        accepted=eligible[sel]
        reached[sel]+=status[sel];observations[sel]+=1
        if hybrid:
            count[sel]+=1
            hits[sel]+=accepted & status[sel]
        ready=accepted & status[sel] & (not blocked)
        good=sel[ready]
        chosen=good[np.lexsort(((good+day)%n,actions[good]))[:target]]
        if relaxed:
            chosen=good[np.lexsort(((good+day)%n,actions[good],status_count[good]))[:target]]
        if not pilot and (family in ('L','D','P') or (exact and family not in 'AI')):
            # First-try status, positive early confirmation where solicited, then historical reception quality.
            flag=np.zeros(n,int)
            flag[sel[:queried]]=np.where(early[sel[:queried]],1,-1)
            quality=okHist/totHist
            if family0=='y':quality*=0;flag*=0
            if featureset&8:
                # prefer both fresh probes if available, no new report
                flag[sel[:queried]]=np.where(early[sel[:queried]],attempts+1-early_count[sel[:queried]],-1)
                quality=0*quality
            if variant in ('neither','order'):quality=quality*0;flag*=0
            if family=='E':flag*=0
            chosen=good[np.lexsort(((good+day)%n,actions[good],-quality[good],-flag[good],status_count[good]))[:target]]
            if special:
                # preserve a first-try priority and preferentially dispatch cheaper bids
                chosen=good[np.lexsort(((good+day)%n,-quality[good],-flag[good],fee[good],status_count[good]))[:target]]
        if family0=='r' and not pilot:
            chosen=good[np.lexsort(((good+day)%n,fee[good],status_count[good]))[:target]]
        if featureset&32 and not pilot:
            chosen=good[np.lexsort(((good+day)%n,-quality[good],fee[good],status_count[good]))[:target]]
        if not pilot and family in 'FS':
            # Alternative: prefer long term reliability over early confirmation
            chosen=good[np.lexsort(((good+day)%n,-quality[good],status_count[good]))[:target]]
        if not pilot:
            # All unknown status reports are reserved as though accepted.
            # A device released without a command waits until 150. A commanded one can additionally wait 750 seconds.
            possible=(~status[sel]) | ready
            basefee=standby_rate*np.sum((150-(np.minimum(starts,30) if certificate else starts))*possible)/3600
            liability=fee+standby_rate*750/3600
            prior=chosen.copy()
            if fixed:
                sorted_good=good[np.lexsort((np.arange(len(good)),status_count[good],fee[good]))]
                if tag[5:] in ("3h","2h"): sorted_good=good
                prior=sorted_good[:target]
            if certificate:
                prior=good[np.lexsort((np.arange(len(good)),fee[good],status_count[good]))][:target]
            if reliable:
                prior=good[np.lexsort(((good+day)%n,-quality[good],fee[good],status_count[good]))][:target]
            if fairtie:
                # prior before fallback. Q guarded by within-class precedence for links
                tier=np.floor(quality*10)
                prior=good[np.lexsort(((good+day)%n,-quality[good],Q[good],-tier[good],fee[good],status_count[good]))][:target]
            if method in ('both','select','basket'):
                prior=good[np.lexsort(((good+day)%n,-quality[good],fee[good],Q[good],status_count[good]))][:target]
            if FEEDBACK is not None:
                pool0=good[np.lexsort(((good+day)%n,-(okHist/totHist)[good],status_count[good],fee[good]))]
                need,lowbase,highbase,opt,pess=decide(ready,starts,prior,pool0,liability,capday,target,standby_rate)
                fullbase=basefee
                full=authorize(fullbase,prior,pool0,liability,capday,target)
                assert lowbase-1e-9<=fullbase<=highbase+1e-9
                if not need: assert np.array_equal(full,pess)
                # In a replay, eager and deferred refusals share potential delivery marks.
                # An accepted device whose YES was lost ignores the refusal-only poll.
                missing=~ready
                neg=~accepted
                no_tries=int(status_count[sel[neg]].sum())
                poll=int(missing.sum()) if need else 0
                extra=poll if need else -no_tries
                if DOROUTES:
                    ROUTES.append(score_routes(starts,ready,neg,status[sel],status_count[sel],prior,pool0,
                         liability,capday,target,standby_rate,fee[sel],predicted[sel],phase,yesterday.mean(),
                         week.mean(),hours.mean(),fr[sel],wt[sel]))
                # Additional causal baselines. A higher priority set could be infeasible
                # even if the cheapest set of the same length remains feasible.
                naive=highbase+liability[prior].sum()>capday+1e-10
                naive_extra=int(missing.sum()) if naive else -no_tries
                if leased:
                    repair=kind in ('check','guard','fixed10','fixed20','live','prefix32','prefix48')
                    tau=10 if kind=='fixed10' else (20 if kind=='fixed20' else 5)
                    typ=('protected' if kind=='guard' else 'short') if repair else kind
                    ttl3=assign(starts,typ,capday,hi,tau=tau)
                    if kind=='live':ttl3=lease_adaptive(starts,ready,capday,hi)
                    if kind.startswith('prefix'):
                        nfull=int(kind[6:])
                        ttl3[:nfull]=150-starts[:nfull]
                    renew,attempt3,ack3=exchange(accepted,draws[0][:,sel]>=.5,ack_marks[:,sel])
                    assert np.array_equal(ready,accepted & (draws[0][:,sel]>=.5).any(0))
                    short3=ttl3<150-starts
                    if repair:
                        pos=receipt_rng.integers(0,DB['lens'][links]-6)
                        checks=DB['traces'][links[None,:],pos+np.arange(6)[:,None]]>=.5
                        if radio=='burst':checks[1::2,np.arange(n)%10==day%10]=False
                        renew,req,rep=confirm(accepted,ready,short3,renew,checks[:,sel])
                        attempt3+=req
                        ack3+=rep
                    expired=np.zeros(n,bool)
                    expired[sel]=short3 & accepted & ~renew
                    with_status=kind=='reply'
                    responding=accepted | with_status
                    extra=int((attempt3+ack3)[responding].sum()-status_count[sel].sum())
                    if kind=='uninsured':basefee=lowbase
                    elif with_status:basefee=fullbase
                    else:basefee=lowbase+standby_rate*ttl3[~ready].sum()/3600
                    if kind in ('late','ruleC'):
                        # Best case for V2. All follow-up requests arrive and refusals share original marks.
                        past=ready & (starts<60)
                        now=(kind=='ruleC' and (starts==60).sum()>=60 and past.sum()>=7
                             and 3<=np.count_nonzero(past & (fee[sel]<1.5))<=5)
                        eager=(starts==60)&now
                        pending=missing & ~eager
                        mass=standby_rate*(150-starts)/3600.
                        upper=highbase-mass[eager & neg & status[sel]].sum()
                        lower=upper-mass[pending].sum()
                        check=lambda b:authorize(b,prior,pool0,liability,capday,target)
                        need=not np.array_equal(check(lower),check(upper))
                        poll=int(pending.sum()) if need else 0
                        responding=accepted | eager | need
                        extra=int((attempt3+ack3)[responding].sum()+poll-status_count[sel].sum())
                        basefee=fullbase if need else upper
                        assert np.array_equal(check(basefee),full)
                    else:poll=0;need=False
                elif FEEDBACK=='silent':
                    extra=-no_tries;poll=0;need=False
                    basefee=highbase
                elif FEEDBACK.startswith('pad'):
                    basefee=lowbase+int(FEEDBACK[3:])*150*standby_rate/3600.
                    extra=-no_tries;poll=0;need=False
                elif FEEDBACK=='once':
                    mass=(150-starts)*standby_rate/3600.
                    basefee=mass[~(neg & (status_count[sel]==1) & status[sel])].sum()
                    extra=int(neg.sum())-no_tries
                elif FEEDBACK=='defer':
                    basefee=fullbase if need else highbase
                elif FEEDBACK in ('adaptive','adaptive_loss'):
                    # The prediction uses only x2, x3, each built from past replies
                    # and the current invitation batch. No cost labels are inputs.
                    x2,x3=ROUTES[-1][12:28],ROUTES[-1][28:]
                    k=route(MODEL,x2,x3)
                    eager=(((starts==30)&bool(k&2))|((starts==60)&bool(k&1)))
                    ask=~eager & missing
                    mass=standby_rate*(150-starts)/3600.
                    upper=mass[~(eager & neg & status[sel])].sum()
                    lower=upper-mass[ask].sum()
                    need=not np.array_equal(authorize(lower,prior,pool0,liability,capday,target),
                                            authorize(upper,prior,pool0,liability,capday,target))
                    poll=int(ask.sum()) if need else 0
                    extra=int(status_count[sel[eager&neg]].sum())-no_tries
                    basefee=upper
                    if need:
                        extra+=poll
                        if FEEDBACK=='adaptive':
                            extra+=int(status_count[sel[~eager&neg]].sum())
                            basefee=fullbase
                        else:
                            wnd=probe_window[sel]
                            ok=wnd[:,0]&neg&ask
                            got,tries=trials(wnd[:,1:].T,.5,4)
                            basefee-=mass[ok & got].sum()
                            extra+=int(tries[ok].sum())
                    if FEEDBACK=='adaptive':
                        assert extra+no_tries==ROUTES[-1][3*k]
                elif FEEDBACK=='shift':
                    # A separate random location of the same link for challenge and refusal.
                    basefee=highbase
                    extra=-no_tries
                    ids2=trng_probe_links
                    window=DB['traces'][ids2[:,None],probe_rng.integers(0,DB['lens'][ids2]-4)[:,None]+np.arange(5)]
                    if need:
                        ok=window[sel,0]&neg
                        got,tries=trials(window[sel,1:].T,.5,4)
                        basefee=standby_rate*np.sum((150-starts)*~(ok & got))/3600
                        extra+=poll+int(tries[ok].sum())
                elif FEEDBACK!='dense':raise ValueError(FEEDBACK)
                if FEEDBACK=='dense':extra=0
            affected=basefee+liability[prior].sum()>capday+1e-10
            if affected:
                # Maximum affordable number, lower prices first; break ties by the normal rule.
                pool=good[np.lexsort(((good+day)%n,-(okHist/totHist if tag!="nolink" else np.zeros(n))[good],status_count[good],fee[good]))]
                if fixed:pool=sorted_good
                if certificate:pool=good[np.lexsort((np.arange(len(good)),status_count[good],fee[good]))]
                chosen=pool[:min(target,np.count_nonzero(basefee+np.cumsum(liability[pool])<=capday+1e-10))]
            else:chosen=prior
            if certificate:assert list(chosen)==list(fullcheck),(seed,day,steps,chosen,fullcheck)
            if FEEDBACK is not None:
                assert np.array_equal(chosen,authorize(basefee,prior,pool0,liability,capday,target))
                if FEEDBACK in ('dense','defer','adaptive'): assert np.array_equal(full,chosen)
                extra_tx=extra
                FBLOG.append([int(need),poll,no_tries,int(neg.sum()),extra,naive_extra,int(naive),int(not np.array_equal(full,pess)),int(not np.array_equal(full,chosen)),float(fullbase),float(highbase),int(missing.sum()),int(len(full)==len(pess) and not np.array_equal(full,pess))])
            bound=basefee+liability[chosen].sum()
            assert bound<=capday+1e-9
            perday.append([capday,bound,int(affected),int(len(prior)>len(chosen)),int(affected and len(prior)==len(chosen)),len(np.unique(starts)),sum(~status[sel]),sum(fee[chosen]<=lo if price else fee[chosen]<1.41),sum(fee[chosen]>lo if price else fee[chosen]>1.41)])
            if certificate:perday[-1].extend(steps)
        raw_yes[sel]+=ready;raw_trials[sel]+=1
        obs=sel
        if not pilot and FEEDBACK is not None:
            if LINK=='yes':obs=sel[ready]
            elif LINK=='freeze':obs=sel[:0]
            else:assert LINK=='legacy' and FEEDBACK=='dense'
        okHist[obs]+=status[obs] & (status_count[obs]==1)
        totHist[obs]+=1
        # An ACK may be lost even after a successful discharge. Retry the same ID.
        commands=draws[3,:attempts][:,chosen]>=per
        if leased:commands=commands & ~expired[chosen][None,:]
        replies=commands & (draws[4,:attempts][:,chosen]>=per)
        live=np.vstack([np.ones(len(chosen),bool),np.cumprod(~replies[:-1],axis=0).astype(bool)])
        delivered=(commands&live).any(axis=0)
        repeats=int((commands&live).sum()-delivered.sum())
        unknown=int((delivered & ~replies.any(axis=0)).sum())
        sent=chosen[delivered]
        fired=np.zeros(n,bool)
        fired[sent]=True
        if not pilot:
            executions[sent]+=1
            if price:
                idx=(fee[sel]>lo).astype(int)
                samples*=.98;rates*=.98
                samples[idx,sel]+=1;rates[idx,sel]+=ready
        commanded=np.zeros(n,bool)
        commanded[chosen]=True
        immediate=np.where(commanded[sel],fired[sel],release[sel] & (not down))
        seconds=np.where(accepted,np.where(immediate,900-starts,1800),0)
        idle=accepted&~fired[sel]
        # expiry measured from first wave, trigger schedule sent at 90,100,110,120
        # on-time arrivals; losers never get an activation. Fixed behaviour/no duration effect.
        short=np.where(accepted,np.where(fired[sel],900,150)-starts,0)
        if leased:
            short=np.where(expired[sel],ttl3,short)
            assert not np.any(fired & expired)
        # immediate cancellation, even for invitations whose responses are missing
        quick=np.where(accepted,np.where(fired[sel],900-starts,np.where(commanded[sel]|~release[sel],1800,90-starts)),0)
        ideal=np.where(accepted,np.where(fired[sel],900,90)-starts,0)
        if leased:ideal=np.where(expired[sel],ttl3,ideal)
        assert np.all((ideal<=short)&(short<=seconds))
        extra=[short.sum()/3600,short[idle].sum()/3600,quick.sum()/3600,quick[idle].sum()/3600,ideal.sum()/3600,
              release_count[sel[~commanded[sel]]].sum(),(~commanded[sel]).sum(),np.sum(idle & ~immediate),live.sum(),np.sum(live & commands),
              idle.sum(),np.sum(idle & (wait[sel]<.2)),np.sum((seconds-short)*np.maximum(0,.2-wait[sel]))/3600,(short.sum()+np.sum(idle)*60)/3600, np.sum(starts==60)]
        real_cost=.36+premium+.48*np.clip(evening[day]+1-soc*eta,0,3)
        exprofit=(fee[sel]-real_cost[sel])*fired[sel]+(.2-wait[sel])*short/3600
        if not pilot:
            if FEEDBACK is not None and globals().get("V3",False):
                lostpay=standby_rate*np.sum((150-starts)*(accepted&~ready))/3600
                if leased:
                    lostpay=standby_rate*short[accepted & ~ready].sum()/3600
                    LEASELOG.append([short3.sum(),expired[sel].sum(),expired[chosen].sum(),ack3[responding].sum(),
                                    attempt3[responding].sum(),int((expired[sel]&ready).sum()),int(renew[accepted].sum()),
                                    int(ttl3.sum()),int(commanded[sel].sum()),int(live.sum()+(live&commands).sum())])
                VLOG.append([int(len(set(full)^set(chosen))>0),lostpay,int((accepted&~ready).sum()),int((150-starts).sum()),int(np.count_nonzero(starts==60)),int(len(sel)),int(status_count[sel[accepted]].sum()),int(fullbase>lowbase+1e-9),int(len(full)!=len(chosen)),int(np.sum(accepted)),int(day)])
            trueprofit=(fee[sel]-real_cost[sel])*fired[sel]+(standby_rate-wait[sel])*short/3600
            prev_credit=credit[aid]
            credit[sel]+=trueprofit
            ix=np.flatnonzero(sel==aid)
            offered=len(ix)>0
            ok=offered and soc[aid]*eta>=1 and prev_credit+fee[aid]>=.36+premium[aid]+1.44-1e-10
            traj.append([ids[aid],day,fee[aid] if offered else 0,normal_cost,real_cost[aid],int(ok and normal_cost<=fee[aid]),int(offered and eligible[aid]),int(fired[aid]),credit[aid]-prev_credit,credit[aid],trueprofit.sum(),(trueprofit< -1e-6).sum(),np.maximum(0,-trueprofit).sum(),np.sum(np.abs(real_cost[sel]-cost[sel]))])
            inc=np.zeros(n); inc[sel]=short/900.
            hours=np.rint((hours+inc)*900.)/900.
            Q=np.maximum(Q+inc-limit/245.,0.)
            if method in ('hcap','bank','adaptive','fair','reserve','flat','token','stop'):assert hours.max()<=limit+1e-8
            log.append([day,int(fired.sum()),len(sel)+int(status_count[sel].sum()+live.sum()+(live&commands).sum())+(extra_tx if FEEDBACK is not None else 0),bound,fee[sent].sum()+.26*short.sum()/3600,short.sum()/3600,short[idle].sum()/3600,int(affected),len(chosen),hours.max()/4,Q.max(),credit.min(),len(sel),len(np.unique(starts)),int(variable and day>119 and np.count_nonzero(hits0&(fee[provisional]==lo))>=cutoff_eff),np.count_nonzero(ready),np.count_nonzero(eligible[sel]),np.count_nonzero(early[sel]),int(np.sum(fee[sent]<1.5))])
            if not pilot and featureset&4:assert min(credit)>-1e-8
            userlog[sel]+=np.column_stack([np.ones(len(sel)),accepted,fired[sel],short/3600,
                 trueprofit, (trueprofit< -1.e-6), (trueprofit<-.05), fee[sel]*fired[sel]+standby_rate*short/3600,idle])
        extra += [np.sum(fee[sel]>1.41),np.sum(fee[sent]>1.41),exprofit.sum(),np.sum(exprofit< -1e-6),fee[sent].sum(),np.sum((seconds-short)*(.2-wait[sel]))/3600,np.max(np.where(idle,short,0),initial=0)]
        payment=fee[sent].sum()+seconds.sum()/18000
        if not pilot:
            assert len(sel)==len(set(sel.tolist()))
            assert len(sent)<=target and (short.sum()/3600*standby_rate+fee[sent].sum())<=100.8
            assert (soc[sent]*eta>=1).all()
            # Uninsured controls must cover actual costs only after adding hidden exposure.
            gap=lostpay if FEEDBACK and (FEEDBACK.startswith("pad") or FEEDBACK.startswith("L_uninsured")) else 0.
            assert short.sum()/3600*standby_rate+fee[sent].sum()<=bound+gap+1e-9
        assert len(sent)<=target and payment<=reserved/10+1e-8
        assert (seconds[idle]>0).all()
        miss=int(len(sent)<target)
        if not pilot and featureset&2:
            eligible=(soc*eta>=1)&(cost<=fee)&(wait<=standby_rate)
        if not pilot and featureset&4:
            assert featureset&2
            floor=.36+premium+1.44 if featureset&16 else (2.4 if net=='costup' else 2.25)
            eligible &= (credit+fee >= floor-1e-10)
        if not pilot and (allhomes or rule=="margin"):
            durations=np.zeros(n)
            durations[sel]=seconds/3600
            called=np.zeros(n,bool);called[sel]=1
            realized=.36+premium+.48*np.clip(evening[day]+1-soc*eta,0,3)
            flow=(.2-wait)*durations+fired*(1+.4*(actions==2)-realized)
            if allhomes:results.append(np.stack([flow,fired,durations,called,called&alt,wait]))
            else:results.append([flow[agent],int(fired[agent]),durations[agent],int(called[agent])])
        elif not pilot:
            results.append([n,seed,net,name,day,target,len(sent),target*(1-miss),miss,payment,
                            seconds.sum()/3600,seconds[idle].sum()/3600,accepted.sum(),len(sel),
                            np.sum(actions[sel]==2),int(down),np.sum(accepted&~immediate),len(chosen)-len(sent),
                            repeats,unknown,early_count[sel[:queried]].sum(),
                            (starts*accepted*immediate).sum()/3600,reserved/10,len(sel)-accepted.sum(),int(blocked)]+extra+[status_count[sel].sum(),min(credit),credit.sum(),sum(credit < -1.e-8)])
        # Only the next day sees the reconciled dispatch and the regional outage diagnosis.
        learn=mode=='blind' or not blocked
        wins=.97*wins+.03
        counts=.97*counts+.06
        if learn or pilot:
            wins[sel]+=ready
            counts[sel]+=1
            features=ordinary[sel]
            high=actions[sel]==2
            features[high]=priority[sel[high]]
            if PRICE:
                extra=np.maximum(0.,(fee[sel]-1.4)/.85)
                features=np.column_stack((features, extra,extra*(fr[sel]-.5),extra*phase))
            if posterior is not None:
                posterior.observe(sel,features,ready.astype(float))
            history.append((features,ready.astype(float)))
            if day>=49:ratios.append(len(good)/max(.01,predicted[sel].sum()))
            if mode in ('dual','joint'):
                r=p.copy()
                observed_rows=np.ones(len(sel),bool)
                if mode=='joint' and not pilot and not exploration[day]:
                    observed_rows=logged[sel]>0
                used=sel[observed_rows]
                h=actions[used]-1
                r[used,h]+=(ready[observed_rows]-p[used,h])/pi[used,h]
                actor.days.append((phi,p,r))
        if not pilot:debt=max(0.,debt+miss-.075)
        soc=transition(np.clip(soc-fired/eta,0,6),changes[day,34:])
        actual=evening[day]
        priv[:,1]=np.clip(actual+1-transition(soc_start,delta)*eta,0,3)
        observed=.36+premium+.48*priv[:,1]+.12*noise[day,:,1]
        if ai_home or pilot:
            possible=transition(levels,delta[:,:,None])
            private=.36+premium[:,None]+.48*np.clip(actual[:,None]+1-possible*eta,0,3)+.12*noise[day,:,1,None]
            evening_delta=changes[day,34:,:,None]
            stay=.98*interp(transition(possible,evening_delta))
            paid=np.where(fired,fee,-100.)
            give=paid[:,None]-private+.98*interp(transition(after(possible,1),evening_delta))
            update=np.where(possible*eta>=1,np.maximum(stay,give),stay)
            value=.95*value+.05*(update-update[:,0,None])
            gram+=priv[:,:,None]*priv[:,None,:]
            rhs+=priv*observed[:,None]
    for row,record in zip(results,perday):row.extend(record)
    assert len(perday)==len(results)==245
    if diag is not None:
        records=list(zip(*diag))
        np.savez_compressed(HERE/'test_users'/f'{seed}_{net}_{name}.npz',**{k:np.stack(c) for k,c in zip('day order q cost first tx ends expected positive attempts fee arrived'.split(),records) if k!='ends'})
    uf=pd.DataFrame(userlog,columns='invited accepted fired hours profit loss loss05 payment idle'.split())
    uf.insert(0,'id',DB['id'][ids])
    assert np.allclose(uf.hours,hours/4)
    if method in ('pace','bank','hcap','token'):assert max(uf.hours)<=limit/4+1e-8
    return uf,np.array(log),np.array(traj),np.array(sched)

from batch import fixed_list


columns+='cap bound affected fewer reranked rounds unknown_holds lowcmd highcmd'.split()
