import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import font_manager
from pathlib import Path
def markdown(df, index=True):
    if index:df=df.reset_index()
    return '\n'.join('| '+' | '.join(map(str,row))+' |' for row in [list(df.columns),['---']*len(df.columns),*df.itertuples(index=False,name=None)])
z=pd.read_csv('results.csv')
assert len(z)==316 and not z.iloc[:,:6].duplicated().any()
a=z[(z.halfwidth.isin([0,.2])) & ~z.average_objective].copy()
a['rule']=np.where(a.method=='old','dispatch',np.where(a.halfwidth==0,'nominal','robust'))
t=a.pivot(index=['n','cost','deduction'],columns='rule',values='rec50')[['dispatch','nominal','robust']]
assert len(t.dropna())==100 and (t.nominal>=t.robust-1e-5).all()
t.to_csv('comparison.csv')
avg=t.groupby(level=0).mean()
curve=z.query("cost==4 and deduction==1 and method=='contract' and not average_objective").pivot(index='halfwidth',columns='n',values='rec50')
curve.to_csv('curve.csv')
fig,ax=plt.subplots(figsize=(7,4))
for n,m in zip(curve,'os^D'):ax.plot(curve.index,curve[n],marker=m,label=f'{n} homes')
ax.set(xlabel='Half-width h of the prior interval [0.5 - h, 0.5 + h]',ylabel='Welfare recovery at the reference environment (%)',xticks=curve.index)
ax.grid(alpha=.25);ax.legend();fig.tight_layout();fig.savefig('width.png',dpi=200);fig.savefig('width.pdf')
report='''# DERの契約時申告と頑健な精算設計
3方式すべてに同じ給電モデルを適用。遵守は同時失敗の混合率ρの全域 [0,1] で課し、回復率はπ=0.5、ρ=0.41の同一環境で測定した。回復率は期待社会厚生を、同じ環境で誘因と支払制約を外した物理上限で割った値。市場からの入金は家庭への移転なので厚生に二重計上しない。

## 主表
左から発動時申告・他戸の構成ごとの保証、契約時申告・π固定、契約時申告・πを0.3〜0.7の全域で保証。発動時申告でも設計目的にはπ=0.5を用いる。3列の比較には申告時点と誘因保証の強さの両方が含まれる。

'''+markdown(avg.round(3))+'''

高費用4・全額減額での回復率

'''+markdown(t.xs((4.,1.),level=('cost','deduction')).round(3))+'''

## 保証範囲の幅
高費用4・全額減額。中心値を固定して幅を広げた際の回復率（%）。各点は別々に設計した契約。

'''+markdown(curve.round(3))+'''

## 範囲平均を目的とする契約
πを区間上で一様と置き、各構成の二項確率を積分して期待厚生を最適化。ρ=0.41で評価。pooled_recoveryは平均厚生／平均物理上限。3点だけの平均ではない。すべて同じ誘因保証を課す。

'''+markdown(pd.read_csv('average.csv').round(3),index=False)+'''

## 証明と限界
他戸の高費用戸数は条件付き独立の二項分布。二つの不足状態は等確率。選定された家庭は自分の申告、選定、不足状態を知り、他戸構成や追加の支払抽選情報は知らない。正直申告の後の状態別拒否、および虚偽申告後に両方・片方・どちらも引き受けない方策と比較。ρの端点で成り立つ線形制約は中間でも成り立つ。πについては幅0.05の小区間に分け、逸脱利得多項式のBernstein係数すべてを検査する。係数条件は十分条件。17点の制約だけを残す緩和で下表の上界を得た（rec50列、他のπでの数値は上界ではない）。回復率は遵守均衡での値。均衡への学習収束、任意の費用相関、実家庭の行動を保証しない。

'''+markdown(pd.read_csv('upper_bounds.csv')[['n','cost','deduction','rec50']].round(5),index=False)+'''

## 再現
Python、numpy、scipy、pandas、threadpoolctl、matplotlibを使用。空のディレクトリで study.py、boundrun.py、average.py、make.py の順に実行。results.csv は既存行から再開する。比較表は各規模で高費用2〜4の5水準と未達減額0〜100%の5水準を等重みで集計。周辺成功率はいずれも0.9。先行研究との対応は literature.md。
'''
Path('REPORT.md').write_text(report)
print(avg,curve)
