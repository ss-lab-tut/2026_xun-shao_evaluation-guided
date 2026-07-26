"""Exact evaluator for heterogeneous environments, where DEGR and P_Y vary by DER.

The three original evaluator files (synthesis, structured, four_arm) are left untouched.
This module is the same construction as ``four_arm.stationary_and_values`` with the
attributes vectorized, and a self-test guarantees that it reproduces the four-arm values
exactly once the heterogeneity is removed.

Three invariants are enforced:

* matched-marginal: every arm has the same expected concentration E[C] = k in the high
  regime;
* Var(C) = 0: UNI, attribute weighting and group concentration all draw a fixed-size subset,
  so C is identically k;
* budget balance: the total charge equals the total congestion cost, exactly.

If any of these slipped, a comparison against the learned mediator would be measuring a
difference in the variance of the aggregate rather than the design feature under study.

The structural fact that makes the evaluation both exact and cheap is that |S| = k always
holds, so whatever the marginals pi_i are,
      C_{-i} | rec_i=SELL = k-1,   C_{-i} | rec_i=HOLD = k
  is determined. The evaluation therefore decomposes into an independent four-state
  computation per DER, exactly.
"""
from itertools import combinations

import numpy as np

import seal
import synthesis as S

HOLD, SELL = S.HOLD, S.SELL


# ============================================================
# Inclusion probabilities for conditional Poisson sampling: P(S) proportional to the
# product of w_i over S, with |S| = k
# ============================================================
def _esym(w, k):
    """Elementary symmetric polynomials e_0..e_k."""
    e = np.zeros(k + 1)
    e[0] = 1.0
    for wi in w:
        for j in range(min(k, len(e) - 1), 0, -1):
            e[j] += wi * e[j - 1]
    return e


def inclusion_probs(w, k):
    """Size-k inclusion probabilities under conditional Poisson sampling.

    They satisfy sum_i pi_i = k exactly.
    """
    w = np.asarray(w, dtype=float)
    n = len(w)
    if k == 0:
        return np.zeros(n)
    if k == n:
        return np.ones(n)
    ek = _esym(w, k)[k]
    pi = np.empty(n)
    for i in range(n):
        rest = np.delete(w, i)
        pi[i] = w[i] * _esym(rest, k - 1)[k - 1] / ek
    return pi


def inclusion_probs_bruteforce(w, k):
    """Reference implementation by full subset enumeration, for verification at small N."""
    w = np.asarray(w, dtype=float)
    n = len(w)
    tot = 0.0
    acc = np.zeros(n)
    for S_ in combinations(range(n), k):
        p = float(np.prod(w[list(S_)]))
        tot += p
        for i in S_:
            acc[i] += p
    return acc / tot


# ============================================================
# Per-DER exact evaluation; the attribute-vectorized form of four_arm
# ============================================================
def _as_rec_prob(rec_dist):
    """Normalize either [p_z0, p_z1] or a (2, 2) table indexed [z][y] to a (2, 2) table."""
    a = np.asarray(rec_dist, dtype=float)
    if a.ndim == 1:
        return np.repeat(a[:, None], 2, axis=1)      # independent of y
    assert a.shape == (2, 2)
    return a


