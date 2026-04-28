"""
Annotator page for PDF Tools Pro.
Add annotations to PDFs.
"""

import customtkinter as ctk
from typing import Optional, List
import os
from pathlib import Path

from .base_page import BasePage
from ..components.file_list import FileListPanel
from ..components.workflow import WorkflowStep, StepStatus
from ..components.options_panel import OptionDefinition
from ...core.logger import LogLevel
from ...modules.annotator import (
    PDFAnnotator,
    Annotation,
    AnnotationStyle,
    AnnotationType,
    AnnotationResult,
)


class AnnotatorPage(BasePage):
    """Page for adding annotations to PDFs."""

    def __init__(self, master, **kwargs):
        """Initialize annotator page."""
        self.annotator = PDFAnnotator()
        self.files: List[str] = []

        super().__init__(master, **kwargs)
        self.module_name = "Annotator"
        self.title = "Annotateur PDF"
        self.description = "Ajouter des annotations aux PDFs"

    def _create_widgets(self):
        """Create annotator page widgets."""
        # Left panel: Files
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Annotation text panel
        self._create_annotation_panel()

        # Right panel: Options + Actions
        self._create_options()
        self._create_actions()

    def _create_annotation_panel(self):
        """Create annotation text panel."""
        annot_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border
        )
        annot_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(annot_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header,
            text="Texte de l'annotation",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        ).pack(side="left")

        # Text area
        self.annotation_text = ctk.CTkTextbox(
            annot_frame,
            height=100,
            fg_color=self.colors.bg_light,
            font=("Segoe UI", 12),
            corner_radius=8,
            border_width=1,
            border_color=self.colors.border
        )
        self.annotation_text.pack(fill="x", padx=12, pady=(0, 12))

        # Placeholder behavior
        self._annot_placeholder = "ex: Confidentiel - Ne pas diffuser\nex: Revision 3 - Approuve le 01/01/2025"
        self._annot_placeholder_active = True
        self.annotation_text.insert("1.0", self._annot_placeholder)
        self.annotation_text.configure(text_color=self.colors.text_muted)
        self.annotation_text.bind("<FocusIn>", self._on_annot_focus_in)
        self.annotation_text.bind("<FocusOut>", self._on_annot_focus_out)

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
            text="Options d'annotation",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        ).pack(side="left")

        # Options content
        content = ctk.CTkFrame(options_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        # Position
        ctk.CTkLabel(
            content,
            text="Position",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        pos_frame = ctk.CTkFrame(content, fg_color="transparent")
        pos_frame.pack(fill="x", pady=(0, 2))

        self.pos_x = ctk.IntVar(value=50)
        self.pos_y = ctk.IntVar(value=50)

        ctk.CTkLabel(pos_frame, text="X:", font=("Segoe UI", 11)).pack(side="left")
        ctk.CTkEntry(
            pos_frame,
            textvariable=self.pos_x,
            width=60,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="0-600"
        ).pack(side="left", padx=(4, 12))

        ctk.CTkLabel(pos_frame, text="Y:", font=("Segoe UI", 11)).pack(side="left")
        ctk.CTkEntry(
            pos_frame,
            textvariable=self.pos_y,
            width=60,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="0-800"
        ).pack(side="left", padx=(4, 0))

        # Visible hint below (placeholder hidden when default value is set)
        ctk.CTkLabel(
            content,
            text="Astuce : X entre 0 et 600, Y entre 0 et 800 (points PDF)",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(0, 12))

        # Font size
        ctk.CTkLabel(
            content,
            text="Taille de police",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        size_frame = ctk.CTkFrame(content, fg_color="transparent")
        size_frame.pack(fill="x", pady=(0, 12))

        self.font_size = ctk.IntVar(value=12)
        font_slider = ctk.CTkSlider(
            size_frame,
            from_=8,
            to=24,
            variable=self.font_size,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary
        )
        font_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.font_label = ctk.CTkLabel(
            size_frame,
            text="12pt",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=40
        )
        self.font_label.pack(side="right")

        self.font_size.trace_add("write", lambda *_: self.font_label.configure(
            text=f"{self.font_size.get()}pt"
        ))

        # Color
        ctk.CTkLabel(
            content,
            text="Couleur",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        color_frame = ctk.CTkFrame(content, fg_color="transparent")
        color_frame.pack(fill="x", pady=(0, 12))

        self.annotation_color = ctk.StringVar(value="#FFFF00")
        self.color_buttons = {}

        colors = ["#FFFF00", "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]
        for color in colors:
            btn = ctk.CTkButton(
                color_frame,
                text="",
                width=30,
                height=30,
                fg_color=color,
                hover_color=color,
                corner_radius=4,
                border_width=3,
                border_color=color,
                command=lambda c=color: self._select_color(c)
            )
            btn.pack(side="left", padx=2)
            self.color_buttons[color] = btn

        # Highlight default selection
        self.color_buttons["#FFFF00"].configure(border_color=self.colors.text_primary)

        # Opacity
        ctk.CTkLabel(
            content,
            text="Opacite",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        opacity_frame = ctk.CTkFrame(content, fg_color="transparent")
        opacity_frame.pack(fill="x", pady=(0, 12))

        self.opacity = ctk.DoubleVar(value=0.8)
        opacity_slider = ctk.CTkSlider(
            opacity_frame,
            from_=0.1,
            to=1.0,
            variable=self.opacity,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary
        )
        opacity_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.opacity_label = ctk.CTkLabel(
            opacity_frame,
            text="80%",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=40
        )
        self.opacity_label.pack(side="right")

        self.opacity.trace_add("write", lambda *_: self.opacity_label.configure(
            text=f"{int(self.opacity.get() * 100)}%"
        ))

        # Pages
        ctk.CTkLabel(
            content,
            text="Pages",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.pages = ctk.StringVar(value="1")
        ctk.CTkEntry(
            content,
            textvariable=self.pages,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: 1,3,5-10 ou 'all'"
        ).pack(fill="x")

        # Visible hint (placeholder is hidden when default value is present)
        ctk.CTkLabel(
            content,
            text="Syntaxe : '1', '1,3,5', '1-10', ou 'all' pour toutes",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(4, 0))

    def _on_annot_focus_in(self, event=None):
        """Clear placeholder on focus."""
        if self._annot_placeholder_active:
            self.annotation_text.delete("1.0", "end")
            self.annotation_text.configure(text_color=self.colors.text_primary)
            self._annot_placeholder_active = False

    def _on_annot_focus_out(self, event=None):
        """Restore placeholder if empty."""
        if not self.annotation_text.get("1.0", "end").strip():
            self.annotation_text.insert("1.0", self._annot_placeholder)
            self.annotation_text.configure(text_color=self.colors.text_muted)
            self._annot_placeholder_active = True

    def _select_color(self, color: str):
        """Select annotation color."""
        for c, btn in self.color_buttons.items():
            btn.configure(border_color=self.colors.text_primary if c == color else c)
        self.annotation_color.set(color)

    def _create_actions(self):
        """Create action buttons."""
        action_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        action_frame.pack(fill="x")

        # Run button
        self.run_btn = ctk.CTkButton(
            action_frame,
            text="Annoter les PDFs",
            height=48,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            font=("Segoe UI", 14, "bold"),
            state="disabled",
            command=self._run_annotation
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
        else:
            self.run_btn.configure(state="disabled")

        self.log_info(f"{len(files)} fichier(s) selectionne(s)")

    def _parse_pages(self, pages_str: str) -> List[int]:
        """Parse page string to list."""
        if pages_str.lower() == "all" or not pages_str:
            return []  # Empty means all

        pages = []
        parts = pages_str.replace(" ", "").split(",")

        for part in parts:
            if "-" in part:
                start, end = part.split("-")
                pages.extend(range(int(start) - 1, int(end)))
            else:
                pages.append(int(part) - 1)

        return pages

    def _run_annotation(self):
        """Run annotation operation."""
        if not self.files:
            return

        text = self.annotation_text.get("1.0", "end").strip()
        if not text or self._annot_placeholder_active:
            self.log_warning("Aucun texte d'annotation defini")
            return

        self.run_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)

        self.start_processing(
            self._execute_annotation,
            text=text
        )

    def _execute_annotation(self, text: str,
                            progress_callback=None,
                            is_cancelled=None):
        """Execute annotation in background.

        For ``pages=all`` we delegate to ``PDFAnnotator.add_annotation_to_pages``
        which opens the PDF exactly once (enumerating the full page range inside
        its own document handle) instead of the old pattern where the UI first
        opened the file to count pages and the backend then reopened it to
        perform the write.
        """
        results = []
        total = len(self.files)

        # Style shared by every annotation created in this run.
        # Snapshot all Tk variables here, in the worker thread entry, to avoid
        # touching them once background iteration begins.
        style = AnnotationStyle(
            color=self.annotation_color.get(),
            opacity=self.opacity.get(),
            font_size=self.font_size.get(),
        )

        x = self.pos_x.get()
        y = self.pos_y.get()
        requested_pages = self._parse_pages(self.pages.get())
        # None => "all" (backend will resolve via its own fitz.Document)
        pages_arg = requested_pages if requested_pages else None

        for i, file_path in enumerate(self.files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).stem

            if progress_callback:
                progress_callback(
                    (i + 1) / total * 100,
                    f"Annotation de {base_name}"
                )

            parent_dir = Path(file_path).parent
            output_path = os.path.join(parent_dir, f"{base_name}_annotated.pdf")

            result = self.annotator.add_annotation_to_pages(
                input_path=file_path,
                output_path=output_path,
                text=text,
                x=x,
                y=y,
                pages=pages_arg,
                annotation_type=AnnotationType.TEXT,
                style=style,
                progress_callback=None,
                is_cancelled=is_cancelled,
            )
            results.append(result)

        return results

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI."""
        self.progress_bar.set(progress / 100)
        self.progress_label.configure(text=message)

    def _handle_complete(self, result):
        """Handle annotation complete."""
        self.run_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.progress_bar.set(1)

        data = getattr(result, "result", None)
        if data:
            success_count = sum(1 for r in data if r and r.success)
            total_annotations = sum(
                getattr(r, "annotations_added", 0) for r in data if r and r.success
            )
            self.progress_label.configure(
                text=f"Termine - {success_count} fichier(s), {total_annotations} annotation(s)"
            )
            self.log_success(
                f"Annotation terminee: {success_count} fichier(s), {total_annotations} annotation(s)"
            )

            # Report failures, if any
            failures = [r for r in data if r and not r.success]
            for failure in failures:
                self.log_error(
                    f"Echec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}"
                )
        else:
            self.progress_label.configure(text="Termine")
            self.log_success("Annotation terminee")

    def _get_workflow_steps(self) -> List[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> List[OptionDefinition]:
        """Get options."""
        return []
