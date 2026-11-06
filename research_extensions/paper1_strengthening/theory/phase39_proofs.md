# Phase 3.9 証明：執行の水準の限界価値

作成 2026-11-07。主張の一覧と解釈は `phase39_marginal_enforcement_value.md`、数値の確認は `reports/phase39_numerical_validation.md`、反例と成り立たない場合は `phase39_counterexamples.md`。

既存の結果（`proofs.md` §0–14、投稿候補原稿の Lemma 1–4、Theorem 1–2、Propositions 6–8、補遺の Proposition S1）は、**証明済みのものとしてそのまま使う**。新しく証明するのは補題 A0–A3、定理 A、命題 B、系 C、命題 D である。候補式 $\zeta_1 k + (\text{一次}) + O(\chi^2)$ は仮定していない。下の補題 A1 で $\partial w/\partial\bar p$ を直接計算し、その結果として候補式がどの場合に成り立つかを判定している。

## 0. 記号と前提

記号は `proofs.md` §0・§11 と同じである。群 $g$ ごとに次を使う。

- $\zeta_1 = P_{01}/(P_{01}+P_{10})$
- $\varepsilon_g$、$e_g$、$\chi_g = 1 - \varepsilon_g/(\gamma e_g) < 0$
- $\Psi_g^* = c_{11H,g} - \bar p$、$\theta_g = \Psi_g^*/(\gamma(c_{\mathrm b} - d_g))$
- 軌跡 $b_g(s;\bar p) = 1/(\gamma e_g) - s/(\gamma\theta_g)$
- $D_g(s;\bar p) = 1 - \varepsilon_g b_g(s;\bar p)$
- $u_g = 1 - \varepsilon_g(1-p_g)$

$s$ の範囲は $b_{\min}(s) = \max(0, 1-p-s)$ と $b_{\max}(s) = \min(1-s, 1-p)$ で、$b \in [b_{\min}(s), b_{\max}(s)]$ である（$a \in [a_{\min}, a_{\max}]$ と同値）。

**値関数。** 執行の水準 $\bar p$ に対して次の三つを区別する。

| 記号 | 最適化の集合 | 制約 | 性質 |
|---|---|---|---|
| $U_{\mathcal R}^*(\bar p)$ | 緩和集合 $\mathcal R$（周辺確率 $\pi \in [0,1]^4$ で平均が $k$、すなわち $n_L s_L + n_H s_H = k$） | $p^{\lim}(\pi) \le \bar p$ | 最大値。本研究の定理の対象 |
| $U_{\mathcal F}^*(\bar p)$ | ちょうど $k$ で実現可能な集合 $\mathcal F \subset \mathcal R$（原稿の Proposition 2） | 同じ | 最大値。`solve_F` はその証明された最適値ではない |
| $U_{M3}(\bar p)$ | Method 3 v3 が構成し検証した一つの機構の厚生 | 設計は $\bar p - \epsilon_{\mathrm m}$（$\epsilon_{\mathrm m} = 10^{-6}$）で行い、検証は $p^* \le \bar p$ | 最適値ではない。出力がない場合もある |

- $W$ は定常の一期あたりの厚生の合計 $\sum_g n_g w_g$ で、単位は低価格期の売却価格である。$\bar p$ は逸脱一回あたりの罰則で、単位は同じである。したがって $dU/d\bar p$ の単位は「一期あたりの回数」で、$\zeta_1 k$（高価格期の期待売却台数）と同じ次元になる（§6）。
- 原稿の $U_{\mathcal R}$ は $p^*$ で書かれているが、Section 4 と全設計は閉包 $p^{\lim}$ を使う。ここでは $p^{\lim}$ で定義した値を $U_{\mathcal R}^*$ と書く。
- 包含関係から、$\mathcal F$ で証明書つきの機構が出るとき、$U_{M3} \le U_{\mathcal F}^* \le U_{\mathcal R}^*$ である。

