"""
Extractor page for PDF Tools Pro.
Extract annotations from PDFs to Excel.
"""

import customtkinter as ctk
from typing import Optional, List
import os
from pathlib import Path

from .base_page import BasePage
from ..components.file_list import FileListPanel
from ..components.workflow import WorkflowStep, StepStatus, WorkflowPanel
from ..components.options_panel import OptionDefinition
from ...core.logger import LogLevel
from ...modules.extractor import PDFExtractor


class ExtractorPage(BasePage):
    """Page for extracting annotations from PDFs."""

    def __init__(self, master, **kwargs):
        """Initialize extractor page."""
        self.extractor = PDFExtractor()
        self.files: List[str] = []

        super().__init__(master, **kwargs)
        self.module_name = "Extractor"
        self.title = "Extracteur d'annotations"
        self.description = "Extraire les annotations vers Excel"

    def _create_widgets(self):
        """Create extractor page widgets."""
        # Left panel: Files
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True)

        # Right panel: Workflow + Options + Actions
        # Workflow
        self.workflow_panel = self.create_workflow_panel(
            self.right_panel,
            self._get_workflow_steps()
        )
        self.workflow_panel.pack(fill="x", pady=(0, 15))

        # Options
        self._create_options()

        # Actions
        self._create_actions()

    def _get_workflow_steps(self) -> List[WorkflowStep]:
        """Get workflow steps."""
        return [
            WorkflowStep(
                id="scan",
                name="Scanner les PDFs",
                description="Analyser les fichiers pour detecter les annotations"
            ),
            WorkflowStep(
                id="extract",
                name="Extraire les annotations",
                description="Recuperer toutes les annotations avec leurs metadonnees"
            ),
            WorkflowStep(
                id="screenshot",
                name="Captures d'ecran",
                description="Generer des captures pour chaque annotation",
                enabled=True
            ),
            WorkflowStep(
                id="export",
                name="Exporter vers Excel",
                description="Creer le fichier Excel formate"
            )
        ]

    def _get_options(self) -> List[OptionDefinition]:
        """Get options."""
        return []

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

        # Export format
        ctk.CTkLabel(
            content,
            text="Format d'export",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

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
                font=("Segoe UI", 11)
            ).pack(side="left", padx=(0, 16))

        # Screenshots option
        self.include_screenshots = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            content,
            text="Inclure les captures d'ecran",
            variable=self.include_screenshots,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12)
        ).pack(anchor="w", pady=(0, 8))

        # Screenshot context
        ctk.CTkLabel(
            content,
            text="Zone de contexte (pixels)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        context_frame = ctk.CTkFrame(content, fg_color="transparent")
        context_frame.pack(fill="x", pady=(0, 12))

        self.screenshot_context = ctk.IntVar(value=300)
        context_slider = ctk.CTkSlider(
            context_frame,
            from_=100,
            to=500,
            variable=self.screenshot_context,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary
        )
        context_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.context_label = ctk.CTkLabel(
            context_frame,
            text="300px",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=50
        )
        self.context_label.pack(side="right")

        self.screenshot_context.trace_add("write", lambda *_: self.context_label.configure(
            text=f"{self.screenshot_context.get()}px"
        ))

        # All fields option
        self.include_all_fields = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Inclure tous les champs (26 colonnes)",
            variable=self.include_all_fields,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12)
        ).pack(anchor="w", pady=(0, 8))

        # Output directory
        ctk.CTkLabel(
            content,
            text="Dossier de sortie",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        out_frame = ctk.CTkFrame(content, fg_color="transparent")
        out_frame.pack(fill="x")

        self.output_dir = ctk.StringVar(value=os.path.expanduser("~/Desktop"))
        self.output_entry = ctk.CTkEntry(
            out_frame,
            textvariable=self.output_dir,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Segoe UI", 11),
            placeholder_text="Selectionnez ou saisissez un chemin..."
        )
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            out_frame,
            text="...",
            width=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            command=self._browse_output
        )
        browse_btn.pack(side="right")

    def _create_actions(self):
        """Create action buttons."""
        action_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        action_frame.pack(fill="x")

        # Run button
        self.run_btn = ctk.CTkButton(
            action_frame,
            text="Extraire les annotations",
            height=48,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            font=("Segoe UI", 14, "bold"),
            state="disabled",
            command=self._run_extraction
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

    def _browse_output(self):
        """Browse for output directory."""
        from tkinter import filedialog
        path = filedialog.askdirectory(title="Dossier de sortie")
        if path:
            self.output_dir.set(path)

    def _on_files_changed(self, files: List[str]):
        """Handle files changed."""
        self.files = files

        if files:
            self.run_btn.configure(state="normal")
        else:
            self.run_btn.configure(state="disabled")

        self.log_info(f"{len(files)} fichier(s) selectionne(s)")

    def _run_extraction(self):
        """Run annotation extraction."""
        if not self.files:
            return

        self.run_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)

        # Reset workflow
        self.workflow_panel.reset_all()
        self.workflow_panel.update_step_status("scan", StepStatus.RUNNING, "Demarrage...")

        output_dir = self.output_dir.get()
        os.makedirs(output_dir, exist_ok=True)

        self.start_processing(
            self._execute_extraction,
            output_dir=output_dir
        )

    def _execute_extraction(self, output_dir: str,
                             progress_callback=None,
                             is_cancelled=None):
        """Execute extraction in background."""
        results = []
        total = len(self.files)
        screenshot_dir = None

        if self.include_screenshots.get():
            screenshot_dir = os.path.join(output_dir, "screenshots")
            os.makedirs(screenshot_dir, exist_ok=True)

        for i, file_path in enumerate(self.files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).stem

            if progress_callback:
                progress_callback(
                    (i + 1) / total * 100,
                    f"Extraction de {base_name}"
                )

            # Update workflow steps (capture base_name via default arg to avoid
            # late-binding closures seeing the final loop value).
            self.after(0, lambda name=base_name: self.workflow_panel.update_step_status(
                "extract", StepStatus.RUNNING, f"Traitement de {name}"
            ))

            # Extract annotations
            result = self.extractor.extract_annotations(
                file_path,
                include_screenshots=self.include_screenshots.get(),
                screenshot_dir=screenshot_dir,
                screenshot_context_px=self.screenshot_context.get()
            )

            if result.success and result.annotations:
                # Export based on format
                export_format = self.export_format.get()

                if export_format == "xlsx":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.xlsx")
                    self.extractor.export_to_excel(
                        result, export_path,
                        include_all_fields=self.include_all_fields.get()
                    )
                elif export_format == "csv":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.csv")
                    self.extractor.export_to_csv(result, export_path)
                elif export_format == "json":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.json")
                    self.extractor.export_to_json(result, export_path)

                result.output_path = export_path

            results.append(result)

        return results

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI."""
        self.progress_bar.set(progress / 100)
        self.progress_label.configure(text=message)

    def _handle_complete(self, result):
        """Handle extraction complete."""
        self.run_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")

        # Update workflow
        self.workflow_panel.update_step_status("scan", StepStatus.SUCCESS)
        self.workflow_panel.update_step_status("extract", StepStatus.SUCCESS)

        if self.include_screenshots.get():
            self.workflow_panel.update_step_status("screenshot", StepStatus.SUCCESS)

        self.workflow_panel.update_step_status("export", StepStatus.SUCCESS)

        self.progress_bar.set(1)

        data = getattr(result, "result", None)
        if data:
            total_annotations = sum(
                getattr(r, "annotation_count", 0) for r in data if r and getattr(r, "success", False)
            )
            self.progress_label.configure(text=f"Termine - {total_annotations} annotation(s) extraite(s)")
            self.log_success(f"Extraction terminee: {total_annotations} annotations")

            failures = [r for r in data if r and not getattr(r, "success", True)]
            for failure in failures:
                self.log_error(
                    f"Echec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}"
                )
        else:
            self.progress_label.configure(text="Termine")
            self.log_success("Extraction terminee")
