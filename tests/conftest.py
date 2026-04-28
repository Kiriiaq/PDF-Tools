"""
Pytest configuration shared by all test suites.

Provides:
    QA_INPUTS  - path to test/inputs/ (existing QA fixtures)
    TMP_OUT    - per-test scratch directory (auto-cleaned)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

QA_INPUTS = ROOT / "test" / "inputs"
QA_REFS = ROOT / "test" / "outputs_reference"


@pytest.fixture(scope="session")
def qa_inputs() -> Path:
    """Path to the qualification fixtures (regenerable via test/scripts/_build_inputs.py)."""
    if not QA_INPUTS.exists():
        pytest.skip(f"QA fixtures not found at {QA_INPUTS}")
    return QA_INPUTS


@pytest.fixture(scope="session")
def qa_refs() -> Path:
    """Path to the qualification reference outputs."""
    return QA_REFS


@pytest.fixture()
def tmp_out(tmp_path: Path) -> Path:
    """Per-test scratch directory (auto-cleaned)."""
    out = tmp_path / "out"
    out.mkdir()
    return out
