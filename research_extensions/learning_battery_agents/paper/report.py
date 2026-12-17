"""Generate the three-page internal research note from assignment summaries."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from pathlib import Path
import pandas as pd
P=Path(__file__).resolve().parents[1]
d=pd.read_csv(P/'outputs/summary.csv')
a=d.query('phase=="holdout"')
J='HeiseiKakuGo-W5'
pdfmetrics.registerFont(UnicodeCIDFont(J))
c=canvas.Canvas(str(P.parent/'DER_agents.pdf'),pagesize=(595,842))
c.setTitle('Communication-Aware Coordination of Learning Battery Agents for Reliable Demand Response')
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
    txt(38,815,'研究室内検証資料    /    2026.12.17     　同一地域・年度を再利用した探索的評価',8.5,muted)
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
def arm(y,i,m,f=2300,k=0):
    r=a.query('year==@y and local==@i and rank==@m and tariff==@k and storage==@f')
    assert len(r)==1
    return r.iloc[0]
head(1,'夕方の給電を保ちながら、送信を減らせるか','01    /    DECISION')
txt(38,104,'Communication-Aware Coordination of Learning Battery Agents',13,ink,'Helvetica-Bold')
txt(38,122,'for Reliable Demand Response',13,ink,'Helvetica-Bold')
box(38,144,519,86,paper)
for j,(lab,val) in enumerate([('送信回数の削減','6.15 / 6.16%'),('夕方の給電実績の維持率','99.78 / 99.95%'),('未達率10%以内の割当','28 / 32     32 / 32')]):
    x=50+j*171
    txt(x,170,lab,10,teal);txt(x,202,val,16,ink,'Helvetica-Bold',limit=153)
txt(39,248,'左から各欄とも2011–12年度、2012–13年度。双方学習と、同じ予告を受ける数理順位との比較。',9,muted)
sec(280,'同じ日、同じ世帯、同じ通信障害で比較')
rows=[]
for y in [11,12]:
    for i,m,label in [(0,8,'数理順位'),(0,9,'集約者の順位を学習'),(1,9,'家庭と順位を学習'),(1,10,'家庭学習＋平方根則')]:
        v=arm(y,i,m);rows.append([str(y)+'–'+str(y+1)+'   '+label,f'{v.fail:.2f}',f'{int(v.pass10)}/32',f'{v.credit:,.1f}',f'{v.sends:,.0f}',f'{v.pay:,.1f}',f'{int(v.importpass)}/32'])
table(296,['年度と方式','未達日','通過','実績 kWh','送信','支払','輸入限定'],rows,[151,52,50,76,66,66,58],(3,7),24)
lines(532,['全方式で16時半の事前充電日を同じ予測器が決める。数理順位は直近の残量と応答履歴を使う。',
'家庭学習なしの場合も、家庭は過去28日分の費用を参照し、損をすると見込めば断る。',
'1日4枠のうち1枠でも不足すれば未達。245日中24日以内で通過。実績には未達日の部分給電も含む。',
'「輸入限定」は逆潮流を認めず、同じ制御結果を地域の受電削減だけで再集計した場合の通過数。'],9.8,16)
sec(625,'論文で主張できること')
lines(650,['標準の数理順位に比べて、双方学習は送信と支払いを減らした。実績量の平均はわずかに減った。',
'両方式とも未達率10%以下、実績量99.5%以上維持、送信減、支払増なしを同時に満たしたのは、',
'同一割当ごとに数えると19/32と32/32。全条件で同じ信頼性を保証する結果ではない。'])
box(38,715,519,58,'#FFF1E6')
txt(49,739,'最大の制約は計測点にある。逆潮流を評価しないと、双方学習の通過は0/32と4/32。',10.6,warm)
txt(49,757,'送信削減の主張は、地域からの純注入もサービスとして認める場合に限定する。',10.6,warm)
c.showPage()
head(2,'どの判断に学習が効いたか','02    /    ATTRIBUTION')
sec(115,'16時半に不足リスクを予測し、空の電池にだけ充電を依頼する')
lines(142,['2010–11年度の245日分から、事前充電をしないと未達になる頻度を決定木の集合で推定した。',
'当日16時半までの地域の発電・負荷と契約量を使い、訓練時の約15%の日に依頼する閾値を固定。',
'対象は輪番で最大12戸。空で太陽光余剰のない電池が1 kWh購入し、0.9 kWh分を蓄える。',
'実購入分を日予算から補填し、確認が戻らない依頼にも予算を残す。これは時刻間の電力移動である。'])
sec(238,'標準の数理順位に対する双方学習の差')
a2=pd.read_csv(P/'outputs/paired.csv')
rows=[]
for field,label in [('sends','送信回数'),('pay','支払単位'),('credit','夕方の実績 kWh'),('fail','未達日数')]:
    row=[label]
    for y in [11,12]:
        v=a2.query('comparison=="new_joint_fee0" and metric==@field and year==@y').iloc[0]
        row.append(f'{v.delta:+,.2f}   [{v.low:+,.2f}, {v.high:+,.2f}]')
    rows.append(row)
table(254,['指標','2011–12   差と95%区間','2012–13   差と95%区間'],rows,[116,201,202],(1,),25)
lines(401,['同じ32割当の差に対する記述的な t 区間。気象や地域を変えたときの不確実性は含まない。',
'実績差は各枠の目標で打ち切った値。4枠すべて成功した日だけの契約量の差は＋2.47、−1.77 kWh。'],9.8,17)
sec(461,'家庭の費用予測と集約者の宛先選択を分離')
lines(487,['家庭は24時間後までの電気代を見積もる。履歴平均を回帰モデルに替えると、将来の電力価値の',
'予測誤差は約6%減った。だが、集約者の順位を学習済みに固定すると送信差は−79回と＋22回。',
'両年度とも差の95%区間はゼロを含む。家庭学習の追加効果は確認できていない。'])
lines(560,['集約者は、通常・優先の各単価で何kWhの申出が戻るか、残量と過去の応答から推定する。',
'受け取った辞退を含む返信で順位の補正量を更新する。家庭を履歴平均にそろえて順位だけを',
'学習に替えても、送信は5.90%と6.24%減った。ここが今回の手法の中心である。'])
sec(642,'単価の調整だけで代替できるか')
lines(668,['優先単価を選びにくくする係数を0.50、0.70、0.80で比較した。同じ係数の数理順位に対し、',
'双方学習の送信削減は両年度の全6条件で2.77～7.11%。ただし条件をまたぐと、数理順位にも',
'さらに安い設定がある。厳しい年度は係数0.70の数理順位が31/32通過し、双方学習の標準設定',
'28/32を上回った。送信削減と信頼性のどちらを重く見るかで選択が変わる。'])
txt(39,767,'支払は正規化した報酬単位。家庭への移転が減るため、支払いの削減を社会厚生の増加とは解釈しない。',9,muted)
c.showPage()
head(3,'実運用に向けて残る条件','03    /    BOUNDARIES')
sec(111,'事前充電で増えた分をどう数えたか')
lines(138,['DRなしの同じ家庭を並行して動かし、各枠で地域全体の電力購入量を比較する。前の枠で電池を',
'使ったために後から増える買電を差し引き、逆に事前充電分の自家消費で減った買電も算入する。'])
box(38,183,519,48,paper)
txt(53,213,'枠の実績 ＝ DRなしの純購入量 − DRありの純購入量   （下限0、上限は枠の目標）',11,teal)
rows=[]
for y in [11,12]:
    v=arm(y,1,9)
    rows.append([f'20{y}–{y+1}']+[f'{v[k]:,.1f}' for k in ['pregrid','gross','net','credit','net_window']])
table(251,['年度','事前購入','指令放電','純削減','実績','純削減−事前購入'],rows,[75,80,83,82,77,122],(),26)
lines(350,['単位はkWh。純削減は夕方4枠の符号付き集計。右端は16時半の事前購入を差し引いた参考量で、',
'24時間の節電量ではない。事前購入は通常の夕方運用と別の時間帯に行うため、新たなピークを',
'生まないか確認が必要。通常運転でも料金差で充電する家庭を含む比較は残っている。'],10,17)
sec(423,'再現できる範囲')
lines(449,['Ausgridの異なる256戸の発電・需要と、FIT IoT-LABの通信成否系列を使用した。6 kWh・3 kWの',
'電池、家庭の費用、16戸単位で起こる共通通信断、契約と料金はシミュレーションである。',
'11–12、12–13年度とも7月2日から364日を使用し、最初の119日を準備に充てた。新しい割当は',
'通信系列と家庭等の対応を変えたもので、未閲覧地域や別の気象年による追試ではない。'])
lines(538,['全6,640試行の出力から、受電差、日予算、未達、送信、各戸の収支、仮想キューを検算した。',
'合計650万7,200枠は方式間で同じ日を繰り返す。独立標本としての数は32割当を基準にした。',
'最終コードで抽出10試行を再生成し、枠別・家庭別のCSVが保存版とバイト単位で一致した。'])
sec(618,'投稿判断と次の検証')
lines(644,['投稿は保留する。30分平均の現在値と、DRがなかった場合の地域受電量を正確に知る仮定が強い。',
'推定した基準負荷と通信の待ち時間を入れ、送信を減らしても期限内に届くかを測る必要がある。',
'外部手法との同一条件比較、新方式の実時間通信試験、戦略的な家庭の均衡は未検証。以前の',
'2端末試験は別の予約契約であり、この結果を実機で確認した証拠には使わない。'])
txt(39,755,'検算の入口    outputs/holdout.csv、outputs/paired.csv、outputs/retention.csv、docs/records.md',9,muted)
c.save()
