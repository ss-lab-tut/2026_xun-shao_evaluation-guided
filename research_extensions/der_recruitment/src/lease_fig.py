from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig,ax=plt.subplots(figsize=(3.48,2.04))
ax.axis('off')
ax.set(xlim=(0,10),ylim=(0,6.1))
a,b,c='#123557','#007061','#913f23'
def box(y,color,label):
    ax.add_patch(FancyBboxPatch((.12,y),9.76,1.18,boxstyle='round,pad=.04,rounding_size=.12',edgecolor=color,facecolor='white',lw=.85))
    ax.text(.37,y+.59,label,va='center',fontsize=7.6,color=color)
box(4.77,a,'No YES at controller   /   No renewal\nHome paid 5 s. Controller reserves 5 s.')
box(2.66,c,'YES received   /   All confirmations lost\nHome paid 5 s. Controller reserves 90 s.')
box(.55,b,'YES received   /   Confirmation received\nHome paid 90 s. Controller reserves 90 s.')
for k in [2.31,4.42]:
    ax.hlines(k,.18,9.83,colors='#a9b7bf',linestyles='dotted',linewidth=.75)
fig.subplots_adjust(0,0,1,1)
fig.savefig(Path(__file__).resolve().parents[1]/'paper/lease_states.pdf',metadata={'CreationDate':None})
