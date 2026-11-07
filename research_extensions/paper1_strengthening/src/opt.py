"""Enforcement-aware design: max W over R or F subject to p*(pi) <= pbar.

Coordinates: t = expected number of SELL recommendations to group L at z = 1 (s_L = t / n_L,
s_H = (k - t) / n_H), and a_L, a_H. For fixed s, welfare is nondecreasing in a (Lemma 1) and
the set {a : p_g <= pbar} is an interval [a_lo, a_hi] (Proposition 3), so
  * over R:  a_g = min(a_max(s_g), a_hi_g(s_g)) is optimal for every t; one search over t;
  * over F:  for fixed (t, a_L) the realizable a_H form an interval [A_min, A_max] (projection
             of the realizability polytope; two LPs), and a_H = min(A_max, a_hi_H) is optimal;
             a search over (t, a_L).
p is the closure (limit) p*, which is >= the exact p* on faces, so every returned point
satisfies the exact constraint as well.
"""
import numpy as np
from scipy.optimize import linprog

import enf as E

J = E.J
MARGIN = 1e-9


def hand_design(env, frozen):
    import evaluator as H
    N, k, nL, nH = env.N, env.k, env.nL, env.nH
    degr = np.array([env.degr[0]] * nL + [env.degr[1]] * nH)
    pia = H.pi_attribute_weighted(N, k, degr, frozen["beta_star"])
    pa = np.array([pia[0], pia[0], pia[-1], pia[-1]])
    kL = int(np.clip(int(round(frozen["rho_star"] * k)), max(0, k - nH), min(k, nL)))
    pg = np.array([kL / nL, kL / nL, (k - kL) / nH, (k - kL) / nH])
    ea, eg = J.evaluate(env, pa), J.evaluate(env, pg)
    return (pa, ea, "ATTR") if ea["W"] >= eg["W"] else (pg, eg, "GRP")


def t_range(env):
    return max(0.0, env.k - env.nH), min(float(env.k), float(env.nL))


# ---------------------------------------------------------------- relaxed (R)
def solve_R(env, pbar, nt=2001):
    GL, GH = E.env_groups(env)
    tlo, thi = t_range(env)
    t = np.linspace(tlo, thi, nt)
    sL, sH = t / env.nL, (env.k - t) / env.nH
    out = []
    for Gr, s in ((GL, sL), (GH, sH)):
        lo, hi, ok = Gr.a_interval(s, pbar - MARGIN)
        amax = E.a_range(Gr.p, s)[1]
        a = np.where(ok, np.minimum(amax, hi), np.nan)
        out.append((Gr, s, a, ok))
    ok = out[0][3] & out[1][3]
    W = np.where(ok, env.nL * GL.W(sL, np.nan_to_num(out[0][2])) +
                 env.nH * GH.W(sH, np.nan_to_num(out[1][2])), -np.inf)
    if not np.isfinite(W).any():
        return None
    i = int(np.argmax(W))
    return dict(W=float(W[i]), t=float(t[i]), sL=float(sL[i]), sH=float(sH[i]),
                aL=float(out[0][2][i]), aH=float(out[1][2][i]),
                curve=dict(t=t, W=W))


# ---------------------------------------------------------------- realizable (F)
class Realizer:
    """LP data of Proposition 2 for one environment."""

    def __init__(self, env):
        self.env = env
        prof = J.profiles(env)
        self.prof = prof
        var = [(j, tau) for j, (m, pm, cnt) in enumerate(prof) for tau in range(4) if cnt[tau] > 0]
        self.var = var
        nv = len(var)
        Aeq = np.zeros((len(prof), nv))
        for v, (j, tau) in enumerate(var):
            Aeq[j, v] = prof[j][2][tau]
        self.Aeq, self.beq = Aeq, np.full(len(prof), float(env.k))
        Am = np.zeros((4, nv))
        for v, (j, tau) in enumerate(var):
            Am[tau, v] = J.p_m_given_type(env, prof[j][0], tau)
        self.Am = Am

    def _lp(self, c, Aeq_extra, beq_extra):
        res = linprog(c, A_eq=np.vstack([self.Aeq, Aeq_extra]),
                      b_eq=np.concatenate([self.beq, beq_extra]),
                      bounds=[(0, 1)] * len(self.var), method="highs")
        return res

    def aH_range(self, piL0, piL1):
        """Range of pi_H1 over F with pi_L fixed -> range of a_H."""
        Ae, be = self.Am[:2], np.array([piL0, piL1])
        r1 = self._lp(self.Am[3], Ae, be)
        if r1.status != 0:
            return None
        r2 = self._lp(-self.Am[3], Ae, be)
        if r2.status != 0:
            return None
        pH = self.env.py[1]
        return pH * (1 - (-r2.fun)), pH * (1 - r1.fun)     # (a_H min, a_H max)

    def aL_range(self, sL):
        """Range of a_L over F with s_L fixed."""
        pL = self.env.py[0]
        row = (1 - pL) * self.Am[0] + pL * self.Am[1]
        r1 = self._lp(self.Am[1], row[None], np.array([sL]))
        if r1.status != 0:
            return None
        r2 = self._lp(-self.Am[1], row[None], np.array([sL]))
        if r2.status != 0:
            return None
        return pL * (1 - (-r2.fun)), pL * (1 - r1.fun)


