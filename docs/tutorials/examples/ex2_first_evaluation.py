"""例題2：四つの周辺確率 π から W と p* を厳密に計算する（validation 環境 N=14, k=9, Δ=0.05）。

π = (π_L0, π_L1, π_H0, π_H1)：群 g・自分の発電 y の家庭が、高価格期に SELL を推薦される確率。
Experiment C の表（UNI 8.0357 / 1.2873、属性のみ 8.0360 / 1.2798、y のみ 8.3009 / 1.3725）と一致する。
"""
import _path  # noqa: F401
import numpy as np

import design_class as DC
import environments as E

N, k, delta, delta_y = 14, 9, 0.05, 0.025
degr, py, group = E.attributes(N, delta, delta_y)   # 群 L が前半 7 台、群 H が後半 7 台
nL = nH = N // 2


def show(name, pi):
    W, p_star = DC.welfare_from_pi(N, k, nL, nH, degr, py, pi)
    EC = DC.expected_C(nL, nH, py[0], py[-1], pi)
    print(f"{name:10s} π = {np.round(pi, 4)}  E[C] = {EC:.3f}  W = {W:.4f}  p* = {p_star:.4f}")


show("UNI", np.full(4, k / N))                      # 全員が同じ確率 k/N

q = 0.6525                                          # 属性のみ：群 L の確率（y によらない）
qH = (k - nL * q) / nH                              # E[C] = k になるように群 H を決める
show("属性のみ", np.array([q, q, qH, qH]))

v = 0.304                                           # y のみ：y = 1 の家庭の確率（群によらない）
u = (k - 7 * v) / 7                                 # y = 0 の家庭の確率。この環境では
show("y のみ", np.array([u, v, u, v]))              # y = 0 と y = 1 の期待台数がどちらも 7
