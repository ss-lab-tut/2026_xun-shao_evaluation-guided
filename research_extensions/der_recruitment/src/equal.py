"""Post-primary stress test. Matched offline search with TS and forecast scores."""
import replay as r
from replay import BASE,DATA,OUT,m,np,pd,ProcessPoolExecutor,get_context,os
def job(args):
    db,seed,arm,w=args
    m.DB=dbs[db]
    m.DETAIL=[]
    m.PRICE=1
    m.KIND='split'
    m.PARAM=None
    m.ARM=arm
    u,d,_,_=m.simulate((256,seed,'timeg','e14022524.main-21',10,'pretiev0012goal11bank',80,.06,'learn',w,'none','largest'))
    assert d[:,3].max()<=20.98150001 and (d[:,4]<=d[:,3]+1e-9).all() and d[:,11].min()>=-1e-8
    assert np.isclose(u.payment.sum(),d[:,4].sum()) and u.hours.max()<20+1e-8 and u.fired.sum()==d[:,1].sum()
    if db=='train':
        return np.sum((d[:,1]==10)+.01*d[:,1]-.00025*d[:,2]-.001*d[:,4])
    np.savez_compressed(OUT/f'equal_{db}_{seed}_{arm}.npz',days=d,users=u.values)
    miss=int((d[:,1]<10).sum())
    return [db,seed,arm,miss,int(miss<=24),d[:,1].sum(),d[:,2].sum(),d[:,6].sum(),d[:,4].sum()]
def optimize(results):
    return np.array(results).reshape(6,2,2).mean(2)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    dbs={'train':dict(np.load(DATA/'y10.npz')),'hard':r.dataset(11),'second':r.dataset(12),'raw':dict(np.load(DATA/'y12.npz'))}
    theta={'Learned':np.zeros(12),'TS':np.zeros(12)}
    rng=np.random.default_rng(7930)
    with ProcessPoolExecutor(int(os.getenv('WORKERS','8')),mp_context=get_context('fork')) as pool:
        rewards=[]
        for j in range(12):
            z=rng.standard_normal((6,12))
            tasks=[('train',19201+2*j+i,a,theta[a]+sgn*.1*v) for a in theta for v in z for sgn in (1,-1) for i in (0,1)]
            pay=list(pool.map(job,tasks))
            for a,block in zip(theta,np.split(np.array(pay),2)):
                v=optimize(block)
                grad=(v[:,0]-v[:,1])@z/1.2
                theta[a]=np.clip(theta[a]+.08*grad/max(np.linalg.norm(grad),1.),-.40,.40)
                rewards.append([a,j,*block,*theta[a]])
            print('step',j+1,flush=True)
        pd.DataFrame(rewards,columns=['arm','step']+[f'r{i}' for i in range(24)]+[f'w{i}' for i in range(12)]).to_csv(OUT/'equal_train.csv',index=False)
        jobs=[(db,s,a,w) for s in range(27001,27033) for db in ('hard','second','raw') for a,w in theta.items()]
        df=pd.DataFrame(pool.map(job,jobs),columns='dataset seed method miss pass10 energy tx idle payment'.split())
        df.to_csv(OUT/'equal.csv',index=False)
        print(df.groupby(['dataset','method']).mean())
