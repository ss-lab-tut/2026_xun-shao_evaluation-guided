"""例題3：実現可能性 LP（N = 2 の反例）。

家庭 L と家庭 H が 1 軒ずつ、k = 1、発電確率はどちらも 1/2。
π = (π_L0, π_L1, π_H0, π_H1) = (0, 1, 1, 0) は E[C] = 1 を満たすが、
「毎期ちょうど 1 軒」の推薦方式では実現できない。LP はその距離 t* = 0.25 を返す。

変数 r[m, τ]：発電の実現 m = (y_L, y_H) のもとで、型 τ の家庭を選ぶ確率。
制約 (a)：各 m で選ぶ台数の合計がちょうど k。
制約 (b)：r を m について平均すると π になる（ずれを t 以下に）。
"""
from itertools import product

import numpy as np
from scipy.optimize import linprog

k = 1
p = 0.5                                     # P(y = 1)
pi = {"L0": 0.0, "L1": 1.0, "H0": 1.0, "H1": 0.0}

profiles = list(product((0, 1), (0, 1)))    # (y_L, y_H)
var = [(m, f"L{m[0]}") for m in profiles] + [(m, f"H{m[1]}") for m in profiles]
n = len(var) + 1                            # 最後の変数が t
idx = {v: i for i, v in enumerate(var)}

A_eq, b_eq = [], []
for m in profiles:                          # (a) ちょうど k 軒
    row = np.zeros(n)
    row[idx[(m, f"L{m[0]}")]] = 1
    row[idx[(m, f"H{m[1]}")]] = 1
    A_eq.append(row)
    b_eq.append(k)

A_ub, b_ub = [], []
for tau in pi:                              # (b) |平均 − π| ≤ t
    row = np.zeros(n)
    g, y = tau[0], int(tau[1])
    for m in profiles:
        own = m[0] if g == "L" else m[1]
        if own != y:
            continue
        other = m[1] if g == "L" else m[0]
        row[idx[(m, tau)]] = p if other == 1 else 1 - p   # 相手の y の確率
    for s in (1, -1):
        r = s * row.copy()
        r[-1] = -1
        A_ub.append(r)
        b_ub.append(s * pi[tau])

c = np.zeros(n)
c[-1] = 1
res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
              bounds=[(0, 1)] * (n - 1) + [(0, None)], method="highs")
print(f"t* = {res.x[-1]:.4f}   （0 なら実現可能。正なら、どの推薦方式でも実現できない）")
