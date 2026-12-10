import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
rows=[];tails=[]
for label,prefix in [('previous',''),('contract','pre_')]:
 for e in [0.,.01,.05,.1]:
    d=pd.read_csv(f'{prefix}eps_{e}_report_runs.csv.gz')
    for (n,c,m),g in d.groupby(['reports','cost','method']):
        gap=g.gap
        rows.append([label,e,n,c,m,g.recovery.mean(),(gap>e+1e-7).mean(),gap.mean(),gap.median(),gap.quantile(.9),gap.max()])
        if e==0 and n==128 and m=='point':
            tails.append([label,c,*[(gap>t+1e-7).mean() for t in [0,.01,.05,.1,.25]]])
out=pd.DataFrame(rows,columns='timing eps n cost method welfare violation mean_gap median_gap p90_gap max_gap'.split());out.to_csv('frontier.csv',index=False)
tail=pd.DataFrame(tails,columns='timing cost above0 above001 above005 above010 above025'.split());tail.to_csv('tails.csv',index=False)
fig,axes=plt.subplots(2,2,figsize=(9,5.5),sharex=True)
for i,label in enumerate(['previous','contract']):
 for j,c in enumerate([3.5,4.]):
    ax=axes[i,j];a=out.query('n==128 and timing==@label and cost==@c')
    for m,name,mark in [('point','Point (assumes compliance)','x'),('hist','Likelihood interval','o'),('full','Full range','+')]:
        z=a[a.method==m];ax.plot(z.eps,z.welfare,marker=mark,label=name)
    ax.set_title(f'{label} / high cost {c:g}');ax.grid(alpha=.25)
    if i:ax.set_xlabel('Allowed deviation gain')
    if not j:ax.set_ylabel('Welfare recovery (%)')
axes[0,0].legend(fontsize=7)
fig.tight_layout();fig.savefig('frontier.png',dpi=180)
