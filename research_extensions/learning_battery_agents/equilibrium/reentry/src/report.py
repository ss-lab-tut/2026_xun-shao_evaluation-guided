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
c=canvas.Canvas(str(P.parent.parent.parent/'DER_reentry.pdf'),pagesize=(595,842))
c.setTitle('Battery coordination - re-entry, transfers and communication')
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
a=pd.read_csv(P/'results/main.csv')
b=pd.read_csv(P/'results/payments.csv').groupby('year').mean()
r=pd.read_csv(P/'results/handover.csv')
q=pd.read_csv(P/'results/limits.csv')
head(1,'家庭の辞退と再参加を認める蓄電池制御','01    /    DECISION')
box(38,99,519,92,paper)
txt(51,125,'精算の設計と、依頼先を決める仕組みを分けて選べる。',15,teal)
txt(51,151,'精算を変えると同じ給電に要する支払いが約7％減る。家庭の予測を使って依頼先を',10.8)
txt(51,169,'変えると送信が約6〜7％減る。比較対象が異なるので、二つの削減率は足せない。',10.8)
sec(222,'01    同じ精算を使い、依頼先を変える')
lines(247,['既存のCUCB-Avgを蓄電池に移植し、指令の到達確認まで募集を続ける方式を基準にした。',
'提案は同じ順位に通信断の補正と家庭の3ビット予測を加える。支払欄はともに提案精算。'],10.4)
rows=[]
for y in (11,12):
 for m,n in [(1,'CUCB移植'),(4,'直近値'),(5,'履歴平均'),(2,'家庭回帰')]:
    z=a.query('year==@y & variant==@m').iloc[0]
    rows.append([f'{y}–{y+1}   {n}',f'{z.credit:,.1f}',f'{z.sends:,.0f}',f'{z.miss:.2f}',f'{z.paid:,.1f}',f'{z.max_kwh:.1f}'])
table(287,['年度・方式','計上kWh','送信','未達日','支払','最多戸kWh'],rows,[126,80,82,66,79,86],(4,8),23)
lines(512,['各年度32割当平均。全行32件すべてが未達24日以内。最多戸は夕方の追加放電量が最多の家庭。',
'送信には再送を含み、精算と地域基準値の収集は含まない。追加欄を既存パケットに収める仮定。'],9.6,16)
sec(569,'02    どちらを運用するか')
lines(596,['通信枠が厳しい場合、家庭回帰を組み合わせる。全64対で送信が減り、計上量も各対で基準の',
'99.5％以上を維持した。送信減は初年度1,381回、翌年度1,391回。支払は10.49、15.04単位増。',
'給電差を金銭換算せず、別途の費用を無視すれば、送信1回の削減価値が0.00760、0.01082',
'報酬単位を超えると割に合う。支払だけを抑えるなら、基準順位にも同じ精算を使える。'],10.4)
box(38,681,519,86,'#FBF1E7')
txt(49,705,'家庭のAIだけで6〜7％減ったとは言えない。',12.4,warm)
lines(727,['　直近値に対する回帰の追加削減は0.88％、0.86％。履歴平均に対する翌年度の削減は0.49％で、',
'　割当別の対応差の95％区間はゼロを含む。端末の実装コストが高ければ直近値も候補になる。'],9.9,17)
c.showPage()
head(2,'今日断って、明日また参加できる契約','02    /    INCENTIVES')
sec(118,'拒否した家庭の「明日の順番」を変えない')
lines(146,['今日の放電を断れば、残った電力を自宅で使える。さらに明日の依頼まで増えると、家庭には',
'二重の利益が生じる。そこで端末は実際の残量と、すべて受けた場合の残量を別々に記録する。',
'将来の推薦は後者で決め、実際の電力は前者で精算する。私的な負担の上限は0.23とした。'])
box(38,207,519,113,paper)
txt(50,232,'例　1 kWhを依頼し、うち0.25 kWhだけが高価値の場合',12,teal)
lines(256,['　0.25 kWhを残すと、買電と負担を合わせて最大0.295節約できるとする。残りの0.75 kWhは',
'　基本単価0.86で足り、同じ枠内の例とする。比例払いでは全量を1.18で払う必要がある。',
'　提案は全量の基本料0.86に、0.25×（1.18－0.86）だけを加える。合計0.94で足りる。'],10,18)
sec(353,'全量履行時の支払いを、減らせる量の全パターンから決める')
lines(380,['0.25 kWh刻みで、4枠の減量を最大625通り再生する。残す電気の価値を翌日までの買電・',
'売電差と残量差から計算。基本料だけでは拒否した方が得になる最大額を、全量時の加算にする。',
'部分履行時の加算も同じ計算から求める。1戸日単位の条件を守る最小の全量支払になる。'],10.3)
rows=[]
for y,z in b.iterrows():
 rows.append([f'{y}–{y+1}',f'{z.upper:,.2f}',f'{z.slotpay:,.2f}',f'{z.envelope:,.2f}',f'{100*(1-z.envelope/z.slotpay):.2f}%',f'{z.floor_bound:,.2f}'])
