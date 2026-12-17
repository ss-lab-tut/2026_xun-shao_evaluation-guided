from replay import dataset,rank,m,pd,np,os,ProcessPoolExecutor,get_context
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
v=root/'v3'
out=root/'runs'
def run(job):
    y,s,a,p,h=job
    m.ARM=a;m.PRICE=1;m.KIND='split';m.PARAM=None;m.DB=dataset(y)
    m.LINK='yes';m.FEEDBACK=p;m.DOROUTES=False;m.FBLOG=[];m.DETAIL=[];m.V3=True;m.VLOG=[];m.LEASELOG=[]
    theta=rank if a=='Learned' else []
    u,d,*_=m.simulate((256,s,'timeg',f'e140{h}24.main-21',10,'pretiev0012goal11bank',80,.06,'learn',theta,'none','largest'))
    f=np.array(m.FBLOG); z=np.array(m.VLOG)
    assert len(f)==len(z)==len(d)==245
    cap=20.9815
    assert d[:,3].max()<=cap+1e-8 and d[:,11].min()>=-1e-8 and u.hours.max()<=20+1e-8
    assert abs(u.payment.sum()-sum(d[:,4]))<1e-7 and u.fired.sum()==d[:,1].sum()
    if not p.startswith(('pad','L_uninsured')):assert (d[:,4]<=d[:,3]+1e-8).all()
    np.savez_compressed(out/('_'.join(map(str,job))+'.npz'),d=d,u=u.values,f=f,z=z,l=np.array(m.LEASELOG))
    row=dict(year=y,seed=s,arm=a,mode=p,high=h,miss=int(sum(d[:,1]<10)),energy=d[:,1].sum(),tx=d[:,2].sum(),idle=d[:,6].sum(),payment=d[:,4].sum(),max_day_tx=d[:,2].max(),days_pay_over_bound=int(sum(d[:,4]>d[:,3]+1e-9)),max_over_bound=max(d[:,4]-d[:,3]),days_pay_over_cap=int(sum(d[:,4]>cap+1e-9)),max_over_cap=max(d[:,4]-cap),diff_vs_full_same_state=f[:,8].sum(),set_diff=z[:,0].sum(),lost_yes_mass=z[:,1].sum(),lost_yes_days=sum(z[:,2]>0),invitations=z[:,5].sum(),yestries=z[:,6].sum(),max_reservation=d[:,3].max(),maxhours=max(u.hours))
    if m.LEASELOG:
        t=np.array(m.LEASELOG)
        assert t.shape==(245,10)
        assert (d[:,2]==d[:,12]+t[:,3]+t[:,4]+t[:,9]+f[:,1]).all()
        row.update(short_offers=t[:,0].sum(),expiry=t[:,1].sum(),stale_cmd=t[:,2].sum(),ack=t[:,3].sum(),status_sends=t[:,4].sum(),stale_yes=t[:,5].sum(),pass10=int(row['miss']<=24))
    return row
def jobs(arg):
    for y in [11,12]:
        for s in range(36001,36033):
            for a in ['Learned','Root','TS']:
                if arg=='repair' and a=='Learned':
                    for p in ['check','guard']:yield y,s,a,'L_'+p+'_trace',225
                    if s<=36016:
                        for p in ['check','guard']:yield y,s,a,'L_'+p+'_burst',225
                        for p in ['fixed10','fixed20']:yield y,s,a,'L_'+p+'_trace',225
                if arg=='front' and a=='Learned':
                    for p in ['live','prefix32','prefix48']:yield y,s+1000,a,'L_'+p+'_trace',225
                if arg=='legacy3' and a=='Learned':
                    for p in ['late','ruleC']:yield y,s+1000,a,'L_'+p+'_trace',225
                if arg=='grant' and a=='Learned':
                    for p in ['uninsured','short','all','protected','reply','last']:yield y,s,a,'L_'+p+'_trace',225
                if arg=='holdout' and a=='Learned':
                    for p in ['uninsured','check','guard','reply']:yield y,s+1000,a,'L_'+p+'_trace',225
                if arg=='stress' and a=='Learned' and s<=36016:
                    for p in ['short','protected','uninsured']:yield y,s,a,'L_'+p+'_burst',225
                if arg=='base':
                    for p in ['pad0','silent']+(['pad1','pad2'] if a=='Learned' else []):yield y,s,a,p,225
                if arg=='pilot' and a=='Learned':yield y,s-10000,a,'silent',225
if __name__=='__main__':
    arg=sys.argv[1]
    rows=[]
    with ProcessPoolExecutor(int(os.getenv('WORKERS',6)),mp_context=get_context('fork')) as w:
        for i,row in enumerate(w.map(run,jobs(arg)),1):
            rows.append(row)
            if i%32==0:print(i,flush=True)
    df=pd.DataFrame(rows)
    df.to_csv(v/(arg+'.csv'),index=False)
    print(df.groupby(['year','arm','mode'])[['miss','energy','tx','days_pay_over_bound','days_pay_over_cap']].mean().round(3))
