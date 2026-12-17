from replay import DATA as rdata,BASE,OUT,rank,dataset,m,pd,np,os,ProcessPoolExecutor,get_context
from pathlib import Path
import sys
def case(job):
    y,s,arm,link,mode,hi=job
    m.DB=dict(np.load(rdata/'y10.npz')) if y==10 else dataset(y)
    m.DOROUTES=(s>=35000 and link=='yes' and (mode.startswith('adaptive') or (mode=='dense' and hi==225)))
    m.ROUTES=[]
    m.ARM=arm
    m.DETAIL=[]
    m.PRICE=1
    m.KIND='split'
    m.PARAM=None
    m.FBLOG=[]
    m.LINK=link
    m.FEEDBACK=mode
    theta=rank if arm in ('Learned','PB') else []
    u,d,*_=m.simulate((256,s,'timeg',f'e140{hi}24.main-21',10,'pretiev0012goal11bank',80,.06,'learn',theta,'none','largest'))
    f=np.array(m.FBLOG)
    assert f.shape==(245,13) and d.shape==(245,19)
    assert min(d[:,11])>=-1e-8 and max(d[:,3])<=20.98150001 and min(d[:,3]-d[:,4])>=-1e-8
    assert u.hours.max()<=20+1e-8 and np.isclose(u.payment.sum(),d[:,4].sum()) and u.fired.sum()==d[:,1].sum()
    if link=='legacy' and s<27000 and os.environ.get('REF'):
        with np.load(Path(os.environ['REF'])/f'{y}_{s}_{arm}.npz') as z:
            np.testing.assert_array_equal(d,z['days'])
            np.testing.assert_array_equal(u.values,z['users'])
    miss=int((d[:,1]<10).sum())
    old=d[:,2]-f[:,4]
    row=dict(year=y,seed=s,arm=arm,link=link,mode=mode,high=hi,miss=miss,pass10=int(miss<=24),energy=d[:,1].sum(),tx=d[:,2].sum(),idle=d[:,6].sum(),payment=d[:,4].sum(),budget=((d[:,15]>=10)&(d[:,8]<10)).sum(),bound=d[:,3].max(),max_hours=u.hours.max(),min_credit=d[:,11].min(),poll_days=f[:,0].sum(),polls=f[:,1].sum(),negative=f[:,2].sum(),negative_homes=f[:,3].sum(),same_path_dense=old.sum(),same_path_simple=old.sum()+f[:,5].sum(),simple_days=f[:,6].sum(),silent_diff=f[:,7].sum(),mismatch=f[:,8].sum(),only_identity=f[:,12].sum())
    np.savez_compressed(OUT/('_'.join(map(str,job))+'.npz'),d=d,u=u.values,f=f,routes=np.array(m.ROUTES))
    return row
def jobs(phase):
    if phase=='fit':
        return [(10,s,'Learned','yes','dense',225) for s in range(35001,35033)]
    if phase=='test':
        grid=[(a,'yes',mode) for a in ['Learned','Root','TS'] for mode in ['dense','defer']]
        grid+=[('Learned','legacy','dense'),('Learned','yes','shift'),('Learned','yes','once')]
        return [(y,s,a,l,b,225) for s in range(36001,36033) for y in (11,12) for a,l,b in grid]
    if phase=='pilot':
        return [(y,s,'Learned',l,a,225) for s in range(26001,26033) for y in (11,12) for l,a in [('yes','defer'),('yes','silent'),('yes','dense'),('legacy','dense')]]
    if phase=='adaptive':
        return [(y,s,'Learned','yes',mode,225) for s in range(36001,36033) for y in (11,12) for mode in ('adaptive','adaptive_loss')]
    if phase=='price':
        return [(y,s,'Learned','yes',mode,hi) for s in range(36001,36017) for y in (11,12) for mode in ('dense','defer') for hi in (210,240)]
    if phase=='smoke':
        return [(11,26001,'Learned','yes',a,225) for a in ['dense','defer','silent','once','shift']]
    raise ValueError(phase)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    todo=jobs(sys.argv[1])
    if sys.argv[1]=='adaptive':
        from train_timing import fit
        from packed import pack
        _,m2,m3=fit()
        m.MODEL=list(map(pack,[m2,*m3]))
    rows=[]
    with ProcessPoolExecutor(int(os.getenv('WORKERS','8')),mp_context=get_context('fork')) as pool:
        for i,row in enumerate(pool.map(case,todo),1):
            rows.append(row)
            if i%16==0 or i==len(todo):
                df=pd.DataFrame(rows)
                path=BASE.parent/'evidence'/f'{sys.argv[1]}.csv'
                if i==len(todo):
                    df.to_csv(path.with_suffix('.tmp'),index=False)
                    path.with_suffix('.tmp').replace(path)
                print(i,len(todo),flush=True)
    print(df.groupby(['year','arm','mode','link'])[['energy','miss','pass10','tx','idle','poll_days','polls','same_path_simple','mismatch']].mean().round(3).to_string())
