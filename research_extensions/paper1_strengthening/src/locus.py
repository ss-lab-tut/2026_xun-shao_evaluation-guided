"""Closed-form structure of the relaxed problem at a fixed enforcement level (Phase 3.5,
theory/proofs.md Secs. 11-13): per-group constants on the binding locus h1 = pbar, the free branch
(full y-priority), the uniform conditions (C1'), (C2'), the locus condition (L), the boundary
crossings tau_L, tau_H, the slope conditions (S), and the closed-form split points."""
import numpy as np
from scipy.optimize import brentq

import design as D
import enf as E
import opt as O

G, CB = E.G, E.CB
IDX = {k: E.INFOSETS.index(k) for k in [(1, 1, 0, 0), (1, 0, 0, 0), (0, 1, 1, 1)]}



class Locus:
    """Closed-form constants of one group (theory/proofs.md Sec. 11).

    phi1 (discounted) and the stationary emptiness at high price are the same functional of
    (s, b), b = 1 - s - a, with gamma = 1 in the latter:
        phi1 = s / (1 - gamma e b),   1 - P(x=1 | z=1) = eps s / (1 - eps b),   eps = e|_{gamma=1}.
    On the locus h1 = pbar, phi1 = theta / e (Lemma 3) and b is affine in s."""

    def __init__(self, Gr, pbar):
        P, p, d = Gr.P, Gr.p, Gr.d
        self.Gr, self.p, self.pbar = Gr, p, pbar
        self.z1 = P[0, 1] / (P[0, 1] + P[1, 0])
        self.rho = (1 - p) * G * P[0, 1] / (1 - (1 - p) * G * P[0, 0])
        self.e = P[1, 1] + P[1, 0] * self.rho
        self.eps = P[1, 1] + P[0, 1] * P[1, 0] * (1 - p) / (1 - (1 - p) * P[0, 0])
        self.cb_d = CB - d
        self.c11 = Gr.c[IDX[(1, 1, 0, 0)]]
        self.th = (self.c11 - pbar) / (G * self.cb_d)
        self.Psi1 = self.c11 - pbar                       # compliance value at z=1 on the locus
        self.kappa = 1 - self.eps / (G * self.e)          # discount gap, <= 1 - 1/gamma < 0
        self.sigma = self.z1 * (Gr.r_s0 - Gr.r_h1 + self.cb_d - self.Psi1)
        # temptations on the locus are constants (Lemma 3)
        phi1 = self.th / self.e
        phi0 = self.rho * phi1
        Psi0 = G * self.cb_d * (P[0, 0] * phi0 + P[0, 1] * phi1)
        self.h0_star = Gr.c[IDX[(1, 0, 0, 0)]] - Psi0
        self.l1_star = Gr.c[IDX[(0, 1, 1, 1)]] + self.Psi1

    def A(self, s):
        Gr = self.Gr
        return (1 - self.z1) * Gr.r_h0 + self.z1 * (s * Gr.r_s0 + (1 - s) * Gr.r_h1)

    def w_sb(self, s, b):
        s = np.asarray(s, float)
        return self.A(s) + self.cb_d * self.z1 * s * (1 - self.eps * s / (1 - self.eps * b))

    def b(self, s):
        return 1 / (G * self.e) - np.asarray(s, float) / (G * self.th)

    def w(self, s):
        """welfare per DER on the (extended) locus h1 = pbar."""
        return self.w_sb(s, self.b(s))

    def H(self, s):
        return self.z1 * self.Psi1 ** 2 * self.kappa ** 2 / (self.cb_d * self.eps * (1 - self.eps * self.b(s)))

    def K(self):
        return self.A(0.0) + self.z1 * self.Psi1 * G * self.th * self.kappa / self.eps

    def dH(self, s):
        return -self.z1 * self.Psi1 * self.kappa ** 2 / (1 - self.eps * self.b(s)) ** 2

    def w_free(self, s):
        s = np.asarray(s, float)
        return self.w_sb(s, np.maximum(0.0, 1 - s - self.p))

    def dw_free(self, s):
        s = np.asarray(s, float)
        u = 1 - self.eps * (1 - self.p)
        reg = s <= 1 - self.p
        d1 = self.cb_d * self.z1 * u ** 2 / (u + self.eps * s) ** 2
        d2 = self.cb_d * self.z1 * (1 - 2 * self.eps * s)
        return self.z1 * (self.Gr.r_s0 - self.Gr.r_h1) + np.where(reg, d1, d2)


def conditions(Gr):
    """(C1), (C2) of Proposition 4 and the sharper uniform versions (C1'), (C2') of Sec. 11.4,
    as inequalities between mechanism-independent constants (slack >= 0 means the condition holds)."""
    c, P = Gr.c, Gr.P
    k = CB - Gr.d
    rho = (1 - Gr.p) * G * P[0, 1] / (1 - (1 - Gr.p) * G * P[0, 0])
    e = P[1, 1] + P[1, 0] * rho
    d11 = c[IDX[(1, 1, 0, 0)]] - c[IDX[(1, 0, 0, 0)]]
    d1s = c[IDX[(1, 1, 0, 0)]] - c[IDX[(0, 1, 1, 1)]]
    return dict(C1=float(d11 - G * k * abs(P[1, 1] - P[0, 1])), C2=float(d1s - 2 * G * k),
                C1p=float(d11 - G * k * max(0.0, P[1, 1] - P[0, 1]) * (1 - rho)), C2p=float(d1s - 2 * G * k * e))


