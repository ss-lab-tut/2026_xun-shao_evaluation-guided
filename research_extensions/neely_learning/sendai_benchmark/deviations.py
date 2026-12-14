from evaluate import events
import numpy as np,pandas as pd
from functools import lru_cache
from itertools import product
@lru_cache(None)
def value(q,bits,rival,cap):
    T,W,U,_=events(q,bits,rival)
    R=np.zeros(8)
    for x0,x1,z in product(range(2),repeat=3):
        s=4*x0+2*x1+z
        for y,y1 in product(range(2),repeat=2):
            prob=.5 if y==y1 else (q if y==0 else 1-q)
            for m,wt in ([(0,1)] if not z else [(1,prob),(0,1-prob)]):
                a=(bits>>(8*x0+4*z+2*y+m))&1
                b=(rival>>(8*x1+4*z+2*y1+z-m))&1
                C=a+b
                R[s]+=.25*wt*((1+1.6*z-.15*C-(.1 if x0 else 1.4) if a else .35)-.125*C*C-cap*(a!=m))
    return np.linalg.solve(np.eye(8)-.95*T,R)[6]
def calculate(df):
    out=[]
    for r in df.itertuples():
        if not r.home:continue
        lb=0.
        for i,j in [(r.policy0,r.policy1),(r.policy1,r.policy0)]:
            v=value(r.q,i,j,r.cap)
            lb=max(lb,max(value(r.q,i^(1<<s),j,r.cap)-v for s in range(16)))
        out.append([r.cap,r.seed,r.manager,lb])
    return pd.DataFrame(out,columns=['cap','seed','manager','profitable_flip_gain'])
if __name__=='__main__':
    for source in ['neely0','neely1']:
        df=calculate(pd.read_csv('audit_'+source+'.csv'))
        df.to_csv('gain_'+source+'.csv',index=False)
        print(source,df.groupby(['cap','manager']).profitable_flip_gain.agg(['max','mean',lambda a:(a>1e-7).sum()]))
