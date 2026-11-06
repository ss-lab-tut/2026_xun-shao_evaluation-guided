"""Regression and fallback tests for Method 3 version 3 (src/design_v3.py), and checks of the
structural closed forms it relies on. Stored values come from saved result files; nothing is
written. Run from the repository root or this directory:
    python -m pytest -q research_extensions/paper1_strengthening/tests"""
import json
import pathlib
import sys

import numpy as np
import pytest

EXT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXT / "src"), str(EXT / "experiments")]
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import design_v3 as V3  # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

J = E.J
P35 = json.load(open(C.RES / "p35_numerics.json"))["rows"]
PE = {r["name"]: r for r in json.load(open(C.RES / "p36_E_evaluation.json"))["rows"]}


def setup(e):
    env = C.make_env(*e)
    pi_h, eh, _ = O.hand_design(env, C.FROZEN)
    return env, np.asarray(pi_h, float), eh, C.cap_of(eh["p"])


def assert_certified(v, pbar):
    assert v["status"] == "ok" and v["exactly_k"]
    assert v["p_exact"] <= pbar and v["hp_p_exact"] <= pbar


def pick(branch):
    return next(r for r in P35 if r["set"] != "timing" and r["methods"]["M3"]["info"]["branch"] == branch
                and r["methods"]["M3"]["stage"] == "rule")


@pytest.mark.parametrize("branch", ["B_nonempty", "B_empty"])
def test_matches_v2_on_pool(branch):
    r = pick(branch)
    env, pi_h, _, pbar = setup(r["env"])
    v = V3.method3_v3(env, pbar, pi_h, keep_mech=True)
    assert_certified(v, pbar)
    assert v["applicable"] and v["method"] == "M3" and v["branch"] == branch
    assert v["W"] == pytest.approx(r["methods"]["M3"]["W"], abs=1e-12)
    ok, _ = J.check_mechanism(env, v["_mech"])
    assert ok


def test_e17_reproduces_realizability_loss():
    r = PE["E17"]
    env, pi_h, eh, pbar = setup(r["env"])
    v = V3.method3_v3(env, pbar, pi_h)
    assert_certified(v, pbar)
    assert v["method"] == "M3" and v["stage"] == "repair"
    assert v["W"] == pytest.approx(r["methods"]["M3"]["W"], abs=1e-12)
    gap = (r["methods"]["F"]["W"] - v["W"]) / eh["W"]
    assert 1.1e-4 < gap < 1.25e-4                 # H4 failure (manuscript Sec. VII-D), unchanged


def test_n60_margin_in_both_evaluators():
    r = [x for x in P35 if x["set"] == "timing"][-1]
    assert r["env"][0] == 60
    env, pi_h, _, pbar = setup(r["env"])
    v = V3.method3_v3(env, pbar, pi_h)
    assert_certified(v, pbar)
    assert v["margin_double"] > 5e-7 and pbar - v["hp_p_exact"] > 5e-7


def test_conditions_fail_falls_back_to_unconditional_candidates():
    import p4_stageA as PA
    P = PA.calib_params("cb_unit", None)
    with CA.patched(P["ratio"], P["c_buy"]):
        env = CA.make_env(PA.N, 6, 0.03, P["pL"], P["pH"], P["PZ"])
        pi_h, eh, _ = O.hand_design(env, C.FROZEN)
        pbar = C.cap_of(eh["p"])
        v = V3.method3_v3(env, pbar, np.asarray(pi_h, float))
    assert not v["applicable"]
    assert all(c["name"] != "M3" for tier in v["tiers"] for c in tier)
    assert_certified(v, pbar)
    assert v["method"] in ("M1", "R1D")
    assert v["W"] > eh["W"]                        # version 2 returned the hand design here


def test_hand_design_is_not_assumed_safe():
    r = PE["E17"]
    env, pi_h, eh, _ = setup(r["env"])
    pbar = eh["p"] - 0.01
    hv, _ = V3.certify(env, pi_h, pi_h, pbar)
    assert not hv["accepted"]
    v = V3.method3_v3(env, pbar, pi_h)
    assert_certified(v, pbar)
    assert v["method"] != "HAND"


def test_no_certified_mechanism_at_zero_tolerance():
    env, pi_h, _, _ = setup(pick("B_nonempty")["env"])
    v = V3.method3_v3(env, 0.0, pi_h)
    assert v["status"] == "no_certified_mechanism" and "W" not in v


def test_locus_identity_and_common_slope():
    env, _, _, pbar = setup(pick("B_nonempty")["env"])
    groups = E.env_groups(env)
    loci = [LC.Locus(Gr, pbar) for Gr in groups]
    assert abs(loci[0].sigma - loci[1].sigma) < 1e-14
    for Gr, Lc in zip(groups, loci):
        s = np.linspace(0.3, 0.6, 5)
        a = 1 - s - Lc.b(s)
        inside = (a >= E.a_range(Gr.p, s)[0]) & (a <= E.a_range(Gr.p, s)[1])
        assert np.allclose(Gr.gains(s[inside], a[inside]).max(axis=-1), pbar, atol=1e-12)
        assert np.allclose(Gr.W(s[inside], a[inside]), Lc.w(s[inside]), atol=1e-12)