def _der_eval(N, degr_i, py_i, rec_dist, cminus, pz, pi_price=None):
    """Expected private reward and one-shot deviation gain of a single DER.

    ``rec_dist`` is either

    * ``[p_z0, p_z1]``: P(rec = SELL | z), independent of y; or
    * a (2, 2) array: ``rec_prob[z][y]`` = P(rec = SELL | z, y), conditioning on y.

    ``cminus[(z, rec)]`` is the pmf of C excluding this DER.
    """
    PI = S.PI if pi_price is None else pi_price
    rp = _as_rec_prob(rec_dist)

    def base(a, x, z, C):
        if a == SELL:
            return PI[z] - 2 * S.KAPPA * (C / N) - (degr_i if x == 1 else S.C_BUY)
        return S.V_HOLD

    ER = {}
    for z in range(2):
        for rec in (HOLD, SELL):
            dm = cminus[(z, rec)]
            cs = np.arange(len(dm))
            for a in (HOLD, SELL):
                C = cs + (1 if a == SELL else 0)
                ER[(z, rec, 0, a)] = float(dm @ np.array(
                    [base(a, 0, z, float(c)) - S.charge(float(c), N) for c in C]))
                ER[(z, rec, 1, a)] = float(dm @ np.array(
                    [base(a, 1, z, float(c)) - S.charge(float(c), N) for c in C]))

    def idx(x, z):
        return 2 * x + z

    def _wt(z, y, rec):
        """P(y) * P(rec | z, y)"""
        py = py_i if y == 1 else 1 - py_i
        p = rp[z, y] if rec == SELL else 1 - rp[z, y]
        return py * p

    # compliance value V_f(x, z), a 4x4 linear system
    A = np.eye(4)
    b = np.zeros(4)
    for x in range(2):
        for z in range(2):
            r = idx(x, z)
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    w = _wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    b[r] += w * ER[(z, rec, x, rec)]
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        A[r, idx(x2, z2)] -= w * S.GAMMA_D * pz[z, z2]
    Vf = np.linalg.solve(A, b).reshape(2, 2)

    # one-shot deviation gain against the compliant continuation value
    worst = 0.0
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    if _wt(z, y, rec) < 1e-15:
                        continue

                    def val(a):
                        x2 = S.next_x(a, x, y)
                        return ER[(z, rec, x, a)] + S.GAMMA_D * float(pz[z] @ Vf[x2])
                    worst = max(worst, val(1 - rec) - val(rec))

    # stationary (x, z): build the four-state transition matrix and solve it directly,
    # which is both faster and exact compared with iterating
    P = np.zeros((4, 4))
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    w = _wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        P[idx(x, z), idx(x2, z2)] += w * pz[z, z2]
    M = np.vstack([(P.T - np.eye(4))[:3], np.ones(4)])
    d = np.linalg.solve(M, np.array([0.0, 0.0, 0.0, 1.0])).reshape(2, 2)

    ev = 0.0
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    w = _wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    ev += d[x, z] * w * ER[(z, rec, x, rec)]
    return ev, max(0.0, worst)


# ============================================================
# Evaluation of individual rules
# ============================================================
def eval_sizek(N, k, pi, degr, py, pz=None):
    """Fixed-size draw, so Var(C) = 0. The marginals pi are arbitrary but must sum to k."""
    seal.check('hetero.eval_sizek', N=N, degr=degr, py=py, pz=pz)
    pz = S.PZ if pz is None else pz
    assert abs(float(np.sum(pi)) - k) < 1e-10, f"Σπ={np.sum(pi)} != k={k}"
    cm = {}
    for z in range(2):
        for rec in (HOLD, SELL):
            d0 = np.zeros(N + 1)
            if z == 1:
                d0[k - 1 if rec == SELL else k] = 1.0
            else:
                d0[0] = 1.0
            cm[(z, rec)] = d0
    W = 0.0
    worst = 0.0
    for i in range(N):
        ev, w = _der_eval(N, degr[i], py[i], [0.0, float(pi[i])], cm, pz)
        W += ev
        worst = max(worst, w)
    return W, worst


def eval_independent(N, pi, degr, py, pz=None):
    """Independent Bernoulli draws, the heterogeneous IND arm. C excluding i is
    Poisson-binomial."""
    seal.check('hetero.eval_independent', N=N, degr=degr, py=py, pz=pz)
    pz = S.PZ if pz is None else pz
    W = 0.0
    worst = 0.0
    for i in range(N):
        others = np.delete(np.asarray(pi, float), i)
        dm = np.array([1.0])
        for p in others:
            dm = np.convolve(dm, [1 - p, p])
        dm = np.concatenate([dm, np.zeros(N + 1 - len(dm))])
        d0 = np.zeros(N + 1)
        d0[0] = 1.0
        cm = {(1, HOLD): dm, (1, SELL): dm, (0, HOLD): d0, (0, SELL): d0}
        ev, w = _der_eval(N, degr[i], py[i], [0.0, float(pi[i])], cm, pz)
        W += ev
        worst = max(worst, w)
    return W, worst


def eval_fixed(N, k, degr, py, sel=None, pz=None):
    """A fixed subset, the heterogeneous FIX arm. Defaults to the first k DERs."""
    seal.check('hetero.eval_fixed', N=N, degr=degr, py=py, pz=pz)
    pz = S.PZ if pz is None else pz
    sel = set(range(k)) if sel is None else set(sel)
    W = 0.0
    worst = 0.0
    for i in range(N):
        others = k - (1 if i in sel else 0)
        cm = {}
        for z in range(2):
            for rec in (HOLD, SELL):
                d0 = np.zeros(N + 1)
                d0[others if z == 1 else 0] = 1.0
                cm[(z, rec)] = d0
        ev, w = _der_eval(N, degr[i], py[i],
                          [0.0, 1.0 if i in sel else 0.0], cm, pz)
        W += ev
        worst = max(worst, w)
    return W, worst


# ============================================================
# The hand-designed families in the comparison set
# ============================================================
def pi_uniform(N, k):
    return np.full(N, k / N)


