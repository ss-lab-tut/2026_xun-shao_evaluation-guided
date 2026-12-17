"""A liability interval is computed before any negative feedback is requested."""
import numpy as np
TOL=1e-10

def authorize(base,prior,pool,liability,cap,target):
    if base+liability[prior].sum()<=cap+TOL:
        return prior
    return pool[:min(target,np.count_nonzero(base+np.cumsum(liability[pool])<=cap+TOL))]

def decide(ready,starts,prior,pool,liability,cap,target,rate):
    # Inputs exclude eligibility, link draws and the actual refusal vector.
    mass=(150-starts)*rate/3600.
    lower=float(mass[ready].sum())
    upper=float(mass.sum())
    a=authorize(lower,prior,pool,liability,cap,target)
    b=authorize(upper,prior,pool,liability,cap,target)
    # Same action, including order. A tie in cardinality alone is insufficient.
    return not np.array_equal(a,b),lower,upper,a,b

def score_routes(starts,ready,negative,delivered,attempts,prior,pool,liability,cap,target,rate,fee,pred,season,prev,week,used,smooth,quality):
    """Audit four causal reporting options on the same dense potential responses.
    Route index = 2*eager_wave2 + eager_wave3. Wave one defers negatives.
    Costs include eager refusals, unicast polls and refusal retransmissions.
    """
    mass=rate*(150-starts)/3600.
    actual=np.logical_and(delivered,negative)
    silent=~ready
    lower=mass[ready].sum()
    upper=mass.sum()
    ref=authorize(upper-mass[actual].sum(),prior,pool,liability,cap,target)
    opt=authorize(lower,prior,pool,liability,cap,target)
    out=[]
    for k in range(4):
        eager=(((starts==30)&bool(k&2))|((starts==60)&bool(k&1)))
        ask=silent & ~eager
        # All eager homes without a reply still carry a reservation liability.
        upper_k=upper-mass[eager&actual].sum()
        lower_k=upper_k-mass[ask].sum()
        xa=authorize(lower_k,prior,pool,liability,cap,target)
        xb=authorize(upper_k,prior,pool,liability,cap,target)
        poll=not np.array_equal(xa,xb)
        if not poll:assert np.array_equal(xb,ref)
        expense=attempts[negative & (eager|poll)].sum()+poll*ask.sum()
        out.extend([expense,int(poll and ask.any()),poll*ask.sum()])
    # At a given invitation round, the entire current batch but no current outcomes
    # are known. No future invitations enter these state vectors.
    for t in (30,60):
        past=starts<t
        active=starts==t
        hit=past&ready
        cheap=fee<1.5
        n=active.sum()
        out.extend([n,past.sum(),hit.sum(),(hit&cheap).sum(),(past&cheap).sum(),
                    (active&cheap).sum(),pred[past].sum(),pred[active].sum(),pred[active&cheap].sum(),
                    (hit.sum()+2)/(2+pred[past].sum()),season,prev,week,used,
                    smooth[active].sum(),quality[active].sum()])
    return out

def pivotal_groups(counts,base,seconds,rate,prior,pool,liability,cap,target):
    """One parallel query round, exact result for every subset of releasable fees.
    Return the indices of groups that must be polled (integer time in seconds).
    base excludes all uncertain amounts. Bitset enumerates subset sums in seconds.
    """
    assert len(counts)==len(seconds) and all(w>0 and int(w)==w for w in seconds)
    def action(t):
        return tuple(authorize(base+rate*t/3600,prior,pool,liability,cap,target))
    result=[]
    for group,n in enumerate(counts):
        if not n:continue
        b=1
        for j,(cnt,w) in enumerate(zip(counts,seconds)):
            for _ in range(int(cnt)-(j==group)):
                b|=b<<int(w)
        while b:
            mask=b&-b
            total=mask.bit_length()-1
            if action(total)!=action(total+seconds[group]):
                result.append(group)
                break
            b-=mask
    return result
