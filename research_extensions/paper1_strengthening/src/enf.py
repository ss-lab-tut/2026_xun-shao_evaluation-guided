"""Enforcement structure of the class M in the (s, a) coordinates of one group.

Per group g (charge probability p = p_g, degradation d = d_g), a recommendation rule at z = 1
with (pi0, pi1) = P(SELL | y) enters a DER's compliant chain only through
    s = (1-p) pi0 + p pi1      probability of a SELL recommendation at z = 1
    a = p (1 - pi1)            probability that an empty battery is charged at z = 1.
Feasible (s, a): a in [max(0, p - s), min(p, 1 - s)].

The quantities used throughout (theory/proofs.md, Proposition 3):
    phi(z)  = E[gamma^tau ; the chains started at x = 1 and x = 0 merge by a SELL]   (coupling)
    D(z)    = V(1, z) - V(0, z) = (c_b - d) phi(z)
    Psi(z)  = gamma * sum_z' P_Z(z, z') D(z')       compliance value at regime z
    gain(I) = c_I + sigma_I Psi(z_I),   sigma_I in {-1, 0, +1}, c_I independent of the mechanism.

Everything is vectorised over arrays of (s, a). The module is checked against the independent
evaluator jr_core.der_eval (tests/test_enf.py).
"""
import pathlib
import sys
from itertools import product

import numpy as np

HERE = pathlib.Path(__file__).resolve()
REPO = HERE.parents[3]
# research/paper1/src/jr_core.py is journal_revision/src/jr_core.py with its release path pointed at
# release/src (byte-identical to the old vendor_release/src copy); moved 2026-11-07
sys.path.insert(0, str(REPO / "research" / "paper1" / "src"))
import jr_core as J          # noqa: E402  (also puts release/src on the path)

S = J.S
G = J.G
CB = S.C_BUY
VH = S.V_HOLD
INFOSETS = [(x, z, y, rec) for x, z, y, rec in product((0, 1), (0, 1), (0, 1), (0, 1))
            if not (z == 0 and rec == 1)]          # SELL is never recommended at z = 0


def a_range(p, s):
    s = np.asarray(s, float)
    return np.maximum(0.0, p - s), np.minimum(p, 1.0 - s)


def pi_of(p, s, a):
    pi1 = 1.0 - a / p
    pi0 = (s - p * pi1) / (1.0 - p)
    return pi0, pi1


def sa_of(p, pi0, pi1):
    return (1 - p) * pi0 + p * pi1, p * (1 - pi1)


