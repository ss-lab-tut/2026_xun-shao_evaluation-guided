from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch
root=Path(__file__).resolve().parents[1]
w=pd.read_csv(root/'evidence/timing.csv')
c=pd.read_csv(root/'evidence/capacity.csv')
blue='#104567';red='#a83a15';green='#00695f'
plt.rcParams.update({'pdf.fonttype':42,'font.size':8,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(7.08,2.53),sharey=False)
for ax,y in zip(axes,[11,12]):
    d=w[(w.year==y)&(w.arm=='Learned')].groupby('schedule').mean(numeric_only=True)
    ax.set_title(str(2000+y)+'–'+str(y+1),weight='bold',loc='left')
    ax.grid(alpha=.25)
    for k,label,m,color,dx,dy in [
        ('deferred','Late','s',blue,3,-7),('both','Prompt 2+3','s',blue,3,-7),
        ('wave2','Prompt 2','s',blue,4,4),('wave3','Prompt 3','s',blue,-35,6),
        ('threshold','Batch cut','^',red,5,4),('two_splits','Two cuts','^',red,-5 if y==11 else 4,-12 if y==11 else 5),
        ('learned','Timed','o',green,-23,-12)]:
        p=d.loc[k]
        xy=p['rounds'],p.tx/1000
        ax.plot(*xy,marker=m,ms=5,color=color)
        ax.annotate(label,xy,xytext=(dx,dy),textcoords='offset points',color=color,size=7.5)
    ax.set(xlim=(-.7,13.3),ylim=((25,31) if y==11 else (22.9,27)),xlabel='Days with a follow-up round per 245 days',xticks=[0,3,6,9,12])
    ax.set_ylabel('Control sends (thousands)')
fig.tight_layout(pad=.35,w_pad=1.1)
fig.savefig(root/'paper/trade.pdf',metadata={'CreationDate':None})
fig,ax=plt.subplots(figsize=(3.46,1.97))
ax.set(xlim=(0,10),ylim=(0,6));ax.axis('off')
def node(x,y,a,b,label,color):
    ax.add_patch(FancyBboxPatch((x,y),a,b,boxstyle='round,pad=0.06,rounding_size=0.14',fc='white',ec=color,lw=1.0))
    ax.text(x+a/2,y+b/2,label,ha='center',va='center',fontsize=7.5,color=color)
def line(x,y,X,Y):
    ax.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='->',lw=.9,color=blue,shrinkB=0))
node(.2,4.63,9.6,1.14,'Invite at 0, 30, 60 s. Always send acceptance.\nTag later waves for prompt or deferred refusal.',blue)
node(.2,2.45,9.6,1.22,'Compute command sets at both liability extremes.\nDo the same homes receive commands?',blue)
line(5,4.57,5,3.76)
node(.2,.15,4.24,1.30,'Yes · Skip polling\nReserve upper amount',green)
node(5.03,.15,4.77,1.30,'No · Poll unresolved homes\nRecompute affordable set',red)
line(2.3,2.39,2.3,1.55);line(7.5,2.39,7.5,1.55)
fig.tight_layout(pad=.01)
fig.savefig(root/'paper/scheme.pdf',metadata={'CreationDate':None})
