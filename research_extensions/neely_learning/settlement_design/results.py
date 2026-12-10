import pandas as pd
import matplotlib.pyplot as plt
x=pd.read_csv('grid.csv')
x=x[x.rule=='opt'].pivot(index=['n','cost','delta'],columns='q',values='recovery')
a=(100*x).groupby(level=0).mean()
ax=a.T.plot(marker='o',figsize=(6.6,2.9))
ax.set(xlabel='Household cue accuracy q',ylabel='Mean welfare recovery (%)',ylim=(99.89,100.01))
ax.legend(title='Homes',ncol=5,fontsize=7);ax.grid(alpha=.25)
plt.tight_layout();plt.savefig('cue.png',dpi=220)
d=pd.read_csv('drift.csv')
d.groupby(['scenario','cost','discount','mode'])[['recovery','gap','met']].mean().to_csv('drift_summary.csv')
a.to_csv('curve.csv')
