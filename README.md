# Paper 1 — Enforcement-Constrained Recommendation for Distributed Energy Resources

Lab-internal, private. 共著のジャーナル論文 1 本（Xun Shao, Ryoichi Inoue, Shinken Takekawa, Go Hasegawa）と、そこから書く修士論文 2 本のためのリポジトリです。

**投稿状況：投稿候補・未投稿。** 原稿は完成していますが、著者情報・資金・共著者全員の承認・リポジトリの URL などが未確定で、まだどの論文誌にも投稿していません（[reports/final_submission_readiness.md](reports/final_submission_readiness.md)）。

## 研究の目的

蓄電池を持つ家庭に、運営者が売電（SELL）と待機（HOLD）を推薦します。運営者は電池の残量を知らず、推薦を強制できず、守らなかった家庭に罰金を科すことしかできません。値段の高い期に売れる台数は $k$ に限られます。

> 罰金の上限（執行の許容値 $\bar p$ ）のもとで、どの推薦方式が社会厚生 $W$ を最も大きくするか。その構造は何か。その方式は保証つきで作れるか。

## Paper 1 の研究成果

明示したモデル（2 群、独立な発電、二値の電池の状態）の中で、合成の環境で確かめた結果です。

1. **厳密評価と実現可能性**： $W$ と必要な罰金 $p^{\ast}$ は四つの確率だけで決まり、「毎期ちょうど $k$ 台」で実現できる確率は線形計画で特徴づけられ、構成できる（既存の理論の適用）。
2. **執行制約つきの最適解の構造**：拘束している群では遵守の価値が許容値で固定され、売る番 1 単位の厚生の価値 $\sigma$ が群によらない。群の違いは割引のずれ $\chi$ の 2 乗の項にだけ現れる（定理 1）。ここから、均衡配分の誤差の事前上界 $\Gamma$ 、最適配分の閉形式（条件つき）、両群が拘束する範囲 $\mathcal B$ が空のときの最適配分が導かれる。
3. **検証つきの構成（Method 3）**：前提の判定、 $\mathcal B$ が空かどうかの事前判定による切替、実現可能性 LP、ちょうど $k$ 台の構成、二つの独立な評価器での検証、全候補を同じ検証にかける退避。
4. **限界**：確認集合 E の 6 仮説のうち H4 は不成立（E17、実現可能性による損失）。実データでは発電が時間相関し、保証は当てはまらない。

## はじめに（学生向け）

1. この README と、教材の第 0 章を読む。
2. 教材を選ぶ（どちらも単独で読めます。Word 版と PDF 版もあります。一覧は [docs/tutorials/README.md](docs/tutorials/README.md)）
   - [修士A：分散エネルギー協調メカニズムの厳密評価・構造解析と実現可能性](docs/tutorials/master_A.md)
   - [修士B：執行制約を考慮した分散エネルギー協調メカニズムの設計](docs/tutorials/master_B.md)
3. 準備と例題（下の「再現」）。
4. 自分の実験の出力は `thesis_inoue/` または `thesis_takekawa/` に書く。共有の結果は上書きしない。

## どこに何があるか

| 場所 | 内容 |
|---|---|
| [`research_extensions/paper1_strengthening/journal_candidate/`](research_extensions/paper1_strengthening/journal_candidate/) | **現在の投稿候補原稿**（`main.pdf` 10 ページ、完全な証明 `supplement.pdf`、文献、数値・図の生成）。研究室が編集する原稿はこれ 1 つ |
| [`docs/tutorials/`](docs/tutorials/) | **修士A・B の教材**（Markdown が本文の基準。Word・PDF・例題 8 本・図） |
| [`research_extensions/paper1_strengthening/`](research_extensions/paper1_strengthening/) | 構造の理論・Method 1〜3・確認集合 C・D・E・実データの研究コード、結果、事前に固定した計画、報告（[README](research_extensions/paper1_strengthening/README.md)） |
| [`research/paper1/`](research/paper1/) | 独立な評価器、実現可能性 LP、上界、Experiment A・B・C のコードと結果、その時期の監査記録（[README](research/paper1/README.md)） |
| [`release/`](release/) | 事前登録研究の引用用のコード（評価器、Deep Sets、保存済みモデル、テスト 22 本）。独自の Git 履歴を持ち、中身を書き換えない |
| [`manuscript/`](manuscript/) | 2026 年 7 月までの事前登録研究の **凍結原稿**（6 ページ）。研究の証拠で、編集しない |
| [`results/`](results/)、[`code_as_run/`](code_as_run/)、[`protocol/`](protocol/) | 凍結原稿の結果と生のログ、実行時のコード（動かすためのものではない）、事前登録と変更記録 |
| [`provenance/`](provenance/) | 凍結の記録と 54 ファイルのハッシュ表、引用の監査 |
| [`reports/`](reports/) | 投稿前の最終報告と、リポジトリの整理の報告 |
| [`vendor/`](vendor/) | 研究の開始時に受け取ったコード資産（原本） |
| `thesis_inoue/`、`thesis_takekawa/` | 各学生の修士論文の原稿、実験、結果 |

## 再現

```bash
git clone https://github.com/ss-lab-tut/2026_xun-shao_evaluation-guided.git
cd 2026_xun-shao_evaluation-guided/release
python -m venv .venv
.venv/bin/pip install -r ../research/paper1/requirements.txt   # release/ の依存 + sympy（mpmath を含む）
.venv/bin/python -m pytest -q                                 # 22 passed
cd ..
PY=release/.venv/bin/python
$PY -m pytest -q research/paper1/tests                          # 12 passed
$PY -m pytest -q research_extensions/paper1_strengthening/tests # 8 passed
$PY docs/tutorials/examples/ex7_method3.py                      # 例題（全 8 本は教材の README）
shasum -a 256 -c provenance/PAPER1_SUBMISSION_SHA256.txt        # 凍結した 54 ファイルの照合
```

- 投稿候補原稿の数値・表・図は、保存済みの結果だけから `journal_candidate/tools/` で生成します（[原稿の README](research_extensions/paper1_strengthening/journal_candidate/README.md)）。
- 事前登録研究の再現は `release/docs/reproduction.md`、Experiment A・B・C は `research/paper1/README.md` を見てください。

## 研究記録と凍結結果

- `provenance/PAPER1_SUBMISSION_SHA256.txt`：凍結原稿、その図、数値の根拠、生のログ、実行時のコード、事前登録の 54 ファイルのハッシュ。
- 事前登録と、開封の前後の記録：`protocol/`、`release/docs/preregistration/`、`research_extensions/paper1_strengthening/experiments/*_protocol.md` と `results/c_*`・`p3_d_*`・`p36_*`。
- 失敗した仮説と反例も記録として残しています（test の 0/8、確認集合 E の H4、`theory/counterexamples.md`）。

## してはいけないこと

- 凍結ハッシュ表にあるファイル（`manuscript/`、`results/`、`code_as_run/analysis/`、`protocol/`）を編集・移動する。
- `release/` の中を整理し直す（引用用の成果物で、独自の履歴を持つ）。
- 開封済みの test、評価済みの確認集合 C・D・E を新しい実験の確認に使う。失敗した確認の後に、新しい確認集合を作り直して成功を探す。
- 保存済みの結果を上書きする。新しい計算は新しいファイル名に書く。
