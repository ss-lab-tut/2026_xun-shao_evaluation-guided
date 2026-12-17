"""Independent daily full transfer check, first two confirmation devices sets per year.
Replay every nonzero combination from the first observed grant. No device.cpp call.
Uses the same metered inputs and authorized reference grants. This is not another year DP.
"""
import numpy as np,pandas as pd,itertools
from pathlib import Path
R=Path('reentry/results')
a=pd.read_csv(R/'confirm.csv').query("variant==2").groupby('year').head(2)
z=pd.read_csv(R/'confirm_audit.csv').query("method=='envelope'")
out=[]
for row in a.itertuples():
    y=row.year;s=row.seed
    net=np.memmap(f'cache/{y}.bin',dtype='<f8',mode='r',shape=(364*48,256))
    groups={};prep=0
    for l in Path(f'cache/paths/{y}_{s}_21_3_0').read_text().splitlines():
        if not l.startswith('E '):continue
        _,t,i,w,b=l.split();t,i=int(t),int(i);w,b=float(w),float(b)
        if w<0:prep+=1;continue
        day=t//48
        groups.setdefault((day,i),(t,b,[0]*4))[2][t%48-34]=int(4*w)
    pay=.5*prep;n=0
    for (d,i),(t,b,qty) in groups.items():
        v=list(itertools.product(*(range(k+1) for k in qty)))
        q=np.array(v,dtype=float)*.25
        B=np.full(len(v),b);cost=B*0
        stop=min((d+1)*48+33,364*48)
        for k in range(t,stop):
            a0=k%48
            if k>t:
                x=net[k,i]
                if x>0:
                    u=np.minimum((6*np.sqrt(.9)-B)/.9,min(1.5,x));B+=.9*u;cost+=.15*u
                else:
                    u=np.minimum(B,min(1.5,-x));B-=u
                    cost-=(1 if 34<=a0<42 else .65 if 14<=a0<34 else .4)*u-.05*u
            if k<48*d+38:B-=q[:,a0-34]
            assert B.min()>-1e-7
        # Max over actual deliveries, not withheld prefix recurrence. Last index is compliance.
        utility=-cost+(.4 if stop==364*48 else .95)*B-.23*q.sum(1)
        pay+=np.max(utility+.86*q.sum(1))-utility[-1];n+=len(q)
    r=z.query("year==@y & seed==@s").iloc[0]
    assert abs(r.paid-pay)<1e-6 and n==r.profiles and prep==row.pre
    out.append([y,s,n,pay,r.paid,abs(pay-r.paid)])
pd.DataFrame(out,columns=['year','seed','profiles','python','cpp','absdiff']).to_csv(R/'verification.csv',index=False)
