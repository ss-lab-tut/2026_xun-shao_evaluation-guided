"""Regression tests for the exact evaluator (no randomness, no torch)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import regression


def test_exact_evaluator_regression():
    results = regression.run_all()
    failed = [(name, detail) for name, ok, detail in results if not ok]
    assert not failed, f"exact evaluator regression failed: {failed}"
    assert len(results) >= 11
