"""
Extractor page for PDF Tools Pro.
Extract annotations from PDFs to Excel.
"""

import os
from pathlib import Path

import customtkinter as ctk

from ...modules.extractor import PDFExtractor
from ...utils.threading_utils import TaskResult, TaskStatus
from ..components.options_panel import OptionDefinition
from ..components.workflow import StepStatus, WorkflowStep
from .base_page import BasePage


class ExtractorPage(BasePage):
    """Page for extracting annotations from PDFs."""

    def __init__(self, master, **kwargs) -> None:
        """Initialize extractor page."""
        self.extractor = PDFExtractor()
        self.files: list[str] = []

        super().__init__(master, **kwargs)
        self.module_name = "Extractor"
        self.title = "Extracteur d'annotations"

    def on_show(self) -> None:
        """Bind the shared destination panel each time the page is shown."""
        super().on_show()
        self.publish_actions(
            run_label="Exécuter",
            on_run=self._run_extraction,
            run_enabled=bool(getattr(self, "files", [])),
        )
        self.description = "Extraire les annotations vers Excel"
        # Lot B : restaure hint coherent avec l'etat.
        if self.destination_panel is not None and not getattr(self, "files", []):
            self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")

    def _create_widgets(self) -> None:
        """Create extractor page widgets."""
        # Left panel: Files
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True)

        # Right panel: Workflow + Options
        self.workflow_panel = self.create_workflow_panel(self.right_panel, self._get_workflow_steps())
        self.workflow_panel.pack(fill="x", pady=(0, 15))

        # Options
        self._create_options()

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return [
            WorkflowStep(
                id="scan", name="Scanner les PDFs", description="Analyser les fichiers pour détecter les annotations"
            ),
            WorkflowStep(
                id="extract",
                name="Extraire les annotations",
                description="Récupérer toutes les annotations avec leurs métadonnées",
            ),
            WorkflowStep(
                id="screenshot",
                name="Captures d'écran",
                description="Générer des captures pour chaque annotation",
                enabled=True,
            ),
            WorkflowStep(id="export", name="Exporter vers Excel", description="Créer le fichier Excel formaté"),
        ]

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []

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

        # ---- Primary toggle: Extraire les annotations -------------------
        # Visible, prominent switch at the top of the options panel so
        # the user immediately understands what the page does. It
        # defaults to ON since the page's whole purpose is annotation
        # extraction; turning it OFF effectively disables the page
        # (handled in _run_extraction below).
        self.extract_annotations = ctk.BooleanVar(value=True)
        primary_row = ctk.CTkFrame(content, fg_color=self.colors.bg_light, corner_radius=8)
        primary_row.pack(fill="x", pady=(0, 12))

        ctk.CTkSwitch(
            primary_row,
            text="Extraire les annotations",
            variable=self.extract_annotations,
            fg_color=self.colors.bg_dark,
            progress_color=self.colors.primary,
            font=("Segoe UI", 13, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", padx=12, pady=10)

        # Export format
        ctk.CTkLabel(content, text="Format d'export", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        self.export_format = ctk.StringVar(value="xlsx")
        format_frame = ctk.CTkFrame(content, fg_color="transparent")
        format_frame.pack(fill="x", pady=(0, 12))

        # Audit Lot — E2 : ajout 'markdown' aux formats d'export.
        for fmt, label in [("xlsx", "Excel"), ("csv", "CSV"), ("json", "JSON"), ("markdown", "Markdown")]:
            ctk.CTkRadioButton(
                format_frame,
                text=label,
                variable=self.export_format,
                value=fmt,
                fg_color=self.colors.primary,
                font=("Segoe UI", 11),
            ).pack(side="left", padx=(0, 12))

        # E2 — options Markdown (visibles si format == 'markdown')
        # Mapping affichage -> valeur interne (preserve l'API metier)
        FLAVOR_FR_TO_EN = {"Obsidian": "obsidian", "Notion": "notion", "Standard": "standard"}
        self.md_flavor_display = ctk.StringVar(value="Obsidian")
        self.md_flavor = ctk.StringVar(value="obsidian")

        def _sync_flavor(*_):
            self.md_flavor.set(FLAVOR_FR_TO_EN[self.md_flavor_display.get()])
        self.md_flavor_display.trace_add("write", _sync_flavor)

        self.md_use_links = ctk.BooleanVar(value=False)
        self._md_frame = ctk.CTkFrame(content, fg_color=self.colors.bg_light, corner_radius=6)
        ctk.CTkLabel(
            self._md_frame, text="Variante Markdown",
            font=("Segoe UI", 11), text_color=self.colors.text_primary,
        ).pack(anchor="w", padx=8, pady=(6, 2))
        ctk.CTkSegmentedButton(
            self._md_frame, values=list(FLAVOR_FR_TO_EN.keys()),
            variable=self.md_flavor_display, selected_color=self.colors.primary,
        ).pack(fill="x", padx=8, pady=(0, 6))
        ctk.CTkCheckBox(
            self._md_frame,
            text="Liens pdftools:// vers les pages (E9)",
            variable=self.md_use_links, fg_color=self.colors.primary,
            font=("Segoe UI", 11),
        ).pack(anchor="w", padx=8, pady=(0, 6))

        def _update_md_visibility(*_):
            if self.export_format.get() == "markdown":
                self._md_frame.pack(fill="x", pady=(0, 12))
            else:
                self._md_frame.pack_forget()

        self.export_format.trace_add("write", _update_md_visibility)
        _update_md_visibility()

        # Screenshots option
        self.include_screenshots = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            content,
            text="Inclure les captures d'écran",
            variable=self.include_screenshots,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Screenshot context
        ctk.CTkLabel(
            content, text="Zone de contexte (pixels)", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        context_frame = ctk.CTkFrame(content, fg_color="transparent")
        context_frame.pack(fill="x", pady=(0, 12))

        self.screenshot_context = ctk.IntVar(value=300)
        ctk.CTkSlider(
            context_frame,
            from_=100,
            to=500,
            variable=self.screenshot_context,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.context_label = ctk.CTkLabel(
            context_frame, text="300px", font=("Segoe UI", 11), text_color=self.colors.text_secondary, width=50
        )
        self.context_label.pack(side="right")

        self.screenshot_context.trace_add(
            "write", lambda *_: self.context_label.configure(text=f"{self.screenshot_context.get()}px")
        )

        # All fields option
        self.include_all_fields = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Inclure tous les champs (26 colonnes)",
            variable=self.include_all_fields,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # ============================================================
        # Audit Lot — E5 Filtres + E9 URI handler
        # ============================================================
        separator = ctk.CTkFrame(content, fg_color=self.colors.border, height=1)
        separator.pack(fill="x", pady=(8, 12))

        ctk.CTkLabel(
            content, text="Filtres (E5)",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.filter_authors = ctk.StringVar(value="")
        ctk.CTkEntry(
            content, textvariable=self.filter_authors,
            placeholder_text="Auteurs séparés par des virgules (ex. : alice,bob)",
        ).pack(fill="x", pady=(0, 4))
        self.filter_regex = ctk.StringVar(value="")
        ctk.CTkEntry(
            content, textvariable=self.filter_regex,
            placeholder_text=r"Motif (regex) sur le contenu, ex. : \bimportant\b",
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            content,
            text="Laissez vide pour ne pas filtrer. Les deux filtres se combinent en ET logique.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(0, 12))

        # E9 — bouton enregistrer handler pdftools://
        ctk.CTkButton(
            content, text="Activer les liens pdftools:// (E9)",
            command=self._register_uri_handler,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
        ).pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(
            content,
            text="Enregistre le protocole pdftools:// dans Windows pour permettre les clics depuis Excel ou Markdown.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w")

        # NOTE: the duplicate "Dossier de sortie" entry that used to
        # live here was removed in v1.0.x. The destination is now
        # owned by the shared DestinationPanel in the bottom-right
        # of the window.

    def _register_uri_handler(self) -> None:
        """E9 — enregistre le protocole pdftools:// dans Windows."""
        from ...modules.extractor import register_uri_handler

        ok = register_uri_handler()
        if ok:
            self.log_success("Gestionnaire pdftools:// enregistré dans Windows")
        else:
            self.log_warning("Échec de l'enregistrement du gestionnaire (système non Windows ou droits insuffisants)")

    def _on_files_changed(self, files: list[str]) -> None:
        """Handle files changed."""
        self.files = files
        self.set_run_enabled(bool(files))
        # Lot B : hint uniquement quand pas de fichier (Extractor n'a
        # pas d'autre pre-condition).
        if self.destination_panel is not None:
            if not files:
                self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            else:
                self.destination_panel.set_hint("")
        self.log_info(f"{len(files)} fichier(s) sélectionné(s)")

    def _run_extraction(self) -> None:
        """Run annotation extraction.

        v1.0.x: every Tk variable is snapshotted on the UI thread
        BEFORE start_processing spawns the worker.
        """
        if not self.files:
            self.log_warning("Aucun fichier sélectionné")
            return

        if not self.extract_annotations.get():
            self.log_warning("Activez le toggle « Extraire les annotations » pour lancer l'extraction")
            return

        # ------ Tk var snapshots --------------------------------------
        export_format = self.export_format.get()
        include_screenshots = bool(self.include_screenshots.get())
        include_all_fields = bool(self.include_all_fields.get())
        screenshot_context_px = int(self.screenshot_context.get())
        # Audit Lot — snapshots E5 + E2
        filter_authors = self.filter_authors.get() if hasattr(self, "filter_authors") else ""
        filter_regex = self.filter_regex.get() if hasattr(self, "filter_regex") else ""
        md_flavor = self.md_flavor.get() if hasattr(self, "md_flavor") else "obsidian"
        md_use_links = bool(self.md_use_links.get()) if hasattr(self, "md_use_links") else False

        dest_dir = self.destination_panel.get_output_dir() if self.destination_panel is not None else None
        # Without an explicit destination we default to the Desktop
        # so the worker has a writable path; the Excel/CSV/JSON file
        # belongs on the user's desk, not next to the source PDF.
        if not dest_dir:
            dest_dir = os.path.expanduser("~/Desktop")
        files_snapshot = list(self.files)

        try:
            os.makedirs(dest_dir, exist_ok=True)
        except Exception as exc:
            self.log_error(f"Impossible de créer le dossier de sortie : {exc}")
            return

        # Reset workflow visualizer
        self.workflow_panel.reset_all()
        self.workflow_panel.update_step_status("scan", StepStatus.RUNNING, "Démarrage...")

        self.start_processing(
            self._execute_extraction,
            files=files_snapshot,
            output_dir=dest_dir,
            export_format=export_format,
            include_screenshots=include_screenshots,
            include_all_fields=include_all_fields,
            screenshot_context_px=screenshot_context_px,
            filter_authors=filter_authors,
            filter_regex=filter_regex,
            md_flavor=md_flavor,
            md_use_links=md_use_links,
        )

    def _execute_extraction(
        self,
        files: list[str],
        output_dir: str,
        export_format: str,
        include_screenshots: bool,
        include_all_fields: bool,
        screenshot_context_px: int,
        progress_callback=None,
        is_cancelled=None,
        # Audit Lot — nouveaux params optionnels (defaults retrocompatibles)
        filter_authors: str = "",
        filter_regex: str = "",
        md_flavor: str = "obsidian",
        md_use_links: bool = False,
    ):
        """Execute extraction in background. All inputs are plain values."""
        from ...modules.extractor import AnnotationFilter

        results = []
        total = len(files)
        screenshot_dir = None

        if include_screenshots:
            screenshot_dir = os.path.join(output_dir, "screenshots")
            os.makedirs(screenshot_dir, exist_ok=True)

        # E5 — filtre commun a tous les fichiers
        authors_set = {a.strip() for a in filter_authors.split(",") if a.strip()}
        annotation_filter = AnnotationFilter(
            authors=authors_set or None,
            content_regex=filter_regex.strip() or None,
        ) if (authors_set or filter_regex.strip()) else None

        for i, file_path in enumerate(files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).stem
            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Extraction de {base_name}")

            # Extract annotations
            result = self.extractor.extract_annotations(
                file_path,
                include_screenshots=include_screenshots,
                screenshot_dir=screenshot_dir,
                screenshot_context_px=screenshot_context_px,
            )

            # Apply E5 filter if defined
            if annotation_filter is not None and result.success:
                result = result.filter(annotation_filter)

            if result.success and result.annotations:
                if export_format == "xlsx":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.xlsx")
                    self.extractor.export_to_excel(result, export_path, include_all_fields=include_all_fields)
                elif export_format == "csv":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.csv")
                    self.extractor.export_to_csv(result, export_path)
                elif export_format == "json":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.json")
                    self.extractor.export_to_json(result, export_path)
                elif export_format == "markdown":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.md")
                    self.extractor.export_to_markdown(
                        result, export_path,
                        flavor=md_flavor, use_pdftools_links=md_use_links,
                    )

                result.output_path = export_path

            results.append(result)

        return results

    def _handle_complete(self, result: TaskResult) -> None:
        """Handle extraction complete."""
        if result.status != TaskStatus.COMPLETED:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Échec")
            self.workflow_panel.update_step_status("scan", StepStatus.ERROR)
            return

        # Update workflow visualizer
        self.workflow_panel.update_step_status("scan", StepStatus.SUCCESS)
        self.workflow_panel.update_step_status("extract", StepStatus.SUCCESS)

        if self.include_screenshots.get():
            self.workflow_panel.update_step_status("screenshot", StepStatus.SUCCESS)

        self.workflow_panel.update_step_status("export", StepStatus.SUCCESS)

        data = getattr(result, "result", None) or []
        if not data:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Aucun fichier traité")
            self.log_warning("Aucun fichier n'a été traité")
            return

        success_results = [r for r in data if r and getattr(r, "success", False)]
        failures = [r for r in data if r and not getattr(r, "success", True)]
        total_annotations = sum(getattr(r, "annotation_count", 0) for r in success_results)

        for failure in failures:
            self.log_error(f"Échec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}")

        if success_results:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(
                    100,
                    f"Terminé — {total_annotations} annotation(s) extraite(s)",
                )
            self.log_success(f"Extraction terminée : {total_annotations} annotation(s)")
        else:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, f"Échec sur {len(failures)} fichier(s)")
            self.log_error(f"Extraction échouée pour les {len(failures)} fichier(s)")
