"""Phase 4: environments calibrated to real data (experiments/phase4_protocol.md Sec. 2).

The frozen model constants live in the release module S and are copied at import into jr_core
(PRICE), enf (CB) and locus (CB). `patched` sets the price ratio (pi_0 = 1, pi_1 = ratio) and,
optionally, the purchase cost c_b in every copy for the duration of a block and restores them
afterwards. Groups (enf.Group) cache rewards at construction, so they must be built inside the
block. make_env sets p_L, p_H directly (the model's p_L + p_H = 1 is not imposed)."""
import contextlib

import numpy as np

import enf as E
import locus as LC

J = E.J
S = E.S


@contextlib.contextmanager
def patched(price_ratio, c_buy=None):
    old = (J.PRICE, S.PI, S.C_BUY, E.CB, LC.CB)
    try:
        pi = (1.0, float(price_ratio))
        J.PRICE = pi
        S.PI = pi
        if c_buy is not None:
            S.C_BUY = E.CB = LC.CB = float(c_buy)
        yield
    finally:
        J.PRICE, S.PI, S.C_BUY, E.CB, LC.CB = old


def make_env(N, k, delta, pL, pH, PZ):
    env = J.Env(N, k, delta, 0.0, np.asarray(PZ, float))
    env.py = (float(pL), float(pH))
    return env
