"""Phase 3.9: the closed-form value of enforcement (src/enforcement_value.py) against central finite
differences of the 1-D relaxed search, on one environment per regime (pool environments of p35_numerics)."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C              # noqa: E402
import enf as E                 # noqa: E402
import enforcement_value as V   # noqa: E402

ROWS = [r for r in json.load(open(C.RES / "p35_numerics.json"))["rows"] if r["set"] != "timing"]


def _check(kind, tol):
    for r in ROWS:
        env = C.make_env(*r["env"])
        g = E.env_groups(env)
        pb = r["pbar"] - 1e-6
        R = V.regime(env, pb, g)
        if R["kind"] != kind:
            continue
        h = 1e-5
        fd = (V.U_num(env, pb + h, g) - V.U_num(env, pb - h, g)) / (2 * h)
        assert abs(R["dU"] - fd) <= tol * max(1.0, abs(fd)), (r["env"], R["dU"], fd)
        return R
    raise AssertionError("no environment of kind " + kind)


def test_both_bind_interior_and_lower_bound():
    R = _check("both_bind_interior", 1e-8)
    assert R["dU"] > R["zeta1k"]
    assert 0 < R["rem"] <= R["rem_bound"]


def test_both_bind_clipped():
    R = _check("both_bind_clip_tauL", 1e-6)
    assert R["dU_extra"] < 0


def test_one_bind_and_slack():
    R = _check("one_bind_corner_L", 1e-3)
    assert 0 < R["dU"] <= R["lam_binding"]
    assert _check("slack", 1e-12)["dU"] == 0.0
