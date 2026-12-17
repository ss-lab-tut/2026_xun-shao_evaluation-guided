# 有償待機を伴う家庭用蓄電池の段階募集

**英文草稿**　[Budgeted Recruitment of Home Batteries over Lossy Links with Paid Standby](paper/main.tex)
**内部レビュー用**　2026年12月17日。従来の Paper 1、学生用教材、各修論とは独立に再計算できる拡張研究。投稿用の著者・謝辞は未確定。

毎日10 kWhを届けるため、家庭に待機を依頼し、肯定応答を受信した家庭から最大10戸を発動する。受諾の返事を失っても待機料は発生する。この支払義務を先に確保した上で、誰に声をかけ、次に何戸追加するかを比べる。

## レビューで先に見るもの

1. [外部手法の照合表](docs/comparators.md)で原著、実装した部分、変更した部分、未比較の手法を確認する。
2. [比較条件](docs/protocol.md)と[原稿](paper/main.tex)の Table III を読む。主比較の後に双方の探索量をそろえた。こちらを順位手法の評価に重く見る。
3. [全512件](results/assignments.csv)と[追加192件](results/equal.csv)から表を生成する。1行は256戸を245日運用した1割当。同じ年度・乱数種どうしが対応する。日数や家庭数を独立標本数にしない。

### 探索量を両方式288回にそろえた結果

各セルは提案順位と文脈付きThompson samplingの移植版（TS）との比較。差は提案−TS、245日・地域当たり。両方式に別々の学習補正を付けた。未達が24日以内なら基準達成。

| 年度 | 達成数（提案 / TS） | 給電差 kWh | 未発動待機差 戸時 | 送信差 回 | 支払差 |
|---|---:|---:|---:|---:|---:|
| 2011–12 | 15件 / 14件（各32件） | −0.91 | −1.53 | −300 | −98.75 |
| 2012–13 | 32件 / 32件 | −3.81 | −1.18 | −343 | −83.92 |

[対応差と95%区間](results/equal_diffs.csv)・[割当別の勝敗集計](results/equal_pairs.csv)。初年度は両方式とも達成したのが11件。初年度の給電差と送信差の区間はゼロを含む。支払額はモデル内の移転であり、社会厚生の改善を表さない。未達率をそろえた優越性、最新手法全体への勝利、共同学習の均衡は主張できない。

### 証拠の所在

| 確認すること | 実装 | 数値 |
|---|---|---|
| 家庭側の受諾・ローカル学習、未着時の債務と上限 | [engine.py](src/engine.py) の credit、possible、liability、short | [日別・戸別記録の検算](src/audit_runs.py) |
| 集約側の順位、募集数、確率計算 | [replay.py](src/replay.py)・[sizing.py](src/sizing.py)・[baselines.py](src/baselines.py) | [主表](results/summary.csv)・[対応差](results/paired.csv) |
| 原著に近い別問題でのCUCB-Avg検算 | [ri.py](src/ri.py)・[native.py](src/native.py) | [1,000反復](results/native_summary.csv) |
| 同じ探索回数での再学習 | [equal.py](src/equal.py)・[stress.py](src/stress.py) | [摂動ごとの報酬と係数](results/equal_train.csv) |
| 旧ブロックの再現、給電不能日の物理下界 | [history.py](src/history.py)・[collect.py](src/collect.py) | [過去96件](results/previous.csv)・[Table IV](paper/stages.tex) |

主表の Learned は過去に学習した補正係数を固定して使用。初年度の過去3組の達成数は16、13、16、今回19で計64/128件。追加比較の15件は別の学習条件であり合算しない。元データの年度は調査済みで、同じ257戸から256戸を選ぶ。別地域・未知年度での実証は含まない。以前の30分自動解放試験と、この原稿の150秒・900秒の動作は別試験。

## 再現

このディレクトリを起点にする。Linux、Python 3.12、GNU Make を使用。PDFには IEEEtran 1.8b、amsmath、amssymb、booktabs、graphicx、url を使える pdfLaTeX 環境が必要。シミュレーションはさらに g++（C++17）と fork を使う。Python の -O は使わない。

~~~sh
cd research_extensions/der_recruitment
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make check
make tables
make paper
~~~

- オフラインで同梱CSVから表・図を再生成する。PDFは paper/main.pdf。本文の数値と引用は手で記載したので、表更新時には本文も照合する。
- 付属の DER_recruitment_traces.zip をこのディレクトリで展開すれば、元の電力データやコンパイラなしで下記を実行できる。[記録の列仕様](docs/traces.md)を参照。原データは収録していない。

~~~sh
sha256sum -c SHA256SUMS
make audit
~~~

### 入力から再実行する場合

~~~sh
make data
make smoke
make native
make train
make replay
make history
make equal
make audit
~~~

- GitHub の公開ファイルを取得する。直接取得にはネットワークと各データの利用条件の確認が必要。版と Git blob ハッシュは [download.py](src/download.py)・[sources.py](src/sources.py) に固定した。再計算は手元の準備済み入力で実施し、外部から空の環境への再ダウンロードは未検証。変換差を検出するため[28配列のハッシュ](results/input_arrays.txt)を照合する。元入力がある場合は data の代わりに make verify を使える。
- 既存の measured.npz、y10.npz、y11.npz、y12.npz は DER_INPUTS 環境変数で指定できる。native は別途 inputs/rhode.xlsx が必要。並列数の例は make replay WORKERS=6。native は4並列固定。
- make train は旧条件の係数を検証、make replay は主比較、make history は過去96件、make equal は追加比較を実行する。シミュレーションは runs/ に書き、保存済みCSVとは cmp で照合する。丸めや線形代数ライブラリに依存する差も検出される。配布記録を残す場合は別作業ツリーを使う。
- engine.py は過去実験との対照のため旧分岐を一部残した。本文の入口は replay.py と equal.py。engine.py 内の旧方式の設定値を本文の動作と混同しない。
