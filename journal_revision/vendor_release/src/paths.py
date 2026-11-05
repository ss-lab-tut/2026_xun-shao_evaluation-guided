"""Repository paths.

Keeps generated results and frozen artifacts out of the source tree.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
ARTIFACTS = ROOT / "artifacts"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

for _d in (RESULTS, FIGURES):
    _d.mkdir(exist_ok=True)
