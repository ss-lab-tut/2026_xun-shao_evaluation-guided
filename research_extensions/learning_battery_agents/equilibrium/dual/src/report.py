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
c=canvas.Canvas(str(P.parent.parent.parent/'DER_dual_learning.pdf'),pagesize=(595,842))
c.setTitle('Battery coordination - learning and strategic response')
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
a=pd.read_csv(P/'results/policies.csv').set_index(['year','mode'])
b=pd.read_csv(P/'results/leaders.csv').set_index(['year','mode','factor'])
h=pd.read_csv(P/'results/households.csv').set_index(['year','mode','agent'])
head(1,'家庭と集約者の双方が学ぶと何が変わるか','01    /    OPERATION')
box(38,97,519,91,paper)
txt(49,122,'集約者は依頼先を更新し、家庭は次に応じられる時刻を予測する。',14,teal)
lines(149,['　従うと得になる条件は契約で守る。学習に任せるのは、その中で通信や負担を減らす判断。',
'　家庭の費用を順位に反映するかどうかで、送信を優先する運用と支払いを優先する運用を選べる。'],10.2,18)
sec(223,'同じ割当で比較した運用結果')
lines(248,['各年度32割当の平均。表の全方式で未達率10％以内を全件達成。最多戸は最も多く追加放電した',
'1戸の期間合計。支払は模擬契約の報酬単位。給電は枠目標までの純購入減で逆潮流を含む。'],10.3)
rows=[]
for y in (11,12):
 for m,n in [(1001,'順位固定・直近値'),(1005,'順位固定・家庭予測'),(1011,'順位更新・直近値'),(1012,'前回の双方学習'),(1015,'複数枠予測'),(1017,'複数枠＋費用'),(1025,'複数枠＋Q学習')]:
    z=a.loc[y,m]
    rows.append([f'{y}–{y+1}  '+n,f'{z.sends:,.0f}',f'{z.credit:,.1f}',f'{z.miss:.2f}',f'{z.paid:,.1f}',f'{z.peak:.1f}'])
table(282,['年度・方式','送信','給電kWh','未達日','支払','最多戸kWh'],rows,[161,69,76,63,72,78],(5,6,12,13),21.5)
sec(638,'使い分け')
lines(663,['送信を優先する場合、同じ3ビットで「今夕は再照会不要」を伝える。前回比で439回、333回の',
'削減。費用を加味すると、送信はそれぞれ242回、313回増えるが、支払は26.24、24.69減り、',
'最多戸の放電は18.38、20.94 kWh減った。上位26戸には依然として全追加放電の約97〜98％が集中。',
'順位固定は助走後に更新を止める方式。全条件で同じ学習済みの16時半準備判定を使っている。'],10.3,19)
txt(38,764,'集約者の追加Q学習は、毎日3通りの報告の使い方から選択。今回の設定では送信が両年度で増えた。',9.5,muted)
c.showPage()
head(2,'集約者の提示額と、家庭が従う条件','02    /    GAME')
sec(116,'契約を先に公表し、家庭の最適応答まで計算した')
lines(142,['集約者が依頼先の決め方と報酬の加算率を約束する。家庭は各時刻に0.25 kWh刻みで減らせる。',
'一時辞退後に再び参加できる。将来をすべて知る家庭を想定して、残量を245日間引き継ぎ、',
'準備の辞退も含めて本人の手取りを最大化した。実際の家庭が将来を見通せるという仮定は強い。'],10.5)
sec(219,'基本料を保ち、加算分だけを減らした場合')
rows=[]
for y in (11,12):
 for v in [.9,.95,.99,1.]:
    z=b.loc[y,1015,v]
    rows.append([f'{y}–{y+1}   {v:.0%}',f'{z.profitable_mean:.2f}',f'{z.credit_mean:,.1f}',f'{z.miss_mean:.2f}',f'{z.passes_sum:.0f}/32',f'{z.no_dev_sum:.0f}/32'])
