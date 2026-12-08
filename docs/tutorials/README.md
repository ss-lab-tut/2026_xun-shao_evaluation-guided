# 研究チュートリアル（Paper 1）

**2026年11月7日版・Paper 1 投稿候補原稿（未投稿）反映**

共著のジャーナル論文 1 本（Paper 1）をもとに、修士論文 2 本のための教材を用意しています。どちらも単独で最初から読めます。Paper 1 の最新の原稿は [`research_extensions/paper1_strengthening/journal_candidate/`](../../research_extensions/paper1_strengthening/journal_candidate/) にある投稿候補原稿で、まだ投稿していません。

| 教材 | 扱うこと | GitHub で読む | Word | 確認用 PDF |
|---|---|---|---|---|
| 修士A | 厳密評価・構造解析・実現可能性（評価器、縮約、実現可能性 LP、定理 1、証明と数値検証の方法） | [master_A.md](master_A.md) | [master_A.docx](master_A.docx) | [master_A.pdf](master_A.pdf) |
| 修士B | 執行制約を考慮した推薦機構の設計（群間の余裕、拘束範囲 B、均衡配分と最適配分、Method 3、構成と検証、評価） | [master_B.md](master_B.md) | [master_B.docx](master_B.docx) | [master_B.pdf](master_B.pdf) |

**本文の基準は Markdown です。** Word 版と PDF 版は Markdown から自動で作っています（下の「作り方」）。内容を直すときは Markdown を直し、Word と PDF を作り直してください。Word や PDF を直接編集しないでください。

更新の記録と、教材の数値の出典は [UPDATE_NOTES_2026-11.md](UPDATE_NOTES_2026-11.md) にあります。

## どちらから読むか

- 「 $W$ と $p^{\ast}$ をどう正確に計算するか、最適な方式の構造がなぜそうなるか、その主張がどこまで証明されているか」に興味があるなら修士A。
- 「罰金の上限のもとで、どの家庭に売らせると良いか、その方式をどう作り、どう確かめるか」に興味があるなら修士B。

両方に共通する基礎（モデル、 $W$ と $p^{\ast}$ の意味）は、どちらの教材にも書いてあります。

## 基礎編の次に読む発展演習

[今日の給電を断ると、明日はどうなるか](dynamic_recommendation.md) は、基礎編の後にA・Bが同じ運用例を学ぶ演習です。通信の到達と家庭の受諾を区別し、Aは長期逸脱利益、Bは到達率の更新による厚生差を、同じ結果表で検算します。

## 例題と図

- [`examples/`](examples/)：教材の例題（8 本）。どのディレクトリからでも動きます。
- [`figures/`](figures/)：教材の図。`battery_states.png` と `tradeoff_lines.png` は [`make_tutorial_figures.py`](figures/make_tutorial_figures.py) で描きます。`locus_two_regimes.png` は投稿候補原稿の Fig. 2 と同じ図で、`research_extensions/paper1_strengthening/experiments/p35_figure.py` が描いた `reports/figures/p35_locus.png` の写しです。

| 例題 | 内容 | 使う章 |
|---|---|---|
| [ex0_two_homes.py](examples/ex0_two_homes.py) | 家庭 2 軒で、売る台数を変える | A 第 1 章 |
| [ex1_all_hold.py](examples/ex1_all_hold.py) | 全員 HOLD の方式の $p^{\ast}$ | A 第 2 章 |
| [ex2_first_evaluation.py](examples/ex2_first_evaluation.py) | 四つの確率から $W$ と $p^{\ast}$ | A 第 15 章、B 第 5 章 |
| [ex3_realizability_n2.py](examples/ex3_realizability_n2.py) | 実現可能性 LP（N = 2 の反例） | A 第 7 章 |
| [ex4_four_arms.py](examples/ex4_four_arms.py) | FIX・IND・UNI・ROT | B 第 4 章 |
| [ex5_deepsets_policy.py](examples/ex5_deepsets_policy.py) | 保存済みの Deep Sets を評価する | B 第 13 章 |
| [ex6_read_test_results.py](examples/ex6_read_test_results.py) | 凍結済みの test の判定を読む | B 第 13 章 |
| [ex7_method3.py](examples/ex7_method3.py) | 均衡配分と最適配分、Method 3 の切替と検証 | A 第 10 章、B 第 9〜11 章 |

準備（初回だけ）：

```bash
cd release
python -m venv .venv
.venv/bin/pip install -r ../research/paper1/requirements.txt   # release/ の依存 + sympy（mpmath を含む）
.venv/bin/python -m pytest -q                                 # 22 passed
cd ..
release/.venv/bin/python docs/tutorials/examples/ex0_two_homes.py
```

例題 0〜6 は `release/` のコードと保存済みのモデル・結果だけを使います。例題 7 は、さらに `research/paper1/src/` と `research_extensions/paper1_strengthening/src/` を使います。

## 作り方（Word と PDF）

```bash
python docs/tutorials/build_docs.py     # pandoc（3.x）、LibreOffice、python-docx が必要
python docs/tutorials/check_links.py    # 教材と README のリンクの検査
```

`build_docs.py` は、Markdown の目次（`<!-- toc -->` から `<!-- /toc -->` まで）だけを Word の自動目次に置き換え、それ以外の本文はそのまま変換します。表紙とページ番号は `reference.docx` の書式で付けています。