table(441,['年度','一律1.18','枠別最適比例','提案','比例比の減','長期下界'],rows,[63,92,107,85,91,81],(),26)
lines(541,['家庭回帰を使った同一の依頼列。比例単価は戸・日・30分枠別に事後最適化。準備補填を含む。',
'下界は最大負担でも、完全先読みで繰り返し辞退する利益を許さない場合。実支払は下界の',
'1.21％、1.41％上。家庭への移転額の差であり、社会厚生の増加を意味しない。'],9.9,17)
sec(614,'均衡について言えること')
lines(640,['全期間の残量を引き継ぎ、辞退・減量・再参加を自由に繰り返す最適応答を各戸で計算した。',
'延べ16,384戸で改善が10のマイナス7乗を超えた件数はゼロ。一律1.18と最適比例も合格。',
'基準情報を改ざんできず、本人の辞退が自分の将来の機会を変えない条件で、全戸履行は弱い',
'純粋ナッシュ均衡。この戦略組に確率1を置けばCE・CCEでもある。双方の学習がそこに収束',
'すること、相関した推薦が必要なこと、任意の戦略的な機器操作への耐性は示していない。'],10.3,19)
txt(38,767,'証明は PROOF.md。別のPython実装でも4経路・299,092通りを再計算し、総支払差は最大4.64×10のマイナス11乗。',9,muted)
c.showPage()
head(3,'使える範囲と、使わない条件','03    /    OPERATION')
sec(117,'依頼が集中する家庭に、どこまで負担を頼めるか')
lines(143,['上限を加えないと、上位26戸が全追加放電の98.4％、97.5％を担った。以下は出力量を制限し、',
'各方式で募集からやり直した結果。週は連続する7日を一組に区切った。通過は32割当中の件数。'],10.2)
rows=[]
for cap,label in [(1,'1 kWh／日'),(2,'2 kWh／日'),(3,'3 kWh／週')]:
 for y in (11,12):
    t=q.query('year==@y and cap==@cap').set_index('variant')
    z=t.loc[2]
    rows.append([f'{y}–{y+1}   {label}',str(int(t.loc[1].passes)),str(int(t.loc[4].passes)),str(int(z.passes)),f'{z.sends:,.0f}',f'{z.max_kwh:.1f}'])
table(187,['年度・戸別上限','CUCB移植','直近値','家庭回帰','回帰の送信','最多戸kWh'],rows,[135,79,65,72,84,84],(1,2),24)
lines(377,['1日1 kWhで最大戸の負担は約半分まで落ちるが、上位26戸の比率は94〜95％。週3 kWhで',
'初年度の通過は7件から20件に増えた。それでも12件は失敗しており、同じ量の確約は勧めない。'],10.1)
sec(433,'家庭が突発的に断るときだけ、未照会の家庭へ回す')
lines(458,['家庭ごとに1日の夕方全枠を独立に辞退する試験。返信で確認できた不足だけを番号が大きい',
'未照会戸へ渡す。照会は当初分と合わせ1枠128戸まで。戸別上限試験とは別の条件である。'],10.1)
rows=[]
for p in (1,5):
 for y in (11,12):
    t=r.query('year==@y & pct==@p').set_index('handover')
    i,j=t.loc[0],t.loc[1]
    rows.append([f'{y}–{y+1}   {p}%',f'{i.passes:.0f} → {j.passes:.0f}',f'{i.miss:.1f} → {j.miss:.1f}',f'{j.credit-i.credit:+.2f}',f'{j.extraTx:+,.0f}'])
table(497,['年度・辞退率','通過の変化','未達日数の変化','追加kWh','追加送信'],rows,[100,103,129,91,96],(),23)
lines(637,['再依頼時の最適応答と精算は未監査。5％の辞退には別の予備力が必要になる。地域や機器の',
'実測辞退率は不明。利得ゼロでも実際の家庭が必ず従うとは限らない。'],10.1)
box(38,680,519,99,paper)
lines(701,['　Ausgridの同じ256戸と既知の2年度、FIT由来の通信系列に模擬の群障害を重ねた。6 kWh・3 kWの',
'　模擬電池、119日助走、245日評価。17〜19時の30分別純購入減（逆潮流込み）を目標で打ち切る。',
'　1枠でも不足した日は未達。24日以下で通過。割当の変更は新地域の検証に相当しない。',
'　比較元は arXiv:2003.09505, Algorithm 2。DESACの完全比較、実時間通信、実機動作は未検証。'],9.5,18)
c.showPage();c.save()
