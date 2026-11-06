# Phase 3.9 の範囲外：投稿前の原稿の修正事項（提案のみ）

作成 2026-11-07。

- 今回の研究（執行の限界価値）とは別の修正事項で、前回の監査（`paper1_information_structure_audit.md`、`paper1_novelty_reassessment.md`、`paper1_venue_reassessment.md`）で指摘されたものを整理した。
- **原稿は変更していない。**

## 1. 記憶なし機構のクラスと私的な充電状態

**問題。**
- 導入と Abstract は「operator ... cannot observe their state of charge」と書いている。
- しかしこのモデルでは、遷移が決定的で、行動は観測され（A4）、発電は公開されている。そのため、最初の売却か（HOLD, $y = 1$）の後には、履歴から充電状態が正確に分かる（判定 B）。

**修正案。**
- Abstract：
  - 現状："An operator that coordinates household batteries through private sell/hold recommendations cannot observe their state of charge and cannot compel compliance"
  - 修正後："An operator coordinates household batteries through private sell/hold recommendations that do not use their state of charge or history, and cannot compel compliance"
- §VIII の "The operator knows each household's class and generation but not its state of charge" を次に置き換える。
  > The recommendation rules we study use each household's class, the price regime and current generation, but neither its state of charge nor the history; under our dynamics the history would reveal the state of charge, so the class is a restriction on the operator (stationary, state-blind rules), not an information constraint of the environment.
- Definition 1 の直後の段落と §IX の制限の節に、次の二点を明記する。
  - 履歴を使う機構に対する、このクラスの厚生の損失は評価していない。
  - 状態を本当に私的にするには、モデルの拡張（家庭の消費など）が必要である。

## 2. 実現可能性は Budish ほか（2013）に依拠する既知の結果

**修正案。** Proposition 2 の後に一文を加える。
> The existence part of Proposition 2 is an instance of the bihierarchy/implementation theorem of Budish, Che, Kojima and Milgrom (2013, Thm. 1); what we add is the LP test and the exactly-$k$ construction used in the pipeline.

**対応する変更。**
- Contributions の 1 項目めの "application of reduced-form feasibility" に、この文献を明記する。
- references.bib への追加が必要。書誌情報は前回の確認（`paper1_literature_theorems_2026-11-07.md`）で本文を読んだものを使う。

## 3. Niazi ほか（TCNS）との比較

**現状。** 本文は**未取得で、未確認**である。前回は要旨だけで判断した。IEEE Xplore は本文が空で返った。
- 内容を読んだことにしてはいけない。
- 原稿に比較の文を入れる前に、本文を入手して確認する必要がある（著者の作業）。

**要旨から言える範囲で、比較の観点の候補を挙げる。** 本文で確認するまでは原稿に入れない。
- 推薦と遵守（obedience）の設計という問題の型は共通である。
- 本研究に固有なのは次の四つである。
  - 遵守のための罰則の上限 $\bar p$ を制約とし、その限界価値を与えること（Proposition 9 の案）。
  - ちょうど $k$ の共有の容量。
  - 充電状態という、行動で変わる私的な状態。
  - 構成した機構の 50 桁の検証。
- Niazi ほかがこれらのどれを持つかは未確認である。

**投稿先を TCNS にする場合は、この比較が必須である**（`paper1_venue_reassessment.md`）。

## 4. 今回の研究で見つかった、範囲外の小さな修正

- §VIII (i) の比較の基準（1.50% は別の環境集合の値。17 環境では 1.57%）。`phase39_manuscript_integration_plan.md` §4 を参照。
- 図 `fig_frontier.png` は旧パイプライン（安全余裕 $10^{-9}$）の図で、キャプションにもそう書かれている。執行の価値の図に置き換えることを推奨する（同 §5）。
