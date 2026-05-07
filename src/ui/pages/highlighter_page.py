"""
Highlighter page for PDF Tools Pro.
Highlight words/expressions in PDFs.
"""

import os
from pathlib import Path

import customtkinter as ctk

from ...modules.highlighter import (
    COLOR_DISPLAY_NAMES,
    COLOR_PALETTES,
    HighlightWord,
    PDFHighlighter,
)
from ..components.options_panel import OptionDefinition
from ..components.workflow import WorkflowStep
from .base_page import BasePage

# Build the palette consumed by the row dropdown directly from the
# backend's catalog. This keeps the UI in sync with the master list
# and removes a place where a new color could be forgotten.
COLOR_PALETTE: dict[str, str] = {display: COLOR_PALETTES[key] for display, key in COLOR_DISPLAY_NAMES.items()}


class WordHighlightRow(ctk.CTkFrame):
    """Row for word/color pair entry."""

    def __init__(self, master, on_delete=None, **kwargs):
        """Initialize row."""
        super().__init__(master, fg_color="transparent", **kwargs)

        self.on_delete = on_delete
        self._create_widgets()

    def _create_widgets(self):
        """Create row widgets."""
        # Word entry
        self.word_var = ctk.StringVar()
        self.word_entry = ctk.CTkEntry(
            self,
            textvariable=self.word_var,
            placeholder_text="ex: resultat, conclusion, p<0.05",
            width=200,
            height=36,
            font=("Segoe UI", 11),
        )
        self.word_entry.pack(side="left", padx=(0, 8))

        # Color dropdown
        self.color_var = ctk.StringVar(value="Jaune")
        self.color_menu = ctk.CTkOptionMenu(
            self,
            values=list(COLOR_PALETTE.keys()),
            variable=self.color_var,
            width=120,
            height=36,
            font=("Segoe UI", 11),
            command=self._update_preview,
        )
        self.color_menu.pack(side="left", padx=(0, 8))

        # Color preview
        self.color_preview = ctk.CTkFrame(self, width=36, height=36, fg_color=COLOR_PALETTE["Jaune"], corner_radius=6)
        self.color_preview.pack(side="left", padx=(0, 8))

        # Delete button -- "danger" style sourced from the active theme.
        from ..theme import ThemeManager

        _tm = ThemeManager()
        delete_btn = ctk.CTkButton(
            self,
            text="X",
            width=36,
            height=36,
            fg_color=_tm.get("error"),
            hover_color=_tm.get("error"),
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            command=self._on_delete,
        )
        delete_btn.pack(side="left")

    def _update_preview(self, color_name: str):
        """Update color preview."""
        color = COLOR_PALETTE.get(color_name, "#FFFF00")
        self.color_preview.configure(fg_color=color)

    def _on_delete(self):
        """Handle delete."""
        if self.on_delete:
            self.on_delete(self)

    def get_data(self) -> tuple[str, str]:
        """Get word and color."""
        word = self.word_var.get().strip()
        color = COLOR_PALETTE.get(self.color_var.get(), "#FFFF00")
        return word, color


