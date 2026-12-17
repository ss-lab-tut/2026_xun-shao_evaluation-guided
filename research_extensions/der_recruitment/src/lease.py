"""Paid acknowledgement leases. No acceptance label or current link outcome in tag allocation."""
import numpy as np

def assign(starts,kind,cap,high,tau=5.,limit=256,m=20,k=10,rate=.26,low=1.4):
    full=150.-starts
    if kind in ('uninsured','all','reply','late','ruleC'):return full
    if kind=='short':return np.full(len(starts),tau)
    if kind=='last':return np.where(starts==60,tau,full)
    if kind!='protected':raise ValueError(kind)
    # Highest fee combination of k that fits with k full holds.
    comb=k*high-np.arange(k+1)*(high-low)
    feasible=comb[comb+k*900*rate/3600<=cap+1e-10]
    if not len(feasible):return full
    room=(cap-feasible[0])*3600/rate-k*750-m*150
    # Allocate in invitation order. Only earlier starts and this start are needed.
    # If slack is insufficient, fall back to short leases and the final budget check.
    costs=full-tau
    return np.where(np.cumsum(costs)<=room-limit*tau+1e-8,full,tau)

def exchange(positive,up,down):
    # A decoded YES triggers an ACK, whether original or duplicate.
    # A terminal stops after that ACK arrives or after four attempts.
    ack=up & down
    active=np.vstack([np.ones(len(positive),bool),np.cumprod(~ack[:-1],axis=0).astype(bool)])
    n=active.sum(0)
    return ack.any(0),n,(active&up).sum(0)

def confirm(accepted,ready,short,renew,traces):
    """Read-only receipt check. It cannot enroll a new participant."""
    req=np.zeros(len(ready),dtype=int)
    ack=req.copy()
    ok=renew.copy()
    for forward,reverse in traces.reshape(-1,2,len(ready)):
        active=accepted & short & ~ok
        req+=active
        reply=active & forward & ready
        ack+=reply
        ok|=reply & reverse
    return ok,req,ack

def adaptive(starts,ready,cap=20.9815,high=2.25,tau=5.,limit=256,m=20,k=10,rate=.26,low=1.4):
    """Worst completion for <=m total decoded positives. No unseen reply may enter a decision."""
    comb=k*high-np.arange(k+1)*(high-low)
    feasible=comb[comb+k*900*rate/3600<=cap+1e-10]
    full=150.-starts
    if not len(feasible):return full
    room=(cap-feasible[0])*3600/rate-k*750
    t=np.full(len(starts),tau,dtype=float)
    for wave in (0,30,60):
        idx=np.flatnonzero(starts==wave)
        if not len(idx):continue
        past=starts<wave
        spent=np.where(ready[past],full[past],t[past]).sum()
        left=max(0,m-int(ready[past].sum()))
        future=limit-int(past.sum())-len(idx) if wave<60 else 0
        x=np.arange(len(idx)+1)
        now=np.minimum(len(idx)-x,left)
        later=np.minimum(left-now,future)
        cost=spent+(len(idx)+future)*tau+(x+now)*(150-wave-tau)+later*(120-wave-tau)
        valid=np.flatnonzero(cost<=room+1e-8)
        if len(valid):t[idx[:valid[-1]]]=150-wave
    return t
