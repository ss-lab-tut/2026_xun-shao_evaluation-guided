import numpy as np
from batch import split

def recruit(tag,order,pred,eligible,early,target,status_count,fee,wt,cap):
    """Split a planned second wave only if first-attempt and escrow tests can both certify stopping.
    Counters with access to the complete reply array are for ex-post auditing only."""
    q=target+1
    assert target==10 and np.all(np.diff(fee[order])>=0)
    r=pred[order];hist=wt[order];c=np.cumsum(r)
    i=min(len(c),1+np.searchsorted(c,q))
    pos=early&eligible;hit=pos[order];attempts=status_count[order]
    h1=hit&(attempts==1)
    seen=np.count_nonzero(hit[:i])
    overhead=int(tag[6:] or 0)
    m=i
    if seen<q and i<len(order):
        scale=int(tag[4:6])/10
        ratio=np.clip((seen+2)/(c[i-1]+2),.25,1.25)
        m=min(len(c),1+np.searchsorted(c,c[i-1]+scale*(q-seen)/ratio))
    # Fixed accounting reference: all second-stage offers are priced for a t=30 start,
    # even if their release is delayed to t=60. H is independent of the partition.
    maxwait=.26*(150*i+120*(m-i))/3600
    def check(j):
        first=np.flatnonzero(h1[:j])[:target]
        return len(first)==target and maxwait+fee[order[first]].sum()+target*.26*750/3600<=cap+1e-10
    j=m;end=m
    if tag.startswith('cert') and m>i:
        if check(i):
            j=end=i
        elif np.count_nonzero(h1[:i])<target:
            ph=hist[i:m]
            p=np.minimum(1,r[i:m]*ratio)*ph
            cost=2+(1-ph)+(1-ph)**2+(1-ph)**3
            cuts,_=split(p,cost,target-np.count_nonzero(h1[:i]),2,overhead)
            j=i+cuts[0]
            if j<m and check(j):end=j
    starts=np.r_[np.zeros(i,int),np.full(j-i,30),np.full(end-j,60)]
    # Unseen suffix comparison only after all decisions, frozen same day.
    def baseline():
        a=order[:m]; b=a[hit[:m]]
        w=np.where(np.arange(m)<i,150,120)
        base=.26*(w*(hit[:m]|~early[a])).sum()/3600
        primary=sorted(b,key=lambda u:(status_count[u],fee[u]))[:target]
        if sum(fee[u]+.26*750/3600 for u in primary)+base<=cap+1e-10:return primary
        pool=sorted(b,key=lambda u:(fee[u],status_count[u]));L=[]
        for u in pool[:target]:
            base+=fee[u]+.26*750/3600
            if base>cap+1e-10:break
            L.append(u)
        return L
    return order[:end],starts,0,baseline(),[m,end,int(i<j<m),int(end<m),int(end==i<m),int(end>j),sum(1+attempts[end:m])]