class HighlighterPage(BasePage):
    """Page for highlighting words in PDFs."""

    def __init__(self, master, **kwargs):
        """Initialize highlighter page."""
        self.highlighter = PDFHighlighter()
        self.files: list[str] = []
        self.word_rows: list[WordHighlightRow] = []

        super().__init__(master, **kwargs)
        self.module_name = "Highlighter"
        self.title = "Surlignage PDF"
        self.description = "Surligner des mots automatiquement"

    def on_show(self) -> None:
        """Bind the shared destination panel each time the page is shown."""
        super().on_show()
        self.publish_actions(
            run_label="Surligner les PDFs",
            on_run=self._run_highlighting,
            run_enabled=bool(self.files),
        )

    def _create_widgets(self):
        """Create highlighter page widgets."""
        # Left panel: Files + Words
        # Files panel
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Words panel
        self._create_words_panel()

        # Right panel: Options + Actions
        self._create_options()
        self._create_actions()

    def _create_words_panel(self):
        """Create words configuration panel."""
        words_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        words_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(words_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header, text="Mots a surligner", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        ).pack(side="left")

        # Add word button
        add_btn = ctk.CTkButton(
            header,
            text="+ Ajouter",
            width=90,
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 12),
            command=self._add_word_row,
        )
        add_btn.pack(side="right")

        # Words container
        self.words_container = ctk.CTkScrollableFrame(words_frame, fg_color="transparent", height=150)
        self.words_container.pack(fill="x", padx=12, pady=(0, 12))

        # Add initial row
        self._add_word_row()

    def _add_word_row(self):
        """Add a new word row."""
        row = WordHighlightRow(self.words_container, on_delete=self._remove_word_row)
        row.pack(fill="x", pady=4)
        self.word_rows.append(row)

    def _remove_word_row(self, row: WordHighlightRow):
        """Remove a word row."""
        if len(self.word_rows) > 1:
            row.destroy()
            self.word_rows.remove(row)

    def _create_options(self):
        """Create options panel."""
        # Scrollable: see annotator_page rationale.
        options_frame = ctk.CTkScrollableFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        options_frame.pack(fill="x", pady=(0, 15))

        # Header
        header = ctk.CTkFrame(options_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(header, text="Options", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary).pack(
            side="left"
        )

        # Options content
        content = ctk.CTkFrame(options_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        # Case sensitive
        self.case_sensitive = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Sensible a la casse",
            variable=self.case_sensitive,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Whole word
        self.whole_word = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Mots entiers uniquement",
            variable=self.whole_word,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Output suffix
        ctk.CTkLabel(
            content, text="Suffixe du fichier de sortie", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.output_suffix = ctk.StringVar(value="_highlighted")
        ctk.CTkEntry(
            content,
            textvariable=self.output_suffix,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Segoe UI", 11),
            width=150,
            placeholder_text="ex: _highlighted, _surlig",
        ).pack(anchor="w", pady=(0, 2))

        ctk.CTkLabel(
            content,
            text="Suffixe ajoute au nom : document.pdf -> document_highlighted.pdf",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(0, 12))

        # Output directory
        ctk.CTkLabel(
            content, text="Dossier de sortie", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        out_frame = ctk.CTkFrame(content, fg_color="transparent")
        out_frame.pack(fill="x")

        self.output_dir = ctk.StringVar(value="")
        self.output_entry = ctk.CTkEntry(
            out_frame,
            textvariable=self.output_dir,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Segoe UI", 11),
            placeholder_text="Meme dossier que l'original",
        )
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            out_frame,
            text="...",
            width=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            command=self._browse_output,
        )
        browse_btn.pack(side="right")

    def _create_actions(self):
        """Create action buttons."""
        action_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        action_frame.pack(fill="x")

        # Run button
        self.run_btn = ctk.CTkButton(
            action_frame,
            text="Surligner les PDFs",
            height=48,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 14, "bold"),
            state="disabled",
            command=self._run_highlighting,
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
            command=self.cancel_processing,
        )
        self.cancel_btn.pack(fill="x")

        # Progress
        self.progress_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.progress_frame.pack(fill="x", pady=(15, 0))

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame, fg_color=self.colors.bg_light, progress_color=self.colors.primary, height=8
        )
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            self.progress_frame, text="", font=("Segoe UI", 11), text_color=self.colors.text_muted
        )
        self.progress_label.pack(pady=(4, 0))

    def _browse_output(self):
        """Browse for output directory."""
        from tkinter import filedialog

        path = filedialog.askdirectory(title="Dossier de sortie")
        if path:
            self.output_dir.set(path)

    def _on_files_changed(self, files: list[str]):
        """Handle files changed."""
        self.files = files

        if files:
            self.run_btn.configure(state="normal")
        else:
            self.run_btn.configure(state="disabled")

        self.log_info(f"{len(files)} fichier(s) selectionne(s)")

    def _get_words_and_colors(self) -> list[tuple[str, str]]:
        """Get words and colors from UI."""
        words_colors = []
        for row in self.word_rows:
            word, color = row.get_data()
            if word:
                words_colors.append((word, color))
        return words_colors

    def _run_highlighting(self):
        """Run highlighting operation."""
        if not self.files:
            return

        words_colors = self._get_words_and_colors()
        if not words_colors:
            self.log_warning("Aucun mot à surligner défini")
            return

        # Snapshot the destination dir on the UI thread (the worker
        # cannot read Tk vars). ``None`` means "save next to source"
        # (the destination_panel's "save in origin folder" switch).
        dest_dir = (
            self.destination_panel.get_output_dir()
            if self.destination_panel is not None
            else (self.output_dir.get().strip() or None)
        )

        self.run_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)

        self.start_processing(
            self._execute_highlighting,
            words_colors=words_colors,
            output_dir=dest_dir,
        )

    def _execute_highlighting(
        self,
        words_colors: list[tuple[str, str]],
        output_dir: str | None = None,
        progress_callback=None,
        is_cancelled=None,
    ):
        """Execute highlighting in background.

        Args:
            output_dir: snapshot of the user-chosen output dir, or
                ``None`` to write each result next to its source file
                (``Path(input).parent``).
        """
        results = []
        total = len(self.files)
        suffix = self.output_suffix.get() or "_highlighted"

        case_sensitive = self.case_sensitive.get()
        whole_word = self.whole_word.get()

        # Convert UI tuples to HighlightWord instances. The backend performs
        # TRUE word-boundary matching when whole_word=True (via PyMuPDF's
        # get_text("words") layout + punctuation stripping) — no string
        # approximation at the UI layer.
        highlight_words: list[HighlightWord] = [
            HighlightWord(
                word=word,
                color=color,
                case_sensitive=case_sensitive,
                whole_word=whole_word,
            )
            for word, color in words_colors
            if word
        ]

        if not highlight_words:
            return results

        for i, file_path in enumerate(self.files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).stem

            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Traitement de {base_name}")

            # Determine output path
            if output_dir:
                output_path = os.path.join(output_dir, f"{base_name}{suffix}.pdf")
            else:
                parent_dir = Path(file_path).parent
                output_path = os.path.join(parent_dir, f"{base_name}{suffix}.pdf")

            # Process file (backend signature: highlight_words(input, output, words, progress_cb, is_cancelled))
            result = self.highlighter.highlight_words(
                file_path,
                output_path,
                highlight_words,
                is_cancelled=is_cancelled,
            )
            results.append(result)

        return results

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI."""
        self.progress_bar.set(progress / 100)
        self.progress_label.configure(text=message)

    def _handle_complete(self, result):
        """Handle highlighting complete."""
        self.run_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.progress_bar.set(1)

        data = getattr(result, "result", None)
        if data:
            success_count = sum(1 for r in data if r and r.success)
            # HighlightResult exposes the counter as `total_highlights`, not `highlight_count`
            total_highlights = sum(getattr(r, "total_highlights", 0) for r in data if r and r.success)
            self.progress_label.configure(
                text=f"Termine - {total_highlights} occurrence(s) surlignee(s) dans {success_count} fichier(s)"
            )
            self.log_success(f"Surlignage termine: {total_highlights} occurrences")

            # Report failures, if any
            failures = [r for r in data if r and not r.success]
            for failure in failures:
                self.log_error(f"Echec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}")
        else:
            self.progress_label.configure(text="Termine")
            self.log_success("Surlignage termine")

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []
