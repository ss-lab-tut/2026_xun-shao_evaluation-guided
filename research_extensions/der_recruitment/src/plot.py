import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from pathlib import Path
import numpy as np,pandas as pd
r=Path(__file__).resolve().parents[1]
d=pd.read_csv(r/'results/assignments.csv')
plt.rcParams.update({'pdf.fonttype':42,'font.size':8,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(3.46,1.98))
xs=np.arange(18,36)
ax.axvspan(18,24.5,color='#e9f5f0')
ax.axvline(24.5,color='#545d63',ls=':',lw=1.2)
ax.grid(axis='y',color='.9')
for arm,c,s in [('Learned','#005269','-'),('Math','#aa3c05','--'),('TS','#843888',':'),('PB','#348353','-.')]:
    z=d[(d.year==11)&(d.method==arm)].miss.values
    assert len(z)==32
    ax.step(xs,[(z<=x).sum() for x in xs],where='post',lw=1.5,label=arm,color=c,ls=s)
ax.set(xlim=(18,34),ylim=(-1,33),xticks=[18,21,24,27,30,33],yticks=[0,8,16,24,32],xlabel='Allowed missed days out of 245',ylabel='Passing assignments')
ax.legend(loc='lower right',frameon=False,fontsize=7,ncol=1,handlelength=2.2,labelspacing=.25)
fig.tight_layout(pad=.3)
fig.savefig(r/'paper/reliability.pdf',metadata={'CreationDate':None})
