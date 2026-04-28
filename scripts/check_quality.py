"""
Unified quality runner for PDF Tools Pro.

Runs in this order, each step independent (failure of one doesn't abort
the others -- final exit code is 0 only if ALL succeed):

    1. ruff check src/         (lint)
    2. ruff format --check src/ (format)
    3. mypy src/modules src/core (strict on hot-spots)
    4. pytest tests/ -q         (smoke + golden master)
    5. radon mi src --min B     (maintainability index)

Usage:
    python scripts/check_quality.py            # all checks
    python scripts/check_quality.py --fast     # skip mypy + radon
    python scripts/check_quality.py --fix      # ruff auto-fix + format
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Mypy debt baseline. Decreases as Phase E lands (the audit log carries the
# raw snapshot per tag in audit/_mypy_baseline.txt). Update this number
# whenever a refactor reduces it; CI rejects any regression above the value.
MYPY_BASELINE = 61


def step(label: str, cmd: list[str], *, cwd: Path = ROOT) -> tuple[bool, str]:
    """Run ``cmd`` and return (success, summary)."""
    print(f"\n--- {label} ---")
    if not shutil.which(cmd[0].split("/")[-1].split("\\")[-1]) and not cmd[0].startswith(sys.executable):
        # If first arg is a python module call we still let it through
        pass
    print(f"$ {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode == 0:
        # Print last line if any
        out = (r.stdout or r.stderr).strip().splitlines()
        tail = out[-1] if out else "(silent)"
        print(f"OK  {tail}")
        return True, tail
    # Print error tail
    print(r.stdout)
    if r.stderr:
        print(r.stderr, file=sys.stderr)
    return False, f"exit={r.returncode}"


def run_lint() -> bool:
    ok, _ = step("ruff check", [sys.executable, "-m", "ruff", "check", "src"])
    return ok


def run_format() -> bool:
    ok, _ = step("ruff format --check", [sys.executable, "-m", "ruff", "format", "--check", "src"])
    return ok


def run_mypy() -> bool:
    """Mypy with debt-based threshold."""
    print("\n--- mypy strict (modules + core) ---")
    r = subprocess.run([sys.executable, "-m", "mypy", "src/modules", "src/core"],
                        capture_output=True, text=True, cwd=ROOT)
    errors = r.stdout.count("error:")
    print(f"Mypy strict errors: {errors} (baseline: {MYPY_BASELINE})")
    if errors > MYPY_BASELINE:
        print(f"REGRESSION: errors increased by {errors - MYPY_BASELINE}.")
        # Print only NEW lines (heuristic: print last 30 error lines)
        for line in r.stdout.splitlines():
            if "error:" in line:
                print(f"  {line}")
        return False
    if errors < MYPY_BASELINE:
        print(f"PROGRESS: -{MYPY_BASELINE - errors} errors. Update MYPY_BASELINE in this script.")
    return True


def run_tests() -> bool:
    ok, _ = step("pytest tests/", [sys.executable, "-m", "pytest", "tests/", "-q",
                                     "--no-header", "--tb=short"])
    return ok


def run_radon() -> bool:
    """radon mi -- flag any module with rank below B (MI < 65)."""
    print("\n--- radon maintainability index ---")
    r = subprocess.run([sys.executable, "-m", "radon", "mi", "-s", "src"],
                        capture_output=True, text=True, cwd=ROOT)
    bad = []
    for line in r.stdout.splitlines():
        # format: "src\path - C (1.99)"
        if " - " in line and "(" in line:
            try:
                rank = line.split(" - ")[1].split(" ")[0]
                if rank in ("C", "D", "F"):
                    bad.append(line.strip())
            except Exception:
                pass
    if bad:
        print(f"Modules with MI < 65 (rank C+):")
        for b in bad:
            print(f"  {b}")
        # Known hot-spots from baseline -- not a hard fail yet
        print("Status: WARN (known debt, see baseline/before.json)")
    else:
        print("OK  All modules at rank B or better")
    return True   # warning, never block


def run_fix() -> bool:
    print("\n--- ruff auto-fix + format ---")
    subprocess.run([sys.executable, "-m", "ruff", "check", "src", "--fix"], cwd=ROOT)
    subprocess.run([sys.executable, "-m", "ruff", "format", "src"], cwd=ROOT)
    print("Done. Re-run without --fix to verify.")
    return True


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fast", action="store_true",
                    help="Skip mypy + radon (lint + format + tests only)")
    p.add_argument("--fix", action="store_true",
                    help="ruff auto-fix + format then exit")
    args = p.parse_args()

    if args.fix:
        return 0 if run_fix() else 1

    results = []
    results.append(("lint",   run_lint()))
    results.append(("format", run_format()))
    if not args.fast:
        results.append(("mypy", run_mypy()))
    results.append(("tests",  run_tests()))
    if not args.fast:
        results.append(("radon", run_radon()))

    # Summary
    print(f"\n{'='*60}")
    failed = [name for name, ok in results if not ok]
    for name, ok in results:
        symbol = "OK  " if ok else "FAIL"
        print(f"  {symbol}  {name}")
    if failed:
        print(f"\nFAILED steps: {', '.join(failed)}")
        return 1
    print(f"\nAll {len(results)} checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
