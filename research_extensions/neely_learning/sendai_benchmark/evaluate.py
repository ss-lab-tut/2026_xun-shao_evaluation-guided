from itertools import product
from functools import lru_cache
import numpy as np,pandas as pd
from scipy.stats import t
from audit import solve
@lru_cache(None)
def events(q,i,j):
    bits=[i,j];T=np.zeros((8,8));W=np.zeros(8);F=np.zeros(8);U=np.zeros((8,2));bad=False
    for x0,x1,z in product(range(2),repeat=3):
        s=4*x0+2*x1+z
        for y0,y1 in product(range(2),repeat=2):
            p0=.5 if y0==y1 else (q if not y0 else 1-q)
            for m0,mp in ([(0,1.)] if not z else [(1,p0),(0,1-p0)]):
                if mp<=0:continue
                m=[m0,z-m0];yx=[y0,y1];x=[x0,x1]
                act=[m[h] if b<0 else (b>>(8*x[h]+4*z+2*yx[h]+m[h]))&1 for h,b in enumerate(bits)]
                C=sum(act);pr=.25*mp
                for h in range(2):
                    W[s]+=pr*((1+1.6*z-.15*C-(.1 if x[h] else 1.4) if act[h] else .35)-.125*C*C)
                    U[s,h]+=pr*(act[h]!=m[h])
                bad|=act!=m
                nx=4*int(not act[0] and (x0 or y0))+2*int(not act[1] and (x1 or y1))
                for nz,prob in enumerate(([.8,.2],[.35,.65])[z]):T[s,nx+nz]+=pr*prob
    return T,W,U,bad
def evaluate(q,i,j):
    T,W,U,bad=events(q,i,j)
    # Limiting distribution from full batteries, low price. Verify stationary residual.
    st=np.eye(8)[6];P=T.copy()
    for _ in range(18):P=P@P
    st=st@P;assert abs(st.sum()-1)<1e-8 and max(abs(st@T-st))<1e-8
    return st@W,1-st@U.sum(1)/2,not bad
if __name__=='__main__':
    import sys
    f=sys.argv[1] if len(sys.argv)>1 else 'runs.csv'
    z=pd.read_csv(f)
    out=[]
    for row in z.itertuples():
        q=.5+.05*row.arm
        w,p=solve(q)
        v,ad,allob=evaluate(q,row.policy0 if row.home else -1,row.policy1 if row.home else -1)
        ref=.75 if row.cap<1 else 1
        opt=solve(ref)[0]
        assert abs(evaluate(q,-1,-1)[0]-w)<1e-8
        out.append([*row[1:],q,p,v,ad,allob,100*v/opt,p<=row.cap+1e-9,max(0,p-row.cap)])
    df=pd.DataFrame(out,columns=[*z.columns,'q','pstar','frozen_W','frozen_follow','all_states_follow','W_percent_reference','IC','deviation_if_obey'])
    df.to_csv('audit_'+f,index=False)
    print(df.groupby(['cap','manager','home'])[['frozen_W','frozen_follow','all_states_follow','IC','W_percent_reference','late_w','late_follow','deviation_if_obey']].mean().round(4).to_string())
