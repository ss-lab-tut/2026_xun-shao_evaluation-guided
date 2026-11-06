"""Phase 4.2: exact evaluation when each household's generation is a two-state Markov chain
(reports/phase42_markov_model.md).

Model. Groups g in {L, H} of sizes n_L, n_H. y_{i,t+1} | y_{i,t} ~ Markov with
a_g = P(y'=1 | y=1), b_g = P(y'=1 | y=0); conditionally independent across households (no common
shock) and independent of the price chain z. a_g = b_g = p_g recovers the independent model.
A mechanism sees the public types tau_i = (g_i, y_{i,t-1}, y_{i,t}) of all households (a mechanism of
the original class uses only (g_i, y_{i,t})) and recommends SELL to exactly k households when z = 1.
Battery dynamics, rewards and the one-shot deviation gains are those of the original model.

Why the original reduction fails. With Markov y the type profile is persistent, so a household's own
recommendation today is informative about tomorrow's profile; the household's continuation value
depends on the other households' (persistent) states. The interim marginals pi_tau no longer
summarise the mechanism. We therefore evaluate one household exactly on the augmented state
    s = (x, z, y_prev, c_L, c_H),   c_g = number of OTHER households in g with y_{t-1} = 1,
which is a finite Markov chain under compliance (others' y evolve independently of the own x).

Beliefs for p*. A household is taken to know s's own part (x, z, y_prev) and observe (y, rec); its
belief over the others' counts is the stationary conditional distribution given (x, z, y_prev, y, rec).
A household that also conditions on its longer own history (e.g. past recommendations, which are
informative about the persistent profile) may have different temptations; those are not evaluated."""
from itertools import product

import numpy as np
from scipy.stats import binom

import enf as E

J = E.J
S = E.S


class MarkovEnv:
    def __init__(self, env, a, b):
        """env: jr_core.Env (sizes, k, degradation, P_Z; env.py is the stationary p_g, used only for
        reference); a, b: (a_L, a_H), (b_L, b_H)."""
        self.env = env
        self.N, self.k = env.N, env.k
        self.n = (env.nL, env.nH)
        self.a, self.b = tuple(map(float, a)), tuple(map(float, b))
        self.P = np.asarray(env.pz, float)
        self.p_stat = tuple(b_ / (1 - a_ + b_) for a_, b_ in zip(self.a, self.b))


def markov_params(p, rho):
    """a, b of a stationary-p chain with lag-1 autocorrelation rho (= a - b)."""
    return p + (1 - p) * rho, p * (1 - rho)


# ---------------------------------------------------------------- mechanisms as r(own type, profile)
class Lottery4:
    """A mechanism of the original class: {(mL, mH): [(prob, counts of (L0, L1, H0, H1))]}."""

    def __init__(self, me, mech):
        nL, nH = me.n
        self.r = np.zeros((2, 2, nL + 1, nH + 1))
        for (mL, mH), lot in mech.items():
            cnt = (nL - mL, mL, nH - mH, mH)
            for tau in range(4):
                if cnt[tau] > 0:
                    g, y = divmod(tau, 2)
                    self.r[g, y, mL, mH] = sum(p * c[tau] for p, c in lot) / cnt[tau]

    def __call__(self, g, yp, y, n8):
        mL = n8[..., 0, 0, 1] + n8[..., 0, 1, 1]
        mH = n8[..., 1, 0, 1] + n8[..., 1, 1, 1]
        return self.r[g, y, mL, mH]


class Priority8:
    """Exactly-k priority rule: types with lower rank are recommended SELL first; within the boundary
    rank the slots are shared uniformly at random. rank: array (2, 2, 2) over (g, y_prev, y)."""

    def __init__(self, rank, label=""):
        self.rank = np.asarray(rank, float)
        self.label = label

    def __call__(self, g, yp, y, n8, k):
        rk = self.rank
        own = rk[g, yp, y]
        flat = n8.reshape(n8.shape[:-3] + (8,))
        rr = rk.reshape(8)
        higher = (flat * (rr < own)).sum(-1)
        equal = (flat * (rr == own)).sum(-1)
        return np.clip((k - higher) / np.maximum(equal, 1), 0.0, 1.0)


