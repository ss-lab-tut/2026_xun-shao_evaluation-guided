"""first-best（完全情報上限）— 交換可能縮約 DP

仕様は make_all_figs.py 図6（修士A編9章の方法）に厳密に従う:
  - 交換可能縮約: 状態 = (z, 充電台数 m)、2(N+1) 状態
  - 発電の実現 e1 ~ Bin(N-m, P_Y)、**意思決定は e1 を見てから**
  - 行動縮約: (総売却 C, うち充電済み k_c)、空は y=0 を先に売る（交換補題で弱優位）
  - 価値反復 → 貪欲方策 → (z,m) 連鎖の定常平均を厚生として報告
    （割引 V を厚生として報告しない = 四腕の W と基準を揃える）

異質版（二群 L/H）:
  - 状態 = (z, m_L, m_H) に群単位で縮約
  - **群をまたぐ売却順序は縮約せず全列挙**（安い群の空 vs 高い群の充電済み、
    どちらを先に売るかは費用差に依存し自明でないため）
    → 行動を (c1_L, c0_L, c1_H, c0_H) の 4 次元で全列挙する
  - 群内でのみ交換補題を使う（同一属性なので「空は y=0 を先に売る」は維持）

検証:
  - 縮約なしの完全 DP（N=6、状態=(z, x ベクトル)、y ベクトル観測後に任意部分集合を売却）
    との差が 0
  - 異質性を消すと同質版に一致
  - 同質版が §2 の 5.305 (N=8) / 10.648 (N=16) を再現
"""
from itertools import product

import numpy as np
from scipy.stats import binom

import seal
import synthesis as S

GAMMA_D = S.GAMMA_D
TOL = 1e-13
MAXIT = 20000


def _stationary(T, iters=500000, tol=1e-15):
    n = T.shape[0]
    d = np.ones(n) / n
    for _ in range(iters):
        nd = d @ T
        s = nd.sum()
        if s > 0:
            nd = nd / s
        if np.abs(nd - d).max() < tol:
            return nd
        d = nd
    return d


def _next_m(m, n_unch, e1, C, k_c):
    """空は y=0 を先に売る。売却後に残る充電台数（配列可）。"""
    sold_unch = C - k_c
    y0 = n_unch - e1
    sold_y1 = np.maximum(0, sold_unch - y0)
    return (m - k_c) + (e1 - sold_y1)


# ============================================================
# 同質版: 状態 (z, m)
# ============================================================
def solve_homogeneous(N, py=None, degr=None):
    py = S.PY if py is None else py
    degr = S.DEGR if degr is None else degr
    seal.check('firstbest.solve_homogeneous', N=N, degr=degr, py=py)

    def reward(z, C, k_c):
        price = S.PI[z] - 2 * S.KAPPA * (C / N)
        return (k_c * (price - degr) + (C - k_c) * (price - S.C_BUY)
                + (N - C) * S.V_HOLD - S.GAMMA_N * C * C / N)

    # 各 m ごとに行動配列と (e1 -> m') を事前計算
    pre = {}
    for m in range(N + 1):
        nu = N - m
        acts = np.array([(C, kc) for kc in range(m + 1) for C in range(kc, kc + nu + 1)],
                        dtype=np.int64)
        R = np.array([[reward(z, int(C), int(kc)) for C, kc in acts] for z in range(2)])
        e1s = np.arange(nu + 1)
        M2 = _next_m(m, nu, e1s[:, None], acts[None, :, 0], acts[None, :, 1])
        pre[m] = dict(acts=acts, R=R, M2=M2.astype(np.int64),
                      pmf=binom.pmf(e1s, nu, py))

    V = np.zeros((2, N + 1))
    for _ in range(MAXIT):
        nV = np.zeros((2, N + 1))
        for z in range(2):
            cont = S.PZ[z] @ V                       # 長さ N+1
            for m in range(N + 1):
                P = pre[m]
                vals = P["R"][z][None, :] + GAMMA_D * cont[P["M2"]]
                nV[z, m] = float(P["pmf"] @ vals.max(axis=1))
        if np.abs(nV - V).max() < TOL:
            V = nV
            break
        V = nV

    # 貪欲方策 -> (z,m) 連鎖の定常平均
    ns = 2 * (N + 1)
    def idx(z, m):
        return z * (N + 1) + m
    T = np.zeros((ns, ns))
    Rv = np.zeros(ns)
    for z in range(2):
        cont = S.PZ[z] @ V
        for m in range(N + 1):
            P = pre[m]
            vals = P["R"][z][None, :] + GAMMA_D * cont[P["M2"]]
            best = vals.argmax(axis=1)                       # e1 ごとの最適行動
            Rv[idx(z, m)] = float(P["pmf"] @ P["R"][z][best])
            m2 = P["M2"][np.arange(len(best)), best]
            for e1, mm in enumerate(m2):
                for z2 in range(2):
                    T[idx(z, m), idx(z2, int(mm))] += P["pmf"][e1] * S.PZ[z, z2]
    d = _stationary(T)
    return float(d @ Rv)


