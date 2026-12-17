"""Check earlier assignment blocks against the current Learned replay."""
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from replay import run, BASE, pd, np

def check(seed):
    _,d=run((11,seed,'Learned'),save=False)
    m=int((d[:,1]<10).sum())
    return [seed,seed//1000,m,int(m<=24),d[:,1].sum(),d[:,2].sum(),d[:,6].sum()]

if __name__=='__main__':
    expected=pd.read_csv(BASE.parent/'results/previous.csv').sort_values('seed')
    seeds=[1000*b+i for b in (21,24,25) for i in range(1,33)]
    with ProcessPoolExecutor(int(os.getenv('WORKERS','6')),mp_context=get_context('fork')) as pool:
        values=list(pool.map(check,seeds))
    np.testing.assert_allclose(values,expected.values,atol=1e-8,rtol=0)
    print('Reproduced 96 prior assignments, passes by block:',expected.groupby('block').pass10.sum().to_dict())
