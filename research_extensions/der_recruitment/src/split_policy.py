import numpy as np
from batch import split
def refine(tag,order,pred,eligible,early,target,status_count,fee,wt):
    # Identical first recruitment / conditional tail limit in both arms.
    q=target+1
    r=pred[order]
    hist=wt[order]
    c=np.cumsum(r); n=len(c)
    first=min(n,1+np.searchsorted(c,q))
    observed=eligible&early
    seen=np.count_nonzero(observed[order[:first]])
    short=q-seen
    if short<=0 or first==n:return order[:first],np.zeros(first,int),0
    ratio=np.clip((seen+2)/(c[first-1]+2),.25,1.25)
    scale=int(tag[4:6])/10
    last=min(n,1+np.searchsorted(c,c[first-1]+scale*short/ratio))
    firstgood=np.count_nonzero(observed[order[:first]]&(status_count[order[:first]]==1))
    h=int(tag[6:] or 0)
    if tag[:4]=='pair':
        return order[:last],np.r_[np.zeros(first,int),np.full(last-first,60)],0
    if firstgood>=target:
        return order[:first],np.zeros(first,int),0
    ph=hist[first:last]
    p=np.minimum(1,r[first:last]*ratio)*ph
    cost=2+(1-ph)+(1-ph)**2+(1-ph)**3
    cut,_=split(p,cost,target-firstgood,2,h)
    if len(cut)==1:
        return order[:last],np.r_[np.zeros(first,int),np.full(last-first,60)],0
    end=first+cut[0];block=order[first:end]
    if firstgood+np.count_nonzero(observed[block]&(status_count[block]==1))>=target:last=end
    return order[:last],np.r_[np.zeros(first,int),np.full(end-first,30),np.full(last-end,60)],0
