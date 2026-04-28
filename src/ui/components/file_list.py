"""
File list panel component for PDF Tools Pro.
Manages file selection and display.
"""

import customtkinter as ctk
from typing import List, Optional, Callable
from pathlib import Path
import os

from ..theme import Theme
from ...utils.file_utils import FileUtils


class FileListPanel(ctk.CTkFrame):
    """Panel for displaying and managing file list."""

    def __init__(self, master,
                 on_files_changed: Optional[Callable[[List[str]], None]] = None,
                 accept_folders: bool = True,
                 **kwargs):
        """Initialize file list panel."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(
            master,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            **kwargs
        )

        self.files: List[str] = []
        self.on_files_changed = on_files_changed
        self.accept_folders = accept_folders

        self._create_widgets()

    def _create_widgets(self):
        """Create file list widgets."""
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        # Title
        title = ctk.CTkLabel(
            header,
            text="📁 Fichiers",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # File count
        self.count_label = ctk.CTkLabel(
            header,
            text="0 fichiers",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted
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
            font=("Segoe UI", 12),
            command=self._add_files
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
                command=self._add_folder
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
            command=self.clear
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
            command=self._remove_selected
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
            command=self._toggle_select_all
        )
        self.select_all_btn.pack(side="right", padx=8)

        # File list
        self.file_listbox_frame = ctk.CTkFrame(self, fg_color=self.colors.bg_dark, corner_radius=8)
        self.file_listbox_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Using a scrollable frame for the file list
        self.file_list = ctk.CTkScrollableFrame(
            self.file_listbox_frame,
            fg_color="transparent"
        )
        self.file_list.pack(fill="both", expand=True, padx=4, pady=4)

        self.file_items: dict = {}
        self.selected_files: set = set()

        # Empty state label
        self.empty_label = ctk.CTkLabel(
            self.file_list,
            text="Glissez-déposez des fichiers ici\nou utilisez les boutons ci-dessus",
            font=("Segoe UI", 12),
            text_color=self.colors.text_muted,
            justify="center"
        )
        self.empty_label.pack(expand=True, pady=40)

        # Enable drag and drop
        self._setup_drag_drop()

    def _setup_drag_drop(self):
        """Setup drag and drop functionality."""
        # Note: Full drag-drop requires tkinterdnd2 which may not be available
        # This is a placeholder for the visual feedback
        pass

    def _add_files(self):
        """Add files via dialog."""
        from tkinter import filedialog

        files = filedialog.askopenfilenames(
            title="Sélectionner des fichiers PDF",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )

        if files:
            self.add_files(list(files))

    def _add_folder(self):
        """Add folder via dialog."""
        from tkinter import filedialog

        folder = filedialog.askdirectory(title="Sélectionner un dossier")

        if folder:
            pdf_files = FileUtils.get_pdf_files(folder)
            if pdf_files:
                self.add_files(pdf_files)

    def _remove_selected(self):
        """Remove selected files."""
        if self.selected_files:
            self.remove_files(list(self.selected_files))

    def add_files(self, files: List[str]):
        """Add files to the list."""
        # Hide empty label if showing
        self.empty_label.pack_forget()

        for file_path in files:
            if file_path not in self.files and os.path.exists(file_path):
                self.files.append(file_path)
                self._add_file_item(file_path)

        self._update_count()

        if self.on_files_changed:
            self.on_files_changed(self.files)

    def _add_file_item(self, file_path: str):
        """Add file item widget."""
        item = ctk.CTkFrame(
            self.file_list,
            fg_color=self.colors.surface,
            corner_radius=6,
            height=40
        )
        item.pack(fill="x", pady=2)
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
            command=lambda p=file_path: self._on_item_select(p)
        )
        checkbox.pack(side="left", padx=8)

        # File icon
        icon = ctk.CTkLabel(
            item,
            text="📄",
            font=("Segoe UI", 14),
            width=24
        )
        icon.pack(side="left")

        # File name
        name = Path(file_path).name
        name_label = ctk.CTkLabel(
            item,
            text=name,
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
            anchor="w"
        )
        name_label.pack(side="left", fill="x", expand=True, padx=8)

        # File size
        size = FileUtils.format_size(os.path.getsize(file_path))
        size_label = ctk.CTkLabel(
            item,
            text=size,
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            width=70
        )
        size_label.pack(side="right", padx=8)

        self.file_items[file_path] = {
            "frame": item,
            "checkbox": checkbox,
            "var": var
        }

    def _on_item_select(self, file_path: str):
        """Handle item selection."""
        if file_path in self.file_items:
            var = self.file_items[file_path]["var"]
            if var.get():
                self.selected_files.add(file_path)
            else:
                self.selected_files.discard(file_path)

    def remove_files(self, files: List[str]):
        """Remove files from the list."""
        for file_path in files:
            if file_path in self.files:
                self.files.remove(file_path)

            if file_path in self.file_items:
                self.file_items[file_path]["frame"].destroy()
                del self.file_items[file_path]

            self.selected_files.discard(file_path)

        self._update_count()

        # Show empty label if no files
        if not self.files:
            self.empty_label.pack(expand=True, pady=40)

        if self.on_files_changed:
            self.on_files_changed(self.files)

    def clear(self):
        """Clear all files."""
        for item in self.file_items.values():
            item["frame"].destroy()

        self.files.clear()
        self.file_items.clear()
        self.selected_files.clear()

        self._update_count()
        self.empty_label.pack(expand=True, pady=40)

        if self.on_files_changed:
            self.on_files_changed(self.files)

    def _update_count(self):
        """Update file count label."""
        count = len(self.files)
        text = f"{count} fichier{'s' if count != 1 else ''}"
        self.count_label.configure(text=text)

    def get_files(self) -> List[str]:
        """Get list of files."""
        return self.files.copy()

    def _toggle_select_all(self):
        """Toggle between select all and deselect all."""
        if self._all_selected:
            self.deselect_all()
        else:
            self.select_all()

    def select_all(self):
        """Select all files."""
        for file_path, item in self.file_items.items():
            item["var"].set(True)
            self.selected_files.add(file_path)
        self._all_selected = True
        self.select_all_btn.configure(text="☐ Aucun")

    def deselect_all(self):
        """Deselect all files."""
        for item in self.file_items.values():
            item["var"].set(False)
        self.selected_files.clear()
        self._all_selected = False
        self.select_all_btn.configure(text="☑ Tout")
