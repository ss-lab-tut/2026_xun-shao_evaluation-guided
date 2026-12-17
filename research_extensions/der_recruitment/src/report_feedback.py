"""Rebuild tables from per-assignment CSV without using raw inputs."""
from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import t
root=Path(__file__).resolve().parents[1]
ev=root/'evidence'
paper=root/'paper'
def data(name):
    return pd.read_csv(ev/(name+'.csv'))
def fmt(v):return f'{v:.0f}'
def yr(y):return f'{2000+y}--{y+1}'
def tex(name,rows):
    (paper/(name+'.tex')).write_text(''.join(' & '.join(map(str,r))+r' \\'+'\n' for r in rows))
def interval(x):
    h=t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
    return x.mean(),x.mean()-h,x.mean()+h
def build():
    x=pd.concat([data('test'),data('adaptive')],ignore_index=True)
    w=data('timing')
    assert len(x)==704 and len(w)==1536
    assert not x.duplicated(['year','seed','arm','mode','link']).any()
    assert not w.duplicated(['year','seed','arm','schedule']).any()
    assert (x.bound<=20.98150001).all() and (x.min_credit>=-1e-8).all() and (x.max_hours<=20+1e-8).all()
    assert (x.pass10==(x.miss<=24)).all()
    assert (x[x['mode'].isin(['adaptive','defer'])].mismatch==0).all()
    a=[];b=[];c=[];paired=[]
    for y in [11,12]:
        for arm in ['Learned','Root','TS']:
            g=x.query("year==@y and arm==@arm and link=='yes'").set_index(['mode','seed']).sort_index()
            s=w.query('year==@y and arm==@arm').set_index(['schedule','seed']).sort_index()
            ref=g.loc['dense']
            assert list(ref.index)==list(range(36001,36033))
            name={'Learned':'Pooled','Root':'Root','TS':'TS'}[arm]
            for m in (['defer','adaptive'] if arm=='Learned' else ['defer']):
                v=g.loc[m]
                for col in ['pass10','miss','energy','idle','payment','max_hours']:
                    np.testing.assert_array_equal(v[col],ref[col])
                np.testing.assert_array_equal(s.loc['learned' if m=='adaptive' else 'deferred'].tx,v.tx)
            total=ref.tx.mean()
            for schedule in ['deferred','threshold','learned','two_splits','hindsight','wave2','wave3','both']:
                v=s.loc[schedule]
                for control,u in [('dense',ref.tx),('deferred',s.loc['deferred'].tx),('threshold',s.loc['threshold'].tx),('two_splits',s.loc['two_splits'].tx)]:
                    paired.append([y,arm,schedule,control,*interval(v.tx-u),int((v.tx<u).sum()),100*(1-v.tx.mean()/u.mean()),v['rounds'].mean(),v.polls.mean()])
            a.append([yr(y),name,int(ref.pass10.sum()),f'{ref.energy.mean():.1f}',f'{ref.idle.mean():.2f}',fmt(total),fmt(g.loc['defer'].tx.mean())])
            b.append([yr(y),name,*[fmt(s.loc[k].tx.mean()) for k in ['deferred','threshold','two_splits','learned','hindsight']]])
            if arm=='Learned':
                for mode,label in [('dense','Full'),('once','One negative'),('shift','Late, loss'),('adaptive','Timed'),('adaptive_loss','Timed, loss')]:
                    v=g.loc[mode]
                    c.append([yr(y),label,int(v.pass10.sum()),f'{v.miss.mean():.2f}',f'{v.energy.mean():.1f}',fmt(v.tx.mean()),int(v.mismatch.sum())])
    tex('matched',a);tex('routing',b);tex('loss',c)
    pd.DataFrame(paired,columns='year arm schedule reference delta lo hi wins saving_pct poll_days polls'.split()).to_csv(ev/'paired.csv',index=False,float_format='%.7f')
    for name,count in [('pilot',256),('fit',32),('price',128)]:
        d=data(name)
        assert len(d)==count
        if name=='price':
            p=[]
            for (y,h),v in d.groupby(['year','high']):
                l=v[v['mode']=='dense'].sort_values('seed')
                q=v[v['mode']=='defer'].sort_values('seed')
                np.testing.assert_allclose(l[['seed','miss','energy','idle','payment']],q[['seed','miss','energy','idle','payment']])
                p.append([yr(y),f'{h/100:.2f}',int(l.pass10.sum()),f'{l.miss.mean():.2f}',fmt(l.tx.mean()),fmt(q.tx.mean()),f'{100*(1-q.tx.mean()/l.tx.mean()):.1f}'])
            tex('prices',p)
    print('All matched and schedule checks passed.')
if __name__=='__main__':build()
