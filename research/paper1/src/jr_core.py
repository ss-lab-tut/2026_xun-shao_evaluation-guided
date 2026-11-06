"""Core of the journal-revision audit (P0): an independent per-DER evaluator, the
realizability LP for exactly-k recommendation, the construction of an explicit
recommendation lottery, Border-type checks, and a full joint-chain verifier.

Written independently of release/src; release/src is imported only to compare against
(``release_group_eval``). Model constants are read from synthesis.py.
"""
import pathlib
import sys
from itertools import product, combinations

import numpy as np
from scipy.optimize import linprog
from scipy.stats import binom

# release/src of this repository (journal_revision used a byte-identical copy, vendor_release/)
VENDOR = pathlib.Path(__file__).resolve().parents[3] / "release" / "src"
sys.path.insert(0, str(VENDOR))
import synthesis as S        # noqa: E402

G = S.GAMMA_D
PRICE = S.PI
TYPES = [("L", 0), ("L", 1), ("H", 0), ("H", 1)]


class Env:
    def __init__(self, N, k, delta, delta_y, pz=None):
        assert N % 2 == 0
        self.N, self.k, self.delta, self.delta_y = N, k, delta, delta_y
        self.nL = self.nH = N // 2
        self.degr = (S.DEGR - delta, S.DEGR + delta)
        self.py = (S.PY + delta_y, S.PY - delta_y)
        self.pz = S.PZ if pz is None else np.asarray(pz)

    def name(self):
        return f"N={self.N} k={self.k} d={self.delta:.2f}"

    def n(self, g):
        return self.nL if g == 0 else self.nH


def _charge(C, N):
    return S.GAMMA_N * C * C / (N * N)


def _base(a, x, z, C, N, degr):
    if a == 1:
        return PRICE[z] - 2 * S.KAPPA * (C / N) - (degr if x == 1 else S.C_BUY)
    return S.V_HOLD


def _nx(a, x, y):
    return 0 if a == 1 else (1 if (y == 1 or x == 1) else 0)


# ------------------------------------------------------------------
# Independent per-DER evaluator
# ------------------------------------------------------------------
def der_eval(env, g, pi0, pi1, mode="exact", k=None, tol=0.0):
    """One DER of group g with P(rec = SELL | z = 1, y) = (pi0, pi1), HOLD at z = 0.

    mode = 'exact': information sets of probability <= tol are excluded from the maximum
                    (tol = 0: exactly-zero probability only; release/ uses 1e-15);
    mode = 'limit': every information set is included (the limit from the interior).
    Returns dict(w, p, Vf, binding, gains).
    """
    N = env.N
    k = env.k if k is None else k
    degr, py, pz = env.degr[g], env.py[g], env.pz
    rp = {(0, 0): 0.0, (0, 1): 0.0, (1, 0): pi0, (1, 1): pi1}

    def C_of(z, rec, a):
        cm = (k - 1 if rec == 1 else k) if z == 1 else 0
        return cm + (1 if a == 1 else 0)

    def ER(z, rec, x, a):
        C = C_of(z, rec, a)
        return _base(a, x, z, C, N, degr) - _charge(C, N)

    def wt(z, y, rec):
        p_y = py if y == 1 else 1 - py
        return p_y * (rp[(z, y)] if rec == 1 else 1 - rp[(z, y)])

    idx = lambda x, z: 2 * x + z
    A = np.eye(4)
    b = np.zeros(4)
    P = np.zeros((4, 4))
    rbar = np.zeros(4)
    for x, z, y, rec in product((0, 1), (0, 1), (0, 1), (0, 1)):
        w = wt(z, y, rec)
        if w == 0.0:
            continue
        r = idx(x, z)
        b[r] += w * ER(z, rec, x, rec)
        rbar[r] += w * ER(z, rec, x, rec)
        x2 = _nx(rec, x, y)
        for z2 in (0, 1):
            A[r, idx(x2, z2)] -= w * G * pz[z, z2]
            P[r, idx(x2, z2)] += w * pz[z, z2]
    Vf = np.linalg.solve(A, b).reshape(2, 2)
    M = np.vstack([(P.T - np.eye(4))[:3], np.ones(4)])
    d = np.linalg.solve(M, np.array([0.0, 0.0, 0.0, 1.0]))
    wv = float(d @ rbar)

    gains = {}
    for x, z, y, rec in product((0, 1), (0, 1), (0, 1), (0, 1)):
        w = wt(z, y, rec)
        if mode == "exact" and w <= tol:
            continue
        if mode == "limit" and z == 0 and rec == 1:
            continue  # SELL is never recommended at z = 0 in this class, not a face

        def val(a):
            return ER(z, rec, x, a) + G * float(pz[z] @ Vf[_nx(a, x, y)])
        gains[(x, z, y, rec)] = val(1 - rec) - val(rec)
    key = max(gains, key=gains.get)
    p = max(0.0, gains[key])
    return dict(w=wv, p=p, Vf=Vf, binding=key, gains=gains, d=d.reshape(2, 2))


