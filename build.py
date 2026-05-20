#!/usr/bin/env python3
"""Build PDF Tools Pro executable with PyInstaller.

Unified CLI per the audit prompt (Phase G.2):

    python build.py debug      # Debug build: console, --debug=imports, --noupx
    python build.py release    # Release-light: --windowed, optimized excludes
    python build.py all        # Both profiles
    python build.py clean      # Purge build/, dist/, *.spec

Profiles:
    debug   -> dist/PDFToolsPro-debug.exe   (console visible, larger, fast feedback)
    release -> dist/PDFToolsPro.exe         (windowed, no console, target <80 MB)

Common flags applied to both profiles:
    --onefile, --icon=assets/icons/icone.ico
    --add-data assets;assets
    --hidden-imports for fitz/PyPDF2/customtkinter/openpyxl/pandas/reportlab/PIL

Release-only:
    --windowed, --noupx (UPX triggers AV false positives)

Debug-only:
    --console, --debug=imports, --noupx
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Prevent recursion errors during PyInstaller analysis (pandas/numpy deep graphs)
sys.setrecursionlimit(10000)

# ---------------------------------------------------------------------------
# Build configuration
# ---------------------------------------------------------------------------
PROJECT_NAME = "PDFToolsPro"
PROJECT_VERSION = "1.0.0"
ICON = "assets/icons/icone.ico"

PROJECT_DIR = Path(__file__).resolve().parent
# DIST_DIR honors the ``BUILD_DIST_DIR`` env var so a parallel build
# (e.g. Python 3.13 vs Python 3.11) can produce its EXEs in a distinct
# folder without overwriting the previous artifacts. The default stays
# ``<project>/dist`` for backwards compatibility.
_dist_override = os.environ.get("BUILD_DIST_DIR")
DIST_DIR = Path(_dist_override).resolve() if _dist_override else (PROJECT_DIR / "dist")
BUILD_DIR = PROJECT_DIR / "build"

HIDDEN_IMPORTS = [
    # UI
    "customtkinter", "darkdetect",
    # Drag-and-drop (v1.0.x: PDF DnD on the file list panel)
    "tkinterdnd2",
    # PDF primary
    "fitz", "pymupdf", "fitz.fitz",
    # PDF secondary (audit 2026-05-14 : migration PyPDF2 -> pypdf).
    # Les noms PyPDF2 restent listes en fallback si l'environnement
    # cible ne dispose pas encore de pypdf.
    "pypdf", "pypdf.generic",
    "PyPDF2", "PyPDF2.generic",
    # PDF generation
    "reportlab", "reportlab.lib.colors", "reportlab.lib.pagesizes",
    "reportlab.lib.units", "reportlab.pdfgen.canvas",
    "reportlab.platypus", "reportlab.platypus.paragraph",
    "reportlab.platypus.tables",
    # Data/Excel
    "pandas", "pandas.io.formats.excel",
    "openpyxl", "openpyxl.styles", "openpyxl.utils",
    # Image
    "PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont",
    # Unicode
    "unidecode",
    # Tkinter internals
    "tkinter", "tkinter.filedialog", "tkinter.messagebox", "_tkinter",
    # customtkinter dependency
    "packaging", "packaging.version", "packaging.requirements",
    # Audit Lot — modules optionnels désormais installés et bundle-és :
    #   PDF/A, XMP -> pikepdf
    #   PDF -> Excel (tables) -> pdfplumber
    #   PDF -> Markdown -> pymupdf4llm
    #   PDF -> Word -> pdf2docx (mise en page fidèle) ou docx (fallback texte)
    #   PDF -> PowerPoint -> pptx
    #   OCR -> pytesseract + pdf2image (Tesseract.exe externe)
    #   Web -> PDF -> pdfkit (wkhtmltopdf externe) ou playwright
    "pikepdf",
    "pdfplumber",
    "pymupdf4llm",
    "pdf2docx",
    "docx",
    "pptx",
    "pytesseract",
    "pdf2image",
    "pdfkit",
    # lxml requis par pdf2docx (PDF -> Word), python-docx et python-pptx
    "lxml",
    "lxml.etree",
    "lxml._elementpath",
]

# Excluded by default for both profiles -- these libs are NOT used by the
# app and pulling them in via auto-discovery causes hook errors / bloat.
EXCLUDE_MODULES = [
    # Scientific / ML
    "scipy", "cv2", "dlib", "moviepy", "whisper",
    "matplotlib", "seaborn", "sklearn", "tensorflow", "torch",
    # Office / COM
    "oletools", "win32com", "pythoncom", "pywintypes",
    # Networking — note : ``requests`` retiré des exclusions car
    # désormais utilisé par crossref.py (R1).
    "flask", "aiohttp", "openai",
    # IDE / notebooks
    "rich", "IPython", "notebook", "jupyter",
    # Heavy pandas optional deps
    # Note : ``lxml`` était dans cette liste mais a été retiré car
    # requis par pdf2docx (PDF -> Word). Promu en HIDDEN_IMPORTS.
    "pyarrow", "numba", "llvmlite", "sqlalchemy",
    "pydantic", "fsspec", "pygments",
]

# Always-excluded (test / dev / packaging tooling)
GLOBAL_EXCLUDES = [
    "unittest", "test", "tests", "pytest", "pydoc", "doctest",
    "lib2to3", "ensurepip", "venv", "distutils",
    "setuptools", "pkg_resources", "pip",
    "tkinter.test", "idlelib",
    "matplotlib.tests", "numpy.tests", "pandas.tests", "scipy.tests",
    "PIL.tests",
]

SIZE_TARGET_MB = 80


# ---------------------------------------------------------------------------
# Build profiles
# ---------------------------------------------------------------------------
def build_profile(profile: str) -> Path:
    """Build a single profile and return the path to the produced .exe.

    Raises SystemExit on failure (PyInstaller non-zero return).
    """
    if profile not in ("debug", "release"):
        raise ValueError(f"Unknown profile: {profile!r}")

    suffix = "-debug" if profile == "debug" else ""
    output_name = f"{PROJECT_NAME}{suffix}"

    # Clean stale build dir + .spec files only (keep prior dist exes around)
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    for spec in PROJECT_DIR.glob("*.spec"):
        spec.unlink()
    DIST_DIR.mkdir(exist_ok=True)

    cmd: list[str] = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--name", output_name,
        "--distpath", str(DIST_DIR),
        "--workpath", str(BUILD_DIR),
        "--specpath", str(PROJECT_DIR),
        "--noconfirm",
        "--noupx",  # always: UPX triggers AV false positives
    ]

    # Profile-specific flags
    if profile == "debug":
        cmd.extend(["--console", "--debug=imports"])
    else:  # release
        cmd.append("--windowed")

    # Icon
    icon_path = PROJECT_DIR / ICON
    if icon_path.exists():
        cmd.extend(["--icon", str(icon_path)])

    # Hidden imports + excludes
    for hi in HIDDEN_IMPORTS:
        cmd.extend(["--hidden-import", hi])
    for mod in EXCLUDE_MODULES + GLOBAL_EXCLUDES:
        cmd.extend(["--exclude-module", mod])

    # tkinterdnd2 ships native Tcl scripts + .dll under ``tkdnd/<plat>/``
    # that PyInstaller's static analysis doesn't pick up as code. We use
    # ``--collect-all`` so the whole package (Python + data) is bundled.
    # If tkinterdnd2 isn't installed the build still succeeds without
    # DnD; the runtime falls back to no-op gracefully.
    try:
        import tkinterdnd2  # noqa: F401 -- import-time presence check
    except Exception:
        pass
    else:
        cmd.extend(["--collect-all", "tkinterdnd2"])

    # Bundle assets + src
    for data_dir in ("assets", "src"):
        src_path = PROJECT_DIR / data_dir
        if src_path.exists():
            cmd.extend(["--add-data", f"{src_path}{os.pathsep}{data_dir}"])

    cmd.append(str(PROJECT_DIR / "main.py"))

    print(f"\n{'='*60}\nBuilding {output_name}.exe ({profile})...\n{'='*60}")
    print(f"$ {' '.join(cmd[:8])} ...")
    result = subprocess.run(cmd, cwd=str(PROJECT_DIR))

    # Cleanup intermediate build dir + spec
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    for spec in PROJECT_DIR.glob("*.spec"):
        spec.unlink()

    exe = DIST_DIR / f"{output_name}.exe"
    if result.returncode != 0 or not exe.exists():
        print(f"\nBUILD FAILED for profile {profile!r}.")
        if profile == "release":
            print("TIP: run `python build.py debug` to see the import trace.")
        sys.exit(1)

    size_mb = exe.stat().st_size / (1024 * 1024)
    print(f"\nOK  {exe.name}  size={size_mb:.1f} MB  target<={SIZE_TARGET_MB} MB")
    if size_mb > SIZE_TARGET_MB:
        print(f"WARNING: size exceeds {SIZE_TARGET_MB} MB -- review excludes")
    return exe


# ---------------------------------------------------------------------------
# Smoke test (headless launch + kill)
# ---------------------------------------------------------------------------
def smoke_test_exe(exe_path: Path, timeout_s: float = 8.0) -> bool:
    """Launch the EXE and kill it after ``timeout_s``.

    Returns True if the process started and was killable cleanly. Crash
    detection: if the process exits before the timeout with rc != 0, we
    consider the smoke test failed.
    """
    if not exe_path.exists():
        print(f"SMOKE FAIL: {exe_path} does not exist")
        return False

    print(f"\nSmoke launching {exe_path.name} (timeout={timeout_s}s)...")
    try:
        proc = subprocess.Popen(
            [str(exe_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:
        print(f"SMOKE FAIL: cannot launch: {exc}")
        return False

    try:
        # Wait up to timeout_s; if it exits before that it's likely a crash.
        rc = proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        # Expected: app entered mainloop. Kill it cleanly.
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        print(f"SMOKE OK  : {exe_path.name} ran {timeout_s}s without crashing")
        return True

    # Process exited within the timeout window -> likely a crash
    out = (proc.stdout.read() if proc.stdout else b"").decode(errors="replace")
    err = (proc.stderr.read() if proc.stderr else b"").decode(errors="replace")
    print(f"SMOKE FAIL: exit code {rc} after <{timeout_s}s")
    if out.strip():
        print(f"  stdout (tail):\n{out[-1000:]}")
    if err.strip():
        print(f"  stderr (tail):\n{err[-1000:]}")
    return False


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------
def cmd_clean() -> None:
    """Purge build/, dist/, *.spec at project root."""
    removed = []
    for path in (BUILD_DIR, DIST_DIR):
        if path.exists():
            shutil.rmtree(path)
            removed.append(str(path.relative_to(PROJECT_DIR)))
    for spec in PROJECT_DIR.glob("*.spec"):
        spec.unlink()
        removed.append(spec.name)
    if removed:
        print("Removed:")
        for r in removed:
            print(f"  - {r}")
    else:
        print("Nothing to clean.")


def cmd_debug() -> None:
    exe = build_profile("debug")
    smoke_test_exe(exe)


def cmd_release() -> None:
    exe = build_profile("release")
    smoke_test_exe(exe)


def cmd_all() -> None:
    cmd_debug()
    cmd_release()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(
        description=f"Build {PROJECT_NAME} {PROJECT_VERSION}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "command",
        choices=("debug", "release", "all", "clean"),
        help="What to do.",
    )
    args = parser.parse_args()

    cmds = {
        "debug":   cmd_debug,
        "release": cmd_release,
        "all":     cmd_all,
        "clean":   cmd_clean,
    }
    cmds[args.command]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