def _inner(env, R, GL, GH, t, pbar, na=17, refine=10):
    """Best a_L for fixed t over F with p <= pbar. Returns (W, aL, aH) or None."""
    sL, sH = t / env.nL, (env.k - t) / env.nH
    loL, hiL, okL = GL.a_interval(sL, pbar - MARGIN)
    loH, hiH, okH = GH.a_interval(sH, pbar - MARGIN)
    if not (okL[0] and okH[0]):
        return None
    rngL = R.aL_range(sL)
    if rngL is None:
        return None
    lo, hi = max(loL[0], rngL[0]), min(hiL[0], rngL[1])
    if lo > hi + 1e-12:
        return None
    cache = {}

    def f(aL):
        if aL in cache:
            return cache[aL]
        pi0, pi1 = E.pi_of(GL.p, sL, aL)
        rg = R.aH_range(float(np.clip(pi0, 0, 1)), float(np.clip(pi1, 0, 1)))
        val = (-np.inf, None)
        if rg is not None:
            aH = min(rg[1], hiH[0])
            if aH >= max(rg[0], loH[0]) - 1e-12:
                W = env.nL * float(GL.W(sL, aL)) + env.nH * float(GH.W(sH, aH))
                val = (W, aH)
        cache[aL] = val
        return val
    grid = np.linspace(lo, hi, na) if hi > lo else np.array([lo])
    vals = [f(x)[0] for x in grid]
    i = int(np.argmax(vals))
    if not np.isfinite(vals[i]):
        return None
    a, b = grid[max(0, i - 1)], grid[min(len(grid) - 1, i + 1)]
    gr = (np.sqrt(5) - 1) / 2
    best = (vals[i], grid[i])
    for _ in range(refine):
        c, d = b - gr * (b - a), a + gr * (b - a)
        fc, fd = f(c)[0], f(d)[0]
        for x, fx in ((c, fc), (d, fd)):
            if fx > best[0]:
                best = (fx, x)
        if fc >= fd:
            b = d
        else:
            a = c
    aL = best[1]
    return best[0], aL, f(aL)[1]


def solve_F(env, pbar, R=None, nt=25, refine=12, na=17):
    R = R or Realizer(env)
    GL, GH = E.env_groups(env)
    tlo, thi = t_range(env)
    cache = {}

    def g(t):
        if t not in cache:
            cache[t] = _inner(env, R, GL, GH, t, pbar, na=na)
        r = cache[t]
        return -np.inf if r is None else r[0]
    ts = np.linspace(tlo, thi, nt)
    vals = [g(t) for t in ts]
    i = int(np.argmax(vals))
    if not np.isfinite(vals[i]):
        return None
    a, b = ts[max(0, i - 1)], ts[min(nt - 1, i + 1)]
    gr = (np.sqrt(5) - 1) / 2
    best_t = ts[i]
    for _ in range(refine):
        c, d = b - gr * (b - a), a + gr * (b - a)
        fc, fd = g(c), g(d)
        if max(fc, fd) > g(best_t):
            best_t = c if fc >= fd else d
        if fc >= fd:
            b = d
        else:
            a = c
    W, aL, aH = cache[best_t]
    sL, sH = best_t / env.nL, (env.k - best_t) / env.nH
    pi = np.array([*E.pi_of(GL.p, sL, aL), *E.pi_of(GH.p, sH, aH)])
    return dict(W=W, t=float(best_t), sL=sL, sH=sH, aL=aL, aH=aH, pi=np.clip(pi, 0, 1),
                t_curve=(ts, vals), R=R)


def realize(env, pi):
    """LP + systematic rounding + checks. Returns dict with the explicit mechanism."""
    t, r = J.realizability_lp(env, pi, return_r=True)
    mech = J.construct(env, r)
    ok, _ = J.check_mechanism(env, mech)
    pind = np.array(J.induced_pi(env, mech))
    ev = J.evaluate(env, pind)
    evl = J.evaluate(env, pind, mode="limit")
    return dict(lp_t=t, exactly_k=bool(ok), pi_induced=pind, induced_err=float(np.abs(pind - pi).max()),
                W=ev["W"], p_exact=ev["p"], p_limit=evl["p"], binding=ev["binding"], mech=mech,
                n_outcomes=sum(len(v) for v in mech.values()))


def W_of_t(env, t, pbar, groups=None):
    """Optimal relaxed welfare at a fixed split t (Proposition 5); -inf if infeasible."""
    GL, GH = groups or E.env_groups(env)
    sL, sH = t / env.nL, (env.k - t) / env.nH
    W = 0.0
    a_out = []
    for Gr, s in ((GL, sL), (GH, sH)):
        lo, hi, ok = Gr.a_interval(s, pbar - MARGIN)
        if not ok[0]:
            return -np.inf, None
        a = min(E.a_range(Gr.p, s)[1], hi[0])
        W += Gr.n * float(Gr.W(s, a))
        a_out.append(a)
    return W, a_out


def solve_R_fine(env, pbar, nt=2001):
    """solve_R followed by a bounded scalar refinement of t around the best grid point."""
    from scipy.optimize import minimize_scalar
    r = solve_R(env, pbar, nt=nt)
    if r is None:
        return None
    t = r["curve"]["t"]
    i = int(np.argmax(r["curve"]["W"]))
    lo, hi = t[max(0, i - 1)], t[min(len(t) - 1, i + 1)]
    groups = E.env_groups(env)
    f = lambda x: -W_of_t(env, x, pbar, groups)[0]
    res = minimize_scalar(f, bounds=(lo, hi), method="bounded", options=dict(xatol=1e-12))
    ts = res.x if -res.fun >= r["W"] else r["t"]
    W, (aL, aH) = W_of_t(env, ts, pbar, groups)
    return dict(W=W, t=float(ts), sL=ts / env.nL, sH=(env.k - ts) / env.nH, aL=aL, aH=aH)
