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

        for fmt, label in [("xlsx", "Excel"), ("csv", "CSV"), ("json", "JSON")]:
            ctk.CTkRadioButton(
                format_frame,
                text=label,
                variable=self.export_format,
                value=fmt,
                fg_color=self.colors.primary,
                font=("Segoe UI", 11),
            ).pack(side="left", padx=(0, 16))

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

        # NOTE: the duplicate "Dossier de sortie" entry that used to
        # live here was removed in v1.0.x. The destination is now
        # owned by the shared DestinationPanel in the bottom-right
        # of the window.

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
    ):
        """Execute extraction in background. All inputs are plain values."""
        results = []
        total = len(files)
        screenshot_dir = None

        if include_screenshots:
            screenshot_dir = os.path.join(output_dir, "screenshots")
            os.makedirs(screenshot_dir, exist_ok=True)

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
