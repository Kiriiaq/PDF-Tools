#!/usr/bin/env python3
"""
PDF Tools Pro - Main Entry Point
================================

Application professionnelle unifiee pour la manipulation de fichiers PDF.

Usage:
    python main.py

License: MIT
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Application info
APP_NAME = "PDF Tools Pro"
APP_VERSION = "1.0.0"


def _get_icon_path():
    """Get icon path, compatible with PyInstaller .exe and dev mode."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, 'assets', 'icons', 'icone.ico')
    return os.path.join(os.path.dirname(__file__), 'assets', 'icons', 'icone.ico')


APP_ICON = _get_icon_path()


def check_dependencies():
    """Check if required dependencies are installed."""
    missing = []

    try:
        import customtkinter
    except ImportError:
        missing.append("customtkinter")

    try:
        import fitz
    except ImportError:
        missing.append("PyMuPDF")

    try:
        import PIL
    except ImportError:
        missing.append("Pillow")

    if missing:
        print("=" * 60)
        print("PDF Tools Pro - Dependances manquantes")
        print("=" * 60)
        print("\nLes bibliotheques suivantes sont requises :")
        for lib in missing:
            print(f"  - {lib}")
        print("\nInstallez-les avec :")
        print("  pip install -r requirements.txt")
        print("\nOu individuellement :")
        print(f"  pip install {' '.join(missing)}")
        print("=" * 60)
        return False

    return True


def setup_windows_taskbar_icon():
    """Configure Windows taskbar icon grouping."""
    try:
        import ctypes
        # Set app user model ID for Windows taskbar grouping
        myappid = f'pdftoolspro.{APP_VERSION}'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass  # Ignore on non-Windows systems


def main():
    """Main entry point with splash screen."""
    import time
    from src.utils.splash_screen import SplashScreen

    # Debug mode via environment variable
    if os.environ.get("PDFTOOLS_DEBUG", "0") == "1":
        import logging
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s:%(name)s:%(message)s")

    # Setup Windows taskbar icon
    setup_windows_taskbar_icon()

    # Splash screen with progress (all in main thread)
    splash = SplashScreen("PDF Tools Pro", APP_VERSION, width=450, height=220)
    splash.show()

    try:
        splash.update_progress(10, "Checking dependencies...")
        if not check_dependencies():
            splash.close()
            sys.exit(1)

        splash.update_progress(20, "Loading configuration...")
        from src.core.logger import get_logger
        from src.core.config import Config

        splash.update_progress(40, "Initializing logger...")
        config = Config()
        logger = get_logger()

        if config.get("save_logs", True):
            log_dir = config.get("log_dir")
            if log_dir:
                logger.set_log_file(os.path.join(log_dir, "pdftoolspro.log"))

        splash.update_progress(60, "Creating interface...")
        from src.ui.main_window import MainWindow
        app = MainWindow()
        time.sleep(0.1)

        splash.update_progress(80, "Setting up icons...")
        if os.path.exists(APP_ICON):
            app.iconbitmap(APP_ICON)
        time.sleep(0.1)

        splash.update_progress(100, "Starting application...")
        logger.info("=" * 40)
        logger.info(f"{APP_NAME} v{APP_VERSION}")
        logger.info("=" * 40)
        time.sleep(0.2)

        splash.close()

        # The splash screen created its own tk.Tk() root which became
        # tkinter._default_root. Destroying it clears _default_root,
        # so CTk widgets can't create fonts/variables afterwards.
        # Restore it to the main CTk window.
        import tkinter as tk
        tk._default_root = app

        app.mainloop()
        logger.info("Application fermee")

    except Exception as e:
        splash.close()
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
