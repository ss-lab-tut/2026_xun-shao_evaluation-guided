# Phase 3.9 統合前の数学監査（Proposition 9）

作成 2026-11-07。ブランチ `paper1-scientific-strengthening-2026-11`（開始時 `645533e`）。

- 対象：`theory/phase39_marginal_enforcement_value.md`、`theory/phase39_proofs.md`、`theory/phase39_counterexamples.md`、`reports/phase39_numerical_validation.md`、`reports/phase39_manuscript_integration_plan.md`、`reports/phase39_pre_submission_fixes.md`。
- 方法：
  - 式を手で導き直した。
  - 記号計算で恒等式を確かめた（`experiments/phase39_integration_audit.py`、結果 `experiments/results/phase39_integration_audit.json`、CPU 0.4 秒）。
  - 既存の原稿・補遺の証明（Theorem 1、Proposition 7、Proposition S1 など）と突き合わせた。
- **結論：数学的な矛盾は見つからなかった。統合を進めた。**
- ただし、Phase 3.9 の記述には、成立範囲が広すぎる・言い方が不正確な箇所が 7 つあった（§4）。原稿にはすべて直した形で入れた。

## 1. 限界価値の厳密式（指示 §1.1）

$\lambda_g = \zeta_1 s_g\bigl(1 - \chi_g/(1 - \varepsilon_g b_g)\bigr)^2$ と、両群が拘束する場合の
$dU_{\mathcal R}/d\bar p = \zeta_1 k + \sum_g n_g f_g + R$ を確かめた。

### 記号計算

`phase39_integration_audit.py` の 1 で、次の 6 つがすべて恒等的に成り立った（sympy、`simplify` の差が 0）。

| 恒等式 | 結果 |
|---|---|
| 軌跡の上で $\partial w/\partial\bar p = \zeta_1 s(1 - \chi/(1 - \varepsilon b))^2$ | 成立 |
| $\lambda = \zeta_1 s + f + R$（$f$、$R$ は Phase 3.9 の式） | 成立 |
| $w = K + \sigma s - H$（Theorem 1 の形、$K = A(0) + \zeta_1\Psi^{*2}\chi/((c_b - d)\varepsilon)$） | 成立 |
| $dK/d\bar p = f$ | 成立 |
| $-\partial H/\partial\bar p = R$ | 成立 |
| $d\sigma/d\bar p = \zeta_1$ | 成立 |

### 符号と範囲

| 項目 | 確認の結果 | 根拠 |
|---|---|---|
| $\chi_g$ の符号と範囲 | $\chi_g \le 1 - 1/\gamma < 0$。$\gamma \in (0,1)$ では 0 にならない | 補遺 Lemma S1 |
| 分母 $1 - \varepsilon_g b_g$ の正値性 | 実行可能な点では $b \le 1 - p$ なので $\ge u_g = 1 - \varepsilon_g(1 - p_g) > 0$（$\varepsilon < 1$） | 補遺 Lemma S1・S5 |
| $\zeta_1$ の符号 | $P_{01}, P_{10} \in (0,1)$ から $\zeta_1 \in (0,1)$ | モデルの前提 |
| $s_g$ の定義 | $s_g = (1 - p_g)\pi_{g,0} + p_g\pi_{g,1}$。軌跡の上で $s_g > 0$ | $s = 0$ では $b(0) = 1/(\gamma e) > 1$ で実行不能 |
| $\sum_g n_g s_g = k$ | 緩和集合 $\mathcal R$ の定義（平均が $k$）そのもの。分割 $t = n_L s_L$ のすべての点で成立 | 補遺 Proposition 2 の $\mathcal R$ |
| 一次補正の符号 | $f_g = 2\zeta_1\Psi^*_g\lvert\chi_g\rvert/((c_b - d_g)\varepsilon_g) > 0$（$\Psi^* > 0$、$c_b > d_g$） | — |
| 二次剰余の符号と上界 | $0 < R_g \le \zeta_1\chi_g^2[2\Psi^*_g/((c_b - d_g)\varepsilon_g u_g) + s_g/u_g^2]$。定数は $\gamma$ を含まない | 補遺 Lemma S5 |

### $\zeta_1 k$ を厳密な下界とする条件

$\sum_g n_g\lambda_g > \zeta_1\sum_g n_g s_g = \zeta_1 k$ が成り立つには、次の 4 つが要る。

- $\chi_g \ne 0$
- 両群が軌跡の上にあること（$\bar p < q$）
- $\sum n_g s_g = k$
- $\zeta_1 > 0$

