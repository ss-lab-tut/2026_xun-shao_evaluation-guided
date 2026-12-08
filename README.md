# Paper 1 — Enforcement-Constrained Recommendation for Distributed Energy Resources

Lab-internal, private. 共著のジャーナル論文 1 本（Xun Shao, Ryoichi Inoue, Shinken Takekawa, Go Hasegawa）と、そこから書く修士論文 2 本のためのリポジトリです。

**投稿状況：投稿候補・未投稿・未公開。** 第一候補の投稿先は IEEE Trans. Control of Network Systems（TCNS）です。著者情報・ORCID・資金・略歴・AI 使用の開示・共著者全員の承認が未確定で、まだどの論文誌にも投稿していません。Extended Version も公開していません（判定は [TCNS 投稿前監査](research_extensions/paper1_strengthening/reports/paper1_tcns_submission_audit.md)）。

## 正式版（最初に見るもの）

| 何を | どこに | 補足 |
|---|---|---|
| **Paper 1（TCNS 投稿候補）** | [`journal_candidate/tcns/main.pdf`](research_extensions/paper1_strengthening/journal_candidate/tcns/main.pdf)（[README](research_extensions/paper1_strengthening/journal_candidate/tcns/README.md)） | 12 ページ（本文と参考文献 10 ページ、証明の付録 2 ページ以内、著者の略歴の枠を含む） |
| **Extended Version** | [`journal_candidate/extended/extended.pdf`](research_extensions/paper1_strengthening/journal_candidate/extended/extended.pdf)（[README](research_extensions/paper1_strengthening/journal_candidate/extended/README.md)） | 18 ページ。本文は TCNS 版と共有し、全結果の完全な証明を付録に収める。未公開 |
| **理論**（Theorem 1・2、Proposition 9 など） | 査読用の完全な証明は Extended Version。研究記録としての証明・反例・適用範囲は [`theory/`](research_extensions/paper1_strengthening/theory/)（Proposition 9 は [`phase39_marginal_enforcement_value.md`](research_extensions/paper1_strengthening/theory/phase39_marginal_enforcement_value.md)） | |
| **Method 3 第 3 版** | [`src/design_v3.py`](research_extensions/paper1_strengthening/src/design_v3.py)、テスト [`tests/`](research_extensions/paper1_strengthening/tests/)、実行 [`experiments/p37_method3_v3.py`](research_extensions/paper1_strengthening/experiments/p37_method3_v3.py) | |
| **研究の実験と結果** | [`research_extensions/paper1_strengthening/`](research_extensions/paper1_strengthening/README.md)（Phase 1〜4、確認集合 C・D・E、実データ）と [`research/paper1/`](research/paper1/README.md)（独立な評価器、実現可能性 LP、Experiment A・B・C） | 結果はそれぞれの `results/`。各段階の報告は [`reports/`](research_extensions/paper1_strengthening/reports/) |
| **修士A・B の教材** | [修士A](docs/tutorials/master_A.md)・[修士B](docs/tutorials/master_B.md)（Word・PDF・例題 8 本は [教材の README](docs/tutorials/README.md)） | Markdown が本文の基準 |
| 投稿前の判定 | [`paper1_tcns_submission_audit.md`](research_extensions/paper1_strengthening/reports/paper1_tcns_submission_audit.md) | 投稿の前に残る作業。最新の評価はこれ |

**論文の本文は [`tcns/body.tex`](research_extensions/paper1_strengthening/journal_candidate/tcns/body.tex) の 1 つだけです。** TCNS 版と Extended Version はどちらもこれを読み込むので、節・定理・数式・図表の番号と数値が一致します。原稿を直すときは `body.tex`（付録の証明は `tcns/appendix_tcns.tex` と `extended/proofs.tex`）を編集します。以前の基準版（`main.tex`・`supplement.tex`）は、タグ `paper1-pre-cleanup-2026-11` に残っています。

## 研究の目的

蓄電池を持つ家庭に、運営者が売電（SELL）と待機（HOLD）を推薦します。運営者は電池の残量を知らず、推薦を強制できず、守らなかった家庭に罰金を科すことしかできません。値段の高い期に売れる台数は $k$ に限られます。

> 罰金の上限（執行の許容値 $\bar p$ ）のもとで、どの推薦方式が社会厚生 $W$ を最も大きくするか。その構造は何か。その方式は保証つきで作れるか。

## Paper 1 の研究成果

明示したモデル（2 群、独立な発電、二値の電池の状態）の中で、合成の環境で確かめた結果です。

