#!/usr/bin/env python3
"""
PDF Tools Pro - Point d'entrée principal
========================================

Application desktop unifiée pour la manipulation de fichiers PDF
(fusionner, diviser, compresser, surligner, annoter, extraire, renommer).

Usage:
    python main.py

Variables d'environnement reconnues:
    PDFTOOLS_DEBUG=1    Active les logs DEBUG sur stderr.

Layout du dépôt (référence pour les chemins runtime):
    main.py             ← ce fichier (entry-point)
    src/                ← code source applicatif
    assets/icons/       ← icônes (embarquées dans l'EXE PyInstaller)
    audit/              ← rapports d'audit (hors runtime)
    tests/              ← suite pytest (hors runtime)
    test/               ← campagne de qualification (hors runtime)
    scripts/            ← outillage qualité (hors runtime)
    dist/               ← exécutables produits (hors runtime)

License: MIT
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# --------------------------------------------------------------------- #
# Path bootstrap : add project root + src/ to PYTHONPATH so the rest of
# the app can do ``from src.core.logger import ...`` whether we're
# running from source or from a PyInstaller-frozen bundle.
# --------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

# --------------------------------------------------------------------- #
# Application metadata.  Kept in sync with pyproject.toml [project] by
# convention; we don't read pyproject at runtime to keep startup fast
# and avoid touching the filesystem for static strings the build already
# baked in. Since v1.0.x the project targets Python 3.13+ exclusively,
# so ``tomllib`` would be available, but the inline constants below
# are simpler and survive a frozen ``--onefile`` build untouched.
# --------------------------------------------------------------------- #
APP_NAME: str = "PDF Tools Pro"
APP_VERSION: str = "1.0.0"
APP_TAGLINE: str = "Professional PDF Processing Suite"
APP_USER_MODEL_ID: str = f"PDFToolsPro.v{APP_VERSION}"


def _get_icon_path() -> str:
    """Return the absolute path to the application icon.

    Handles both source mode (icon at ``assets/icons/icone.ico``) and
    the PyInstaller --onefile bundle (extracted to ``sys._MEIPASS``).
    """
    if hasattr(sys, "_MEIPASS"):
        return str(Path(sys._MEIPASS) / "assets" / "icons" / "icone.ico")
    return str(ROOT / "assets" / "icons" / "icone.ico")


APP_ICON: str = _get_icon_path()


# --------------------------------------------------------------------- #
# Boot helpers
# --------------------------------------------------------------------- #
def check_dependencies() -> bool:
    """Verify that every runtime dependency is importable.

    Returns:
        True if everything is installed; False otherwise (with a
        formatted error printed to stderr).
    """
    required = [
        ("customtkinter", "customtkinter"),
        ("fitz",          "PyMuPDF"),
        ("PIL",           "Pillow"),
        ("openpyxl",      "openpyxl"),
        ("reportlab",     "reportlab"),
    ]
    missing = []
    for import_name, pkg_name in required:
        try:
            __import__(import_name)
        except ImportError:
            missing.append(pkg_name)

    if not missing:
        return True

    print("=" * 60, file=sys.stderr)
    print(f"{APP_NAME} - Dépendances manquantes", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    print("\nLes bibliothèques suivantes sont requises :", file=sys.stderr)
    for lib in missing:
        print(f"  - {lib}", file=sys.stderr)
    print("\nInstalle-les avec :", file=sys.stderr)
    print("  pip install -r requirements.txt", file=sys.stderr)
    print("\nOu individuellement :", file=sys.stderr)
    print(f"  pip install {' '.join(missing)}", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    return False


def setup_windows_taskbar_icon() -> None:
    """Configure the Windows taskbar so our icon (not Python's) shows up.

    No-op on non-Windows. Failure is logged-once but never blocks startup.
    """
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except (AttributeError, OSError):
        # AttributeError on non-Windows (no `windll`), OSError if the
        # call itself fails.  In both cases we silently degrade -- the
        # user just sees the generic Python icon, the app still works.
        pass


def _configure_debug_logging() -> None:
    """Enable DEBUG logging when the env var is set."""
    if os.environ.get("PDFTOOLS_DEBUG", "0") == "1":
        import logging

        logging.basicConfig(
            level=logging.DEBUG,
            format="%(levelname)s:%(name)s:%(message)s",
        )


def _show_fatal_error(exc: BaseException) -> None:
    """Display a fatal startup error to the user.

    Tries a Tk dialog first (so a GUI user sees something), falls back
    to stderr if Tk itself isn't usable.
    """
    import traceback

    tb = traceback.format_exc()
    short = f"{type(exc).__name__}: {exc}"

    # Always log the full trace to stderr (PyInstaller --console
    # captures it; release-windowed loses it).
    print("\nErreur fatale au démarrage :", file=sys.stderr)
    print(short, file=sys.stderr)
    print(tb, file=sys.stderr)

    try:
        from tkinter import messagebox

        messagebox.showerror(
            f"{APP_NAME} — Erreur fatale",
            f"L'application n'a pas pu démarrer.\n\n{short}\n\n"
            "Détails complets dans la console (mode debug) ou dans "
            "pdftoolspro.log s'il a été créé.",
        )
    except Exception:  # noqa: BLE001 -- last-resort path
        pass


# --------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------- #
def main() -> int:
    """Boot the application.

    Returns the exit code (0 = clean shutdown, 1 = fatal error).
    """
    import time

    _configure_debug_logging()
    setup_windows_taskbar_icon()

    # Splash screen with progress (all in main thread).
    from src.utils.splash_screen import SplashScreen

    splash = SplashScreen(APP_NAME, APP_VERSION, width=450, height=220)
    splash.show()

    try:
        splash.update_progress(10, "Vérification des dépendances...")
        if not check_dependencies():
            splash.close()
            return 1

        splash.update_progress(20, "Chargement de la configuration...")
        from src.core.config import Config
        from src.core.logger import get_logger

        config = Config()
        logger = get_logger()

        splash.update_progress(40, "Initialisation des logs...")
        if config.get("save_logs", True):
            log_dir = config.get("log_dir")
            if log_dir:
                logger.set_log_file(os.path.join(log_dir, "pdftoolspro.log"))

        splash.update_progress(60, "Création de l'interface...")
        from src.ui.main_window import MainWindow

        app = MainWindow()
        time.sleep(0.1)

        splash.update_progress(80, "Application de l'icône...")
        if os.path.exists(APP_ICON):
            app.iconbitmap(APP_ICON)
        time.sleep(0.1)

        splash.update_progress(100, "Démarrage...")
        logger.info("=" * 40)
        logger.info(f"{APP_NAME} v{APP_VERSION}")
        logger.info(f"Thème actif : {config.get('theme', 'dark')}")
        logger.info(f"Dossier de configuration : {config.CONFIG_DIR}")
        logger.info("=" * 40)
        time.sleep(0.2)

        splash.close()

        # The splash created its own tk.Tk() root which became
        # tkinter._default_root.  Destroying it clears _default_root,
        # so CTk widgets can't create fonts/variables afterwards --
        # restore it to the main CTk window.
        # Audit 2026-05-14 : ``_default_root`` est un attribut prive de
        # tkinter (pas dans le stub public) ; setattr() satisfait mypy
        # sans changer le comportement runtime.
        import tkinter as tk

        # Direct write tolere par tkinter (attribut module dynamique).
        # mypy se plaint de ``attr-defined`` -> on suppress localement.
        tk._default_root = app  # type: ignore[attr-defined]

        app.mainloop()
        logger.info("Application fermée")
        return 0

    except SystemExit:
        # Re-raise so test runners / CI can interpret the code cleanly.
        splash.close()
        raise
    except BaseException as exc:
        splash.close()
        _show_fatal_error(exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
