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
APP_ICON = os.path.join(os.path.dirname(__file__), 'assets', 'icons', 'icone.ico')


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
    """Main entry point."""
    # Debug mode via environment variable
    if os.environ.get("PDFTOOLS_DEBUG", "0") == "1":
        import logging
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s:%(name)s:%(message)s")

    # Setup Windows taskbar icon
    setup_windows_taskbar_icon()

    # Check dependencies
    if not check_dependencies():
        sys.exit(1)

    # Import after dependency check
    from src.ui.main_window import MainWindow
    from src.core.logger import get_logger
    from src.core.config import Config

    # Initialize config
    config = Config()

    # Initialize logger
    logger = get_logger()

    # Enable file logging if configured
    if config.get("save_logs", True):
        log_dir = config.get("log_dir")
        if log_dir:
            logger.set_log_file(os.path.join(log_dir, "pdftoolspro.log"))

    # Log startup
    logger.info("=" * 40)
    logger.info(f"{APP_NAME} v{APP_VERSION}")
    logger.info("=" * 40)

    try:
        # Create and run application
        app = MainWindow()

        # Set window icon
        if os.path.exists(APP_ICON):
            app.iconbitmap(APP_ICON)

        app.mainloop()

    except Exception as e:
        logger.error(f"Erreur fatale: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    logger.info("Application fermee")


if __name__ == "__main__":
    main()
