"""Certified upper bounds for the relaxed problem R and the Border relaxation F' (P0-3, B).

Per group g, with p = P(y = 1), the z = 1 recommendation (pi0, pi1) enters the DER's chain
only through
    s = (1-p) pi0 + p pi1          (probability of a SELL recommendation at z = 1)
    a = p (1 - pi1)                (probability of charging from empty at z = 1)
because the recommendation is independent of x. The per-DER stationary reward W_g, and the
discounted differences E_z = P_Z[z] . (V(1, .) - V(0, .)), are rational in (s, a); every
one-shot deviation gain is c_I + sigma_I * gamma * E_z. pi0 and pi1 are linear in (s, a).

Enclosures over boxes use centred-form (Taylor-shifted) interval evaluation of the numerator
and denominator polynomials, computed in floating point and then widened by a relative
margin (MARGIN) to absorb rounding. The bounds are therefore certified up to floating-point
rounding at that margin, not in exact arithmetic.
"""
import heapq
import time
from itertools import product
from math import comb

import numpy as np
import sympy as sp

import jr_core as J

S = J.S
G = J.G
MARGIN = 1e-9


class Poly2:
    def __init__(self, expr, s, a):
        P = sp.Poly(sp.expand(expr), s, a)
        deg_s = max((m[0] for m in P.monoms()), default=0)
        deg_a = max((m[1] for m in P.monoms()), default=0)
        C = np.zeros((deg_s + 1, deg_a + 1))
        for (i, j), c in zip(P.monoms(), P.coeffs()):
            C[i, j] = float(c)
        self.C = C
        self.ds, self.da = deg_s, deg_a
        self._bs = np.array([[comb(u, i) for u in range(deg_s + 1)] for i in range(deg_s + 1)], float)
        self._ba = np.array([[comb(v, j) for v in range(deg_a + 1)] for j in range(deg_a + 1)], float)

    def value(self, s, a):
        s = np.asarray(s, float)
        a = np.asarray(a, float)
        out = np.zeros(np.broadcast(s, a).shape)
        for i in range(self.ds + 1):
            for j in range(self.da + 1):
                if self.C[i, j]:
                    out = out + self.C[i, j] * s ** i * a ** j
        return out

    def enclose(self, slo, shi, alo, ahi):
        """Vectorised centred-form enclosure over boxes; returns (lo, hi)."""
        sc, ac = 0.5 * (slo + shi), 0.5 * (alo + ahi)
        rs, ra = 0.5 * (shi - slo), 0.5 * (ahi - alo)
        n = sc.shape[0]
        # shifted coefficients c'_{ij}(box)
        sp_pow = np.stack([sc ** e for e in range(self.ds + 1)], axis=1)       # n x (ds+1)
        ap_pow = np.stack([ac ** e for e in range(self.da + 1)], axis=1)
        lo = np.zeros(n)
        hi = np.zeros(n)
        for i in range(self.ds + 1):
            for j in range(self.da + 1):
                c = np.zeros(n)
                for u in range(i, self.ds + 1):
                    for v in range(j, self.da + 1):
                        if self.C[u, v]:
                            c += (self.C[u, v] * self._bs[i, u] * self._ba[j, v]
                                  * sp_pow[:, u - i] * ap_pow[:, v - j])
                if i == 0 and j == 0:
                    lo += c
                    hi += c
                    continue
                # range of (s-sc)^i (a-ac)^j over the box
                mi_s = rs ** i
                lo_s = -mi_s if i % 2 else (np.zeros(n) if i else np.ones(n))
                hi_s = mi_s if i else np.ones(n)
                if i == 0:
                    lo_s = hi_s = np.ones(n)
                mi_a = ra ** j
                lo_a = -mi_a if j % 2 else (np.zeros(n) if j else np.ones(n))
                hi_a = mi_a if j else np.ones(n)
                if j == 0:
                    lo_a = hi_a = np.ones(n)
                cands = np.stack([lo_s * lo_a, lo_s * hi_a, hi_s * lo_a, hi_s * hi_a])
                tlo, thi = cands.min(axis=0), cands.max(axis=0)
                lo += np.minimum(c * tlo, c * thi)
                hi += np.maximum(c * tlo, c * thi)
        pad = MARGIN * (np.abs(lo) + np.abs(hi) + 1e-12)
        return lo - pad, hi + pad


