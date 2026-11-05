"""Monte Carlo simulation of the explicit N-DER system under a constructed mechanism.

Nothing here uses Proposition 2: every DER is simulated, the mechanism draws a per-type
count vector from its lottery for the realized profile and then selects uniformly within
type, and rewards use the realized aggregate C.
"""
import numpy as np

import jr_core as J

S = J.S


class Mechanism:
    """Vectorised sampler for a mechanism {m: [(prob, counts)]}."""

    def __init__(self, env, mech):
        self.env = env
        nH1 = env.nH + 1
        n_m = (env.nL + 1) * nH1
        Lmax = max(len(v) for v in mech.values())
        self.cum = np.full((n_m, Lmax), 2.0)
        self.cnt = np.zeros((n_m, Lmax, 4), dtype=np.int64)
        for (mL, mH), lot in mech.items():
            i = mL * nH1 + mH
            probs = np.array([p for p, _ in lot])
            self.cum[i, :len(lot)] = np.cumsum(probs) / probs.sum()
            self.cum[i, len(lot) - 1] = 1.0
            self.cnt[i, :len(lot)] = np.array([c for _, c in lot])
        self.nH1 = nH1

    def select(self, y, rng):
        """y: (R, N) int array for R parallel systems at z = 1 -> (R, N) 0/1 selection."""
        env = self.env
        R, N = y.shape
        nL = env.nL
        typ = np.concatenate([y[:, :nL], 2 + y[:, nL:]], axis=1)       # 0 L0, 1 L1, 2 H0, 3 H1
        mid = y[:, :nL].sum(axis=1) * self.nH1 + y[:, nL:].sum(axis=1)
        u = rng.random(R)
        li = (u[:, None] >= self.cum[mid]).sum(axis=1)
        c = self.cnt[mid, li]                                            # (R, 4)
        key = typ + rng.random((R, N))                                   # sort by type, random within
        order = np.argsort(key, axis=1)
        typ_sorted = np.take_along_axis(typ, order, axis=1)
        nt = np.stack([(typ == t).sum(axis=1) for t in range(4)], axis=1)
        start = np.concatenate([np.zeros((R, 1), np.int64), np.cumsum(nt, axis=1)[:, :3]], axis=1)
        pos = np.arange(N)[None, :] - np.take_along_axis(start, typ_sorted, axis=1)
        chosen_sorted = pos < np.take_along_axis(c, typ_sorted, axis=1)
        out = np.zeros((R, N), dtype=np.int8)
        np.put_along_axis(out, order, chosen_sorted.astype(np.int8), axis=1)
        return out


def step_rewards(env, x, z, a):
    """Per-DER rewards (R, N) for actions a given x (R, N), z (R,)."""
    N = env.N
    C = a.sum(axis=1)
    price = np.where(z == 1, S.PI[1], S.PI[0]) - 2 * S.KAPPA * C / N
    degr = np.concatenate([np.full(env.nL, env.degr[0]), np.full(env.nH, env.degr[1])])
    sell = price[:, None] - np.where(x == 1, degr[None, :], S.C_BUY)
    r = np.where(a == 1, sell, S.V_HOLD) - (S.GAMMA_N * C * C / (N * N))[:, None]
    return r


def draw_y(env, R, rng):
    p = np.concatenate([np.full(env.nL, env.py[0]), np.full(env.nH, env.py[1])])
    return (rng.random((R, env.N)) < p[None, :]).astype(np.int8)


def next_x(x, y, a):
    return np.where(a == 1, 0, np.where((y == 1) | (x == 1), 1, 0)).astype(np.int8)


def next_z(env, z, rng):
    p1 = np.where(z == 1, env.pz[1, 1], env.pz[0, 1])
    return (rng.random(z.shape[0]) < p1).astype(np.int8)


def simulate_welfare(env, M, T, rng, burn=1000, R=1, n_batches=50):
    """Time-average welfare over T periods (after burn-in) for R independent systems.
    Returns (means (R,), batch-means standard errors (R,))."""
    N = env.N
    x = np.zeros((R, N), np.int8)
    z = np.zeros(R, np.int8)
    tot = np.zeros((R, T))
    for t in range(burn + T):
        y = draw_y(env, R, rng)
        a = np.zeros((R, N), np.int8)
        hi = np.where(z == 1)[0]
        if len(hi):
            a[hi] = M.select(y[hi], rng)
        w = step_rewards(env, x, z, a).sum(axis=1)
        if t >= burn:
            tot[:, t - burn] = w
        x = next_x(x, y, a)
        z = next_z(env, z, rng)
    means = tot.mean(axis=1)
    bm = tot[:, : (T // n_batches) * n_batches].reshape(R, n_batches, -1).mean(axis=2)
    se = bm.std(axis=1, ddof=1) / np.sqrt(n_batches)
    return means, se