def crossings(env, groups, pbar):
    """tau_L: L binds (p_L^full > pbar) for t < tau_L; tau_H: H binds for t > tau_H."""
    tlo, thi = O.t_range(env)
    eps_ = 1e-9 * max(1.0, thi - tlo)
    a_, b_ = tlo + eps_, thi - eps_

    def pf(g, t):
        Gr = groups[g]
        s = t / env.nL if g == 0 else (env.k - t) / env.nH
        return float(Gr.p_limit(s, E.a_range(Gr.p, s)[1])) - (pbar - D.MARGIN)
    out = []
    for g in (0, 1):
        fa, fb = pf(g, a_), pf(g, b_)
        if fa * fb < 0:
            out.append(brentq(lambda t: pf(g, t), a_, b_, xtol=1e-13))
        elif g == 0:
            out.append(thi if fa > 0 else tlo)       # L binds everywhere / nowhere
        else:
            out.append(tlo if fb > 0 else thi)       # H binds everywhere / nowhere
    return out


def free_opt(env, LL, LH):
    """argmax over t of F_free(t) = sum_g n_g w_g(s_g, a_max(s_g)) (no enforcement constraint).
    F_free is concave in t (Sec. 12); the root of its explicit derivative is found by Brent."""
    tlo, thi = O.t_range(env)
    dF = lambda t: float(LL.dw_free(t / env.nL) - LH.dw_free((env.k - t) / env.nH))
    eps_ = 1e-12 * max(1.0, thi - tlo)
    if dF(tlo + eps_) <= 0:
        return tlo
    if dF(thi - eps_) >= 0:
        return thi
    return brentq(dF, tlo + eps_, thi - eps_, xtol=1e-13)


def t_ext_closed(env, LL, LH):
    """Stationary point of W_ext (Corollary 6): sqrt(Psi_L)|kappa_L| (1 - eps_H b_H) = sqrt(Psi_H)|kappa_H| (1 - eps_L b_L),
    with 1 - eps b(s) = kappa + (eps/(gamma theta)) s, linear in t."""
    rL, rH = np.sqrt(LL.Psi1) * abs(LL.kappa), np.sqrt(LH.Psi1) * abs(LH.kappa)
    d1L, d1H = LL.eps / (G * LL.th), LH.eps / (G * LH.th)
    return (rL * (LH.kappa + d1H * env.k / env.nH) - rH * LL.kappa) / (rH * d1L / env.nL + rL * d1H / env.nH)


def slope_conditions(env, LL, LH, tauL, tauH, B_nonempty, t_inf=None):
    """(S): the common locus slope sigma dominates the free-branch slope at the boundary of the
    region the optimum is claimed to lie in (Theorem 2 (b), Proposition 11 (b)). None = not needed."""
    tlo, thi = O.t_range(env)
    sig = LL.sigma
    out = {}
    if B_nonempty:
        if tauL < thi:
            out["S_L"] = float(sig - LL.dw_free(tauL / env.nL))
        if tauH > tlo:
            out["S_H"] = float(sig - LH.dw_free((env.k - tauH) / env.nH))
    else:
        lo_, hi_ = min(tauL, tauH), max(tauL, tauH)
        if t_inf < lo_:       # optimum claimed at tau_L: L on its locus, H free for t < tau_L
            out["S_H_at_tauL"] = float(sig - LH.dw_free((env.k - lo_) / env.nH))
        elif t_inf > hi_:
            out["S_L_at_tauH"] = float(sig - LL.dw_free(hi_ / env.nL))
    return out


def F_free(env, LL, LH, t):
    return float(env.nL * LL.w_free(t / env.nL) + env.nH * LH.w_free((env.k - t) / env.nH))




def W_ext(env, LL, LH, t):
    return float(env.nL * LL.w(t / env.nL) + env.nH * LH.w((env.k - t) / env.nH))


def gamma_bound(env, LL, LH, tb, n=200001):
    """Gamma of Corollary 6: max over T* of W_ext minus W_ext(t_b) (absolute, not normalised).
    W_ext is concave on T*; dense grid plus bounded refinement around the best grid point."""
    from scipy.optimize import minimize_scalar
    tlo, thi = O.t_range(env)
    tt = np.linspace(tlo, thi, n)
    ok = (LL.b(tt / env.nL) <= 1) & (LH.b((env.k - tt) / env.nH) <= 1)
    tt = tt[ok]
    We = env.nL * LL.w(tt / env.nL) + env.nH * LH.w((env.k - tt) / env.nH)
    i = int(np.argmax(We))
    res = minimize_scalar(lambda x: -W_ext(env, LL, LH, x), bounds=(tt[max(0, i - 1)], tt[min(tt.size - 1, i + 1)]),
                          method="bounded", options=dict(xatol=1e-13))
    Wmax = max(-res.fun, float(We[i]))
    return Wmax - W_ext(env, LL, LH, tb)
