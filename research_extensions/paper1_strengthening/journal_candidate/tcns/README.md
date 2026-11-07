# TCNS 投稿候補（未投稿）

IEEE Transactions on Control of Network Systems 向けの投稿候補。**未投稿。**

- 規定：12 ページ以内（略歴を含む）、本文 10 ページ以内、付録 2 ページ以内。
- 本候補：12 ページ。本文と参考文献で 10 ページ、付録 A は約 1.5 ページ。
- 著者情報（住所・電話・e-mail・ORCID）、資金、略歴の本文、AI の使用の開示は `[ ]` が未記入。
- 監査と判定：`../../reports/paper1_tcns_submission_audit.md`。

| ファイル | 内容 |
|---|---|
| `main.tex` | TCNS 版の本体（著者情報、謝辞、略歴の枠） |
| `body.tex` | 第 I〜IX 節。`../extended/extended.tex` と共有するので、番号・数値・結論が一致する |
| `preamble.tex`・`abstract.tex` | 共有の前置き・要旨 |
| `appendix_tcns.tex` | 付録 A。Theorem 1・2、Corollary 1、Prop. 7・8・9 などは完全な証明、標準的な議論は要点 |
| `tcns_extra.bib` | Extended Version への自己引用（識別子は未記入） |

組み立て：`latexmk -pdf main.tex`。`../numbers.tex`、`../figures/`、`../tab_*.tex`、`../references.bib` を使う。
