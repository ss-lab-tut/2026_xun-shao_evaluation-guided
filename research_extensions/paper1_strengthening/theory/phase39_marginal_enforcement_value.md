# Phase 3.9：執行の水準の限界価値（主要な結果）

作成 2026-11-07。ブランチ `paper1-scientific-strengthening-2026-11`（開始時のコミット `e632fab`）。

| 内容 | 文書 |
|---|---|
| 証明 | `phase39_proofs.md` |
| 成り立たない場合と注意 | `phase39_counterexamples.md` |
| 数値の確認 | `../reports/phase39_numerical_validation.md`（スクリプト `../experiments/phase39_derivative_validation.py`、結果 `../experiments/results/phase39_derivative_validation.json`） |
| 閉形式の実装 | `../src/enforcement_value.py`（新規） |

**投稿候補の原稿（`journal_candidate/main.tex`・`supplement.tex`）は変更していない。**

## 1. 何を微分するか

| 値関数 | 定義 | この研究での扱い |
|---|---|---|
| $U_{\mathcal R}^*(\bar p)$ | 緩和集合 $\mathcal R$ で、$p^{\lim} \le \bar p$ のもとでの $W$ の最大 | **定理の対象**。導関数を厳密に求めた |
| $U_{\mathcal F}^*(\bar p)$ | ちょうど $k$ で実現可能な $\mathcal F$ での最大 | 有限の変化を挟む不等式だけ（命題 D）。導関数は示していない |
| $U_{M3}(\bar p)$ | Method 3 v3 が構成・検証した機構の厚生 | 最適値ではない。緩和値の導関数（命題 D (i)）と、保存済みの構成値との比較だけ |

- $W$ は一期あたりの定常の厚生の合計で、$\bar p$ は逸脱一回あたりの罰則である。どちらも単位は低価格期の売却価格である。
- したがって $dU/d\bar p$ は**一期あたりの回数**の次元を持ち、罰金の収入でも現金の収益でもない（遵守のもとでは罰則は支払われない）。
- $dU_{\mathcal R}^*/d\bar p$ を実際の機構の限界価値と同一視しない。§4 で、移る場合と移らない場合を分ける。

## 2. 主要な式

拘束する群の一台あたりの乗数（補題 A1）は次のとおりである。

$$
\lambda_g = \zeta_1\, s_g\Bigl(1 - \frac{\chi_g}{1 - \varepsilon_g b_g}\Bigr)^2,
$$

- これは厳密な式で、KKT 乗数に等しい。
- $1 - \varepsilon_g b_g$ は定理 1 の剰余 $H_g$ の分母と同じである。
- $\chi_g < 0$ なので $\lambda_g > \zeta_1 s_g$ である。

**定理 A（両群が拘束する領域、$\bar p < q$）。** 定理 2 の条件が狭義に成り立ち、最適な配分 $t^*$ が $\mathcal B \cap T$ の内部にあるとき、

$$
\frac{dU_{\mathcal R}^*}{d\bar p}
= \zeta_1\sum_g n_g s_g^*\Bigl(1 - \frac{\chi_g}{1 - \varepsilon_g b_g^*}\Bigr)^2
= \underbrace{\zeta_1 k}_{k\,d\sigma/d\bar p}
+ \underbrace{\sum_g n_g\frac{2\zeta_1\Psi_g^*|\chi_g|}{(c_{\mathrm b} - d_g)\varepsilon_g}}_{\sum_g n_g\,dK_g/d\bar p}
+ \underbrace{\sum_g n_g R_g}_{-\sum_g n_g\,\partial_{\bar p}H_g} ,
$$

$$
0 < R_g \le \zeta_1\chi_g^2\Bigl[\frac{2\Psi_g^*}{(c_{\mathrm b} - d_g)\varepsilon_g u_g} + \frac{s_g}{u_g^2}\Bigr],
\qquad u_g = 1 - \varepsilon_g(1 - p_g).
$$

