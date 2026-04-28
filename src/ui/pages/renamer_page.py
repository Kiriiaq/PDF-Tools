"""
Renamer page for PDF Tools Pro.
Intelligent PDF renaming based on metadata.
"""

import customtkinter as ctk
from typing import Optional, List
import os
from pathlib import Path

from .base_page import BasePage
from ..components.file_list import FileListPanel
from ..components.workflow import WorkflowStep, StepStatus
from ..components.options_panel import OptionDefinition
from ..components.tooltip import ToolTip
from ...core.logger import LogLevel
from ...modules.renamer import PDFRenamer


class RenamerPage(BasePage):
    """Page for intelligent PDF renaming."""

    def __init__(self, master, **kwargs):
        """Initialize renamer page."""
        self.renamer = PDFRenamer()
        self.files: List[str] = []

        super().__init__(master, **kwargs)
        self.module_name = "Renamer"
        self.title = "Renommeur intelligent"
        self.description = "Renommer selon les metadonnees"

    def _create_widgets(self):
        """Create renamer page widgets."""
        # Left panel: Files + Preview
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Preview panel
        self._create_preview_panel()

        # Right panel: Template + Options + Actions
        self._create_template_panel()
        self._create_options()
        self._create_actions()

    def _create_preview_panel(self):
        """Create preview panel."""
        preview_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border
        )
        preview_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(preview_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header,
            text="Apercu du renommage",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        ).pack(side="left")

        refresh_btn = ctk.CTkButton(
            header,
            text="Actualiser",
            width=80,
            height=28,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            font=("Segoe UI", 11),
            command=self._refresh_preview
        )
        refresh_btn.pack(side="right")

        # Preview list
        self.preview_list = ctk.CTkScrollableFrame(
            preview_frame,
            fg_color="transparent",
            height=120
        )
        self.preview_list.pack(fill="x", padx=12, pady=(0, 12))

        self.preview_label = ctk.CTkLabel(
            self.preview_list,
            text="Selectionnez des fichiers pour voir l'apercu",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted
        )
        self.preview_label.pack(pady=20)

    def _create_template_panel(self):
        """Create template configuration panel."""
        template_frame = ctk.CTkFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border
        )
        template_frame.pack(fill="x", pady=(0, 15))

        # Header
        header = ctk.CTkFrame(template_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header,
            text="Modele de nommage",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        ).pack(side="left")

        # Template entry
        content = ctk.CTkFrame(template_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        self.template = ctk.StringVar(value="{YYYY} - {A3etal} - {T}")
        template_entry = ctk.CTkEntry(
            content,
            textvariable=self.template,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Consolas", 12),
            height=40,
            placeholder_text="ex: {YYYY} - {A1} - {T}"
        )
        template_entry.pack(fill="x", pady=(0, 4))

        ctk.CTkLabel(
            content,
            text="Exemple resultat : 2024 - Dupont et al. - Titre de l'article",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(0, 4))

        # Tags help
        ctk.CTkLabel(
            content,
            text="Tags disponibles :",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary
        ).pack(anchor="w")

        # Tags grid
        tags_frame = ctk.CTkFrame(content, fg_color="transparent")
        tags_frame.pack(fill="x", pady=4)

        tags = [
            ("{YYYY}", "Annee"),
            ("{MM}", "Mois"),
            ("{T}", "Titre"),
            ("{A1}", "1er auteur"),
            ("{A3etal}", "3 auteurs + et al."),
            ("{Aall}", "Tous les auteurs"),
            ("{J}", "Journal complet"),
            ("{Jabbr}", "Journal abrege"),
            ("{DOI}", "DOI")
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
                command=lambda t=tag: self._insert_tag(t)
            )
            btn.grid(row=row, column=col, padx=2, pady=2, sticky="w")
            ToolTip(btn, desc)

    def _insert_tag(self, tag: str):
        """Insert tag into template."""
        current = self.template.get()
        self.template.set(current + tag)

    def _create_options(self):
        """Create options panel."""
        options_frame = ctk.CTkFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border
        )
        options_frame.pack(fill="x", pady=(0, 15))

        # Header
        header = ctk.CTkFrame(options_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header,
            text="Options",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        ).pack(side="left")

        # Options content
        content = ctk.CTkFrame(options_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        # Handle duplicates
        self.handle_duplicates = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            content,
            text="Gerer les doublons (ajouter numero)",
            variable=self.handle_duplicates,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12)
        ).pack(anchor="w", pady=(0, 8))

        # Lowercase
        self.lowercase = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Convertir en minuscules",
            variable=self.lowercase,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12)
        ).pack(anchor="w", pady=(0, 8))

        # Replace spaces
        self.replace_spaces = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Remplacer espaces par underscore",
            variable=self.replace_spaces,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12)
        ).pack(anchor="w", pady=(0, 8))

        # Max length
        ctk.CTkLabel(
            content,
            text="Longueur max du nom",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        length_frame = ctk.CTkFrame(content, fg_color="transparent")
        length_frame.pack(fill="x")

        self.max_length = ctk.IntVar(value=200)
        length_slider = ctk.CTkSlider(
            length_frame,
            from_=50,
            to=255,
            variable=self.max_length,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary
        )
        length_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.length_label = ctk.CTkLabel(
            length_frame,
            text="200",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=40
        )
        self.length_label.pack(side="right")

        self.max_length.trace_add("write", lambda *_: self.length_label.configure(
            text=str(self.max_length.get())
        ))

    def _create_actions(self):
        """Create action buttons."""
        action_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        action_frame.pack(fill="x")

        # Run button
        self.run_btn = ctk.CTkButton(
            action_frame,
            text="Renommer les PDFs",
            height=48,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            font=("Segoe UI", 14, "bold"),
            state="disabled",
            command=self._run_renaming
        )
        self.run_btn.pack(fill="x", pady=(0, 8))

        # Cancel button
        self.cancel_btn = ctk.CTkButton(
            action_frame,
            text="Annuler",
            height=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.error,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            state="disabled",
            command=self.cancel_processing
        )
        self.cancel_btn.pack(fill="x")

        # Progress
        self.progress_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.progress_frame.pack(fill="x", pady=(15, 0))

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
            height=8
        )
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            self.progress_frame,
            text="",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted
        )
        self.progress_label.pack(pady=(4, 0))

    def _on_files_changed(self, files: List[str]):
        """Handle files changed."""
        self.files = files

        if files:
            self.run_btn.configure(state="normal")
            self._refresh_preview()
        else:
            self.run_btn.configure(state="disabled")
            self._clear_preview()

        self.log_info(f"{len(files)} fichier(s) selectionne(s)")

    def _clear_preview(self):
        """Clear preview panel."""
        for widget in self.preview_list.winfo_children():
            widget.destroy()

        self.preview_label = ctk.CTkLabel(
            self.preview_list,
            text="Selectionnez des fichiers pour voir l'apercu",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted
        )
        self.preview_label.pack(pady=20)

    def _refresh_preview(self):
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
                anchor="w"
            ).pack(fill="x")

            ctk.CTkLabel(
                row,
                text="-> " + (new_name[:40] + "..." if len(new_name) > 40 else new_name),
                font=("Segoe UI", 10),
                text_color=self.colors.success,
                anchor="w"
            ).pack(fill="x")

        if len(self.files) > 5:
            ctk.CTkLabel(
                self.preview_list,
                text=f"... et {len(self.files) - 5} autre(s)",
                font=("Segoe UI", 10),
                text_color=self.colors.text_muted
            ).pack(pady=4)

    def _apply_name_transforms(self, name: str) -> str:
        """Apply UI-level transformations (lowercase, spaces, max length) to a filename."""
        if not name:
            return name

        stem = name[:-4] if name.lower().endswith(".pdf") else name
        ext = name[-4:] if name.lower().endswith(".pdf") else ""

        if self.lowercase.get():
            stem = stem.lower()
        if self.replace_spaces.get():
            stem = stem.replace(" ", "_")

        max_len = self.max_length.get()
        # Keep room for extension
        allowed_stem = max(1, max_len - len(ext))
        if len(stem) > allowed_stem:
            stem = stem[:allowed_stem]

        return stem + ext

    def _run_renaming(self):
        """Run renaming operation."""
        if not self.files:
            return

        self.run_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)

        self.start_processing(self._execute_renaming)

    def _execute_renaming(self, progress_callback=None, is_cancelled=None):
        """Execute renaming in background.

        Design note — why we bypass ``PDFRenamer.rename_file`` for the filesystem step
        ---------------------------------------------------------------------------
        The backend ``rename_file`` method has two characteristics that conflict with
        the UI options exposed on this page:

        1. It applies ``FileUtils.get_unique_path`` unconditionally, which auto-numbers
           any collision (``foo.pdf`` -> ``foo (2).pdf``). The UI checkbox
           ``handle_duplicates`` must be able to DISABLE this behaviour so the user
           can detect conflicts explicitly instead of silently producing duplicates.
        2. It does not expose the UI-level cosmetic options (``lowercase``,
           ``replace_spaces``, ``max_length``). Adding them to the backend would mix
           concerns and force every backend consumer to learn about presentation.

        We therefore use the backend exclusively for:
          * ``dry_run=True`` -> compute the canonical new name from the template
            + extracted metadata, without touching the filesystem.

        The UI layer is then responsible for:
          * applying cosmetic transforms (``_apply_name_transforms`` mirrors these
            for the preview panel, so preview == execution).
          * deciding the conflict policy (``handle_duplicates``).
          * performing the actual ``os.rename`` and reporting success/failure
            on a ``RenameResult`` object to keep the downstream handler uniform.
        """
        results = []
        total = len(self.files)
        template = self.template.get()

        # Snapshot UI options on worker start (accessing Tk vars from background
        # thread is only safe at read-time and must not be repeated per iteration).
        lowercase = self.lowercase.get()
        replace_spaces = self.replace_spaces.get()
        max_length = self.max_length.get()
        handle_duplicates = self.handle_duplicates.get()

        for i, file_path in enumerate(self.files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).name

            if progress_callback:
                progress_callback(
                    (i + 1) / total * 100,
                    f"Renommage de {base_name}"
                )

            # 1) Compute proposed new name via dry-run (does not touch filesystem)
            preview = self.renamer.rename_file(file_path, template, dry_run=True)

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
                        # Auto-number: foo.pdf -> foo (2).pdf, foo (3).pdf ...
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

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI."""
        self.progress_bar.set(progress / 100)
        self.progress_label.configure(text=message)

    def _handle_complete(self, result):
        """Handle renaming complete."""
        self.run_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.progress_bar.set(1)

        data = getattr(result, "result", None)
        if data:
            success_count = sum(1 for r in data if r and r.success)
            self.progress_label.configure(text=f"Termine - {success_count} fichier(s) renomme(s)")
            self.log_success(f"Renommage termine: {success_count} fichier(s)")

            failures = [r for r in data if r and not r.success]
            for failure in failures:
                self.log_error(
                    f"Echec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}"
                )
        else:
            self.progress_label.configure(text="Termine")
            self.log_success("Renommage termine")

    def _get_workflow_steps(self) -> List[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> List[OptionDefinition]:
        """Get options."""
        return []