1. **厳密評価と実現可能性**： $W$ と必要な罰金 $p^{\ast}$ は四つの確率だけで決まり、「毎期ちょうど $k$ 台」で実現できる確率は線形計画で特徴づけられ、構成できる（既存の理論の適用）。
2. **執行制約つきの最適解の構造**：拘束している群では遵守の価値が許容値で固定され、売る番 1 単位の厚生の価値 $\sigma$ が群によらない。群の違いは割引のずれ $\chi$ の 2 乗の項にだけ現れる（Theorem 1）。ここから、均衡配分の誤差の事前上界 $\Gamma$ 、最適配分の閉形式（条件つき）、両群が拘束する範囲 $\mathcal B$ が空のときの最適配分が導かれる。
3. **罰則の上限の限界的な価値**（Proposition 9）：両群が拘束している間、 $\bar p$ を 1 単位緩める価値は、高価格期の期待売却台数に一次の割引の項を加えたもので、配分によらない。事前に計算できる閾値で急に下がり、ある水準より上では 0 になる。
4. **検証つきの構成（Method 3）**：前提の判定、 $\mathcal B$ が空かどうかの事前判定による切替、実現可能性 LP、ちょうど $k$ 台の構成、二つの独立な評価器での検証、全候補を同じ検証にかける退避。
5. **限界**：確認集合 E の 6 仮説のうち H4 は不成立（E17、実現可能性による損失）。実データでは発電が時間相関し、保証は当てはまらない。

## はじめに（学生向け）

1. この README と、教材の第 0 章を読む。
2. 教材を選ぶ（どちらも単独で読めます。一覧は [docs/tutorials/README.md](docs/tutorials/README.md)）
   - [修士A：分散エネルギー協調メカニズムの厳密評価・構造解析と実現可能性](docs/tutorials/master_A.md)
   - [修士B：執行制約を考慮した分散エネルギー協調メカニズムの設計](docs/tutorials/master_B.md)
3. 準備と例題（下の「再現」）。
4. 自分の実験の出力は `thesis_inoue/` または `thesis_takekawa/` に書く。共有の結果は上書きしない。

## 発展課題：通信結果を見て変わる推薦と長期遵守

上の手順で修士A・Bの教材を読んだ後、同じリポジトリで進める課題です。最初の問いは「罰金の上限のもとで、どの推薦を守ってもらえるか」。発展課題の問いは「運営者が明日の推薦を変えることを知っていても、今日、家庭が従う理由を設計できるか」です。

| 担当 | 教材から持ち越す考え方 | 発展課題で加わる仕事 |
|---|---|---|
| [修士A](docs/tutorials/master_A.md) | 推薦に従う価値と逸脱する価値の厳密な比較、必要な罰金 `p*` の意味 | 翌日の残量と推薦先が変わる場合の継続価値を評価し、状態別の補償を設計する。[契約の導出](research_extensions/dynamic_contract/README.md) |
| [修士B](docs/tutorials/master_B.md) | 遵守可能な推薦を設計し、既存のMethod 3のように目的と制約を検証する | 通信の到達確認（ACK）から予測を更新し、将来の給電余力を含む地域厚生で推薦先を決める。[公開更新則と実験](research_extensions/dynamic_contract/PUBLIC_UPDATE.md) |

発展課題では地区の残量が公開され、罰金から報酬に契約を変更する。旧モデルの定理の適用条件と、新モデルで改めて検証した命題を区別する。今回の実装はMethod 3の後継バージョンではなく、同じ問いを別の情報・契約条件で検証する共同研究である。

