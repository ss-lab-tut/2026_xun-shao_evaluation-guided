"""Optional: reproduce the frozen 2010–11 residual on its original simulator settings."""
from replay import BASE, DATA, rank, m, np, ProcessPoolExecutor, get_context, os
def reward(job):
    s,w=job
    m.DETAIL=[]
    _,d,_,_=m.simulate((256,s,'timeg','e14022524.main-21',10,'pretiev0012bank',80,.06,'learn',w,'none','157'))
    return np.sum((d[:,1]==10)+.01*d[:,1]-.00025*d[:,2]-.001*d[:,4])
if __name__=='__main__':
    m.DB=dict(np.load(DATA/'y10.npz'))
    m.PRICE=0
    m.KIND='original'
    m.PARAM=None
    m.ARM='Learned'
    rng=np.random.default_rng(7930)
    theta=np.zeros(12)
    rows=[]
    with ProcessPoolExecutor(int(os.getenv('WORKERS','7')),mp_context=get_context('fork')) as pool:
        for j in range(12):
            z=rng.standard_normal((6,12))
            tasks=[(19201+2*j+i,theta+sgn*.1*v) for v in z for sgn in (1,-1) for i in (0,1)]
            values=list(pool.map(reward,tasks))
            rows.append(values)
            scores=np.array(values).reshape(6,2,2).mean(2)
            grad=(scores[:,0]-scores[:,1])@z/12/.1
            theta=np.clip(theta+.08*grad/max(np.linalg.norm(grad),1.),-.4,.4)
            print(j+1,theta,flush=True)
    np.savetxt(BASE.parent/'runs'/'training_rewards.csv',rows,delimiter=',')
    np.testing.assert_allclose(theta,rank,rtol=0,atol=1e-9)
