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
from .pages.audit_features_page import AuditFeaturesPage
from .pages.base_page import BasePage
from .pages.extractor_page import ExtractorPage
from .pages.help_page import HelpPage
from .pages.highlighter_page import HighlighterPage
from .pages.renamer_page import RenamerPage
from .pages.toolkit_page import ToolkitPage
from .theme import Theme, ThemeManager

# Drag-and-drop support is wired into the root window so every child
# widget can register itself as a drop target. We use the lightweight
# DnD wrapper from ``tkinterdnd2`` which is optional -- the app keeps
# working without it (just no drag-and-drop).
try:
    from tkinterdnd2 import TkinterDnD  # type: ignore

    _DND_AVAILABLE = True
except Exception:  # noqa: BLE001 -- import-only guard
    TkinterDnD = None  # type: ignore[assignment]
    _DND_AVAILABLE = False


class MainWindow(ctk.CTk):
    """Main application window (dark-only since v1.0.x).

    The light theme + the ☀/🌙 toggle were removed because the partial
    light palette generated contrast bugs. The header gear ⚙ was also
    removed; processing settings (continue_on_error, max_workers) now
    live at the bottom of the sidebar so the user finds every config
    in one place.
    """

    def __init__(self) -> None:
        """Initialize main window.

        Ordre d'initialisation (audit D-A8 — ne pas modifier sans
        comprendre l'enchainement) :

          1. ``super().__init__()`` -- crée le root Tk.
          2. ``tkdnd`` est chargé dans l'interpréteur Tcl (drag&drop).
          3. ``Theme``/``Config``/``Logger`` -- helpers sans Tk.
          4. ``_configure_window()`` -- géométrie + protocol.
          5. ``_create_widgets()`` -- crée sidebar, content, pages.
             Chaque page binde son propre ``<Destroy>`` ici.
          6. ``_setup_logging()`` -- attache LogPanel au logger global.
          7. ``_setup_shortcuts()`` -- ``bind_all`` doit s'exécuter
             APRES la création des widgets pour que les bindings
             couvrent la sous-arborescence complète.
          8. ``after(0, select_page("toolkit"))`` -- on diffère le
             premier ``select_page`` pour que le layout soit posé
             avant que la page lise sa géométrie (audit D-A5).
        """
        super().__init__()

        # Wire the TkinterDnD subsystem onto the root window.  CTk
        # doesn't extend ``TkinterDnD.Tk`` natively, but the DnD module
        # provides ``TkinterDnD.DnDWrapper`` which only needs ``tk`` (the
        # underlying Tk interpreter handle) to register drop targets.
        # We call ``_dnd_init`` once and stash the resulting wrapper so
        # children can attach drop bindings via ``register_drop_target``.
        # D-4 (audit Phase 1) : initialiser le logger AVANT le bloc DnD
        # pour qu'on puisse tracer la version tkdnd chargee. Le helper
        # ``get_logger()`` est idempotent (singleton) et thread-safe.
        self.theme = Theme()
        self.colors = self.theme.colors
        self.config = Config()
        self.logger = get_logger()

        if _DND_AVAILABLE and TkinterDnD is not None:
            try:
                # Audit pdftoolspro.log 2026-05-13 : avant cette correction,
                # on appelait ``self.tk.eval("package require tkdnd")``
                # SANS avoir au préalable ajouté ``tkinterdnd2/tkdnd/<platform>``
                # à l'``auto_path`` de l'interpréteur Tcl. Résultat : à
                # chaque démarrage, le LogPanel hurlait
                # ``tkdnd indisponible (TclError: can't find package tkdnd)``.
                #
                # ``TkinterDnD._require(root)`` (helper du package) fait
                # exactement ces deux étapes : (a) détection de la plateforme
                # (Windows-AMD64 → ``win-x64``), (b) ``lappend auto_path``
                # vers le bon sous-dossier natif, (c) ``package require``.
                # On l'utilise donc directement avec ``self`` comme root.
                from tkinterdnd2 import TkinterDnD as _Dnd

                self.TkdndVersion = _Dnd._require(self)
                self.dnd_available = True
                self.logger.info(
                    f"tkdnd charge — version {self.TkdndVersion}",
                    "Main",
                )
            except Exception as exc:
                self.dnd_available = False
                # Log explicite de l'échec (auparavant silencieux), avec
                # la classe d'erreur pour distinguer "package not found"
                # de "platform mismatch", etc.
                self.logger.warning(
                    f"tkdnd indisponible ({type(exc).__name__}: {exc}) "
                    "— drag-and-drop desactive",
                    "Main",
                )
        else:
            self.dnd_available = False
            # Signal explicite quand tkinterdnd2 n'est même pas importable
            # (pip uninstall, build PyInstaller sans bundle, ...).
            self.logger.warning(
                "tkinterdnd2 absent du runtime — drag-and-drop desactive",
                "Main",
            )

        # Configure window
        self._configure_window()

        # Pages container
        self.pages: dict[str, BasePage] = {}
        self.current_page: BasePage | None = None

        # Create UI
        self._create_widgets()

        # Setup logger callback
        self._setup_logging()

        # Setup keyboard shortcuts AFTER widgets exist so bind_all
        # actually has live widgets to register on.
        self._setup_shortcuts()

        # Select default page.
        # Audit D-A5 (Lot E) : différer via ``after(0, ...)`` pour que
        # Tk ait fini de poser le layout AVANT que la page lise sa
        # géométrie (winfo_width / winfo_height). Avant cette correction,
        # une page qui mesurait son parent pendant ``__init__`` voyait
        # 1 px et tombait sur un layout dégradé au premier affichage.
        self.after(0, lambda: self.select_page("toolkit"))

        self.logger.info("Application démarrée", "Main")

    def _configure_window(self) -> None:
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

        # Force dark mode (light theme removed in v1.0.x). Both the
        # custom palette and ctk's underlying appearance_mode go dark.
        ThemeManager()  # ensures appearance_mode = dark
        ctk.set_default_color_theme("blue")

        # Configure window colors
        self.configure(fg_color=self.colors.bg_dark)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_shortcuts(self):
        """Setup global keyboard shortcuts.

        Strategy (v1.0.x revisit)
        =========================
        ``bind_all`` alone was unreliable for Ctrl+digit on French AZERTY
        layouts because the *keysym* of Ctrl+1 on AZERTY is actually
        ``ampersand`` (the unshifted "1" key produces "&"), not "1".  We
        bind the catch-all ``<Control-KeyPress>`` once and dispatch
        manually on ``event.keysym``, accepting both the QWERTY digits
        and the AZERTY symbols above them.

        The per-key bindings (``<Control-Key-1>`` etc.) are kept as a
        belt-and-braces guarantee for QWERTY users.
        """
        # ---- Page navigation (AZERTY-aware) -----------------------------
        # Map every keysym that fires for "Ctrl + digit" on either layout
        # to its target page id.  Symbols are the unshifted versions of
        # the top number row on French AZERTY.
        keysym_to_page: dict[str, str] = {
            # Toolkit (Ctrl+1)
            "1": "toolkit",
            "ampersand": "toolkit",
            "exclam": "toolkit",
            # Extractor (Ctrl+2)
            "2": "extractor",
            "eacute": "extractor",
            "at": "extractor",
            # Highlighter (Ctrl+3)
            "3": "highlighter",
            "quotedbl": "highlighter",
            "numbersign": "highlighter",
            # Annotator (Ctrl+4)
            "4": "annotator",
            "apostrophe": "annotator",
            "dollar": "annotator",
            # Renamer (Ctrl+5)
            "5": "renamer",
            "parenleft": "renamer",
            "percent": "renamer",
            # Help (Ctrl+6) -- replaces the removed Settings page
            "6": "help",
            "minus": "help",
            "section": "help",
        }

        def on_ctrl_keypress(event):  # type: ignore[no-untyped-def]
            """Dispatch Ctrl+digit using keysym, regardless of layout.

            Audit T-017..T-020 + Lot A : on log au niveau INFO (et non
            plus DEBUG) chaque match keysym -- le testeur a conclu "le
            raccourci ne marche pas" parce qu'aucun signal n'apparaissait
            dans le LogPanel. Avec un log INFO, la confirmation est
            immediatement visible.
            """
            target = keysym_to_page.get(event.keysym)
            if target is not None:
                self.logger.info(
                    f"Raccourci Ctrl+{event.keysym} → {target}",
                    "Main",
                )
                self.select_page(target)
                return "break"
            # Pas de match : on garde DEBUG (Ctrl+C/V/X/Z etc. ne doivent
            # pas spammer le log a chaque touche).
            return None

        # Catch-all Ctrl+KeyPress -- one bind covers every layout.
        self.bind_all("<Control-KeyPress>", on_ctrl_keypress, add="+")

        # Also bind each explicit keysym so QWERTY users on systems where
        # the catch-all is intercepted by a child widget still navigate.
        for keysym, page_id in keysym_to_page.items():
            try:
                self.bind_all(f"<Control-Key-{keysym}>", lambda _e, pid=page_id: self.select_page(pid), add="+")
            except Exception:  # noqa: BLE001 -- some keysyms are invalid on some platforms
                pass

        # ---- General shortcuts ------------------------------------------
        self.bind_all("<Control-q>", lambda _e: self._on_close())
        self.bind_all("<Control-Q>", lambda _e: self._on_close())
        self.bind_all("<F1>", lambda _e: self.select_page("help"))
        self.bind_all("<F5>", lambda _e: self._refresh_current_page())
        self.bind_all("<Escape>", lambda _e: self._cancel_current_operation())

        # File shortcuts
        self.bind_all("<Control-o>", lambda _e: self._open_files())
        self.bind_all("<Control-O>", lambda _e: self._open_files())

        # ---- Page cycling (D-6 audit Phase 1) --------------------------
        # Ctrl+Tab / Ctrl+Shift+Tab + Ctrl+PageDown / Ctrl+PageUp pour
        # naviguer entre les pages sans toucher la souris. Convention
        # Windows standard (Chrome, Firefox, Notepad++...). L'ordre
        # suit ``DEFAULT_SIDEBAR_ITEMS`` + l'entree Aide a la fin.
        self.bind_all("<Control-Tab>", lambda _e: self._cycle_page(+1))
        self.bind_all("<Control-Shift-Tab>", lambda _e: self._cycle_page(-1))
        self.bind_all("<Control-Next>", lambda _e: self._cycle_page(+1))    # PageDown
        self.bind_all("<Control-Prior>", lambda _e: self._cycle_page(-1))   # PageUp

    def _refresh_current_page(self) -> None:
        """Refresh current page."""
        if self.current_page:
            self.current_page.on_hide()
            self.current_page.on_show()
            self.logger.info("Page actualisee", "Main")

    def _cycle_page(self, delta: int) -> None:
        """Cycle through pages (D-6 audit Phase 1).

        ``delta = +1`` -> page suivante, ``delta = -1`` -> precedente.
        Wraps around : depuis Aide (derniere page) -> Toolkit (premiere).

        L'ordre suit l'ordre d'insertion dans ``self.pages`` qui matche
        ``DEFAULT_SIDEBAR_ITEMS`` + Aide a la fin. Pas de logique speciale
        pour Help (le shortcut le traverse normalement) -- l'utilisateur
        peut revenir en arriere par Ctrl+Shift+Tab.
        """
        if not self.pages:
            return
        ordered_ids = list(self.pages.keys())
        current_id = next(
            (pid for pid, page in self.pages.items() if page is self.current_page),
            ordered_ids[0],
        )
        try:
            idx = ordered_ids.index(current_id)
        except ValueError:
            idx = 0
        next_idx = (idx + delta) % len(ordered_ids)
        next_id = ordered_ids[next_idx]
        self.select_page(next_id)

    def _cancel_current_operation(self) -> None:
        """Cancel current operation if any.

        Audit T-023 (Lot D) : log explicite « Annulation demandée via
        Échap » au lieu du laconique « Operation annulee » -- le but
        est que l'utilisateur voie dans la console que la touche a
        bien été captée même si l'annulation effective n'arrive qu'au
        prochain ``is_cancelled()`` du worker.
        """
        cp = self.current_page
        if cp is None or not hasattr(cp, "cancel_processing"):
            return
        if not getattr(cp, "is_processing", False):
            # Pas de traitement actif -> Échap est une no-op silencieuse,
            # on ne pollue pas le journal.
            return
        try:
            cp.cancel_processing()
        except Exception as exc:
            self.logger.error(f"Échec annulation : {exc}", "Main")
            return
        self.logger.info("Annulation demandée via Échap", "Main")

    def _open_files(self) -> None:
        """Open file dialog for current page.

        D-5 (audit Phase 1) : si la page courante n'a pas de
        ``file_panel`` (typiquement HelpPage), on previent l'utilisateur
        via le log AVANT d'ouvrir le file-dialog -- inutile de lui faire
        choisir des fichiers pour ensuite les ignorer silencieusement.
        L'ancien comportement etait un no-op total quand la page ne
        gerait pas de fichiers (l'utilisateur cliquait Ctrl+O et ne
        savait pas pourquoi rien ne se passait).
        """
        cp = self.current_page
        page_panel = getattr(cp, "file_panel", None) if cp is not None else None

        # D-5 : feedback explicite quand la page ne supporte pas
        # l'ouverture de fichiers (HelpPage). Pas de file-dialog stub
        # qui laisse penser que l'action a fonctionne.
        if page_panel is None or not hasattr(page_panel, "add_files"):
            page_name = getattr(cp, "title", type(cp).__name__) if cp else "(aucune)"
            self.logger.warning(
                f"Ctrl+O ignore — la page « {page_name} » ne gere pas l'ouverture de fichiers PDF",
                "Main",
            )
            return

        from tkinter import filedialog

        files = filedialog.askopenfilenames(
            title="Ouvrir des fichiers PDF",
            filetypes=[("Fichiers PDF", "*.pdf"), ("Tous les fichiers", "*.*")],
        )
        if files:
            page_panel.add_files(list(files))
            self.logger.info(f"{len(files)} fichier(s) ouvert(s)", "Main")

    def _create_widgets(self) -> None:
        """Create main window widgets."""
        # Main container
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True)

        # Sidebar
        self.sidebar = Sidebar(
            self.main_container,
            items=DEFAULT_SIDEBAR_ITEMS,
            on_select=self._on_page_select,
            width=240,
        )
        self.sidebar.pack(side="left", fill="y")

        # Content area
        self.content_area = ctk.CTkFrame(self.main_container, fg_color=self.colors.bg_medium, corner_radius=0)
        self.content_area.pack(side="left", fill="both", expand=True)

        # Content header (page title + description). The settings gear
        # and the theme toggle were removed in v1.0.x.
        self.header = ctk.CTkFrame(self.content_area, fg_color="transparent", height=60)
        self.header.pack(fill="x", padx=20, pady=(15, 0))
        self.header.pack_propagate(False)

        self.page_title = ctk.CTkLabel(
            self.header, text="", font=("Segoe UI", 24, "bold"), text_color=self.colors.text_primary
        )
        self.page_title.pack(side="left")

        self.page_desc = ctk.CTkLabel(self.header, text="", font=("Segoe UI", 12), text_color=self.colors.text_muted)
        self.page_desc.pack(side="left", padx=20)

        # Page container
        self.page_container = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.page_container.pack(fill="both", expand=True, padx=20, pady=15)

        # Bottom panel hosts two siblings of equal height: logs (left,
        # expand) and the destination/action panel (right, fixed
        # width). Height is intentionally fixed so the page area above
        # always gets the rest of the screen real-estate.
        # We keep a separate handle so the Help page can hide the whole
        # row (logs + destination) cleanly.
        self.bottom_panel = ctk.CTkFrame(self.content_area, fg_color="transparent", height=260)
        self.bottom_panel.pack(fill="x", padx=20, pady=(0, 15))
        self.bottom_panel.pack_propagate(False)

        # Destination + actions panel (right side, fixed width). 420px
        # gives enough room to read the full destination path in the
        # entry without the "..." truncation users complained about.
        self.destination_panel = DestinationPanel(self.bottom_panel, width=420)
        self.destination_panel.pack(side="right", fill="y", padx=(12, 0))

        # Log panel (left side, takes the remaining width). Heights are
        # equalized via pack_propagate(False) on bottom_panel.
        self.log_panel = LogPanel(self.bottom_panel)
        self.log_panel.pack(side="left", fill="both", expand=True)

        # Initialize pages
        self._init_pages()

    def _init_pages(self) -> None:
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
            "audit": {
                "class": AuditFeaturesPage,
                "title": "Audit features",
                "desc": "33 nouvelles features de l'audit (T1-A8)",
            },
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

    def _setup_logging(self) -> None:
        """Setup logging callbacks."""
        self.logger.add_callback(self._on_log_entry)

    def _on_log_entry(self, entry) -> None:
        """Handle log entry from global logger."""
        self.after(0, lambda: self.log_panel.add_log(entry))

    def _on_page_log(self, level: LogLevel, message: str, module: str = "") -> None:
        """Handle log from page."""
        self.logger._log(level, message, module)

    def _on_page_select(self, page_id: str) -> None:
        """Handle page selection from sidebar."""
        self.select_page(page_id)

    def select_page(self, page_id: str) -> None:
        """Select and show a page.

        Help is a passive page (no run/cancel/progress, no logs to
        observe) so we hide the entire ``bottom_panel`` while it's
        active.  Every other page restores it.  This matches the
        UX request: "ne pas faire apparaître dans le panneau Aide
        les logs et les boutons exécuter / annuler ni la progress
        bar".

        Audit T-016/T-017..T-020 : si la page demandee est deja active,
        on flash l'entree de la sidebar pour donner un signal visuel
        que le raccourci a bien ete pris en compte (sinon l'utilisateur
        croit que le raccourci ne fonctionne pas alors qu'il navigue
        sur la page deja affichee).
        """
        if page_id not in self.pages:
            # Audit D-9 : warning enrichi qui liste les pages valides
            # pour faciliter le diagnostic (raccourci obsolete, mapping
            # incorrect). Le log apparait dans le LogPanel visible --
            # l'utilisateur sait pourquoi rien ne s'est passe.
            available = ", ".join(sorted(self.pages.keys()))
            self.logger.warning(
                f"Page inconnue: {page_id!r}. Pages valides: {available}",
                "Main",
            )
            return

        # Si on demande la page deja active, on flash la sidebar pour
        # donner un signal visuel (audit T-016 : Ctrl+1 -> page deja
        # active = aucun retour utilisateur sans ce flash).
        if self.current_page is self.pages.get(page_id):
            self._flash_sidebar_item(page_id)
            self.logger.debug(f"Raccourci -> page deja active: {page_id}", "Main")
            return

        # Hide current page
        if self.current_page:
            self.current_page.pack_forget()
            self.current_page.on_hide()

        # Show new page
        page = self.pages[page_id]
        page.pack(fill="both", expand=True)
        page.on_show()

        # Toggle the shared bottom panel based on page type.
        if isinstance(page, HelpPage):
            self.bottom_panel.pack_forget()
        else:
            # Re-pack at the bottom (after page_container, so it stays
            # below the page content visually).
            if not self.bottom_panel.winfo_ismapped():
                self.bottom_panel.pack(fill="x", padx=20, pady=(0, 15))

        # Update header
        self.page_title.configure(text=page.title)
        self.page_desc.configure(text=page.description)

        # Update sidebar selection
        self.sidebar.select(page_id)

        self.current_page = page
        self.logger.debug(f"Page affichée: {page_id}", "Main")

    def _on_close(self) -> None:
        """Handle window close.

        Audit D-A7 (Lot D)
        ==================
        Avant cette correction, fermer la fenêtre (croix ou Ctrl+Q)
        détruisait immédiatement Tk -- les WorkerThread étant des
        threads daemon, ils étaient tués au milieu d'un fichier et
        pouvaient laisser un PDF de sortie corrompu (write partiel).

        On vérifie maintenant si la page courante a un traitement en
        cours. Si oui, on affiche un ``askyesnocancel`` :

            * **Oui**  -> annule le traitement, attend 500 ms pour
                          laisser le worker observer le flag, puis ferme.
            * **Non**  -> ferme tout de suite (comportement legacy --
                          assume le risque).
            * **Cancel** -> ne ferme pas (l'utilisateur a changé d'avis).
        """
        # Détection traitement en cours
        is_processing = False
        try:
            cp = self.current_page
            is_processing = bool(cp is not None and getattr(cp, "is_processing", False))
        except Exception:
            is_processing = False

        if is_processing:
            from tkinter import messagebox

            answer = messagebox.askyesnocancel(
                "Traitement en cours",
                "Un traitement est en cours. Voulez-vous l'annuler avant de quitter ?\n\n"
                "• Oui : annuler proprement puis quitter\n"
                "• Non : quitter immédiatement (résultats partiels possibles)\n"
                "• Annuler : ne pas quitter",
            )
            if answer is None:
                # Annuler -> on ne ferme pas, on rend la main à l'utilisateur.
                return
            if answer is True:
                try:
                    self.current_page.cancel_processing()  # type: ignore[union-attr]
                except Exception as exc:
                    self.logger.error(f"Erreur lors de l'annulation : {exc}", "Main")
                # Laisse 500 ms au worker pour observer le flag et
                # ranger les fichiers temporaires avant ``destroy``.
                self.after(500, self._finalize_close)
                return
            # answer is False -> on ferme tout de suite (legacy)

        self._finalize_close()

    def _finalize_close(self) -> None:
        """Persist la geometry + log + destroy. Helper extrait pour
        être appelé soit immédiatement (cas normal), soit en différé
        après annulation (cas D-A7)."""
        try:
            self.config.set("window_width", self.winfo_width())
            self.config.set("window_height", self.winfo_height())
            self.config.save()
        except Exception as exc:
            self.logger.error(f"Erreur sauvegarde config : {exc}", "Main")

        self.logger.info("Fermeture de l'application", "Main")
        self.destroy()

    def _flash_sidebar_item(self, page_id: str) -> None:
        """Audit T-016 + Lot A : flash de l'entree de sidebar correspondante.

        Donne un signal visuel quand l'utilisateur active un raccourci
        clavier (Ctrl+1..6) sur la page deja active. Sans ce flash, le
        testeur conclut "le raccourci ne fonctionne pas" alors qu'il
        navigue simplement sur la page deja affichee.

        Lot A : duree etendue 180 -> 350 ms (la perception humaine
        d'un evenement visuel commence vers 200 ms) et **double-flash**
        (on -> off -> on -> restore) pour rendre le signal plus
        difficile a manquer.
        """
        try:
            btn = self.sidebar.buttons.get(page_id)
            if btn is None:
                return
            tm_get = self.theme.colors  # legacy bridge
            original_fg = btn.cget("fg_color")
            # Couleur de flash : accent_hover si possible, sinon primary_hover.
            try:
                from .theme import ThemeManager

                flash_color = ThemeManager().get("accent_hover")
            except Exception:
                flash_color = tm_get.primary_hover
            # Double flash : on (0) -> off (150 ms) -> on (200 ms) -> restore (350 ms).
            btn.configure(fg_color=flash_color)
            self.after(150, lambda: btn.configure(fg_color=original_fg))
            self.after(200, lambda: btn.configure(fg_color=flash_color))
            self.after(350, lambda: btn.configure(fg_color=original_fg))
        except Exception as exc:
            # Ne jamais bloquer la navigation pour un effet visuel
            self.logger.debug(f"flash sidebar skip: {exc}", "Main")

    def show_message(self, title: str, message: str, msg_type: str = "info") -> None:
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
