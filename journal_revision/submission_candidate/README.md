# Paper 1 投稿候補原稿（T-EMPR 向け）

"Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources"

- **著者**：Xun Shao、Ryoichi Inoue、Shinken Takekawa、Go Hasegawa の 4 名による**共著の論文**である。以前の README や凍結記録にある「single author」は誤記で、ここで訂正する。凍結記録そのものは書き換えていない。
- **作成**：2026-11-05。ブランチは `journal-strengthening-2026-11`。
- **凍結済みの原稿** `manuscript/main.tex`（clone の main、dffd2ab）は変更していない。この版は新しいファイルである。

## ファイル

| ファイル | 内容 |
|---|---|
| `main.tex`、`main.pdf` | 原稿（IEEEtran journal、8 ページ） |
| `references.bib` | 参考文献。冒頭のコメントに、確認が残る項目を列挙した |
| `numbers.tex`、`numbers.json` | 本文の数値のマクロ。**生成物で、手で編集しない** |
| `tab_frontier.tex` | Table III。**生成物** |
| `figures/fig_*.pdf` | 図 1–3。**生成物** |
| `figures/make_figures.py` | 図を作るコード（結果ファイルだけを読む） |
| `tools/build_numbers.py` | 結果ファイルから `numbers.tex`・`numbers.json`・`tab_frontier.tex` を作る |
| `tools/audit_bnb_incumbents.py` | 分枝限定法の暫定解 192 点の再評価（`results/sc_bnb_incumbent_audit.json` を作る） |
| `tools/write_trace.py` | `reports/manuscript_number_trace.md` を作る |
| `appendix/README.md` | 証明と数値検証の対応表 |

## 再現の手順

```
cd journal_revision/submission_candidate
PY=~/Projects/2026_xun-shao_networked-grids/.venv/bin/python   # scipy, sympy, matplotlib, torch
$PY tools/audit_bnb_incumbents.py     # 約 8 秒。results/ に新しいファイルを一つ書く
$PY tools/build_numbers.py
$PY figures/make_figures.py
$PY tools/write_trace.py
latexmk -pdf main.tex
```

## 入力（読むだけ）

- `journal_revision/results/`：
  - P0：`p0_1.json`、`p0_1b_border_balance.json`、`p0_2_boundary.json`、`p0_2b_p0_5.json`、`p0_4_first_best.json`
  - Experiment B：`exp_b_merged.json`、`exp_b_constructions_verified.json`、`sc_bnb_incumbent_audit.json`
  - Experiment C：`exp_c.json`
  - Experiment A：`exp_a.json`
- `~/Projects/2026_xun-shao_networked-grids/paper2_self_enforcing_ce/audit/phase05/out/p1_realizability.json`：test の U_c の点が実現できるかの LP 監査（既存のファイル）。今回、`src/jr_core.py` の LP で同じ結果を再確認した（8/8 一致）。
- 事前登録の研究の数値は、凍結原稿から引用した（`reports/manuscript_number_trace.md` §2）。

## 投稿の前に

`reports/remaining_issues.md` の A1〜A8 を参照すること（所属・資金・AI 利用の開示・リポジトリ・文献のページ番号など）。
