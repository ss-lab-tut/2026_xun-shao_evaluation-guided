# Paper 1 投稿候補原稿（未投稿）

研究室が現在編集する Paper 1 の原稿は、このディレクトリの 1 つだけです。

- **状態**：投稿候補。**未投稿**。著者情報・資金・共著者全員の承認・リポジトリの URL は未確定（`main.tex` の `[ ... ]` の箇所）。
- **題目**：Enforcement-Constrained Recommendation for Distributed Energy Resources: Exact Evaluation, Structure of the Optimal Split, and Verified Mechanism Construction
- **想定する投稿先**：IEEE Trans. Control of Network Systems（第一候補。投稿用の版は `tcns/`）。判断の根拠は `../reports/paper1_submission_reassessment.md` と `../reports/paper1_tcns_submission_audit.md`。2026-11-07 より前の記録（`../../../reports/final_submission_readiness.md`）は T-EMPR を第一候補としていた。
- 2026 年 7 月までの事前登録研究の 6 ページの原稿（旧 `manuscript/`）は、この原稿とは別物です。Git タグ `paper1-pre-cleanup-2026-11` に保存してあります（ルートの README の Historical Research Archive）。

## ファイル

| ファイル | 内容 |
|---|---|
| `main.tex`、`main.pdf` | 本文（IEEEtran、11 ページ。本文と参考文献で 10 ページ、付録 A「Proofs」が約 0.7 ページ。2026-11-07 に Proposition 9 を統合） |
| `supplement.tex`、`supplement.pdf` | 完全な証明（査読者が本文と合わせて検証できる版、14 ページ。§7 が Proposition 9）。T-EMPR・TCNS とも証明の補足資料の提出を認めないので、投稿時の扱いは要判断（`../reports/paper1_final_page_strategy.md`） |
| `references.bib`、`main.bbl` | 文献（60 件。出版社・Crossref・arXiv の記録で確認。確認できない欄は記入していない） |
| `numbers.tex`、`numbers.json` | 本文の数値のマクロと、その出典 |
| `tab_main.tex`、`tab_E.tex`、`tab_gamma.tex` | 生成した表の本体（`tab_gamma.tex` は本文では使っていない） |
| `figures/` | 図（`fig_gamma.pdf`・`fig_E.pdf`・`fig_enforcement.pdf` はここで生成、`fig_locus.png`・`fig_frontier.png` は `../reports/figures/` の写し。`fig_frontier.png` は旧パイプラインの図で、2026-11-07 から本文では使っていない） |
| `tools/` | 数値・表・図の生成スクリプト（保存済みの結果だけを読む。実験は実行しない） |

## 組み立て

```sh
PY=release/.venv/bin/python        # numpy, scipy, mpmath, matplotlib（リポジトリの最上位から）
cd research_extensions/paper1_strengthening/journal_candidate/tools
$PY make_numbers.py                # -> ../numbers.tex, ../numbers.json, ../tab_*.tex
$PY make_figures.py                # -> ../figures/
cd ..
latexmk -pdf main.tex              # TeX Live、IEEEtran、BibTeX
latexmk -pdf supplement.tex
```

表と図と、結果ファイルの対応は `../reports/paper1_final_experimental_audit.md` §3 にあります（Method 3 第 3 版の数値は `../experiments/results/p37_method3_v3.json`）。

## TCNS 投稿候補と Extended Version（2026-11-08、未投稿・未公開）

上の `main.tex`・`supplement.tex` は変更していない。独立した版を次の 2 つに作った。判定は `../reports/paper1_tcns_submission_audit.md` にある。

- `tcns/`：TCNS 投稿候補、12 ページ。
- `extended/`：Extended Version、18 ページ。本文は `tcns/body.tex` を共有し、完全な証明を付録に収める。
