"""Phase 3.9: closed-form marginal value of the enforcement level for the relaxed problem
(theory/phase39_proofs.md). Everything here is derived from the locus constants of locus.py
(theory/proofs.md Secs. 11-14); no optimizer is called.

Per group on the binding locus h1 = pbar (s > 0), with D = 1 - eps b(s; pbar) and r = -chi / D:
    lam(s; pbar) = d w^ext(s; pbar) / d pbar = zeta1 s (1 + r)^2            (Lemma A1)
    = zeta1 s + 2 zeta1 Psi1* |chi| / ((c_b - d) eps) + R,   R >= 0, R = O(chi^2)  (Lemma A2)

regime() classifies the relaxed optimum at pbar (Theorem 2 / Proposition 11 of the journal
candidate) and returns the derivative of U_R predicted by Theorem A (one formula per regime)."""
import numpy as np
from scipy.optimize import brentq

import enf as E
import locus as LC
import opt as O

G = E.G


def lam(Lc, s):
    """dw^ext/dpbar at fixed s (per battery), exact."""
    D = 1 - Lc.eps * Lc.b(s)
    return Lc.z1 * s * (1 - Lc.kappa / D) ** 2


def lam_parts(Lc, s):
    """(leading, first order, remainder) of lam: zeta1 s, 2 zeta1 Psi |chi| / ((cb-d) eps), R."""
    D = 1 - Lc.eps * Lc.b(s)
    lead = Lc.z1 * s
    first = 2 * Lc.z1 * Lc.Psi1 * abs(Lc.kappa) / (Lc.cb_d * Lc.eps)
    rem = Lc.z1 * Lc.kappa ** 2 * (2 * Lc.Psi1 / (Lc.cb_d * Lc.eps * D) + s / D ** 2)
    return lead, first, rem


def rem_bound(Lc, s):
    """Explicit bound on R using D >= 1 - eps (1 - p) (b <= 1 - p): C chi^2."""
    u = 1 - Lc.eps * (1 - Lc.p)
    return Lc.z1 * Lc.kappa ** 2 * (2 * Lc.Psi1 / (Lc.cb_d * Lc.eps * u) + s / u ** 2)


def h1_full(Gr, s):
    return float(Gr.gains(s, E.a_range(Gr.p, s)[1])[E.INFOSETS.index((1, 1, 0, 0))])


def dh1_full_ds(Gr, s):
    """d/ds of the charged-HOLD temptation at full y-priority (closed form, Prop. 3)."""
    P, p = Gr.P, Gr.p
    rho = (1 - p) * G * P[0, 1] / (1 - (1 - p) * G * P[0, 0])
    e = P[1, 1] + P[1, 0] * rho
    k = G * (E.CB - Gr.d) * e
    if s <= 1 - p:
        c0 = 1 - G * e * (1 - p)
        return -k * c0 / (c0 + G * e * s) ** 2
    return -k


def crossings(env, groups, pbar):
    """tau_L, tau_H at the exact level pbar (no margin): L binds for t < tau_L, H for t > tau_H."""
    tlo, thi = O.t_range(env)
    e_ = 1e-12 * max(1.0, thi - tlo)
    a_, b_ = tlo + e_, thi - e_
    out = []
    for g in (0, 1):
        Gr = groups[g]
        n = env.nL if g == 0 else env.nH
        sg = (lambda t: t / n) if g == 0 else (lambda t: (env.k - t) / n)
        f = lambda t: h1_full(Gr, sg(t)) - pbar
        fa, fb = f(a_), f(b_)
        if fa * fb < 0:
            out.append(brentq(f, a_, b_, xtol=1e-14))
        elif g == 0:
            out.append(thi if fa > 0 else tlo)
        else:
            out.append(tlo if fb > 0 else thi)
    return out


def tau_prime(env, groups, g, tau):
    """d tau_g / d pbar by the implicit function theorem (transversal crossing)."""
    if g == 0:
        return env.nL / dh1_full_ds(groups[0], tau / env.nL)
    return -env.nH / dh1_full_ds(groups[1], (env.k - tau) / env.nH)