# ============================================================
# 異質版: 状態 (z, m_L, m_H)、行動 (c1_L, c0_L, c1_H, c0_H) 全列挙
# ============================================================
def solve_two_group(nL, nH, degr_L, degr_H, py_L, py_H):
    seal.check_two_group(nL, nH, degr_L, degr_H, py_L, py_H,
                         where='firstbest.solve_two_group')
    N = nL + nH

    def reward(z, cL1, cL0, cH1, cH0):
        C = cL1 + cL0 + cH1 + cH0
        price = S.PI[z] - 2 * S.KAPPA * (C / N)
        return (cL1 * (price - degr_L) + cL0 * (price - S.C_BUY)
                + cH1 * (price - degr_H) + cH0 * (price - S.C_BUY)
                + (N - C) * S.V_HOLD - S.GAMMA_N * C * C / N)

    nHp = nH + 1
    pre = {}
    for mL in range(nL + 1):
        for mH in range(nH + 1):
            uL, uH = nL - mL, nH - mH
            # 群をまたぐ売却順序は縮約せず全列挙
            acts = np.array([(a, b, c, d)
                             for a in range(mL + 1) for b in range(uL + 1)
                             for c in range(mH + 1) for d in range(uH + 1)],
                            dtype=np.int64)
            R = np.array([[reward(z, *map(int, a)) for a in acts] for z in range(2)])
            eL = np.arange(uL + 1)
            eH = np.arange(uH + 1)
            mL2 = _next_m(mL, uL, eL[:, None, None],
                          acts[None, None, :, 0] + acts[None, None, :, 1],
                          acts[None, None, :, 0])            # (eL,1,na)
            mH2 = _next_m(mH, uH, eH[None, :, None],
                          acts[None, None, :, 2] + acts[None, None, :, 3],
                          acts[None, None, :, 2])            # (1,eH,na)
            flat = (mL2 * nHp + mH2).astype(np.int64)         # (eL,eH,na) にブロードキャスト
            flat = np.broadcast_to(flat, (uL + 1, uH + 1, len(acts))).copy()
            w = np.outer(binom.pmf(eL, uL, py_L), binom.pmf(eH, uH, py_H))
            pre[(mL, mH)] = dict(R=R, flat=flat, w=w)

    V = np.zeros((2, nL + 1, nH + 1))
    for _ in range(MAXIT):
        nV = np.zeros_like(V)
        for z in range(2):
            cont = np.tensordot(S.PZ[z], V, axes=(0, 0)).ravel()   # (nL+1)*(nH+1)
            for key, P in pre.items():
                vals = P["R"][z][None, None, :] + GAMMA_D * cont[P["flat"]]
                nV[z, key[0], key[1]] = float((P["w"] * vals.max(axis=2)).sum())
        if np.abs(nV - V).max() < TOL:
            V = nV
            break
        V = nV

    ns = 2 * (nL + 1) * nHp
    def idx(z, mL, mH):
        return (z * (nL + 1) + mL) * nHp + mH
    T = np.zeros((ns, ns))
    Rv = np.zeros(ns)
    for z in range(2):
        cont = np.tensordot(S.PZ[z], V, axes=(0, 0)).ravel()
        for (mL, mH), P in pre.items():
            vals = P["R"][z][None, None, :] + GAMMA_D * cont[P["flat"]]
            best = vals.argmax(axis=2)
            r = P["R"][z][best]
            Rv[idx(z, mL, mH)] = float((P["w"] * r).sum())
            s2 = np.take_along_axis(P["flat"], best[:, :, None], axis=2)[:, :, 0]
            for a in range(s2.shape[0]):
                for b in range(s2.shape[1]):
                    mm = int(s2[a, b])
                    for z2 in range(2):
                        T[idx(z, mL, mH), z2 * (nL + 1) * nHp + mm] += \
                            P["w"][a, b] * S.PZ[z, z2]
    d = _stationary(T)
    return float(d @ Rv)


