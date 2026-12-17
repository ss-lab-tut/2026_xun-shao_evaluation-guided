"""All comparisons pair on the same operations-calendar and assignment."""
from screen import *
import pandas as pd
from scipy.stats import t
out=Path('pricing/results')
def read(file,rebate):
    a=pd.read_csv(out/(file+'.csv'))
    if 'gate' not in a:a['gate']=2300
    a['rebate']=rebate
    a=a[a.seed.isin(seeds[32:])].copy()
    assert a.maxratio.max()<=1+1e-8
    a['pass24']=1.*(a.miss<=24)
    return a
cases=pd.concat([read('screen',.65),read('controls',.65),read('split',.50)])
keys=['year','price','rank','rebate','gate']
cols='credit full sends miss pass24 paid prep tight profit'.split()
gr=cases.groupby(keys)
assert len(gr)==28 and gr.size().eq(32).all()
agg=gr[cols].mean()
agg['passes']=gr.pass24.sum()
agg.to_csv(out/'operations.csv',float_format='%.8f')
print(agg.query('gate==2300')[['credit','sends','miss','passes','paid','tight','profit']].round(2).to_string())
def trial(y,p,r=.65,k=9):
    return cases.query('year==@y and gate==2300 and price==@p and rank==@k and rebate==@r').set_index('seed').loc[seeds[32:]]
pairs=[]
for y in (11,12):
    base=trial(y,0.)
    old=pd.read_csv('results/matrix2.csv')
    old=old.query('year==@y and a==0 and b==0').set_index('seed').loc[seeds[32:]]
    assert np.allclose(base[['credit','sends','miss','paid','full','profit']],old[['credit','sends','fail','pay','full','profit']],atol=1e-7,rtol=0)
    for name,x,z in [('floor_vs_old',trial(y,1.18,.5),base),('floor_vs_mid',trial(y,1.18,.5),trial(y,1.1)),
        ('price_only',trial(y,1.18),base),('mid_vs_old',trial(y,1.10),base),
        ('rebate_only',trial(y,1.18,.5),trial(y,1.18)),('rank_only',trial(y,1.18,.5),trial(y,1.18,.5,8)),
        ('vs_matched_budget',trial(y,1.18,.5),trial(y,0.,.5))]:
        for c in cols:
            v=x[c]-z[c];d=v.mean();ci=v.sem()*t.ppf(.975,31)
            pairs.append([y,name,c,d,d-ci,d+ci,100*d/z[c].mean() if z[c].mean() else np.nan,int((v>1e-7).sum()),int((v<-1e-7).sum())])
pd.DataFrame(pairs,columns='year comparison metric mean lo hi percent higher lower'.split()).to_csv(out/'paired.csv',index=False,float_format='%.8f')
if 'short' in argv:quit()
exits=[];events=[]
for f,rebate in [('exits',.65),('exits_split',.5)]:
    for (y,p),g in pd.read_csv(out/(f+'.csv')).groupby(['year','price']):
        h=g.set_index('seed').loc[seeds[32:]]
        assert np.allclose(h[['credit','sends','miss','paid']],trial(y,p,rebate)[['credit','sends','miss','paid']],rtol=0,atol=1e-7)
        if p==1.18:assert h.maximum.max()<1e-7
        exits.append([y,p,rebate,h.actions.sum(),h.profitable.sum(),h.maximum.max(),h.initial.sum(),h.maxinitial.max(),h['mean'].mean()])
assert len(exits)==10
pd.DataFrame(exits,columns='year price rebate events profitable maximum initial maxinitial mean'.split()).to_csv(out/'stopping.csv',index=False,float_format='%.9f')
if 'stops' in argv:quit()
details=[];routes=[]
for prefix,r in [('a',.65),('b',.50),('c',.50)]:
    for path in sorted(out.glob(prefix+'*_9_2300_32_10.csv')):
        data=pd.read_csv(path)
        assert len(data)==5120 and not data.duplicated(['year','home','action']).any()
        assert data.maxratio.max()<=1+1e-7
        for (y,p,mode),d in data.groupby(['year','price','scheme']):
            z=d.query('action==0').set_index('home').sort_index()
            assert np.isclose(z.utility.sum(),z.profit.iloc[0],atol=1e-7,rtol=0)
            same=['credit','sends','miss','paid','full','profit']
            ref=trial(y,p,r).iloc[0]
            if prefix=='c':
                carry=pd.read_csv(out/'carry.csv')
                ref=carry.query('year==@y and roll==2.36 and price==1.18 and rank==9 and seed==645528').iloc[0]
                assert d.minbalance.min()>=-1e-7
            if mode!=3 or p==1.18:
                assert np.allclose(z[same],ref[same].values,rtol=0,atol=1e-7)
            else:events.append([y,mode,p,r,*z.iloc[0][same].values])
            U=d.pivot(index='home',columns='action',values='utility')
            un=U.sub(U[0],axis=0).to_numpy()
            if p==1.18:assert np.max(abs(un[:,[1,2]]))<1e-7
            if mode==0:
                one=d.query('action==1').set_index('home').sort_index()
                for j in [11,243]:

                    mv=pd.read_csv('results/matrix2.csv')
                    exp=mv[(mv.year==y)&(mv.seed==seeds[32])&(mv.a==int(j==11))&(mv.b==int(j==243))].iloc[0]
                    assert abs(one.loc[j,'utility']-exp['u' if j==11 else 'v'])<1e-7
                dif=one-z
                for tag,m in [('all',np.ones(256,bool)),('positive',un[:,1]>1e-7)]:
                    v=dif[m]
                    routes.append([y,tag,len(v),v.high.mean(),v.high_kwh.mean(),v.low_kwh.mean(),v.utility.mean(),(v.high>0).sum()])
            for n in (4,10):
                a=un[:,:n];g=a.max(axis=1)
                row=[y,mode,p,r,2.36 if prefix=="c" else 0.,n,int((g>1e-7).sum()),int((g>.10).sum()),int((g>1).sum()),g.mean(),g.max(),g.argmax(),a[g.argmax()].argmax(),*z.iloc[0][same].values]
                details.append(row)
assert len(details)==40
pd.DataFrame(details,columns='year scheme price rebate roll menu profitable over010 over1 mean max worst action credit sends miss paid full profit'.split()).to_csv(out/'strategic.csv',index=False,float_format='%.9f')
pd.DataFrame(routes,columns='year group n high_calls high_kwh low_kwh utility more_calls'.split()).to_csv(out/'priority.csv',index=False,float_format='%.9f')
