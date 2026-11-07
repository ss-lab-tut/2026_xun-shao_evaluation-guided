"""例題7：均衡配分と最適配分、Method 3 の切替（投稿候補原稿の第 V・VI 章）。

二つの環境（どちらも Δ = 0.03、δy = 0.025）で、緩和問題の配分固定の厚生 F(t) を比べる。
  環境 1：N = 14、k = 10。両群が拘束する範囲 B が空でない。
  環境 2：N = 20、k = 4。B が空。
各環境で、均衡配分 t_b（両群の誘惑を等しくする配分）、最適配分 t*（定理 2 または命題 8 の閉形式）、
1 次元探索の最適値、誤差の事前上界 Γ（系 1）を表示する。最後に、Method 3（第 3 版）で実際に
ちょうど k 台の機構を作り、二つの評価器で p* ≤ p̄ を確かめる。数秒で終わる。
"""
import pathlib
import sys

import numpy as np

import _path  # noqa: F401  (release/src)

SRC = pathlib.Path(__file__).resolve().parents[3] / "research_extensions" / "paper1_strengthening" / "src"
sys.path.insert(0, str(SRC))
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import design_v3 as V3  # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

for N, k in ((14, 10), (20, 4)):
    env = C.make_env(N, k, 0.03, 0.025, C.PZ_DEF)
    groups = E.env_groups(env)
    pi_h, eh, _ = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])                          # 執行の許容値（手設計の p* + わずかな余裕）
    Wh = eh["W"]
    rel = lambda W: 100 * (W / Wh - 1)                # 手設計に対する改善（%）
    pb = pbar - D.MARGIN
    LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
    t_m3, info = D3.split_rule(env, pb, groups)        # Method 3 の配分
    tb = info["t_balance"]
    F = lambda t: O.W_of_t(env, t, pb, groups)[0]
    r1d = O.solve_R_fine(env, pb)                      # 1 次元探索（参照）
    print(f"N = {N}, k = {k}:  p̄ = {pbar:.4f}, W_hand = {Wh:.4f}")
    print(f"  σ_L = {LL.sigma:.6f}, σ_H = {LH.sigma:.6f}（定理 1：群によらない）, χ_L = {LL.kappa:.4f}, χ_H = {LH.kappa:.4f}")
    print(f"  q = p_free(t_b) = {info['q']:.4f}  →  B は{'空でない' if info['branch'] == 'B_nonempty' else '空'}"
          f"（q {'>' if info['q'] > pbar else '≤'} p̄、命題 6）")
    print(f"  均衡配分   t_b = {tb:.3f}:  F = {rel(F(tb)):+.4f}%")
    print(f"  Method 3   t   = {t_m3:.3f}:  F = {rel(F(t_m3)):+.4f}%")
    print(f"  1 次元探索 t   = {r1d['t']:.3f}:  F = {rel(r1d['W']):+.4f}%")
    if info["branch"] == "B_nonempty":
        print(f"  事前上界 Γ = {LC.gamma_bound(env, LL, LH, tb) / Wh:.2e}（手設計の厚生に対する比）、"
              f"実際の損失 = {(r1d['W'] - F(tb)) / Wh:.2e}")
    v = V3.method3_v3(env, pbar, pi_h)
    print(f"  Method 3（第 3 版）: {v['method']}・{v['stage']}、W = {rel(v['W']):+.4f}%、"
          f"p* = {v['p_exact']:.6f}（50 桁 {v['hp_p_exact']:.6f}）≤ p̄、ちょうど k 台 = {v['exactly_k']}")
    print()
