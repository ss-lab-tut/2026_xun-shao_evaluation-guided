# Phase 3.9 の統合：原稿の変更記録

作成 2026-11-07。開始時のコミットは `645533e`。数学の監査は `phase39_integration_audit.md` にある。

- **変更したファイル**
  - `journal_candidate/` の `main.tex`・`main.pdf`、`supplement.tex`・`supplement.pdf`、`references.bib`、`numbers.tex`・`numbers.json`、`tools/make_numbers.py`、`tools/make_figures.py`、`README.md`
  - `journal_candidate/figures/fig_enforcement.pdf`（新規）
  - `reports/paper1_external_review_brief.md`
  - `docs/tutorials/master_A.md`・`.docx`・`.pdf`
- **新規のスクリプトと結果**：`experiments/phase39_integration_audit.py`、`experiments/results/phase39_integration_audit.json`
- **変更していないもの**
  - 凍結研究の結果、事前登録の記録
  - Phase 3〜3.9 の結果ファイル（`experiments/results/` の既存ファイル）と理論文書
  - 修士 B の教材
  - 既存の 161 個の数値マクロ（値は 1 つも変わっていない）
  - 表 `tab_*.tex`

## 1. 本文の分量

| | 変更前 | 変更後 |
|---|---|---|
| 本文の PDF | 10 ページ（付録・参考文献を含む） | 11 ページ。本文と参考文献で 10 ページ、付録 A「Proofs」が約 0.7 ページ |
| Abstract | 334 語（IEEE の上限 250 語を超えていた。今回見つけた既存の問題） | 248 語 |
| 補遺 | 10 ページ | 14 ページ（§7 が Proposition 9） |
| 図 | 5 枚（うち `fig_frontier` は旧パイプラインの図） | 4 枚（`fig_frontier` を外し、Proposition 9 の図を追加） |
| 定理・命題 | Proposition 1–8 | Proposition 1–9（補遺に Lemma S4–S7、Proposition S2 を追加） |

## 2. 節ごとの変更（変更前 → 変更後）

### Abstract

- **情報構造。** 「cannot observe their state of charge」を削った。代わりに「stationary rules that use neither the state of charge nor the history」とし、三つの問い（罰則の上限がどれだけ厚生を買うか、配分、構成）を最初に置いた。
- **追加。** 「The same structure prices enforcement: while both groups are bound, relaxing the penalty bound raises welfare by the expected number of high-price sales plus a split-independent first-order term; the value drops at a threshold computed in advance. These results concern the relaxed problem.」
- **書き直し。** 250 語以内にするため、既存の文を短くした。主張は削っていない。

### I. Introduction

- **第 1 段落。** 「The operator observes public information … but not the battery's state of charge」を「The rules we study use public information … but neither the battery's state of charge … nor the history from which it could be inferred」に変えた。
- **Contributions。** 3 項目を 4 項目にした（指示 §2.3 の推奨構成）。
  1. 厳密評価と実現可能性。存在の部分を「Budish et al. [Thm. 1] の実現定理の一例」と明記した。
  2. 執行制約のもとの厚生の構造（変更なし）。
  3. **執行の水準の価値（Proposition 9）**。「As a consequence of Theorem 1」と位置づけた。主要項 $\zeta_1 k$、群に依存し配分に依存しない一次の項、$q$ での不連続な低下、$\bar p_{slack}$ より上で 0、を書いた。
  4. 検証つきの構成。Method 3 を「A design procedure that uses these results」とし、最適化の手法としての新規性は主張しない形にした。
- 「dynamic, privately-informed setting」を「dynamic setting with an action-driven state」に変えた。

### II. Related Work

- **Niazi ほか（TCNS 2026）との比較を加えた。** 本文は arXiv 版 2410.07952v2 を読んで確認した（§5）。
  - 相手：静的なゲームで、総予算の支払いにより推薦への遵守を Nash 均衡にする。second-best 版は真実報告。予算の効果は数値で調べている。
  - 本研究：遵守のもとで支払われない罰則、行動で変わる状態、ちょうど $k$、上限の価値が閉形式。
- **Budish ほか（2013）。** 「Proposition 2 の十分性は [Thm. 1] の一例」と明記した。理由も書いた：各プロファイルで選択確率が $[0,1]$ にあり和が $k$ である、という制約は整数の上下限をもつ hierarchy である。本研究が加えるのは、LP の判定、明示的な構成、執行制約との組み合わせだけ、とした。
- DER の段落：「under a hidden, action-driven state of charge」を「with an action-driven state of charge that the recommendation does not use」に変えた。

### III. System Model

- **$x_i$。** 「known only to $i$」を「known to $i$ and not used by the mechanisms below」に変えた。
- **Definition 1 の後に一文を加えた。** 遵守のもとでは、$x$ は一度売るか $y = 1$ で HOLD した後は公開の履歴の決定的な関数になる。したがって $\mathcal M$ は運営者の規則の制限であり、環境の情報制約ではない。
- **§IV「Relaxed versus realizable」。** $U_{\mathcal R}$ の定義を $p^* \le \bar p$ から $p^{\lim} \le \bar p$ に直した。Section V・補遺・すべての設計と揃えるためである（監査 §3）。

