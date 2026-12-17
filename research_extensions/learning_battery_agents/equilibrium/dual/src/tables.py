import numpy as np,pandas as pd
from pathlib import Path
P=Path('dual/results')
def read(k,n=None):
 a=pd.concat([pd.read_csv(P/(k+'_'+str(y)+'.csv')) for y in (11,12)],ignore_index=True) if k.startswith('game_') else pd.read_csv(P/(k+'.csv'))
 if n:assert len(a)==n,(k,len(a),n)
 return a
def put(d,k):
 d.reset_index().to_csv(P/(k+'.csv'),index=False,float_format='%.10g')
old=pd.read_csv('reentry/results/confirm.csv').query('variant==2').sort_values(['year','seed'])
fixed=read('fixed',64).sort_values(['year','seed'])
for c in ['year','seed','credit','sends','miss','profit','full','fields','se']:
 assert np.allclose(old[c],fixed[c],atol=1e-6,rtol=0),c
t=pd.concat([read('main',480),read('more',480)]);t['passN']=t.miss<=24
q=t.groupby(['year','mode']).agg({'credit':'mean','sends':'mean','miss':'mean','passN':'sum','peak':'mean','share':'mean','full':'mean','flags':'mean','a0':'mean','a1':'mean','a2':'mean'})
assert len(q)==30 and not t.duplicated(['year','seed','mode']).any()
b=read('stress',320);b['passN']=b.miss<=24
put(b.groupby(['year','mode']).agg({'credit':'mean','sends':'mean','miss':'mean','passN':'sum','peak':'mean','full':'mean'}),'caps')
pair=[]
for y,v in t.groupby('year'):
 for metric in ['sends','credit','miss','full','peak']:
    w=v.pivot(index='seed',columns='mode',values=metric)
    def contrast(key,x,pc=np.nan):
        m=np.random.default_rng(913).choice(x,(20000,len(x))).mean(axis=1)
        pair.append((y,metric,key,x.mean(),*np.quantile(m,[.025,.975]),int((x<0).sum()),pc))
    for r,s in [(1015,1012),(1015,1013),(1015,1014),(1015,1011),(1015,1005),(1015,1001),(1017,1015),(1017,1016),(1025,1015),(1012,1011),(1002,1001)]:
        contrast(f'{r}-{s}',w[r]-w[s],100*(w[r].mean()/w[s].mean()-1))
    for h in [2,5,7]:
        contrast('interaction'+str(h),(w[1010+h]-w[1011])-(w[1000+h]-w[1001]))
pd.DataFrame(pair,columns=['year','metric','contrast','mean','lo','hi','negative','pct']).to_csv(P/'pairs.csv',index=False,float_format='%.9g')
a=read('respond',1152)
a['passN']=a.miss<=24
put(a.groupby(['year','mode','agent']).agg({'skip':'mean','lateSkip':'mean','offers':'mean','late':'mean','bad':'mean','maxloss':'max','loss':'mean','miss':'mean','credit':'mean','paid':'mean','passN':'sum'}),'households')
assert (a.query('agent=="pretrain"').skip==0).all()
g=pd.concat([read('game_'+k,3360) for k in ['main','more']])
assert g.check.max()<1e-6 and not g.duplicated(['year','seed','mode','factor']).any()
z=g.query('factor==1')
assert z.profitable.max()==0 and z.maxgain.max()<1e-7
cross=z.merge(a.query('agent=="pretrain"'),on=['year','seed','mode'],validate='1:1')
for c in ['paid','credit','miss']:
 assert abs(cross[c+'_x']-cross[c+'_y']).max()<1e-6,(c,cross)
q['paid']=z.groupby(['year','mode']).paid.mean()
put(q,'policies')
g['passes']=g.miss<=24;g['no_dev']=g.profitable==0
g['ce_001']=g.maxgain<=.01
cols={'no_dev':'sum','ce_001':'sum','profitable':'mean','maxgain':['mean','max'],'paid':'mean','obeypay':'mean','withheld':'mean','credit':'mean','miss':'mean','passes':'sum'}
w=g.groupby(['year','mode','factor']).agg(cols)
w.columns=['_'.join(col) for col in w.columns]
put(w,'leaders')
cost=z.groupby(['year','mode'])[['n','hsse','rsse','hsae','rsae','hbias','rbias']].sum()
for c in ('h','r'):
 cost[c+'rmse']=(cost[c+'sse']/cost.n)**.5
 cost[c+'mae']=cost[c+'sae']/cost.n
put(cost,'values')
x=read('strict',64)
x['passN']=x.miss<=24
put(x.groupby('year').agg({'passN':'sum','paid':'mean','credit':'mean','miss':'mean','sends':'mean','maxpay':'mean','volume':'mean','pre':'mean'}),'premium')
print('ok',len(g),'game outcomes, best path replay error',g.check.max())
# Finite menu: ex ante common policy, performance constraints for every simulated allocation.
# No favorable filtering at evaluation. Tie rule stated in MODEL.md.
dev=read('game_main');check=read('game_more')
rows=[]
for yr in [0,11,12]:
 train=dev if yr==0 else dev.loc[dev.year==yr]
 test=check if yr==0 else check.loc[check.year==yr]
 groups=train.groupby(['mode','factor'])
 v=groups.agg({'paid':'mean','sends':'mean','miss':'max','profitable':'max','credit':'mean'})
 for w in [0,.001,.01,.1]:
    for guarantee in [0,1]:
        candidates=v.loc[v.miss<=24]
        if guarantee:candidates=candidates.loc[candidates.profitable==0]
        L=candidates.paid+w*candidates.sends
        key=L.idxmin()
        hold=test.loc[(test['mode']==key[0])&(test.factor==key[1])]
        rows.append([yr,w,guarantee,*key,len(candidates),L.min(),len(hold),(hold.miss<=24).sum(),(hold.profitable==0).sum(),hold.miss.mean(),hold.paid.mean(),hold.sends.mean(),hold.credit.mean()])
pd.DataFrame(rows,columns='year weight obey mode factor feasible train_cost n passN no_dev misses paid sends credit'.split()).to_csv(P/'choice.csv',index=False,float_format='%.9g')
sensitivity=read('control',192)
base=z.query('mode==1017').set_index(['year','seed'])
checks=[]
for (y,h),a in sensitivity.groupby(['year','home']):
    ref=base.loc[y].sort_index()
    b=a.set_index('seed').sort_index()
    for c in ('credit','sends','miss','paid'):
        delta=ref[c]-b[c]
        assert len(delta)==32 and not delta.isna().any()
        ci=np.quantile(np.random.default_rng(100).choice(delta,(20000,32)).mean(axis=1),[.025,.975])
        checks.append([y,h,c,ref[c].mean(),b[c].mean(),delta.mean(),*ci,(b.miss<=24).sum()])
pd.DataFrame(checks,columns='year control metric actual alternative delta low high passN'.split()).to_csv(P/'comparison.csv',index=False,float_format='%.10g')
