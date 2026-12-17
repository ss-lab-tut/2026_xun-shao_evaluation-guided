"""Solve offline, then apply an unchanged recommendation on paired unseen assignments."""
from games import *
import pandas as pd
from pathlib import Path
from scipy.stats import t as student
from sys import argv
fields=['u','v','credit','full','sends','fail','pay','profit','grid']
def load(m,y):
    df=pd.read_csv(f'results/matrix{m}.csv')
    z=df[df.year==y]
    assert len(z)==64*16
    assert np.array_equal(z[['a','b']].values,np.tile(list(product(range(4),repeat=2)),(64,1)))
    assert (z.seed.to_numpy().reshape(64,16)==(np.random.default_rng(261218).choice(900000,64,replace=False)+100000)[:,None]).all()
    return z[fields].values.reshape(-1,16,len(fields))
def u(z):
    return z.mean(0)[:,:2].reshape(4,4,2)
def constraints(z):
    av=z.mean(0)
    return [av[:,5]-24,.995*av[0,2]-av[:,2]]
def select(z,k):
    extra=constraints(z)
    if k=='blockCE':
        extra=np.vstack([extra]+[matrix(u(q),'CE') for q in np.array_split(z,2)])
        k='CE'
    return solve(u(z),k,z.mean(0)[:,4],extra)
def pack(p):
    return '|'.join(f'{j//4}{j%4}={a:.6f}' for j,a in enumerate(p) if a>1e-7)
def metrics(z,p):
    vals=np.einsum('ijk,j->ik',z,p)
    a=vals.mean(0)
    gaps=audit(u(z),p)
    worlds=np.array([audit(t[:,:2].reshape(4,4,2),p)[1] for t in z])
    return [*a,*gaps,np.mean(worlds),np.sum(worlds>1e-7),np.mean((z[:,:,5]<=24)@p),np.mean((vals[:,2]>=.995*z[:,0,2])),a[2]/z[:,0,2].mean()]
cols=fields+' cce ce conditional disclosed_gain disclosed_cases pass_rate retention_rate energy_ratio'.split()
if __name__=='__main__':
    arms=list(map(int,argv[1:])) if argv[1:] else [0,1,2,3,8,9]
    rows=[];solutions={};feas=[];gains_rows=[]
    for m,y in product(arms,[11,12]):
        data=load(m,y)
        for split,z in [('train',data[:32]),('all',data),('test_oracle',data[32:])]:
            for k in ['unchanged','free','CCE','CE','blockCE']:
                p=np.eye(16)[0] if k=='unchanged' else select(z,k)
                feas.append([m,y,split,k,p is not None])
                if p is None:continue
                solutions[m,y,split,k]=p
                for label,ev in [(split,z)]+([('test',data[32:])] if split=='train' else []):
                    rows.append([m,y,label,k,pack(p),*metrics(ev,p)])
                    if label=='test' and k=='CE':
                        for i,b,g in gains(u(ev)):
                            for a in range(4):
                                mask=(np.indices((4,4))[i].ravel()==a)
                                if a!=b and p[mask].sum()>1e-8:
                                    gains_rows.append([m,y,i,a,b,p[mask].sum(),g[mask]@p[mask]/p[mask].sum()])
    df=pd.DataFrame(rows,columns=['mode','year','sample','device','policy']+cols)
    df.to_csv('results/performance.csv',index=False,float_format='%.9f')
    pd.DataFrame(feas,columns='mode year sample device feasible'.split()).to_csv('results/feasible.csv',index=False)
    pd.DataFrame(gains_rows,columns='mode year player advised alternative mass gain'.split()).to_csv('results/deviation.csv',index=False,float_format='%.9f')
    print(df.query('sample=="test" and device=="CE"')['mode year policy cce ce disclosed_gain sends fail pass_rate credit pay'.split()].round(3).to_string(index=False))
    summary=[]
    for m,l in [(1,0),(2,1),(9,2),(9,8),(9,0),(3,0),(2,3)]:
        if {m,l}-set(arms):continue
        for y in [11,12]:
            for k in ['unchanged','CE']:
                if any((j,y,'train',k) not in solutions for j in [m,l]):continue
                a,b=[np.einsum('ijk,j->ik',load(j,y)[32:],solutions[j,y,'train',k]) for j in (m,l)]
                for col,field in enumerate(fields):
                    diff=a[:,col]-b[:,col];d=diff.mean()
                    r=student.ppf(.975,31)*diff.std(ddof=1)/np.sqrt(32)
                    summary.append([m,l,y,k,field,d,d-r,d+r,100*d/b[:,col].mean() if b[:,col].mean() else np.nan])
    pd.DataFrame(summary,columns='mode reference year device metric diff lower upper percent'.split()).to_csv('results/paired.csv',index=False,float_format='%.8f')
