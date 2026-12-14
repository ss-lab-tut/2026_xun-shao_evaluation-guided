"""Day-of selection before the evening request. Central methods see same-day PV, previous
availability & delivered actions and meter rating. Current true SOC is held out."""
from physical import *
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits
threadpool_limits(1)
def fit_load(powers,bits,ship):
    # Fit fixed daily household load on first 137 days from delayed binary telemetry.
    grid=np.arange(6,19.01,.25)[:,None];s=np.full((len(grid),powers.shape[1]),3.)
    error=np.zeros_like(s)
    for power,yes,sent in zip(powers,bits,ship):
        bal=power-.65*grid;s=np.clip(s+eta*np.maximum(bal,0)+np.minimum(bal,0)/eta,0,6)
        # Smooth the kWh cutoff for calibration and score with Brier loss.
        prob=1/(1+np.exp(-2*(s*eta-1)))
        error+=(prob-yes)**2;s=np.maximum(0,s-(sent+.35*grid)/eta)
    return grid[np.argmin(error,axis=0),0]
def one(n):
    res=[]
    for line in Path(f'pol{n}_1.txt').read_text().splitlines():
        seed,cap,b,h,span,arm,*rest=line.split()
        if (cap,b,h,span)!=('1.15','0','0','32768'):continue
        ids=np.array(rest[::2],int)-1;P=pv[:,ids];rng=np.random.default_rng(42+int(seed))
        keys=rng.random((120,n));rng.random(120);hs=rng.uniform(.75,1.25,n);ds=rng.uniform(.85,1.15,(120,n))
        prior=np.random.default_rng(333+int(seed));keys=np.vstack([prior.random((245,n)),keys]);ds=np.vstack([prior.uniform(.85,1.15,(245,n)),ds])
        loads=12*hs*ds;K=n*3//8;quota=K//2
        def dispatch(rank,d):
            m=np.zeros(n,dtype=int)
            if z[d]:
                for start,q in [(0,quota),(n//2,K-quota)]:
                    sel=np.argpartition(rank[start:start+n//2],q-1)[:q]+start;m[sel]=1
            return m
        def before(s,d):
            bal=P[d]-.65*loads[d];return np.clip(s+eta*np.maximum(bal,0)+np.minimum(bal,0)/eta,0,6)
        def after(s,send,d):return np.maximum(0,s-(send+.35*loads[d])/eta)
        def estimate(s,d):
            bal=P[d]-.65*est_load;return np.clip(s+eta*np.maximum(bal,0)+np.minimum(bal,0)/eta,0,6)
        def feat(d,prev_bit,prev_sent,eb):
            return np.column_stack([P[d],P[max(0,d-1)],P[max(0,d-4):d+1].mean(axis=0),capacity[ids],prev_bit,prev_sent,est_load,eb])
        s=np.full(n,3.);bits=[];hist=[];xs=[];ys=[]
        for d in range(275):
            s=before(s,d);yes=s*eta>=1;send=dispatch(-P[d]+1e-9*keys[d],d)*yes
            if d==137:
                est_load=fit_load(P[:d],bits,hist)
                shadow=np.full(n,3.)
                for j in range(d):shadow=np.maximum(0,estimate(shadow,j)-(hist[j]+.35*est_load)/eta)
            if d>=137:
                eb=estimate(shadow,d)
                xs.append(feat(d,bits[-1],hist[-1],eb));ys.append(yes)
                shadow=np.maximum(0,eb-(send+.35*est_load)/eta)
            bits.append(yes);hist.append(send);s=after(s,send,d)
        learner=HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=15,l2_regularization=1,early_stopping=False,random_state=1).fit(np.vstack(xs),np.concatenate(ys))
        for method in ['pv_kwh','physics','learned','one_bit']:
            astate=s.copy();sh=shadow.copy();lastbit=bits[-1];lastsend=hist[-1]
            total=0;full=0;imp=0
            for d in range(275,365):
                bal=P[d]-.65*loads[d];imp+=np.maximum(0,-bal-astate*eta).sum()
                astate=before(astate,d);yes=astate*eta>=1;eb=estimate(sh,d)
                if method=='pv_kwh':rank=-P[d]
                elif method=='physics':rank=-eb-.00001*P[d]
                elif method=='one_bit':rank=-yes.astype(float)+.0001*keys[d]
                else:rank=-learner.predict_proba(feat(d,lastbit,lastsend,eb))[:,1]
                send=dispatch(rank+1e-10*keys[d],d)*yes;total+=send.sum()
                if z[d]:full+=send.sum()==K
                imp+=np.maximum(0,.35*loads[d]-(astate*eta-send)).sum()
                astate=after(astate,send,d);sh=np.maximum(0,eb-(send+.35*est_load)/eta)
                lastbit=yes;lastsend=send
            res.append([n,seed,method,total,full,imp])
    return res
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:r=sum(pool.map(one,[32,128,256]),[])
 pd.DataFrame(r,columns='N seed method delivered full_days imports'.split()).to_csv('forecast.csv',index=False)