def _div(nlo, nhi, dlo, dhi):
    """Interval division; returns (lo, hi, ok) with ok False where 0 is in the denominator."""
    ok = (dlo > 0) | (dhi < 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.stack([nlo / dlo, nlo / dhi, nhi / dlo, nhi / dhi])
    return c.min(axis=0), c.max(axis=0), ok


class GroupModel:
    """Closed forms for one group of an environment."""

    def __init__(self, env, g):
        self.env, self.g = env, g
        N, k = env.N, env.k
        p, degr, pz = env.py[g], env.degr[g], env.pz
        self.p = p
        s, a = sp.symbols("s a")
        idx = lambda x, z: 2 * x + z
        P = sp.zeros(4, 4)
        r = sp.zeros(4, 1)
        RH = S.V_HOLD - J._charge(k, N)
        RS = lambda x: S.PI[1] - 2 * S.KAPPA * k / N - (degr if x else S.C_BUY) - J._charge(k, N)
        for x in (0, 1):
            for z in (0, 1):
                if z == 1:
                    px1 = (1 - s) if x == 1 else a        # P(x' = 1)
                    r[idx(x, z)] = s * RS(x) + (1 - s) * RH
                else:
                    px1 = 1 if x == 1 else p
                    r[idx(x, z)] = S.V_HOLD
                for z2 in (0, 1):
                    P[idx(x, z), idx(1, z2)] += px1 * pz[z, z2]
                    P[idx(x, z), idx(0, z2)] += (1 - px1) * pz[z, z2]
        P = P.applyfunc(sp.nsimplify) if False else P
        # stationary: d^T (P - I) = 0, sum d = 1
        M = (P.T - sp.eye(4))[:3, :].col_join(sp.ones(1, 4))
        rhs = sp.Matrix([0, 0, 0, 1])
        detM = sp.expand(M.det(method="berkowitz"))
        adjM = M.adjugate(method="berkowitz")
        numW = sp.expand((r.T * adjM * rhs)[0])
        # discounted values
        A = sp.eye(4) - G * P
        detA = sp.expand(A.det(method="berkowitz"))
        adjA = A.adjugate(method="berkowitz")
        Vnum = (adjA * r).applyfunc(sp.expand)
        Dnum = [sp.expand(Vnum[idx(1, z2)] - Vnum[idx(0, z2)]) for z2 in (0, 1)]
        Enum = [sp.expand(pz[z, 0] * Dnum[0] + pz[z, 1] * Dnum[1]) for z in (0, 1)]
        self.W = (Poly2(numW, s, a), Poly2(detM, s, a))
        self.E = [(Poly2(Enum[z], s, a), Poly2(detA, s, a)) for z in (0, 1)]
        # deviation gains: c_I + sig_I * gamma * E_z, presence condition
        self.infosets = []
        for x, z, y, rec in product((0, 1), (0, 1), (0, 1), (0, 1)):
            if z == 0 and rec == 1:
                continue
            Cr = (k - 1 if rec == 1 else k) if z == 1 else 0
            def ER(act):
                C = Cr + act
                return J._base(act, x, z, C, N, degr) - J._charge(C, N)
            c = ER(1 - rec) - ER(rec)
            xd, xr = J._nx(1 - rec, x, y), J._nx(rec, x, y)
            sig = xd - xr                               # +1, 0, -1 times E_z
            self.infosets.append(dict(key=(x, z, y, rec), c=c, sig=sig, z=z, y=y, rec=rec))

    # pi in terms of (s, a)
    def pis(self, s, a):
        p = self.p
        return (s - p + a) / (1 - p), 1 - a / p

    def W_point(self, s, a):
        return self.W[0].value(s, a) / self.W[1].value(s, a)

    def p_point(self, s, a, mode="exact"):
        pi0, pi1 = self.pis(s, a)
        E = [self.E[z][0].value(s, a) / self.E[z][1].value(s, a) for z in (0, 1)]
        best = 0.0
        for I in self.infosets:
            if mode == "exact" and I["z"] == 1:
                pr = (pi0 if I["rec"] else 1 - pi0) if I["y"] == 0 else (pi1 if I["rec"] else 1 - pi1)
                if pr <= 0:
                    continue
            best = max(best, I["c"] + I["sig"] * G * E[I["z"]])
        return best

    def enclose(self, slo, shi, alo, ahi):
        """Upper/lower enclosures of W_g and a sound lower bound of p_g over the boxes."""
        nlo, nhi = self.W[0].enclose(slo, shi, alo, ahi)
        dlo, dhi = self.W[1].enclose(slo, shi, alo, ahi)
        Wlo, Whi, ok = _div(nlo, nhi, dlo, dhi)
        Elo, Ehi = [], []
        for z in (0, 1):
            a1, b1 = self.E[z][0].enclose(slo, shi, alo, ahi)
            a2, b2 = self.E[z][1].enclose(slo, shi, alo, ahi)
            lo, hi, ok2 = _div(a1, b1, a2, b2)
            ok &= ok2
            Elo.append(lo)
            Ehi.append(hi)
        p = self.p
        # presence guaranteed over the whole box (strict)
        pres = {(0, 1): alo > p - slo,          # pi0 > 0
                (0, 0): ahi < 1 - shi,          # pi0 < 1
                (1, 1): ahi < p,                # pi1 > 0
                (1, 0): alo > 0}                # pi1 < 1
        plb = np.zeros_like(slo)
        pub = np.zeros_like(slo)
        for I in self.infosets:
            if I["sig"] > 0:
                ghi = I["c"] + G * Ehi[I["z"]]
            elif I["sig"] < 0:
                ghi = I["c"] - G * Elo[I["z"]]
            else:
                ghi = np.full_like(slo, I["c"])
            pub = np.maximum(pub, ghi)
            if I["sig"] > 0:
                glo = I["c"] + G * Elo[I["z"]]
            elif I["sig"] < 0:
                glo = I["c"] - G * Ehi[I["z"]]
            else:
                glo = np.full_like(slo, I["c"])
            if I["z"] == 1:
                glo = np.where(pres[(I["y"], I["rec"])], glo, -np.inf)
            plb = np.maximum(plb, glo)
        self._last_pub = pub
        return Whi, Wlo, plb, ok

    def W_upper(self, slo, shi, ahi):
        """Upper enclosure of W_g over {s in [slo, shi], a <= ahi}: W_g is nondecreasing in a
        for fixed s (monotone coupling), so the edge a = ahi suffices."""
        nlo, nhi = self.W[0].enclose(slo, shi, ahi, ahi)
        dlo, dhi = self.W[1].enclose(slo, shi, ahi, ahi)
        lo, hi, ok = _div(nlo, nhi, dlo, dhi)
        return np.where(ok, hi, np.inf)


def a_range(p, slo, shi):
    """Feasible a for pi0, pi1 in [0,1]: a in [max(0, p - s), min(p, 1 - s)]."""
    return np.maximum(0.0, p - shi), np.minimum(p, 1 - slo)


def border_rows(env):
    """Symmetric Border inequalities as  lo_b <= sum_tau coef_tau pi_tau <= hi_b."""
    pyv = [1 - env.py[0], env.py[0], 1 - env.py[1], env.py[1]]
    ng = [env.nL, env.nL, env.nH, env.nH]
    rows = []
    for mask in range(1, 16):
        S_ = [t for t in range(4) if mask >> t & 1]
        coef = np.array([ng[t] * pyv[t] if t in S_ else 0.0 for t in range(4)])
        ps = []
        for g, n_g in ((0, env.nL), (1, env.nH)):
            q = sum(pyv[t] for t in S_ if t // 2 == g)
            ps += [q] * n_g
        d = J._pmf_sum_bern(ps)
        n = np.arange(len(d))
        rows.append((coef, float(d @ np.maximum(0, env.k - (env.N - n))),
                     float(d @ np.minimum(env.k, n))))
    return rows


def bnb(env, models, pbar=np.inf, border=False, time_limit=120.0, rtol=2e-5, batch=200000,
        incumbent=None):
    """Branch and bound over boxes (t, a_L, a_H); t = expected number of L sellers.

    Returns dict(ub, lb, lb_point, gap, n_boxes, seconds, status)."""
    t0 = time.process_time()
    nL, nH, k = env.nL, env.nH, env.k
    mL, mH = models
    tlo, thi = max(0.0, k - nH), min(float(k), float(nL))
    rows = border_rows(env) if border else []

    def pi_lin(t, aL, aH):
        sL, sH = t / nL, (k - t) / nH
        piL0, piL1 = mL.pis(sL, aL)
        piH0, piH1 = mH.pis(sH, aH)
        return np.stack([piL0, piL1, piH0, piH1])

    def point_value(t, aL, aH):
        sL, sH = t / nL, (k - t) / nH
        pi = pi_lin(np.array([t]), np.array([aL]), np.array([aH]))[:, 0]
        if (pi < -1e-12).any() or (pi > 1 + 1e-12).any():
            return None
        pi = np.clip(pi, 0, 1)
        if border:
            for coef, lo, hi in rows:
                v = coef @ pi
                if v < lo - 1e-12 or v > hi + 1e-12:
                    return None
        ev = J.evaluate(env, pi, "exact")
        if ev["p"] > pbar + 1e-12:
            return None
        return ev["W"], pi

    best = (-np.inf, None)
    if incumbent is not None:
        best = incumbent

    def bound(B):
        """B: array n x 6 (tlo, thi, aLlo, aLhi, aHlo, aHhi) -> ub, feasible mask."""
        sLlo, sLhi = B[:, 0] / nL, B[:, 1] / nL
        sHlo, sHhi = (k - B[:, 1]) / nH, (k - B[:, 0]) / nH
        fa_L = a_range(mL.p, sLlo, sLhi)
        fa_H = a_range(mH.p, sHlo, sHhi)
        feas = (B[:, 3] >= fa_L[0]) & (B[:, 2] <= fa_L[1]) & (B[:, 5] >= fa_H[0]) & (B[:, 4] <= fa_H[1])
        _, _, pL, okL = mL.enclose(sLlo, sLhi, B[:, 2], B[:, 3])
        puL = mL._last_pub
        _, _, pH, okH = mH.enclose(sHlo, sHhi, B[:, 4], B[:, 5])
        puH = mH._last_pub
        ub = nL * mL.W_upper(sLlo, sLhi, B[:, 3]) + nH * mH.W_upper(sHlo, sHhi, B[:, 5])
        sure = np.ones(len(B), bool)
        if np.isfinite(pbar):
            feas &= ~((pL > pbar) & okL) & ~((pH > pbar) & okH)
            sure &= okL & okH & (puL <= pbar) & (puH <= pbar)
        if border:
            # pi linear in (t, aL, aH): interval of each pi component over the box
            for coef, lo, hi in rows:
                # pi_L0 = (t/nL - pL + aL)/(1-pL), pi_L1 = 1 - aL/pL, similarly H with s=(k-t)/nH
                pL_, pH_ = mL.p, mH.p
                cL0, cL1, cH0, cH1 = coef
                ct = cL0 / ((1 - pL_) * nL) - cH0 / ((1 - pH_) * nH)
                caL = cL0 / (1 - pL_) - cL1 / pL_
                caH = cH0 / (1 - pH_) - cH1 / pH_
                const = (cL0 * (-pL_) / (1 - pL_) + cL1 + cH0 * (k / nH - pH_) / (1 - pH_) + cH1)
                vmin = const + np.minimum(ct * B[:, 0], ct * B[:, 1]) + \
                    np.minimum(caL * B[:, 2], caL * B[:, 3]) + np.minimum(caH * B[:, 4], caH * B[:, 5])
                vmax = const + np.maximum(ct * B[:, 0], ct * B[:, 1]) + \
                    np.maximum(caL * B[:, 2], caL * B[:, 3]) + np.maximum(caH * B[:, 4], caH * B[:, 5])
                feas &= (vmax >= lo - 1e-12) & (vmin <= hi + 1e-12)
                sure &= (vmin >= lo) & (vmax <= hi)
        bound.sure = sure
        return ub, feas

    root = np.array([[tlo, thi, 0.0, mL.p, 0.0, mH.p]])
    boxes = root
    n_boxes = 1
    status = "converged"
    gub = np.inf
    pruned_max = -np.inf          # largest upper bound among boxes discarded by the threshold
    while True:
        # clip a-ranges to the feasible strip
        sLlo, sLhi = boxes[:, 0] / nL, boxes[:, 1] / nL
        sHlo, sHhi = (k - boxes[:, 1]) / nH, (k - boxes[:, 0]) / nH
        fL, fH = a_range(mL.p, sLlo, sLhi), a_range(mH.p, sHlo, sHhi)
        boxes[:, 2] = np.maximum(boxes[:, 2], fL[0]); boxes[:, 3] = np.minimum(boxes[:, 3], fL[1])
        boxes[:, 4] = np.maximum(boxes[:, 4], fH[0]); boxes[:, 5] = np.minimum(boxes[:, 5], fH[1])
        ok = (boxes[:, 2] <= boxes[:, 3]) & (boxes[:, 4] <= boxes[:, 5])
        boxes = boxes[ok]
        if len(boxes) == 0:
            gub = max(best[0], pruned_max)
            break
        ub, feas = bound(boxes)
        sure_all = bound.sure
        thr = best[0] + rtol * abs(best[0]) if np.isfinite(best[0]) else -np.inf
        keep = feas & (ub > thr)
        dropped = feas & ~keep
        if dropped.any():
            pruned_max = max(pruned_max, float(ub[dropped].max()))
        boxes, ub, sure_all = boxes[keep], ub[keep], sure_all[keep]
        if len(boxes) == 0:
            gub = max(best[0], pruned_max)
            break
        gub = max(float(ub.max()), best[0], pruned_max)
        order = np.argsort(-ub)
        for bx in boxes[order[:64]]:
            for pt in ((0.5 * (bx[0] + bx[1]), 0.5 * (bx[2] + bx[3]), 0.5 * (bx[4] + bx[5])),
                       (0.5 * (bx[0] + bx[1]), bx[3], bx[5])):
                pv = point_value(*pt)
                if pv is not None and pv[0] > best[0]:
                    best = pv
        if np.isfinite(best[0]) and gub - best[0] <= rtol * abs(best[0]):
            break
        if time.process_time() - t0 > time_limit:
            status = "time_limit"
            break
        sel = order[:batch] if len(order) > batch else order
        rest = np.setdiff1d(np.arange(len(boxes)), sel) if len(order) > batch else np.array([], int)
        bx = boxes[sel]
        wid = np.stack([(bx[:, 1] - bx[:, 0]) / max(thi - tlo, 1e-12),
                        (bx[:, 3] - bx[:, 2]) / mL.p, (bx[:, 5] - bx[:, 4]) / mH.p], axis=1)
        dim = np.where(sure_all[sel], 0, wid.argmax(axis=1))
        lo = bx[np.arange(len(bx)), 2 * dim]
        hi = bx[np.arange(len(bx)), 2 * dim + 1]
        mid = 0.5 * (lo + hi)
        b1, b2 = bx.copy(), bx.copy()
        b1[np.arange(len(bx)), 2 * dim + 1] = mid
        b2[np.arange(len(bx)), 2 * dim] = mid
        boxes = np.concatenate([b1, b2, boxes[rest]])
        n_boxes += 2 * len(bx)
    return dict(ub=float(gub), lb=float(best[0]),
                lb_pi=None if best[1] is None else np.asarray(best[1]).tolist(),
                gap=float(gub - best[0]), rel_gap=float((gub - best[0]) / abs(best[0])) if np.isfinite(best[0]) else None,
                n_boxes=int(n_boxes), seconds=time.process_time() - t0, status=status)