**共同演習**：同じ家庭が依頼を「受け取って断る」場合と「受け取れない」場合を書き分ける。どちらも電池は残る。前者ではACKが返り、翌日の推薦・単価が変わり得る。Bは二つの情報更新を、Aは二つの継続価値を説明する。[再現と独立検算](research_extensions/dynamic_contract/PUBLIC_UPDATE.md#再現と独立検算)

## どこに何があるか

| 場所 | 内容 |
|---|---|
| [`research_extensions/paper1_strengthening/`](research_extensions/paper1_strengthening/) | 原稿一式（`journal_candidate/`）、構造の理論、Method 1〜3、確認集合 C・D・E、実データの研究コード・結果・事前に固定した計画・報告 |
| [`research/paper1/`](research/paper1/) | 独立な評価器、実現可能性 LP、上界、Experiment A・B・C のコードと結果。旧研究の結果のうち現在のコードが読む 4 ファイルの写しは [`inputs/`](research/paper1/inputs/README.md) |
| [`release/`](release/) | 基盤のコード：評価器、モデルの定数、Deep Sets、学習済みモデル、テスト 22 本（[README](release/README.md)）。旧研究から引き継ぎ、現在のコードがすべてこれを使う。書き換えない |
| [`docs/tutorials/`](docs/tutorials/) | 修士A・B の教材（Markdown・Word・PDF・例題 8 本・図） |
| [`reports/`](reports/) | 2026-11-07 の投稿前報告とリポジトリの整理の報告（その時点の記録。最新の判定は上の TCNS 投稿前監査） |
| `thesis_inoue/`、`thesis_takekawa/` | 各学生の修士論文の原稿、実験、結果 |
| [`vendor/`](vendor/) | 研究の開始時に受け取ったコード資産（原本） |

## 再現

```bash
git clone https://github.com/ss-lab-tut/2026_xun-shao_evaluation-guided.git
cd 2026_xun-shao_evaluation-guided/release
python -m venv .venv
.venv/bin/pip install -r ../research/paper1/requirements.txt   # release/ の依存 + sympy（mpmath を含む）
.venv/bin/python -m pytest -q                                 # 22 passed（基盤のコード）
cd ..
PY=release/.venv/bin/python
$PY -m pytest -q research/paper1/tests                          # 12 passed
$PY -m pytest -q research_extensions/paper1_strengthening/tests # 11 passed（Method 3 第 3 版、Proposition 9）
$PY docs/tutorials/examples/ex7_method3.py                      # 例題（全 8 本は教材の README）
```

- 原稿の数値・表・図は、保存済みの結果だけから `journal_candidate/tools/` で生成します（`make_numbers.py`、`make_figures.py`）。TCNS 版と Extended Version の組み立ては、それぞれの README にあります。
- Experiment A・B・C は [`research/paper1/README.md`](research/paper1/README.md) を見てください。
- 事前に固定した計画と開封の記録は `research_extensions/paper1_strengthening/experiments/*_protocol.md` と `results/c_*`・`p3_d_*`・`p36_*` にあります。失敗した仮説と反例も残しています（確認集合 E の H4、`theory/counterexamples.md`）。

## してはいけないこと

- `release/` の中身を書き換える（現在の数値がこの評価器と定数に依存している）。
- 評価済みの確認集合 C・D・E を新しい実験の確認に使う。失敗した確認の後に、新しい確認集合を作り直して成功を探す。
- 保存済みの結果を上書きする。新しい計算は新しいファイル名に書く。
- Extended Version を公開する、論文を投稿する、リポジトリを Public にする（いずれも共著者全員の承認の後）。

## Historical Research Archive

2026 年 7〜8 月の事前登録研究（旧題目 *Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources*、6 ページの原稿）は、現在の研究ではありません。その一次記録は、2026-11-09 に main から外し、Git の annotated tag に保存しました。

- **タグ**：`paper1-pre-cleanup-2026-11`（コミット `73c547d`。外す直前の main）
- **保存した内容**：旧原稿（`manuscript/`、7 ファイル）、結果と生のログ・モデル（`results/`）、実行時のコード（`code_as_run/`）、事前登録と変更記録（`protocol/`、`release/docs/preregistration/`）、凍結の記録と 54 ファイルの SHA-256 ハッシュ表（`provenance/`）、旧研究の実験スクリプトと再現手順（`release/experiments/`、`release/docs/reproduction.md`）。あわせて、TCNS 版と Extended Version の元になった Paper 1 の基準版（`journal_candidate/main.tex`・`supplement.tex`）も、このタグから取り出せる。

取り出し方：

```bash
git fetch origin tag paper1-pre-cleanup-2026-11
git worktree add ../paper1-archive paper1-pre-cleanup-2026-11   # 別のフォルダに、タグ時点の全体を取り出す
cd ../paper1-archive
git show paper1-pre-cleanup-2026-11:manuscript/main.tex | head # 1 ファイルだけ見る場合（取り出さずに）
```

凍結ハッシュ表の照合（取り出したフォルダで）：

```bash
shasum -a 256 -c provenance/PAPER1_SUBMISSION_SHA256.txt       # 54 個すべて OK
```

旧研究の再現手順は、取り出したフォルダの `release/docs/reproduction.md` にあります。片付けるときは `git worktree remove ../paper1-archive` を使ってください。