def evaluate(env, pi, mode="exact", tol=0.0):
    """W and p* of pi = (piL0, piL1, piH0, piH1); groups as in Proposition 2."""
    eL = der_eval(env, 0, pi[0], pi[1], mode, tol=tol)
    eH = der_eval(env, 1, pi[2], pi[3], mode, tol=tol)
    W = env.nL * eL["w"] + env.nH * eH["w"]
    if eL["p"] >= eH["p"]:
        bind = ("L",) + eL["binding"]
    else:
        bind = ("H",) + eH["binding"]
    return dict(W=W, p=max(eL["p"], eH["p"]), binding=bind, L=eL, H=eH)


def compliance_value(env, ev_group, g, z=1):
    """gamma_d * E_{z'|z}[Vf(1, z') - Vf(0, z')] (the quantity behind 0.6460)."""
    Vf = ev_group["Vf"]
    return float(G * env.pz[z] @ (Vf[1] - Vf[0]))


def release_group_eval(env, g, pi0, pi1):
    import design_class as DC
    return DC.group_eval(env.N, env.k, env.degr[g], env.py[g], pi0, pi1, env.pz)


# ------------------------------------------------------------------
# Profiles, realizability LP, construction
# ------------------------------------------------------------------
def profiles(env):
    """All m = (mL, mH) (numbers with y = 1) with probability and type counts."""
    out = []
    for mL in range(env.nL + 1):
        for mH in range(env.nH + 1):
            pm = binom.pmf(mL, env.nL, env.py[0]) * binom.pmf(mH, env.nH, env.py[1])
            cnt = np.array([env.nL - mL, mL, env.nH - mH, mH], dtype=float)
            out.append(((mL, mH), pm, cnt))
    return out


def p_m_given_type(env, m, tau):
    """P(profile m | a given DER has type tau)."""
    g, y = TYPES[tau]
    mL, mH = m
    if g == "L":
        own, oth = (mL - y, env.nL - 1, env.py[0]), (mH, env.nH, env.py[1])
    else:
        own, oth = (mH - y, env.nH - 1, env.py[1]), (mL, env.nL, env.py[0])
    if own[0] < 0 or own[0] > own[1]:
        return 0.0
    return binom.pmf(own[0], own[1], own[2]) * binom.pmf(oth[0], oth[1], oth[2])