def lexicographic_rules(use_history=True):
    """All lexicographic priority orders over a subset of the attributes (g, y_prev, y) with a
    direction for each attribute. use_history=False restricts to attributes (g, y)."""
    attrs = ("g", "yp", "y") if use_history else ("g", "y")
    rules = []
    from itertools import permutations
    for r_ in range(1, len(attrs) + 1):
        for order in permutations(attrs, r_):
            for dirs in product((0, 1), repeat=r_):
                rank = np.zeros((2, 2, 2))
                for g, yp, y in product((0, 1), repeat=3):
                    val = {"g": g, "yp": yp, "y": y}
                    key = 0
                    for at, dr in zip(order, dirs):
                        key = key * 2 + (val[at] if dr == 0 else 1 - val[at])
                    rank[g, yp, y] = key
                lab = ">".join(f"{at}={'0' if dr == 0 else '1'}" for at, dr in zip(order, dirs))   # value sold first
                rules.append(Priority8(rank, lab))
    return rules


# ---------------------------------------------------------------- exact evaluation of one household
def _rewards(me, g):
    N, k = me.N, me.k
    d = me.env.degr[g]
    rS = lambda x: J._base(1, x, 1, k, N, d) - J._charge(k, N)
    rH1 = S.V_HOLD - J._charge(k, N)
    return rS, rH1, S.V_HOLD


