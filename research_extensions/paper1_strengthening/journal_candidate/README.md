# Paper 1 原稿（未投稿・未公開）

研究室が編集する Paper 1 の原稿は、このディレクトリにあります。**本文は 1 つ、出力は 2 つ**です。

- **状態**：投稿候補。**未投稿・未公開**。著者情報・ORCID・資金・略歴・AI の使用の開示・共著者全員の承認・リポジトリの URL は未確定（各 `.tex` の `[ ... ]` の箇所）。
- **題目**：Enforcement-Constrained Recommendation for Distributed Energy Resources: Exact Evaluation, Structure of the Optimal Split, and Verified Mechanism Construction
- **投稿先**：IEEE Trans. Control of Network Systems（第一候補）。判断の根拠は `../reports/paper1_submission_reassessment.md`、投稿前の判定は `../reports/paper1_tcns_submission_audit.md`。

## 本文と出力

| | ファイル | 内容 |
|---|---|---|
| **本文（1 つ）** | `tcns/body.tex`（と `tcns/abstract.tex`・`tcns/preamble.tex`） | 第 I〜IX 節。下の 2 つの出力が同じファイルを読み込むので、節・定理・数式・図表の番号と数値が一致する |
| 出力 1：**TCNS 投稿候補** | [`tcns/`](tcns/README.md)：`main.tex` → `main.pdf`（12 ページ） | 著者情報、謝辞、略歴の枠と、2 ページの証明の付録 `appendix_tcns.tex` |
| 出力 2：**Extended Version** | [`extended/`](extended/README.md)：`extended.tex` → `extended.pdf`（18 ページ） | 全結果の完全な証明（付録 A〜H、`proofs.tex`） |

原稿を直すときは `tcns/body.tex` を編集し、両方を組み直します。証明を直すときは、`tcns/appendix_tcns.tex`（2 ページに収めた証明）と `extended/proofs.tex`（完全版）の両方を確かめてください。

## 共通の資料

| ファイル | 内容 |
|---|---|
| `references.bib` | 文献（60 件。出版社・Crossref・arXiv の記録で確認。確認できない欄は記入していない）。TCNS 版はこれに `tcns/tcns_extra.bib`（Extended Version への自己引用）を加える |
| `numbers.tex`、`numbers.json` | 本文の数値のマクロと、その出典 |
| `tab_main.tex`、`tab_E.tex` | 生成した表の本体 |
| `figures/` | 図。`fig_gamma.pdf`・`fig_E.pdf`・`fig_enforcement.pdf` はここで生成し、`fig_locus.png` は `../reports/figures/p35_locus.png` の写し |
| `tools/` | 数値・表・図の生成スクリプト（保存済みの結果だけを読む。実験は実行しない） |

`tab_gamma.tex` と `figures/fig_frontier.png` も `tools/` が生成しますが、現在の原稿では使っていません（記録として生成を続けている）。

## 組み立て

```sh
PY=release/.venv/bin/python        # numpy, scipy, mpmath, matplotlib（リポジトリの最上位から）
cd research_extensions/paper1_strengthening/journal_candidate/tools
$PY make_numbers.py                # -> ../numbers.tex, ../numbers.json, ../tab_*.tex
$PY make_figures.py                # -> ../figures/
cd ../tcns     && latexmk -pdf main.tex       # TeX Live、IEEEtran、BibTeX
cd ../extended && latexmk -pdf extended.tex
```

表と図と、結果ファイルの対応は `../reports/paper1_final_experimental_audit.md` §3 にあります（Method 3 第 3 版の数値は `../experiments/results/p37_method3_v3.json`）。

## 以前の版

- 投稿先を決める前の基準版（`main.tex` 11 ページと、完全な証明の補遺 `supplement.tex` 14 ページ）は、2026-11-09 に main から外しました。Git タグ `paper1-pre-cleanup-2026-11` から取り出せます（ルートの README の Historical Research Archive）。
- 本文は `tcns/body.tex` に、補遺の §1〜§8 は Extended Version の付録 A〜H に、そのまま引き継いでいます（外す前に、全 25 の証明と引用文献が引き継がれていることを確認した）。
- 2026 年 7 月までの事前登録研究の 6 ページの原稿（旧 `manuscript/`）は、この原稿とは別物です。同じタグに保存してあります。
