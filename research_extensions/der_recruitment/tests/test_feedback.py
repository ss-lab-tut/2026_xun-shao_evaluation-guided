from pathlib import Path
from itertools import product
import sys, unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from feedback import decide,authorize,pivotal_groups
class FeedbackTests(unittest.TestCase):
    def test_changing_identity(self):
        # 2 commands are feasible throughout, but their identities change.
        fee=np.array([1.,1.,1.2])
        args=(np.array([0,2]),np.arange(3),fee,2.3,2)
        self.assertEqual(tuple(authorize(.05,*args)),(0,2))
        self.assertEqual(tuple(authorize(.15,*args)),(0,1))
        self.assertEqual(pivotal_groups([1],.05,[100],3.6,*args),[0])
    def test_numeric_boundary(self):
        args=(np.arange(10),np.arange(10),np.r_[np.full(3,1.4),np.full(7,2.25)]+.26*750/3600,20.9815,10)
        self.assertEqual(len(authorize(.26*(1500+58*90)/3600,*args)),10)
        self.assertEqual(len(authorize(.26*(1500+59*90)/3600,*args)),9)
    def test_all_releases_and_minimal_queries(self):
        rng=np.random.default_rng(813)
        sec=[90,120,150]
        for trial in range(180):
            n=int(rng.integers(2,7))
            k=int(rng.integers(1,n+1))
            v=rng.uniform(.5,2.,n)
            groups=rng.integers(0,3,int(rng.integers(1,8)))
            amount=np.array([sec[i]*.26/3600 for i in groups])
            t=np.r_[np.zeros(n),150-np.array(sec)[groups]]
            base=n*.26*150/3600
            prior=rng.permutation(n)[:k]
            pool=np.argsort(v)
            cap=base+v[prior].sum()+rng.uniform(-.01,amount.sum()+.01)
            args=(prior,pool,v,cap,k)
            query,*_=decide(np.arange(len(t))<n,t,*args,.26)
            outcomes={}
            for bits in product([0,1],repeat=len(groups)):
                residual=cap-base-np.dot(amount,bits)
                if v[prior].sum()<=residual+1e-10:
                    expected=tuple(prior)
                else:
                    chosen=[]
                    for j in pool[:k]:
                        if residual+1e-10<v[j]:break
                        chosen.append(j)
                        residual-=v[j]
                    expected=tuple(chosen)
                outcomes[bits]=expected
            self.assertEqual(query,len(set(outcomes.values()))>1)
            actual=pivotal_groups(np.bincount(groups,minlength=3),base,sec,.26,*args)
            pivot=set()
            for bits,a in outcomes.items():
                for i,g in enumerate(groups):
                    b=list(bits)
                    b[i]=1-b[i]
                    if a!=outcomes[tuple(b)]:pivot.add(g)
            self.assertEqual(set(actual),pivot)
if __name__=='__main__':unittest.main()
