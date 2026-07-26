# Reproduction

## Install

    python -m venv .venv
    .venv/bin/pip install -r requirements.txt

Verified with Python 3.12, numpy 2.5.1, scipy 1.18.0, torch 2.13.0.

This repository is a research artifact, not a library: the scripts put `src/` on the
path themselves, so there is nothing to install beyond the dependencies.

## Tests

    .venv/bin/pytest -q

`tests/test_evaluator.py` runs the exact-evaluator regression (one-shot deviation against a
dynamic-programming bisection, the closed form, the ROT/UNI coincidence at k = N/2, and
budget balance). `tests/test_seal.py` checks that the test-set seal blocks direct-parameter
paths and permits training and validation paths. Neither needs torch.

## Experiments, in order

    .venv/bin/python experiments/01_four_arm_sweep.py      # four-arm sweep, homogeneous
    .venv/bin/python experiments/02_hand_design.py         # invariants; freezes the hand design
    .venv/bin/python experiments/03_class_ceiling.py       # class ceiling U
    .venv/bin/python experiments/04_certified_ceiling.py   # certified ceiling U_c, frontier
    .venv/bin/python experiments/05_low_price_probe.py     # low-price quota probe
    .venv/bin/python experiments/06_train_deepsets.py      # trains both variants (seed 10)
    .venv/bin/python experiments/07_robustness.py          # six seeds x two budgets
    .venv/bin/python experiments/08_binding_point.py       # binding-point decomposition
    .venv/bin/python experiments/09_test_evaluation.py     # test evaluation (unseals)
    .venv/bin/python experiments/10_scalability.py         # scalability
    .venv/bin/python experiments/11_figures.py             # figures

Results are written to `results/`, figures to `figures/`; both are git-ignored. Frozen
artifacts are read from `artifacts/`.

Steps 03, 04, 08, 09 and 11 consume results produced by earlier steps, so run them in order.

## Randomness

The exact side uses no randomness and no seeds. The learning side fixes seed 10;
`07_robustness.py` sweeps six seeds and two training budgets. Re-running
`06_train_deepsets.py` regenerates `artifacts/model_*_seed10.pt` deterministically.

## The test-set seal

The test environments are held out and managed by a seal in `src/environments.py` and
`src/seal.py`. Two gates are enforced:

1. on the environment list, via `environments.test_envs`, and
2. on the parameter values themselves, so that passing test parameters directly to an
   evaluator — for instance to `first_best.solve_two_group` — is also blocked.

Both are released only by `environments.test_envs(unseal=True, reason=...)`, which is called
exactly once, in `experiments/09_test_evaluation.py`. All design choices are loaded from
`artifacts/` and are not modified after unsealing.
