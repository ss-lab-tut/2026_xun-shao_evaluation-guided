import pandas as pd,numpy as np
from scipy.stats import t
from pathlib import Path
def describe(a):
    m=a.mean(); w=a.sem()*t.ppf(.975,len(a)-1)
    return [len(a),m,m-w,m+w,int((a>1e-6).sum()),int((a< -1e-6).sum())]
b=pd.read_csv('results/base.csv')
assert len(b)==448 and not b.duplicated(['year','seed','rank','local']).any()
b.groupby(['year','local','rank']).mean().to_csv('results/means.csv',float_format='%.8f')
rows=[]
for y in (11,12):
    def arm(i,r):
        return b.query('year==@y and local==@i and rank==@r').set_index('seed').sort_index()
    for name,left,right in [('joint',(2,11),(1,9)),('central',(1,11),(1,9)),('local',(2,9),(1,9)),('residual',(1,9),(1,8)),('ucb',(1,9),(1,12)),('ucbsmall',(1,9),(1,13))]:
        for field in ['tx','fail','credit','full','pay','lastfail','lasttx','lastcredit','profit']:
            diff=arm(*left)[field]-arm(*right)[field]
            assert len(diff)==32 and diff.notna().all()
            rows.append([y,name,field]+describe(diff))
pd.DataFrame(rows,columns='year comparison metric n mean low high positive negative'.split()).to_csv('results/paired.csv',index=False,float_format='%.8f')
for name,n in [('geo',384),('fine',384)]:
    g=pd.read_csv('results/'+name+'.csv')
    assert len(g)==n and not g.duplicated(['group','seed','local','rank','prep']).any()
    g.groupby(['group','local','rank','prep']).mean().to_csv('results/'+name+'_means.csv',float_format='%.8f')
a=pd.read_csv('results/confirm.csv')
assert len(a)==256 and not a.duplicated(['year','seed','home']).any()
x=[]
for (y,h),v in a.groupby(['year','home']):
    x.append([y,h]+describe(v.gain)+list(v[['baseline','deviation','low','high','devL','devH','paydiff']].mean()))
c=pd.DataFrame(x,columns='year home n gain lowCI highCI positive negative ref dev refLow refHigh devLow devHigh paydiff'.split())
c.to_csv('results/deviations.csv',index=False,float_format='%.8f')
print(c.round(3).to_string(index=False))

a=pd.read_csv('results/regconfirm.csv')
assert len(a)==256 and not a.duplicated(['year','seed','home']).any()
x=[]
for (y,h),v in a.groupby(['year','home']):
    x.append([y,h]+describe(v.gain)+list(v[['baseline','deviation','low','high','devL','devH','paydiff']].mean()))
c=pd.DataFrame(x,columns='year home n gain lowCI highCI positive negative ref dev refLow refHigh devLow devHigh paydiff'.split())
c.to_csv('results/regdeviations.csv',index=False,float_format='%.8f')
print(c.round(3).to_string(index=False))
b=pd.read_csv('results/fixed.csv')
assert len(b)==256 and not b.duplicated(['year','home','seed']).any()
u=[]
for (y,h),z in b.groupby(['year','home']):
    u.append([y,h]+describe(z.gain)+list(z[['oldFail','oldPass','oldCredit','oldTx','oldPay','fail','pass10','credit','tx','pay']].mean()))
e=pd.DataFrame(u,columns='year home n gain lo hi positive negative oldFail oldPass oldCredit oldTx oldPay fail pass10 credit tx pay'.split())
e.to_csv('results/fixed_means.csv',index=False,float_format='%.8f')
print(e.round(3).to_string(index=False))