def realizability_lp(env, pi, return_r=False):
    """min t s.t. per-profile exactly-k, |marginal - pi| <= t. Returns (t*, r or None)."""
    prof = profiles(env)
    var = []                                   # (profile index, tau)
    for j, (m, pm, cnt) in enumerate(prof):
        for tau in range(4):
            if cnt[tau] > 0:
                var.append((j, tau))
    nv = len(var) + 1
    A_eq, b_eq = [], []
    for j, (m, pm, cnt) in enumerate(prof):
        row = np.zeros(nv)
        for v, (jj, tau) in enumerate(var):
            if jj == j:
                row[v] = cnt[tau]
        A_eq.append(row)
        b_eq.append(env.k)
    A_ub, b_ub = [], []
    for tau in range(4):
        row = np.zeros(nv)
        for v, (j, t2) in enumerate(var):
            if t2 == tau:
                row[v] = p_m_given_type(env, prof[j][0], tau)
        r1 = row.copy(); r1[-1] = -1.0
        r2 = -row.copy(); r2[-1] = -1.0
        A_ub += [r1, r2]
        b_ub += [pi[tau], -pi[tau]]
    c = np.zeros(nv); c[-1] = 1.0
    bounds = [(0, 1)] * len(var) + [(0, None)]
    res = linprog(c, A_ub=np.array(A_ub), b_ub=np.array(b_ub), A_eq=np.array(A_eq),
                  b_eq=np.array(b_eq), bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    t = float(res.x[-1])
    if not return_r:
        return t, None
    r = {}
    for v, (j, tau) in enumerate(var):
        r[(prof[j][0], tau)] = float(res.x[v])
    return t, r


def construct(env, r):
    """Explicit mechanism from r: for each profile m a lottery over per-type counts c
    (systematic rounding of n_tau(m) r_tau(m)), then uniform selection within type.
    Returns {m: [(prob, counts)]}."""
    mech = {}
    for m, pm, cnt in profiles(env):
        e = np.array([cnt[t] * r.get((m, t), 0.0) for t in range(4)])
        e = np.clip(e, 0, cnt)
        # absorb the LP's residual (|sum - k| ~ 1e-9) into unsaturated types, then snap
        # near-integer cumulative sums so that rounding never creates sliver outcomes
        for _ in range(10):
            res_ = env.k - e.sum()
            free = (e < cnt - 1e-12) if res_ > 0 else (e > 1e-12)
            if abs(res_) < 1e-15 or not free.any():
                break
            e[free] += res_ / free.sum()
            e = np.clip(e, 0, cnt)
        E = np.concatenate([[0.0], np.cumsum(e)])
        Er = np.round(E)
        E = np.where(np.abs(E - Er) < 1e-9, Er, E)
        E[-1] = env.k
        # u in [0,1): c_tau = #{j : E[tau] <= j + u < E[tau+1]}
        bps = sorted(set([0.0, 1.0] + [float(v - np.floor(v)) for v in E]))
        lot = []
        for lo, hi in zip(bps[:-1], bps[1:]):
            if hi - lo <= 1e-15:
                continue
            # (sliver intervals cannot occur after snapping, but guard anyway)
            u = 0.5 * (lo + hi)
            c = [int(np.floor(E[t + 1] - u + 1 - 1e-12)) - int(np.floor(E[t] - u + 1 - 1e-12))
                 for t in range(4)]
            lot.append((hi - lo, np.array(c)))
        mech[m] = lot
    return mech


def induced_pi(env, mech):
    pi = np.zeros(4)
    for tau in range(4):
        for m, pm, cnt in profiles(env):
            if cnt[tau] == 0:
                continue
            q = sum(pr * c[tau] / cnt[tau] for pr, c in mech[m])
            pi[tau] += p_m_given_type(env, m, tau) * q
    return pi


def check_mechanism(env, mech):
    """Every lottery outcome selects exactly k and respects type counts."""
    worst = 0.0
    for m, pm, cnt in profiles(env):
        tot = sum(pr for pr, _ in mech[m])
        worst = max(worst, abs(tot - 1))
        for pr, c in mech[m]:
            if c.sum() != env.k or (c < 0).any() or (c > cnt).any():
                return False, m
    return worst < 1e-12, None


# ------------------------------------------------------------------
# Border-type conditions
# ------------------------------------------------------------------
def _pmf_sum_bern(ps):
    d = np.array([1.0])
    for p in ps:
        d = np.convolve(d, [1 - p, p])
    return d


def border_symmetric(env, pi):
    """32 group-symmetric Border-type inequalities (16 type subsets, ceiling and floor).
    Returns the largest violation (<= 0 means all hold)."""
    pyv = [1 - env.py[0], env.py[0], 1 - env.py[1], env.py[1]]
    ng = [env.nL, env.nL, env.nH, env.nH]
    worst = -np.inf
    for mask in range(16):
        S_ = [t for t in range(4) if mask >> t & 1]
        lhs = sum(ng[t] * pyv[t] * pi[t] for t in S_)
        # N_S = number of DERs whose type is in S: sum of Bernoullis
        ps = []
        for g, n_g in ((0, env.nL), (1, env.nH)):
            q = sum(pyv[t] for t in S_ if t // 2 == g)
            ps += [q] * n_g
        d = _pmf_sum_bern(ps)
        n = np.arange(len(d))
        ceil = float(d @ np.minimum(env.k, n))
        floor = float(d @ np.maximum(0, env.k - (env.N - n)))
        worst = max(worst, lhs - ceil, floor - lhs)
    return worst


def border_full(env, pi):
    """All agent-specific collections, reduced by within-group symmetry to the numbers of
    DERs of each group choosing each of the 4 subsets of {y=0, y=1}."""
    pyv = [[1 - env.py[0], env.py[0]], [1 - env.py[1], env.py[1]]]
    subs = [(), (0,), (1,), (0, 1)]

    def comps(n):
        for a in range(n + 1):
            for b in range(n - a + 1):
                for c in range(n - a - b + 1):
                    yield (a, b, c, n - a - b - c)
    worst = -np.inf
    for cL in comps(env.nL):
        for cH in comps(env.nH):
            lhs, ps = 0.0, []
            for g, cg in ((0, cL), (1, cH)):
                for si, cnt in enumerate(cg):
                    q = sum(pyv[g][y] for y in subs[si])
                    lhs += cnt * sum(pyv[g][y] * pi[2 * g + y] for y in subs[si])
                    ps += [q] * cnt
            d = _pmf_sum_bern(ps)
            n = np.arange(len(d))
            ceil = float(d @ np.minimum(env.k, n))
            floor = float(d @ np.maximum(0, env.k - (env.N - n)))
            worst = max(worst, lhs - ceil, floor - lhs)
    return worst


# ------------------------------------------------------------------
# Full joint-chain verifier (small N), independent of Proposition 2
# ------------------------------------------------------------------
def joint_verify(env, mech):
    """Builds the chain on (x in {0,1}^N, z) with the explicit mechanism (per-type count
    lottery, uniform within type), computes every DER's discounted compliant value on the
    joint state, the stationary welfare, and the one-shot deviation gain at every joint
    state with recommendation; groups gains by information set (g, x_i, z, y_i, rec_i)."""
    N, k = env.N, env.k
    group = [0] * env.nL + [1] * env.nH
    X = list(product((0, 1), repeat=N))
    ns = len(X) * 2
    sid = {(x, z): i for i, (x, z) in enumerate(product(X, (0, 1)))}
    Y = list(product((0, 1), repeat=N))

    def ppy(y):
        return np.prod([env.py[group[i]] if y[i] else 1 - env.py[group[i]] for i in range(N)])

    def sel_dist(y):
        """Distribution over selected sets at z = 1 for profile y."""
        mL = sum(y[i] for i in range(N) if group[i] == 0)
        mH = sum(y[i] for i in range(N) if group[i] == 1)
        typ = [2 * group[i] + y[i] for i in range(N)]
        members = [[i for i in range(N) if typ[i] == t] for t in range(4)]
        out = {}
        for pr, c in mech[(mL, mH)]:
            choices = [list(combinations(members[t], int(c[t]))) for t in range(4)]
            nways = np.prod([len(ch) for ch in choices])
            for combo in product(*choices):
                Sset = frozenset(i for part in combo for i in part)
                out[Sset] = out.get(Sset, 0.0) + pr / nways
        return out

    events = []      # (z, y, Sset, prob of (y, S) given z)
    for y in Y:
        py_ = ppy(y)
        events.append((0, y, frozenset(), py_))
        for Sset, pr in sel_dist(y).items():
            events.append((1, y, Sset, py_ * pr))

    def reward(i, x, z, C, a):
        return _base(a, x[i], z, C, N, env.degr[group[i]]) - _charge(C, N)

    P = np.zeros((ns, ns))
    R = np.zeros((N, ns))
    for (x, z), s in sid.items():
        for (ze, y, Sset, pr) in events:
            if ze != z:
                continue
            a = [1 if i in Sset else 0 for i in range(N)]
            C = sum(a)
            x2 = tuple(_nx(a[i], x[i], y[i]) for i in range(N))
            for i in range(N):
                R[i, s] += pr * reward(i, x, z, C, a[i])
            for z2 in (0, 1):
                P[s, sid[(x2, z2)]] += pr * env.pz[z, z2]
    V = np.linalg.solve(np.eye(ns) - G * P, R.T)          # ns x N
    M = np.vstack([(P.T - np.eye(ns))[:-1], np.ones(ns)])
    rhs = np.zeros(ns); rhs[-1] = 1.0
    d = np.linalg.solve(M, rhs)
    W = float(sum(d @ R[i] for i in range(N)))

    gains = {}       # info set -> list of (weight, gain)
    for (x, z), s in sid.items():
        for (ze, y, Sset, pr) in events:
            if ze != z:
                continue
            a = [1 if i in Sset else 0 for i in range(N)]
            C = sum(a)
            for i in range(N):
                def q(ai):
                    aa = list(a); aa[i] = ai
                    Cd = sum(aa)
                    x2 = tuple(_nx(aa[j], x[j], y[j]) for j in range(N))
                    cont = sum(env.pz[z, z2] * V[sid[(x2, z2)], i] for z2 in (0, 1))
                    return reward(i, x, z, Cd, ai) + G * cont
                gain = q(1 - a[i]) - q(a[i])
                I = (group[i], x[i], z, y[i], a[i])
                gains.setdefault(I, []).append((d[s] * pr, gain))
    spread = max(max(g for _, g in v) - min(g for _, g in v) for v in gains.values())
    pstar = max(0.0, max(max(g for _, g in v) for v in gains.values()))
    # values per DER as a function of (x_i, z) only?
    vdev = 0.0
    for i in range(N):
        for xi, z in product((0, 1), (0, 1)):
            vals = [V[sid[(x, z)], i] for x in X if x[i] == xi]
            vdev = max(vdev, max(vals) - min(vals))
    return dict(W=W, p=pstar, gain_spread=spread, value_spread=vdev, gains=gains, V=V,
                sid=sid, group=group)
