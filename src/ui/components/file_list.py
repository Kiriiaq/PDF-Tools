"""
File list panel component for PDF Tools Pro.
Manages file selection and display.
"""

import logging
import os
from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk

from ...utils.file_utils import FileUtils
from ..theme import Theme, Themeable, _walk_and_recolor

logger = logging.getLogger(__name__)


class FileListPanel(Themeable, ctk.CTkFrame):
    """Panel for displaying and managing file list."""

    def __init__(
        self, master, on_files_changed: Callable[[list[str]], None] | None = None, accept_folders: bool = True, **kwargs
    ):
        """Initialize file list panel."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(master, fg_color=self.colors.bg_medium, corner_radius=12, **kwargs)

        self.files: list[str] = []
        self.on_files_changed = on_files_changed
        self.accept_folders = accept_folders

        self._create_widgets()

    def apply_theme(self) -> None:
        """Re-color via the recursive walker (BasePage-style).

        Audit D-7 : on log en debug toute exception du walker au lieu
        de l'ignorer silencieusement. Le walker est no-op en v1.0.x
        (dark only) mais l'eventuelle exception reste tracable.
        """
        self.colors = self.theme.colors  # legacy bridge sync
        try:
            _walk_and_recolor(self)
        except Exception as exc:
            logger.debug("apply_theme walker skipped: %s", exc)

    def _create_widgets(self) -> None:
        """Create file list widgets."""
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        # Title
        title = ctk.CTkLabel(
            header, text="📁 Fichiers", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # File count
        self.count_label = ctk.CTkLabel(
            header, text="0 fichiers", font=("Segoe UI", 11), text_color=self.colors.text_muted
        )
        self.count_label.pack(side="right")

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=12, pady=(0, 8))

        # Add files button
        add_files_btn = ctk.CTkButton(
            btn_frame,
            text="➕ Fichiers",
            width=100,
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 12),
            command=self._add_files,
        )
        add_files_btn.pack(side="left", padx=(0, 8))

        # Add folder button
        if self.accept_folders:
            add_folder_btn = ctk.CTkButton(
                btn_frame,
                text="📂 Dossier",
                width=100,
                height=32,
                fg_color=self.colors.surface,
                hover_color=self.colors.surface_hover,
                border_width=1,
                border_color=self.colors.border,
                font=("Segoe UI", 12),
                command=self._add_folder,
            )
            add_folder_btn.pack(side="left", padx=(0, 8))

        # Clear button
        clear_btn = ctk.CTkButton(
            btn_frame,
            text="🗑️ Vider",
            width=80,
            height=32,
            fg_color=self.colors.surface,
            hover_color=self.colors.error,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            command=self.clear,
        )
        clear_btn.pack(side="right")

        # Remove selected button
        remove_btn = ctk.CTkButton(
            btn_frame,
            text="➖ Retirer",
            width=90,
            height=32,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            command=self._remove_selected,
        )
        remove_btn.pack(side="right", padx=8)

        # Select all button
        self._all_selected = False
        self.select_all_btn = ctk.CTkButton(
            btn_frame,
            text="☑ Tout",
            width=80,
            height=32,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            command=self._toggle_select_all,
        )
        self.select_all_btn.pack(side="right", padx=8)

        # File list — audit Lot A (T-030..T-033)
        # ----------------------------------------------------------------
        # Auparavant le conteneur scrollable utilisait ``fg_color=bg_dark``
        # ce qui donnait un fond TRES proche du fond principal et faisait
        # croire visuellement que la zone "fichiers selectionnes" n'etait
        # pas tracee. On force un fond ``bg_dark`` ET une bordure 1 px en
        # ``border`` pour que la frontiere du conteneur soit nette. La
        # hauteur minimale (``height=180``) garantit que la zone reste
        # visible meme quand le parent est ecrase dans le layout (cas du
        # toolkit avec beaucoup d'options en colonne droite).
        self.file_listbox_frame = ctk.CTkFrame(
            self,
            fg_color=self.colors.bg_dark,
            corner_radius=8,
            border_width=1,
            border_color=self.colors.border,
            height=180,
        )
        self.file_listbox_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        # On bloque la propagation de la taille interne pour garantir la
        # hauteur ci-dessus meme si les items grossissent au-dela.
        self.file_listbox_frame.pack_propagate(False)

        # Using a scrollable frame for the file list
        self.file_list = ctk.CTkScrollableFrame(self.file_listbox_frame, fg_color="transparent")
        self.file_list.pack(fill="both", expand=True, padx=4, pady=4)

        self.file_items: dict = {}
        self.selected_files: set = set()

        # Empty state label
        self.empty_label = ctk.CTkLabel(
            self.file_list,
            text="Glissez-déposez des fichiers ici\nou utilisez les boutons ci-dessus",
            font=("Segoe UI", 12),
            text_color=self.colors.text_muted,
            justify="center",
        )
        self.empty_label.pack(expand=True, pady=40)

        # Enable drag and drop
        self._setup_drag_drop()

    def _setup_drag_drop(self):
        """Setup drag and drop functionality (real, via tkinterdnd2).

        Strategy
        ========
        ``tkinterdnd2`` exposes ``drop_target_register`` /
        ``dnd_bind`` on any widget once the ``tkdnd`` Tcl package has
        been loaded into the interpreter (done by :class:`MainWindow`
        on startup).  We attach a drop handler to:

            * the outer panel (``self``)
            * the inner scrollable frame (``self.file_list``)
            * the empty-state label (``self.empty_label``)

        so the user can drop on any visible area, not just the precise
        listbox.  Filenames returned by tkdnd come as a space-separated
        Tcl-list string with brace-quoted paths when they contain
        spaces; we parse it via the Tcl interpreter itself for
        correctness.
        """
        # tkinterdnd2 is optional; fail silently if it isn't installed.
        try:
            from tkinterdnd2 import DND_FILES  # type: ignore
        except Exception:
            return

        def _parse_files(payload: str) -> list[str]:
            """Convert tkdnd's space-separated Tcl-list into a Python list."""
            # ``splitlist`` is the canonical way to parse a Tcl list and
            # correctly handles paths with spaces, accents, etc.
            try:
                items = self.tk.splitlist(payload)
                return [str(item) for item in items]
            except Exception:
                # Fallback: very naive split (last-resort -- shouldn't
                # hit this branch with a healthy tkdnd).
                return [p for p in payload.split(" ") if p]

        def _on_drop(event):
            files = _parse_files(event.data or "")
            # Filter for PDFs (file_list panel is the PDF picker) when
            # the panel is configured strictly for PDFs.  We keep ALL
            # files when the panel was created with accept_folders=True
            # since the user may drop a directory.
            pdfs: list[str] = []
            for raw in files:
                p = Path(raw)
                if p.is_dir():
                    pdfs.extend(FileUtils.get_pdf_files(str(p)))
                elif p.suffix.lower() == ".pdf":
                    pdfs.append(str(p))
            if pdfs:
                self.add_files(pdfs)

        # Register every relevant widget as a drop target.  Wrapping
        # each call in its own try/except so a single widget failure
        # never blocks the others.
        # Audit D-A3 (Lot E) : on log un WARNING explicite si l'enregistrement
        # echoue -- avant cette correction, ``continue`` silencieux
        # cachait completement le fait que tkdnd n'etait pas charge
        # cote interpreteur Tcl (ex. PyInstaller sans
        # --collect-all tkinterdnd2). On limite a 1 log par instance
        # de panel pour eviter de spammer trois fois la meme info.
        any_registered = False
        last_error: Exception | None = None
        for target in (self, self.file_list, self.empty_label):
            try:
                target.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
                target.dnd_bind("<<Drop>>", _on_drop)  # type: ignore[attr-defined]
                any_registered = True
            except Exception as exc:
                last_error = exc
                continue
        if not any_registered and last_error is not None:
            logger.warning(
                "Drag-and-drop indisponible (tkdnd non chargé) : %s",
                last_error,
            )

    def _add_files(self) -> None:
        """Add files via dialog."""
        from tkinter import filedialog

        files = filedialog.askopenfilenames(
            title="Sélectionner des fichiers PDF", filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )

        if files:
            self.add_files(list(files))

    def _add_folder(self) -> None:
        """Add folder via dialog."""
        from tkinter import filedialog

        folder = filedialog.askdirectory(title="Sélectionner un dossier")

        if folder:
            pdf_files = FileUtils.get_pdf_files(folder)
            if pdf_files:
                self.add_files(pdf_files)

    def _remove_selected(self) -> None:
        """Remove selected files."""
        if self.selected_files:
            self.remove_files(list(self.selected_files))

    def add_files(self, files: list[str]) -> None:
        """Add files to the list.

        Audit log 2026-05-13 : les chemins arrivent souvent mixtes
        (``D:/#Bureau/PDF Tools/test/inputs\\input_xxx.pdf`` — séparateurs
        ``/`` ET ``\\`` dans le même string) parce que le filedialog
        Windows renvoie du ``/`` mais le user-string en code utilise
        ``\\``. On normalise à ``os.path.normpath`` ici pour éviter le
        log "Failed to open file 'D:/.../inputs\\input_mauvais_format.pdf'"
        et avoir des chemins prévisibles dans tout le pipeline.
        """
        # Hide empty label if showing
        self.empty_label.pack_forget()

        for raw in files:
            file_path = os.path.normpath(raw)
            if file_path not in self.files and os.path.exists(file_path):
                self.files.append(file_path)
                self._add_file_item(file_path)

        self._update_count()
        # Audit D-6 : resync du label "Tout/Aucun"
        self._sync_select_all_label()

        if self.on_files_changed:
            self.on_files_changed(self.files)

    def _add_file_item(self, file_path: str) -> None:
        """Add file item widget.

        Audit Lot A (T-030..T-033)
        ==========================
        - ``height=44`` (vs 40) : laisse plus d'espace vertical pour le
          rendu de l'icone PDF + nom + taille sur les builds Windows ou
          la police Segoe UI deborde legerement.
        - ``border_width=1`` + ``border_color=border`` : silhouette
          visible meme si ``fg_color`` se confond avec le parent en cas
          de regression de theme.
        - ``fg_color=bg_elevated`` (vs ``surface``) : delta de luminance
          plus marque vs le fond ``bg_dark`` du conteneur scrollable.
        - Le nom de fichier est affiche avec un tooltip donnant le
          chemin complet (utile quand plusieurs PDFs ont le meme
          basename mais viennent de dossiers differents).
        """
        item = ctk.CTkFrame(
            self.file_list,
            fg_color=self.colors.bg_light,
            corner_radius=6,
            height=44,
            border_width=1,
            border_color=self.colors.border,
        )
        item.pack(fill="x", pady=3)
        item.pack_propagate(False)

        # Checkbox for selection
        var = ctk.BooleanVar(master=item, value=False)
        checkbox = ctk.CTkCheckBox(
            item,
            text="",
            variable=var,
            width=20,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            command=lambda p=file_path: self._on_item_select(p),
        )
        checkbox.pack(side="left", padx=8)

        # File icon -- police "Segoe UI Emoji" forcee pour eviter un
        # fallback qui decale le label suivant sur certains build
        # Windows (cf. hypothese 3 du diagnostic T-030..T-033).
        icon = ctk.CTkLabel(item, text="📄", font=("Segoe UI Emoji", 14), width=24)
        icon.pack(side="left")

        # File name (basename) -- tooltip donne le path complet.
        name = Path(file_path).name
        name_label = ctk.CTkLabel(
            item, text=name, font=("Segoe UI", 11), text_color=self.colors.text_primary, anchor="w"
        )
        name_label.pack(side="left", fill="x", expand=True, padx=8)
        # Tooltip avec path complet -- import retarde pour eviter le
        # couplage circulaire entre tooltip et theme.
        try:
            from .tooltip import ToolTip

            ToolTip(name_label, file_path)
        except Exception:
            # Tooltip n'est pas un MUST-HAVE; un echec silencieux ici
            # ne doit pas casser l'ajout du fichier.
            pass

        # File size
        size = FileUtils.format_size(os.path.getsize(file_path))
        size_label = ctk.CTkLabel(item, text=size, font=("Segoe UI", 10), text_color=self.colors.text_muted, width=70)
        size_label.pack(side="right", padx=8)

        self.file_items[file_path] = {"frame": item, "checkbox": checkbox, "var": var}

    def _on_item_select(self, file_path: str) -> None:
        """Handle item selection.

        Audit D-6 : on synchronise le libelle du bouton "Tout/Aucun"
        en se basant sur le nombre reel de fichiers selectionnes vs
        nombre total. Avant cette correction, le bouton pouvait
        afficher "Aucun" alors qu'aucune case n'etait cochee (etat
        ``_all_selected`` perime).
        """
        if file_path in self.file_items:
            var = self.file_items[file_path]["var"]
            if var.get():
                self.selected_files.add(file_path)
            else:
                self.selected_files.discard(file_path)
        # Sync du toggle global avec l'etat reel.
        self._sync_select_all_label()

    def _sync_select_all_label(self) -> None:
        """Met a jour le libelle/etat de la bascule "Tout/Aucun".

        Helper extrait pour etre appele depuis _on_item_select, add_files
        et remove_files (cf. audit D-6).
        """
        total = len(self.file_items)
        selected = len(self.selected_files)
        new_all_selected = total > 0 and selected == total
        if new_all_selected == self._all_selected:
            return
        self._all_selected = new_all_selected
        try:
            if new_all_selected:
                self.select_all_btn.configure(text="☐ Aucun")
            else:
                self.select_all_btn.configure(text="☑ Tout")
        except Exception:
            pass

    def remove_files(self, files: list[str]) -> None:
        """Remove files from the list."""
        for file_path in files:
            if file_path in self.files:
                self.files.remove(file_path)

            if file_path in self.file_items:
                self.file_items[file_path]["frame"].destroy()
                del self.file_items[file_path]

            self.selected_files.discard(file_path)

        self._update_count()
        # Audit D-6 : resync du label "Tout/Aucun"
        self._sync_select_all_label()

        # Show empty label if no files
        if not self.files:
            self.empty_label.pack(expand=True, pady=40)

        if self.on_files_changed:
            self.on_files_changed(self.files)

    def clear(self) -> None:
        """Clear all files.

        Audit RES-1 : on resync le toggle "Tout/Aucun" apres vidage de
        ``selected_files`` et ``file_items`` pour qu'il revienne a "Tout"
        (etat "rien-coche") plutot que de conserver l'ancien etat
        "Aucun" issu d'un select-all anterieur.
        """
        for item in self.file_items.values():
            item["frame"].destroy()

        self.files.clear()
        self.file_items.clear()
        self.selected_files.clear()

        self._update_count()
        # Resync du toggle apres reset de selected_files / file_items.
        self._sync_select_all_label()
        self.empty_label.pack(expand=True, pady=40)

        if self.on_files_changed:
            self.on_files_changed(self.files)

    def _update_count(self) -> None:
        """Update file count label.

        Audit D-A6 : regle française = singulier à 0 et 1, pluriel à
        partir de 2. ``'s' if count > 1`` (et non ``!= 1``) couvre ce
        cas. Visible aussi sur les libelles "0 fichier(s) sélectionné(s)"
        de chaque page.
        """
        count = len(self.files)
        text = f"{count} fichier{'s' if count > 1 else ''}"
        self.count_label.configure(text=text)

    def get_files(self) -> list[str]:
        """Get list of files."""
        return self.files.copy()

    def _toggle_select_all(self) -> None:
        """Toggle between select all and deselect all."""
        if self._all_selected:
            self.deselect_all()
        else:
            self.select_all()

    def select_all(self) -> None:
        """Select all files."""
        for file_path, item in self.file_items.items():
            item["var"].set(True)
            self.selected_files.add(file_path)
        self._all_selected = True
        self.select_all_btn.configure(text="☐ Aucun")

    def deselect_all(self) -> None:
        """Deselect all files."""
        for item in self.file_items.values():
            item["var"].set(False)
        self.selected_files.clear()
        self._all_selected = False
        self.select_all_btn.configure(text="☑ Tout")
