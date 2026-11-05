"""Puts release/src on the import path, so the examples run from any directory."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "release" / "src"))
