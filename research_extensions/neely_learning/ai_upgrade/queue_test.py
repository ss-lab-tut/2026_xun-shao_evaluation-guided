import ctypes
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import numpy as np
from experiment import simulate,tables
def make_queue(n,fair=False):
    lib=ctypes.CDLL(str(Path(__file__).resolve().with_name('scheduler.so')))
    ints=np.ctypeslib.ndpointer(np.int64,flags='C_CONTIGUOUS')
    real=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
    lib.schedule.argtypes=[ctypes.c_int,ctypes.c_int,ints,real,real,real,ints,ctypes.c_double]
    lib.schedule.restype=None
    lib.fair_schedule.argtypes=[ctypes.c_int,ctypes.c_int,ints,real,real,real,real,ints,ctypes.c_double]
    lib.fair_schedule.restype=None
    z=np.zeros(n)
    q=np.zeros(2*n)
    def schedule(s,table,V,preview=False):
        result=np.empty(len(s),dtype=np.int64)
        if fair:
            lib.fair_schedule(n,len(s),s,*table,q.copy() if preview else q,z.copy() if preview else z,result,V)
        else:
            lib.schedule(n,len(s),s,*table,q.copy() if preview else q,result,V)
        return result
    return schedule
if __name__=='__main__':
    tasks=product((2,4,8),(1.,.9),('queue+homes','queue+obey','queue+learn'),range(820,836))
    with ProcessPoolExecutor(5) as pool: rows=list(pool.map(simulate,tasks,chunksize=2))
    df=pd.DataFrame(rows,columns='homes p mode seed met high follow welfare gap delivered'.split())
    df.to_csv('queue_runs.csv',index=False)
    df.groupby(['homes','p','mode']).mean().drop(columns='seed').to_csv('queue_means.csv')
