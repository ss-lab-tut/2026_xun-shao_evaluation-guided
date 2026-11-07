"""Independent high-precision re-evaluation of a constructed mechanism (Phase 3.5, Sec. 3).

Written from the model definitions (release constants S) without using jr_core.der_eval, enf or
the LP: the induced marginals are recomputed from the lottery outcomes with exact binomial weights,
then for each group the compliant value V(x, z) solves the 4x4 Bellman system, the 16 one-shot
deviation gains are formed from immediate rewards and continuation values, and the stationary
welfare comes from the 4-state chain. All arithmetic in mpmath at DPS decimal digits. Floats of the
model (0.10, 0.95, ...) enter as their exact binary values, so this checks the same model as the
double-precision evaluator, with rounding error far below 1e-30.

exact mode: information sets with P(y) P(rec | y, z) == 0 (exactly, in the rational arithmetic of
the mechanism) are excluded, as in jr_core.der_eval(mode="exact", tol=0).
limit mode: every information set with z = 1 or rec = HOLD is included."""
from itertools import product

import mpmath as mp

import enf as E

S = E.S
DPS = 50


def _binom_pmf(k, n, p):
    if k < 0 or k > n:
        return mp.mpf(0)
    return mp.binomial(n, k) * p ** k * (1 - p) ** (n - k)


def induced_pi(env, mech):
    """pi_tau = sum_m P(m | type tau) E[c_tau / n_tau(m)], in mpmath."""
    nL, nH = env.nL, env.nH
    pL, pH = mp.mpf(env.py[0]), mp.mpf(env.py[1])
    pi = [mp.mpf(0)] * 4
    for m, lot in mech.items():
        mL, mH = m
        cnt = [nL - mL, mL, nH - mH, mH]
        for tau in range(4):
            if cnt[tau] == 0:
                continue
            g, y = divmod(tau, 2)
            if g == 0:
                w = _binom_pmf(mL - y, nL - 1, pL) * _binom_pmf(mH, nH, pH)
            else:
                w = _binom_pmf(mH - y, nH - 1, pH) * _binom_pmf(mL, nL, pL)
            q = mp.fsum(mp.mpf(pr) * mp.mpf(int(c[tau])) / cnt[tau] for pr, c in lot)
            pi[tau] += w * q
    return pi


def group_eval(env, g, pi0, pi1):
    N, k = env.N, env.k
    d = mp.mpf(env.degr[g])
    py = mp.mpf(env.py[g])
    P = [[mp.mpf(float(env.pz[i][j])) for j in (0, 1)] for i in (0, 1)]
    gam = mp.mpf(S.GAMMA_D)
    price = [mp.mpf(S.PI[0]), mp.mpf(S.PI[1])]
    kap, cb, vh, gn = mp.mpf(S.KAPPA), mp.mpf(S.C_BUY), mp.mpf(S.V_HOLD), mp.mpf(S.GAMMA_N)

    def reward(z, rec, x, act):
        C = ((k - 1 if rec == 1 else k) if z == 1 else 0) + (1 if act == 1 else 0)
        base = (price[z] - 2 * kap * mp.mpf(C) / N - (d if x == 1 else cb)) if act == 1 else vh
        return base - gn * mp.mpf(C) ** 2 / mp.mpf(N) ** 2

    def nxt(act, x, y):
        return 0 if act == 1 else (1 if (y == 1 or x == 1) else 0)

    rp = {(0, 0): mp.mpf(0), (0, 1): mp.mpf(0), (1, 0): pi0, (1, 1): pi1}

    def wt(z, y, rec):
        p_y = py if y == 1 else 1 - py
        return p_y * (rp[(z, y)] if rec == 1 else 1 - rp[(z, y)])

    idx = lambda x, z: 2 * x + z
    A = mp.eye(4)
    b = mp.zeros(4, 1)
    T = mp.zeros(4, 4)
    rbar = mp.zeros(4, 1)
    for x, z, y, rec in product((0, 1), (0, 1), (0, 1), (0, 1)):
        w = wt(z, y, rec)
        if w == 0:
            continue
        r = idx(x, z)
        b[r] += w * reward(z, rec, x, rec)
        rbar[r] += w * reward(z, rec, x, rec)
        x2 = nxt(rec, x, y)
        for z2 in (0, 1):
            A[r, idx(x2, z2)] -= w * gam * P[z][z2]
            T[r, idx(x2, z2)] += w * P[z][z2]
    V = mp.lu_solve(A, b)
    M = T.T - mp.eye(4)
    for j in range(4):
        M[3, j] = mp.mpf(1)
    rhs = mp.matrix([0, 0, 0, 1])
    dist = mp.lu_solve(M, rhs)
    wv = mp.fsum(dist[i] * rbar[i] for i in range(4))
    gains_exact, gains_limit = {}, {}
    for x, z, y, rec in product((0, 1), (0, 1), (0, 1), (0, 1)):
        if z == 0 and rec == 1:
            continue
        val = lambda act: reward(z, rec, x, act) + gam * mp.fsum(P[z][z2] * V[idx(nxt(act, x, y), z2)] for z2 in (0, 1))
        gain = val(1 - rec) - val(rec)
        gains_limit[(x, z, y, rec)] = gain
        if wt(z, y, rec) != 0:
            gains_exact[(x, z, y, rec)] = gain
    pe = max(mp.mpf(0), max(gains_exact.values()))
    pl = max(mp.mpf(0), max(gains_limit.values()))
    return dict(w=wv, p_exact=pe, p_limit=pl)


def evaluate_mechanism(env, mech, dps=DPS):
    """W, p* (exact and limit) of a constructed mechanism, in mpmath. Returns floats and the
    margin pbar-independent values as strings for the record."""
    with mp.workdps(dps):
        pi = induced_pi(env, mech)
        eL = group_eval(env, 0, pi[0], pi[1])
        eH = group_eval(env, 1, pi[2], pi[3])
        W = env.nL * eL["w"] + env.nH * eH["w"]
        pe = max(eL["p_exact"], eH["p_exact"])
        pl = max(eL["p_limit"], eH["p_limit"])
        return dict(W=W, p_exact=pe, p_limit=pl, pi=pi)
