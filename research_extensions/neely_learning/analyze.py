import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import t

def table(game):
    if game==0: return np.array([[[2,50],[5,1],[4,2],[2,4],[3,3],[5,0]]],float)
    out=np.empty((2,4,2))
    for s in range(2):
        for a in range(4):
            x,y=divmod(a,2)
            b=(7 if x+y==2 else 2*(x+y)) if s else 5*min(1,x+y)
            out[s,a]=3+b-np.array([2*x,2.5*y])
    return out

def metrics(g):
    game=g.game.iloc[0];u=table(game)
    s,m,a=(g[col].to_numpy() for col in ['state','message','action'])
    p=g['count'].to_numpy()/g['count'].sum()
    av=p@u[s,a]; signal=[]; coarse=[]; ce=[]; follow=[]; obedience=[]
    for i,n in enumerate([u.shape[1]//2,2]):
        rec=m//2 if i==0 else m%2
        act=a//2 if i==0 else a%2
        alt=np.array([u[s,k*2+a%2 if i==0 else a//2*2+k,i] for k in range(n)])
        gains=(alt-u[s,a,i])*p
        def conditional(labels):
            return sum(gains[:,labels==k].sum(1).max() for k in range(n))
        signal.append(max(0,conditional(rec)))
        ce.append(max(0,conditional(act)))
        coarse.append(max(0,gains.sum(1).max()))
        obedience.append(sum(((alt[:,rec==k]-alt[k,rec==k])*p[rec==k]).sum(1).max() for k in range(n)))
        follow.append(p@(act==rec))
    return [av[0],av[1],np.dot([1 if game else 10,1],np.log1p(av)),np.mean(follow),max(coarse),max(ce),max(signal),max(obedience)]

if __name__=='__main__':
    df=pd.read_csv('counts.csv');keys=['game','seed','operator_learns','homes_learn','window']
    records=[]
    for key,g in df.groupby(keys):
        assert g['count'].sum()==[10000,70000,20000][key[-1]]
        records.append([*key,*metrics(g)])
    out=pd.DataFrame(records,columns=keys+'u1 u2 objective follow cce_gap action_ce_gap signal_gain obey_gap'.split())
    assert len(out)==864
    out.to_csv('metrics.csv',index=False)
    last=out.query('window==2')
    print(last.groupby(['game','operator_learns','homes_learn']).mean().round(4).to_string())
    for game,g in last.groupby('game'):
        wide=g.pivot(index='seed',columns=['operator_learns','homes_learn'],values='objective')
        d=wide[1,1]-wide[1,0]-wide[0,1]+wide[0,0]
        print('interaction',game,d.mean(),d.mean()+t.ppf([.025,.975],23)*d.sem())
    # Solve the published CCE-constrained fairness example independently.
    u=table(0)[0];a=np.arange(6)
    A=np.stack([u[:,i]-u[k*2+a%2 if i==0 else a//2*2+k,i] for i,n in enumerate([3,2]) for k in range(n)])
    opt=minimize(lambda p:-np.dot([10,1],np.log1p(p@u)),np.ones(6)/6,bounds=[(0,1)]*6,
        constraints=[dict(type='eq',fun=lambda p:p.sum()-1),dict(type='ineq',fun=lambda p:A@p)],
        method='SLSQP',options={'ftol':1e-11})
    assert opt.success and np.max(abs(opt.x@u-[3.7323,5.9091]))<.002
    print('CCE optimum',opt.x@u,-opt.fun)
