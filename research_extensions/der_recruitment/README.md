# 有償待機の予約期間とACK喪失

**第3稿・再査読用**　[英文原稿](paper/lease.tex) ｜ [再査読依頼と再現手順](docs/REVIEW_v3.md) ｜ [全条件の集計](v3/summary.csv) ｜ [対応差](v3/paired.csv)

各家庭が待機に応じた場合、実際の拘束時間分を払う。辞退は送信しない。募集順の先頭には通信が途切れても継続する通常予約、残りには受領確認が届いた場合にだけ延長する5秒の仮予約を提示する。通常予約の範囲を支払上限と料金から計算する方式を Prefix+ と呼ぶ。仮予約の導入は第2稿からの契約変更である。

- **前稿の訂正**　Silent の送信数に実行しなかった照会・返信が含まれていた。実装と evidence/pilot.csv を修正した。旧条件での無返信・確保なしは47,040日中、認可額超過754日、日予算超過0日。
- **新条件の結果**　状態ACKも数えた別割当で、Prefix+ は無返信・確保なしより平均年19～70送信多く、認可額超過はゼロ。給電は約1.5 kWh少ない。厳しい年度の通過数は18/32から12/32に減った。固定32戸との差は明確ではない。
- **用途**　認可時に全ての支払いを保証する必要がある場合の設計案。構内での専用通信枠を想定した時間計算を含む。通信実機、家庭の応答行動、市場の運用要件は未検証。AIの優位性や供給保証を主張しない。

組版は make lease、検算は第3稿の記録を展開して make audit-lease。以前の各稿には対応する当時のコミットとデータを使用する。

---

## 以下は第2稿時点の記録

# 家庭用蓄電池の有償待機で、いつ辞退の返信が必要か

**第2稿・研究室内再査読用（2026年12月17日）**　[英文原稿](paper/feedback.tex) ｜ [再査読の依頼と検算手順](docs/REVIEW_v2.md) ｜ [実験計画と追試の区別](evidence/PLAN.md) ｜ [対比較](evidence/paired.csv)

受諾した家庭は必ず返事をする。辞退した家庭は原則として黙ってよい。集約者は無応答の家庭に待機料が発生する可能性を考え、支払義務が最少と最多の場合の発動リストを計算する。順序を含めて一致すれば追加照会は不要。不一致なら該当する無応答家庭へ個別に照会し、返信を受け取れた辞退分だけ保留を解く。

| 245日当たりの平均（Pooled） | 全戸即答 Full | 必要時照会 Late | 第2・3段階の即答を学習 Timed |
|---|---:|---:|---:|
| 2011–12 制御送信回数 | 31,542 | 25,796 | 26,100 |
| 追加照会が必要な日数 | 0 | 11.59 | 5.91 |
| 2012–13 制御送信回数 | 27,557 | 23,573 | 23,794 |
| 追加照会が必要な日数 | 0 | 10.53 | 5.47 |

同じ肯定応答による推定更新、同じ潜在的な返信成否、期限内の照会成功を仮定した比較。各年度32割当の給電、未達日、支払、家庭拘束は3方式で一致。未達日数が24以下の割当は15件と30件。通信削減だけでは供給水準を改善できない。追加照会を別の通信区間へ移すと発動先が変わる日がある。

- 記録済みCSVからの組版は `make feedback`。IEEEtran と pdfLaTeX が必要。
- 検算用ZIPをこのディレクトリに展開して `make check-feedback`。計1,120件の計算記録から整合性を確認し、タイミング選択器を再学習する。公開波形の再取得は不要。
- 全シミュレーションを最初から行うには、別の作業コピーで `make data` の後に `make replay-feedback`。実行はLinux、Pythonの依存は requirements.txt を参照。各操作が再生成するファイルと照合範囲は再査読手順に示した。

---

## 以下は初稿の記録

初稿の実験と原稿は参照用に残している。初稿の `make paper` と `make audit` は第2稿のコマンドと出力が異なる。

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
