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
c=canvas.Canvas(str(P.parent.parent.parent/'DER_contract.pdf'),pagesize=(595,842))
c.setTitle('Battery coordination - voluntary exit and re-entry')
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
d=pd.read_csv(P/'results/carry_stats.csv')
a=pd.read_csv(P/'results/strategic.csv')
head(1,'給電と家庭の参加を両立させる契約','01    /    RESULTS')
box(38,99,519,94,paper)
txt(51,126,'途中で契約をやめる利益を、このモデルで全戸ゼロにできる。',15,teal)
txt(51,153,'ただし、今日だけ断って明日また参加できる場合には、利益が残る。',11.2)
txt(51,173,'両者を別のゲームとして検証した。価格・手取り・支払いはすべて模擬契約の報酬単位。',10.1)
sec(227,'同じ予算配分・繰越上限での比較')
lines(251,['256戸、各年度245日、通信や個別負担を変えた32割当の平均。1日4枠のどれかが不足すれば',
'未達日とする。通過欄は未達日が24日以内だった割当数。送信には再送と応答も含む。'],10.4)
rows=[]
for y in [11,12]:
    for k,p,n in [(9,0.,'旧二段階'),(9,1.1,'単価1.10'),(8,1.18,'1.18 数理順位'),(9,1.18,'1.18 学習順位')]:
        z=d.query('year==@y and rank==@k and price==@p and roll==2.36').iloc[0]
        rows.append([f'{y}–{y+1}  '+n,f'{z.credit:,.1f}',f'{z.sends:,.0f}',f'{z.miss:.2f}',f'{z.passes:.0f}/32',f'{z.paid:,.1f}'])
table(285,['年度・契約','計上 kWh','送信回数','未達日','通過','支払'],rows,[145,82,84,65,65,78],(4,8),24)
lines(526,['旧二段階は0.86と1.21、事前充電補填0.65。単価固定は補填0.50。数理順位以外は学習順位。',
'計上量は逆潮流を含み、枠ごとの目標で打ち切った純購入減。年間の総節電量とは異なる。'],9.7,17)
sec(588,'何に対して、何が改善したか')
lines(616,['旧二段階との比較では、単価1.18・学習順位は送信が9.1%、9.9%減った。計上量は年8.66、',
'6.17 kWh 増えた。ただし実支払は12.9%、19.1%増えた。予算枠が同じでも費用は増える。',
'同じ単価1.18で、順位に学習を加えた分だけを見ると、送信は5.48%、7.11%減った。',
'未達日は0.84日、0.91日増えた。通過数は数理順位も両年度とも32件。'],10.7,21)
txt(38,749,'単価1.10は安価で成績も近いが、途中離脱に対する保証がなく、実際に離脱利益が出た。',10.5,warm)
txt(38,773,'結果表　carry_stats.csv、carry_delta.csv   /   統計の単位は固定した年度内の割当。',9,muted)
c.showPage()
head(2,'なぜ充電補填は0.50、放電単価は1.18か','02    /    CONTRACT')
sec(119,'1　事前充電した電気の価値を差し引く')
lines(147,['16時半、空の電池を持つ家庭に1 kWhの購入を頼む。購入費は0.65、電池に残るのは0.90 kWh。',
'自家消費できず、後で太陽光の余剰を貯める余地が減っても、その分だけ売電できる。',
'このモデルでは、電池に残る0.90 kWhの価値は少なくとも0.15。従って補填は0.50で足りる。'],10.5,19)
box(38,209,519,44,paper)
txt(51,237,'充電補填の十分条件      0.65 − 0.90 × (0.15 / 0.90) = 0.50',13.2,teal)
sec(292,'2　自家消費で得られたはずの最大額まで補う')
lines(319,['夕方に追加放電すると、後で自宅のために使える電気が減る。最大の損は買電単価1.00から',
'通常の放電摩耗0.05を引いた0.95。指令放電の摩耗0.05と個別負担の上限0.18を足す。'],10.5)
box(38,358,519,44,paper)
txt(51,386,'放電単価の十分条件      0.95 + 0.05 + 0.18 = 1.18',13.2,teal)
sec(440,'3　残った予算を翌日へ繰り越す')
lines(466,['毎日の新規予算は、当日の目標量に1.65を掛けた額。未使用分は上限まで保管し、前借りはしない。',
'単価1.18、補填0.50、学習順位を固定し、繰越だけを変えた。'],10.4)
rs=[]
for cap in [0,1.18,2.36,4.72]:
    t=d.query('rank==9 and price==1.18 and roll==@cap').sort_values('year')
    rs.append([f'{cap:.2f}',*[f'{v:.0f}/32' for v in t.passes],*[f'{v:.2f}' for v in t.extraDays]])
