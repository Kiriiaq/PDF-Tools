# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — PDF Tools Pro DEBUG (console + import tracing).

Identique au spec production SAUF :
  - ``console=True``         (invite cmd visible -- voir stderr/stdout)
  - ``name`` = ``PDFToolsPro-debug``
  - debug=False (on garde le bootloader rapide ; le ``--debug=imports``
    s'appliquerait à PyInstaller en CLI mais via spec on l'évite pour
    rester comparable au build prod en termes d'EXE).

Le wrapper ``runtime_hook`` ci-dessous affiche un timestamp de démarrage
et de fin sur stderr -- très utile en debug pour mesurer le temps
d'extraction MEIPASS et localiser un crash silencieux.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files

SPEC_DIR = Path(SPECPATH).resolve()  # noqa: F821
PROJECT_ROOT = SPEC_DIR.parent
sys.setrecursionlimit(10000)

APP_NAME = "PDFToolsPro-debug"
ENTRY = str(PROJECT_ROOT / "main.py")
ICON = str(PROJECT_ROOT / "assets" / "icons" / "icone.ico")

# ---------------------------------------------------------------------------
# Runtime hook : print de démarrage/fin sur stderr (debug uniquement)
# ---------------------------------------------------------------------------
RUNTIME_HOOK = SPEC_DIR / "_debug_runtime_hook.py"
RUNTIME_HOOK.write_text(
    "import atexit, sys, time\n"
    "_t0 = time.time()\n"
    "print(f'[PDFToolsPro DEBUG] start MEIPASS={sys._MEIPASS!r}', file=sys.stderr)\n"
    "@atexit.register\n"
    "def _shutdown():\n"
    "    print(f'[PDFToolsPro DEBUG] shutdown after {time.time()-_t0:.2f}s', "
    "          file=sys.stderr)\n",
    encoding="utf-8",
)

# ---------------------------------------------------------------------------
# Datas / hidden / excludes : copie de la spec prod
# ---------------------------------------------------------------------------
datas = [
    (str(PROJECT_ROOT / "assets"), "assets"),
    (str(PROJECT_ROOT / "src"), "src"),
]
datas += collect_data_files("customtkinter")
tkdnd_datas, tkdnd_binaries, tkdnd_hidden = collect_all("tkinterdnd2")
datas += tkdnd_datas
binaries = tkdnd_binaries

hidden_imports = [
    "customtkinter", "darkdetect",
    "tkinterdnd2", *tkdnd_hidden,
    "fitz", "pymupdf", "fitz.fitz",
    "pypdf", "pypdf.generic",
    "PyPDF2", "PyPDF2.generic",
    "reportlab", "reportlab.lib.colors", "reportlab.lib.pagesizes",
    "reportlab.lib.units", "reportlab.pdfgen.canvas",
    "reportlab.platypus", "reportlab.platypus.paragraph",
    "reportlab.platypus.tables",
    "pandas", "openpyxl",
    "PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont",
    "PIL._tkinter_finder",
    "unidecode",
]

excludes = [
    "matplotlib", "scipy", "sympy",
    "pytest", "mypy", "ruff", "IPython", "jupyter", "notebook",
    "pytest_cov", "pytest_asyncio", "pytest_benchmark",
    "pdf2docx", "weasyprint", "playwright",
    "tkinter.test", "unittest.test",
]

# ---------------------------------------------------------------------------
# Analysis + EXE -- console=True
# ---------------------------------------------------------------------------
a = Analysis(  # noqa: F821
    [ENTRY],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    runtime_hooks=[str(RUNTIME_HOOK)],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # ← profil DEBUG : invite cmd visible
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[ICON],
)
