"""Anonymous four-household direct mechanism; truthful and opt-out constraints after public demand."""
from itertools import product
from math import comb
import numpy as np
import pandas as pd
from scipy.optimize import linprog
P=.9
C=(1.5,3.5)
def build():
 rows=[]
 for D,H in product((1,3),range(5)):
  for l,h in product(range(5-H),range(H+1)):
   for preferred,order in enumerate(((0,1),(1,0),(0,),(1,),())):
    revenue=np.zeros(2);v=0
    for a,b in product(range(l+1),range(h+1)):
     prob=comb(l,a)*comb(h,b)*P**(a+b)*(1-P)**(l+h-a-b)
     delivered=a+b
     R=4*min(D,delivered)*(1 if delivered>=D else .25)
     v+=prob*6*min(D,delivered)
     if delivered:
      winner=next((i for i in order if (a,b)[i]),None)
      if winner is not None:revenue[winner]+=prob*R
    rows.append((D,H,l,h,preferred,v-l*C[0]-h*C[1],*revenue))
 return pd.DataFrame(rows,columns='D H l h priority W payL payH'.split())
def solve(df,margin=0,target_only=False):
 D,H,l,h,_,W,pl,ph=df.to_numpy().T
 def util(s,k,reported,true):
  n=(4-k,k)[reported]
  assert n
  return ((D==s)&(H==k))*((pl,ph)[reported]-(l,h)[reported]*C[true])/n
 A=[];b=[];E=[];be=[];labels=[]
 for s,k in product((1,3),range(5)):
  E.append((D==s)&(H==k));be.append(1)
  for t in (0,1):
   if (4-k,k)[t]==0:continue
   ok=util(s,k,t,t)
   A.append(-ok);b.append(-margin if not target_only or (s,k)==(3,2) else 0.);labels.append(('refuse',s,k,t))
   A.append(util(s,k+1-2*t,1-t,t)-ok);b.append(-margin if not target_only or (s,k)==(3,2) else 0.);labels.append(('lie',s,k,t))
 weights=np.array([comb(4,int(k))/32 for k in H])
 sol=linprog(-weights*W,A_ub=A,b_ub=b,A_eq=E,b_eq=be,bounds=(0,None),method='highs')
 if not sol.success: raise ValueError(sol.message)
 x=sol.x
 assert max(np.array(A)@x-b)<1e-8
 g=df.assign(mass=x,expected=x*W).groupby(['D','H']).agg(achieved=('expected','sum'),upper=('W','max'))
 audit=pd.DataFrame(labels,columns='deviation D H type'.split());audit['truth_advantage']=-np.array(A)@x
 return x,g,audit
if __name__=='__main__':
 df=build()
 for m in (0,.01,.05):
  try: x,g,a=solve(df,m)
  except ValueError as exc:
   print(m,exc);continue
  g.to_csv(f'welfare_{m}.csv');a.to_csv(f'ic_{m}.csv')
  df.assign(probability=x).query('probability>1e-10').to_csv(f'policy_{m}.csv',index=False)
  z=g.groupby('H').mean()
  w=np.array([comb(4,k)/16 for k in range(5)])
  print(m,z.round(5), 'iid recovery',(w@z.achieved)/(w@z.upper),'representative',z.loc[2].achieved/z.loc[2].upper,'min slack',min(a.truth_advantage))