def feas_end(env, groups, pbar):
    """Feasibility endpoints of the split set on the locus side: L is feasible iff
    b_L(s_L; pbar) <= b_max(s_L), which holds for t >= tfL; H iff t <= tfH (Lemma A0 (a)).
    Returns (tfL, tfH, dtfL/dpbar, dtfH/dpbar) by the implicit function theorem."""
    tlo, thi = O.t_range(env)
    out, der = [], []
    for g in (0, 1):
        Gr = groups[g]
        Lc = LC.Locus(Gr, pbar)
        n = env.nL if g == 0 else env.nH
        t_of = (lambda s: n * s) if g == 0 else (lambda s: env.k - n * s)
        bmax = lambda s: min(1 - s, 1 - Gr.p)
        f = lambda s: float(Lc.b(s)) - bmax(s)            # decreasing in s: feasible for s >= root
        smax = min(1.0, (env.k - tlo) / n if g == 1 else thi / n)
        smin = max(1e-12, (env.k - thi) / n if g == 1 else tlo / n)
        if f(smin) <= 0:
            s0 = smin
            ds = 0.0
        elif f(smax) > 0:
            s0, ds = smax, 0.0                             # infeasible on the whole range
        else:
            s0 = brentq(f, smin, smax, xtol=1e-15)
            dg_dp = -s0 * Lc.cb_d / Lc.Psi1 ** 2
            dg_ds = -1 / (G * Lc.th) - (-1.0 if s0 > Gr.p else 0.0)
            ds = -dg_dp / dg_ds
        out.append(t_of(s0))
        der.append(n * ds if g == 0 else -n * ds)
    return out[0], out[1], der[0], der[1]


def balance(env, groups):
    """t_b (equal full-priority temptations) and q = p^full(t_b); B nonempty iff pbar < q
    (Proposition 6 of the journal candidate). Independent of pbar."""
    tlo, thi = O.t_range(env)
    e_ = 1e-12 * max(1.0, thi - tlo)
    f = lambda t: h1_full(groups[0], t / env.nL) - h1_full(groups[1], (env.k - t) / env.nH)
    tb = brentq(f, tlo + e_, thi - e_, xtol=1e-14)
    return tb, h1_full(groups[0], tb / env.nL)


