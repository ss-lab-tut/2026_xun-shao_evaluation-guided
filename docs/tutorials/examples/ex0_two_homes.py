"""例題0：家庭が 2 軒のとき、高価格期に何軒売らせるかで W と p* がどう変わるか。

k = 0：誰も売らない。k = 1：毎期くじ引きで 1 軒だけ SELL。k = 2：2 軒とも SELL。
チュートリアル第 1 章の数値（W = 0.700 / 1.133 / 1.012、p* = 1.875 / 0.953 / 0.694）を出す。
"""
import _path  # noqa: F401
import numpy as np

import evaluator as H

N = 2
degr = np.full(N, 0.10)
py = np.full(N, 0.5)
for k in (0, 1, 2):
    if k == 0:
        W, p_star = H.eval_fixed(N, 0, degr, py, sel=set())
    else:
        W, p_star = H.eval_sizek(N, k, H.pi_uniform(N, k), degr, py)
    print(f"高価格期に {k} 軒売る:  W = {W:.3f}   p* = {p_star:.3f}")
