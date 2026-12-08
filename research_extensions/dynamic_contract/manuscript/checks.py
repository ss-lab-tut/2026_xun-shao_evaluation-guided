"""Cross-check the response solver by Bellman iteration on shared input kernels."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import public_update as pub
from capped_dispatch import models, YES
from cap_refinement import refine

def check(seed, cell):
    truth, operator, household = models(seed, cell)
    pi, pay, _ = refine(operator, pub.planner(operator), 5.)
    pi2, pay2, _ = refine(operator, pub.planner(operator), np.full((128,5),5.))
    np.testing.assert_array_equal(pi,pi2)
    np.testing.assert_allclose(pay,pay2,atol=1e-9,rtol=0)
    assert pay.max() <= 35+1e-8 and pay.min() >= 0
    for model in (truth, household):
        accept, refuse, miss, r0, r1, _, _, q, action = pub.reduce_model(model,pi)
        for i in range(4):
            own = action==i+1
            v = np.zeros_like(pay)
            for _ in range(1500):
                yes = r1[:,i]+own*pay+.95*(accept@v)
                no = r0[:,i]+.95*(refuse@v)
                lost = r0[:,i]+.95*(miss@v)
                next_v = q*np.where(own,np.maximum(yes,no),yes)+(1-q)*lost
                if np.max(abs(next_v-v))<1e-12: break
                v=next_v
            else: raise AssertionError("Bellman iteration")
            _, expected = pub.best(pub.reduce_model(model,pi),YES,pay,i)
            np.testing.assert_allclose(v,expected,atol=1e-8,rtol=0)
if __name__=='__main__':
    for pair in [(144,0),(155,19),(172,30),(191,63)]: check(*pair)
    root=Path(__file__).resolve().parent
    regions=pd.read_csv(root/'regions.csv')
    matched=pd.read_csv(root/'matched.csv')
    assert len(matched)==48 and not matched.duplicated(['seed','method']).any()
    assert not matched[['objections','learned','refused']].to_numpy().any()
    a=regions.query('method=="update5"')
    assert not a[['objections','learned','refused']].to_numpy().any()
    b=regions.query('method=="risk" and hi==0.85 and seed>=168')
    assert b.learned.sum()==1 and b.refused.sum()==18
    print("Four Bellman and scalar/vector regression cases and published profile counts passed.")
