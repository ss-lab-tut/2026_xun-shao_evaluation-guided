from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import t
root=Path(__file__).resolve().parents[1]
out=root/'results'
def run():
    x=pd.read_csv(out/'equal.csv')
    assert len(x)==192 and not x.duplicated(['dataset','method','seed']).any()
    assert (x.pass10.eq(x.miss<=24)).all()
    trace=pd.read_csv(out/'equal_train.csv')
    lines=[];stats=[];pairs=[]
    for arm in ['Learned','TS']:
        g=np.random.default_rng(7930)
        w=np.zeros(12)
        data=trace[trace.arm==arm]
        assert data.step.tolist()==list(range(12))
        for _,row in data.iterrows():
            z=g.standard_normal((6,12))
            r=row.iloc[2:26].values.astype(float).reshape(6,2,2).mean(2)
            grad=(r[:,0]-r[:,1])@z/1.2
            w=np.clip(w+.08*grad/max(np.linalg.norm(grad),1.),-.4,.4)
            np.testing.assert_allclose(w,row.iloc[26:].values.astype(float),rtol=0,atol=1e-9)
    for k,y in [('hard','2011--12'),('second','2012--13'),('raw','2012--13 raw')]:
        g=x[x.dataset==k].drop(columns='dataset').set_index(['method','seed']).sort_index()
        for a in ['Learned','TS']:
            z=g.loc[a]
            assert z.index.tolist()==list(range(27001,27033))
            lines.append(f'{y} & {a} & {z.pass10.sum()}/32 & {z.energy.mean():.1f} & {z.tx.mean():.0f} & {z.idle.mean():.2f} & {z.payment.mean():.0f} '+r'\\')
        d=g.loc['Learned']-g.loc['TS']
        pairs.append([k,int((g.loc['Learned'].pass10*g.loc['TS'].pass10).sum()),int((d.idle<0).sum()),int((d.energy<0).sum()),int((d.tx<0).sum()),int((d.payment<0).sum())])
        for m in ['energy','miss','tx','idle','payment']:
            z=d[m];v=z.mean();ci=t.ppf(.975,31)*z.std()/np.sqrt(32)
            stats.append([k,m,v,v-ci,v+ci,(d.pass10>0).sum(),(d.pass10<0).sum()])
    pd.DataFrame(pairs,columns='dataset both_pass lower_idle lower_energy lower_tx lower_payment'.split()).to_csv(out/'equal_pairs.csv',index=False)
    (root/'paper/equal.tex').write_text('\n'.join(lines)+'\n')
    pd.DataFrame(stats,columns='dataset metric delta lo hi gained lost'.split()).to_csv(out/'equal_diffs.csv',index=False,float_format='%.6f')
if __name__=='__main__': run()
