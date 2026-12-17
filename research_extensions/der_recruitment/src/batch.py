import numpy as np,ctypes
from pathlib import Path
lib=ctypes.CDLL(str(Path(__file__).resolve().with_name('partition.so')))
solve=lib.solve
solve.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_double,ctypes.c_void_p]
solve.restype=ctypes.c_double
def split(q,c,k,r,h=0):
    q=np.ascontiguousarray(q,dtype=np.float64);c=np.ascontiguousarray(c,dtype=np.float64);ends=np.zeros(r,dtype=np.int32)
    best=solve(q.ctypes.data,c.ctypes.data,len(q),k,r,h,ends.ctypes.data)
    return ends[ends>0],best
def fixed_list(tag,order,pred,eligible,early,target,day,seed,status_count,fee,capday,wt,extra):
    r=int(tag[5]);kind=tag[6];pr=pred[order];qr=wt[order]
    assert np.all(np.diff(fee[order])>=0)
    # The list length is decided before any outcome is observed.
    if kind in 'f':m=len(order)
    elif kind in 'abcdegh':
        m={'a':64,'b':96,'c':128,'d':160,'e':192,'g':224,'h':256}[kind]
    elif kind in 'ml':m=min(len(order),1+np.searchsorted(np.cumsum(pr),dict(m=15,l=20)[kind]))
    elif kind=='t':m=min(len(order),1+np.searchsorted(np.cumsum(pr*qr),14))
    else:raise ValueError(kind)
    q=pr[:m]*qr[:m];cost=2+(1-qr[:m])+(1-qr[:m])**2+(1-qr[:m])**3
    h=int(tag[7:] or 0)
    if kind=='h':
        q=pr[:m]
    ends,best=split(q,cost,target,r,h)
    accepted=early & eligible
    start=0;count=0;times=[]
    good=[]
    for j,end in enumerate(ends):
        part=order[start:end]
        times.extend([round(60*j/max(1,len(ends)-1))]*(end-start))
        count+=np.count_nonzero(accepted[part] if kind=="h" else (accepted[part]&(status_count[part]==1)))
        start=end
        if count>=target:break
    if extra is not None:
        extra.append((day,order[:m].copy(),q,cost,(accepted&(status_count==1))[order[:m]],1+status_count[order[:m]],ends,best,accepted[order[:m]],status_count[order[:m]],fee[order[:m]],early[order[:m]]))
    return order[:start],np.array(times),0
