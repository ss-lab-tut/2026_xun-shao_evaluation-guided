"""Main paper experiment and matched diagnostics."""
import argparse
import subprocess
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import numpy as np
import pandas as pd
from scipy.stats import t
from experiment import simulate,planner

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=6)
    opts=parser.parse_args()
    subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC','queue.cpp','-o','scheduler.so'],check=True)
    seed_ids=range(1100,1148)
    arms=('queue+fairbandit','queue+fairbanditlearn','queue+fairknownforecast',
          'queue+fairforecast','queue+fairlearn','queue+fairobedient+obey','learn+fair')
    tasks=list(product((4,),(.9,),arms,seed_ids,(True,)))
    tasks+=list(product((8,),(.9,1.),('queue+fairforecast','queue+fairobedient+obey'),range(1100,1116),(True,)))
    with ProcessPoolExecutor(opts.workers) as pool:
        rows=list(pool.map(simulate,tasks,chunksize=2))
    df=pd.DataFrame(rows,columns='homes p mode seed met high follow welfare gap delivered cce actual_signal action_ce'.split())
    assert len(df)==400 and np.isfinite(df.select_dtypes('number')).all().all()
    df.to_csv('primary.csv',index=False)
    group=['homes','p','mode']
    df.groupby(group).mean().drop(columns='seed').to_csv('primary_means.csv')
    z=df[df.homes==4]
    differences=[]
    for col in ('welfare','follow','met','actual_signal'):
        v=z.pivot(index='seed',columns='mode',values=col)
        for other in arms:
            diff=v['queue+fairforecast']-v[other]
            interval=diff.mean()+t.ppf([.025,.975],len(diff)-1)*diff.sem()
            differences.append([col,other,diff.mean(),*interval])
    pd.DataFrame(differences,columns='metric comparator difference lower upper'.split()).to_csv('paired.csv',index=False)
    print('Fairness optimum and supporting-hyperplane gap:',planner(4,.9,np.linspace(2,2.5,4),0,True,True))
if __name__=='__main__':
    main()