table(510,['繰越上限','11–12 通過','12–13 通過','11–12 超過日','12–13 超過日'],rs,[97,99,99,112,112],(3,),24)
lines(657,['超過日は、その日の新規予算を超えて過去の残額を使った日。2.36は放電2 kWh分の例であり、',
'最小額ではない。1.18でも両年度32件が通過した。厳格な日次上限なら繰越ゼロの行を見る。'],10.5,18)
txt(38,721,'十分条件は、売電・買電単価、摩耗、個別負担上限、残量の期末評価に依存する。',10.2,warm)
txt(38,742,'実料金や負担分布を調査した値ではない。日次上限と累積上限の結果を混ぜないこと。',10.2,warm)
txt(38,770,'詳細　PROOF.md   /   離脱後は通常の自家消費運転に戻り、追加充電と指令放電をともに終了する。',9,muted)
c.showPage()
head(3,'全戸の均衡と言える範囲','03    /    EQUILIBRIUM')
sec(118,'退会したら、残期間は復帰しない場合')
lines(146,['各介入の直前でやめる場合と、その介入だけ受けてからやめる場合を比較する。前ページの条件で',
'後者は損にならない。この差を順に足すと、今やめても最後まで続けるより得にならない。',
'他戸の行動や通信結果が変わっても、離脱後の自宅の需要・発電・料金は変わらないと仮定した。'],10.4,19)
box(38,210,519,83,paper)
txt(51,237,'退出時点だけを戦略とするゲームでは、全戸継続が純粋ナッシュ均衡。',12.1,teal)
txt(51,260,'その方針に確率1を置けば、CEとCCEも成立する。繰越2.36の計203,308介入時点を調べ、',10.3)
txt(51,278,'途中でやめる利益はゼロ。家庭の学習によって均衡へ収束したという意味はない。',10.3)
sec(333,'一時的に断って、後からまた参加できる場合')
lines(360,['依頼を受ける時間や量を選び直すと、将来の残量や依頼の順番が変わる。各年度の評価先頭の',
'1割当で、他の255戸の規則を固定し、1戸ずつ方針を変更した。以下は手取りが増える戸数。'],10.4)
rs=[]
for mode,pr,r,cash,label in [(0,0,.65,0,'旧二段階'),(1,1.10,.5,0,'1.10'),(1,1.18,.5,0,'1.18'),(3,1.18,.5,0,'1.18 ＋ 余力報告'),(1,1.18,.5,2.36,'1.18 ＋ 繰越2.36'),(3,1.18,.5,2.36,'1.18 ＋ 繰越＋報告')]:
    x=a.query('scheme==@mode and price==@pr and rebate==@r and roll==@cash').sort_values(['menu','year'])
    assert len(x)==4
    rs.append([label,*[f'{v} 戸' for v in x.profitable]])
table(407,['方式','4方針 11–12','4方針 12–13','10方針 11–12','10方針 12–13'],rs,[135,92,92,100,100],(6,),22)
lines(583,['4方針は標準、通常価格のみ辞退、最大量、夕方は全辞退。単価1.18では最初の3つの行動は同じ。',
'10方針では夕方の前半・後半だけ、量の制限、残量1 kWh未満なら辞退、隔日、1日1回を追加。',
'余力報告は端末が物理的に出せる量を3ビットで報告し、そのうち申し出た割合で順位を補正する。'],10.1,18)
txt(38,644,'繰越ありで余力報告を加えると、最大増益は初年度8.45から12.01へ増え、翌年度6.70から4.16へ減った。',9.2,warm)
sec(668,'論文での位置づけ')
lines(694,['通信量を重視するなら、単価1.18と繰越に順位学習を組み合わせる。給電の確実性を重視すれば、',
'同じ契約で数理順位も有力。一時辞退を許す場合、今回の推薦に反例が残った。'],10.4,19)
txt(38,757,'Ausgrid 需要・発電、FIT 通信記録、合成した群障害・電池・費用を用いた再生。実機試験ではない。',9.3,muted)
txt(38,776,'参照　strategic.csv、exits_carry.csv、stopping.csv。逸脱利得が 0.0000001 を超えた戸数を集計。',9.3,muted)
c.showPage();c.save()