### V. Structure（新しい小節 E「The value of enforcement」）

- 冒頭に「How much welfare does the enforcement level buy?」と置き、二つの閾値 $q$ と $\bar p_{slack}$ を定義した。
- **Proposition 9** の内容は次のとおり。
  - (i) 両群が拘束：式 (7)、端の補正の符号、$\zeta_1 k$ を下界とする条件。
  - (ii) 一群だけが拘束。
  - (iii) 非拘束。
  - (iv) $q$ での折れと、$C^1$ になる点。
- **Theorem 1 との関係。** 主要項は $k\,d\sigma/d\bar p$、一次の項は $\sum n_g\,dK_g/d\bar p$、剰余は $-\sum n_g\,\partial H_g$、と書いた。
- **経済的な意味。** 次の 3 点を書いた。
  - $\chi \to 0$ で、空の電池からの売却の期待費用が $\Psi^*_1 = c_{11H} - \bar p$ に近づく。
  - 単位は一期あたりの売却台数で、罰金の収入ではない。
  - $q$ で一群の乗数が消える。
- **緩和問題と実現可能性。** 段落を分け、次を明記した。
  - $\bar p < q$ では、$F(t_b)$ の導関数と安全余裕の上界がある。
  - $\bar p \ge q$ では実現できず、(ii)・(iii) は実現可能な機構について何も言わない。
- **表 I** に Proposition 9 の行を加えた。
- **Corollary 1 の後の移行の文。** 「two measured terms」を「安全余裕の項（動く端を除き Proposition 9 で事前に抑えられる）と、測定した丸め誤差」に変えた。

### VI. Verified Mechanism Construction

- 冒頭に「is a design procedure, not a new optimizer」を加えた。
- 「What is guaranteed」の (i) を Proposition 3–9 に広げた。(ii) の移行の条件も上と同じに直した。

### VII. Experimental Evaluation

- **「Theory checks」に段落「Value of enforcement」を加えた。** 数値はすべて `numbers.tex` のマクロで、手では打っていない。
  - 82/96 環境が $\mathcal B \ne \emptyset$ で、$dU/d\bar p = 1.12$–$1.15\,\zeta_1 k$。一次の項は 10.0–12.0%、$R$ は 1.4% 以下。
  - 中心差分と $5.7\times10^{-8}$、50 桁評価と $6.3\times10^{-16}$（10 環境）で一致した。
  - $\tau_g$ で切られる 26/26 が下界の条件を満たした。
  - $\mathcal B = \emptyset$ では 0.34 $\zeta_1 k$ 以下だった。
- **図の差し替え。** `fig_frontier`（旧パイプライン、余裕 $10^{-9}$、二段組の幅）を外し、`fig_enforcement`（一段の幅）を加えた（§4）。
- 「Numerical verification」に、安全余裕の費用の予測（最大 $6.9\times10^{-7}$）を、測定値（$7\times10^{-7}$ 以下）と並べて加えた。
- Table IV（集合 E）を本文で参照していなかったので、参照を加えた（既存の不備）。

### VIII. Discussion and Limitations

- **Why the construction works。** 執行の価値も同じ二分法に従う、の一文を加えた。
- **Market interpretation。** 「The operator knows each household's class and generation but not its state of charge … this information constraint is what makes compliance costly」を、規則の制限として述べる文に変えた。
- **Implications (i)。** §3 の数値の訂正と、Proposition 9 による説明を加えた。
- **Memoryless mechanisms。**
  - 「e.g. by data-minimization rules」を削った。存在しない規則を正当化に使わないためである。
  - 「not because a privacy or communication rule requires it」「履歴を使う規則が加える厚生は評価していない」を明記した。
  - 重複する一文を Definition 1 の後へまとめた。
- **Independence of generation。** 「the hidden state of charge」を「the state of charge that the rules do not use」に変えた。末尾の重複した一文を削った。

### IX. Conclusion

- 「hidden state of charge」を「action-driven state of charge … stationary state-blind recommendation rules」に変えた。
- 執行の価値の一文を加えた。
- 「The results concern the relaxed problem where so stated」を加えた。

### Appendix A（証明の要点）

- Proposition 9 の証明の要点（約 14 行）を加えた。完全な証明は補遺 §7 にある。

### その他

- 「it certifies that the split hardly matters」を「it shows」に、「no compliance certificate」を「no compliance guarantee」に変えた（保証の範囲を超える語の点検）。
- 「Certified」「formally verified」「globally optimal」は、本文・補遺とも残っていない。

## 3. 実験の数値の訂正（§VIII (i)）

| | 変更前 | 変更後 |
|---|---|---|
| 比較の基準 | 「against 1.50% at $\bar p_{tol}$」 | 「against 1.57% at $\bar p_{tol}$ ($= p^*_{hand} + 0.005$ there), in the same 17 pool environments with $d_L > 0$ (Table III averages 1.50% over all 57)」 |