最適な分割がどこにあるかで、結論は次のように分かれる。

| 最適な分割の位置 | 結論 |
|---|---|
| 内部、または動かない端（$t_{lo}$、$t_{hi}$） | そのまま成り立つ |
| 動く端 | 正の項が加わるので、やはり成り立つ |
| $\tau_g$ で切られる | 負の項 $E$ が加わる。下界として言えるのは $\sum_g n_g f_g \ge \lvert\tau_g'\rvert\zeta_1\max_h\Psi^*_h\chi_h^2/u_h^2$ のときだけ（事前に判定できる） |

- **追加条件が必要だった。** Phase 3.9 の最終判断にも「$\tau$ の端では下がりうる」とは書かれていた。しかし、事前に判定できる十分条件は書かれていなかった。原稿の Proposition 9 (i) にこの条件を明記した。
- この条件は、基準の水準で $\tau_g$ で切られる 26 環境のすべてで成り立った。$\lvert E\rvert$ の上界は一次の項の最大 5.7% だった。

## 2. 領域ごとの主張（指示 §1.2）

| 領域 | 原稿の主張（Proposition 9） | 条件 |
|---|---|---|
| I：両群が拘束（$\bar p < q$） | 原稿の式 (7)。主要項 $\zeta_1 k$、一次 $\sum n_g f_g$、剰余 $R$。端の補正の符号 | Condition 1、$\bar p < c_{11H,g}$、Theorem 2 の前提で Condition 3 を狭義、$\tau_g$ が折れ $s_g = 1 - p_g$ を避ける |
| II：一群だけが拘束（$q < \bar p < \bar p_{slack}$） | $dU/d\bar p = F^{free\prime}(\tau_L)\tau_L' \in (0, n_L\lambda_L)$。$\zeta_1 k$ は使わない | Proposition 8 の傾きの条件を狭義、$t_\infty < t_b$（逆なら L と H を入れ替える） |
| III：非拘束（$\bar p \ge \bar p_{slack}$） | $U_{\mathcal R}$ は一定（導関数は 0） | Condition 1 |
| 境界 $q$ | 左微分が右微分より大きい。差は閉形式（補遺） | 両側の条件 |
| 境界 $\bar p_{slack}$ | $C^1$ | $\tau$ が $\bar p_{slack}$ で微分可能 |
| 内部と $\tau_g$ の切替点 | $C^1$ | — |
| 動く端の点・$\tau_g$ から動く端へ移る点 | 微分可能性は**証明していない**（補遺の Remark に明記） | — |
| 例外点 $s_g(\tau_g) = 1 - p_g$ | 定理の外 | — |

### 近傍で活性集合が保たれるか

- **証明。** 前提はどれも $\bar p$ について連続な量の狭義の不等式である。また $q$、$t_b$、$t_\infty$ は $\bar p$ によらない（Lemma S6）。したがって、どの場合（内部・$\tau_g$・端）に当たるかは近傍で変わらない（補遺 Proposition 9 の証明の "Persistence"）。
- **数値。** 基準の水準の 96 環境で、$\bar p \pm \delta$（$\delta = 10^{-6}$、$10^{-5}$、$10^{-4}$、$10^{-3}$）での領域の種類を調べた。
  - $\pm 10^{-5}$（差分の刻み）では、96 環境のすべてで種類が変わらなかった。
  - $\pm 10^{-4}$ 以上で種類が変わったのは 5 環境で、次のとおりだった。
    - 内部と $\tau$ の切替：3 環境（$C^1$ なので導関数は連続）。
    - $q$ をまたぐ：e3kN 20,16。$\bar p$ は $q$ の $10^{-4}$ 以内の右にあった。
    - $\bar p_{slack}$ をまたぐ：e3kN 20,6。
  - この結果から、$h \ge 10^{-4}$ の中心差分は、$q$ の近くで折れをまたぎうる。原稿の図と本文では、片側差分を使った。

## 3. 緩和問題と実現可能な機構（指示 §1.3）

- **定義の不一致を一つ直した。**
  - 原稿 §IV の $U_{\mathcal R}$ は $p^* \le \bar p$ で定義されていた。一方、Section V・補遺・すべての設計は、閉包 $p^{\lim}$ を使う。
  - 原稿の定義を $p^{\lim} \le \bar p$ に直した。$U_{\mathcal F}$ も同じ制約で定義した。
  - 保存済みの構成機構 192 個（感度の 17 環境 × 4 水準 × M2・F）は、すべて $p^{\lim} \le \bar p$ を満たした（最大 $-9.4\times10^{-10}$）。したがって、有限の変化の挟み込み（命題 S2 (b)）の前提は、保存済みの値で満たされている。
