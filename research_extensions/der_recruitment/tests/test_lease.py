import numpy as np
import sys, unittest
from pathlib import Path
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from lease import assign,exchange,confirm

class TestLease(unittest.TestCase):
    def test_no_grant_creation(self):
        for marks in product((False,True),repeat=6):
            m=np.array(marks)[:,None]
            for got in (False,True):
                ok,q,a=confirm(np.ones(1,bool),np.full(1,got),np.ones(1,bool),np.zeros(1,bool),m)
                self.assertEqual(ok[0],bool(got and (m[::2]&m[1::2]).any()))
                self.assertLessEqual(a[0],q[0])
                self.assertTrue(1<=q[0]<=3)

    def test_ack_cost(self):
        for marks in product((False,True),repeat=8):
            m=np.array(marks)[:,None]
            ok,n,acks=exchange([True],m[::2],m[1::2])
            stop=next((j+1 for j in range(4) if marks[2*j] and marks[2*j+1]),4)
            self.assertEqual(stop,n[0])
            self.assertEqual(acks[0],sum(marks[0:stop*2:2]))
            self.assertEqual(ok[0],any(marks[i] and marks[i+1] for i in range(0,8,2)))

    def test_prefix_and_limit(self):
        for w in (0,12,128,256):
            starts=np.r_[np.zeros(w),np.full(256-w,60)]
            g=assign(starts,'protected',20.9815,2.25)
            for j in (1,10,100,255):
                np.testing.assert_array_equal(g[:j],assign(starts[:j],'protected',20.9815,2.25))
            self.assertLessEqual(g.sum()*.26/3600+19.95+(7500+3000)*.26/3600,20.9815+1e-9)
            k=np.sum(g>5)
            self.assertGreater((g.sum()+150-starts[k]-5+7500+3000)*.26/3600+19.95,20.9815)

    def test_hidden_counterexample(self):
        self.assertLess(19.95+.26*(9000+58*90)/3600,20.9815)
        self.assertGreater(19.95+.26*(9000+59*90)/3600,20.9815)

    def test_budget_enumeration(self):
        for a in product(range(5),repeat=5):
            # 0 decline, 1 YES lost, 2 grant lost, 3 renewed idle, 4 delivered.
            x=np.array(a)
            for ttl in [np.full(5,5),np.array([150,120,5,5,5])]:
                regular=ttl>5
                full=np.array([150,120,90,90,90])
                actual=np.where(x==0,0,np.where(x==4,full+750,np.where((x>=3)|regular,full,ttl)))
                upper=np.where(x>=2,full,ttl)+750*(x==4)
                self.assertTrue(np.all(actual<=upper))
if __name__=='__main__':unittest.main()
