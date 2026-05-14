# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — PDF Tools Pro (production / windowed).

Spec déclarative produite par le prompt "Build exécutable optimisé"
(audit Phase G, 2026-05-14). Equivalent strict de ``python build.py
release`` mais reproductible : un développeur peut lancer
``pyinstaller build/build_PDFToolsPro.spec`` sans build.py.

Profil :
  - ``onefile=True``  (un seul .exe, extraction MEIPASS au démarrage)
  - ``console=False`` (mode windowed -- aucune invite cmd)
  - ``strip=False``   (Windows : ``strip`` n'existe pas et casse l'EXE)
  - ``upx=False``     (UPX déclenche des faux positifs antivirus)
  - icon : assets/icons/icone.ico

Sortie :
  - ``dist/PDFToolsPro.exe``
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# PyInstaller exécute le spec depuis sa propre racine -> on s'aligne
# explicitement sur la racine projet pour que les paths relatifs marchent.
SPEC_DIR = Path(SPECPATH).resolve()  # noqa: F821 -- injecté par PyInstaller
PROJECT_ROOT = SPEC_DIR.parent
sys.setrecursionlimit(10000)  # pandas/numpy chains font exploser le default

APP_NAME = "PDFToolsPro"
ENTRY = str(PROJECT_ROOT / "main.py")
ICON = str(PROJECT_ROOT / "assets" / "icons" / "icone.ico")

# ---------------------------------------------------------------------------
# Datas (resources embarquées dans MEIPASS)
# ---------------------------------------------------------------------------
# 1. assets/ + src/ -- chemins relatifs préservés au runtime via
#    ``resource_path()`` (cf. src/utils/file_utils.py).
datas = [
    (str(PROJECT_ROOT / "assets"), "assets"),
    (str(PROJECT_ROOT / "src"), "src"),
]

# 2. CustomTkinter : thèmes JSON (blue/dark-blue/green) + fonts Roboto.
# Sans cela, la fenêtre est blanche au démarrage en mode frozen.
datas += collect_data_files("customtkinter")

# 3. tkinterdnd2 : lib native tkdnd (drag-and-drop). ``collect_all``
# remonte aussi les binaires (.dll / .so).
tkdnd_datas, tkdnd_binaries, tkdnd_hidden = collect_all("tkinterdnd2")
datas += tkdnd_datas
binaries = tkdnd_binaries

# ---------------------------------------------------------------------------
# Hidden imports
# ---------------------------------------------------------------------------
# Modules importés dynamiquement ou via try/except qui échappent à
# l'analyse statique de PyInstaller. Liste justifiée :
#
#   - ``customtkinter`` : import racine (parfois résolu, parfois non
#     selon la version pyinstaller -- on force).
#   - ``darkdetect`` : import optionnel de CTk pour auto-theme système.
#   - ``fitz`` / ``pymupdf`` / ``fitz.fitz`` : noms historiques de
#     PyMuPDF (selon la version, l'un OU l'autre est exporté).
#   - ``pypdf`` / ``pypdf.generic`` : backend PDF secondaire (audit
#     2026-05-14 : migration PyPDF2 -> pypdf).
#   - ``PyPDF2`` / ``PyPDF2.generic`` : fallback compat (try/except
#     dans pdf_engine + toolkit).
#   - ``reportlab.*`` : sous-modules cités explicitement par les
#     opérations (canvas, platypus, etc.).
#   - ``pandas``, ``openpyxl`` : data export (extractor).
#   - ``PIL._tkinter_finder`` : CRITIQUE -- sans cela CTkImage crashe
#     silencieusement (image qui ne s'affiche pas).
#   - ``unidecode`` : translittération métadonnées (renamer).
hidden_imports = [
    # UI
    "customtkinter", "darkdetect",
    "tkinterdnd2", *tkdnd_hidden,
    # PDF primary
    "fitz", "pymupdf", "fitz.fitz",
    # PDF secondary (preferred + compat fallback)
    "pypdf", "pypdf.generic",
    "PyPDF2", "PyPDF2.generic",
    # PDF generation
    "reportlab", "reportlab.lib.colors", "reportlab.lib.pagesizes",
    "reportlab.lib.units", "reportlab.pdfgen.canvas",
    "reportlab.platypus", "reportlab.platypus.paragraph",
    "reportlab.platypus.tables",
    # Data / Excel
    "pandas", "openpyxl",
    # Images
    "PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont",
    "PIL._tkinter_finder",
    # Unicode
    "unidecode",
]

# ---------------------------------------------------------------------------
# Excludes (gain de taille -- justifications)
# ---------------------------------------------------------------------------
# Vérifié par ``grep -r "<module>" src/`` : aucun usage dans
# l'application. Embarquer ces paquets ajoute 30-150 MB inutiles.
excludes = [
    # Plotting / scientific (jamais importé)
    "matplotlib", "scipy", "sympy",
    # Tooling dev (ne fait pas partie du runtime)
    "pytest", "mypy", "ruff", "IPython", "jupyter", "notebook",
    "pytest_cov", "pytest_asyncio", "pytest_benchmark",
    # PDF generators optionnels NON installés (try/except dans
    # toolkit.py : pdf_to_word / web_to_pdf). Les embarquer
    # forcerait pyinstaller à inclure leurs deps lourdes (cffi,
    # cairocffi, etc.). Si une de ces features devient critique,
    # retirer le module concerné de cette liste et le réinstaller.
    "pdf2docx", "weasyprint", "playwright",
    # Tests internes des stdlib
    "tkinter.test", "unittest.test",
]
# Note : pandas / numpy / Pillow NE SONT PAS exclus -- pandas est
# utilisé dans extractor.py (export Excel) et numpy est sa
# dépendance transitive obligatoire.

# ---------------------------------------------------------------------------
# Analysis + EXE
# ---------------------------------------------------------------------------
a = Analysis(  # noqa: F821
    [ENTRY],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    runtime_hooks=[],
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
    strip=False,   # Windows : strip casse l'EXE
    upx=False,     # UPX : faux positifs antivirus
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # ← profil PRODUCTION : pas de console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[ICON],
)