- **原稿に載せたもの。**
  - 主張：Proposition 9 は $U_{\mathcal R}$ についての主張である。
  - $\bar p < q$ では次の 2 つ。
    - Method 3 の緩和値 $F(t_b)$ の導関数が同じ式で厳密に求まる。
    - 安全余裕の費用に事前の上界がある（動く端を除く）。
  - $\bar p \ge q$ では次の 2 つ。
    - 緩和問題の最適点は、ちょうど $k$ では実現できない（端の場合を除く）。
    - $U_{\mathcal F} < U_{\mathcal R}$ で、(ii)・(iii) は実現可能な機構について何も言わない。
- **補遺だけに載せたもの。** 有限の変化の挟み込み（命題 S2 (b)）。前提として「$M_i \in \mathcal F$ かつ $p^{\lim}(M_i) \le \bar p_i$」を明記した。
- **原稿に載せなかったもの。**
  - $dU_{\mathcal F}/d\bar p$ と、その存在。
  - 「$\bar p < q$ なら実現可能」という主張（$q$ のすぐ下で修復が必要になった例が 1 つある）。
  - 修復の損失の上界。

## 4. Phase 3.9 の記述から直した点

| # | Phase 3.9 の記述 | 問題 | 原稿での扱い |
|---|---|---|---|
| 1 | 命題 D (iii)：安全余裕の費用は「定理 A の範囲では」$\le \epsilon_m[\zeta_1 k + \sum n(f + C\chi^2)]$ | 動く端（定理 A (b')）では、正の項 $\partial_t W_{ext}\,t_f'$ が加わる。$\lvert t_f'\rvert$ は大きくなりうるので、この上界は成り立たない | 「$t^*$ が動く端にないとき」に限定した（本文・補遺 S2 (c)）。基準の水準の 96 環境に動く端の例はなく、予測の最大 $6.9\times10^{-7}$ は変わらない |
| 2 | $\zeta_1 k$ の下界が「$\tau$ の端では $O(\chi^2)\lvert\tau'\rvert$ だけ下がりうる」 | どの条件で下界が保たれるかが書かれていない | 事前の十分条件を Proposition 9 に入れた（§1） |
| 3 | 命題 D (iv)：$\bar p > q$ で $U_{\mathcal F} < U_{\mathcal R}$ | 最適点の一意性には、$\tau_g$ の場合に傾きの条件が狭義であることが要る | 補遺 S2 (d) に条件として明記した |
| 4 | 「$U_{\mathcal F}$ は $\bar p_{slack}$ より上でも増えうる」 | 示していない | 「何も排除しない」に弱めた |
| 5 | 記号 $D = 1 - \varepsilon b$ | 原稿の $D(z) = V(1,z) - V(0,z)$ と衝突する | 原稿では $1 - \varepsilon_g b_g$ をそのまま書き、補遺では $\beta$ とした |
| 6 | 「$\chi = 0$ では、空の電池からの売却の費用が $\Psi^*$ に等しい」 | $\gamma < 1$ では $\chi < 0$ で、$\chi = 0$ は極限である | 「$\chi \to 0$ の極限で $\Psi^*$ に近づく」とした（補遺 Remark に導出） |
| 7 | 原稿 §III の $U_{\mathcal R}$ を $p^*$ で定義 | §3 のとおり | $p^{\lim}$ に直した |

前回までの記録（`paper1_go_improve_stop.md`、`phase39_*`）は変更していない。外部向けの brief だけは、外部に渡す文書なので本文を直し、もとの文言を訂正履歴に残した（`paper1_external_review_brief.md` 末尾）。

## 5. 一般論とモデル固有の部分（位置づけの確認）

- **一般論から出る部分（新規性として主張しない）。** 包絡線定理、KKT の感度、活性集合が変わる点での折れ。
- **定理 1 の直接の帰結（原稿では「Theorem 1 の帰結」と明記）。**
  - 主要項 $\zeta_1 k = k\,d\sigma/d\bar p$。
  - 一次の項 $\sum n_g\,dK_g/d\bar p$。
  - 剰余 $-\sum n_g\,\partial H_g/\partial\bar p$。
- **モデル固有で、閉形式があって初めて言えること。**
  - 乗数の閉形式と符号（下界）。
  - $\gamma$ によらない剰余の上界。
  - 端の補正の符号。
  - $\bar p_{slack}$ と、$q$ での折れの大きさ。
- 原稿では「Proposition」とし、「Theorem」にはしなかった。
