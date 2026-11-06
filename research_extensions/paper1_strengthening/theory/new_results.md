# 新しい結果の一覧

作成 2026-11-05。原稿の Proposition 1・2、Lemma 1、Corollary 1 に続くもの。証明は `proofs.md`、反例は `counterexamples.md`、前提は `assumptions_and_scope.md`。数値の出典は `experiments/results/` のファイル（キーを併記）。

各結果の種類：

- **証明**：一般の証明がある。
- **条件つき**：明示した条件のもとで証明がある。
- **観察**：数値で確かめただけで、証明はない。
- **反例**：成り立たないことを示した。

## 理論

| # | 内容 | 種類 | 数値による確認 |
|---|---|---|---|
| 命題 3 | 遵守価値の結合表現：$V(1,z) - V(0,z) = (c_{\mathrm b} - d_g)\varphi_g(z)$。$\varphi$ は 2 元の連立一次方程式の解。すべての逸脱利得は $c_I \pm \Psi(z)$ の形で、$c_I$ は機構によらない。$\varphi$ は $a$ について減少、$s$ について増加 | 証明 | 独立な評価器 `jr_core.der_eval` と 1e-14 で一致（`src/enf.py` の照合）。単調性は 400 環境で違反 0（`e4_theory_checks.json` の `P3_checks`） |
| 命題 4 | 三つの誘惑：$p_g^{\lim} = \max\{0, h_1, h_0, \ell_1\}$。(C1) のもとで $h_1 \ge h_0$、(C2) のもとで $h_1 \ge \ell_1$ | 前半は証明、後半は条件つき | 5 万点で差 0。乱数の環境で $h_1$ が最大の点 99.85%、$\ell_1$ 0.15%、$h_0$ 0（`e4c_three_temptations.json`） |
| 系 2 | $s$ を固定すると、許容値を満たす $a$ は区間。$h_1$ が拘束するときの右端の閉形式 | 証明 | 区間でない例 0、閉形式の誤差 5e-13（`P3_checks`） |
| 命題 5 | 売却の配分を固定した緩和問題の最適点は $a_g^* = \min\{a_{\max}, a_{\mathrm{hi},g}\}$。制約が効く群では y = 1 の家庭にも SELL を推薦し、その量は閉形式 | 証明 | `solve_R` と総当たりの比較で、`solve_R` が下回った例 0（60 環境、`P4_bruteforce`） |
| 補題 2 | 厚生の分解 $w_g = A_g(s) + s(c_{\mathrm b} - d_g)\,q_g(s,a)$。$q_g$ は $d_g$ によらない | 証明 | 誤差 4e-16（`e4e_welfare_identity_and_fixed_split.json`） |
| 系 3 | 群の間の誘惑の差の恒等式（$\Delta$ の項と $\varphi$ の差の項） | 証明 | 誤差 9e-16（`e4c_three_temptations.json`） |
| 系 4 | 手設計の配分を固定したときの改善の下界（拘束しない群の余裕を使う） | 証明（$\mathcal R$ の上） | 202 環境のうち 200 で、その点は LP で実現可能（`e4e_*.json`） |
| 命題 6 | 影の価格：最適な配分 $t^*$ が一意で、最適解の型が近くで変わらないとき、(i) 両群が内点で拘束するか一方に余裕があるなら $dU_{\mathcal R}/d\bar p = \sum_{g\ \text{内点}} n_g\,\partial_a w_g/\partial_a p_g$、(ii) ある群 $c$ が角（完全優先でちょうど許容値）なら、角の曲線 $p_c(s_c(t), a_{\max}(s_c(t))) = \bar p$ に沿った微分（`counterexamples.md` §3 の式） | 条件つき（(i) は包絡線定理、(ii) は陰関数定理による。一意性と型の局所的な不変性は仮定） | 870 水準で差分との相対誤差は最大 6.9e-4（`e4f_counterexample_records.json` の `shadow_price_all`）。内点の式を角に使うと誤り（反例） |
| 補題 3 | 拘束する群（$h_1 = \bar p$）では、$\varphi_g$、$D_g$、$\Psi_g$ とすべての誘惑が $(s, a)$ によらず、$\bar p$ と群の定数だけで決まる | 証明（`proofs.md` §9） | 拘束の軌跡の上で $\varphi$ の変動 $10^{-16}$（Phase 3 の確認） |
| 命題 7 | (C1)・(C2) のもとで、完全優先の誘惑の差 $B(t)$ は非増加。均衡配分 $t_b$ は、両群が拘束する範囲 $\mathcal B$ が空でなければその中にあり、$p^{\text{full}}(t_b) \le \bar p$ なら $\mathcal B$ は空 | 条件つき（`proofs.md` §10） | 開発・C・D の 96 環境で、前提（最大の誘惑が $h_1$）が $(s, a)$ の全域 76.8 万点で成立（`p3_check_h1.json`）。D で H3 が 8/8 |

