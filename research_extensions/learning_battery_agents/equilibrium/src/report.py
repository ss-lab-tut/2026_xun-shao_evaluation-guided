"""Internal summary, specific to the checked experiment."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from pathlib import Path
import pandas as pd
P=Path(__file__).resolve().parents[1]
J='HeiseiKakuGo-W5'
pdfmetrics.registerFont(UnicodeCIDFont(J))
c=canvas.Canvas(str(P.parent.parent/'DER_equilibrium.pdf'),pagesize=(595,842))
c.setTitle('Battery coordination and equilibrium audit')
ink='#122F47';teal='#006D68';muted='#455F71';paper='#EDF5F5';warm='#9D4619'
def box(x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,842-y-h,w,h,fill=1,stroke=0)
def txt(x,y,s,size=10,col=ink,font=J,right=False,limit=510):
    w=pdfmetrics.stringWidth(str(s),font,size)
    if w>limit:size*=limit/w
    c.setFillColor(HexColor(col));c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,842-y,str(s))
def head(n,ttl,tag):
    box(0,0,595,5,teal)
    txt(38,32,'SS-LAB     /     DISTRIBUTED ENERGY RESOURCES                                    '+tag,9,teal,'Helvetica-Bold')
    txt(38,77,ttl,21,ink)
    box(38,796,519,1,'#C5D5DC')
    txt(38,815,'研究室内検証資料    /    2026.12.18     　同一地域・年度を再利用した探索的評価',8.5,muted)
    txt(557,815,f'0{n}   /   03',9,teal,'Helvetica-Bold',True)
def lines(y,ss,s=10.8,dy=18):
    for i,v in enumerate(ss):txt(39,y+i*dy,v,s)
def sec(y,s):txt(38,y,s,14,teal)
def table(y,labels,rows,widths,em=(),height=25):
    assert sum(widths)==519
    for j,row in enumerate([labels]+rows):
        col=ink if j==0 else ('#D5EEEB' if j in em else ('#F0F4F6' if j%2 else '#FAFBFC'))
        box(38,y+j*height,519,height-.9,col)
        x=38
        for k,(v,w) in enumerate(zip(row,widths)):
            txt(x+(w-7 if k else 7),y+j*height+height*.66,v,9.5 if not j else 10.3,'#FFFFFF' if not j else ink,J,k>0,w-12)
            x+=w
d=pd.read_csv(P/'results/fixed_rule.csv')
data=pd.read_csv(P/'results/choose.csv')
f=pd.read_csv(P/'results/fleet_summary.csv')
assert len(d)==12 and len(data)==11 and len(f)==8
head(1,'学習をどこまで残すか','01    /    DECISION')
box(38,104,519,87,paper)
txt(51,133,'集約者の予測と順位補正を残し、家庭には履歴平均を使う。',14.2,teal)
txt(51,157,'2戸の期間方針では、両年度とも平均の逸脱利得がゼロになった。',11.1)
txt(51,176,'全256戸が従い続けるという主張には、まだ根拠が足りない。',11.1)
sec(227,'同じ方針を推薦したとき、運用はどう変わるか')
lines(251,['同じ256戸で、各年度の評価用32割当を比較した。17時からの4枠で、1枠でも不足すれば未達日。',
'245日中、未達が24日以内だった割当数を「通過」とする。計上量には逆潮流も含む。'],10.4)
rows=[]
for y in [11,12]:
    for m,name in [(1,'数理順位'),(2,'順位を学習'),(9,'家庭も学習')]:
        z=d.query('mode==@m and year==@y').iloc[0]
        rows.append([f'{y}–{y+1}   '+name,f'{z.sends:,.0f}',f'{z.credit:,.1f}',f'{z.fail:.2f}',f'{z.pass_rate*32:.0f}/32',f'{z.ce:.3f}'])
table(291,['年度・方式','送信回数','計上 kWh','未達日','通過','2戸のCE差'],rows,[142,78,84,63,67,85],(2,5),26)
lines(493,['3方式とも事前充電の要否を予測する。家庭は過去28日の費用曲線を使い、「家庭も学習」だけが',
'各年度で家庭の費用も回帰で予測する。CE差は、推薦に応じて別の方針を選ぶ最大の期待増益。'],9.8,16)
sec(552,'改善の大きさと代償')
for j,(t,x) in enumerate([('2011–12',5.51249),('2012–13',6.56280)]):
    y=587+j*34
    txt(40,y,t,11)
    box(125,y-11,320,12,'#E2EAEE');box(125,y-11,320*x/7,12,teal)
    txt(528,y,'−%.2f%%'%x,12,teal,'Helvetica-Bold',True)
lines(655,['棒は数理順位に対する送信の変化。計上量はそれぞれ5.29、1.18 kWh 減った。両年度とも',
'平均計上量を99.5%以上維持したが、未達率が厳密に同じ条件での比較ではない。',
'家庭の回帰を追加したときの送信減はさらに0.57%、0.35%。対応差の95%区間は両方とも',
'ゼロを含み、翌年度の逸脱利得は1.098に増えた。家庭回帰を採る理由は弱い。'],10.7,20)
txt(38,764,'出典　fixed_rule.csv、fixed_pairs.csv   /   支払は模擬契約の報酬単位。実送金なし。',9,muted)
c.showPage()
head(2,'家庭に何を勧め、どう確かめたか','02    /    MECHANISM')
lines(117,['推薦は契約開始時に一度伝える。対象の11番と243番は、今後245日の夕方の方針を選ぶ。',
'推薦から外れたときは、その後の依頼順位、報酬、電池残量を最後まで計算し直した。'],10.8)
table(163,['選べる方針','夕方の行動'],[['0   標準','単価と残量の将来価値に応じて量を決める'],['1   優先のみ','通常単価は断り、優先時は標準の判断に従う'],['2   最大','可能な最大量を申し出る'],['3   辞退','夕方の追加放電は常に断る']],[157,362],(2,),25)
lines(316,['初年度は両戸に「優先のみ」を推薦。翌年度は11番に「優先のみ」、243番に「標準」を推薦した。',
'家庭の手取りは受取から追加電気代や摩耗などを引き、期首と期末の残量差も精算した値。'],10.4)
sec(380,'CCE と CE の違い')
lines(408,['CCE は推薦を見る前に別の方針に決めて得をするかを問う。CE は推薦ごとに変更先を選べる。',
'Neely の例題では、最適な CCE でも合図を利用した変更で平均0.161得をする。両者は区別した。',
'今回の2戸への推薦は各年度で一通り。限定した平均ゲームの純粋ナッシュ均衡でもあり、',
'合図を確率的に組み合わせる必要性は確認できなかった。'],10.5,19)
sec(517,'訓練の一部だけで崩れる推薦を避ける')
lines(544,['各年度で32割当を二分し、平均CEと運用条件を守れる推薦のうち、どちらの組でも変更の利益が',
'小さいものを選ぶ。下表の中央列は2年度・4組で最大の条件付き増益。右は別の32割当での値。'],10.2)
rows=[]
for m,name in [(1,'事前予測'),(3,'順位補正'),(2,'事前予測＋順位補正'),(8,'事前予測＋家庭回帰'),(9,'3か所すべて')]:
    t=data.query('mode==@m').sort_values('year')
    rows.append([name,f'{t.observed.max():.3f}',f'{t.ce.iloc[0]:.3f}   /   {t.ce.iloc[1]:.3f}'])
table(584,['学習箇所','訓練内の最悪値','評価CE差  11–12 / 12–13'],rows,[181,135,203],(3,),24)
lines(752,['固定PV閾値・数理順位・履歴費用の組は初年度に運用条件と平均CEを両立できず。表の比較は',
'結果を見てから設計した探索的評価。別地域や未使用年度での再現性は未確認。'],9.6,16)
c.showPage()
head(3,'平均で得をしなくても、断りたい家庭はある','03    /    LIMITS')
sec(120,'243番が通常単価の依頼を断る場合')
lines(148,['2012–13年度、243番には標準の応答を勧めた。32割当で平均すると、優先依頼だけに応じる',
'変更で0.0714損をする。ところが割当ごとに調べると、14件で得をし、最大の増益は6.65。'],10.5)
box(38,193,519,89,paper)
txt(53,222,'自宅の負担が高めか低めかを知っていたら',12,teal)
txt(53,245,'高負担の16件だけで断ると、該当時に平均0.0183、32件全体で0.00914の増益。',10.6)
txt(53,264,'わずかな差だが、厳密なゼロという結論は家庭が知る情報の範囲に依存する。',10.6)
sec(321,'全戸を一戸ずつ調べるとどうなるか')
lines(348,['各年度の評価先頭の1割当で、他の255戸の規則を固定し、一戸だけが方針を変更した。',
'推薦を変えて手取りが増える戸数と、最も得をする一戸の増益を示す。'],10.4)
rows=[]
for m,label in [(1,'事前予測'),(2,'事前予測＋順位補正'),(3,'順位補正'),(9,'3か所すべて')]:
    t=f.query('mode==@m').sort_values('year')
    rows.append([label,*[v for r in t.itertuples() for v in [f'{r.profitable} 戸',f'{r.maximum:.2f}']]])
table(390,['学習箇所','11–12 戸数','最大増益','12–13 戸数','最大増益'],rows,[171,92,82,92,82],(2,),26)
lines(546,['全方式で11番と243番には同じ推薦を固定し、他254戸には標準を適用。順位補正を加えると、',
'変更で得をする戸数は両年度で減るが、翌年度の最大増益は8.97から15.37に増えた。',
'この表から、割当が分かる前の全戸の平均的な均衡は判定できない。'],10.3,18)
sec(634,'論文で主張できること')
lines(660,['現時点で示せるのは、同じ予算上限と推薦の下で、集約者の順位補正が通信を削減したこと。',
'全戸の均衡、双方の強化学習の収束、私的情報の下での厳密な保証は主張しない。',
'次は支払条件をそろえ、通常単価を断ることが後の優先依頼を増やす経路を切り分ける。'],10.5,18)
txt(38,746,'計算　Ausgrid 256戸、FIT 通信記録と合成障害、模擬電池。割当別の独立した実地試験ではない。',9,muted)
txt(38,765,'参照　M. J. Neely, A Lyapunov Optimization Approach to Repeated Stochastic Games, Fig. 3.',9,muted)
c.showPage()
c.save()