def group_eval(me, mech, g, need_gains=True):
    """Exact stationary welfare per household of group g, compliant value function and the one-shot
    deviation gains by information set (x, z, y_prev, y, rec). mech(g, yp, y, n8[, k])."""
    nL, nH = me.n
    o = [nL - (g == 0), nH - (g == 1)]                      # others per group
    a, b = me.a, me.b
    P, G = me.P, J.G
    k = me.k
    nS = 2 * 2 * 2 * (o[0] + 1) * (o[1] + 1)

    def sid(x, z, yp, cL, cH):
        return ((((x * 2 + z) * 2 + yp) * (o[0] + 1) + cL) * (o[1] + 1)) + cH
    T = np.zeros((nS, nS))
    R = np.zeros(nS)
    rS, rH1, rH0 = _rewards(me, g)
    # per (yp, cL, cH, y): distribution over (c11L, c01L, c11H, c01H) and the SELL probability
    pre = {}
    for yp, cL, cH in product((0, 1), range(o[0] + 1), range(o[1] + 1)):
        pmf = []
        for gg, c in ((0, cL), (1, cH)):
            p11 = binom.pmf(np.arange(c + 1), c, a[gg])
            p01 = binom.pmf(np.arange(o[gg] - c + 1), o[gg] - c, b[gg])
            pmf.append((p11, p01))
        c11L, c01L, c11H, c01H = np.meshgrid(np.arange(cL + 1), np.arange(o[0] - cL + 1),
                                             np.arange(cH + 1), np.arange(o[1] - cH + 1), indexing="ij")
        w = (pmf[0][0][:, None, None, None] * pmf[0][1][None, :, None, None] *
             pmf[1][0][None, None, :, None] * pmf[1][1][None, None, None, :])
        nxtL, nxtH = (c11L + c01L).ravel(), (c11H + c01H).ravel()
        for y in (0, 1):
            py = (a[g] if yp == 1 else b[g]) if y == 1 else (1 - (a[g] if yp == 1 else b[g]))
            n8 = np.zeros(c11L.shape + (2, 2, 2), int)
            for gg, c, c11, c01 in ((0, cL, c11L, c01L), (1, cH, c11H, c01H)):
                n8[..., gg, 1, 1] = c11
                n8[..., gg, 1, 0] = c - c11
                n8[..., gg, 0, 1] = c01
                n8[..., gg, 0, 0] = o[gg] - c - c01
            n8[..., g, yp, y] += 1
            try:
                r = mech(g, yp, y, n8, k)
            except TypeError:
                r = mech(g, yp, y, n8)
            pre[(yp, cL, cH, y)] = (py, w.ravel(), np.asarray(r, float).ravel(), nxtL, nxtH)
    for x, z, yp, cL, cH in product((0, 1), (0, 1), (0, 1), range(o[0] + 1), range(o[1] + 1)):
        i = sid(x, z, yp, cL, cH)
        for y in (0, 1):
            py, w, r, nL_, nH_ = pre[(yp, cL, cH, y)]
            if z == 1:
                ps = py * w * r
                ph = py * w * (1 - r)
                R[i] += ps.sum() * rS(x) + ph.sum() * rH1
                xh = 1 if (x == 1 or y == 1) else 0
                for z2 in (0, 1):
                    np.add.at(T[i], sid(0, z2, y, 0, 0) + nL_ * (o[1] + 1) + nH_, P[z, z2] * ps)
                    np.add.at(T[i], sid(xh, z2, y, 0, 0) + nL_ * (o[1] + 1) + nH_, P[z, z2] * ph)
            else:
                pw = py * w
                R[i] += pw.sum() * rH0
                xh = 1 if (x == 1 or y == 1) else 0
                for z2 in (0, 1):
                    np.add.at(T[i], sid(xh, z2, y, 0, 0) + nL_ * (o[1] + 1) + nH_, P[z, z2] * pw)
    # stationary distribution and welfare
    A = T.T - np.eye(nS)
    A[-1, :] = 1.0
    rhs = np.zeros(nS); rhs[-1] = 1.0
    mu = np.linalg.solve(A, rhs)
    w_g = float(mu @ R)
    out = dict(w=w_g, mu=mu, nS=nS)
    # state-of-charge and empty-SELL statistics
    xs = np.array([x for x, z, yp, cL, cH in product((0, 1), (0, 1), (0, 1), range(o[0] + 1), range(o[1] + 1))])
    out["P_charged"] = float(mu[xs == 1].sum())
    if not need_gains:
        return out
    V = np.linalg.solve(np.eye(nS) - G * T, R)
    Dv = {}
    for z2, y, cL2, cH2 in product((0, 1), (0, 1), range(o[0] + 1), range(o[1] + 1)):
        Dv[(z2, y, cL2, cH2)] = V[sid(1, z2, y, cL2, cH2)] - V[sid(0, z2, y, cL2, cH2)]
    Dz = np.zeros((2, 2, o[0] + 1, o[1] + 1))
    for (z2, y, cL2, cH2), v in Dv.items():
        Dz[z2, y, cL2, cH2] = v
    acc = {}
    sell_w, sell_empty_w = 0.0, 0.0
    for x, z, yp, cL, cH in product((0, 1), (0, 1), (0, 1), range(o[0] + 1), range(o[1] + 1)):
        m = mu[sid(x, z, yp, cL, cH)]
        if m <= 0:
            continue
        for y in (0, 1):
            py, w, r, nL_, nH_ = pre[(yp, cL, cH, y)]
            ED = P[z, 0] * Dz[0, y, nL_, nH_] + P[z, 1] * Dz[1, y, nL_, nH_]
            if z == 1:
                for rec, wr in ((1, py * w * r), (0, py * w * (1 - r))):
                    tot = m * wr.sum()
                    s_ = acc.setdefault((x, z, yp, y, rec), [0.0, 0.0])
                    s_[0] += tot
                    s_[1] += m * (wr * ED).sum()
                    if rec == 1:
                        sell_w += tot
                        if x == 0:
                            sell_empty_w += tot
            else:
                wr = py * w
                s_ = acc.setdefault((x, z, yp, y, 0), [0.0, 0.0])
                s_[0] += m * wr.sum()
                s_[1] += m * (wr * ED).sum()
    gains = {}
    N, d = me.N, me.env.degr[g]
    for (x, z, yp, y, rec), (wt, sED) in acc.items():
        dev = 1 - rec

        def imm(act):
            Cm = ((k - 1 if rec == 1 else k) if z == 1 else 0) + act
            return J._base(act, x, z, Cm, N, d) - J._charge(Cm, N)
        nx = lambda act: 0 if act == 1 else (1 if (x == 1 or y == 1) else 0)
        EDc = sED / wt if wt > 0 else 0.0
        gains[(x, z, yp, y, rec)] = dict(prob=wt, gain=imm(dev) - imm(rec) + G * (nx(dev) - nx(rec)) * EDc)
    ex = [v["gain"] for v in gains.values() if v["prob"] > 0]
    out.update(gains=gains, p_exact=float(max(0.0, max(ex))), p_limit=float(max(0.0, max(v["gain"] for v in gains.values()))),
               binding=max((kk for kk, v in gains.items() if v["prob"] > 0), key=lambda kk: gains[kk]["gain"]),
               P_empty_given_sell=sell_empty_w / sell_w if sell_w > 0 else None, P_sell=sell_w)
    return out


