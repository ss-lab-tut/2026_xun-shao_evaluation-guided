"""Exploratory selector. Same controller for two calendars, separate recommendations."""
from assess import *
from private import private_gap
types=pd.read_csv('results/types.csv').values[32:,1:]>=.10
items=[]
for m in [0,1,2,3,8,9]:
    for y in (11,12):
        data=load(m,y);x,z=data[:32],data[32:]
        split=np.array_split(x,2)
        def fit(e):
            h=np.vstack([constraints(x)]+[matrix(u(t),'CE',e) for t in split])
            return solve(u(x),'CE',x.mean(0)[:,4],h)
        if fit(100) is None:continue
        a,b=0.,100.
        if fit(0) is not None:b=0.
        else:
            for _ in range(31):
                mid=(a+b)/2
                if fit(mid) is None:a=mid
                else:b=mid
        p=fit(b+1e-7)
        assert p is not None
        real=max(audit(u(t),p)[2] for t in split)
        # Keep actual post-solve residual; constraints on rare signals can be ill-conditioned.
        items.append([m,y,b,real,pack(p),x.mean(0)[:,4]@p,private_gap(z,types,p),*metrics(z,p)])
df=pd.DataFrame(items,columns=['mode','year','epsilon','observed','rule','training_sends','private']+cols)
df.to_csv('results/choose.csv',index=False,float_format='%.10f')
print(df[['mode','year','epsilon','observed','rule','training_sends','ce','private']].round(5).to_string(index=False))
print(df.groupby('mode').agg({'year':'size','observed':'max','training_sends':'mean','ce':'max'}))