**標準の前提 (H)。**
- (H1) 両群で条件 (C1')・(C2') が成り立つ（$\bar p$ によらない定数の不等式）。
- (H2) 両群で $0 < \bar p < c_{11H,g}$（$\Psi_g^* > 0$）。
- (H3) $d_g < c_{\mathrm b}$、$p_g \in (0,1)$、$P_{zz'} \in (0,1)$、$\gamma \in (0,1)$。

(H1) のもとで、すべての $(s, a)$ で $p_g^{\lim} = \max\{0, h_{1,g}\}$ となり、条件 (L) も成り立つ（`proofs.md` §11.4–11.5）。

## 1. 補題 A0（群の値関数）

**主張。** (H1)–(H3) のもとで、$s \in (0,1]$ を固定する。群の緩和値 $v_g(s;\bar p) := \max\{w_g(s,a) : a \in [a_{\min}(s), a_{\max}(s)],\ p_g^{\lim}(s,a) \le \bar p\}$ について、次が成り立つ。

- (a) 実行可能であることは $b_g(s;\bar p) \le b_{\max}(s)$ と同値である。実行可能なら、最適な $b$ は $b^* = \max\{b_g(s;\bar p),\ b_{\min}(s)\}$ でただ一つに決まる。
- (b) $v_g(s;\bar p) = \min\{w_g^{\mathrm{ext}}(s;\bar p),\ w_g^{\mathrm{free}}(s)\}$。ここで $w^{\mathrm{ext}}(s;\bar p) = w(s, b_g(s;\bar p))$（定理 1 の軌跡の式）、$w^{\mathrm{free}}(s) = w(s, b_{\min}(s))$ である。
- (c) **拘束する**（$b_g(s;\bar p) > b_{\min}(s)$）なら $v = w^{\mathrm{ext}}$ で、**余裕がある**（$b_g(s;\bar p) < b_{\min}(s)$）なら $v = w^{\mathrm{free}}$ で、後者は $\bar p$ によらない。

**証明。**

- (H1) より、制約は $h_1(s,a) \le \bar p$ だけである。
- $b \le 1 - p < 1$ と $\gamma e < 1$ から $1 - \gamma e b > 0$ である。このとき
  $h_1 = c_{11H} - \gamma(c_{\mathrm b} - d)e\,s/(1 - \gamma e b) \le \bar p \iff e s/(1 - \gamma e b) \ge \theta \iff b \ge b(s;\bar p)$
  が成り立つ（`proofs.md` §3 の閉形式と同じ計算）。
- $s > 0$ では、補題 4 の系より $\partial w/\partial b = -(c_{\mathrm b} - d)\zeta_1\varepsilon^2 s^2/D^2 < 0$ で、$w$ は $b$ について狭義減少する。したがって最適は、許される $b$ の最小 $\max\{b(s;\bar p), b_{\min}(s)\}$ である。
- (b) は、狭義減少から $w(s, \max\{x, y\}) = \min\{w(s,x), w(s,y)\}$ となることから従う。
- (c) は (b) から直ちに従う。$\square$

## 2. 補題 A1（拘束する群の厳密な乗数）

**主張。** $s > 0$ で、群が拘束するとする。このとき

$$
\lambda_g(s;\bar p) := \frac{\partial w_g^{\mathrm{ext}}(s;\bar p)}{\partial\bar p}
= \zeta_1\, s\,\Bigl(1 - \frac{\chi_g}{D_g(s;\bar p)}\Bigr)^2
= \zeta_1\, s\,(1 + r_g)^2,\qquad r_g := \frac{|\chi_g|}{D_g} > 0 .
$$

これは KKT 乗数 $\mu_g = (\partial w/\partial a)/(\partial h_1/\partial a)$ に等しい。また $D_g \ge u_g > 0$ で、$\lambda_g > \zeta_1 s$ である（$\chi_g \ne 0$ のとき）。

**証明。**

1. $w(s, b) = A(s) + (c_{\mathrm b} - d)\zeta_1 s\bigl(1 - \varepsilon s/(1 - \varepsilon b)\bigr)$（補題 2・補題 4）は $\bar p$ を含まない。$\bar p$ は $b(s;\bar p)$ を通じてだけ入る。
2. $b(s;\bar p) = 1/(\gamma e) - s(c_{\mathrm b} - d)/\Psi^*$ と $d\Psi^*/d\bar p = -1$ から、$\partial b/\partial\bar p = -s(c_{\mathrm b} - d)/\Psi^{*2}$ である。
3. よって
   $$\partial_{\bar p} w^{\mathrm{ext}} = \frac{\partial w}{\partial b}\frac{\partial b}{\partial\bar p} = \frac{\zeta_1(c_{\mathrm b} - d)^2\varepsilon^2 s^3}{\Psi^{*2} D^2}.$$
4. $v := \varepsilon s(c_{\mathrm b} - d)/\Psi^*$ とおく。定理 1 の証明より $D = \chi + v$ なので、上の式は $\zeta_1 s\,v^2/(\chi + v)^2 = \zeta_1 s\,(1 - \chi/D)^2$ になる。
5. KKT：$\partial h_1/\partial b = -\gamma^2(c_{\mathrm b} - d)e^2 s/(1 - \gamma e b)^2$ である。軌跡の上では $1 - \gamma e b = e s/\theta$ なので、これは $-\Psi^{*2}/((c_{\mathrm b} - d)s)$ になる。$\mu = (\partial w/\partial b)/(\partial h_1/\partial b)$ を計算すると、3 の式と一致する（$a = 1 - s - b$ なので、$a$ で微分しても比は同じ）。
6. $D \ge u$：実行可能な点では $b \le 1 - p$ なので、$D \ge 1 - \varepsilon(1-p) = u$。ここで $\varepsilon < 1$ である（`proofs.md` §11.1）。$\square$

**注。** 定理 1 の剰余 $H$ の分母と同じ $D$ が現れる。$\chi = 0$ なら $\lambda = \zeta_1 s$ が厳密に成り立つ。

## 3. 補題 A2（定理 1 による分解と、明示的な剰余の上界）

**主張。** 補題 A1 の状況で、次が成り立つ。

$$
\lambda_g = \underbrace{\zeta_1 s}_{s\,d\sigma/d\bar p}
\;+\; \underbrace{\frac{2\zeta_1\Psi_g^*|\chi_g|}{(c_{\mathrm b} - d_g)\varepsilon_g}}_{dK_g/d\bar p\ =:\ f_g}
\;+\; \underbrace{\zeta_1\chi_g^2\Bigl[\frac{2\Psi_g^*}{(c_{\mathrm b} - d_g)\varepsilon_g D_g} + \frac{s}{D_g^2}\Bigr]}_{-\partial_{\bar p}H_g\ =:\ R_g} .
$$

剰余は次の範囲にある。

$$
0 < R_g \le C_g\chi_g^2,\qquad
C_g = \zeta_1\Bigl[\frac{2\Psi_g^*}{(c_{\mathrm b} - d_g)\varepsilon_g u_g} + \frac{s}{u_g^2}\Bigr].
$$

$C_g$ は $\gamma$ によらない（$\varepsilon_g$、$u_g$、$\Psi_g^*$ は $\gamma$ を含まない）。したがって有限の $\chi$ で次の不等式が成り立つ。

$$
\zeta_1 s + f_g < \lambda_g \le \zeta_1 s + f_g + C_g\chi_g^2,
\qquad
\lambda_g \le \zeta_1 s\bigl(1 + |\chi_g|/u_g\bigr)^2 .
$$

**証明。**

1. **定理 1 の各項の $\bar p$ 依存。** $w^{\mathrm{ext}} = K + \sigma s - H$ を $s$ を固定して $\bar p$ で微分する。
   - $\sigma = \zeta_1[\bar p + r_{\mathrm{S0}}(k) - r_{\mathrm{S0}}(k+1)]$ なので $d\sigma/d\bar p = \zeta_1$。価格影響の項は $\bar p$ によらない。
   - $K = A(0) + \zeta_1\Psi^{*2}\chi/((c_{\mathrm b} - d)\varepsilon)$ なので、$dK/d\bar p = -2\zeta_1\Psi^*\chi/((c_{\mathrm b} - d)\varepsilon) = f > 0$。**$K$ は $\bar p$ の定数ではない。**
   - $\chi$、$\varepsilon$、$e$ は $\bar p$ を含まない。
   - $H = \zeta_1\Psi^{*2}\chi^2/((c_{\mathrm b} - d)\varepsilon D)$ と $\partial_{\bar p}D = -\varepsilon\,\partial_{\bar p}b = v/\Psi^*$ から、
     $$-\partial_{\bar p}H = \frac{\zeta_1\chi^2\Psi^*}{(c_{\mathrm b} - d)\varepsilon D}\Bigl(2 + \frac{v}{D}\Bigr).$$
     $v/D$ の項に $\Psi^* v/((c_{\mathrm b} - d)\varepsilon) = s$ を使うと、$R$ の式になる。
2. **補題 A1 との一致。** 補題 A1 の $\zeta_1 s(1 + r)^2$ と一致することは、次の恒等式で確かめられる。
   $$s\,r = \frac{|\chi|\Psi^*}{\varepsilon(c_{\mathrm b} - d)}(1 + r),$$
   これは $s/D = (\Psi^*/(\varepsilon(c_{\mathrm b} - d)))\cdot v/(v + \chi)$ と $v/(v + \chi) = 1 + r$ から出る。展開すると
   $2\zeta_1 s r + \zeta_1 s r^2 = f + f r + \zeta_1 s r^2$ で、$f r + \zeta_1 s r^2 = R$ である。
3. **上界。** $D \ge u$（補題 A1）を $R$ の二つの項に使う。
4. **下界。** $\lambda - \zeta_1 s = 2\zeta_1 s r + \zeta_1 s r^2 > 2\zeta_1 s r = f(1 + r) > f$。$\square$

**$\chi \to 0$ の極限と有限の $\chi$ の区別。**
- 上の不等式は、**有限の $\chi$ でそのまま成り立つ**（漸近展開ではない）。
- 「$O(\chi^2)$」は、$C_g$ が $\gamma$ によらないので、他の定数を固定して $\gamma \to 1$ としたときの一様な次数を意味する。
- ただし $\gamma$ を動かすと最適な $s$ と領域も動くので、極限の主張は「各 $\gamma$ での最適点で評価した不等式」として読む。

**一次の項の依存性。** $f_g = 2\zeta_1\gamma\theta_g|\chi_g|/\varepsilon_g$ は**一台あたり**の量で、$s$（したがって配分 $t$）によらない。依存するのは次の四つである。
- 劣化費用 $d_g$：$\theta_g$ を通じて。
- 発電確率 $p_g$：$\varepsilon_g$、$\chi_g$、$c_{11H,g}$ を通じて。
- 価格の遷移 $P$ と割引率 $\gamma$。
- $\bar p$ と $c_{11H,g}$：$\Psi^*_g$ を通じて。

符号は常に正である。

## 4. 補題 A3（実行可能な配分を動かす境界の微分）

**主張。** (H1)–(H3) のもとで、完全優先での誘惑 $h_{1,g}^{\mathrm{full}}(s) = h_{1,g}(s, a_{\max}(s))$ は、$s \ne 1 - p_g$ で微分可能で、次の閉形式を持つ。

$$
\frac{dh_1^{\mathrm{full}}}{ds} =
\begin{cases}
-\gamma(c_{\mathrm b} - d)e\,c_0/(c_0 + \gamma e s)^2, & s < 1 - p,\quad c_0 = 1 - \gamma e(1-p),\\
-\gamma(c_{\mathrm b} - d)e, & s > 1 - p,
\end{cases}
$$

どちらの場合も $< 0$ である。$\tau_L$・$\tau_H$（`proofs.md` §13）が $T$ の内部にあり、$s_g(\tau_g) \ne 1 - p_g$ なら、陰関数定理により $\bar p$ について $C^\infty$ で、

$$
\tau_L' = \frac{n_L}{dh_{1,L}^{\mathrm{full}}/ds}\Big|_{s_L(\tau_L)} < 0,
\qquad
\tau_H' = -\frac{n_H}{dh_{1,H}^{\mathrm{full}}/ds}\Big|_{s_H(\tau_H)} > 0 .
$$

$t_b$ と $q = h_1^{\mathrm{full}}(t_b)$（原稿の Proposition 6）、$t_\infty = \arg\max F_{\mathrm{free}}$（命題 11）は、$\bar p$ によらない。

**証明。**
- 完全優先では $b = b_{\min}(s)$ である。$s \le 1 - p$ なら $\varphi(1) = s/(c_0 + \gamma e s)$、$s > 1 - p$ なら $b = 0$ で $\varphi(1) = s$。これを $h_1 = c_{11H} - \gamma(c_{\mathrm b} - d)e\,\varphi(1)$ に入れて微分する。
- $s = 1 - p$ では左右の微分が $-\gamma(c_{\mathrm b} - d)e\,c_0$ と $-\gamma(c_{\mathrm b} - d)e$ で、$c_0 < 1$ なので異なる（例外点）。
- 陰関数定理は、$h_{1,L}^{\mathrm{full}}(\tau/n_L) = \bar p$ と $h_{1,H}^{\mathrm{full}}((k - \tau)/n_H) = \bar p$ に使う。
- $t_b$、$q$、$t_\infty$ を決める式（両群の完全優先の誘惑が等しいこと、$F_{\mathrm{free}}' = 0$）は $\bar p$ を含まない。$\square$

## 5. 定理 A（両群が拘束する領域）

**主張。** (H1)–(H3) と原稿の定理 2 の条件（実行可能な配分の集合が区間、$\mathcal B(\bar p) \ne \emptyset$ すなわち $\bar p < q$、$\bar{\mathcal B} \cap T \ne \emptyset$、条件 (S)）が**狭義の不等式で**成り立つとする。$t^* = \operatorname{clip}(t_{\mathrm{ext}}, \bar{\mathcal B} \cap T)$、$s_g^* = s_g(t^*)$ と書く。

(a) **内部。** $t_{\mathrm{ext}}(\bar p) \in \operatorname{int}(\mathcal B \cap T)$ なら、$U_{\mathcal R}^*$ は $\bar p$ の近傍で $C^\infty$ で、
$$
\frac{dU_{\mathcal R}^*}{d\bar p} = \zeta_1\sum_g n_g s_g^*\Bigl(1 - \frac{\chi_g}{D_g(s_g^*)}\Bigr)^2
= \zeta_1 k + \sum_g n_g f_g + \sum_g n_g R_g(s_g^*).
$$
したがって
$$
\zeta_1 k + \sum_g n_g f_g \;<\; \frac{dU_{\mathcal R}^*}{d\bar p} \;\le\; \zeta_1 k + \sum_g n_g f_g + \sum_g n_g C_g\chi_g^2 .
$$
とくに $dU_{\mathcal R}^*/d\bar p > \zeta_1 k$ である。

(b) **境界で切られる場合。** $t_{\mathrm{ext}} > \tau_L$ で $t^* = \tau_L \in \operatorname{int}T$、$s_L(\tau_L) \ne 1 - p_L$ なら、
$$
\frac{dU_{\mathcal R}^*}{d\bar p} = \zeta_1\sum_g n_g s_g^*(1 + r_g)^2 + \underbrace{\bigl(H_H'(s_H^*) - H_L'(s_L^*)\bigr)\tau_L'}_{=:\ E_{\mathrm{clip}}},
$$
で、$E_{\mathrm{clip}}$ は次の範囲にある。
$$
-|\tau_L'|\,\zeta_1\max_g\frac{\Psi_g^*\chi_g^2}{u_g^2} \;\le\; E_{\mathrm{clip}} \;<\; 0 .
$$
$t^* = \tau_H$ の場合は、$\tau_L'$ を $\tau_H'$ に置き換えた同じ式が成り立ち、やはり $E_{\mathrm{clip}} < 0$ で同じ上界を持つ。

(b') **実行可能性の端で切られる場合。** 実行可能な配分の集合 $T(\bar p)$ の端は $\bar p$ とともに動く。L の端 $t_{fL}(\bar p)$ は $b_L(s_L;\bar p) = b_{\max}(s_L)$ で、H の端 $t_{fH}(\bar p)$ も同様に決まる（補題 A0 (a)）。$t^*$ がこの端にあり、$t_{\mathrm{ext}}$ がその外側にあるとする。このとき、同じ連鎖律から
$$
\frac{dU_{\mathcal R}^*}{d\bar p} = \zeta_1\sum_g n_g s_g^*(1 + r_g)^2 + \partial_t W_{\mathrm{ext}}(t^*)\, t_f'(\bar p)
$$
が成り立つ。$t_f'$ は陰関数定理で求まり、
$$
\frac{ds}{d\bar p} = -\frac{\partial_{\bar p}(b - b_{\max})}{\partial_s(b - b_{\max})},\qquad
\partial_{\bar p}b = -\frac{s(c_{\mathrm b} - d)}{\Psi^{*2}},\qquad
\partial_s(b - b_{\max}) = -\frac{1}{\gamma\theta} - b_{\max}'(s),
$$
$t_{fL} = n_L s$、$t_{fH} = k - n_H s$ である。

符号：軌跡の上では $\Psi^* = \Psi(1) \le \gamma(c_{\mathrm b} - d)$（$\varphi \le 1$）なので、$\gamma\theta = \Psi^*/(c_{\mathrm b} - d) \le \gamma < 1$ である。$b_{\max}' \in \{0, -1\}$ なので、$\partial_s(b - b_{\max}) \le -1/\gamma + 1 < 0$。$\partial_{\bar p}(b - b_{\max}) < 0$ とあわせると $ds/d\bar p < 0$ となる。したがって $\bar p$ を上げると実行可能な集合は広がる（$t_{fL}' < 0$、$t_{fH}' > 0$）。また $t_{\mathrm{ext}}$ が外側にあるので、$\partial_t W_{\mathrm{ext}}$ は端から外へ向かう向きに正である。したがって**この項は正**で、$U' > \sum_g n_g\lambda_g > \zeta_1 k$ となる。

大きさ：$|\partial_t W_{\mathrm{ext}}| \le \zeta_1\max_g\Psi_g^*\chi_g^2/u_g^2$ は $O(\chi^2)$ だが、$|t_f'|$ は大きくなりうる。$s > p$ では $|\partial_s(b - b_{\max})| = 1/(\gamma\theta) - 1$ で、これは $1/\gamma - 1$（$\gamma = 0.95$ で 0.053）まで小さくなりうる。

この場合は投稿候補の定理 2 の「$\bar{\mathcal B} \cap T$」の端に当たる。96 環境の基準の水準では現れず、$\bar p$ を下げた走査と乱数の探索で現れた（`phase39_counterexamples.md` §3）。

(c) **内部と境界の切替点**（$t_{\mathrm{ext}} = \tau_L$ または $\tau_H$）では、$U_{\mathcal R}^*$ は微分可能で、(a) の式が成り立つ。

(d) 配分の主要部は配分によらない。(a) と (b) の右辺で、$\zeta_1 k + \sum_g n_g f_g$ は $t^*$ を含まない。配分は $O(\chi^2)$ の項（$R_g$、$E_{\mathrm{clip}}$）にしか現れない。

**証明。**

1. **近傍での表現。** 仮定は $\bar p$ について開いた条件である。
   - $\mathcal B \ne \emptyset$ は $\bar p < q$ と同値で、$q$ は $\bar p$ によらない（補題 A3）。
   - (S) と、配分の集合が区間であることは、狭義の不等式として仮定した。
   - 現れる量（$\Psi^*$、$\theta$、$t_{\mathrm{ext}}$、$\tau_g$、$w^{\mathrm{free}\,\prime}$）は $\bar p$ について連続である。
   - したがって、ある近傍 $I \ni \bar p$ のすべての $\bar p'$ で定理 2 が使え、$U_{\mathcal R}^*(\bar p') = W_{\mathrm{ext}}(t^*(\bar p'); \bar p')$ となる。
   - 「内部」か「$\tau_L$ で切られる」かという状態も、$I$ の上で変わらない（狭義の不等式）。
2. **$W_{\mathrm{ext}}$ の滑らかさ。** $W_{\mathrm{ext}}(t;\bar p) = \sum_g n_g w_g^{\mathrm{ext}}(s_g(t);\bar p)$ は、$D_g > 0$ の範囲で $(t, \bar p)$ について実解析的である。補題 A1 から $\partial_{\bar p}W_{\mathrm{ext}} = \sum_g n_g\lambda_g$。定理 1 から $\partial_t W_{\mathrm{ext}} = w_L^{\mathrm{ext}\,\prime}(s_L) - w_H^{\mathrm{ext}\,\prime}(s_H) = H_H'(s_H) - H_L'(s_L)$（$\sigma$ は共通なので消える）。
3. **(a)。** $t_{\mathrm{ext}}(\bar p)$ は一次方程式（系 1）の解で、その係数は $\bar p$ の滑らかな関数である。$W_{\mathrm{ext}}$ は狭義凹（$\chi_g \ne 0$ なら $H_g$ は狭義凸）なので、解はただ一つで、$\bar p$ について滑らかである。
   連鎖律から $U' = \partial_{\bar p}W_{\mathrm{ext}} + \partial_t W_{\mathrm{ext}}\cdot t_{\mathrm{ext}}'$。停留点では $\partial_t W_{\mathrm{ext}} = 0$ である。
   残りは $\sum_g n_g s_g^* = k$ と補題 A2 から従う。
4. **(b)。** $U(\bar p') = W_{\mathrm{ext}}(\tau_L(\bar p'); \bar p')$ に連鎖律を使い、補題 A3 の $\tau_L'$ を入れる。
   符号：$W_{\mathrm{ext}}$ は凹で、停留点 $t_{\mathrm{ext}}$ は $\tau_L$ より右にある。したがって $\partial_t W_{\mathrm{ext}}(\tau_L) > 0$ で、$\tau_L' < 0$ から $E_{\mathrm{clip}} < 0$。
   大きさ：$|H_g'| = \zeta_1\Psi_g^*\chi_g^2/D_g^2 \le \zeta_1\Psi_g^*\chi_g^2/u_g^2$。$\partial_t W_{\mathrm{ext}}$ は正の数 $|H_L'|$ から正の数 $|H_H'|$ を引いた差なので、その絶対値は二つの最大以下である。
   $\tau_H$ の場合：$t_{\mathrm{ext}} < \tau_H$ なので $\partial_t W_{\mathrm{ext}}(\tau_H) < 0$ で、$\tau_H' > 0$。
5. **(c)。** 切替点の両側で、$U$ はそれぞれ (a)・(b) の式で与えられる。切替点では $\partial_t W_{\mathrm{ext}} = 0$ なので $E_{\mathrm{clip}} = 0$ となり、左右の微分は一致する。
6. **(d)。** $f_g$ は $s$ を含まない（補題 A2）。$\square$

**最適な配分の一意性について。** 証明は $U$ の閉形式の表現に連鎖律を使ったもので、包絡線定理（Danskin の定理）の一般形を使っていない。そのため、最適解の一意性を別に仮定する必要はない。ただし、$t^*$ が一意であることは $W_{\mathrm{ext}}$ の狭義凹性から従う。また、群の中の $a_g$ の一意性は補題 A0 から従う。

## 6. 命題 B（両群が拘束する範囲が空の場合）

$q = h_1^{\mathrm{full}}(t_b)$、$t_\infty$ を補題 A3 のとおりとし、

$$
\bar p_{\mathrm{slack}} := \max_g h_{1,g}^{\mathrm{full}}\bigl(s_g(t_\infty)\bigr)
$$

とおく。これらはどれも $\bar p$ によらない閉形式の量である。

**主張。** (H1)–(H3) のもとで、次が成り立つ。

- (i) $q \le \bar p_{\mathrm{slack}}$ で、等号は $t_\infty = t_b$ のときだけである。
- (ii) **非拘束。** $\bar p \ge \bar p_{\mathrm{slack}}$ なら $U_{\mathcal R}^*(\bar p) = \max_t F_{\mathrm{free}}(t) =: U_{\mathcal R}^*(\infty)$ で、この範囲で値関数は一定である。$\bar p > \bar p_{\mathrm{slack}}$ では $dU_{\mathcal R}^*/d\bar p = 0$。$\bar p < \bar p_{\mathrm{slack}}$ では $U_{\mathcal R}^*(\bar p) < U_{\mathcal R}^*(\infty)$。
- (iii) **一群だけが拘束する。** $q < \bar p < \bar p_{\mathrm{slack}}$ とする。$t_\infty < t_b$ なら拘束する群は L で、命題 11 (c) の傾きの条件 $\sigma \ge w_H^{\mathrm{free}\,\prime}(s_H(\tau_L))$ が狭義に成り立ち、$s_L(\tau_L) \ne 1 - p_L$ なら、
  $$
  \frac{dU_{\mathcal R}^*}{d\bar p} = F_{\mathrm{free}}'(\tau_L)\,\tau_L'
  = n_L\lambda_L\bigl(s_L(\tau_L)\bigr) - |\tau_L'|\Bigl(\sigma - w_H^{\mathrm{free}\,\prime}(s_H) + |H_L'(s_L)|\Bigr),
  $$
  $$
  0 < \frac{dU_{\mathcal R}^*}{d\bar p} \le n_L\lambda_L\bigl(s_L(\tau_L)\bigr) = \zeta_1 n_L s_L(1 + r_L)^2 .
  $$
  $t_\infty > t_b$ なら、L と H を入れ替えた同じ式が成り立つ。
- (iv) **境界。**
  - $\bar p \uparrow \bar p_{\mathrm{slack}}$ では $dU/d\bar p \to 0$ で、$U$ は $\bar p_{\mathrm{slack}}$ で $C^1$ である（$\tau$ が $\bar p_{\mathrm{slack}}$ で微分可能なとき）。
  - $\bar p = q$（$\mathcal B$ が消える点）では、一般に $U$ は微分不能で、左微分は右微分以上である。差（$t_\infty < t_b$ の場合）は
    $$
    U'(q^-) - U'(q^+) = \bigl(w_H^{\mathrm{ext}\,\prime} - w_H^{\mathrm{free}\,\prime}\bigr)\big|_{s_H(t_b)}\,(\tau_H' - \tau_L') \ \ge\ 0 .
    $$
    これは $q$ の左側で定理 A (b) が $\tau_L$ で切られる場合である。左側が $\tau_H$ で切られる場合は、差は $(w_L^{\mathrm{ext}\,\prime} - w_H^{\mathrm{free}\,\prime})\big|_{t_b}(\tau_H' - \tau_L')$ になり、命題 11 (c) の傾きの条件からやはり $\ge 0$ である。どちらの場合も、拘束をやめた群 H の乗数 $n_H\lambda_H$ が消えることに相当する。

**証明。**

- **(i)。** $h_{1,L}^{\mathrm{full}}(s_L(t))$ は $t$ について狭義減少し、$h_{1,H}^{\mathrm{full}}(s_H(t))$ は狭義増加する（補題 A3）。したがって $\max_g h_{1,g}^{\mathrm{full}}(s_g(t))$ は $t = t_b$ で最小値 $q$ をとり、他の点ではそれより大きい。
- **(ii)。**
  - 原稿の Lemma 1（$w$ は $a$ について非減少）から、すべての実行可能な $t$ で $F(t) \le F_{\mathrm{free}}(t)$（命題 11 (a)）。
  - $\bar p \ge \bar p_{\mathrm{slack}}$ なら、$t_\infty$ で両群の完全優先が実行可能なので、$U = F_{\mathrm{free}}(t_\infty)$。
  - 逆向き：$F_{\mathrm{free}}$ は狭義凹である。$w^{\mathrm{free}}$ は二つの区間でそれぞれ狭義凹（$\varepsilon > 0$）で、$s = 1 - p$ で傾きが下に跳ぶ。したがって $t_\infty$ はただ一つである。
  - $\bar p < \bar p_{\mathrm{slack}}$ のとき、$t_\infty$ ではある群が拘束するので、補題 A0 の狭義減少から $F(t_\infty) < F_{\mathrm{free}}(t_\infty)$。他の $t$ では $F(t) \le F_{\mathrm{free}}(t) < F_{\mathrm{free}}(t_\infty)$。
  - 実行可能な $t$ の集合はコンパクトで、$F$ は上半連続なので、最大値は達成され、$U < U(\infty)$ となる。
- **(iii)。**
  - 命題 11 (c) により $U(\bar p') = F(\tau_L(\bar p')) = F_{\mathrm{free}}(\tau_L(\bar p'))$ である。$\tau_L$ では L は完全優先かつ軌跡の上にあり、H には余裕がある。
  - 仮定は開いた条件なので、この表現は近傍で成り立つ。連鎖律を使う。
  - 第 2 の表現：恒等式 $w_L^{\mathrm{ext}}(s_L(\tau_L(\bar p));\bar p) = w_L^{\mathrm{free}}(s_L(\tau_L(\bar p)))$ を $\bar p$ で微分すると、$n_L\lambda_L = (w_L^{\mathrm{free}\,\prime} - w_L^{\mathrm{ext}\,\prime})\tau_L'$ が得られる。これを $F_{\mathrm{free}}' = w_L^{\mathrm{free}\,\prime} - w_H^{\mathrm{free}\,\prime}$ に代入し、$w_L^{\mathrm{ext}\,\prime} = \sigma - H_L'$ を使う。
  - 符号：$t_\infty < \tau_L$ と凹性から $F_{\mathrm{free}}'(\tau_L) < 0$ で、$\tau_L' < 0$ なので $U' > 0$。第 2 の表現の括弧は、傾きの条件と $H_L' < 0$ から正なので、$U' \le n_L\lambda_L$。
- **(iv)。**
  - $\bar p \to \bar p_{\mathrm{slack}}$ では $\tau_L \to t_\infty$ で、$F_{\mathrm{free}}'(t_\infty) = 0$。
  - $\bar p = q$ では $\tau_L = \tau_H = t_b$ で、両群が完全優先かつ軌跡の上にある。
    - 左側（定理 A (b)、$\tau_L$ で切られる場合）では $U'(q^-) = n_L\lambda_L + n_H\lambda_H + (w_L^{\mathrm{ext}\,\prime} - w_H^{\mathrm{ext}\,\prime})\tau_L'$。
    - 右側では $U'(q^+) = n_L\lambda_L + (w_L^{\mathrm{ext}\,\prime} - w_H^{\mathrm{free}\,\prime})\tau_L'$。
    - 差は $n_H\lambda_H + (w_H^{\mathrm{free}\,\prime} - w_H^{\mathrm{ext}\,\prime})\tau_L'$ で、H の恒等式から $n_H\lambda_H = (w_H^{\mathrm{ext}\,\prime} - w_H^{\mathrm{free}\,\prime})\tau_H'$ なので、主張の式になる。
    - 符号：H は $s_H < s_H(t_b)$ で拘束し、そこでは $w_H^{\mathrm{ext}} < w_H^{\mathrm{free}}$ で、$s_H(t_b)$ で等しい。したがって $(w_H^{\mathrm{ext}} - w_H^{\mathrm{free}})' \ge 0$ で、$\tau_H' - \tau_L' > 0$。
    - 左側が $\tau_H$ で切られる場合：$U'(q^-) = n_L\lambda_L + n_H\lambda_H + (w_L^{\mathrm{ext}\,\prime} - w_H^{\mathrm{ext}\,\prime})\tau_H'$ で、同じ恒等式を使うと、差は $(w_L^{\mathrm{ext}\,\prime} - w_H^{\mathrm{free}\,\prime})(\tau_H' - \tau_L')$ になる。$w_L^{\mathrm{ext}\,\prime} = \sigma + |H_L'| \ge w_H^{\mathrm{free}\,\prime}$（傾きの条件）から $\ge 0$。$\square$

## 7. 系 C（執行の水準に沿った値関数の地図）

**主張。** (H1)–(H3) と、各範囲で使う傾きの条件（定理 2 の (S)、命題 11 (c)）が成り立つとする。$q$ と $\bar p_{\mathrm{slack}}$ は環境から事前に計算できる（補題 A3、命題 B）。$\bar p$ が大きくなるにつれて、領域は次の順に並ぶ。

| 範囲 | 拘束する群 | $dU_{\mathcal R}^*/d\bar p$ |
|---|---|---|
| $\bar p < q$ | 両群 | $\zeta_1 k + \sum_g n_g f_g + O(\chi^2)$。内部と実行可能性の端では $> \zeta_1 k$。$\tau$ の端では $O(\chi^2)\cdot|\tau'|$ だけ下がる |
| $q < \bar p < \bar p_{\mathrm{slack}}$ | $t_\infty$ の側の一群（$\bar p$ によらない） | $0 < \cdot \le \zeta_1 n_g s_g(1 + r_g)^2$ で、$\bar p_{\mathrm{slack}}$ に近づくと 0 に近づく |
| $\bar p > \bar p_{\mathrm{slack}}$ | なし | $0$ |

さらに、次が成り立つ。

- $U_{\mathcal R}^*$ は連続で非減少である。
- 次の二つの点でも微分可能とは限らない：$t^*$ が $\tau$ の端から実行可能性の端へ移る点、$t_{\mathrm{ext}}$ が端に達する点。後者は $C^1$ である（$\partial_t W_{\mathrm{ext}} = 0$ だから）。前者は数値の走査では折れが見えなかった（`reports/phase39_numerical_validation.md` §4）が、一般には証明していない。
- 微分不能になりうるのは、上の点を除けば次の点だけである。
  - $\bar p = q$：左微分が右微分より大きい凹の折れ。
  - $s_g(\tau_g) = 1 - p_g$ となる例外点。
  - 条件が崩れる点。
- 内部と境界の切替点、および $\bar p_{\mathrm{slack}}$ では $C^1$ である。
- 有限の変化は、$U_{\mathcal R}^*(\bar p_2) - U_{\mathcal R}^*(\bar p_1) = \int_{\bar p_1}^{\bar p_2} U'(x)\,dx$（$U$ は区分的に $C^1$ で連続）。
- **執行の総費用**は $U_{\mathcal R}^*(\infty) - U_{\mathcal R}^*(\bar p) = \int_{\bar p}^{\bar p_{\mathrm{slack}}} U'(x)\,dx$ である。

**証明。**
- 定理 A と命題 B を、$q$ と $\bar p_{\mathrm{slack}}$ の順序（命題 B (i)）に従って並べる。
- 連続性：切替点の両側の閉形式の値が一致する。$q$ では $W_{\mathrm{ext}}(t_b) = F_{\mathrm{free}}(t_b)$（両群とも角かつ軌跡の上）。$\bar p_{\mathrm{slack}}$ では $F_{\mathrm{free}}(\tau(\bar p_{\mathrm{slack}})) = F_{\mathrm{free}}(t_\infty)$。
- 非減少：実行可能な集合が $\bar p$ とともに大きくなる。$\square$

**注（条件が崩れる場合）。** (S) が崩れて、最適な配分が一群だけが拘束する領域の内部に来ることがありうる。その場合でも、最適点が一意で、その近くで $F$ が $C^2$ かつ $F'' < 0$ なら、陰関数定理と包絡線の議論から $U' = \zeta_1 n_g s_g(1 + r_g)^2$（拘束する群 $g$ だけ）が成り立つ。

**主張の一般形：** 拘束する群の期待売却台数だけが数えられる。今回の小規模な探索では、この場合の例は見つからなかった（`phase39_counterexamples.md`）。

## 8. 命題 D（実現可能な集合と Method 3 への移行）

**主張。**

- (i) **Method 3 の緩和値。** $\bar p < q$ のとき、均衡配分 $t_b$ は $\mathcal B$ に属し、$\bar p$ によらない。そのため、その緩和値 $F(t_b;\bar p)$ は**包絡線を使わずに**正確に微分できる。
  $$
  \frac{d}{d\bar p}F(t_b;\bar p) = \zeta_1\sum_g n_g s_g(t_b)(1 + r_g)^2 = \zeta_1 k + \sum_g n_g f_g + \sum_g n_g R_g(s_g(t_b)) .
  $$
  $dU_{\mathcal R}^*/d\bar p$ との差は、$\sum_g n_g[R_g(s_g(t_b)) - R_g(s_g^*)]$（と $E_{\mathrm{clip}}$）だけで、$O(\chi^2)$ である。
- (ii) **有限の変化の挟み込み。** $\bar p_1 < \bar p_2$ とし、各 $\bar p_i$ で証明書つきの機構の厚生 $W_i$ があるとする。このとき
  $$
  W_2 - U_{\mathcal R}^*(\bar p_1) \;\le\; U_{\mathcal F}^*(\bar p_2) - U_{\mathcal F}^*(\bar p_1) \;\le\; U_{\mathcal R}^*(\bar p_2) - W_1 .
  $$
  両端と $U_{\mathcal R}^*$ の差 $\delta_i = U_{\mathcal R}^*(\bar p_i) - W_i$ が小さければ、$U_{\mathcal F}^*$ の有限の変化は、緩和値の変化から $\delta_1 + \delta_2$ 以内にある。
- (iii) **安全余裕の費用。** Method 3 は $\bar p - \epsilon_{\mathrm m}$ で設計する。定理 A の範囲では、安全余裕の費用は
  $$
  U_{\mathcal R}^*(\bar p) - U_{\mathcal R}^*(\bar p - \epsilon_{\mathrm m}) = \epsilon_{\mathrm m}\,U'(\xi),\quad \xi \in (\bar p - \epsilon_{\mathrm m}, \bar p),
  $$
  で、事前に $\le \epsilon_{\mathrm m}\bigl[\zeta_1 k + \sum_g n_g(f_g + C_g\chi_g^2)\bigr]$ と抑えられる。これは原稿の系 1 の移行で「測定した項」とされていた二つのうちの一つで、閉形式の上界を持つことになる。
- (iv) **$\mathcal B$ が空の場合は移らない。**
  - $\bar p > q$ では、緩和問題の最適点は両群を完全優先に置く。一方の群は角かつ軌跡の上、他方は余裕のある完全優先である。
  - 補遺の Proposition S1 により、この点はちょうど $k$ で実現できない（$\pi_{g,0} = 1$ で $n_g = k$ の端の場合を除く）。
  - 最適点はただ一つ（命題 B (ii) の証明）で、$\mathcal F$ の実行可能な部分はコンパクトなので、$U_{\mathcal F}^* < U_{\mathcal R}^*$ となる。
  - したがって、命題 B の導関数（とくに $\bar p > \bar p_{\mathrm{slack}}$ で 0）は、**実現可能な機構の限界価値ではない**。$U_{\mathcal F}^*$ は $\bar p_{\mathrm{slack}}$ より上でも増えうる。

**証明。**
- (i)：$t_b$ を固定して補題 A1 を両群に使う。$t_b$ が $\bar p$ によらないことは補題 A3 による。
- (ii)：$W_i \le U_{\mathcal F}^*(\bar p_i) \le U_{\mathcal R}^*(\bar p_i)$。
- (iii)：平均値の定理と定理 A。
- (iv)：本文のとおり。$\square$

**移らないもの。**
- $dU_{\mathcal F}^*/d\bar p$ そのもの（微分可能かも含めて）は示していない。
- $\mathcal B \ne \emptyset$ の場合でも、$U_{\mathcal F}^* = U_{\mathcal R}^*$ は LP の許容誤差（$\delta^*_{\mathrm{LP}} \le 10^{-7}$）の範囲での数値の判定にすぎない。
- 修復が必要な場合の損失の上界はない。

## 9. 一般論から出る部分と、このモデルに固有の部分

| 結果 | 由来 |
|---|---|
| $U$ は非減少。非拘束なら $U' = 0$。滑らかな内部の最適点では $U' = \sum$ 乗数。活性な制約が変わる点で折れる | 一般の感度解析（包絡線定理、KKT、Danskin） |
| 乗数の閉形式 $\lambda_g = \zeta_1 s_g(1 - \chi_g/D_g)^2$（補題 A1） | 本モデル：定理 1 の軌跡と補題 3（二値の状態での割引あり・なしの結合の双対性） |
| 主要項 $\zeta_1 k$ が群・配分によらないこと。$\zeta_1 k$ が厳密な下界になること（定理 A (a)） | 上の閉形式と、ちょうど $k$ の制約 $\sum_g n_g s_g = k$ |
| 一次の項 $\sum_g n_g f_g$ が配分によらないこと（定理 A (d)）。剰余の $\gamma$ によらない上界（補題 A2） | 上の閉形式と、定理 1 の $K$ の形 |
| 領域の閾値 $q$、$\bar p_{\mathrm{slack}}$ が事前に計算でき、$\bar p$ によらないこと（命題 B） | 本モデル：完全優先の誘惑の単調性と閉形式（補題 A3） |
| $q$ での凹の折れの大きさ（命題 B (iv)） | 一般の構造（min の折れ）に、本モデルの閉形式を入れたもの |
| 安全余裕の費用の事前の上界（命題 D (iii)） | 定理 A の帰結 |
