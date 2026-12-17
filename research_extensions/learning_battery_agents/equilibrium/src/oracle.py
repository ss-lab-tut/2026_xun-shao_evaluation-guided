"""Diagnostic only. The assignment including the entire future is known at enrollment."""
from assess import *
rows=[]
for m,y in product([0,1,2,3,8,9],[11,12]):
    d=load(m,y)
    for i,w in enumerate(d):
        z=w[None]
        for kind in ('free','CCE','CE'):
            p=select(z,kind)
            if p is None:
                rows.append([m,y,i,kind,False,None]+[None]*6)
                continue
            gaps=audit(u(z),p)
            r=p@w
            rows.append([m,y,i,kind,True,pack(p),*gaps,*r[[2,4,5]]])
df=pd.DataFrame(rows,columns='mode year idx kind feasible rule cce ce conditional credit sends fail'.split())
df.to_csv('results/oracle.csv',index=False,float_format='%.9f')
print(df.query('idx>=32').groupby(['mode','year','kind']).feasible.sum().unstack())
