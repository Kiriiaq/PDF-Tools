"""
Main window for PDF Tools Pro.
Modern CustomTkinter application with sidebar navigation.
"""

import customtkinter as ctk
from typing import Optional, Dict, Any
import os

from .theme import Theme
from .components.sidebar import Sidebar, SidebarItem, DEFAULT_SIDEBAR_ITEMS
from .components.log_panel import LogPanel
from .pages.base_page import BasePage
from .pages.annotator_page import AnnotatorPage
from .pages.extractor_page import ExtractorPage
from .pages.highlighter_page import HighlighterPage
from .pages.renamer_page import RenamerPage
from .pages.toolkit_page import ToolkitPage
from .pages.settings_page import SettingsPage
from .pages.help_page import HelpPage

from ..core.config import Config
from ..core.logger import get_logger, LogLevel


class MainWindow(ctk.CTk):
    """Main application window."""

    def __init__(self):
        """Initialize main window."""
        super().__init__()

        self.theme = Theme()
        self.colors = self.theme.colors
        self.config = Config()
        self.logger = get_logger()

        # Configure window
        self._configure_window()

        # Pages container
        self.pages: Dict[str, BasePage] = {}
        self.current_page: Optional[BasePage] = None

        # Create UI
        self._create_widgets()

        # Setup logger callback
        self._setup_logging()

        # Select default page
        self.select_page("toolkit")

        self.logger.info("Application démarrée", "Main")

    def _configure_window(self):
        """Configure main window properties."""
        self.title("PDF Tools Pro")

        # Window size from config
        width = self.config.get("window_width", 1400)
        height = self.config.get("window_height", 900)

        # Center window
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2

        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1200, 700)

        # Set theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Configure window colors
        self.configure(fg_color=self.colors.bg_dark)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Setup keyboard shortcuts
        self._setup_shortcuts()

    def _setup_shortcuts(self):
        """Setup global keyboard shortcuts."""
        # Navigation shortcuts
        self.bind("<Control-Key-1>", lambda e: self.select_page("toolkit"))
        self.bind("<Control-Key-2>", lambda e: self.select_page("extractor"))
        self.bind("<Control-Key-3>", lambda e: self.select_page("highlighter"))
        self.bind("<Control-Key-4>", lambda e: self.select_page("annotator"))
        self.bind("<Control-Key-5>", lambda e: self.select_page("renamer"))
        self.bind("<Control-Key-6>", lambda e: self.select_page("settings"))

        # General shortcuts
        self.bind("<Control-q>", lambda e: self._on_close())
        self.bind("<Control-Q>", lambda e: self._on_close())
        self.bind("<F1>", lambda e: self.select_page("help"))
        self.bind("<F5>", lambda e: self._refresh_current_page())
        self.bind("<Escape>", lambda e: self._cancel_current_operation())

        # File shortcuts
        self.bind("<Control-o>", lambda e: self._open_files())
        self.bind("<Control-O>", lambda e: self._open_files())

    def _refresh_current_page(self):
        """Refresh current page."""
        if self.current_page:
            self.current_page.on_hide()
            self.current_page.on_show()
            self.logger.info("Page actualisee", "Main")

    def _cancel_current_operation(self):
        """Cancel current operation if any."""
        if self.current_page and hasattr(self.current_page, 'cancel_processing'):
            self.current_page.cancel_processing()
            self.logger.info("Operation annulee", "Main")

    def _open_files(self):
        """Open file dialog for current page."""
        from tkinter import filedialog
        files = filedialog.askopenfilenames(
            title="Ouvrir des fichiers PDF",
            filetypes=[("Fichiers PDF", "*.pdf"), ("Tous les fichiers", "*.*")]
        )
        if files and self.current_page:
            if hasattr(self.current_page, 'file_panel'):
                for f in files:
                    self.current_page.file_panel.add_file(f)
            self.logger.info(f"{len(files)} fichier(s) ouvert(s)", "Main")

    def _create_widgets(self):
        """Create main window widgets."""
        # Main container
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True)

        # Sidebar
        self.sidebar = Sidebar(
            self.main_container,
            items=DEFAULT_SIDEBAR_ITEMS,
            on_select=self._on_page_select,
            width=220
        )
        self.sidebar.pack(side="left", fill="y")

        # Content area
        self.content_area = ctk.CTkFrame(
            self.main_container,
            fg_color=self.colors.bg_medium,
            corner_radius=0
        )
        self.content_area.pack(side="left", fill="both", expand=True)

        # Content header
        self.header = ctk.CTkFrame(
            self.content_area,
            fg_color="transparent",
            height=60
        )
        self.header.pack(fill="x", padx=20, pady=(15, 0))
        self.header.pack_propagate(False)

        # Page title
        self.page_title = ctk.CTkLabel(
            self.header,
            text="",
            font=("Segoe UI", 24, "bold"),
            text_color=self.colors.text_primary
        )
        self.page_title.pack(side="left")

        # Page description
        self.page_desc = ctk.CTkLabel(
            self.header,
            text="",
            font=("Segoe UI", 12),
            text_color=self.colors.text_muted
        )
        self.page_desc.pack(side="left", padx=20)

        # Page container
        self.page_container = ctk.CTkFrame(
            self.content_area,
            fg_color="transparent"
        )
        self.page_container.pack(fill="both", expand=True, padx=20, pady=15)

        # Bottom panel with logs
        self.bottom_panel = ctk.CTkFrame(
            self.content_area,
            fg_color="transparent",
            height=200
        )
        self.bottom_panel.pack(fill="x", padx=20, pady=(0, 15))
        self.bottom_panel.pack_propagate(False)

        # Log panel
        self.log_panel = LogPanel(self.bottom_panel)
        self.log_panel.pack(fill="both", expand=True)

        # Initialize pages
        self._init_pages()

    def _init_pages(self):
        """Initialize all pages."""
        page_configs = {
            "annotator": {
                "class": AnnotatorPage,
                "title": "Annotateur PDF",
                "desc": "Ajouter des annotations et commentaires aux documents PDF"
            },
            "extractor": {
                "class": ExtractorPage,
                "title": "Extracteur d'annotations",
                "desc": "Extraire toutes les annotations vers Excel avec captures d'écran"
            },
            "highlighter": {
                "class": HighlighterPage,
                "title": "Surlignage PDF",
                "desc": "Surligner automatiquement des mots et expressions"
            },
            "renamer": {
                "class": RenamerPage,
                "title": "Renommeur intelligent",
                "desc": "Renommer les PDFs académiques selon leurs métadonnées"
            },
            "toolkit": {
                "class": ToolkitPage,
                "title": "Boîte à outils PDF",
                "desc": "Compression, fusion, extraction, conversion et plus"
            },
            "settings": {
                "class": SettingsPage,
                "title": "Parametres",
                "desc": "Configuration de l'application"
            },
            "help": {
                "class": HelpPage,
                "title": "Aide",
                "desc": "Documentation et support"
            }
        }

        for page_id, config in page_configs.items():
            try:
                page = config["class"](
                    self.page_container,
                    log_callback=self._on_page_log
                )
                page.title = config["title"]
                page.description = config["desc"]
                self.pages[page_id] = page
            except Exception as e:
                self.logger.error(f"Erreur création page {page_id}: {e}", "Main")

    def _setup_logging(self):
        """Setup logging callbacks."""
        self.logger.add_callback(self._on_log_entry)

    def _on_log_entry(self, entry):
        """Handle log entry from global logger."""
        self.after(0, lambda: self.log_panel.add_log(entry))

    def _on_page_log(self, level: LogLevel, message: str, module: str = ""):
        """Handle log from page."""
        self.logger._log(level, message, module)

    def _on_page_select(self, page_id: str):
        """Handle page selection from sidebar."""
        self.select_page(page_id)

    def select_page(self, page_id: str):
        """Select and show a page."""
        if page_id not in self.pages:
            self.logger.warning(f"Page inconnue: {page_id}", "Main")
            return

        # Hide current page
        if self.current_page:
            self.current_page.pack_forget()
            self.current_page.on_hide()

        # Show new page
        page = self.pages[page_id]
        page.pack(fill="both", expand=True)
        page.on_show()

        # Update header
        self.page_title.configure(text=page.title)
        self.page_desc.configure(text=page.description)

        # Update sidebar selection
        self.sidebar.select(page_id)

        self.current_page = page
        self.logger.debug(f"Page affichée: {page_id}", "Main")

    def _on_close(self):
        """Handle window close."""
        # Save window size
        self.config.set("window_width", self.winfo_width())
        self.config.set("window_height", self.winfo_height())
        self.config.save()

        self.logger.info("Fermeture de l'application", "Main")
        self.destroy()

    def show_message(self, title: str, message: str, msg_type: str = "info"):
        """Show message dialog."""
        from tkinter import messagebox

        if msg_type == "info":
            messagebox.showinfo(title, message)
        elif msg_type == "warning":
            messagebox.showwarning(title, message)
        elif msg_type == "error":
            messagebox.showerror(title, message)

    def ask_confirmation(self, title: str, message: str) -> bool:
        """Show confirmation dialog."""
        from tkinter import messagebox
        return messagebox.askyesno(title, message)
