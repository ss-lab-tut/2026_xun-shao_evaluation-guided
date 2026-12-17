import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from lease import adaptive

class Adaptive(unittest.TestCase):
    def test_unobserved(self):
        rng=np.random.default_rng(71)
        for i in range(400):
            starts=np.sort(rng.choice([0,30,60],size=rng.integers(20,257)))
            hits=np.zeros(len(starts),bool)
            hits[rng.choice(len(starts),size=rng.integers(0,21),replace=False)]=True
            t=adaptive(starts,hits)
            charged=np.where(hits,150-starts,t).sum()
            self.assertLessEqual(19.95+.26*(7500+charged)/3600,20.9815+1e-10)
            for w in [0,30,60]:
                known=starts<=w
                seen=hits[known].copy()
                seen[starts[known]==w]=~seen[starts[known]==w]
                self.assertTrue(np.array_equal(adaptive(starts[known],seen),t[known]))

    def test_duration(self):
        starts=np.array([0]*12+[30]*24+[60]*220)
        flags=np.zeros(256,bool)
        t=adaptive(starts,flags)
        self.assertTrue(np.all((t==5)|(t==150-starts)))
