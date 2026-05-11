"""
Pytest configuration shared by all test suites.

Provides:
    QA_INPUTS / QA_REFS  -- path to QA fixture inputs/outputs
    tmp_out              -- per-test scratch directory (auto-cleaned)
    ctk_root             -- session-scoped headless Tk root (shared across
                            every UI test module; Tk only allows one
                            root per process so creating a fresh one per
                            module raises "Too early to use font")
"""

from __future__ import annotations

import os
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


# ---------------------------------------------------------------------------
# UI testing helpers
# ---------------------------------------------------------------------------
# Module-level lazy root: ``customtkinter.CTk()`` is the only legal way
# to obtain a usable root for our Themeable widgets, but Tkinter forbids
# more than one root per process. We therefore expose a SESSION-scoped
# fixture and never destroy it until the session ends.


def _try_create_ctk_root():
    """Attempt to create a headless CTk root, returning ``None`` on failure."""
    try:
        import customtkinter as ctk
    except Exception:
        return None
    try:
        root = ctk.CTk()
        root.withdraw()  # don't pop a window
        return root
    except Exception:
        return None


@pytest.fixture(scope="session")
def ctk_root():
    """Shared headless CTk root for every UI test.

    Skips if a Tk display isn't available (headless CI) or when the
    user opts out via ``PDFTOOLS_SKIP_UI=1``.
    """
    if os.environ.get("PDFTOOLS_SKIP_UI") == "1":
        pytest.skip("PDFTOOLS_SKIP_UI=1 -- UI tests disabled")
    root = _try_create_ctk_root()
    if root is None:
        pytest.skip("Tk display not available (headless?)")
    yield root
    try:
        root.destroy()
    except Exception:
        pass