class Group:
    def __init__(self, env, g):
        self.env, self.g = env, g
        self.N, self.k = env.N, env.k
        self.p = env.py[g]
        self.d = env.degr[g]
        self.P = np.asarray(env.pz, float)
        self.n = env.n(g)
        # mechanism-independent intercepts c_I and slopes sigma_I
        N, k = self.N, self.k
        self.c, self.sig, self.zI = [], [], []
        for (x, z, y, rec) in INFOSETS:
            def imm(act):
                cm = (k - 1 if rec == 1 else k) if z == 1 else 0
                C = cm + act
                return J._base(act, x, z, C, N, self.d) - J._charge(C, N)
            dev = 1 - rec
            c = imm(dev) - imm(rec)
            hold_charges = 1 if (x == 1 or y == 1) else 0
            # continuation: HOLD -> x' = hold_charges, SELL -> x' = 0
            sig = 0 if not hold_charges else (-1 if dev == 1 else +1)
            self.c.append(c)
            self.sig.append(sig)
            self.zI.append(z)
        self.c = np.array(self.c)
        self.sig = np.array(self.sig)
        self.zI = np.array(self.zI)
        # stage rewards under compliance at z = 1 (C = k) and z = 0 (C = 0)
        self.r_s1 = J._base(1, 1, 1, k, N, self.d) - J._charge(k, N)
        self.r_s0 = J._base(1, 0, 1, k, N, self.d) - J._charge(k, N)
        self.r_h1 = VH - J._charge(k, N)
        self.r_h0 = VH

    # ---------------- coupling functional and compliance values ----------------
    def phi(self, s, a):
        """(phi0, phi1) solving
             phi1 = s + (1 - s - a) gamma (P10 phi0 + P11 phi1)
             phi0 = (1 - p) gamma (P00 phi0 + P01 phi1)."""
        s, a = np.broadcast_arrays(np.asarray(s, float), np.asarray(a, float))
        P, p = self.P, self.p
        q = (1 - s - a) * G
        r = (1 - p) * G
        # [1 - q P11, -q P10; -r P01, 1 - r P00] [phi1; phi0] = [s; 0]
        a11, a12 = 1 - q * P[1, 1], -q * P[1, 0]
        a21, a22 = -r * P[0, 1], 1 - r * P[0, 0]
        det = a11 * a22 - a12 * a21
        phi1 = s * a22 / det
        phi0 = -a21 * s / det
        return phi0, phi1

    def Psi(self, s, a):
        phi0, phi1 = self.phi(s, a)
        D0, D1 = (CB - self.d) * phi0, (CB - self.d) * phi1
        P = self.P
        return G * (P[0, 0] * D0 + P[0, 1] * D1), G * (P[1, 0] * D0 + P[1, 1] * D1)

    def gains(self, s, a):
        """Array (..., 14) of one-shot deviation gains, closure (all information sets)."""
        Psi0, Psi1 = self.Psi(s, a)
        Ps = np.stack([Psi0, Psi1], axis=-1)            # (..., 2)
        return self.c + self.sig * Ps[..., self.zI]

    def p_limit(self, s, a):
        return np.maximum(0.0, self.gains(s, a).max(axis=-1))

    def p_exact(self, s, a, tol=0.0):
        """Exclude information sets of probability <= tol (faces of the pi-square)."""
        pi0, pi1 = pi_of(self.p, np.asarray(s, float), np.asarray(a, float))
        gn = self.gains(s, a)
        mask = np.ones(gn.shape, bool)
        for j, (x, z, y, rec) in enumerate(INFOSETS):
            if z == 1:
                pr = (pi0 if rec else 1 - pi0) if y == 0 else (pi1 if rec else 1 - pi1)
                mask[..., j] = pr > tol
        return np.maximum(0.0, np.where(mask, gn, -np.inf).max(axis=-1))

    def binding(self, s, a):
        j = int(np.argmax(self.gains(s, a)))
        return INFOSETS[j], self.sig[j]

    # ---------------- welfare ----------------
    def W(self, s, a):
        """Stationary average reward of one DER (chain on (x, z), x moves within the period)."""
        s, a = np.broadcast_arrays(np.asarray(s, float), np.asarray(a, float))
        P, p = self.P, self.p
        # marginal of z is stationary and independent of x
        pz1 = P[0, 1] / (P[0, 1] + P[1, 0])
        pz0 = 1 - pz1
        # chain on (x, z) with x transition at z: K_z(x -> x'); then z -> z' by P
        # states (x, z): 0:(0,0) 1:(0,1) 2:(1,0) 3:(1,1)
        sh = s.shape
        s_, a_ = s.ravel(), a.ravel()
        n = s_.size
        T = np.zeros((n, 4, 4))
        for x in (0, 1):
            for z in (0, 1):
                i = 2 * x + z
                if z == 1:
                    up = a_ if x == 0 else 1 - s_          # P(x' = 1)
                else:
                    up = np.full(n, p) if x == 0 else np.ones(n)
                for z2 in (0, 1):
                    T[:, i, 2 * 1 + z2] += up * P[z, z2]
                    T[:, i, 2 * 0 + z2] += (1 - up) * P[z, z2]
        M = np.transpose(T, (0, 2, 1)) - np.eye(4)
        M[:, 3, :] = 1.0
        rhs = np.zeros((n, 4)); rhs[:, 3] = 1.0
        dist = np.linalg.solve(M, rhs[..., None])[..., 0]
        rew = np.stack([np.full(n, self.r_h0),
                        s_ * self.r_s0 + (1 - s_) * self.r_h1,
                        np.full(n, self.r_h0),
                        s_ * self.r_s1 + (1 - s_) * self.r_h1], axis=1)
        return (dist * rew).sum(axis=1).reshape(sh)

    # ---------------- enforcement interval in a for fixed s ----------------
    def a_interval(self, s, pbar, iters=60):
        """[a_lo, a_hi] = {a in a_range(s) : p_limit(s, a) <= pbar} (an interval, Prop. 3).
        Returns (a_lo, a_hi, feasible). Vectorised over s."""
        s = np.atleast_1d(np.asarray(s, float))
        lo, hi = a_range(self.p, s)
        inc = self.sig < 0                 # gains increasing in a (Psi decreasing in a)
        dec = self.sig > 0
        const = self.sig == 0

        def mx(mask, s_, a_):
            gn = self.gains(s_, a_)
            return np.where(mask, gn, -np.inf).max(axis=-1)
        feas_const = mx(const, s, lo) <= pbar
        # a_hi: largest a with max_inc(a) <= pbar  (max_inc nondecreasing in a)
        ok_hi = mx(inc, s, hi) <= pbar
        ok_lo = mx(inc, s, lo) <= pbar
        L, H = lo.copy(), hi.copy()
        for _ in range(iters):
            m = 0.5 * (L + H)
            good = mx(inc, s, m) <= pbar
            L = np.where(good, m, L)
            H = np.where(good, H, m)
        a_hi = np.where(ok_hi, hi, np.where(ok_lo, L, np.nan))
        # a_lo: smallest a with max_dec(a) <= pbar (max_dec nonincreasing in a)
        okd_lo = mx(dec, s, lo) <= pbar
        okd_hi = mx(dec, s, hi) <= pbar
        L, H = lo.copy(), hi.copy()
        for _ in range(iters):
            m = 0.5 * (L + H)
            good = mx(dec, s, m) <= pbar
            H = np.where(good, m, H)
            L = np.where(good, L, m)
        a_lo = np.where(okd_lo, lo, np.where(okd_hi, H, np.nan))
        feas = feas_const & ok_lo & okd_hi & ~np.isnan(a_hi) & ~np.isnan(a_lo) & (a_lo <= a_hi + 1e-15)
        return a_lo, a_hi, feas

    def a_hi_closed(self, s, pbar):
        """Closed form of the a at which the charged-HOLD temptation at z = 1 equals pbar:
        solves Psi1(s, a) = c_I - pbar for a (phi is linear-fractional in a)."""
        j = INFOSETS.index((1, 1, 0, 0))
        target = (self.c[j] - pbar) / (G * (CB - self.d))     # = P10 phi0 + P11 phi1
        P, p = self.P, self.p
        r = (1 - p) * G
        # phi0 = rho phi1 with rho = r P01 / (1 - r P00); E1 := P10 phi0 + P11 phi1 = e phi1
        rho = r * P[0, 1] / (1 - r * P[0, 0])
        e = P[1, 0] * rho + P[1, 1]
        # phi1 = s + q e phi1, q = (1 - s - a) G  ->  phi1 = s / (1 - q e)
        # e * s / (1 - q e) = target  ->  q = (1 - e s / target) / e
        q = (1 - e * np.asarray(s, float) / target) / e
        return 1 - np.asarray(s, float) - q / G


def env_groups(env):
    return Group(env, 0), Group(env, 1)
