"""例題1：全員に HOLD を推薦する方式の W と p*（N = 8、同質）。

チュートリアルで手計算した「逸脱利得 ≒ 2.1」を、評価器で確かめる。
回帰テスト（release/src/regression.py）の基準値は 2.1047。
"""
import _path  # noqa: F401
import numpy as np

import evaluator as H

N = 8
degr = np.full(N, 0.10)          # 劣化費用（全員同じ）
py = np.full(N, 0.5)             # 発電確率（全員同じ）

# eval_fixed(N, k, ...) は「決まった k 台に SELL を推薦する」方式。k = 0 なら全員 HOLD。
W, p_star = H.eval_fixed(N, 0, degr, py, sel=set())
print(f"全員 HOLD:  W = {W:.4f}   p* = {p_star:.4f}")
