# Extended Version 1.0（未公開）

TCNS 投稿候補の本文（`../tcns/body.tex`）と、完全な証明（付録 A〜H）を 1 つの PDF にまとめたもの。**公開していない。**

- `proofs.tex` は、旧基準版の補遺 `supplement.tex` から作った。
  - 相互参照はラベルに置き換えた。
  - `supplement.tex` の $\varphi$ の式の参照「(3)」は、ここでは正しい (2) を指す。
  - 旧基準版（`main.tex`・`supplement.tex`）は 2026-11-09 に main から外した。タグ `paper1-pre-cleanup-2026-11` から取り出せる。
- 付録 A〜H は、旧補遺の §1〜§8 に順に対応する。
- 本文の番号・数値・結論は、TCNS 版と一致する。
- 未確定の項目：著者情報、資金、AI の使用の開示、公開時の状態の行。

組み立て：`latexmk -pdf extended.tex`。