- 有限の $\chi$ で、$\zeta_1 k + \sum_g n_g f_g < dU/d\bar p \le \zeta_1 k + \sum_g n_g(f_g + C_g\chi_g^2)$ が成り立つ。上界の定数 $C_g$ は $\gamma$ によらない。
- 主要項 $\zeta_1 k$ と一次の項 $\sum_g n_g f_g$ は、**配分 $t$ によらない**。配分は $O(\chi^2)$ の項にしか入らない。

$t^*$ が境界で切られる場合は、次の項が加わる（定理 A (b)・(b')）。

| 切られる位置 | 加わる項 | 符号 |
|---|---|---|
| 拘束の境界 $\tau_L$ または $\tau_H$ | $\partial_t W_{\mathrm{ext}}\cdot\tau'$（$O(\chi^2)\cdot|\tau'|$） | 負 |
| 実行可能性の端 $t_f$ | $\partial_t W_{\mathrm{ext}}\cdot t_f'$ | 正 |

内部と境界の切替点では $C^1$ である。

**命題 B（$\mathcal B = \emptyset$、$\bar p \ge q$）。**

- $q < \bar p < \bar p_{\mathrm{slack}}$：拘束するのは一群（$t_\infty$ の側）だけで、
  $$0 < dU/d\bar p = F_{\mathrm{free}}'(\tau)\,\tau' \le \zeta_1 n_g s_g(1 + r_g)^2 .$$
  **$\zeta_1 k$ は現れない。**
- $\bar p \ge \bar p_{\mathrm{slack}}$：$U$ は一定で、導関数は 0。
- $\bar p = q$：一般に凹の折れで、左微分が右微分より大きい。$\bar p_{\mathrm{slack}}$ では $C^1$（導関数は連続に 0 に近づく）。

**系 C（執行の水準に沿った値関数の地図）。** 二つの閾値は環境から事前に計算でき、$\bar p$ によらない。

- $q = h_1^{\mathrm{full}}(t_b)$：原稿の Proposition 6 の事前判定の量。
- $\bar p_{\mathrm{slack}} = \max_g h_{1,g}^{\mathrm{full}}(s_g(t_\infty))$：新しい量。

常に $q \le \bar p_{\mathrm{slack}}$ で、値関数は次の三つの領域に分かれる。

| 領域 | $dU_{\mathcal R}^*/d\bar p$ |
|---|---|
| $\bar p < q$ | $\approx \zeta_1 k(1 + O(\chi))$ |
| $q < \bar p < \bar p_{\mathrm{slack}}$ | 一群の分だけで、0 へ減る |
| $\bar p > \bar p_{\mathrm{slack}}$ | $0$ |

## 3. 成立条件（パラメータから判定できる形）

| 条件 | 判定 | $\bar p$ 依存 |
|---|---|---|
| (C1')・(C2')（両群） | 定数の不等式 | なし |
| $\bar p < c_{11H,g}$ | 比較 | あり |
| $\mathcal B \ne \emptyset$ | $\bar p < q$ | 閾値 $q$ は $\bar p$ によらない |
| 定理 2 の (S)、命題 11 (c) の傾きの条件 | 閉形式の傾きの比較 | あり（各 $\bar p$ で一回の比較） |
| $t^*$ が内部か、どの端で切られるか | $t_{\mathrm{ext}}$、$\tau_g$、$t_f$ の閉形式の比較 | あり |
| 一群だけが拘束する場合に、どちらの群が拘束するか | $t_\infty < t_b$ なら L | なし |
| 例外点 | $s_g(\tau_g) = 1 - p_g$（完全優先の誘惑の折れ） | — |

- 確認した範囲では、条件の失敗は一つもなかった。基準の水準の 96 環境、7 環境の $\bar p$ の走査、乱数の 60 環境 × 10 水準で、(C1')・(C2')・(L)・(S) はすべて成り立った。
- (S) が崩れる場合は、本研究の定理の外である。その場合の一般形（拘束する群だけを数える）は、条件つきで注記した（証明の §7）。

## 4. 実現可能性への移行

- **$\bar p < q$。** 均衡配分 $t_b$ は $\bar p$ によらない。そのため Method 3 の緩和値 $F(t_b;\bar p)$ の導関数は、包絡線を使わずに同じ式で厳密に求まる（命題 D (i)）。$dU_{\mathcal R}^*/d\bar p$ との差は $O(\chi^2)$ で、実測は最大 $9\times10^{-4}$（相対）だった。
  - 保存済みの構成済みの機構（`p3_compare_sens` の M2）は、$\bar p < q$ の 61 水準のうち 60 水準で修復なしに作られた（例外の 1 例は下記）。緩和値との差は、手設計の厚生に対して $7\times10^{-6}$ 以下だった。
  - 有限の変化は、命題 D (ii) の挟み込みで $U_{\mathcal F}^*$ に移る。
  - 導関数そのものは移していない。
- **$\bar p > q$。** 緩和問題の最適点は両群を完全優先に置くので、補遺の Proposition S1 によりちょうど $k$ では実現できない。したがって $U_{\mathcal F}^* < U_{\mathcal R}^*$ となる。
  - 命題 B の導関数（$\bar p_{\mathrm{slack}}$ より上で 0 になることを含む）は、**実現可能な機構については主張しない**。
  - 保存済みの値では、$q$ を超えた水準の M2 は 7 例のすべてで修復が必要で、緩和値との差は $10^{-4}$ の桁だった。
  - $q$ のすぐ下（差 $7\times10^{-4}$）の 1 例でも、修復が必要だった。
- **安全余裕の費用。** 原稿の系 1 の移行で「測定した項」とされていた $U_{\mathcal R}(\bar p) - U_{\mathcal R}(\bar p - \epsilon_{\mathrm m})$ は、定理 A により事前に $\epsilon_{\mathrm m}\,dU/d\bar p$ と評価できる（命題 D (iii)）。予測の最大は $6.9\times10^{-7}$（相対）で、原稿の実測「$7\times10^{-7}$ 以下」と合う。

## 5. 定理 1 との関係

- 主要項 $\zeta_1 k$ は、**定理 1 の共通の傾き $\sigma$ が $\bar p$ を係数 $\zeta_1$ で含むこと**（$d\sigma/d\bar p = \zeta_1$）と、$\sum_g n_g s_g = k$ から出る。
- 一次の項は、定理 1 の定数項 $K_g$ の $\bar p$ 依存（$dK_g/d\bar p$）である。**$K$ は $\bar p$ の定数ではない。**
- 剰余は $H_g$ の $\bar p$ 依存である。
- したがって定理 A (a) は、定理 1 と、$\bar p$ についての連鎖律・包絡線の議論から導かれる。定理 1 が書いていない新しい内容は次の四つである。
  1. 乗数の厳密な閉形式と、その符号（$\zeta_1 k$ が厳密な下界）。
  2. 剰余の $\gamma$ によらない上界。
  3. 境界と実行可能性の端での補正項と、その符号。
  4. $\mathcal B = \emptyset$ の領域の式と、二つの閾値による値関数の地図。

## 6. 予備計算からの訂正

前回（`paper1_go_improve_stop.md`、`paper1_external_review_brief.md`）の Candidate A の記述には、次の誤りと不正確さがあった。

1. **「包絡線の値と有限差分の差は相対 $2\times10^{-4}$」。** 「包絡線の値」は、固定した $t$ での $W_{\mathrm{ext}}$ の**前進差分**（$h = 10^{-4}$）で、解析的な値ではなかった。今回の厳密な式と中心差分は、相対 $5\times10^{-11}$ で一致した。$2\times10^{-4}$ は、前進差分の打ち切り誤差の大きさである。
2. **「罰則の上限を 1 単位緩める価値は、およそ高価格期の売却台数で、群の違いには一次で依存しない」。** 不正確である。
   - 一次の項 $\sum_g n_g f_g$ は、群の劣化費用・発電確率（$\theta_g$、$\varepsilon_g$、$\chi_g$ を通じて）に依存する。
   - 依存しないのは**配分**であって、群の性質ではない。
   - 群・配分の両方によらないのは、主要項 $\zeta_1 k$ だけである。
3. **一般に $\zeta_1 k$ が主要項であるかのような書き方。** $\zeta_1 k$ は $\bar p < q$ の領域でだけ主要項である。$\mathcal B = \emptyset$ の 14 環境（基準の水準）では、導関数は $\zeta_1 k$ の 0〜34% だった。
