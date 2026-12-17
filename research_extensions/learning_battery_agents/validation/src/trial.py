from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import os,sys,subprocess,itertools as it,numpy as np,pandas as pd
def run(a):
    y,s,i,m,v,z=a
    args=list(map(str,[y,s,i,m,128,2,100,0,2300,v,z]))
    p=subprocess.run(['cache/team']+args,check=True,capture_output=True,text=True)
    key='_'.join(args)
    x=np.loadtxt('runs/'+key+'.csv',delimiter=',');u=np.loadtxt('runs/'+key+'_homes.csv',delimiter=',')
    assert x.shape==(980,26) and u.shape==(256,10)
    assert np.all(x[:,14]<=x[:,15]+1e-8)
    pay=x[:,13]+.65*x[:,24]
    assert np.all(pay.reshape(-1,4).sum(1)<=x[::4,15]+1e-8)
    assert abs(pay.sum()-u[:,2].sum())<1e-5
    net=x[:,23]-x[:,22]+x[:,5]
    assert np.allclose(net,x[:,6],atol=1e-7)
    miss=(net+1e-8<x[:,2]).reshape(-1,4).any(1)
    imp=np.maximum(x[:,23],0)-np.maximum(x[:,22]-x[:,5],0)
    last=x[-328:]
    changes=list(map(int,p.stderr.strip().split(','))) if p.stderr else [0]*8
    if v<0:
        np.savetxt('runs/'+key+'.pay',u[:,8],fmt='%.12f')
    profit=u[v,8] if v>=0 else 0
    if v>=0:
        base=np.loadtxt('runs/'+'_'.join(args[:-2]+['-1','0'])+'.pay')
        return list(a)+[profit,base[v],profit-base[v]]
    return list(a)+[int(miss.sum()),int(miss.sum()<=24),x[:,7].sum(),x[:,2].reshape(-1,4)[~miss].sum(),x[:,9:13].sum()+x[:,25].sum(),pay.sum(),u[:,8].sum(),(u[:,8]<-1e-7).sum(),(imp+1e-8<x[:,2]).reshape(-1,4).any(1).sum(),miss[-82:].sum(),last[:,7].sum(),last[:,9:13].sum()+last[:,25].sum(),pay[-328:].sum()]+changes
def jobs(phase):
    if phase=='base':
        for y,s in it.product([11,12],range(49001,49033)):
            for i,m in [(1,8),(1,9),(2,9),(1,11),(2,11),(1,12),(1,13)]:yield y,s,i,m,-1,0
    if phase=='dev':
        ids=np.random.default_rng(1412).choice(256,size=8,replace=False)
        for y,s in it.product([11,12],range(49001,49017)):
            for v,z in it.product(ids,[1,2,3]):yield y,s,2,11,v,z
if __name__=='__main__':
    for phase in sys.argv[1:]:
        keys=list(jobs(phase));assert len(set(keys))==len(keys)
        with ProcessPoolExecutor(int(os.getenv('WORKERS','6'))) as w:
            out=[]
            for j,r in enumerate(w.map(run,keys)):
                if (j+1)%100==0:print(phase,j+1,len(keys),flush=True)
                out.append(r)
        extra='fail pass10 credit full tx pay profit neg impfail lastfail lastcredit lasttx lastpay changed op0 op1 op2 op3 h0 h1 h2' if phase=='base' else 'profit baseline delta'
        df=pd.DataFrame(out,columns=('year seed local rank home alt '+extra).split())
        df.to_csv('results/'+phase+'.csv',index=False,float_format='%.9f')
        print(df.groupby(['year','local','rank'] if phase=='base' else ['year','alt']).mean().round(3).to_string(),flush=True)
