# 研究チュートリアル（Paper 1）

**2026年11月・Paper 1 Journal Strengthening反映版**

共著論文 1 本（Paper 1："Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources"）をもとに、修士論文 2 本のための教材を用意しています。どちらも単独で最初から読めます。

| 教材 | 扱うこと | GitHub で読む | Word | 確認用 PDF |
|---|---|---|---|---|
| 修士A | 分散エネルギー協調メカニズムの厳密評価と実現可能性解析 | [master_A.md](master_A.md) | [master_A.docx](master_A.docx) | [master_A.pdf](master_A.pdf) |
| 修士B | 厳密評価に基づく分散エネルギー協調メカニズムの設計と学習 | [master_B.md](master_B.md) | [master_B.docx](master_B.docx) | [master_B.pdf](master_B.pdf) |

**本文の基準は Markdown です。** Word 版と PDF 版は Markdown から自動で作っています（下の「作り方」）。内容を直すときは Markdown を直し、Word と PDF を作り直してください。

今回の更新で何を変えたか、教材の数値がどこから来ているかは [UPDATE_NOTES_2026-11.md](UPDATE_NOTES_2026-11.md) にまとめてあります。

## どちらから読むか

- 「 $W$ と $p^{\ast}$ をどう正確に計算するか、その計算がなぜ正しいか」に興味があるなら修士A。
- 「どの家庭に売らせると良いか、学習で方式を作るとどうなるか」に興味があるなら修士B。

両方に共通する基礎（モデル、 $W$ と $p^{\ast}$ の意味）は、どちらの教材にも書いてあります。

## 例題と図

- [`examples/`](examples/)：教材の例題（7 本）。`release/` のコードと保存済みのモデルだけを使い、どのディレクトリからでも動きます。
- [`figures/`](figures/)：教材の図と、それを描くスクリプト [`make_tutorial_figures.py`](figures/make_tutorial_figures.py)。

| 例題 | 内容 | 使う章 |
|---|---|---|
| [ex0_two_homes.py](examples/ex0_two_homes.py) | 家庭 2 軒で、売る台数を変える | A 第 1 章 |
| [ex1_all_hold.py](examples/ex1_all_hold.py) | 全員 HOLD の方式の $p^{\ast}$ | A 第 2 章 |
| [ex2_first_evaluation.py](examples/ex2_first_evaluation.py) | 四つの確率から $W$ と $p^{\ast}$ | A 第 11 章、B 第 5 章 |
| [ex3_realizability_n2.py](examples/ex3_realizability_n2.py) | 実現可能性 LP（N = 2 の反例） | A 第 7 章 |
| [ex4_four_arms.py](examples/ex4_four_arms.py) | FIX・IND・UNI・ROT | B 第 4 章 |
| [ex5_deepsets_policy.py](examples/ex5_deepsets_policy.py) | 保存済みの Deep Sets を評価する | B 第 9 章 |
| [ex6_read_test_results.py](examples/ex6_read_test_results.py) | 凍結済みの test の判定を読む | B 第 9 章 |

準備（初回だけ）：

```bash
cd release
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q      # 22 passed
cd ..
release/.venv/bin/python docs/tutorials/examples/ex0_two_homes.py
```

## 数値の出典

教材の数値は、次のどちらかから取っています。

- `main` ブランチにある凍結済みの結果（`results/`、`results/logs/`）と、`release/` のコードで計算した値。例題で再現できます。**例題 7 本は、GitHub から取得したこのリポジトリだけで動きます**（未 push のコードには依存しません）。
- 2026 年 11 月の監査・追加実験（Experiment A・B・C）の結果。コードと結果は [`research/paper1/`](../../research/paper1/) にあります。投稿候補原稿と研究報告書は、ブランチ `journal-strengthening-2026-11` の `journal_revision/` にあり、投稿前のためまだ GitHub には push していません。数値の出典の一覧は `journal_revision/reports/manuscript_number_trace.md` にあります。原稿と報告書を利用する場合は、指導教員にアクセス方法を確認してください。

## 作り方（Word と PDF）

```bash
python docs/tutorials/build_docs.py     # pandoc（3.x）と LibreOffice が必要
```

`build_docs.py` は、Markdown の目次（`<!-- toc -->` から `<!-- /toc -->` まで）だけを Word の自動目次に置き換え、それ以外の本文はそのまま変換します。表紙とページ番号は `reference.docx` の書式で付けています。

## 旧版

2026 年 7 月版（2026 年 11 月の注記つき）の Word 教材（修士A 編・修士B 編・共通編）は、リポジトリの整理（2026 年 11 月）で削除しました。旧版には、今は成り立たない説明（2 本の論文の計画、 $U$ ・ $U_c$ を厳密な上限とする説明、0.6460 → 0.5732 の比較、first-best を上界とする説明など）が含まれるので、**研究の参照には使わないでください**。共通編にあった基礎（モデル、 $W$ と $p^{\ast}$ 、FIX・IND・UNI・ROT、比べ方の注意）は、修士A・B の教材のそれぞれに含めてあります。旧版が必要な場合は、Git の履歴（コミット 81d94b0 の `tutorial/archive/`）から取り出せます。
