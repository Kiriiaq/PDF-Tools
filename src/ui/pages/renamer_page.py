"""
Renamer page for PDF Tools Pro.
Intelligent PDF renaming based on metadata.
"""

import os
from pathlib import Path

import customtkinter as ctk

from ...modules.renamer import PDFRenamer
from ...utils.threading_utils import TaskResult, TaskStatus
from ..components.options_panel import OptionDefinition
from ..components.tooltip import ToolTip
from ..components.workflow import WorkflowStep
from .base_page import BasePage


class RenamerPage(BasePage):
    """Page for intelligent PDF renaming."""

    def __init__(self, master, **kwargs) -> None:
        """Initialize renamer page."""
        self.renamer = PDFRenamer()
        self.files: list[str] = []

        super().__init__(master, **kwargs)
        self.module_name = "Renamer"
        self.title = "Renommeur intelligent"

    def on_show(self) -> None:
        """Bind the shared destination panel each time the page is shown."""
        super().on_show()
        self.publish_actions(
            run_label="Exécuter",
            on_run=self._run_renaming,
            run_enabled=bool(getattr(self, "files", [])),
        )
        self.description = "Renommer selon les métadonnées"
        # Lot B : restaure hint coherent avec l'etat.
        self._refresh_run_ready()

    def _create_widgets(self) -> None:
        """Create renamer page widgets."""
        # Left panel: Files + Preview
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Preview panel
        self._create_preview_panel()

        # Right panel: Template + Options only (run/cancel/progress on
        # the shared DestinationPanel since v1.0.x).
        self._create_template_panel()
        self._create_options()

    def _create_preview_panel(self) -> None:
        """Create preview panel."""
        preview_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        preview_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(preview_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header, text="Aperçu du renommage", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        ).pack(side="left")

        refresh_btn = ctk.CTkButton(
            header,
            text="Actualiser",
            width=80,
            height=28,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            font=("Segoe UI", 11),
            command=self._refresh_preview,
        )
        refresh_btn.pack(side="right")

        # Preview list
        self.preview_list = ctk.CTkScrollableFrame(preview_frame, fg_color="transparent", height=120)
        self.preview_list.pack(fill="x", padx=12, pady=(0, 12))

        self.preview_label = ctk.CTkLabel(
            self.preview_list,
            text="Sélectionnez des fichiers pour voir l'aperçu",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
        )
        self.preview_label.pack(pady=20)

    def _create_template_panel(self) -> None:
        """Create template configuration panel."""
        template_frame = ctk.CTkFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        template_frame.pack(fill="x", pady=(0, 15))

        # Header
        header = ctk.CTkFrame(template_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header, text="Modèle de nommage", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        ).pack(side="left")

        # Template entry
        content = ctk.CTkFrame(template_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        self.template = ctk.StringVar(value="{YYYY} - {A3etal} - {T}")
        # Audit RES-6 : sync etat bouton Executer a chaque edition.
        # ``hasattr`` car la trace est demandee avant que la methode
        # _refresh_run_ready ne soit accessible si on est dans une
        # construction prematuree -- mais en pratique elle l'est.
        self.template.trace_add(
            "write",
            lambda *_: self._refresh_run_ready() if hasattr(self, "files") else None,
        )
        template_entry = ctk.CTkEntry(
            content,
            textvariable=self.template,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Consolas", 12),
            height=40,
            placeholder_text="ex: {YYYY} - {A1} - {T}",
        )
        template_entry.pack(fill="x", pady=(0, 4))

        ctk.CTkLabel(
            content,
            text="Exemple résultat : 2024 - Dupont et al. - Titre de l'article",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(0, 4))

        # Tags help — Lot 3.4 (audit vocal #2) : ligne avec libellé +
        # bouton "?" qui ouvre la datasheet complète des tags.
        tags_help_row = ctk.CTkFrame(content, fg_color="transparent")
        tags_help_row.pack(fill="x")

        ctk.CTkLabel(
            tags_help_row,
            text="Tags disponibles :",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
        ).pack(side="left")

        ctk.CTkButton(
            tags_help_row,
            text="❓ Aide",
            width=70,
            height=22,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 10),
            command=self._open_tags_datasheet,
        ).pack(side="right")

        # Tags grid
        tags_frame = ctk.CTkFrame(content, fg_color="transparent")
        tags_frame.pack(fill="x", pady=4)

        tags = [
            ("{YYYY}", "Année"),
            ("{MM}", "Mois"),
            ("{T}", "Titre"),
            ("{A1}", "1er auteur"),
            ("{A3etal}", "3 auteurs + et al."),
            ("{Aall}", "Tous les auteurs"),
            ("{J}", "Journal complet"),
            ("{Jabbr}", "Journal abrégé"),
            ("{DOI}", "DOI"),
        ]

        for i, (tag, desc) in enumerate(tags):
            row = i // 3
            col = i % 3

            btn = ctk.CTkButton(
                tags_frame,
                text=tag,
                width=80,
                height=28,
                fg_color=self.colors.surface,
                hover_color=self.colors.surface_hover,
                font=("Consolas", 10),
                command=lambda t=tag: self._insert_tag(t),
            )
            btn.grid(row=row, column=col, padx=2, pady=2, sticky="w")
            ToolTip(btn, desc)

    def _insert_tag(self, tag: str) -> None:
        """Insert tag into template."""
        current = self.template.get()
        self.template.set(current + tag)

    def _open_tags_datasheet(self) -> None:
        """Lot 3.4 (audit vocal #2) — ouvre une fenêtre d'aide listant
        chaque tag avec sa description ET un exemple de rendu.

        Utilise un ``CTkToplevel`` modal léger ; ne bloque pas la
        fenêtre principale (l'utilisateur peut comparer en parallèle).
        """
        # Re-use the window if already open.
        existing = getattr(self, "_tags_help_window", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.lift()
                    existing.focus_set()
                    return
            except Exception:
                self._tags_help_window = None

        win = ctk.CTkToplevel(self)
        win.title("Tags de renommage — Aide")
        win.geometry("560x520")
        win.resizable(True, True)
        win.transient(self.winfo_toplevel())
        self._tags_help_window = win

        # Force ce Toplevel à hériter de l'icône et du thème dark.
        try:
            win.configure(fg_color=self.colors.bg_dark)
        except Exception:
            pass

        # Header
        header = ctk.CTkLabel(
            win,
            text="📑  Tags disponibles pour le modèle de nommage",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary,
        )
        header.pack(fill="x", padx=16, pady=(16, 4))

        ctk.CTkLabel(
            win,
            text="Clique sur un tag pour l'insérer dans le modèle de nommage. "
            "Les tags sont remplacés à la volée par les métadonnées extraites du PDF.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_secondary,
            wraplength=520,
            justify="left",
        ).pack(fill="x", padx=16, pady=(0, 12))

        # Datasheet — chaque tag avec description longue + exemple
        # de rendu sur un PDF type. Les exemples sont normés sur un
        # article académique 2024 publié dans Nature par Doe et al.
        datasheet = [
            ("{YYYY}", "Année de publication sur 4 chiffres", "2024"),
            ("{YY}", "Année sur 2 chiffres", "24"),
            ("{MM}", "Mois sur 2 chiffres (zero-padded)", "03"),
            ("{Mon}", "Mois abrégé en anglais", "Mar"),
            ("{T}", "Titre complet de l'article", "Highlights of quantum entanglement"),
            ("{Tabbr}", "Titre tronqué à 60 caractères", "Highlights of quantum entanglement"),
            ("{A1}", "Premier auteur uniquement (nom de famille)", "Doe"),
            ("{A3etal}", "Jusqu'à 3 auteurs + « et al. » au-delà", "Doe, Smith, Patel et al."),
            ("{Aall}", "TOUS les auteurs séparés par virgules", "Doe, Smith, Patel, Müller, Tanaka"),
            ("{J}", "Journal complet", "Nature Physics"),
            ("{Jabbr}", "Journal abrégé (ISO 4)", "Nat. Phys."),
            ("{DOI}", "DOI complet (slash transformé en tiret)", "10.1038-s41567-024-02567-y"),
            ("{Vol}", "Volume", "20"),
            ("{Issue}", "Numéro", "3"),
            ("{Pages}", "Pages (début–fin)", "234-241"),
        ]

        scroll = ctk.CTkScrollableFrame(win, fg_color=self.colors.bg_medium, corner_radius=8)
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        for tag, desc, example in datasheet:
            row = ctk.CTkFrame(scroll, fg_color=self.colors.surface, corner_radius=6)
            row.pack(fill="x", padx=8, pady=4)

            # Tag cliquable à gauche
            ctk.CTkButton(
                row,
                text=tag,
                width=90,
                height=28,
                fg_color=self.colors.primary,
                hover_color=self.colors.primary_hover,
                text_color=self.colors.text_on_accent,
                font=("Consolas", 11, "bold"),
                command=lambda t=tag: self._insert_tag(t),
            ).pack(side="left", padx=8, pady=6)

            # Texte (description + exemple)
            text_frame = ctk.CTkFrame(row, fg_color="transparent")
            text_frame.pack(side="left", fill="x", expand=True, padx=(4, 8), pady=4)

            ctk.CTkLabel(
                text_frame,
                text=desc,
                font=("Segoe UI", 11),
                text_color=self.colors.text_primary,
                anchor="w",
                wraplength=380,
                justify="left",
            ).pack(fill="x", anchor="w")
            ctk.CTkLabel(
                text_frame,
                text=f"→ ex. : {example}",
                font=("Consolas", 10),
                text_color=self.colors.text_muted,
                anchor="w",
                wraplength=380,
                justify="left",
            ).pack(fill="x", anchor="w")

        # Bouton Fermer
        ctk.CTkButton(
            win,
            text="Fermer",
            width=100,
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            command=win.destroy,
        ).pack(pady=(0, 12))

    def _create_options(self) -> None:
        """Create options panel."""
        options_frame = ctk.CTkScrollableFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        options_frame.pack(fill="both", expand=True)

        # Header
        header = ctk.CTkFrame(options_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(header, text="Options", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary).pack(
            side="left"
        )

        # Options content
        content = ctk.CTkFrame(options_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        # Handle duplicates
        self.handle_duplicates = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            content,
            text="Gérer les doublons (ajouter numéro)",
            variable=self.handle_duplicates,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Lowercase
        self.lowercase = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Convertir en minuscules",
            variable=self.lowercase,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Replace spaces
        self.replace_spaces = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Remplacer espaces par underscore",
            variable=self.replace_spaces,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Max length
        ctk.CTkLabel(
            content, text="Longueur max du nom", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        length_frame = ctk.CTkFrame(content, fg_color="transparent")
        length_frame.pack(fill="x")

        self.max_length = ctk.IntVar(value=200)
        ctk.CTkSlider(
            length_frame,
            from_=50,
            to=255,
            variable=self.max_length,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.length_label = ctk.CTkLabel(
            length_frame, text="200", font=("Segoe UI", 11), text_color=self.colors.text_secondary, width=40
        )
        self.length_label.pack(side="right")

        self.max_length.trace_add("write", lambda *_: self.length_label.configure(text=str(self.max_length.get())))

        # ============================================================
        # Audit Lot — R1 CrossRef + R7 arborescence + R10 biblio
        # ============================================================
        ctk.CTkFrame(content, fg_color=self.colors.border, height=1).pack(fill="x", pady=(12, 12))

        ctk.CTkLabel(
            content, text="Enrichissement et rangement (audit)",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 8))

        # R1 — CrossRef toggle
        self.use_crossref = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Enrichir via CrossRef si un DOI est détecté (R1)",
            variable=self.use_crossref,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Récupère titre, auteurs et revue canoniques depuis api.crossref.org. "
                 "Mise en cache locale et repli hors ligne.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        # R7 — Mode arborescence toggle
        self.tree_mode = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Mode arborescence : un modèle avec « / » crée des sous-dossiers (R7)",
            variable=self.tree_mode,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Exemple de modèle : {YYYY}/{Jabbr}/{A3etal}_{Tshort}.pdf. "
                 "Bascule le renommage vers le mode arborescence en copiant les fichiers.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        # R10 — Exports bibliographiques
        ctk.CTkLabel(
            content, text="Export bibliographique (R10)",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(8, 4))

        biblio_row = ctk.CTkFrame(content, fg_color="transparent")
        biblio_row.pack(fill="x", pady=(0, 4))
        for label, fmt in (("BibTeX", "bib"), ("RIS", "ris"), ("CSL-JSON", "json")):
            ctk.CTkButton(
                biblio_row, text=label, width=80,
                fg_color=self.colors.surface,
                hover_color=self.colors.surface_hover,
                border_width=1, border_color=self.colors.border,
                command=lambda f=fmt: self._export_biblio(f),
            ).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            content,
            text="Génère un fichier bibliographique consolidé pour tous les PDF chargés.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w")

    def _export_biblio(self, fmt: str) -> None:
        """R10 — Exporte les metadonnees vers BibTeX/RIS/CSL-JSON."""
        from tkinter import filedialog
        if not self.files:
            self.log_warning("Aucun fichier PDF chargé")
            return
        ext = {"bib": ".bib", "ris": ".ris", "json": ".json"}[fmt]
        ftype = {"bib": "BibTeX", "ris": "RIS", "json": "CSL-JSON"}[fmt]
        out = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(ftype, f"*{ext}"), ("Tous", "*.*")],
            title=f"Exporter au format {ftype}",
        )
        if not out:
            return

        def task():
            metas = []
            for f in self.files:
                try:
                    metas.append(self.renamer.extract_metadata(f))
                except Exception as e:  # noqa: BLE001
                    self.log_warning(f"{Path(f).name} : métadonnées non lues ({e})")
            if not metas:
                return False
            if fmt == "bib":
                return self.renamer.export_bibtex(metas, out)
            if fmt == "ris":
                return self.renamer.export_ris(metas, out)
            return self.renamer.export_csl_json(metas, out)

        try:
            ok = task()
            if ok:
                self.log_success(f"Export {ftype} -> {out}")
            else:
                self.log_warning(f"Échec de l'export {ftype}")
        except Exception as e:  # noqa: BLE001
            self.log_error(f"Export {ftype} : {e}")

    def _on_files_changed(self, files: list[str]) -> None:
        """Handle files changed.

        Audit RES-6 : Executer ne s'active que si TOUTES les
        pre-conditions sont satisfaites (fichiers + template non-vide).
        """
        self.files = files
        self._refresh_run_ready()
        if files:
            self._refresh_preview()
        else:
            self._clear_preview()
        self.log_info(f"{len(files)} fichier(s) sélectionné(s)")

    def _has_required_inputs(self) -> bool:
        """Audit RES-6 : pre-conditions Renommeur.

        Au moins 1 fichier + un template non-vide.
        """
        if not self.files:
            return False
        try:
            template = self.template.get().strip()
        except Exception:
            return False
        return bool(template)

    def _refresh_run_ready(self) -> None:
        """Recalcule l'etat du bouton Executer (audit RES-6 + Lot B)."""
        ready = self._has_required_inputs()
        self.set_run_enabled(ready)
        if self.destination_panel is not None:
            if not self.files:
                self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            elif not ready:
                self.destination_panel.set_hint(
                    "⚠ Saisissez un template de renommage."
                )
            else:
                self.destination_panel.set_hint("")

    def _clear_preview(self) -> None:
        """Clear preview panel."""
        for widget in self.preview_list.winfo_children():
            widget.destroy()

        self.preview_label = ctk.CTkLabel(
            self.preview_list,
            text="Sélectionnez des fichiers pour voir l'aperçu",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
        )
        self.preview_label.pack(pady=20)

    def _refresh_preview(self) -> None:
        """Refresh preview of renaming."""
        # Clear existing
        for widget in self.preview_list.winfo_children():
            widget.destroy()

        if not self.files:
            self._clear_preview()
            return

        template = self.template.get()

        # Show preview for first few files
        for file_path in self.files[:5]:
            old_name = Path(file_path).name

            # preview_rename returns a RenameResult dataclass; extract new_name.
            try:
                preview_result = self.renamer.preview_rename(file_path, template)
                raw_new_name = getattr(preview_result, "new_name", "") or old_name
                new_name = self._apply_name_transforms(raw_new_name)
            except Exception as exc:
                new_name = f"[erreur: {exc}]"

            row = ctk.CTkFrame(self.preview_list, fg_color="transparent")
            row.pack(fill="x", pady=2)

            ctk.CTkLabel(
                row,
                text=old_name[:40] + "..." if len(old_name) > 40 else old_name,
                font=("Segoe UI", 10),
                text_color=self.colors.text_muted,
                anchor="w",
            ).pack(fill="x")

            ctk.CTkLabel(
                row,
                text="→ " + (new_name[:40] + "..." if len(new_name) > 40 else new_name),
                font=("Segoe UI", 10),
                text_color=self.colors.success,
                anchor="w",
            ).pack(fill="x")

        if len(self.files) > 5:
            ctk.CTkLabel(
                self.preview_list,
                text=f"... et {len(self.files) - 5} autre(s)",
                font=("Segoe UI", 10),
                text_color=self.colors.text_muted,
            ).pack(pady=4)

    def _apply_name_transforms(self, name: str) -> str:
        """Apply UI-level transformations to a filename."""
        if not name:
            return name

        stem = name[:-4] if name.lower().endswith(".pdf") else name
        ext = name[-4:] if name.lower().endswith(".pdf") else ""

        if self.lowercase.get():
            stem = stem.lower()
        if self.replace_spaces.get():
            stem = stem.replace(" ", "_")

        max_len = self.max_length.get()
        allowed_stem = max(1, max_len - len(ext))
        if len(stem) > allowed_stem:
            stem = stem[:allowed_stem]

        return stem + ext

    def _run_renaming(self) -> None:
        """Run renaming operation.

        v1.0.x: all Tk vars are snapshotted here before the worker
        starts.
        """
        if not self.files:
            self.log_warning("Aucun fichier sélectionné")
            return

        # ------ Tk var snapshots --------------------------------------
        template = self.template.get()
        lowercase = bool(self.lowercase.get())
        replace_spaces = bool(self.replace_spaces.get())
        max_length = int(self.max_length.get())
        handle_duplicates = bool(self.handle_duplicates.get())
        files_snapshot = list(self.files)
        # Audit Lot — snapshots R1 + R7
        use_crossref = bool(self.use_crossref.get()) if hasattr(self, "use_crossref") else False
        tree_mode = bool(self.tree_mode.get()) if hasattr(self, "tree_mode") else False

        self.start_processing(
            self._execute_renaming,
            files=files_snapshot,
            template=template,
            lowercase=lowercase,
            replace_spaces=replace_spaces,
            max_length=max_length,
            handle_duplicates=handle_duplicates,
            use_crossref=use_crossref,
            tree_mode=tree_mode,
        )

    def _execute_renaming(
        self,
        files: list[str],
        template: str,
        lowercase: bool,
        replace_spaces: bool,
        max_length: int,
        handle_duplicates: bool,
        progress_callback=None,
        is_cancelled=None,
        # Audit Lot — defaults retrocompatibles
        use_crossref: bool = False,
        tree_mode: bool = False,
    ):
        """Execute renaming in background. All inputs are plain values.

        Design note — why we bypass ``PDFRenamer.rename_file`` for the filesystem step
        ---------------------------------------------------------------------------
        The backend ``rename_file`` method auto-numbers conflicts unconditionally
        and doesn't expose the cosmetic options (lowercase, replace_spaces,
        max_length). We use it only for the dry-run computation of the canonical
        new name; the UI does the filesystem step.
        """
        results = []
        total = len(files)

        for i, file_path in enumerate(files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).name
            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Renommage de {base_name}")

            # Audit Lot — R7 Arborescence : court-circuit complet vers
            # rename_with_tree() qui delegue tout (extract + render +
            # mkdir + copy/move).
            if tree_mode:
                tree_result = self.renamer.rename_with_tree(
                    file_path,
                    str(Path(file_path).parent),  # racine = dossier source
                    template=template,
                    mode="copy",
                    use_crossref=use_crossref,
                )
                results.append(tree_result)
                continue

            # 1) Compute proposed new name via dry-run
            preview = self.renamer.rename_file(file_path, template, dry_run=True)

            # Audit Lot — R1 CrossRef : enrichit la metadata du dry-run
            if use_crossref and preview.success and preview.metadata and preview.metadata.doi:
                preview.metadata = self.renamer.enrich_via_crossref(preview.metadata)
                # Recalculer le nom propose avec la metadata enrichie
                preview.new_name = self.renamer.build_filename(preview.metadata, template)

            if not preview.success:
                results.append(preview)
                continue

            # 2) Apply UI-level transformations
            new_name = preview.new_name or Path(file_path).name
            stem = new_name[:-4] if new_name.lower().endswith(".pdf") else new_name
            ext = new_name[-4:] if new_name.lower().endswith(".pdf") else ".pdf"

            if lowercase:
                stem = stem.lower()
            if replace_spaces:
                stem = stem.replace(" ", "_")

            allowed_stem = max(1, max_length - len(ext))
            if len(stem) > allowed_stem:
                stem = stem[:allowed_stem]

            final_name = stem + ext
            dest_dir = Path(file_path).parent
            dest_path = dest_dir / final_name

            # 3) Handle conflicts explicitly
            try:
                if dest_path.exists() and dest_path != Path(file_path):
                    if handle_duplicates:
                        counter = 2
                        while dest_path.exists():
                            numbered = f"{stem} ({counter}){ext}"
                            dest_path = dest_dir / numbered
                            counter += 1
                        final_name = dest_path.name
                    else:
                        preview.success = False
                        preview.error = f"Cible existante: {final_name}"
                        results.append(preview)
                        continue

                if Path(file_path) != dest_path:
                    os.rename(file_path, dest_path)

                preview.success = True
                preview.output_path = str(dest_path)
                preview.new_name = final_name
            except Exception as exc:
                preview.success = False
                preview.error = str(exc)

            results.append(preview)

        return results

    def _handle_complete(self, result: TaskResult) -> None:
        """Handle renaming complete (success / failure parity)."""
        if result.status != TaskStatus.COMPLETED:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Échec")
            return

        data = getattr(result, "result", None) or []
        if not data:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Aucun fichier traité")
            self.log_warning("Aucun fichier n'a été traité")
            return

        success_results = [r for r in data if r and r.success]
        failures = [r for r in data if r and not r.success]

        for failure in failures:
            self.log_error(f"Échec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}")

        if success_results:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(100, f"Terminé — {len(success_results)} fichier(s) renommé(s)")
            self.log_success(f"Renommage terminé : {len(success_results)} fichier(s)")
        else:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, f"Échec sur {len(failures)} fichier(s)")
            self.log_error(f"Renommage échoué pour les {len(failures)} fichier(s)")

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []
