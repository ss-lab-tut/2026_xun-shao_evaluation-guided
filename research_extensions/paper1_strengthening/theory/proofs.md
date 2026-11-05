# 証明

作成 2026-11-05。投稿候補原稿の Proposition 1・2、Lemma 1、Corollary 1 はそのまま使う。ここで証明するのは、それに続く新しい結果（命題 3〜5、補題 2、系 2〜4）である。番号は `new_results.md` と同じ。

## 0. 記号と前提

群 $g$ を一つ固定し、添字 $g$ を省く。$d = d_g < c_{\mathrm b}$、発電確率 $p = p_g \in (0,1)$、割引率 $\gamma = \gamma_d \in (0,1)$、価格の遷移 $P = P_Z$（$P_{zz'}$）。機構 $M \in \mathcal M$ が $z = 1$ で与える推薦確率を $(\pi_0, \pi_1) = (\pi_{g,0}, \pi_{g,1})$ とし、

$$
s = (1-p)\pi_0 + p\pi_1, \qquad a = p(1-\pi_1)
$$

とおく（原稿の Lemma 1 と同じ）。$(\pi_0, \pi_1) \in [0,1]^2$ と $(s, a)$ は 1 対 1 で、$(s,a)$ の範囲は $a \in [\max(0, p-s), \min(p, 1-s)]$（$s$ を固定したとき）。この区間の右端を $a_{\max}(s)$ と書く。$a = a_{\max}(s)$ は「y = 1 の家庭を SELL にしない（$\pi_1 = 0$）か、y = 0 の家庭をすべて SELL にする（$\pi_0 = 1$）」、すなわち y の完全優先である。

前提は原稿の (A1)〜(A5)。とくに、推薦は $x$ に依存しない（クラス $\mathcal M$ の定義）。$z = 1$ での一期の結果は、家庭から見て次の三つのどれかである。

| 事象 | 確率 | $x = 1$ の家庭 | $x = 0$ の家庭 |
|---|---|---|---|
| SELL を推薦 | $s$ | 売る（$r_{\mathrm S}(1)$）→ 空 | 売る（$r_{\mathrm S}(0)$）→ 空 |
| HOLD を推薦、$y = 1$ | $a$ | 保持 → 充電済み | 充電 → 充電済み |
| HOLD を推薦、$y = 0$ | $1-s-a$ | 保持 → 充電済み | そのまま空 |

ここで $r_{\mathrm S}(x)$ は $C = k$ での売却の報酬で、$r_{\mathrm S}(1) - r_{\mathrm S}(0) = c_{\mathrm b} - d$。HOLD の報酬は $x$ によらない。$z = 0$ では全員 HOLD で、空の家庭は確率 $p$ で充電される。$1 - s - a = (1-p)(1-\pi_0) \ge 0$ である。

推薦を守る家庭の価値を $V(x, z)$（各期の推薦を受ける前の状態の価値）とし、

$$
D(z) = V(1,z) - V(0,z), \qquad \Psi(z) = \gamma \sum_{z'} P_{zz'} D(z')
$$

と書く。$\Psi(z)$ は「価格状態 $z$ で、来期に充電済みでいることの割引価値」で、原稿の式 (temptation) の第 2 項（遵守価値）にあたる。

## 1. 命題 3（遵守価値の結合表現と単調性）

**主張。**

(a) $D(z) = (c_{\mathrm b} - d)\,\varphi(z)$。ここで $\varphi = (\varphi(0), \varphi(1))$ は次の連立方程式のただ一つの解である。

$$
\varphi(1) = s + (1-s-a)\,\gamma \sum_{z'} P_{1z'}\varphi(z'), \qquad
\varphi(0) = (1-p)\,\gamma \sum_{z'} P_{0z'}\varphi(z').
$$

$0 \le \varphi(z) \le 1$。

(b) 情報集合 $I = (x, z, y, \mathrm{rec})$ での一段逸脱の利得は

$$
\Delta(I) = c_I - \mathbf 1\{x = 1 \text{ or } y = 1\}\,\Psi(z) \quad (\mathrm{rec} = \mathrm{HOLD}),
\qquad
\Delta(I) = c_I + \mathbf 1\{x = 1 \text{ or } y = 1\}\,\Psi(z) \quad (\mathrm{rec} = \mathrm{SELL}),
$$

で、$c_I$（逸脱による今期の報酬の差）は機構によらない。

(c) $s$ を固定すると、$\varphi(0)$・$\varphi(1)$ は $a$ について非増加である。$s > 0$ かつ $P_{11} > 0$ なら $\varphi(1)$ は狭義減少する。$a$ を固定すると（両方の点が範囲内にあるとき）、$\varphi$ は $s$ について非減少で、$\varphi(1)$ は狭義増加する。$d < c_{\mathrm b}$ なので、$\Psi(0)$・$\Psi(1)$ も同じ向きに単調である。

**証明。**

(a) 充電済みで始まる家庭と空で始まる家庭を、同じ価格の経路、同じ推薦、同じ発電で動かす（推薦と発電の同時分布は $x$ によらないので、これは二つの家庭それぞれの周辺分布を変えない）。表から、両者の報酬が違うのは、$x$ がまだ違う状態で SELL が推薦された期だけで、その差は $r_{\mathrm S}(1) - r_{\mathrm S}(0) = c_{\mathrm b} - d$ である。その期の後は両者とも空になり、以後は同じに動く。$z = 1$ で HOLD・$y = 1$ のとき、および $z = 0$ で $y = 1$ のとき、両者とも充電済みになり、報酬の差なしに合流する。それ以外では $x$ が保たれる。したがって $\tau$ を合流の時刻として

$$
D(z) = (c_{\mathrm b} - d)\, E\bigl[\gamma^{\tau} \mathbf 1\{\text{SELL で合流}\} \,\big|\, z_0 = z\bigr] =: (c_{\mathrm b} - d)\varphi(z).
$$

最初の一期で場合分けすると、$\varphi$ は上の連立方程式を満たす。右辺の写像 $T$ は、係数が非負で、和が $\gamma$ 以下の線形写像に定数を足したものなので、最大値ノルムで縮小写像である。よって解はただ一つ。$\varphi$ は割引した確率なので $[0, 1]$ に入る。

(b) 原稿の Proposition 1 の証明 (i) より、逸脱した期の報酬は $(z, \mathrm{rec}, x, \text{行動})$ で決まり、その差 $c_I$ は機構によらない。来期の充電状態は、SELL なら $0$、HOLD なら $\mathbf 1\{x = 1 \text{ or } y = 1\}$ である。したがって HOLD と SELL の継続価値の差は $\mathbf 1\{x = 1 \text{ or } y = 1\}\,\gamma \sum_{z'} P_{zz'}[V(1, z') - V(0, z')] = \mathbf 1\{\cdot\}\Psi(z)$ で、推薦が HOLD なら逸脱（SELL）はこれを失い、推薦が SELL なら逸脱（HOLD）はこれを得る。

(c) $a < a'$ とし、$T_a$・$T_{a'}$ をそれぞれの写像とする。$\varphi \ge 0$ のとき、$T_{a'}\varphi \le T_a \varphi$（成分ごと）で、両者の差は $z = 1$ の成分の $(a' - a)\gamma\sum_{z'}P_{1z'}\varphi(z')$ だけである。$T$ は単調（$\varphi \le \varphi'$ なら $T\varphi \le T\varphi'$）なので、

$$
\varphi_a - \varphi_{a'} = (T_a\varphi_a - T_{a'}\varphi_a) + (T_{a'}\varphi_a - T_{a'}\varphi_{a'}).
$$

第 1 項は非負である。第 2 項は $\varphi_a - \varphi_{a'}$ に非負の係数を掛けた和で、係数の和は $\gamma$ 以下なので、$\varphi_a - \varphi_{a'} \ge 0$ が従う（第 2 項を左辺に移すと、$(I - \gamma Q)(\varphi_a - \varphi_{a'}) = (\text{非負})$ の形で、$(I - \gamma Q)^{-1}$ は非負の行列である。$Q$ は非負で、行の和は 1 以下）。$s > 0$、$P_{11} > 0$ なら $\varphi_a(1) \ge s > 0$ なので、第 1 項の $z = 1$ の成分は $(a' - a)\gamma P_{11}\varphi_a(1) > 0$ 以上になり、狭義の不等式になる。

$s < s'$（$a$ は固定）では、$T_{s'}\varphi - T_s\varphi$ の $z = 1$ の成分は $(s' - s)\bigl(1 - \gamma\sum_{z'} P_{1z'}\varphi(z')\bigr) \ge (s' - s)(1 - \gamma) > 0$ である（$\varphi \le 1$ を使う）。同じ議論で $\varphi_{s'} \ge \varphi_s$ が従い、$\varphi(1)$ は狭義に増える。$\Psi$ は $\varphi$ の非負の結合に $\gamma(c_{\mathrm b} - d) > 0$ を掛けたものである。$\square$

**解釈。** $\varphi(z)$ は「充電済みの電池が、空の電池に追いつかれる前に売れる見込み」である。y の優先を強める（$a$ を上げる）と、空の電池が高価格期に充電される機会が増えるので、充電の価値は下がる。売却の推薦を増やす（$s$ を上げる）と、充電を売る機会が増えるので、充電の価値は上がる。

## 2. 命題 4（三つの誘惑）

$\Psi_z = \Psi(z)$ と書き、次の三つの量を定める（$c$ は命題 3 (b) の切片）。

$$
h_1 = c_{(1,1,\cdot,\mathrm H)} - \Psi_1, \qquad h_0 = c_{(1,0,\cdot,\mathrm H)} - \Psi_0, \qquad \ell_1 = c_{(0,1,1,\mathrm S)} + \Psi_1 .
$$

$h_1$ は「高価格・充電済み・HOLD を推薦された家庭が売る」誘惑、$h_0$ は同じことを低価格で行う誘惑、$\ell_1$ は「高価格・空・発電あり・SELL を推薦された家庭が、売らずに充電する」誘惑である。

**主張。** $d < c_{\mathrm b}$ なら、閉包の $p^*$（すべての情報集合を含める。原稿の 'limit'）は

$$
p_g^{\lim}(s, a) = \max\{0,\ h_1,\ h_0,\ \ell_1\}.
$$

さらに

- (C1) $c_{(1,1,\cdot,\mathrm H)} - c_{(1,0,\cdot,\mathrm H)} \ge \gamma(c_{\mathrm b} - d)\,|P_{11} - P_{01}|$ なら $h_1 \ge h_0$、
- (C2) $c_{(1,1,\cdot,\mathrm H)} - c_{(0,1,1,\mathrm S)} \ge 2\gamma(c_{\mathrm b} - d)$ なら $h_1 \ge \ell_1$

が、すべての $(s, a)$ で成り立つ。(C1)・(C2) のもとで $p_g^{\lim} = \max\{0, h_1\}$ は $a$ について非減少（$s > 0$、$P_{11} > 0$ で $h_1$ は狭義増加）である。

**証明。** 命題 3 (b) の 14 個の情報集合を比べる。

- 推薦が HOLD で、$x = 0$・$y = 1$ のもの：今期の差は、充電済みの場合より $c_{\mathrm b} - d$ だけ小さい（同じ $C$ で、売るものの費用だけが違う）。継続の項は同じ $-\Psi_z$。よって $x = 1$ のものより小さい。
- 推薦が HOLD で、$x = 0$・$y = 0$ のもの：$c_{(1,z,\cdot,\mathrm H)} - (c_{\mathrm b} - d)$ で、継続の項はない。$\Psi_z \le \gamma(c_{\mathrm b} - d) < c_{\mathrm b} - d$ なので、$h_z$ より小さい。
- 推薦が HOLD で $x = 1$ のものは、$y$ によらず同じ値 $h_z$ をとる。
- 推薦が SELL（$z = 1$ だけ）で、$x = 1$ のもの：$c_{(1,1,y,\mathrm S)} + \Psi_1$。$x = 0$・$y = 1$ のもの：今期の差は $x = 1$ の場合より $c_{\mathrm b} - d$ だけ大きく（空で売らずに済む）、継続の項は同じ。$x = 0$・$y = 0$ のもの：$c_{(0,1,0,\mathrm S)} = c_{(0,1,1,\mathrm S)}$ で、継続の項はない。よって SELL の最大は $\ell_1$。

ゆえに最大は $\{h_1, h_0, \ell_1\}$ の中にある。

(C1)：$\Psi_1 - \Psi_0 = \gamma(c_{\mathrm b} - d)[(P_{10} - P_{00})\varphi(0) + (P_{11} - P_{01})\varphi(1)] = \gamma(c_{\mathrm b} - d)(P_{11} - P_{01})(\varphi(1) - \varphi(0))$。$|\varphi(1) - \varphi(0)| \le 1$ なので $|\Psi_1 - \Psi_0| \le \gamma(c_{\mathrm b} - d)|P_{11} - P_{01}|$、よって $h_1 - h_0 = (c_{(1,1,\cdot,\mathrm H)} - c_{(1,0,\cdot,\mathrm H)}) - (\Psi_1 - \Psi_0) \ge 0$。

(C2)：$h_1 - \ell_1 = c_{(1,1,\cdot,\mathrm H)} - c_{(0,1,1,\mathrm S)} - 2\Psi_1 \ge c_{(1,1,\cdot,\mathrm H)} - c_{(0,1,1,\mathrm S)} - 2\gamma(c_{\mathrm b} - d) \ge 0$。

単調性は命題 3 (c) から従う。$\square$

**凍結したモデルの定数での条件。** $\rho_1 = 2.6$、$\rho_0 = 1.0$、$\kappa = 0.15$、$\eta = 0.5$、$c_{\mathrm b} = 1.4$、$v_{\mathrm h} = 0.35$、$\gamma = 0.95$ では、

$$
c_{(1,1,\cdot,\mathrm H)} - c_{(1,0,\cdot,\mathrm H)} = (\rho_1 - \rho_0) - 2\kappa\frac{k}{N} - 2\eta\frac{k}{N^2},
$$

で、$1 \le k \le N - 1$、$N \ge 2$ のとき $1.6 - 0.3 - 0.25 = 1.05$ 以上である。$\gamma(c_{\mathrm b} - d) \le 0.95 \times 1.4 = 1.33$ なので、(C1) は $|P_{11} - P_{01}| \le 0.78$ なら成り立つ。原稿の二つの $P_Z$ ではどちらも $0.45$ である。(C2) は $k/N$ と $N$ に依存する。各環境で、切片を `src/enf.py` の `Group.c` で計算して確かめる（`experiments/e4c_three_temptations.py`、`new_results.md` の表）。

## 3. 系 2（執行の区間と閉形式）

**主張。** $s$ を固定すると、$\{a : p_g^{\lim}(s, a) \le \bar p\}$ は（空でなければ）閉区間 $[a_{\mathrm{lo}}(s, \bar p), a_{\mathrm{hi}}(s, \bar p)]$ である。$a_{\mathrm{hi}}$ は推薦が HOLD の誘惑（$h_1$、$h_0$）で、$a_{\mathrm{lo}}$ は推薦が SELL の誘惑（$\ell_1$）で決まる。$h_1$ が拘束するとき、

$$
a_{\mathrm{hi}}(s, \bar p) = 1 - s - \frac{1}{\gamma e}\Bigl(1 - \frac{e s}{\theta}\Bigr),
\qquad
\theta = \frac{c_{(1,1,\cdot,\mathrm H)} - \bar p}{\gamma (c_{\mathrm b} - d)},
\quad
e = P_{11} + P_{10}\frac{(1-p)\gamma P_{01}}{1 - (1-p)\gamma P_{00}} .
$$

**証明。** 命題 3 (b)・(c) より、推薦が HOLD の誘惑は $a$ について非減少、推薦が SELL の誘惑は非増加、継続の項のないものは定数である。非減少な関数が $\bar p$ 以下になる $a$ の集合は区間の左側、非増加な関数では右側で、三つの共通部分は区間である（関数は連続なので閉区間）。閉形式：命題 3 (a) の第 2 式から $\varphi(0) = \rho\,\varphi(1)$、$\rho = (1-p)\gamma P_{01}/(1 - (1-p)\gamma P_{00})$。よって $\sum_{z'} P_{1z'}\varphi(z') = e\,\varphi(1)$ で、第 1 式から $\varphi(1) = s/(1 - \gamma(1-s-a)e)$。$h_1 = \bar p$ は $e\varphi(1) = \theta$ と同値で、これを $a$ について解く。$\square$

## 4. 命題 5（売却の配分を固定したときの最適構造）

**主張。** 群ごとの売却の推薦確率 $(s_L, s_H)$（$n_L s_L + n_H s_H = k$）を固定する。緩和集合 $\mathcal R$ の上で $p^* \le \bar p$（閉包）のもとで $W$ を最大にする点は、両方の群で区間が空でなければ

$$
a_g^{*} = \min\{a_{\max}(s_g),\ a_{\mathrm{hi},g}(s_g, \bar p)\} \qquad (g = L, H)
$$

である。したがって、

- 群 $g$ で制約が効かないのは $p_g^{\lim}(s_g, a_{\max}(s_g)) \le \bar p$ のときに限る。そのとき y の完全優先が最適である。
- 制約が効くとき、最適な推薦は $\pi_{g,1}^{*} = 1 - a_{\mathrm{hi},g}/p_g$ で、y = 1 の家庭にも SELL を推薦する。その量は系 2 の閉形式で与えられる。
- $\bar p$ を下げると（$s$ は固定）、$a_{\mathrm{hi}}$ は下がり、$\pi_{g,1}^{*}$ は上がる。

**証明。** $W = \sum_g n_g w_g$、$p^* = \max_g p_g$（原稿の Proposition 1）なので、$s$ を固定した問題は群ごとに分かれる。原稿の Lemma 1 より $w_g$ は $a_g$ について非減少、系 2 より実行可能な $a_g$ は区間なので、区間の右端と $a_{\max}$ の小さい方が最適である。単調性は、$h_1$ が $a$ について増加し、$\bar p$ について $a_{\mathrm{hi}}$ が増加すること（$h_1 = \bar p$ の解）から従う。$\square$

**注意（主張しないこと）。** 売却の配分 $t = n_L s_L$ も最適化し直すと、$\pi_{g,1}^{*}$ は $\bar p$ について単調とは限らない（反例は `counterexamples.md` 反例 2）。

## 5. 補題 2（厚生の分解）

**主張。** $q(s, a)$ を、推薦を守る家庭の定常分布での $P(x = 1, z = 1)$ とする。$\bar z_1 = P_{01}/(P_{01} + P_{10})$（高価格期の定常確率）として

$$
w_g(s, a) = \underbrace{(1 - \bar z_1)v_{\mathrm h} + \bar z_1\bigl[s\,r_{\mathrm S}(0) + (1 - s)\,r_{\mathrm H}\bigr]}_{A_g(s)} + s\,(c_{\mathrm b} - d_g)\,q_g(s, a).
$$

$q_g$ は $(s, a, p_g, P_Z)$ だけで決まり、$d_g$ にはよらない。

**証明。** 定常分布での期待報酬を、$z = 0$（全員 HOLD）、$z = 1$ で SELL（確率 $s$、報酬 $r_{\mathrm S}(x)$）、$z = 1$ で HOLD（確率 $1 - s$）に分ける。$r_{\mathrm S}(x) = r_{\mathrm S}(0) + x(c_{\mathrm b} - d)$、推薦は $x$ によらないので、$z = 1$ での期待報酬は $s\,r_{\mathrm S}(0) + (1-s)r_{\mathrm H} + s(c_{\mathrm b} - d)P(x = 1 \mid z = 1)$。$z$ の周辺は $P_Z$ の定常分布である。$x$ の遷移（第 0 節の表）は $d$ を含まない。$\square$

原稿の Lemma 1（$w_g$ が $a$ について非減少）は、この分解では「$q_g$ が $a$ について非減少」と同じである。

## 6. 系 3（群の間の誘惑の差の恒等式）

**主張。** 二つの群が、それぞれの $(s_g, a_g)$ のもとで持つ $h_1$ の差は

$$
h_{1,L} - h_{1,H} = 2\Delta\,\bigl(1 - \gamma E_1\varphi_H\bigr) + \gamma\,(c_{\mathrm b} - d_L)\,\bigl(E_1\varphi_H - E_1\varphi_L\bigr),
\qquad E_1\varphi = P_{10}\varphi(0) + P_{11}\varphi(1).
$$

属性だけを使う機構（$\pi_{g,0} = \pi_{g,1}$。UNI と手設計の属性加重を含む）で $s_L = s_H$、$\delta_y \ge 0$ なら、第 2 項は非負である。

**証明。** $c_{(1,1,\cdot,\mathrm H)}$ は群によって $-d_g$ の項だけが違い、$d_H - d_L = 2\Delta$。$\Psi_{1,g} = \gamma(c_{\mathrm b} - d_g)E_1\varphi_g$ なので

$$
h_{1,L} - h_{1,H} = 2\Delta - \gamma(c_{\mathrm b} - d_L)E_1\varphi_L + \gamma(c_{\mathrm b} - d_H)E_1\varphi_H,
$$

で、$c_{\mathrm b} - d_H = c_{\mathrm b} - d_L - 2\Delta$ を代入すると主張の式になる。後半：$\pi_0 = \pi_1 = s$ なら $a = p(1 - s)$ で、$p_L \ge p_H$ なら $a_L \ge a_H$。また $z = 0$ の式の係数 $(1 - p)$ は $L$ の方が小さい。命題 3 (c) と同じ単調性の議論（写像 $T$ が $a$ と $(1-p)$ について単調）で $\varphi_L \le \varphi_H$。$\square$

**読み方。** 第 1 項は劣化費用の差 $\Delta$ に比例し、第 2 項は発電確率の差 $\delta_y$ を通じて $\varphi$ の差から生じる。$\Delta$ は $\varphi$ に入らない（命題 3 (a)）ので、二つの項は近似的に別々の因子に対応する。交差するのは、第 1 項の $E_1\varphi_H$（$\delta_y$ に依存）と第 2 項の係数 $c_{\mathrm b} - d_L = c_{\mathrm b} - 0.10 + \Delta$ だけである。

## 7. 系 4（手設計の許容値の下での改善の下界）

**主張。** 手設計 $\pi^h$ の $(s^h_g, a^h_g)$ を固定し、$\bar p \ge p^*(\pi^h)$ とする。

$$
U_{\mathcal R}(\bar p) \ \ge\ W(\pi^h) + \sum_g n_g\bigl[w_g(s^h_g, a_g^{+}) - w_g(s^h_g, a^h_g)\bigr],
\qquad a_g^{+} = \min\{a_{\max}(s^h_g),\ a_{\mathrm{hi},g}(s^h_g, \bar p)\}.
$$

右辺の各項は非負で、許容値に余裕のある群（$p_g(\pi^h) < \bar p$）ほど大きい。

**証明。** 命題 5 を、手設計の配分 $s^h$ で適用する。$a_g^{+} \ge a_g^h$（手設計自身が実行可能なので $a^h_g \le a_{\mathrm{hi},g}$）と Lemma 1 から各項は非負。$\square$

この下界の点が実現可能（$\mathcal F$ の点）かどうかは、この系は述べていない。実験では LP で確かめる（`reports/factor_analysis.md`）。

## 8. 命題 6（影の価格。条件つき）

**記号。** $F(t, \bar p) = \sum_g n_g\, w_g\bigl(s_g(t),\ a_g^*(s_g(t), \bar p)\bigr)$（命題 5 の、配分 $t$ を固定した最適値）、$U_{\mathcal R}(\bar p) = \max_t F(t, \bar p)$。

**仮定。** 最適な $t^*$ はただ一つで、$t$ の範囲の内点にある。各群の型（余裕・内点で拘束・角）は、$(t^*, \bar p)$ の近くで変わらない。拘束が内点で効く群では、$h_1$ が拘束し、$\partial_a h_1 \ne 0$ である（命題 3 (c) より $s > 0$、$P_{11} > 0$ で成り立つ）。

**主張。**

(i) 角の群がないとき：$\dfrac{dU_{\mathcal R}}{d\bar p} = \sum_{g:\ \text{内点で拘束}} n_g\, \dfrac{\partial_a w_g}{\partial_a p_g}\Big|_{(s_g, a_g^*)}$。

(ii) 群 $c$ が角にあるとき：$t^*(\bar p)$ は角の曲線 $\kappa(t) := p_c\bigl(s_c(t), a_{\max}(s_c(t))\bigr) = \bar p$ の上にある。$F_c(t) = n_c w_c(s_c, a_{\max}(s_c)) + n_o w_o(s_o, a^*_o(s_o, \bar p))$ として、

$$
\frac{dU_{\mathcal R}}{d\bar p} = \frac{F_c'(t^*)}{\kappa'(t^*)} + \mathbf 1\{o\ \text{が内点で拘束}\}\, n_o\,\frac{\partial_a w_o}{\partial_a p_o} .
$$

$F_c'$ は、角の群の制約が成り立つ側からの片側微分である。

**証明。** (i) 型が変わらない近くでは、内点で拘束する群の $a_g^*$ は $h_1(s_g, a) = \bar p$ の解で、陰関数定理により $\partial a_g^*/\partial \bar p = 1/\partial_a p_g$。余裕のある群は $a_g^* = a_{\max}(s_g)$ で $\bar p$ によらない。よって $F$ は $(t, \bar p)$ について滑らかで、$\partial_{\bar p} F = \sum n_g \partial_a w_g/\partial_a p_g$。$t^*$ は内点の一意な最大点なので、包絡線定理により $dU/d\bar p = \partial_{\bar p}F(t^*, \bar p)$。

(ii) 群 $c$ の実行可能性は $\kappa(t) \le \bar p$ で、角では等号。型が変わらないので、$t^*(\bar p)$ は $\kappa(t^*(\bar p)) = \bar p$ を満たし、陰関数定理により $dt^*/d\bar p = 1/\kappa'(t^*)$。$U(\bar p) = F_c(t^*(\bar p); \bar p)$ を微分すると、$t$ を通じた項 $F_c'(t^*)/\kappa'(t^*)$ と、$\bar p$ が直接入る項（他方の群が内点で拘束するときの (i) と同じ項）の和になる。$\square$

**注意。** (i) の式を角の最適解に使うと誤る（`counterexamples.md` §3）。仮定の「一意」と「型の局所的な不変性」は検証していない。型が切り替わる $\bar p$ では、$U_{\mathcal R}$ は一般に微分可能でない。

## 9. 補題 3（拘束する群では、遵守の価値は許容値だけで決まる）

（2026-11-06 に追加。Phase 3。）

**主張。** 群 $g$ の点 $(s, a)$ で、高価格・充電済み・HOLD の誘惑が許容値にちょうど等しい（$h_1(s, a) = \bar p$）とする。このとき $\varphi_g(1)$、$\varphi_g(0)$、$D_g(z)$、$\Psi_g(z)$ は $(s, a)$ によらず、$\bar p$ と群の定数（$p_g$、$d_g$、$P_Z$、$\gamma$）だけで決まる。

$$
\varphi_g(1) = \frac{c_{11H,g} - \bar p}{\gamma (c_{\mathrm b} - d_g)\, e_g},\qquad \varphi_g(0) = \rho_g\, \varphi_g(1).
$$

ここで $\rho_g = \dfrac{(1 - p_g)\gamma P_{01}}{1 - (1 - p_g)\gamma P_{00}}$、$e_g = P_{10}\rho_g + P_{11}$ である。したがって、すべての誘惑 $c_I \pm \Psi_g(z_I)$ も、この集合（拘束の軌跡）の上で一定になる。

**証明。** 命題 3 の第 2 式 $\varphi(0) = (1 - p)\gamma(P_{00}\varphi(0) + P_{01}\varphi(1))$ は $(s, a)$ を含まないので、$\varphi(0) = \rho\,\varphi(1)$ となる。$h_1 = c_{11H} - \Psi(1)$ で、$\Psi(1) = \gamma(c_{\mathrm b} - d)(P_{10}\varphi(0) + P_{11}\varphi(1)) = \gamma(c_{\mathrm b} - d)\,e\,\varphi(1)$ である。$h_1 = \bar p$ を代入すると $\varphi(1)$ が定まる。$D$ と $\Psi$ は $\varphi$ の線形関数で、$c_I$ は機構によらない。$\square$

**注意。** 系 2 の閉形式 $a_{\mathrm{hi}}$ は、この $\varphi(1)$ を $\varphi(1) = s/(1 - (1 - s - a)\gamma e)$ に代入して $a$ について解いたものである。補題 3 は、その裏の構造（軌跡の上では遵守の価値そのものが固定される）を述べている。

## 10. 命題 7（均衡配分と「両群が拘束する範囲」。条件つき）

（2026-11-06 に追加。Phase 3。）

**記号。**

- 配分 $t$ に対して $s_L(t) = t/n_L$、$s_H(t) = (k - t)/n_H$。
- y の完全優先での群の誘惑 $p_g^{\text{full}}(t) = p_g\bigl(s_g(t), a_{\max}(s_g(t))\bigr)$。
- 両群が拘束する範囲 $\mathcal B = \{t : p_L^{\text{full}}(t) > \bar p,\ p_H^{\text{full}}(t) > \bar p\}$。この範囲では、命題 5 の最適な $a_g$ はどちらの群でも $a_{\max}$ より小さい（実行可能なとき）。
- 均衡配分 $t_b$：$p_L^{\text{full}}(t_b) = p_H^{\text{full}}(t_b) =: q$ を満たす点。

**仮定。** 両群で命題 4 の (C1)・(C2) が成り立つ。したがって、どの $(s, a)$ でも $p_g = \max\{0, h_1\}$ である。

**主張。**

(i) $p_L^{\text{full}}$ は $t$ について非増加、$p_H^{\text{full}}$ は非減少である。したがって差 $B(t) = p_L^{\text{full}}(t) - p_H^{\text{full}}(t)$ は非増加で、根の集合は区間になる。

(ii) 根 $t_b$ が存在するとき、$q > \bar p$ ならば $t_b \in \mathcal B$ である。$q \le \bar p$ ならば $\mathcal B = \emptyset$ である。

**証明。**

(i) $a_{\max}(s) = \min(p, 1 - s)$ は $s$ について非増加である。命題 3 より $\varphi$ は $s$ について増加、$a$ について減少なので、$\varphi(s, a_{\max}(s))$ は $s$ について非減少になる。$\Psi(1)$ は $\varphi$ の正係数の線形関数なので、$h_1 = c_{11H} - \Psi(1)$ は $s$ について非増加になる。仮定から $p_g^{\text{full}} = \max\{0, h_1\}$ も非増加である。$s_L$ は $t$ について増加、$s_H$ は減少なので、主張が従う。

(ii) $q > \bar p$ なら、定義から $t_b \in \mathcal B$ である。$q \le \bar p$ とする。$t \le t_b$ では (i) から $p_H^{\text{full}}(t) \le p_H^{\text{full}}(t_b) = q \le \bar p$ なので、H 群は拘束しない。$t \ge t_b$ では $p_L^{\text{full}}(t) \le q \le \bar p$ なので、L 群は拘束しない。よって $\mathcal B = \emptyset$。$\square$

**含意と限界。**

- 命題 7 は、Method 2（`reports/phase3_methods.md`）が「両群が拘束する範囲が空でなければ、必ずその範囲に入る」ことを保証する。
- 範囲 $\mathcal B$ の上で厚生がほぼ一定であること（観察 7）と、最適な配分が $\mathcal B$ に入ること（観察 8）は**証明していない**。補題 3 は部分的な説明である。範囲の上では、両群の遵守の価値が $\bar p$ だけで決まり、配分を動かしても誘惑の構造は変わらない。
- 誘惑を等しくすること自体は、最適性の条件ではない。$\mathcal B = \emptyset$ の環境では、均衡配分は最適から離れる（`counterexamples.md` §8）。