## 数値的な観察（証明なし）

| # | 内容 | 根拠 |
|---|---|---|
| 観察 1 | 最適解の型は三つだけ現れた：両群が内点で拘束（48%）、角 + 内点（16%）、角 + 余裕（36%）。「一方が余裕、他方が内点で拘束」は 0 | 28 環境 × 30 水準（`e4g_optimum_classes.json` の `class_pairs`） |
| 観察 2 | 許容値を緩めると、y の優先の不足 $a_{\max} - a$ は減る（増えた例 0） | 同上の `deficit_increases` |
| 観察 3 | $U_{\mathcal R}(\bar p)$ は $\bar p$ について凹 | 反例なし（当初の違反は格子の粗さによる見かけのもの。`counterexamples.md` §1） |
| 観察 4 | 許容値が手設計の水準のとき、多くの環境で $U_{\mathcal R} = U_{\mathcal F}$（緩和の最適点が実現可能）。例外は、保持率が頭打ちに近い（許容値がほとんど効かない）環境と $k/N$ の小さい環境で、差は手設計の厚生の 0.05% 以下。制約なしでは、ほとんどの環境で $U_{\mathcal F} < U_{\mathcal R}$ | E2 の 40 環境すべてで一致（差 6e-9 以下）。E2・E3 の 202 環境のうち 42 環境で差が 1e-6 を超え、その 42 環境すべてで緩和の最適点は LP で実現可能でなかった（LP の距離 1e-4〜1e-2。探索の不足ではない。`e4h_realizability_at_cap.json`） |
| 観察 5 | $k/N \approx 0.7$ では、規格化したフロンティア $U_{\mathcal F}(\bar p)/U_{\mathcal F}(\infty)$ と $W_{\text{hand}}/U_{\mathcal F}(\infty)$ は $(\Delta, \delta_y)$ にほとんどよらない（差は最大 0.18%・0.056%）。手設計と同じ厚生に最適な機構が達する許容値 $p_{\text{eq}}$ は一定で、$p^*_{\text{hand}} - p_{\text{eq}} = 0.484\,(p_L - p_H) + 0.0004$（$R^2 = 0.99999$）。事後に見つけた規則性。**確認集合 C（2026-11-06）**：$k/N \approx 0.7$ の 6 環境で、係数を推定し直さずに 6/6 成功（誤差 0.0014 以内）、フロンティアの共通性 2/2 成功。$k/N \approx 0.3$ の 2 環境では失敗（係数 0.39・0.45）。Δ・δ_y から余裕を予測する規則は、手設計が GRP の枝を選んだ環境で失敗（`reports/confirm_c_results.md`） | e2 の 40 環境 × 25 水準（`analysis_e4_frontier_shift.json`、`reports/frontier_structure.md` §4） |
| 観察 6 | 原稿の範囲（val・d70・e2 の 56 環境 × 25 水準。C の 8 環境でも例外 0）では、拘束する情報集合は常に $h_1$ で、実現可能性が効くのはフロンティアの上端の近くだけ（差は最大 0.34%） | `analysis_e4_frontier.json`、`reports/frontier_structure.md` §1・§2 |
| 観察 7 | 両群が拘束する配分の範囲 $\mathcal B$ の上で、厚生 $U_{\mathcal R}$ は配分 $t$ についてほぼ一定（変動は手設計の厚生の $1.9\times10^{-5}$ 以下、D で $4\times10^{-5}$ 以下）。拘束の軌跡の上で $w_g$ は $s$ についてほぼ線形で、傾きが両群でほぼ等しい | 開発 68 環境、C 6、D 8（`p3_plateau.json`、`p3_d_evaluation.json`） |
| 観察 8 | $\mathcal B$ が空でない 82 環境すべてで、緩和問題の最適な配分は $\mathcal B$ の中にあった。均衡配分（Method 2）の捕捉率は 0.998 以上 | 同上、`reports/phase3_results.md` |

## 反例

