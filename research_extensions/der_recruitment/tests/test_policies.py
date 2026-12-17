import unittest,sys
from pathlib import Path
from itertools import product
import numpy as np
from scipy.special import expit
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from baselines import cucb_avg,ucb,Posterior,chance_prefix
from sizing import block
class Tests(unittest.TestCase):
    def test_strict_threshold(self):
        # Sum exactly D-1/2 requires another arm.
        ids=cucb_avg(np.array([5,5,5,5]),np.full(4,10),12,np.ones(4,bool),2)
        self.assertEqual(ids.tolist(),[0,1,2,3])
    def test_ucb(self):
        yes=np.array([1,0,9])
        n=np.array([2,30,10])
        np.testing.assert_allclose(ucb(yes,n,16),[1,np.sqrt(1.25*np.log(16)/30),1])
        self.assertEqual(cucb_avg(yes,n,16,np.array([0,1,1],bool),10).tolist(),[2,1])
    def test_ts_against_dense_inverse(self):
        rng=np.random.default_rng(714)
        model=Posterior(2,7,71)
        cov=np.eye(7)
        mu=np.zeros(7)
        for _ in range(30):
            x=rng.normal(size=7)
            y=int(rng.random()<.5)
            xi=np.sqrt(x@cov@x+(x@mu)**2)
            for k in range(3):
                inv=np.linalg.inv(cov)
                P=np.linalg.inv(inv+(expit(xi)-.5)/xi*np.outer(x,x))
                m=P@(inv@mu+(y-.5)*x)
                xi=np.sqrt(x@P@x+(x@m)**2)
            mu,cov=m,P
            model.observe(np.array([0]),x[None,:],np.array([y]))
            np.testing.assert_allclose(model.mean[0],mu,atol=1e-11)
            np.testing.assert_allclose(model.cov[0],cov,atol=1e-11)
            np.testing.assert_array_equal(model.cov[1],np.eye(7))
    def test_pb_enumeration(self):
        for p in [np.array([0.,.9,.4,1.,.8]),np.array([.4,.8,.9,.7,.91])]:
            for h in range(7):
                q=[]
                for n in range(len(p)+1):
                    prob=sum(np.prod(np.where(b,p[:n],1-p[:n])) for b in product((0,1),repeat=n) if sum(b)>=h)
                    if prob>=.9-1e-14:q.append(n)
                self.assertEqual(chance_prefix(p,h),min(q,default=len(p)))
    def test_stopping_and_last_prefix(self):
        a=np.full(50,.5)
        decide=block(a,a,a,a,a,11,'split',None)
        self.assertEqual(decide(12,11,0,0),12)
        self.assertEqual(decide(12,6,0,0),19)
        self.assertEqual(decide(12,6,0,1),32)
    def test_old_rank_training(self):
        theta=np.zeros(12)
        rng=np.random.default_rng(7930)
        for row in np.loadtxt(ROOT/'results/training_rewards.csv',delimiter=','):
            z=rng.standard_normal((6,12))
            v=row.reshape(6,2,2).mean(2)
            g=(v[:,0]-v[:,1])@z/1.2
            theta=np.clip(theta+.08*g/max(1.,np.linalg.norm(g)),-.4,.4)
        np.testing.assert_allclose(theta,np.loadtxt(ROOT/'src/rank.txt'),rtol=0,atol=1e-9)
if __name__=='__main__': unittest.main()
