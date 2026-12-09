"""Independent dispatch/price MILP cross-check on selected enumeration cases."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix
from exact_ack import example, N, S, I, MU, CAP, MARGIN
from public_update import G

def verify(seed,hi):
    yes,no,miss,own,w,q=example(seed,hi)
    pairs=[(s,a) for s in S for a in range(3) if a==0 or q[s,a]>0]
    n=len(pairs)
    T=miss+q[:,:,None]*(yes-miss)
    valid=(q>0)|(np.arange(5)==0)
    lo=[]; hi_value=[]
    for k in range(3):
        raw=w if k==0 else own[:,:,k-1]
        base=raw[:,:1]+q*(raw-raw[:,:1])
        premium=q*CAP*(np.arange(5)==k) if k else 0
        # Monotone contraction from guaranteed sub/supersolutions.
        low=np.full(N,-3000.); high=np.full(N,3000.)
        for _ in range(600):
            low=np.min(np.where(valid,base+G*(T@low),np.inf),axis=1)
            high=np.max(np.where(valid,base+premium+G*(T@high),-np.inf),axis=1)
        lo.append(low-1e-7); hi_value.append(high+1e-7)
    size=2*n+3*N
    # Binary decisions x, conditional prices t, social value, two private values.
    rows=[]; lower=[]; upper=[]
    def put(row,lo,up):
        rows.append(row); lower.append(lo); upper.append(up)
    for s in S:
        row=np.zeros(size)
        row[[j for j,p in enumerate(pairs) if p[0]==s]]=1
        put(row,1,1)
    for j,(s,a) in enumerate(pairs):
        prob=q[s,a]
        tr=prob*yes[s,a]+(1-prob)*miss[s,a]
        row=np.zeros(size); row[n+j]=1; row[j]=-CAP
        put(row,-np.inf,0)
        for k in range(3):
            reward=w if k==0 else own[:,:,k-1]
            b=(1-prob)*reward[s,0]+prob*reward[s,a]
            row=np.zeros(size); start=2*n+k*N
            row[start:start+N]=I[s]-G*tr
            if k and a==k: row[n+j]=-prob
            # With x=0 the gated tariff vanishes. Bound the residual over the value box.
            signed=I[s]-G*tr
            maximum=np.maximum(signed,0)@hi_value[k]+np.minimum(signed,0)@lo[k]
            minimum=np.maximum(signed,0)@lo[k]+np.minimum(signed,0)@hi_value[k]
            up=max(0.,maximum-b)+1e-7
            down=max(0.,b-minimum)+1e-7
            row[j]=up; put(row.copy(),-np.inf,b+up)
            row[j]=-down; put(row,b-down,np.inf)
        if a:
            row=np.zeros(size); start=2*n+a*N
            row[start:start+N]=G*(yes[s,a]-no[s,a])
            row[n+j]=1
            signed=row[start:start+N]
            minimum=np.maximum(signed,0)@lo[a]+np.minimum(signed,0)@hi_value[a]
            rhs=MARGIN+own[s,0,a-1]-own[s,a,a-1]
            relax=max(0.,rhs-minimum)+1e-7
            row[j]=-relax
            put(row,rhs-relax,np.inf)
    obj=np.zeros(size); obj[2*n:2*n+N]=-(1-G)*MU
    lower_box=np.r_[np.zeros(2*n),np.concatenate(lo)]
    upper_box=np.r_[np.ones(n),np.full(n,CAP),np.concatenate(hi_value)]
    ans=milp(obj, integrality=np.r_[np.ones(n),np.zeros(size-n)],
             bounds=Bounds(lower_box,upper_box),
             constraints=LinearConstraint(csr_matrix(rows),lower,upper),
             options={'mip_rel_gap':1e-9})
    if not ans.success: raise RuntimeError(ans.message)
    return -ans.fun,ans.mip_gap
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    data=pd.read_csv(root/'exact_ack.csv')
    rows=[]
    for seed in (200,201,205,213,231):
        expected=data.loc[(data.seed==seed)&(data.hi==.85),'exact'].item()
        value,gap=verify(seed,.85)
        np.testing.assert_allclose(value,expected,rtol=0,atol=2e-6)
        rows.append((seed,.85,expected,value,gap))
    pd.DataFrame(rows,columns=['seed','hi','enumeration','milp','relative_mip_gap']).to_csv(root/'milp_check.csv',index=False)
