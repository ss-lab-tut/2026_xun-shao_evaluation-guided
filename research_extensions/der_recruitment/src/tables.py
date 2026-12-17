"""Offline, deterministic manuscript rebuild. Requires no network or raw home data."""
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import t,binomtest

root=Path(__file__).resolve().parents[1]
out=root/'results'
paper=root/'paper'
arms=['CU10','CU40','UCB','TS','Mean','Math','PB','Learned']
years=[11,12]
def build():
    d=pd.read_csv(out/'assignments.csv')
    keys=['year','seed','method']
    assert set(d[keys].itertuples(index=False,name=None))==set((y,s,a) for y in years for s in range(26001,26033) for a in arms)
    assert not d.duplicated(keys).any() and not d.isna().any().any()
    assert d.max_hours.max()<=20+1e-8 and d.max_liability.max()<=20.98150001
    assert (d.pass10==(d.miss<=24)).all() and (d.full==10*(245-d.miss)).all()
    assert (d[['accept','reply','budget','command']].sum(axis=1)==d.miss).all()
    assert (d.lower<=d.accept).all() and (d.energy>=d.full).all() and (d.energy<=2450).all()
    assert d.groupby(['year','seed']).lower.nunique().max()==1
    d['miss_pct']=d.miss/2.45
    g=d.groupby(['year','method'])
    m=g.mean(numeric_only=True).drop(columns=['seed','pass10'])
    m['passed']=g.pass10.sum()
    m['tx_share']=100*m.scarce_tx/m.tx
    m.to_csv(out/'summary.csv',float_format='%.7f')
    rows=[]
    data=[]
    ci=[]
    bands=[]
    for y in years:
        year='2011--12' if y==11 else '2012--13'
        data.append(r'\textit{'+year+r'} &&&&&& \\')
        if y==12:data.insert(-1,r'\midrule')
        q=d[d.year==y].set_index(['method','seed']).sort_index()
        for a in arms:
            v=m.loc[y,a]
            name=r'\textbf{Learned}' if a=='Learned' else a
            data.append(f'{name} & {int(v.passed)}/32 & {v.miss_pct:.2f} & {v.energy:.1f} & {v.tx:.0f} & {v.idle:.1f} & {v.payment:.0f} '+r'\\')
            if a=='Learned':continue
            diff=q.loc['Learned']-q.loc[a]
            win=int((diff.pass10>0).sum())
            loss=int((diff.pass10<0).sum())
            p=binomtest(win,win+loss).pvalue if win+loss else 1.
            for col in ['miss','energy','full','tx','idle','payment','profit','total_hours']:
                z=diff[col]
                mu=z.mean()
                h=t.ppf(.975,31)*z.std(ddof=1)/np.sqrt(32)
                rows.append((y,a,col,mu,mu-h,mu+h,win,loss,p,int((q.loc['Learned'].pass10*q.loc[a].pass10).sum())))
                if col=='energy' and a in ['Math','TS','Mean','PB']:
                    ci.append(f'{year} & {a} & {win}/{loss} & {p:.3f} & ${mu:+.2f}\\ [{mu-h:+.3f},{mu+h:+.3f}]$ '+r'\\')
        u=m.loc[y,'Learned']
        bands.append(f'{year} & {u.lower:.2f} & {u.accept-u.lower:.2f} & {u.reply:.2f} & {u.budget:.2f} & {u.command:.2f} & {u.tx_share:.1f} '+r'\\')
    for name,lines in [('totals',data),('paired',ci),('stages',bands)]:
        (paper/(name+'.tex')).write_text('\n'.join(lines)+'\n')
    diff=pd.DataFrame(rows,columns='year comparator metric learned_minus_comparator low high gained lost p_pass both_pass'.split())
    diff.to_csv(out/'paired.csv',index=False,float_format='%.8f')
    print('Confirmed 512 configurations. Pass counts and mean total energy by year')
    print(m[['passed','energy']].round(2))
if __name__=='__main__':build()
