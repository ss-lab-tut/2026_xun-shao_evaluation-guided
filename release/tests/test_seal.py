"""Tests for the test-set seal.

Two gates must hold while the seal is engaged:

* the environment list, ``environments.test_envs``, must refuse to hand out test
  environments;
* the parameter values themselves must be refused wherever they are passed, including
  directly to an evaluator such as ``first_best.solve_two_group``. This second gate is what
  a list-only seal misses: a call can use test-region ``N``, ``DEGR`` and ``P_Y`` while
  keeping the training price transition, so it never matches a test environment exactly.

Training and validation values must pass unaffected.
"""
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import design_class  # noqa: E402
import environments as ES  # noqa: E402
import evaluator as H  # noqa: E402
import first_best as FB  # noqa: E402
import seal  # noqa: E402

TEST_PZ = np.array([[0.75, 0.25], [0.30, 0.70]])

BLOCKED = [
    # The 2026-07-26 incident: test parameters passed straight to the first-best solver.
    ("first_best.solve_two_group, the incident call",
     lambda: FB.solve_two_group(10, 10, 0.02, 0.18, 0.575, 0.425)),
    ("first_best.solve_two_group at N=24",
     lambda: FB.solve_two_group(12, 12, 0.02, 0.18, 0.575, 0.425)),
    ("environments.attributes, fully in the test region",
     lambda: ES.attributes(20, 0.08, 0.075)),
    ("environments.attributes, only the strength is a test value",
     lambda: ES.attributes(10, 0.10, 0.025)),
    ("evaluator.eval_sizek, test degradation cost",
     lambda: H.eval_sizek(10, 4, np.full(10, 0.4), np.full(10, 0.18), np.full(10, 0.5))),
    ("evaluator.eval_independent, test generation probability",
     lambda: H.eval_independent(10, np.full(10, 0.4), np.full(10, 0.1), np.full(10, 0.575))),
    ("evaluator.eval_fixed, test population size",
     lambda: H.eval_fixed(20, 6, np.full(20, 0.1), np.full(20, 0.5))),
    ("design_class.group_eval, test price transition",
     lambda: design_class.group_eval(10, 4, 0.1, 0.5, 0.4, 0.4, pz=TEST_PZ)),
    ("first_best.solve_homogeneous, test population size",
     lambda: FB.solve_homogeneous(20)),
]

PERMITTED = [
    ("training environment N=8", lambda: ES.attributes(8, 0.02, 0.05)),
    ("training environment N=12", lambda: ES.attributes(12, 0.06, 0.0)),
    ("validation environment N=10", lambda: ES.attributes(10, 0.03, 0.025)),
    ("validation environment N=14", lambda: ES.attributes(14, 0.05, 0.025)),
    ("homogeneous four-arm evaluation at N=16",
     lambda: H.eval_sizek(16, 8, H.pi_uniform(16, 8), np.full(16, 0.1), np.full(16, 0.5))),
    ("homogeneous first-best at N=16", lambda: FB.solve_homogeneous(16)),
    ("two-group first-best at validation values",
     lambda: FB.solve_two_group(7, 7, 0.05, 0.15, 0.525, 0.475)),
    ("a timing measurement outside the test region",
     lambda: FB.solve_two_group(9, 9, 0.05, 0.15, 0.525, 0.475)),
]


def test_seal_is_engaged():
    assert seal.is_sealed()


@pytest.mark.parametrize("label,call", BLOCKED, ids=[b[0] for b in BLOCKED])
def test_test_region_values_are_blocked(label, call):
    with pytest.raises((seal.SealError, PermissionError)):
        call()


def test_environment_list_is_blocked():
    with pytest.raises(PermissionError):
        ES.test_envs()


def test_unsealing_requires_a_reason():
    with pytest.raises(ValueError):
        ES.test_envs(unseal=True)


@pytest.mark.parametrize("label,call", PERMITTED, ids=[p[0] for p in PERMITTED])
def test_training_and_validation_values_pass(label, call):
    call()


def test_seal_still_engaged_afterwards():
    assert seal.is_sealed()
