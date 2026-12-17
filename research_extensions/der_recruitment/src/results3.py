from pathlib import Path
import sys
import pandas as pd,numpy as np
from scipy.stats import t
root=Path(__file__).resolve().parents[1]
v=root/'v3'
counts=dict(pilot=64,base=512,grant=384,repair=256,stress=96,holdout=256,front=192,legacy3=128)
def load():
    parts=[]
    for k,n in counts.items():
        d=pd.read_csv(v/(k+'.csv'))
        assert len(d)==n
        d['block']=k
        d['pass10']=(d.miss<=24).astype(int)
        parts.append(d)
    x=pd.concat(parts,ignore_index=True)
    assert not x.duplicated('year seed arm mode high'.split()).any()
    assert x.maxhours.max()<20+1e-8 and x.max_reservation.max()<20.98150001
    assert x.days_pay_over_cap.sum()==0
    cert=~x['mode'].str.startswith(('pad','L_uninsured'))
    assert x[cert].days_pay_over_bound.sum()==0
    return x

def audit(x):
    for r in x.itertuples():
        with np.load(root/'runs'/f'{r.year}_{r.seed}_{r.arm}_{r.mode}_{r.high}.npz') as file:
            d,u,z,f=[file[k] for k in ('d','u','z','f')]
            if r.mode.startswith('L_'):l=file['l']
        assert d.shape==(245,19) and u.shape==(256,10) and z.shape==(245,11)
        np.testing.assert_allclose(d[:,[1,2,6,4]].sum(0),[r.energy,r.tx,r.idle,r.payment],atol=1e-7,rtol=0)
        np.testing.assert_allclose(d[:,[1,4,5,12,16]].sum(0),u[:,[3,8,4,1,2]].sum(0),atol=1e-7,rtol=0)
        assert d[:,3].max()<=20.98150001 and d[:,11].min()>=-1e-8 and u[:,4].max()<=20+1e-8
        assert int((d[:,1]<10).sum())==r.miss
        assert int((d[:,4]>d[:,3]+1e-9).sum())==r.days_pay_over_bound
        assert int((d[:,4]>20.9815+1e-9).sum())==r.days_pay_over_cap
        assert np.all(d[:,4]<=d[:,3]+z[:,1]+1e-8)
        if r.mode.startswith('L_'):
            assert (d[:,2]==d[:,12]+l[:,3]+l[:,4]+l[:,9]+f[:,1]).all()
            if r.block=='legacy3':
                with np.load(root/'runs'/f'{r.year}_{r.seed}_{r.arm}_L_reply_trace_{r.high}.npz') as ref:
                    np.testing.assert_array_equal(ref['u'],u)
                    np.testing.assert_array_equal(ref['d'][:,[1,4,5,6,8]],d[:,[1,4,5,6,8]])
                    assert not f[:,8].any()
            assert (l[:,2]<=l[:,5]).all()
            assert int(l[:,2].sum())==r.stale_cmd
        else:assert np.array_equal(f[:,4],-f[:,2]) and (f[:,1]==0).all()
    print('verified',len(x),'runs',len(x)*245,'days')

def calculate(x):
    a=x.groupby(['block','year','arm','mode']).agg(n=('seed','size'),tx=('tx','mean'),kwh=('energy','mean'),miss=('miss','mean'),passed=('pass10','sum'),stale=('stale_cmd','mean'),idle=('idle','mean'),paid=('payment','mean'),above=('days_pay_over_bound','sum'),cap=('days_pay_over_cap','sum')).reset_index()
    a.to_csv(v/'summary.csv',index=False,float_format='%.7f')
    w=x.query("block in ['holdout','front','legacy3']").copy()
    w['policy']=w['mode'].str.split('_').str[1]
    contrast=[]
    for year,g in w.groupby('year'):
        g=g.set_index(['policy','seed']).sort_index()
        for left in ['guard','live','check']:
            for right in ['reply','late','ruleC','uninsured','prefix32','prefix48','check','guard']:
                if left==right:continue
                for k in ['energy','tx','miss','stale_cmd','idle']:
                    d=g.loc[left][k]-g.loc[right][k]
                    assert len(d)==32 and d.notna().all()
                    h=t.ppf(.975,31)*d.std()/np.sqrt(32)
                    contrast.append([year,left,right,k,d.mean(),d.mean()-h,d.mean()+h])
    pd.DataFrame(contrast,columns='year left right metric difference lower upper'.split()).to_csv(v/'paired.csv',index=False,float_format='%.7f')
    with open(root/'paper'/'validation3.tex','w') as f:
        for y in (11,12):
            for name,label in [('reply','Full'),('late','Late'),('ruleC','Rule C'),('uninsured','Zero'),('check','Short+'),('guard','Prefix+'),('prefix32','First 32'),('prefix48','First 48'),('live','Adaptive')]:
                row=a[(a.year==y)&(a['mode']=='L_'+name+'_trace')&a.block.isin(['holdout','front','legacy3'])].iloc[0]
                f.write(f'{y} & {label} & {row.tx:.0f} & {row.kwh:.1f} & {row.miss:.2f} & {row.passed} & {row.stale:.2f} & {row.above}'+r' \\'+'\n')
    print(a[a.block.isin(['holdout','front','legacy3'])].round(2).to_string(index=False))
if __name__=='__main__':
    x=load()
    if '--audit' in sys.argv:audit(x)
    calculate(x)
