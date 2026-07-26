"""The frozen split of environment parameters.

Heterogeneity model, frozen before implementation and unchanged since:

    two equal groups, a low-cost group L and a high-cost group H, n_L = n_H = N/2
        DEGR_L = DEGR0 - delta,   DEGR_H = DEGR0 + delta      (delta = strength)
        P_Y,L  = PY0 + delta_y,   P_Y,H  = PY0 - delta_y
    with DEGR0 = synthesis.DEGR = 0.10 and PY0 = synthesis.PY = 0.5.

The split is by environment parameter, not by trajectory:

    train       environments used for learning
    validation  the only environments used to choose the hand-design parameters
                (beta, (k_L, k_H)) and any hyperparameter
    test        held out entirely, opened exactly once for the final evaluation. It
                extrapolates in population size, in concentration k/N, and in
                heterogeneity strength, and changes the price transition, all at once.

Operationally the test environments are not consulted even while tuning the hand design.
This module therefore requires an explicit gate (``unseal=True``) and raises otherwise;
the value-level gate lives in ``seal.py``.
"""
import numpy as np

import seal
import synthesis as S

DEGR0 = S.DEGR
PY0 = S.PY

# ---- the frozen split; not revised in response to results ----
TRAIN = dict(
    Nk=[(8, 2), (8, 4), (8, 6), (12, 3), (12, 6), (12, 9)],
    delta=[0.02, 0.04, 0.06],
    delta_y=[0.0, 0.05],
    pz=None,                                     # the default S.PZ
)
VALIDATION = dict(
    Nk=[(10, 4), (10, 6), (14, 5), (14, 9)],     # unseen N and unseen k/N
    delta=[0.03, 0.05],
    delta_y=[0.025],
    pz=None,
)
_TEST = dict(
    Nk=[(20, 6), (20, 14), (24, 7), (24, 17)],   # unseen N and unseen k/N
    delta=[0.08, 0.10],                          # strength extrapolated beyond the range
    delta_y=[0.075],
    pz=np.array([[0.75, 0.25], [0.30, 0.70]]),   # changed price transition
)

_TEST_OPENED = False


def attributes(N, delta, delta_y):
    """Attribute vectors for the two groups. Indices below N/2 are the low-cost group."""
    seal.check("environments.attributes", N=N, delta=delta, delta_y=delta_y)
    assert N % 2 == 0, "N must be even so that the two groups are equal"
    nL = N // 2
    degr = np.array([DEGR0 - delta] * nL + [DEGR0 + delta] * (N - nL))
    py = np.array([PY0 + delta_y] * nL + [PY0 - delta_y] * (N - nL))
    assert (degr >= 0).all() and (0 < py).all() and (py < 1).all()
    group = np.array([0] * nL + [1] * (N - nL))     # 0 = L, 1 = H
    return degr, py, group


def _expand(spec):
    out = []
    for (N, k) in spec["Nk"]:
        for d in spec["delta"]:
            for dy in spec["delta_y"]:
                out.append(dict(N=N, k=k, delta=d, delta_y=dy, pz=spec["pz"]))
    return out


def train_envs():
    return _expand(TRAIN)


def validation_envs():
    return _expand(VALIDATION)


def test_envs(unseal=False, reason=""):
    """The test environments, released only for the final evaluation.

    This is the gate on the environment *list*; the gate on the parameter *values* is in
    ``seal.py``. Releasing through this function is the only legitimate route, and it
    releases both gates together.
    """
    global _TEST_OPENED
    if not unseal:
        raise PermissionError(
            "The test environments are sealed until the final evaluation. Releasing them "
            "requires unseal=True together with an explicit reason.")
    if not reason:
        raise ValueError("Unsealing requires an explicit reason (reason=...).")
    _TEST_OPENED = True
    seal.unseal(reason)                      # release the value-level gate as well
    print(f"[!!] test environments unsealed: {reason}")
    return _expand(_TEST)


def describe():
    tr, va = train_envs(), validation_envs()
    print("Frozen environment split")
    print(f"  train      : {len(tr):3d} environments  N={sorted({e['N'] for e in tr})} "
          f"delta={TRAIN['delta']} delta_y={TRAIN['delta_y']}")
    print(f"  validation : {len(va):3d} environments  N={sorted({e['N'] for e in va})} "
          f"delta={VALIDATION['delta']} delta_y={VALIDATION['delta_y']}")
    print("  test       : sealed")


if __name__ == "__main__":
    describe()