def evaluate(me, mech, need_gains=True):
    eL = group_eval(me, mech, 0, need_gains)
    eH = group_eval(me, mech, 1, need_gains)
    W = me.n[0] * eL["w"] + me.n[1] * eH["w"]
    out = dict(W=W, L=eL, H=eH)
    if need_gains:
        out["p"] = max(eL["p_exact"], eH["p_exact"])
        out["binding"] = ("L",) + eL["binding"] if eL["p_exact"] >= eH["p_exact"] else ("H",) + eH["binding"]
        out["P_empty_given_sell"] = (me.n[0] * eL["P_sell"] * eL["P_empty_given_sell"] + me.n[1] * eH["P_sell"] * eH["P_empty_given_sell"]) / \
            (me.n[0] * eL["P_sell"] + me.n[1] * eH["P_sell"])
        out["P_charged"] = (me.n[0] * eL["P_charged"] + me.n[1] * eH["P_charged"]) / me.N
    return out


class Lottery4History:
    """A mechanism of the original class with a history refinement: the per-type numbers of SELL
    recommendations c_(g,y) are drawn from the original lottery (unchanged), and within each type
    (g, y) the households with y_prev = `prefer` are recommended first (uniformly within the
    boundary). Exactly k; under independent y it has the same welfare as the original mechanism."""

    def __init__(self, me, mech, prefer=1):
        nL, nH = me.n
        J_ = max(len(v) for v in mech.values())
        self.pr = np.zeros((nL + 1, nH + 1, J_))
        self.c = np.zeros((nL + 1, nH + 1, J_, 4))
        for (mL, mH), lot in mech.items():
            for j, (p, c) in enumerate(lot):
                self.pr[mL, mH, j] = p
                self.c[mL, mH, j] = c
        self.prefer = prefer

    def __call__(self, g, yp, y, n8):
        mL = n8[..., 0, 0, 1] + n8[..., 0, 1, 1]
        mH = n8[..., 1, 0, 1] + n8[..., 1, 1, 1]
        tau = 2 * g + y
        pr = self.pr[mL, mH]                         # (..., J)
        c = self.c[mL, mH][..., tau]                 # (..., J)
        n_pref = n8[..., g, self.prefer, y][..., None]
        n_oth = n8[..., g, 1 - self.prefer, y][..., None]
        if yp == self.prefer:
            r = np.minimum(1.0, c / np.maximum(n_pref, 1))
        else:
            r = np.maximum(0.0, c - n_pref) / np.maximum(n_oth, 1)
        return (pr * r).sum(-1)


# ---------------------------------------------------------------- simulation (validation, real series)
def allocate(mech, types, k, rng):
    """One period of recommendation from a mechanism object. types: array (n, 3) of (g, y_prev, y).
    Returns the 0/1 vector of SELL recommendations (exactly k)."""
    n = len(types)
    g, yp, y = types[:, 0], types[:, 1], types[:, 2]
    if isinstance(mech, Priority8):
        key = mech.rank[g, yp, y] + rng.random(n) * 0.5        # ties at random
        rec = np.zeros(n, int)
        rec[np.argsort(key, kind="stable")[:k]] = 1
        return rec
    mL, mH = int(((g == 0) & (y == 1)).sum()), int(((g == 1) & (y == 1)).sum())
    if isinstance(mech, (Lottery4Sim,)):
        lot = mech.mech[(mL, mH)]
        u, acc, cnt = rng.random(), 0.0, lot[-1][1]
        for p, c in lot:
            acc += p
            if u <= acc:
                cnt = c
                break
        rec = np.zeros(n, int)
        for tau in range(4):
            gg, yy = divmod(tau, 2)
            idx = np.flatnonzero((g == gg) & (y == yy))
            if cnt[tau] == 0:
                continue
            if mech.prefer is None:
                sel = rng.choice(idx, size=int(cnt[tau]), replace=False)
            else:
                key = (yp[idx] != mech.prefer).astype(float) + rng.random(len(idx)) * 0.5
                sel = idx[np.argsort(key)[:int(cnt[tau])]]
            rec[sel] = 1
        return rec
    raise TypeError(type(mech))


class Lottery4Sim:
    def __init__(self, mech, prefer=None):
        self.mech, self.prefer = mech, prefer
