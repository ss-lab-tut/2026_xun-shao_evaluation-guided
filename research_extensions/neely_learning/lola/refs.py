import pandas as pd
from audit import metrics
x=pd.read_csv('counts.csv').query('window==2')
rows=[]
for (seed,B),g in x.groupby(['seed','operator_learns']):
 n=g.action//2+g.action%2
 _,_,w,f,_,_,_,gap=metrics(g); p=g['count']/20000
 rows.append([seed,B,w,f,gap,p@n,p@(n>=1+g.state)])
r=pd.DataFrame(rows,columns='seed B welfare follow gap units met'.split())
assert len(r)==576
r.to_csv('reference_metrics.csv',index=False)
print(r.query('seed>=592').groupby('B').mean())
x=pd.read_csv('learned.csv').query('mode==3')
print('fresh min follow/max gap',x.follow.min(),x.gap.max())
