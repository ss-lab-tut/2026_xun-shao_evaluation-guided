# Paper 1 投稿候補原稿（未投稿）

研究室が現在編集する Paper 1 の原稿は、このディレクトリの 1 つだけです。

- **状態**：投稿候補。**未投稿**。著者情報・資金・共著者全員の承認・リポジトリの URL は未確定（`main.tex` の `[ ... ]` の箇所）。
- **題目**：Enforcement-Constrained Recommendation for Distributed Energy Resources: Exact Evaluation, Structure of the Optimal Split, and Verified Mechanism Construction
- **想定する投稿先**：IEEE Trans. Energy Markets, Policy and Regulation（第一候補）、IEEE Trans. Control of Network Systems（代替）。判断の根拠は `../../../reports/final_submission_readiness.md`。
- `manuscript/`（6 ページ）は 2026 年 7 月までの事前登録研究の凍結記録で、この原稿とは別物です。編集しません。

## ファイル

| ファイル | 内容 |
|---|---|
| `main.tex`、`main.pdf` | 本文（IEEEtran、10 ページ） |
| `supplement.tex`、`supplement.pdf` | 完全な証明（査読者が本文と合わせて検証できる版、10 ページ）。T-EMPR は補足資料の提出を認めないので、投稿時の扱いは要判断（`final_submission_readiness.md`） |
| `references.bib`、`main.bbl` | 文献（60 件。出版社・Crossref・arXiv の記録で確認。確認できない欄は記入していない） |
| `numbers.tex`、`numbers.json` | 本文の数値のマクロと、その出典 |
| `tab_main.tex`、`tab_E.tex`、`tab_gamma.tex` | 生成した表の本体（`tab_gamma.tex` は本文では使っていない） |
| `figures/` | 図（`fig_gamma.pdf`・`fig_E.pdf` はここで生成、`fig_locus.png`・`fig_frontier.png` は `../reports/figures/` の写し） |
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
