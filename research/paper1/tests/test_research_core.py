"""Tests for the Paper 1 research code (research/paper1/src). No randomness beyond fixed seeds,
no torch, about ten seconds in total.

What they pin down:
  * the independent evaluator (jr_core) agrees with release/src (design_class.welfare_from_pi);
  * the N = 2 counterexample of Proposition 2 has LP distance 0.25;
  * a realizable point is turned into an explicit mechanism that selects exactly k in every
    outcome and induces the target marginals (systematic rounding);
  * the 32 symmetric Border-type inequalities hold at realizable points (they are necessary);
  * Lemma 1 (charge monotonicity): for fixed s, W_g is nondecreasing in a;
  * the saved audit file reproduces the 16/16 and 14/16 counts.
"""
import json
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import jr_core as J  # noqa: E402  (also puts release/src on the path)
import design_class as DC  # noqa: E402
import environments as E  # noqa: E402

VAL = [(10, 4, 0.03), (10, 6, 0.05), (14, 5, 0.03), (14, 9, 0.05)]


def random_R_points(env, n, rng):
    """Points of R (expected sellers = k) with entries in [0, 1]."""
    out = []
    pL, pH = env.py
    while len(out) < n:
        pi = rng.uniform(0, 1, 4)
        ec = env.nL * ((1 - pL) * pi[0] + pL * pi[1]) + env.nH * ((1 - pH) * pi[2] + pH * pi[3])
        pi = pi * env.k / ec
        if (pi <= 1).all():
            out.append(pi)
    return out


@pytest.mark.parametrize("N,k,d", VAL)
def test_matches_release_evaluator(N, k, d):
    env = J.Env(N, k, d, 0.025)
    degr, py, _ = E.attributes(N, d, 0.025)
    rng = np.random.default_rng(1)
    for pi in random_R_points(env, 5, rng) + [np.full(4, k / N)]:
        mine = J.evaluate(env, pi)
        W, p = DC.welfare_from_pi(N, k, N // 2, N // 2, degr, py, pi)
        assert abs(mine["W"] - W) < 1e-12
        assert abs(mine["p"] - p) < 1e-12


def test_counterexample_N2():
    env = J.Env(2, 1, 0.0, 0.0)
    t, _ = J.realizability_lp(env, np.array([0.0, 1.0, 1.0, 0.0]))
    assert abs(t - 0.25) < 1e-9


EXP_C = {r["env"]: r for r in json.load(open(ROOT / "results" / "exp_c.json"))["rows"]}


@pytest.mark.parametrize("N,k,d", VAL)
def test_construct_exactly_k(N, k, d):
    env = J.Env(N, k, d, 0.025)
    targets = [np.full(4, k / N),                                     # UNI
               np.array(EXP_C[env.name()]["y_only"]["inf"]["pi"])]    # saved y-only optimum
    for pi in targets:
        t, r = J.realizability_lp(env, pi, return_r=True)
        assert t <= 1e-7
        mech = J.construct(env, r)
        ok, _ = J.check_mechanism(env, mech)
        assert ok
        assert np.abs(np.array(J.induced_pi(env, mech)) - pi).max() < 1e-9


def test_border_necessary_at_realizable_points():
    env = J.Env(10, 4, 0.03, 0.025)
    rng = np.random.default_rng(2)
    checked = 0
    for pi in random_R_points(env, 40, rng):
        t, _ = J.realizability_lp(env, pi)
        if t <= 1e-7:
            assert J.border_symmetric(env, pi) <= 1e-9
            checked += 1
    assert checked > 0


def test_lemma_m_monotone_in_a():
    env = J.Env(14, 9, 0.05, 0.025)
    p = env.py[0]
    s = 0.6
    a_lo, a_hi = max(0.0, p - s), min(p, 1 - s)
    w = []
    for a in np.linspace(a_lo, a_hi, 25):
        pi1 = 1 - a / p
        pi0 = (s - p * pi1) / (1 - p)
        w.append(J.der_eval(env, 0, pi0, pi1)["w"])
    assert all(w[i + 1] >= w[i] - 1e-12 for i in range(len(w) - 1))


def test_saved_relaxed_maximizer_counts():
    d = json.load(open(ROOT / "results" / "audit_relaxed_grid_realizability.json"))
    assert d["frozen_U"]["n"] == 16 and d["frozen_U"]["n_unrealizable"] == 16
    assert d["expB_grid"]["n"] == 16 and d["expB_grid"]["n_unrealizable"] == 14
    # re-check one unrealizable and one realizable Experiment B point with the LP
    rows = {r["env"]: r for r in d["rows"]}
    for (N, k, dd), realizable in (((10, 6, 0.05), False), ((30, 21, 0.03), True)):
        env = J.Env(N, k, dd, 0.025)
        t, _ = J.realizability_lp(env, np.array(rows[env.name()]["pi"]))
        assert (t <= 1e-7) == realizable
