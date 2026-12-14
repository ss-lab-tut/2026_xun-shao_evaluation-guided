"""Dispatch-only ablation. All homes accept; one contemporaneous availability bit."""
from physical import *
def dispatch(n):
    results=[]
    selected=rules[rules.N==n].query('pstar <= 1.15').sort_values('W').iloc[-1]
    for line in Path(f'pol{n}_1.txt').read_text().splitlines():
        seed,cap,b,h,span,arm,*rest=line.split()
        if (cap,b,h,span)!=('1.15','0','0','32768'):continue
        ids=np.array(rest[::2],int)-1;k=3*n//8
        rng=np.random.default_rng(int(seed)+42);keys=rng.random((120,n));mix=rng.random(120)<selected.alpha
        home_scale=rng.uniform(.75,1.25,n);ds=rng.uniform(.85,1.15,(120,n))
        for load in [6.,12.,18.]:
            for method in ['baseline','pv_first','pv_kwh','one_bit','undispatched']:
                soc=np.full(n,3.);energy=bought=success=0;D=0
                for t,day in enumerate(range(245,365)):
                    demand=load*home_scale*ds[t]
                    balance=pv[day,ids]-.65*demand
                    grid=np.maximum(0,-balance-soc*eta)
                    soc=np.clip(soc+eta*np.maximum(balance,0)+np.minimum(balance,0)/eta,0,6)
                    available=soc*eta>=1;yy=v[ids,day]>=3;send=np.zeros(n)
                    if z[day] and method!='undispatched':
                        rank=keys[t]+mix[t]*yy+(2*(~available) if method=='one_bit' else 0)
                        if method=='pv_first':rank=keys[t]-yy.astype(float)
                        if method=='pv_kwh':rank=-pv[day,ids]+1e-9*keys[t]
                        for g,num in enumerate([int(selected.quota),k-int(selected.quota)]):
                            lo=g*n//2;ix=np.argpartition(rank[lo:lo+n//2],num-1)[:num]+lo
                            send[ix]=available[ix]
                    soc-=send/eta;grid+=np.maximum(0,.35*demand-soc*eta)
                    soc=np.maximum(0,soc-.35*demand/eta)
                    if t>=30:
                        bought+=sum(grid);energy+=send.sum()
                        if z[day]:D+=1;success+=send.sum()==k
                results.append([n,seed,load,method,D,energy,success,bought,soc.sum()])
    return results
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:rows=sum(pool.map(dispatch,[32,128,256]),[])
 pd.DataFrame(rows,columns='N seed load method days energy full_days import_kwh final_soc'.split()).to_csv('availability.csv',index=False)
