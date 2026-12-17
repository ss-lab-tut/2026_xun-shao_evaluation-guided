"""Post-selection sensitivity of M2 policies, paired operations, and fleet diagnostic."""
from assess import *
from private import private_gap
types=pd.read_csv('results/types.csv').values[32:,1:]>=.10
rows=[];strategies=[];paired=[];regional=[]
for y in (11,12):
    d=load(2,y)
    z=d[32:]
    p=select(d[:32],'CE')
    assert p.max()>1-1e-10
    a,b=divmod(p.argmax(),4)
    for i,rec in enumerate((a,b)):
        for alt in range(4):
            if rec==alt:continue
            g=z[:,4*(alt if i==0 else a)+(alt if i==1 else b),i]-z[:,4*a+b,i]
            sd=g.std(ddof=1)/np.sqrt(len(g))
            rows.append([y,[11,243][i],rec,alt,g.mean(),g.mean()+student.ppf(1-.05/12,31)*sd,
                         (g>1e-7).sum(),g.max(),g[~types[:,i]].mean(),g[types[:,i]].mean(),sum(types[:,i])])
    for m in (0,1,2,3,8,9):
        w=load(m,y)[32:]
        strategies.append([m,y,pack(p),private_gap(w,types,p),*metrics(w,p)])
    for m,l in [(2,1),(9,2),(1,0),(2,0),(3,0),(2,3)]:
        r,t=[load(k,y)[32:,4*a+b,:] for k in [m,l]]
        for j,c in enumerate(fields):
            g=r[:,j]-t[:,j]
            h=student.ppf(.975,31)*g.std(ddof=1)/np.sqrt(len(g))
            paired.append([y,m,l,c,g.mean(),g.mean()-h,g.mean()+h,g.mean()/t[:,j].mean()*100])
    for m in (2,1,9,3):
        path=Path('results/fleet.csv' if m==2 else f'results/fleet{m}.csv')
        if not path.exists() or path.stat().st_size==0:continue
        a1=pd.read_csv(path).query('year==@y')
        if len(a1)!=1024:continue
        default=a1.query('advised==action').sort_values('home')
        assert len(default)==256 and default.credit.nunique()==1
        assert np.isclose(default.credit.iloc[0],load(m,y)[32,p.argmax(),2])
        g=a1.pivot(index='home',columns='action',values='u').values-default.u.to_numpy()[:,None]
        r=g.max(1)
        regional.append([m,y,pack(p),int((r>1e-7).sum()),int((r>.1).sum()),int((r>1).sum()),r.max(),r.argmax(),r.mean(),r[11],r[243],*default.iloc[0][['credit','sends','fail','pay']]])
for fname,x,c in [('fixed_rule',strategies,['mode','year','rule','private']+cols),
                  ('fixed_pairs',paired,'year mode reference metric diff lo hi percent'.split()),
                  ('inference',rows,'year home recommended alternate avg upper wins maximum low high n_high'.split()),
                  ('fleet_summary',regional,'mode year rule profitable over010 over1 maximum home mean g11 g243 credit sends fail pay'.split())]:
    df=pd.DataFrame(x,columns=c)
    df.to_csv(f'results/{fname}.csv',index=False,float_format='%.9f')
    if fname in ['inference','fleet_summary']:print(df.round(4).to_string(index=False))
