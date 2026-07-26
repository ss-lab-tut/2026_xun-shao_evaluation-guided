"""Value-level seal on the test region.

Background. The seal originally guarded only the environment list,
``environments.test_envs``. That left open every path that passes parameters directly to an
evaluator, such as ``first_best.solve_two_group``. On 2026-07-26 a timing measurement took
one of those paths and incidentally observed two first-best values inside the test region;
the incident is disclosed in the paper.

Design. The check is on **contact with test-only values**, not on an exact match against the
test manifest. The reason is that the incident used test-region ``N``, ``DEGR`` and ``P_Y``
while keeping the *training* price transition, so it never matched a test environment
exactly and an exact-match check would have missed it. Contact with any one of

    N in {20, 24} / DEGR in {0.00, 0.02, 0.18, 0.20} / P_Y in {0.425, 0.575} / PZ = test PZ

is therefore refused. This is deliberately conservative, and it never collides with the
values used for training (DEGR in {0.04..0.16}, P_Y in {0.45, 0.55}) or validation
(DEGR in {0.05, 0.15}, P_Y in {0.475, 0.525}).

The seal is released only by ``environments.test_envs(unseal=True, reason=...)``, called
exactly once in the test evaluation.
"""
import numpy as np

_UNSEALED = False
_ROUND = 12


class SealError(PermissionError):
    """Raised on any attempt to touch a value reserved for the test region."""


def _mk(vals):
    return frozenset(round(float(v), _ROUND) for v in vals)


def _manifest():
    """Derive the test-only values from ``environments._TEST``, the single source of truth."""
    import environments as ES
    t = ES._TEST
    degr, py = set(), set()
    for d in t["delta"]:
        degr.add(ES.DEGR0 - d)
        degr.add(ES.DEGR0 + d)
    for dy in t["delta_y"]:
        py.add(ES.PY0 + dy)
        py.add(ES.PY0 - dy)
    return dict(N=_mk({n for n, _ in t["Nk"]}),
                degr=_mk(degr), py=_mk(py),
                delta=_mk(t["delta"]), delta_y=_mk(t["delta_y"]),
                pz=np.asarray(t["pz"], dtype=float))


_MF = None


def manifest():
    global _MF
    if _MF is None:
        _MF = _manifest()
    return _MF


def unseal(reason):
    global _UNSEALED
    _UNSEALED = True
    print(f"[!! SEAL] test region unsealed: {reason}")


def is_sealed():
    return not _UNSEALED


def _hits(vals, allowed):
    if vals is None:
        return []
    arr = np.atleast_1d(np.asarray(vals, dtype=float)).ravel()
    return [float(v) for v in arr if round(float(v), _ROUND) in allowed]


def check(where="", N=None, degr=None, py=None, pz=None,
          delta=None, delta_y=None):
    """Refuse any contact with a test-only value. Raises ``SealError`` if there is one."""
    if _UNSEALED:
        return
    mf = manifest()
    bad = []
    for nm, vals, allowed in (("N", N, mf["N"]), ("DEGR", degr, mf["degr"]),
                              ("P_Y", py, mf["py"]), ("delta", delta, mf["delta"]),
                              ("delta_y", delta_y, mf["delta_y"])):
        h = _hits(vals, allowed)
        if h:
            bad.append(f"{nm}={sorted(set(h))}")
    if pz is not None:
        a = np.asarray(pz, dtype=float)
        if a.shape == mf["pz"].shape and np.allclose(a, mf["pz"], atol=1e-12):
            bad.append("PZ = the test price transition")
    if bad:
        raise SealError(
            f"contact with test-region values in {where or 'an unnamed call'}: "
            f"{', '.join(bad)}.\n"
            "  The test environments are sealed until the final evaluation.\n"
            "  For timing measurements use values outside the test region, for example\n"
            "  N=18, delta=0.05, delta_y=0.025.\n"
            "  The only legitimate release is environments.test_envs(unseal=True, "
            "reason=...), called once.")


def check_two_group(nL, nH, degr_L, degr_H, py_L, py_H, where=""):
    check(where=where, N=nL + nH, degr=[degr_L, degr_H], py=[py_L, py_H])