def regime(env, pbar, groups=None):
    """Relaxed optimum at level pbar (constraint p^lim <= pbar) by Theorem 2 / Proposition 11
    and the derivative of U_R predicted by Theorem A. Returns a dict."""
    groups = groups or E.env_groups(env)
    LL, LH = LC.Locus(groups[0], pbar), LC.Locus(groups[1], pbar)
    tlo, thi = O.t_range(env)
    cond = [LC.conditions(Gr) for Gr in groups]
    C1p = all(c["C1p"] >= 0 for c in cond)
    C2p = all(c["C2p"] >= 0 for c in cond)
    Lok = max(LL.h0_star, LL.l1_star) <= pbar and max(LH.h0_star, LH.l1_star) <= pbar
    tauL, tauH = crossings(env, groups, pbar)
    out = dict(pbar=pbar, C1p=C1p, C2p=C2p, L=Lok, tauL=tauL, tauH=tauH, zeta1=LL.z1, zeta1k=LL.z1 * env.k)
    nL, nH, k = env.nL, env.nH, env.k
    if tauH < tauL:                                       # B = (tau_H, tau_L) nonempty
        tfL, tfH, dfL, dfH = feas_end(env, groups, pbar)
        lo, hi = max(tauH, tlo, tfL), min(tauL, thi, tfH)
        te = float(LC.t_ext_closed(env, LL, LH))
        t = float(np.clip(te, lo, hi))
        out.update(tfL=tfL, tfH=tfH)
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, True)
        sL, sH = t / nL, (k - t) / nH
        base = nL * lam(LL, sL) + nH * lam(LH, sH)
        dWdt = float(LH.dH(sH) - LL.dH(sL))               # d W_ext / dt = H_H' - H_L'
        if te < lo and lo == tauH:
            kind, extra = "both_bind_clip_tauH", dWdt * tau_prime(env, groups, 1, tauH)
        elif te > hi and hi == tauL:
            kind, extra = "both_bind_clip_tauL", dWdt * tau_prime(env, groups, 0, tauL)
        elif te < lo and lo == tfL and tfL > tlo:
            kind, extra = "both_bind_clip_feasL", dWdt * dfL
        elif te > hi and hi == tfH and tfH < thi:
            kind, extra = "both_bind_clip_feasH", dWdt * dfH
        elif lo < te < hi:
            kind, extra = "both_bind_interior", 0.0
        else:
            kind, extra = "both_bind_clip_fixed_endpoint", 0.0
        pl = [lam_parts(LL, sL), lam_parts(LH, sH)]
        out.update(B=True, kind=kind, t=t, t_ext=te, sL=sL, sH=sH, S=S, S_ok=all(v >= 0 for v in S.values()),
                   dU=float(base + extra), dU_base=float(base), dU_extra=float(extra), dWext_dt=dWdt,
                   lead=float(LL.z1 * k), first=float(nL * pl[0][1] + nH * pl[1][1]),
                   rem=float(nL * pl[0][2] + nH * pl[1][2]),
                   rem_bound=float(nL * rem_bound(LL, sL) + nH * rem_bound(LH, sH)),
                   binding=["L", "H"], chi=[float(LL.kappa), float(LH.kappa)])
        return out
    t_inf = float(LC.free_opt(env, LL, LH))
    lo, hi = tauL, tauH
    t = float(np.clip(t_inf, lo, hi))
    S = LC.slope_conditions(env, LL, LH, tauL, tauH, False, t_inf)
    Ff = lambda tt: float(LL.dw_free(tt / nL) - LH.dw_free((k - tt) / nH))
    if lo < t_inf < hi:
        kind, dU, binding = "slack", 0.0, []
    elif t_inf <= lo and lo > tlo:
        kind, dU, binding = "one_bind_corner_L", Ff(lo) * tau_prime(env, groups, 0, lo), ["L"]
    elif t_inf >= hi and hi < thi:
        kind, dU, binding = "one_bind_corner_H", Ff(hi) * tau_prime(env, groups, 1, hi), ["H"]
    else:
        kind, dU, binding = "endpoint", float("nan"), None
    p_slack = max(h1_full(groups[0], t_inf / nL), h1_full(groups[1], (k - t_inf) / nH))
    out.update(B=False, kind=kind, t=t, t_inf=t_inf, sL=t / nL, sH=(k - t) / nH, S=S,
               S_ok=all(v >= 0 for v in S.values()), dU=float(dU), binding=binding, p_slack=float(p_slack),
               lead=float(LL.z1 * k))
    if kind == "one_bind_corner_L":
        out["lam_binding"] = float(nL * lam(LL, t / nL))
    if kind == "one_bind_corner_H":
        out["lam_binding"] = float(nH * lam(LH, (k - t) / nH))
    return out


def U_closed(env, pbar, groups=None):
    """U_R(pbar) from the closed forms of Theorem 2 / Proposition 11 (valid under their conditions)."""
    groups = groups or E.env_groups(env)
    LL, LH = LC.Locus(groups[0], pbar), LC.Locus(groups[1], pbar)
    r = regime(env, pbar, groups)
    if r["B"]:
        return LC.W_ext(env, LL, LH, r["t"])
    return LC.F_free(env, LL, LH, r["t"])


def U_num(env, pbar, groups=None):
    """U_R(pbar) by the 1-D search (solve_R_fine imposes p^lim <= pbar - O.MARGIN internally;
    the shift is undone so that the argument is the exact level)."""
    r = O.solve_R_fine(env, pbar + O.MARGIN)
    return None if r is None else r["W"]
