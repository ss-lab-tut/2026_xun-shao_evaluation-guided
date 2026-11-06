"""P0-4: is the reported first-best (greedy policy of the discounted optimum, evaluated by its
stationary average) optimal for the stationary-average objective that W uses?

The average-reward optimum of the same reduced MDP is computed by relative value iteration
(aperiodicity transform tau = 0.5). The full unreduced average-reward optimum is computed at
N = 4 and N = 6 (homogeneous) to check the action reduction under the average criterion.
"""
import hashlib
import json
import pathlib
import sys
import time
from itertools import product

import numpy as np
from scipy.stats import binom

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
import jr_core as J  # noqa: E402,F401
import first_best as FB  # noqa: E402  (vendor copy)
import synthesis as S  # noqa: E402

OUT = HERE.parents[1] / "results" / "p0_4_first_best.json"
t0 = time.process_time()
PZ = S.PZ


def _rvi_loop(step, shape, tau=0.5, tol=1e-11, maxit=500000):
    """Relative value iteration with aperiodicity transform; step(h) -> T h."""
    h = np.zeros(shape)
    for it in range(maxit):
        nh = tau * step(h) + (1 - tau) * h
        diff = nh - h
        if diff.max() - diff.min() < tol:
            return 0.5 * (diff.max() + diff.min()) / tau, it
        h = nh - nh.flat[0]
    raise RuntimeError("RVI did not converge")


def homog_avg(N, py, degr):
    def reward(z, C, kc):
        price = S.PI[z] - 2 * S.KAPPA * (C / N)
        return (kc * (price - degr) + (C - kc) * (price - S.C_BUY) + (N - C) * S.V_HOLD
                - S.GAMMA_N * C * C / N)
    pre = {}
    for m in range(N + 1):
        nu = N - m
        acts = np.array([(C, kc) for kc in range(m + 1) for C in range(kc, kc + nu + 1)])
        R = np.array([[reward(z, int(C), int(kc)) for C, kc in acts] for z in range(2)])
        e1s = np.arange(nu + 1)
        M2 = FB._next_m(m, nu, e1s[:, None], acts[None, :, 0], acts[None, :, 1]).astype(int)
        pre[m] = (R, M2, binom.pmf(e1s, nu, py))

    def step(h):
        out = np.empty_like(h)
        for z in range(2):
            cont = PZ[z] @ h
            for m, (R, M2, pmf) in pre.items():
                out[z, m] = pmf @ (R[z][None, :] + cont[M2]).max(axis=1)
        return out
    return _rvi_loop(step, (2, N + 1))


def two_group_avg(nL, nH, dL, dH, pL, pH):
    N = nL + nH

    def reward(z, cL1, cL0, cH1, cH0):
        C = cL1 + cL0 + cH1 + cH0
        price = S.PI[z] - 2 * S.KAPPA * (C / N)
        return (cL1 * (price - dL) + cL0 * (price - S.C_BUY) + cH1 * (price - dH)
                + cH0 * (price - S.C_BUY) + (N - C) * S.V_HOLD - S.GAMMA_N * C * C / N)
    nHp = nH + 1
    pre = {}
    for mL in range(nL + 1):
        for mH in range(nH + 1):
            uL, uH = nL - mL, nH - mH
            acts = np.array([(a, b, c, d) for a in range(mL + 1) for b in range(uL + 1)
                             for c in range(mH + 1) for d in range(uH + 1)])
            R = np.array([[reward(z, *map(int, a)) for a in acts] for z in range(2)])
            eL, eH = np.arange(uL + 1), np.arange(uH + 1)
            mL2 = FB._next_m(mL, uL, eL[:, None, None], acts[None, None, :, 0] + acts[None, None, :, 1],
                             acts[None, None, :, 0])
            mH2 = FB._next_m(mH, uH, eH[None, :, None], acts[None, None, :, 2] + acts[None, None, :, 3],
                             acts[None, None, :, 2])
            flat = np.broadcast_to((mL2 * nHp + mH2).astype(int), (uL + 1, uH + 1, len(acts))).copy()
            w = np.outer(binom.pmf(eL, uL, pL), binom.pmf(eH, uH, pH))
            pre[(mL, mH)] = (R, flat, w)

    def step(h):
        out = np.empty_like(h)
        for z in range(2):
            cont = np.tensordot(PZ[z], h, axes=(0, 0)).ravel()
            for (mL, mH), (R, flat, w) in pre.items():
                out[z, mL, mH] = (w * (R[z][None, None, :] + cont[flat]).max(axis=2)).sum()
        return out
    return _rvi_loop(step, (2, nL + 1, nH + 1))


def unreduced_avg(N, py, degr):
    X = list(product((0, 1), repeat=N))
    xi = {x: i for i, x in enumerate(X)}
    pyv = np.array([np.prod([py if v else 1 - py for v in y]) for y in X])
    # pre-decision value h[z, x]; decision after y
    R = np.zeros((2, len(X), len(X), len(X)))      # z, x, y, a
    NX = np.zeros((len(X), len(X), len(X)), int)    # x, y, a -> x2
    for x in X:
        for y in X:
            for a in X:
                C = sum(a)
                for z in range(2):
                    price = S.PI[z] - 2 * S.KAPPA * (C / N)
                    R[z, xi[x], xi[y], xi[a]] = sum(
                        (price - (degr if x[i] else S.C_BUY)) if a[i] else S.V_HOLD
                        for i in range(N)) - S.GAMMA_N * C * C / N
                NX[xi[x], xi[y], xi[a]] = xi[tuple(0 if a[i] else (1 if (y[i] or x[i]) else 0)
                                                   for i in range(N))]

    def step(h):
        out = np.empty_like(h)
        for z in range(2):
            cont = PZ[z] @ h
            out[z] = ((R[z] + cont[NX]).max(axis=2) * pyv[None, :]).sum(axis=1)
        return out
    return _rvi_loop(step, (2, len(X)))


rows = []
for N in (4, 6, 8, 16):
    g_avg, it = homog_avg(N, S.PY, S.DEGR)
    g_greedy = FB.solve_homogeneous(N)
    row = dict(case=f"homog N={N}", reported_greedy_avg=g_greedy, avg_optimal_reduced=g_avg,
               gap=g_avg - g_greedy, rvi_iters=it)
    if N <= 6:
        row["avg_optimal_unreduced"], _ = unreduced_avg(N, S.PY, S.DEGR)
        row["greedy_unreduced_reported_fn"] = FB.solve_full_unreduced(N)
    rows.append(row)
    print(row, flush=True)

envs = [(10, 0.03), (10, 0.05), (14, 0.03), (14, 0.05), (16, 0.03), (16, 0.05)]
for N, d in envs:
    nL = nH = N // 2
    dL, dH = S.DEGR - d, S.DEGR + d
    pL, pH = S.PY + 0.025, S.PY - 0.025
    g_greedy = FB.solve_two_group(nL, nH, dL, dH, pL, pH)
    g_avg, it = two_group_avg(nL, nH, dL, dH, pL, pH)
    rows.append(dict(case=f"two-group N={N} d={d}", reported_greedy_avg=g_greedy,
                     avg_optimal_reduced=g_avg, gap=g_avg - g_greedy, rvi_iters=it))
    print(rows[-1], flush=True)
    if time.process_time() - t0 > 3000:
        print("budget stop")
        break

res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                     code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16]),
           rows=rows, cpu_seconds=time.process_time() - t0)
json.dump(res, open(OUT, "w"), indent=1, default=float)
print("cpu", res["cpu_seconds"])
