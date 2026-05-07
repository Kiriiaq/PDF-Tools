"""
Main window for PDF Tools Pro.
Modern CustomTkinter application with sidebar navigation.
"""

import customtkinter as ctk

from ..core.config import Config
from ..core.logger import LogLevel, get_logger
from .components.destination_panel import DestinationPanel
from .components.log_panel import LogPanel
from .components.sidebar import DEFAULT_SIDEBAR_ITEMS, Sidebar
from .pages.annotator_page import AnnotatorPage
from .pages.base_page import BasePage
from .pages.extractor_page import ExtractorPage
from .pages.help_page import HelpPage
from .pages.highlighter_page import HighlighterPage
from .pages.renamer_page import RenamerPage
from .pages.toolkit_page import ToolkitPage
from .theme import Theme, Themeable, ThemeManager


class MainWindow(Themeable, ctk.CTk):
    """Main application window. Themeable: live re-color on theme switch."""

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
        self.pages: dict[str, BasePage] = {}
        self.current_page: BasePage | None = None

        # Create UI
        self._create_widgets()

        # Setup logger callback
        self._setup_logging()

        # Select default page
        self.select_page("toolkit")

        self.logger.info("Application démarrée", "Main")

    def _configure_window(self):
        """Configure main window properties."""
        # Title format follows the audit checklist (Phase G.4):
        # ``{PROJECT_NAME} v{VERSION} - {TAGLINE}``
        self.title("PDF Tools Pro v1.0.0 - Professional PDF Processing Suite")

        # 90% of screen size
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = int(screen_width * 0.9)
        height = int(screen_height * 0.9)
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2

        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1200, 700)

        # Apply theme from saved config (defaults to ``dark`` on first
        # run). Theme.set_mode is the single source of truth; it both
        # picks the palette and forwards to ctk.set_appearance_mode.
        from ..core.config import Config

        Theme.set_mode(Config().get("theme", "dark"))
        ctk.set_default_color_theme("blue")

        # Configure window colors
        self.configure(fg_color=self.colors.bg_dark)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Setup keyboard shortcuts
        self._setup_shortcuts()

    def _setup_shortcuts(self):
        """Setup global keyboard shortcuts.

        ``bind_all`` instead of ``bind`` is critical here: when the
        focus is on a CTkEntry, CTkScrollableFrame or any other child
        widget, ``self.bind`` does NOT receive the keypress because
        the event is consumed by the focused widget's own bindtags
        chain. ``bind_all`` registers on every widget of the app so
        shortcuts work regardless of focus -- which is what users
        expect from "global" hotkeys (T-002 / T-003 fix).
        """
        # Navigation shortcuts
        self.bind_all("<Control-Key-1>", lambda e: self.select_page("toolkit"))
        self.bind_all("<Control-Key-2>", lambda e: self.select_page("extractor"))
        self.bind_all("<Control-Key-3>", lambda e: self.select_page("highlighter"))
        self.bind_all("<Control-Key-4>", lambda e: self.select_page("annotator"))
        self.bind_all("<Control-Key-5>", lambda e: self.select_page("renamer"))
        # Ctrl+6 used to jump to Settings; the page was removed in v1.0.x
        # so the shortcut is intentionally NOT rebound. Pressing it now
        # is a silent no-op (no error, no log).

        # General shortcuts
        self.bind_all("<Control-q>", lambda e: self._on_close())
        self.bind_all("<Control-Q>", lambda e: self._on_close())
        self.bind_all("<F1>", lambda e: self.select_page("help"))
        self.bind_all("<F5>", lambda e: self._refresh_current_page())
        self.bind_all("<Escape>", lambda e: self._cancel_current_operation())

        # File shortcuts
        self.bind_all("<Control-o>", lambda e: self._open_files())
        self.bind_all("<Control-O>", lambda e: self._open_files())

    # ------------------------------------------------------------------
    # Themeable contract
    # ------------------------------------------------------------------
    def apply_theme(self) -> None:
        """Re-read every color and re-apply.

        Called by :class:`ThemeManager` on every mode switch.  Updates
        the persistent surfaces (content area, header, page title /
        description, the two header buttons) so a flip of the ☀/🌙
        toggle reflects everywhere immediately, without restart.

        Per-page widget refresh is delegated to each page's own
        Themeable / apply_theme implementation; this method only
        handles MainWindow-owned widgets.
        """
        tm = ThemeManager()
        # Sync legacy bridge so any later self.colors.* read sees the
        # active palette.
        self.colors = self.theme.colors

        # Content area + header (background + texts)
        if hasattr(self, "content_area"):
            try:
                self.content_area.configure(fg_color=tm.get("bg_secondary"))
            except Exception:
                return  # too early -- widgets not built yet
        if hasattr(self, "page_title"):
            self.page_title.configure(text_color=tm.get("text_primary"))
        if hasattr(self, "page_desc"):
            self.page_desc.configure(text_color=tm.get("text_secondary"))

        # Header action buttons (theme toggle + settings gear). Both
        # use the secondary "ghost" style so they sit lightly in the
        # header.
        for attr in ("settings_gear_btn", "theme_toggle_btn"):
            btn = getattr(self, attr, None)
            if btn is not None:
                btn.configure(
                    fg_color=tm.get("bg_elevated"),
                    hover_color=tm.get("border"),
                    text_color=tm.get("text_primary"),
                    border_color=tm.get("border"),
                )
        # Theme icon flips on mode change so the displayed icon always
        # represents the *next* mode the user would activate.
        if hasattr(self, "theme_toggle_btn"):
            self.theme_toggle_btn.configure(text=self._theme_toggle_icon())

    def _theme_toggle_icon(self) -> str:
        """Return the icon for the theme toggle button (target mode).

        When the active mode is "dark", we show the SUN (☀) so the
        user reads "click to go light"; in light mode we show the
        MOON (🌙). "system" is treated as the fallback ctk picked.
        """
        from .theme import Theme

        mode = Theme().mode
        if mode == "light":
            return "🌙"
        return "☀"

    def _open_settings_popover(self) -> None:
        """Open a small popover with the residual processing options.

        Hosts the two settings that don't have a natural inline home:
        ``continue_on_error`` (continue batch even if one item fails)
        and ``max_workers`` (parallelism level). Both persist via
        Config; closing the popover saves immediately.
        """
        # Re-use the same popover if already open
        existing = getattr(self, "_settings_popover", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_set()
            return

        pop = ctk.CTkToplevel(self)
        pop.title("Paramètres")
        pop.geometry("360x230")
        pop.resizable(False, False)
        pop.transient(self)
        try:
            pop.grab_set()
        except Exception:  # noqa: BLE001 -- some WMs reject grabs on toplevels
            pass
        self._settings_popover = pop

        container = ctk.CTkFrame(pop, fg_color=self.colors.bg_medium)
        container.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            container,
            text="Paramètres",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 8))

        # continue_on_error
        coe_var = ctk.BooleanVar(value=bool(self.config.get("continue_on_error", True)))

        def _save_coe() -> None:
            self.config.set("continue_on_error", coe_var.get())

        ctk.CTkCheckBox(
            container,
            text="Continuer en cas d'erreur (mode batch)",
            variable=coe_var,
            command=_save_coe,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(8, 12))

        # max_workers
        ctk.CTkLabel(
            container,
            text="Threads de traitement",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w")

        slider_row = ctk.CTkFrame(container, fg_color="transparent")
        slider_row.pack(fill="x", pady=(4, 0))

        workers_var = ctk.IntVar(value=int(self.config.get("max_workers", 4)))
        workers_label = ctk.CTkLabel(
            slider_row,
            text=str(workers_var.get()),
            width=24,
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
        )

        def _save_workers(value: float) -> None:
            n = int(value)
            workers_var.set(n)
            workers_label.configure(text=str(n))
            self.config.set("max_workers", n)

        slider = ctk.CTkSlider(
            slider_row,
            from_=1,
            to=8,
            number_of_steps=7,
            variable=workers_var,
            command=_save_workers,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        )
        slider.pack(side="left", fill="x", expand=True, padx=(0, 8))
        workers_label.pack(side="right")

        # Close button
        ctk.CTkButton(
            container,
            text="Fermer",
            width=80,
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            command=pop.destroy,
        ).pack(anchor="e", pady=(16, 0))

    def _toggle_theme(self) -> None:
        """Flip dark <-> light without going through Settings (T-005).

        Updates Theme.set_mode (palette + ctk.appearance_mode), saves
        the choice in Config so it persists across restarts, refreshes
        the toggle icon, and surfaces a log line confirming the change.
        Custom widget colors captured at construction time only refresh
        on next launch -- a known limitation already documented for
        the Settings panel.
        """
        # ThemeManager.toggle() already (a) flips the palette,
        # (b) persists via Config, (c) notifies every Themeable
        # observer (whose apply_theme refreshes the icon + the
        # surrounding surfaces). No need to do any of this manually
        # any more.
        ThemeManager().toggle()
        self.logger.info(f"Thème basculé : {ThemeManager().mode}", "Main")

    def _refresh_current_page(self):
        """Refresh current page."""
        if self.current_page:
            self.current_page.on_hide()
            self.current_page.on_show()
            self.logger.info("Page actualisee", "Main")

    def _cancel_current_operation(self):
        """Cancel current operation if any."""
        if self.current_page and hasattr(self.current_page, "cancel_processing"):
            self.current_page.cancel_processing()
            self.logger.info("Operation annulee", "Main")

    def _open_files(self):
        """Open file dialog for current page."""
        from tkinter import filedialog

        files = filedialog.askopenfilenames(
            title="Ouvrir des fichiers PDF", filetypes=[("Fichiers PDF", "*.pdf"), ("Tous les fichiers", "*.*")]
        )
        if files and self.current_page:
            if hasattr(self.current_page, "file_panel"):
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
            self.main_container, items=DEFAULT_SIDEBAR_ITEMS, on_select=self._on_page_select, width=220
        )
        self.sidebar.pack(side="left", fill="y")

        # Content area
        self.content_area = ctk.CTkFrame(self.main_container, fg_color=self.colors.bg_medium, corner_radius=0)
        self.content_area.pack(side="left", fill="both", expand=True)

        # Content header
        self.header = ctk.CTkFrame(self.content_area, fg_color="transparent", height=60)
        self.header.pack(fill="x", padx=20, pady=(15, 0))
        self.header.pack_propagate(False)

        # Page title
        self.page_title = ctk.CTkLabel(
            self.header, text="", font=("Segoe UI", 24, "bold"), text_color=self.colors.text_primary
        )
        self.page_title.pack(side="left")

        # Page description
        self.page_desc = ctk.CTkLabel(self.header, text="", font=("Segoe UI", 12), text_color=self.colors.text_muted)
        self.page_desc.pack(side="left", padx=20)

        # Theme toggle button (right of header). Lets the user flip
        # dark/light without going through Settings (T-005 feedback).
        # The icon switches based on the current mode: shown icon is
        # the *target* mode, i.e. when in dark mode we display ☀ to
        # signal "click to go light".
        self.theme_toggle_btn = ctk.CTkButton(
            self.header,
            text=self._theme_toggle_icon(),
            width=44,
            height=36,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            text_color=self.colors.text_primary,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 16),
            command=self._toggle_theme,
        )
        self.theme_toggle_btn.pack(side="right", padx=(0, 4))

        # Settings gear (right of header, left of theme toggle): opens
        # a small popover with the residual Settings options that don't
        # have a more specific home -- ``continue_on_error`` and
        # ``max_workers``. Replaces the deleted Settings page.
        self.settings_gear_btn = ctk.CTkButton(
            self.header,
            text="⚙",
            width=44,
            height=36,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            text_color=self.colors.text_primary,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 16),
            command=self._open_settings_popover,
        )
        self.settings_gear_btn.pack(side="right", padx=(0, 4))

        # Page container
        self.page_container = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.page_container.pack(fill="both", expand=True, padx=20, pady=15)

        # Bottom panel hosts two siblings of equal height: logs (left,
        # expand) and the destination/action panel (right, fixed
        # width). Height is intentionally fixed so the page area above
        # always gets the rest of the screen real-estate.
        self.bottom_panel = ctk.CTkFrame(self.content_area, fg_color="transparent", height=240)
        self.bottom_panel.pack(fill="x", padx=20, pady=(0, 15))
        self.bottom_panel.pack_propagate(False)

        # Destination + actions panel (right side, fixed width 380px)
        self.destination_panel = DestinationPanel(self.bottom_panel, width=380)
        self.destination_panel.pack(side="right", fill="y", padx=(12, 0))

        # Log panel (left side, takes the remaining width). Heights are
        # equalized via pack_propagate(False) on bottom_panel.
        self.log_panel = LogPanel(self.bottom_panel)
        self.log_panel.pack(side="left", fill="both", expand=True)

        # Initialize pages
        self._init_pages()

    def _init_pages(self):
        """Initialize all pages."""
        page_configs = {
            "annotator": {
                "class": AnnotatorPage,
                "title": "Annotateur PDF",
                "desc": "Ajouter des annotations et commentaires aux documents PDF",
            },
            "extractor": {
                "class": ExtractorPage,
                "title": "Extracteur d'annotations",
                "desc": "Extraire toutes les annotations vers Excel avec captures d'écran",
            },
            "highlighter": {
                "class": HighlighterPage,
                "title": "Surlignage PDF",
                "desc": "Surligner automatiquement des mots et expressions",
            },
            "renamer": {
                "class": RenamerPage,
                "title": "Renommeur intelligent",
                "desc": "Renommer les PDFs académiques selon leurs métadonnées",
            },
            "toolkit": {
                "class": ToolkitPage,
                "title": "Boîte à outils PDF",
                "desc": "Compression, fusion, extraction, conversion et plus",
            },
            # Settings page removed in v1.0.x -- every parameter that was
            # in there is now reachable from the spot it actually applies
            # to (theme toggle in header, log level / save / dir in the
            # LogPanel toolbar, processing options in the header gear).
            "help": {"class": HelpPage, "title": "Aide", "desc": "Documentation et support"},
        }

        for page_id, config in page_configs.items():
            try:
                page = config["class"](self.page_container, log_callback=self._on_page_log)
                page.title = config["title"]
                page.description = config["desc"]
                # Wire the shared destination panel so the page can
                # drive run/cancel/progress widgets that live outside
                # its own subtree.
                page.set_destination_panel(self.destination_panel)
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
