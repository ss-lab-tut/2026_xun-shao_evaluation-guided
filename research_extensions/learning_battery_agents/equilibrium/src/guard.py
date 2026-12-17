"""Minimize the worst conditional gain across two blocks, using a fixed mode."""
from assess import *
from sys import argv
items=[]
for m,y in product(list(map(int,argv[1:])) if argv[1:] else [0,1,2,3,8,9],[11,12]):
    z=load(m,y)
    for sample,x in [('train',z[:32]),('all',z)]:
        halves=np.array_split(x,2)
        def feasible(e):
            H=np.vstack([matrix(u(a),'CE',e) for a in halves]+[np.array(constraints(x))])
            return solve(u(x),'free',x.mean(0)[:,4],H)
        lo=0;hi=100
        q=feasible(0)
        if q is None:
            if feasible(hi) is None:continue
            for _ in range(33):
                mid=(lo+hi)/2
                if feasible(mid) is None:lo=mid
                else:hi=mid
            q=feasible(hi+1e-7)
        else:hi=0.
        seen=[audit(u(a),q)[2] for a in halves]
        items.append([m,y,sample,hi,*seen,pack(q),*metrics(z[32:],q)])
df=pd.DataFrame(items,columns=['mode','year','source','epsilon','first','second','rule']+cols)
df.to_csv('results/guard.csv',index=False,float_format='%.9f')
print(df.query('source=="train"')[['mode','year','epsilon','rule','ce','conditional','sends']].round(4).to_string(index=False))
