# Evaluation-Guided Design of Coordination Mechanisms for DERs

<!-- Add the CI badge once the repository URL is fixed:
     [![tests](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml) -->

Code and frozen preregistration for the paper *Evaluation-Guided Design of Coordination
Mechanisms for Distributed Energy Resources*.

A mediator issues private sell/hold recommendations to a population of distributed energy
resources that are coupled only through an aggregate. Compliance cannot be compelled, so
every mechanism is reported as a pair: the social welfare it achieves, and the smallest
enforcement penalty that makes compliance individually optimal. Both are computed **exactly**
— no sampling, no approximation — and the evaluator is regression-tested against independent
implementations to machine precision.

## What is here

| | |
|---|---|
| `src/` | the environment, the exact evaluator, the class ceilings, the first-best bound, and the two Deep Sets mediators |
| `experiments/` | the reported experiments, numbered in execution order |
| `tests/` | exact-evaluator regression and seal verification (run in CI; no torch needed) |
| `artifacts/` | frozen hand-design parameters and trained weights (seed 10) |
| `docs/preregistration/` | the specification frozen before implementation, both versions and their diff |
| `docs/reproduction.md` | full reproduction instructions |
| `docs/provenance.md` | commit hashes and what is deliberately not released |

## Quick start

    python -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/pytest -q                                  # exact evaluator + seal
    .venv/bin/python experiments/01_four_arm_sweep.py

Full run order is in [`docs/reproduction.md`](docs/reproduction.md).

## Preregistration and the test-set seal

The specification, the comparison set, the decision thresholds, and the data split were
frozen before implementation. `docs/preregistration/experiment_spec_v1.0.md` is that frozen
original; `v1.1` adds a Version History appendix and nothing else, which is verifiable by
`diff` (13 added lines, 0 deleted).

The test environments are sealed at two levels — on the environment list and on the parameter
values themselves — so that passing test parameters directly to an evaluator is blocked as
well. The seal is released exactly once, in `experiments/09_test_evaluation.py`.
`tests/test_seal.py` checks that the blocked and permitted paths behave as intended.

## Provenance of the core evaluator

`src/synthesis.py`, `src/structured.py` and `src/four_arm.py` are the
original evaluator assets and are **byte-identical to the versions used for the reported
results**. Everything else in `src/` was written for this study.

## Scope

Results are stated within the studied mechanism class: memoryless, permutation-equivariant,
using public information only, and selecting a fixed number of sellers. They are not claimed
for mechanisms with memory, with a variable aggregate, or with access to the private state of
charge.

## License and citation

MIT, see [`LICENSE`](LICENSE). Citation metadata is in [`CITATION.cff`](CITATION.cff).