| # | 内容 | 根拠 |
|---|---|---|
| 反例 1 | 配分 $t$ を最適化し直すと、$\pi_{g,1}^*$ は $\bar p$ について単調でない（y の完全優先のまま $s_g$ が増えるため） | `counterexamples.md` §2 |
| 反例 2 | 内点の影の価格の公式は、角の最適解では誤り | `counterexamples.md` §3 |
| 反例 3 | 系 4 の点は実現可能とは限らない（202 環境のうち 2） | `counterexamples.md` §5 |
| 反例 4 | 最大の誘惑が $h_1$ でない環境がある（(C2) が破れる。乱数の環境の 0.15%） | `counterexamples.md` §6 |
| 反例 5 | 誘惑を均衡させる配分は最適とは限らない（$\mathcal B$ が空のとき。捕捉率 0.74〜1.00） | `counterexamples.md` §8 |

## Phase 3.5 で加えた結果（2026-11-06）

証明は `proofs.md` §11〜15、反例は `counterexamples.md` §9、数値は `experiments/results/p35_locus_theory.json`（96 環境）と `p35_random_scan.json`（乱数の 1,500 環境。開発用の探索で、確認ではない）。

| # | 内容 | 種類 | 数値による確認 |
|---|---|---|---|
| 補題 4 | 定常状態で高価格期に空でいる確率は $\varepsilon s/(1 - \varepsilon b)$ で、$\varphi(1) = s/(1 - \gamma e b)$ の割引なし版 | 証明 | 評価器との差 $2\times10^{-16}$ |
| 命題 8 | 拘束の軌跡の上で $w_g(s) = K_g + \sigma s - H_g(s)$。$\sigma = \zeta_1[\bar p + r_{\mathrm S0}(k) - r_{\mathrm S0}(k+1)]$ は群によらない。$H_g = O(\chi_g^2)$、$\chi_g = 1 - \varepsilon_g/(\gamma e_g)$ | 証明 | 群の間の $\sigma$ の差 $3\times10^{-16}$ |
| 系 5 | (L) のもとで、$\mathcal B$ の上の $F(t)$ の式。厳密には一定でなく、変動は $O(\chi^2)$。変動の上界 | 証明 | 公式との差 $6\times10^{-16}$。上界は実測を常に上回る。**観察 7 を置き換える** |
| (C1')・(C2') | (C1)・(C2) より鋭い一様条件。命題 7 の前提になる | 証明 | 96 環境のすべての群で成立（余裕 0.60・0.36）。元の (C2) は 69/192 群で不成立だった。乱数の環境では (C2') が 2/1,492 で不成立 |
| 命題 9 | すべての実行可能な $t$ で $F(t) \le W_{\text{ext}}(t)$（前提なし） | 証明 | 違反 $6\times10^{-16}$ 以下 |
| 系 6 | 均衡配分の誤差の事前保証 $U_{\mathcal R} - F(t_b) \le \Gamma$。$W_{\text{ext}}$ の停留点は $t$ の一次方程式の解 | 証明（$q > \bar p$、(L)） | 82/82 で成立、$\Gamma \le 8.3\times10^{-6}$ |
| 定理 2 | (C1')・(C2')・(L)・(S) と実行可能な区間のもとで、緩和問題の最適な配分は $\operatorname{clip}(t_{\text{ext}}, \overline{\mathcal B} \cap \text{実行可能})$ | 条件つきの証明 | 96 環境の 82 で条件が成り立ち、閉形式と 1 次元探索の差は $1.6\times10^{-12}$ 以下。乱数の環境で $\mathcal B$ が空でない 831 環境でも一致（1 例は実装の切り方の誤り、反例 §9.4）。**観察 8 を条件つきで置き換える** |
| 命題 11 | $\mathcal B = \emptyset$ のとき、最適な配分は $\operatorname{clip}(t_\infty, [\tau_L, \tau_H])$（傾きの条件のもと） | 条件つきの証明 | 14/14、乱数の環境の 661/661 で一致 |

| # | 反例・限界 | 根拠 |
|---|---|---|
| 反例 6 | 均衡配分は $\mathcal B$ が空でなくても最適な配分ではない（厚生の差は $\Gamma$ 以下） | `counterexamples.md` §9.2 |
| 反例 7 | $\mathcal B$ が空の環境は $d_L > 0$ でも 44% あり、均衡配分の捕捉率は最小 0.095 | §9.3 |
| 反例 8 | $\overline{\mathcal B}$ だけで切った $t^*$ が実行不可能になる例（1/1,490） | §9.4 |