# ============================================================
# 検証: 縮約なしの完全 DP（N<=6）
# ============================================================
def solve_full_unreduced(N, py=None, degr=None):
    """状態 = (z, x ベクトル)。y ベクトルを観測してから任意の売却部分集合を選ぶ。
       交換可能縮約（および「空は y=0 を先に売る」補題）の正しさの参照実装。"""
    py = S.PY if py is None else py
    degr = S.DEGR if degr is None else degr
    seal.check('firstbest.solve_full_unreduced', N=N, degr=degr, py=py)
    xs = list(product((0, 1), repeat=N))
    xi = {x: i for i, x in enumerate(xs)}
    ys = xs
    ypr = np.array([np.prod([py if v else 1 - py for v in y]) for y in ys])
    acts = xs
    nx, na = len(xs), len(acts)

    R = np.zeros((2, nx, na))
    for z in range(2):
        for ix, x in enumerate(xs):
            for ia, a in enumerate(acts):
                C = sum(a)
                price = S.PI[z] - 2 * S.KAPPA * (C / N)
                tot = sum(price - (degr if x[i] == 1 else S.C_BUY) if a[i] else S.V_HOLD
                          for i in range(N))
                R[z, ix, ia] = tot - S.GAMMA_N * C * C / N
    X2 = np.zeros((nx, len(ys), na), dtype=np.int64)
    for ix, x in enumerate(xs):
        for iy, y in enumerate(ys):
            for ia, a in enumerate(acts):
                X2[ix, iy, ia] = xi[tuple(S.next_x(a[i], x[i], y[i]) for i in range(N))]

    V = np.zeros((2, nx))
    for _ in range(MAXIT):
        nV = np.zeros((2, nx))
        for z in range(2):
            cont = S.PZ[z] @ V
            for ix in range(nx):
                vals = R[z, ix][None, :] + GAMMA_D * cont[X2[ix]]
                nV[z, ix] = float(ypr @ vals.max(axis=1))
        if np.abs(nV - V).max() < TOL:
            V = nV
            break
        V = nV

    ns = 2 * nx
    T = np.zeros((ns, ns))
    Rv = np.zeros(ns)
    for z in range(2):
        cont = S.PZ[z] @ V
        for ix in range(nx):
            vals = R[z, ix][None, :] + GAMMA_D * cont[X2[ix]]
            best = vals.argmax(axis=1)
            Rv[z * nx + ix] = float(ypr @ R[z, ix][best])
            nxt = X2[ix][np.arange(len(best)), best]
            for iy, x2 in enumerate(nxt):
                for z2 in range(2):
                    T[z * nx + ix, z2 * nx + int(x2)] += ypr[iy] * S.PZ[z, z2]
    d = _stationary(T)
    return float(d @ Rv)


if __name__ == "__main__":
    import time
    print("=" * 72)
    print("first-best 検証")
    print("=" * 72)

    print("\n[1] §2 確定値の再現（同質、交換可能縮約 DP）")
    for N, exp in ((8, 5.305), (16, 10.648)):
        t0 = time.time()
        W = solve_homogeneous(N)
        print(f"  N={N:2d}: first-best={W:.4f}  §2={exp}  差={abs(W-exp):.2e} "
              f"[{'OK' if abs(W-exp) < 1e-3 else 'MISMATCH'}]  ({time.time()-t0:.1f}s)")

    print("\n[2] 縮約なし完全 DP との突合（N=6）")
    t0 = time.time()
    a = solve_homogeneous(6)
    b = solve_full_unreduced(6)
    print(f"  縮約={a:.10f}  非縮約={b:.10f}  差={abs(a-b):.2e} "
          f"[{'OK' if abs(a-b) < 1e-9 else 'MISMATCH'}]  ({time.time()-t0:.1f}s)")

    print("\n[3] 異質版 -> 異質性を消すと同質版に一致")
    for N in (8, 16):
        t0 = time.time()
        h = solve_homogeneous(N)
        g = solve_two_group(N // 2, N // 2, S.DEGR, S.DEGR, S.PY, S.PY)
        print(f"  N={N:2d}: 同質={h:.10f}  二群(Δ=0)={g:.10f}  差={abs(h-g):.2e} "
              f"[{'OK' if abs(h-g) < 1e-9 else 'MISMATCH'}]  ({time.time()-t0:.1f}s)")
