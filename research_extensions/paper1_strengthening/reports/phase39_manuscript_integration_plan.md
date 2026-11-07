# Phase 3.9：原稿への組み込みの提案（提案のみ。原稿は変更していない）

作成 2026-11-07。

- `journal_candidate/main.tex`・`supplement.tex`・`numbers.tex` は変更していない。
- 以下は、著者が承認した場合の改訂案である。
- 本文の 10 ページの制約は §5 で扱う。
- 補遺の 10 ページは削除・短縮しない前提で、追加として書く。

## 1. 新しい命題の英文（案）

位置は Section IV、Theorem 2 と Proposition 8 の直後で、名前は "Proposition 9 (Value of enforcement)" とする。

- **「Theorem」にしない理由。** 主要項は Theorem 1 から直接出る（`phase39_novelty_assessment.md` §5）。「Theorem 3」とすると、主張が実際より大きく見える。
- **記号の衝突。** 既存の Proposition 8 は、両群が拘束する範囲が空の場合の命題である。新しい命題の中の「(ii)」などは項の番号で、既存の Proposition 8 とは別物である。

> **Proposition 9 (Value of enforcement).** Let Condition 1 hold for both groups and $\bar p<c_{11H,g}$. Let $U_\cR(\bar p)$ be the relaxed optimum with $p^{\lim}\le\bar p$, $q=p^{\rm full}(t_b)$ the threshold of Proposition 6, $t_\infty$ the maximizer of $F_{\rm free}$, and $\bar p_{\rm slack}=\max_g h^{\rm full}_{1,g}(s_g(t_\infty))$; $q\le\bar p_{\rm slack}$, and neither depends on $\bar p$. For a group on its binding locus let
> $$\lambda_g(s)=\zeta_1\, s\,\bigl(1-\chi_g/(1-\varepsilon_g b_g(s))\bigr)^2 .$$
> (i) *Both groups bound* ($\bar p<q$). Under the conditions of Theorem 2, if $t^*$ lies in the interior of $\cB\cap\mathcal T$, $U_\cR$ is differentiable at $\bar p$ and
> $$\frac{dU_\cR}{d\bar p}=\sum_g n_g\lambda_g(s_g^*)=\zeta_1k+\sum_g n_g\frac{2\zeta_1\Psi^*_{1,g}|\chi_g|}{(c_{\rm b}-d_g)\varepsilon_g}+R,\qquad 0<R\le\sum_g n_gC_g\chi_g^2,$$
> with $C_g$ explicit and independent of $\gamma$; in particular $dU_\cR/d\bar p>\zeta_1k$, and neither of the first two terms depends on the split. If $t^*$ is clipped at $\tau_L$ or $\tau_H$, a term $W_{\rm ext}'(t^*)\,\tau'(\bar p)\in[-O(\chi^2)|\tau'|,0)$ is added; if it is clipped at an endpoint of $\mathcal T$, a positive term of the same form is added.
> (ii) *One group bound* ($q<\bar p<\bar p_{\rm slack}$). Under the slope condition of Proposition 8, $dU_\cR/d\bar p=F'_{\rm free}(\tau)\,\tau'(\bar p)\in(0,\,n_g\lambda_g]$ for the bound group $g$; it tends to $0$ as $\bar p\uparrow\bar p_{\rm slack}$.
> (iii) *Slack* ($\bar p\ge\bar p_{\rm slack}$). $U_\cR$ is constant.
> At $\bar p=q$, $U_\cR$ has a concave kink: the left derivative exceeds the right one.

**本文の注記（statement の外）。**

> The proposition concerns the relaxed problem. For $\bar p<q$ the balanced split $t_b$ does not depend on $\bar p$, so the relaxed value of Method 3 has the same derivative evaluated at $t_b$, which differs from $dU_\cR/d\bar p$ by $O(\chi^2)$. For $\bar p>q$ the relaxed optimum is not exactly-$k$ realizable (Proposition S1), and no statement is made about $U_\cF$.

## 2. 本文の短い解説（案、約 8 行）

> *Why relaxing enforcement pays.* At $\chi=0$ the identity of Lemma 3 gives an exact accounting: the expected loss from selling an empty battery, per high-price sale, equals the pinned compliance value $c_{11H}-\bar p$. Relaxing $\bar p$ by one unit therefore lowers that loss by one unit per sale, and welfare rises by the expected number of high-price sales, $\zeta_1k$. Discounting makes the compliance value overstate the stationary loss and amplifies this by the factor $(1-\chi_g/(1-\varepsilon_gb_g))^2$; in our environments the derivative is $1.12$–$1.15\,\zeta_1k$. The value is a shadow price of the penalty bound, not fine revenue: no penalty is paid under compliance. It drops at $q$, where one group stops being bound, and vanishes above $\bar p_{\rm slack}$; both thresholds are computed from the environment before any mechanism is built.

## 3. 必要な証明の分量

| 場所 | 内容 | 分量の見積もり |
|---|---|---|
| 本文付録（TCNS の 2 ページの中） | 補題 A1 の計算（3 行）、(i) の連鎖律（3 行）、(ii) の式（3 行） | 約 0.3 ページ |
| 補遺 | 補題 A0・A2・A3、定理 A (b)・(b')・(c)、命題 B (i)–(iv)、命題 D の全証明 | 約 2.5 ページ（補遺の 10 ページに追加して 12〜13 ページ） |

## 4. 既存の結果との関係と、矛盾の確認

**既存の主張との関係。**

- Theorem 1 は、Proposition 9 の主要項と一次の項をそのまま与える（$d\sigma/d\bar p = \zeta_1$、$dK_g/d\bar p$）。Theorem 1 の文言は変える必要がない。
- Corollary 1 の移行の文（"up to measured terms: the value of the safety margin, $U_\cR(\bar p) - U_\cR(\bar p - \epsilon_{\mathrm m})$"）は、Proposition 9 で「事前の上界 $\epsilon_{\mathrm m}\,dU_\cR/d\bar p$ を持つ」と強められる。数値は変わらない（予測の最大 $6.9\times10^{-7}$、原稿の実測 $7\times10^{-7}$ 以下）。
- §VIII "Implications" の (i)（0.01・0.02・0.04 の感度）は、Proposition 9 の数値の例として位置づけられる。

**見つかった矛盾・不正確さ。** 原稿の数学的な主張との矛盾はない。次の三つを直す必要がある。

1. **§VIII の比較の基準。** "against $\nmainFMean\%$ at $\ptol$"（1.50%）は、主な比較の環境集合の平均で、感度の 17 環境の平均ではない。17 環境の $\ptol$ での緩和値の利得は 1.57% である（`phase39_numerical_validation.md` §4）。同じ集合で比べる数値に直す。$\ptol$ での `solve_F` は保存されていないので、緩和値で比べるか、再計算が必要である。
2. **前回の報告の不正確さ（原稿ではない）。** `paper1_go_improve_stop.md`・`paper1_external_review_brief.md` の Candidate A の記述は、次の点で不正確である。これらは記録として変更しない。
   - 「群の違いには一次で依存しない」
   - 「包絡線と差分の差 $2\times10^{-4}$」
   - 「$\approx \zeta_1 k$ to first order」（$\zeta_1 k$ はゼロ次で、一次の項は 10〜12% ある）
   外部に渡す前に、brief の §7 と Q3 を直すこと。
3. **Introduction の「three questions」の一つ目**（"how much welfare a given enforcement level buys"）。現状の原稿は数値の例でしか答えていない。Proposition 9 で答えることになる。

## 5. 図・表、Introduction、Abstract、Conclusion

**図（一枚、推奨）。** "Value of enforcement"：$U_\cR(\bar p)$ と $dU_\cR/d\bar p$ を $\bar p$ の関数として描く。
- データは走査の 1 環境（e2 14, 10 など）。
- $q$ と $\bar p_{\mathrm{slack}}$ に縦線を引き、$\zeta_1 k$ を水平線で示す。
- 既存の図 `fig_frontier.png`（旧パイプライン）と置き換えれば、ページは増えない。置き換えるかは著者の判断。

**表は不要。** 数値は本文の一文で足りる（82 環境で $1.12$–$1.15\,\zeta_1 k$、差分との一致 $10^{-8}$）。

**Introduction の Contributions の 2 項目めに、次の一文を加える（案）。**

> It also gives the value of enforcement in closed form: while both groups are bound, relaxing the penalty bound by one unit raises welfare by $\zeta_1k$ times a factor $1+O(\chi)$ that does not depend on the split; the value drops at a threshold $q$ that is computed in advance and vanishes above a second threshold $\bar p_{\rm slack}$ (Proposition 9).

**Abstract（"...the optimal split has a closed form under conditions that are checkable per environment." の後に挿入、案）。**

> The marginal value of the penalty bound is, while both groups are bound, the expected number of high-price sales times $1+O(\chi)$, independent of the split, and drops at an a-priori threshold.

**Conclusion（一文目の後に、案）。**

> The same structure prices enforcement: the shadow value of the penalty bound is about the expected number of high-price sales while both groups are bound, and it falls off at thresholds that are computed in advance.

**ページの捻出（本文 10 ページ）。** 合計約 0.4 ページが必要で、次の三つで捻出できる見込み（未確認。実際に組版して確かめる必要がある）。
- Proposition 9 と解説：0.35 ページ。
- 図を置き換えれば、図の分は 0 ページ。
- §VIII "Implications" の (i) の数値の文を短くする。
- Related Work の一段落を圧縮する。
- §VI の保証の 5 段階の説明を短くする。

## 6. 組み込みの手順（承認後）

1. `numbers.tex` に新しいマクロを加える（`tools/make_numbers.py` に `phase39_derivative_validation.json` を読む節を追加）。数値を手で打たない。
2. Proposition 9 と証明の骨格を本文と付録に入れる。全証明は補遺に入れる。
3. 図を `experiments/phase39_*` の出力から作る（新しいスクリプト）。
4. Abstract・Introduction・Conclusion の上の文を入れ、§VIII (i) の基準の数値を直す。
5. 組版し、10 ページと警告がないことを確かめる。補遺の全証明を検算する。