**確認したこと。**

- **環境の集合。** 感度の 17 環境は、主な比較の 57 環境（プール、$d_L > 0$）の部分集合である（17/17 が一致し、$W_{hand}$ も $10^{-12}$ 以内で一致）。
- **分子と分母。**
  - 分子：どちらも `solve_F` の手設計に対する改善率 $(W_F - W_{hand})/W_{hand}$。
  - 平均：環境ごとの単純平均。
  - 正規化：$W_{hand}$。
- **パイプライン。**
  - 感度の値（1.82・2.33・3.24%）と新しい基準 1.57% は、どちらも Phase 3 のパイプライン（`p3_compare_*`）の値である。
  - v2 のパイプライン（`p35_numerics`）でも、同じ 17 環境で 1.568% だった。
- **1.50% の扱い。** 57 環境の正当な平均で、表 III にある。消さずに、対象の集合を明記した。
- **水準の書き方。** 「0.01・0.02・0.04」は手設計の $p^*$ からの幅である。この 17 環境では $\bar p_{tol} = p^*_{hand} + 0.005$ なので、$\bar p_{tol}$ からの幅は 0.005・0.015・0.035 になる。これを本文に明記した。
- **数値の出どころ。**
  - 新しいマクロ `\nsensBaseF` と `\nsensLevelMinusTol` は `tools/make_numbers.py` の `_p39()` で計算し、出典を `numbers.json` の `sources` に書いた。
  - 以前の `make_numbers.py` にも同じ基準（`sensCapF`）を出すコードがあった。しかし感度の結果ファイルに `cap` の水準がなかったため、出力されていなかった。今回はプールの結果から引く形にした。

## 4. 図（`fig_enforcement.pdf`）

- **データ。** Phase 3.9 の走査（`phase39_derivative_validation.json` の part C）の 7 環境すべて。選び方は、走査を作ったときに決めた規則（プールの順で、各領域の最初の 2 環境）で、この図のための選別はしていない。
- **描き方。**
  - 横軸 $\bar p - q$、縦軸 $(dU_{\mathcal R}/d\bar p)/\zeta_1 k$。
  - 線は閉形式で、$q$ の跳びをまたいで線を引かない（不連続を隠さないため）。
  - 丸は左側の片側差分（$h = 10^{-5}$）。三角は $q$ での左右の片側差分。目盛りは $\bar p_{slack}$。
  - $q$ での左右の片側差分は 6 環境の分を描いた。1 環境は、走査の記録の仕組み（格子の区間ごとに切替点を 1 つしか記録しない）のため $q$ が記録されていない（Phase 3.9 で既知）。
- **再現性。**
  - `tools/make_figures.py` で生成した。
  - 既存の `fig_gamma.pdf`・`fig_E.pdf` は、作り直すと画素単位で同じだったので、元のファイルに戻した。
  - `fig_frontier.png` の写しの生成は残した。本文では使わない。

## 5. Niazi ほかの確認

- **本文の入手。** arXiv 2410.07952v2（2025-10-14 改訂、CC BY 4.0、12 ページ）の PDF をテキストにして読んだ。
- **書誌情報。** TCNS 掲載版（13(1)、pp. 166–178、2026、doi 10.1109/TCNS.2025.3623943）の情報は Crossref で確認した。**掲載版の本文は読んでいない。**
- **確認した内容（arXiv v2）。**
  - Definition 2：遵守。$a_i \ge f_i(\theta)$ が最適であること。
  - Lemma 2：Nash 均衡で実現すれば遵守する。
  - Theorem 1：first-best の同値な制約付き最適化。支払い $u_i = \lvert D_{a_i}c_i\rvert^+$、総予算 $b$。
  - Theorem 2：second-best は真実報告かつ遵守。
  - §VI.C：予算と排出の関係を数値で調べている（Fig. 4）。
  - 動的な状態・割引・ちょうど $k$ の制約・罰則の上限の価値の定理は、v2 には見当たらなかった。
- **原稿の比較の文は、この確認の範囲だけで書いた。** 投稿前に掲載版の本文で同じ点を確かめる必要がある（`paper1_submission_reassessment.md`）。

## 6. 教材

- **修士 A。** §3.2 と第 3 章のまとめにあった「運営者は $x$ を知らない」を、「方式は $x$ も履歴も使わない（記憶なしの方式に限る）。履歴からは $x$ が決まる」に直した。
  - 16 章の既存の注記「記憶のない方式という前提」とは整合している。
  - Word・PDF を作り直し、変更したページ（12・14 ページ）を目視で確認した。総ページ数は 57 のままである。
- **修士 B。** 数学的な矛盾は見つからなかった。
  - 1.50% は 57 環境の平均として使われていて、正しい。
  - 執行の感度の数値は使われていない。
  - 作り直した Word・PDF は本文が同じだったので、元に戻した。
- **Proposition 9 は教材に加えていない。** 教材の構成を壊さないためで、必要なら今後の補足とする。
