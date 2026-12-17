from games import *
import pandas as pd
u=np.stack([[[2,5],[4,2],[3,5]],[[50,1],[2,4],[3,0]]],axis=-1).astype(float)
v=u.reshape(6,2)
def row(method,p):
    x=p@v
    return [method,*x,fair(x),*audit(u,p),*p]
def queue(kind,T=50000,V=40):
    # Direct regret-queue variant, with running-gradient utility; not Neely's theorem.
    G=matrix(u,kind);q=np.zeros(len(G));a=np.zeros(6);running=np.zeros(2)
    rows=[]
    for t in range(1,T+1):
        j=np.argmax(V*(v@(np.array([10,1])/(1+running)))-q@G)
        q=np.maximum(q+G[:,j],0)
        running+=(v[j]-running)/t
        a[j]+=1
        if t in [100,1000,10000,T]:
            assert (G@(a/t)<=q/t+1e-9).all()
            rows.append(row(kind+'_queue_'+str(t),a/t))
    return rows
rows=[]
for k in ['free','CCE','CE']:
    p=neely(u,k);rows.append(row(k,p))
    if k=='CCE':
        assert np.allclose(p@v,[3.7323,5.9091],atol=.0001)
        assert audit(u,p)[1]>.1
    if k=='CE':assert np.allclose(p@v,[3.5,2.4],atol=1e-6)
    if k!='free':rows+=queue(k)
df=pd.DataFrame(rows,columns='mode u1 u2 objective CCE mapCE conditionalCE aa ab ba bb ca cb'.split())
df.to_csv('results/reference.csv',index=False,float_format='%.10f')
print(df.iloc[:,:7].round(6).to_string(index=False))