table(238,['年度・加算率','逸脱有利な戸','給電kWh','未達日','信頼性通過','全戸利得ゼロ'],rows,[96,94,82,62,86,99],(4,8),23)
lines(468,['複数枠予測での結果。全戸利得ゼロは最大の改善が0.0000001以下。加算99％では、改善が0.01以下',
'の割当も22件、21件ある。小さな利得にも反応する厳しい試験であり、実際の辞退予測には使えない。'],9.7,16)
sec(521,'集約者が選んだ契約')
lines(547,['15通りの運用設定と7通りの加算率を組み合わせ、計105候補を比較。両年度の先の16割当で毎回',
'信頼性を守ると、全戸履行を条件に入れなくても加算100％の候補だけが残った。送信1回を0.01',
'報酬単位とした場合は費用併用、0.1なら通信優先を選択。後の16割当でも各年度で全件通過した。',
'重みは感度分析用。候補と応答の同点処理を固定した範囲での先手・後手ゲームの解である。'],10.2,18)
box(38,635,519,129,paper)
txt(50,660,'同額なら断る家庭に対しては、厳密な差を付けられる。',12.2,teal)
lines(685,['　追加放電1 kWhと準備購入1件にそれぞれ0.01上乗せ。認可上限も1.19と0.51に変更し、',
'　同じ配賦と繰越のまま再計算。全64件で信頼性を維持し、支払は平均1.13％、1.12％増。',
'　実行可能な指令を減らせば、その分だけ全履行より手取りが厳密に小さくなる。基準の報告を',
'　偽装できず、本人の辞退が翌日の推薦を変えない場合の結果。証明と反例は PROOF.md に収録。'],9.9,17)
c.showPage()
head(3,'AIの寄与と、均衡保証の境界','03    /    EVIDENCE')
sec(117,'家庭は「受ける方が得」と学んだか')
lines(143,['その日の最初の指令を受けたときに、夕方の依頼に応じるかを家庭が判断する。集約者は複数枠',
'予測を用いて順位を更新。練習なしで推定値が同点の場合はコインで選ぶ。表は平均未達日数。'],10.3)
rows=[]
for r,n in [('cash','基本料と予測費用だけで選ぶ'),('cold','受けた日だけ更新'),('paired','断った日も比較して更新'),('pretrain','過去28日で事前練習して更新'),('always','常に履行する固定方式')]:
 x,z=h.loc[11,1015,r],h.loc[12,1015,r]
 rows.append([n,f'{x.miss:.2f}',f'{z.miss:.2f}',f'{x.passN+z.passN:.0f}/64'])
table(186,['家庭の参加判断','11–12年度','12–13年度','通過合計'],rows,[216,100,100,103],(4,),24)
lines(356,['事前練習は全件で履行に達した。ただし契約が各練習例の利益の符号を保証するため、1例でも足りる。',
'初めから履行する方式と同成績。家庭AIの有用性は別の予測課題で評価する必要がある。'],10.1)
sec(418,'双方の更新が干渉するか')
lines(445,['集約者の更新だけ、家庭の複数枠予測だけを入れたときの送信削減を足すと、双方を同時に入れた',
'実績より231回、706回大きい。同じ無駄な照会を減らす効果が一部重なる。報告を1枠にそろえた',
'場合は逆向きで、同時学習が一般に不安定だという証拠はない。家庭の実行・辞退は集約者の更新に',
'戻さない設計で、自由な相互学習の収束は対象外。'],10.2,18)
sec(535,'家庭の費用予測を簡単なルールに置き換えられるか')
lines(561,['費用併用案で、同じ発動に対する24時間の機会費用予測誤差は、回帰で履歴平均より約6.8％、',
'5.2％縮小した。順位の費用項だけ履歴平均に替えると、送信と支払の対応差の95％区間は両年度で',
'ゼロを含む。予測が正確になっても、運用の改善が同じ大きさで得られるわけではない。'],10.2,18)
box(38,635,519,140,'#F1F5F7')
txt(49,659,'論文で主張できる範囲',12.2,teal)
lines(683,['　全戸履行は家庭の戦略を対象とする純粋ナッシュ均衡。その一点に集中する分布はCE・CCEを満たす。',
'　相関そのものの価値、独立した双方RLの収束、運営者自身も含むCEは示していない。',
'　Ausgridの256戸、FIT由来の通信と合成の群障害、模擬電池。割当のみを変更し年度と地域は既知。',
'　送信は制御用の試行数。独立な基準計測と精算の通信は含まず、実時間の通信試験は未実施。'],9.8,18)
c.showPage();c.save()
