#!/usr/bin/env python3
"""Build PDFTools executable with PyInstaller.

Usage:
    python build.py                # Production build (windowed, stripped)
    python build.py --debug        # Debug build (console visible)
    python build.py --light        # Light build (no heavy libs embedded)
    python build.py --spec         # Use .spec files from build_packaging/
"""

import subprocess
import sys
import os
import shutil
import argparse
from pathlib import Path

# Prevent recursion errors during PyInstaller analysis (pandas/numpy deep graphs)
sys.setrecursionlimit(10000)

APP_NAME = "PDFToolsPro"
VERSION = "1.0.0"
ICON = "assets/icons/icone.ico"

HIDDEN_IMPORTS = [
    # UI
    "customtkinter", "darkdetect",
    # PDF primary
    "fitz", "pymupdf", "fitz.fitz",
    # PDF secondary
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
    # Packaging (customtkinter dependency)
    "packaging", "packaging.version", "packaging.requirements",
]

EXCLUDE_MODULES = [
    # Unused scientific/ML libs
    "scipy", "cv2", "dlib", "moviepy", "whisper",
    "matplotlib", "seaborn", "sklearn", "tensorflow", "torch",
    # Unused office/COM
    "oletools", "win32com", "pythoncom", "pywintypes",
    # Networking (not needed)
    "flask", "aiohttp", "openai", "requests",
    # Unused misc (causes hook errors or bloat)
    "rich", "IPython", "notebook", "jupyter",
    # Heavy deps pulled by pandas but not used by the app
    "pyarrow", "numba", "llvmlite", "sqlalchemy",
    "pydantic", "fsspec", "lxml", "pygments",
]

GLOBAL_EXCLUDES = [
    # Test/dev tools
    "unittest", "test", "tests", "pytest", "pydoc", "doctest",
    "lib2to3", "ensurepip", "venv", "distutils",
    "setuptools", "pkg_resources", "pip",
    "tkinter.test", "idlelib",
    # Test suites of bundled libs
    "matplotlib.tests", "numpy.tests", "pandas.tests", "scipy.tests",
]

# All heavy libs to strip in --light mode
ALL_HEAVY_LIBS = [
    "numpy", "pandas", "scipy", "cv2", "matplotlib", "seaborn",
    "pymupdf", "fitz", "reportlab", "shapely", "dlib",
    "moviepy", "whisper", "PIL", "Pillow",
    "docx", "pptx", "openpyxl", "xlrd", "xlsxwriter",
    "PyPDF2", "oletools", "win32com", "pythoncom", "pywintypes",
    "customtkinter", "darkdetect", "requests", "pydantic",
    "ollama", "rawpy", "imageio", "pillow_heif",
    "tqdm", "exifread", "piexif", "tinydb", "edge_tts",
    "flask", "aiohttp", "openai", "gtts", "praw", "bs4",
    "CTkMessagebox", "CTkToolTip", "easygui",
    "chardet", "unidecode", "send2trash", "yaml",
    "tomli", "tomli_w", "pdfplumber",
]


def build(light=False, debug=False, use_spec=False):
    project_dir = Path(__file__).parent
    dist_dir = project_dir / "dist"
    build_dir = project_dir / "build"

    # If using .spec files from build_packaging/
    if use_spec:
        spec_dir = project_dir / "build_packaging"
        spec_name = "build_PDFToolsPro_debug.spec" if debug else "build_PDFToolsPro.spec"
        spec_path = spec_dir / spec_name
        if not spec_path.exists():
            print(f"ERROR: {spec_path} not found")
            sys.exit(1)
        print(f"Building with {spec_name}...")
        result = subprocess.run([
            sys.executable, "-m", "PyInstaller",
            str(spec_path),
            "--distpath", str(dist_dir),
            "--workpath", str(build_dir),
            "--clean", "--noconfirm",
        ], cwd=str(project_dir))
        _post_build(result, dist_dir, build_dir, project_dir, debug)
        return

    suffix = "-light" if light else ("-debug" if debug else "")
    output_name = f"{APP_NAME}{suffix}"

    # Clean build artifacts
    if build_dir.exists():
        shutil.rmtree(build_dir)
    for spec in project_dir.glob("*.spec"):
        spec.unlink()
    dist_dir.mkdir(exist_ok=True)

    # Base command
    window_mode = "--console" if debug else "--noconsole"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile", window_mode,
        "--name", output_name,
        "--distpath", str(dist_dir),
        "--workpath", str(build_dir),
        "--specpath", str(project_dir),
        "--noconfirm",
    ]

    # Strip and UPX only for production
    if not debug:
        cmd.append("--strip")

    icon_path = project_dir / ICON
    if icon_path.exists():
        cmd.extend(["--icon", str(icon_path)])

    if light:
        keep = set(HIDDEN_IMPORTS)
        for mod in ALL_HEAVY_LIBS:
            if mod not in keep:
                cmd.extend(["--exclude-module", mod])
        for hi in HIDDEN_IMPORTS:
            cmd.extend(["--hidden-import", hi])
        for mod in GLOBAL_EXCLUDES:
            cmd.extend(["--exclude-module", mod])
    else:
        for hi in HIDDEN_IMPORTS:
            cmd.extend(["--hidden-import", hi])
        for mod in EXCLUDE_MODULES + GLOBAL_EXCLUDES:
            cmd.extend(["--exclude-module", mod])

    # Bundle assets and src
    for data_dir in ["assets", "src"]:
        src_path = project_dir / data_dir
        if src_path.exists():
            cmd.extend(["--add-data", f"{src_path}{os.pathsep}{data_dir}"])

    cmd.append(str(project_dir / "main.py"))

    mode = "debug" if debug else ("light" if light else "production")
    print(f"Building {output_name}.exe ({mode})...")
    result = subprocess.run(cmd, cwd=str(project_dir))
    _post_build(result, dist_dir, build_dir, project_dir, debug, output_name)


def _post_build(result, dist_dir, build_dir, project_dir, debug, output_name=None):
    """Post-build cleanup and verification."""
    if build_dir.exists():
        shutil.rmtree(build_dir)
    for spec in project_dir.glob("*.spec"):
        spec.unlink()

    if output_name is None:
        output_name = "PDFToolsPro_DEBUG" if debug else "PDFToolsPro"

    exe = dist_dir / f"{output_name}.exe"
    if result.returncode == 0 and exe.exists():
        size = exe.stat().st_size / (1024 * 1024)
        print(f"OK: {exe.name} ({size:.1f} MB)")
        if size > 100:
            print(f"WARNING: Size exceeds 100 MB - review excludes")
    else:
        print("BUILD FAILED")
        if not debug:
            print("TIP: Run with --debug to diagnose the issue")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=f"Build {APP_NAME}")
    parser.add_argument("--light", action="store_true",
                        help="Light build without heavy libraries")
    parser.add_argument("--debug", action="store_true",
                        help="Debug build with console visible")
    parser.add_argument("--spec", action="store_true",
                        help="Use .spec files from build_packaging/")
    args = parser.parse_args()
    build(light=args.light, debug=args.debug, use_spec=args.spec)
