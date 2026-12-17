import numpy as np
def block(p,fee,wt,Q,hours,goal,kind,w):
 # Already ordered. At call time, only positions <i have replied. End is exclusive.
 cdf=np.cumsum(p)
 def end(i,h,l,j):
  if i==len(p) or h>=goal:return i
  mu=cdf[i-1]
  ratio=float(np.clip((h+2)/(mu+2),.25,1.25))
  demand=(goal-h)/ratio
  spare=goal-h
  if kind in ('learn','reserve','split','constant'):
   # beta correction for realised responses; avoid huge second invitations after weak first replies
   goal10=max(0,10-h)
   high=float(fee[i]>1.5)
   x=np.array([1.,(h-6)/6, (min(l,5)-3)/3, high-.5,
     np.log(ratio),min(mu/10,2)-1,2*(p[i:i+12].mean()-.5),
     min(1.,5*(1-wt[i:i+12].mean())),min(1.,Q[i:i+12].mean()/10),
     hours[i:i+12].mean()/80, float(l<3)])
   # Wave 2: leave an expected residual for the final round. Wave 3: extra margin.
   if kind=='reserve':mult=1 if j==0 else 1.75
   else:mult=.70 if j==0 else 2.0
   if kind=='learn':mult*=np.exp(np.clip(w[j]@x,-1.5,1.5))
   if kind=='constant':mult*=np.exp(w[j,0])
   demand=demand*mult
   if j==1:demand=max(demand,goal10)
  return min(len(p),int(1+np.searchsorted(cdf,mu+demand)))
 return end
