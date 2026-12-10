import pandas as pd
from itertools import product
from mechanism import assess
rows=[]
for n,h,c in product([4,8,16],[2.,2.5,3.,3.5,4.],[0.,.25,.5,.75,1.]):
    known,upper,_=assess(n,h,c,0,0,0,0,False)
    declared,_,gap=assess(n,h,c,0,0,0,0)
    assert declared<=known+1e-7
    rows.append([n,h,c,upper,known,declared,100*(known-declared)/upper,100*declared/known,gap])
df=pd.DataFrame(rows,columns='homes high discount upper known declared gap_pp pct_of_known deviation'.split())
df.to_csv('sweep.csv',index=False)
print(df.groupby('homes').gap_pp.agg(['mean','max',lambda x:sum(x>1e-6)]))
print(df.nlargest(6,'gap_pp'))