def pi_attribute_weighted(N, k, degr, beta):
    """Attribute weighting: a size-k draw without replacement with weights proportional
    to exp(-beta * DEGR_i), by conditional Poisson sampling.

    The weights are invariant to a positive rescaling, so they are normalized against the
    minimum to keep them below one and avoid overflow at large beta. As beta grows the
    scheme converges to greedy selection of the cheap group.
    """
    degr = np.asarray(degr, float)
    w = np.exp(-beta * (degr - degr.min()))
    return inclusion_probs(w, k)


def pi_rotation(N, k, Wn=2):
    """The heterogeneous ROT arm: rotation driven by a public Wn-valued signal. Since
    C is identically k, it is determined by the marginals alone."""
    cnt = np.zeros(N)
    for w in range(Wn):
        for j in range(k):
            cnt[(j + w * k) % N] += 1
    return cnt / Wn


def pi_group_concentration(N, group, kL, kH):
    """Group concentration: kL from group L and kH from group H, uniform within a group."""
    group = np.asarray(group)
    nL = int((group == 0).sum())
    nH = int((group == 1).sum())
    assert 0 <= kL <= nL and 0 <= kH <= nH
    pi = np.where(group == 0, kL / nL, kH / nH)
    return pi


# ============================================================
# Invariant checks
# ============================================================
def check_invariants(N, k, pi, kind, verbose=False):
    """Check the matched marginal, Var(C) and budget balance; return them in a dict."""
    pi = np.asarray(pi, float)
    EC = float(pi.sum())
    if kind == "sizek":
        varC = 0.0                              # C is identically k
    elif kind == "independent":
        varC = float((pi * (1 - pi)).sum())     # Poisson-binomial
    elif kind == "fixed":
        varC = 0.0
    else:
        raise ValueError(kind)
    # budget balance: total charge equals total congestion cost, for every C
    bb = max(abs(N * S.charge(C, N) - S.GAMMA_N * C * C / N) for C in range(N + 1))
    res = dict(EC=EC, EC_err=abs(EC - k), varC=varC, budget_err=bb)
    if verbose:
        print(f"    E[C]={EC:.12f} (error {res['EC_err']:.2e})  "
              f"Var(C)={varC:.2e}  budget-balance error={bb:.2e}")
    return res


# ============================================================
# Self-test: with the heterogeneity removed, do we reproduce the four arms exactly?
# ============================================================
def _selftest():
    import four_arm as F
    print("=" * 72)
    print("evaluator self-test: agreement with the four arms at delta = 0, delta_y = 0")
    print("=" * 72)
    ok = True
    for N in (8, 16):
        degr = np.full(N, S.DEGR)
        py = np.full(N, S.PY)
        for k in range(1, N):
            Wc, pc = F.arm_C(N, k)
            Wh, ph = eval_sizek(N, k, pi_uniform(N, k), degr, py)
            Wb, pb = F.arm_B(N, k)
            Wi, pi_ = eval_independent(N, np.full(N, k / N), degr, py)
            Wa, pa = F.arm_A(N, k)
            Wf, pf = eval_fixed(N, k, degr, py)
            Wd, pd = F.arm_D(N, k)
            Wr, pr = eval_sizek(N, k, pi_rotation(N, k), degr, py)
            e = max(abs(Wc - Wh), abs(pc - ph), abs(Wb - Wi), abs(pb - pi_),
                    abs(Wa - Wf), abs(pa - pf), abs(Wd - Wr), abs(pd - pr))
            if e > 1e-11:
                ok = False
                print(f"  [FAIL] N={N} k={k} largest difference={e:.2e}")
        print(f"  N={N}: (W, p*) of UNI/IND/FIX/ROT match the four arms at every k "
              f"[{'OK' if ok else 'FAIL'}]")

    # inclusion probabilities: recursion against full enumeration
    rng = np.random.default_rng(0)
    worst = 0.0
    for N, k in ((8, 3), (8, 5), (10, 4)):
        w = np.exp(rng.normal(0, 0.7, N))
        worst = max(worst, np.abs(inclusion_probs(w, k)
                                  - inclusion_probs_bruteforce(w, k)).max())
    print(f"  inclusion probabilities, recursion vs enumeration: largest difference={worst:.2e} "
          f"[{'OK' if worst < 1e-12 else 'FAIL'}]")

    # attribute weighting at beta = 0 must coincide with UNI
    degr = np.array([0.06] * 4 + [0.14] * 4)
    d0 = np.abs(pi_attribute_weighted(8, 3, degr, 0.0) - pi_uniform(8, 3)).max()
    print(f"  attribute weighting at beta=0 equals UNI: largest difference={d0:.2e} "
          f"[{'OK' if d0 < 1e-13 else 'FAIL'}]")
    return ok


if __name__ == "__main__":
    _selftest()
