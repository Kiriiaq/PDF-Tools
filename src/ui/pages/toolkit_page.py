"""
Toolkit page for PDF Tools Pro.
Comprehensive PDF operations interface.
"""

import customtkinter as ctk
from typing import Optional, List, Callable
import os
from pathlib import Path

from .base_page import BasePage
from ..theme import Theme
from ..components.file_list import FileListPanel
from ..components.workflow import WorkflowStep, StepStatus
from ..components.options_panel import OptionDefinition
from ..components.tooltip import ToolTip
from ..components.page_reorder import PageReorderPanel
from ...core.logger import LogLevel
from ...modules.toolkit import PDFToolkit, OperationType
from ...core.pdf_engine import CompressionLevel, ImageFormat


class ToolkitPage(BasePage):
    """Page for comprehensive PDF toolkit operations."""

    def __init__(self, master, **kwargs):
        """Initialize toolkit page."""
        self.toolkit = PDFToolkit()
        self.current_operation: Optional[OperationType] = None
        self.files: List[str] = []
        # IMAGES_TO_PDF consumes images (not PDFs), so it has its own file list
        # that is independent of ``self.files`` (the PDF FileListPanel). See
        # ``_create_images_to_pdf_options`` for the dedicated selector.
        self.image_files: List[str] = []
        # REORDER uses an interactive drag-and-drop widget whose canonical
        # state is kept in this reference (None until the user selects the op).
        self.reorder_widget: Optional[PageReorderPanel] = None

        super().__init__(master, **kwargs)
        self.module_name = "Toolkit"
        self.title = "Boite a outils PDF"
        self.description = "Operations PDF avancees"

    def _create_widgets(self):
        """Create toolkit page widgets."""
        # Left: File selection + Operation cards
        # Files panel
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Operations grid
        self._create_operations_grid()

        # Right: Options + Action
        self._create_right_panel()

    def _create_operations_grid(self):
        """Create operations selection grid."""
        ops_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border
        )
        ops_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(ops_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        title = ctk.CTkLabel(
            header,
            text="Operations",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # Operations by category
        self.operations = {
            "Organiser": [
                ("merge", "Fusionner", "Combiner plusieurs PDFs en un seul"),
                ("split", "Diviser", "Separer un PDF en plusieurs fichiers"),
                ("reorder", "Reorganiser", "Modifier l'ordre des pages"),
                ("extract_pages", "Extraire pages", "Extraire des pages specifiques"),
                ("remove_pages", "Supprimer pages", "Retirer des pages"),
                ("rotate", "Rotation", "Pivoter des pages"),
            ],
            "Optimiser": [
                ("compress", "Compresser", "Reduire la taille du fichier"),
                ("repair", "Reparer", "Tenter de reparer un PDF corrompu"),
                ("pdf_info", "Info PDF", "Analyser le contenu du PDF"),
            ],
            "Convertir": [
                ("pdf_to_images", "PDF vers images", "Convertir les pages en images"),
                ("images_to_pdf", "Images vers PDF", "Creer un PDF depuis des images"),
                ("pdf_to_word", "PDF vers Word", "Convertir en document Word"),
                ("pdf_to_pptx", "PDF vers PPT", "Convertir en presentation"),
                ("excel_to_pdf", "Excel vers PDF", "Convertir Excel en PDF"),
                ("web_to_pdf", "Web vers PDF", "Convertir une page web"),
            ],
            "Extraire": [
                ("extract_images", "Extraire images", "Extraire les images du PDF"),
                ("extract_text", "Extraire texte", "Extraire le contenu textuel"),
                ("extract_forms", "Champs formulaire", "Extraire les champs de formulaire"),
            ],
            "Securiser": [
                ("protect", "Proteger", "Ajouter un mot de passe"),
                ("unlock", "Deverrouiller", "Retirer la protection"),
                ("watermark", "Filigrane", "Ajouter un filigrane"),
                ("metadata", "Metadonnees", "Modifier les informations"),
            ]
        }

        # Category tabs
        self.category_tabs = ctk.CTkTabview(
            ops_frame,
            fg_color=self.colors.bg_dark,
            segmented_button_fg_color=self.colors.bg_light,
            segmented_button_selected_color=self.colors.primary,
            corner_radius=8,
            height=180
        )
        self.category_tabs.pack(fill="x", padx=12, pady=(0, 12))

        self.operation_buttons = {}

        for category, ops in self.operations.items():
            tab = self.category_tabs.add(category)

            # Grid of operation buttons
            for i, (op_id, op_name, op_desc) in enumerate(ops):
                row = i // 3
                col = i % 3

                btn = ctk.CTkButton(
                    tab,
                    text=op_name,
                    width=130,
                    height=50,
                    fg_color=self.colors.surface,
                    hover_color=self.colors.surface_hover,
                    border_width=1,
                    border_color=self.colors.border,
                    font=("Segoe UI", 12),
                    command=lambda oid=op_id: self._select_operation(oid)
                )
                btn.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")

                ToolTip(btn, op_desc)
                self.operation_buttons[op_id] = btn

            # Configure grid
            for c in range(3):
                tab.grid_columnconfigure(c, weight=1)

    def _create_right_panel(self):
        """Create right panel with options and actions."""
        # Selected operation info
        self.op_info_frame = ctk.CTkFrame(
            self.right_panel,
            fg_color=self.colors.surface,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border
        )
        self.op_info_frame.pack(fill="x", pady=(0, 15))

        self.op_title = ctk.CTkLabel(
            self.op_info_frame,
            text="Selectionnez une operation",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors.text_primary
        )
        self.op_title.pack(padx=16, pady=(16, 4))

        self.op_desc = ctk.CTkLabel(
            self.op_info_frame,
            text="Choisissez une operation dans la grille",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
            wraplength=350
        )
        self.op_desc.pack(padx=16, pady=(0, 16))

        # Dynamic options frame
        self.options_frame = ctk.CTkScrollableFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
            label_text="Options",
            label_font=("Segoe UI", 13, "bold"),
            label_fg_color=self.colors.surface
        )
        self.options_frame.pack(fill="both", expand=True, pady=(0, 15))

        # Output options
        self._create_output_options()

        # Action buttons
        action_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        action_frame.pack(fill="x")

        self.run_btn = ctk.CTkButton(
            action_frame,
            text="Executer",
            height=48,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            font=("Segoe UI", 14, "bold"),
            state="disabled",
            command=self._run_operation
        )
        self.run_btn.pack(fill="x", pady=(0, 8))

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

    def _create_output_options(self):
        """Create output configuration options."""
        # Output directory
        out_frame = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        out_frame.pack(fill="x", padx=8, pady=8)

        ctk.CTkLabel(
            out_frame,
            text="Dossier de sortie",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w")

        out_entry_frame = ctk.CTkFrame(out_frame, fg_color="transparent")
        out_entry_frame.pack(fill="x", pady=4)

        self.output_dir = ctk.StringVar(value=os.path.expanduser("~/Desktop"))
        self.output_entry = ctk.CTkEntry(
            out_entry_frame,
            textvariable=self.output_dir,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Segoe UI", 11),
            placeholder_text="Selectionnez ou saisissez un chemin..."
        )
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            out_entry_frame,
            text="...",
            width=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            command=self._browse_output
        )
        browse_btn.pack(side="right")

        # Operation-specific options container
        self.specific_options_frame = ctk.CTkFrame(
            self.options_frame,
            fg_color="transparent"
        )
        self.specific_options_frame.pack(fill="both", expand=True, padx=8, pady=8)

    def _browse_output(self):
        """Browse for output directory."""
        from tkinter import filedialog
        path = filedialog.askdirectory(title="Dossier de sortie")
        if path:
            self.output_dir.set(path)

    def _select_operation(self, op_id: str):
        """Select an operation."""
        # Update button states
        for bid, btn in self.operation_buttons.items():
            if bid == op_id:
                btn.configure(
                    fg_color=self.colors.primary,
                    border_color=self.colors.primary
                )
            else:
                btn.configure(
                    fg_color=self.colors.surface,
                    border_color=self.colors.border
                )

        # Map operation
        op_map = {
            "merge": OperationType.MERGE,
            "split": OperationType.SPLIT,
            "compress": OperationType.COMPRESS,
            "extract_pages": OperationType.EXTRACT_PAGES,
            "extract_images": OperationType.EXTRACT_IMAGES,
            "extract_text": OperationType.EXTRACT_TEXT,
            "rotate": OperationType.ROTATE,
            "protect": OperationType.PROTECT,
            "unlock": OperationType.UNLOCK,
            "watermark": OperationType.WATERMARK,
            "metadata": OperationType.METADATA,
            "repair": OperationType.REPAIR,
            "pdf_to_images": OperationType.PDF_TO_IMAGES,
            "images_to_pdf": OperationType.IMAGES_TO_PDF,
            "reorder": OperationType.REORDER,
            "remove_pages": OperationType.REMOVE_PAGES,
            "pdf_to_word": OperationType.PDF_TO_WORD,
            "pdf_to_pptx": OperationType.PDF_TO_PPTX,
            "excel_to_pdf": OperationType.EXCEL_TO_PDF,
            "web_to_pdf": OperationType.WEB_TO_PDF,
            "extract_forms": OperationType.EXTRACT_FORM_FIELDS,
            "pdf_info": OperationType.PDF_INFO
        }

        self.current_operation = op_map.get(op_id)

        # Update info
        op_info = self._get_operation_info(op_id)
        self.op_title.configure(text=op_info["title"])
        self.op_desc.configure(text=op_info["desc"])

        # Update options
        self._update_operation_options(op_id)

        # Enable run button based on the per-operation input requirement:
        # IMAGES_TO_PDF needs images (not PDFs); everything else needs a PDF list.
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            self.run_btn.configure(state="normal" if self.image_files else "disabled")
        elif self.files:
            self.run_btn.configure(state="normal")
        else:
            self.run_btn.configure(state="disabled")

        self.log_info(f"Operation selectionnee: {op_info['title']}")

    def _get_operation_info(self, op_id: str) -> dict:
        """Get operation info."""
        info = {
            "merge": {"title": "Fusionner PDFs", "desc": "Combinez plusieurs fichiers PDF en un seul document. L'ordre est preserve."},
            "split": {"title": "Diviser PDF", "desc": "Separez un PDF en plusieurs fichiers selon le nombre de pages."},
            "compress": {"title": "Compresser PDF", "desc": "Reduisez la taille du fichier en optimisant les images et la structure."},
            "extract_pages": {"title": "Extraire pages", "desc": "Extrayez des pages specifiques pour creer un nouveau document."},
            "extract_images": {"title": "Extraire images", "desc": "Sauvegardez toutes les images contenues dans le PDF."},
            "extract_text": {"title": "Extraire texte", "desc": "Extrayez tout le contenu textuel vers un fichier."},
            "rotate": {"title": "Rotation pages", "desc": "Pivotez les pages de 90, 180 ou 270 degres."},
            "protect": {"title": "Proteger PDF", "desc": "Ajoutez un mot de passe pour securiser le document."},
            "unlock": {"title": "Deverrouiller PDF", "desc": "Retirez la protection par mot de passe (si vous connaissez le mot de passe)."},
            "watermark": {"title": "Filigrane", "desc": "Ajoutez un texte ou une image en filigrane sur toutes les pages."},
            "metadata": {"title": "Metadonnees", "desc": "Modifiez le titre, l'auteur, le sujet et les mots-cles."},
            "repair": {"title": "Reparer PDF", "desc": "Tentez de reparer un fichier PDF corrompu."},
            "pdf_to_images": {"title": "PDF vers images", "desc": "Convertissez chaque page en image PNG ou JPEG."},
            "images_to_pdf": {"title": "Images vers PDF", "desc": "Creez un PDF a partir d'une collection d'images."},
            "reorder": {"title": "Reorganiser", "desc": "Modifiez l'ordre des pages dans le document."},
            "remove_pages": {"title": "Supprimer pages", "desc": "Retirez des pages specifiques du document."},
            "pdf_to_word": {"title": "PDF vers Word", "desc": "Convertissez le PDF en document Word editable."},
            "pdf_to_pptx": {"title": "PDF vers PowerPoint", "desc": "Convertissez chaque page en diapositive PowerPoint."},
            "excel_to_pdf": {"title": "Excel vers PDF", "desc": "Convertissez un fichier Excel en document PDF."},
            "web_to_pdf": {"title": "Web vers PDF", "desc": "Capturez une page web et convertissez-la en PDF."},
            "extract_forms": {"title": "Champs formulaire", "desc": "Extrayez tous les champs de formulaire du PDF."},
            "pdf_info": {"title": "Info PDF", "desc": "Analysez et affichez les informations detaillees du PDF."}
        }
        return info.get(op_id, {"title": op_id, "desc": ""})

    def _update_operation_options(self, op_id: str):
        """Update options based on selected operation."""
        # Clear existing options
        for widget in self.specific_options_frame.winfo_children():
            widget.destroy()
        # The reorder widget lives in specific_options_frame; forget it too.
        self.reorder_widget = None

        # Add operation-specific options
        if op_id == "compress":
            self._create_compress_options()
        elif op_id == "split":
            self._create_split_options()
        elif op_id == "rotate":
            self._create_rotate_options()
        elif op_id in ("extract_pages", "remove_pages"):
            self._create_pages_options()
        elif op_id == "protect":
            self._create_protect_options()
        elif op_id == "unlock":
            self._create_unlock_options()
        elif op_id == "watermark":
            self._create_watermark_options()
        elif op_id == "metadata":
            self._create_metadata_options()
        elif op_id == "pdf_to_images":
            self._create_pdf_to_images_options()
        elif op_id == "web_to_pdf":
            self._create_web_to_pdf_options()
        elif op_id == "extract_forms":
            self._create_extract_forms_options()
        elif op_id == "pdf_info":
            self._create_pdf_info_options()
        elif op_id == "images_to_pdf":
            self._create_images_to_pdf_options()
        elif op_id == "reorder":
            self._create_reorder_options()

    def _create_compress_options(self):
        """Create compression options."""
        # Level
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Niveau de compression",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        # Use display value so the segmented button shows a selection by default
        self.compress_level = ctk.StringVar(value="Moyen")
        levels = ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["Faible", "Moyen", "Fort"],
            variable=self.compress_level,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
            selected_hover_color=self.colors.primary_hover
        )
        levels.pack(fill="x", pady=(0, 12))

        # Image quality
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Qualite des images",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        quality_frame = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        quality_frame.pack(fill="x")

        self.image_quality = ctk.IntVar(value=85)
        quality_slider = ctk.CTkSlider(
            quality_frame,
            from_=30,
            to=100,
            variable=self.image_quality,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary
        )
        quality_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.quality_label = ctk.CTkLabel(
            quality_frame,
            text="85%",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=40
        )
        self.quality_label.pack(side="right")

        self.image_quality.trace_add("write", lambda *_: self.quality_label.configure(
            text=f"{self.image_quality.get()}%"
        ))

    def _create_split_options(self):
        """Create split options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Pages par fichier",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.pages_per_file = ctk.IntVar(value=1)
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.pages_per_file,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            width=100,
            placeholder_text="ex: 1, 5, 10"
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Valeurs courantes : 1 (une page par fichier), 5, 10...",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(4, 0))

    def _create_rotate_options(self):
        """Create rotation options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Angle de rotation",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.rotation = ctk.StringVar(value="90")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["90", "180", "270"],
            variable=self.rotation,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Pages (ex: 1,3,5 ou 1-5)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.rotate_pages = ctk.StringVar(value="all")
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.rotate_pages,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="all = toutes les pages"
        ).pack(fill="x")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Syntaxe : 'all', '1,3,5' ou '1-10'",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(4, 0))

    def _create_pages_options(self):
        """Create page selection options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Pages (ex: 1,3,5-10)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.selected_pages = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.selected_pages,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: 1,3,5-10"
        ).pack(fill="x")

    def _create_protect_options(self):
        """Create protection options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Mot de passe utilisateur",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.user_password = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.user_password,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            show="*",
            placeholder_text="Mot de passe requis"
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Mot de passe proprietaire (optionnel)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.owner_password = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.owner_password,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            show="*",
            placeholder_text="Laisser vide si non requis"
        ).pack(fill="x")

    def _create_unlock_options(self):
        """Create unlock options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Mot de passe actuel",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.current_password = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.current_password,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            show="*",
            placeholder_text="Saisissez le mot de passe"
        ).pack(fill="x")

    def _create_watermark_options(self):
        """Create watermark options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Texte du filigrane",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.watermark_text = ctk.StringVar(value="CONFIDENTIEL")
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.watermark_text,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: CONFIDENTIEL, BROUILLON"
        ).pack(fill="x", pady=(0, 2))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Exemples : CONFIDENTIEL, BROUILLON, COPIE",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Opacite",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.watermark_opacity = ctk.DoubleVar(value=0.3)
        ctk.CTkSlider(
            self.specific_options_frame,
            from_=0.1,
            to=1.0,
            variable=self.watermark_opacity,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary
        ).pack(fill="x")

    def _create_metadata_options(self):
        """Create metadata options."""
        fields = [
            ("Titre", "title", "ex: Mon document PDF"),
            ("Auteur", "author", "ex: Jean Dupont"),
            ("Sujet", "subject", "ex: Rapport annuel 2024"),
            ("Mots-cles", "keywords", "ex: finance, rapport, 2024")
        ]

        self.metadata_vars = {}

        for label, key, placeholder in fields:
            ctk.CTkLabel(
                self.specific_options_frame,
                text=label,
                font=("Segoe UI", 12),
                text_color=self.colors.text_primary
            ).pack(anchor="w", pady=(8, 4))

            var = ctk.StringVar()
            self.metadata_vars[key] = var

            ctk.CTkEntry(
                self.specific_options_frame,
                textvariable=var,
                fg_color=self.colors.bg_light,
                border_color=self.colors.border,
                text_color=self.colors.text_primary,
                placeholder_text=placeholder
            ).pack(fill="x")

    def _create_pdf_to_images_options(self):
        """Create PDF to images options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format de sortie",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.image_format = ctk.StringVar(value="PNG")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["PNG", "JPEG"],
            variable=self.image_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Resolution (DPI)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.dpi = ctk.IntVar(value=150)
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.dpi,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            width=100,
            placeholder_text="ex: 72, 150, 300"
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="72 = web, 150 = standard, 300 = impression haute qualite",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(4, 0))

    def _on_files_changed(self, files: List[str]):
        """Handle files changed."""
        self.files = files

        # Enable/disable run button
        # Special case: IMAGES_TO_PDF uses ``self.image_files`` instead of ``self.files``.
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            if self.image_files:
                self.run_btn.configure(state="normal")
            else:
                self.run_btn.configure(state="disabled")
        elif files and self.current_operation:
            self.run_btn.configure(state="normal")
        else:
            self.run_btn.configure(state="disabled")

        # If the reorder widget is visible, sync it with the first PDF
        if self.reorder_widget is not None and files:
            try:
                count = self.reorder_widget.load_pdf(files[0])
                if count:
                    self.log_info(f"Reorganisation: {count} page(s) chargee(s) depuis {Path(files[0]).name}")
            except Exception as exc:
                self.log_error(f"Impossible de charger les pages: {exc}")

        self.log_info(f"{len(files)} fichier(s) selectionne(s)")

    def _run_operation(self):
        """Run the selected operation."""
        if not self.current_operation:
            return

        # Per-operation input check
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            if not self.image_files:
                self.log_warning("Aucune image selectionnee")
                return
        elif not self.files:
            return

        self.run_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Demarrage...")

        output_dir = self.output_dir.get()

        # Snapshot interactive widget state in the UI thread before the
        # worker starts (Tk widgets cannot be safely read from a thread).
        reorder_snapshot: Optional[List[int]] = None
        if (self.current_operation == OperationType.REORDER
                and self.reorder_widget is not None):
            reorder_snapshot = self.reorder_widget.get_new_order()

        # Start operation in background
        self.start_processing(
            self._execute_operation,
            output_dir=output_dir,
            reorder_snapshot=reorder_snapshot,
        )

    def _execute_operation(self, output_dir: str,
                           reorder_snapshot: Optional[List[int]] = None,
                           progress_callback=None,
                           is_cancelled=None):
        """Execute the operation in background thread.

        Args:
            output_dir: destination directory for generated files.
            reorder_snapshot: for REORDER, the user-chosen page order captured
                on the UI thread before this worker started. ``None`` for every
                other operation.
        """
        from pathlib import Path
        import os

        os.makedirs(output_dir, exist_ok=True)
        results = []

        # IMAGES_TO_PDF is a single operation whose input is ``self.image_files``.
        # Handle it up-front so we don't iterate over ``self.files`` (which may
        # legitimately be empty for this op).
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            if progress_callback:
                progress_callback(10.0, "Creation du PDF a partir des images...")
            output_path = os.path.join(output_dir, "images.pdf")
            try:
                result = self.toolkit.images_to_pdf(list(self.image_files), output_path)
                results.append(result)
            except Exception as exc:
                self.log_error(f"Erreur images->PDF: {exc}")
            if progress_callback:
                progress_callback(100.0, "Termine")
            return results

        total = len(self.files)

        for i, file_path in enumerate(self.files):
            if is_cancelled and is_cancelled():
                break

            if progress_callback:
                progress_callback(
                    (i + 1) / total * 100,
                    f"Traitement de {Path(file_path).name}"
                )

            base_name = Path(file_path).stem

            try:
                if self.current_operation == OperationType.COMPRESS:
                    level_map = {"Faible": CompressionLevel.LOW,
                                 "Moyen": CompressionLevel.MEDIUM,
                                 "Fort": CompressionLevel.HIGH}
                    level = level_map.get(self.compress_level.get(), CompressionLevel.MEDIUM)
                    output_path = os.path.join(output_dir, f"{base_name}_compressed.pdf")
                    result = self.toolkit.compress_pdf(
                        file_path, output_path,
                        level=level,
                        image_quality=self.image_quality.get()
                    )

                elif self.current_operation == OperationType.MERGE:
                    output_path = os.path.join(output_dir, "merged.pdf")
                    result = self.toolkit.merge_pdfs(self.files, output_path)
                    results.append(result)
                    break  # Merge is a single operation

                elif self.current_operation == OperationType.SPLIT:
                    result = self.toolkit.split_pdf(
                        file_path, output_dir,
                        pages_per_file=self.pages_per_file.get()
                    )

                elif self.current_operation == OperationType.PDF_TO_IMAGES:
                    fmt = ImageFormat.PNG if self.image_format.get() == "PNG" else ImageFormat.JPEG
                    result = self.toolkit.pdf_to_images(
                        file_path, output_dir,
                        format=fmt,
                        dpi=self.dpi.get()
                    )

                elif self.current_operation == OperationType.EXTRACT_TEXT:
                    output_path = os.path.join(output_dir, f"{base_name}.txt")
                    result = self.toolkit.extract_text(file_path, output_path)

                elif self.current_operation == OperationType.EXTRACT_IMAGES:
                    result = self.toolkit.extract_images(file_path, output_dir)

                elif self.current_operation == OperationType.REPAIR:
                    output_path = os.path.join(output_dir, f"{base_name}_repaired.pdf")
                    result = self.toolkit.repair_pdf(file_path, output_path)

                elif self.current_operation == OperationType.PROTECT:
                    output_path = os.path.join(output_dir, f"{base_name}_protected.pdf")
                    result = self.toolkit.protect_pdf(
                        file_path, output_path,
                        user_password=self.user_password.get(),
                        owner_password=self.owner_password.get()
                    )

                elif self.current_operation == OperationType.UNLOCK:
                    output_path = os.path.join(output_dir, f"{base_name}_unlocked.pdf")
                    result = self.toolkit.unlock_pdf(
                        file_path, output_path,
                        password=self.current_password.get()
                    )

                elif self.current_operation == OperationType.WATERMARK:
                    output_path = os.path.join(output_dir, f"{base_name}_watermarked.pdf")
                    result = self.toolkit.add_watermark(
                        file_path, output_path,
                        text=self.watermark_text.get(),
                        opacity=self.watermark_opacity.get()
                    )

                elif self.current_operation == OperationType.ROTATE:
                    pages = self._parse_pages(self.rotate_pages.get())
                    output_path = os.path.join(output_dir, f"{base_name}_rotated.pdf")
                    result = self.toolkit.rotate_pages(
                        file_path, output_path,
                        pages=pages,
                        rotation=int(self.rotation.get())
                    )

                elif self.current_operation == OperationType.PDF_TO_WORD:
                    output_path = os.path.join(output_dir, f"{base_name}.docx")
                    result = self.toolkit.pdf_to_word(file_path, output_path)

                elif self.current_operation == OperationType.PDF_TO_PPTX:
                    output_path = os.path.join(output_dir, f"{base_name}.pptx")
                    result = self.toolkit.pdf_to_pptx(file_path, output_path)

                elif self.current_operation == OperationType.EXCEL_TO_PDF:
                    output_path = os.path.join(output_dir, f"{base_name}.pdf")
                    result = self.toolkit.excel_to_pdf(file_path, output_path)

                elif self.current_operation == OperationType.WEB_TO_PDF:
                    url = self.web_url.get() if hasattr(self, 'web_url') else file_path
                    output_path = os.path.join(output_dir, "webpage.pdf")
                    result = self.toolkit.web_to_pdf(url, output_path)
                    results.append(result)
                    break  # Single URL operation

                elif self.current_operation == OperationType.EXTRACT_FORM_FIELDS:
                    fmt = self.form_export_format.get() if hasattr(self, 'form_export_format') else "json"
                    output_path = os.path.join(output_dir, f"{base_name}_forms.{fmt}")
                    result = self.toolkit.extract_form_fields(file_path, output_path, fmt)

                elif self.current_operation == OperationType.PDF_INFO:
                    fmt = self.info_export_format.get() if hasattr(self, 'info_export_format') else "json"
                    output_path = os.path.join(output_dir, f"{base_name}_info.{fmt}")
                    result = self.toolkit.export_pdf_info(file_path, output_path, fmt)

                elif self.current_operation == OperationType.EXTRACT_PAGES:
                    pages = self._parse_pages(self.selected_pages.get())
                    if not pages:
                        self.log_warning(f"Aucune page valide pour {base_name}")
                        continue
                    output_path = os.path.join(output_dir, f"{base_name}_extracted.pdf")
                    result = self.toolkit.extract_pages(file_path, output_path, pages)

                elif self.current_operation == OperationType.REMOVE_PAGES:
                    pages = self._parse_pages(self.selected_pages.get())
                    if not pages:
                        self.log_warning(f"Aucune page valide pour {base_name}")
                        continue
                    output_path = os.path.join(output_dir, f"{base_name}_cleaned.pdf")
                    result = self.toolkit.remove_pages(file_path, output_path, pages)

                elif self.current_operation == OperationType.METADATA:
                    metadata = {
                        key: var.get()
                        for key, var in (getattr(self, "metadata_vars", {}) or {}).items()
                        if var.get().strip()
                    }
                    if not metadata:
                        self.log_warning("Aucune metadonnee a modifier")
                        continue
                    output_path = os.path.join(output_dir, f"{base_name}_metadata.pdf")
                    result = self.toolkit.set_metadata(file_path, output_path, metadata)

                elif self.current_operation == OperationType.REORDER:
                    # The reorder widget's order was snapshot-captured on the
                    # UI thread and passed in via ``reorder_snapshot``. It
                    # applies to the FIRST file only (the widget is loaded
                    # from that file). Subsequent files are skipped with a
                    # warning because the widget wasn't synced to them.
                    if i > 0:
                        self.log_warning(
                            f"Reorganisation ignoree pour {base_name}: "
                            "le widget est charge avec le premier fichier uniquement."
                        )
                        continue
                    if not reorder_snapshot:
                        self.log_error("Aucun ordre de pages defini")
                        continue
                    output_path = os.path.join(output_dir, f"{base_name}_reordered.pdf")
                    result = self.toolkit.reorder_pages(
                        file_path, output_path, list(reorder_snapshot)
                    )

                else:
                    continue

                results.append(result)

            except Exception as e:
                self.log_error(f"Erreur sur {base_name}: {str(e)}")

        return results

    def _parse_pages(self, pages_str: str) -> List[int]:
        """Parse page string to list of page numbers."""
        if pages_str.lower() == "all" or not pages_str:
            return []  # Empty means all pages

        pages = []
        parts = pages_str.replace(" ", "").split(",")

        for part in parts:
            if "-" in part:
                start, end = part.split("-")
                pages.extend(range(int(start) - 1, int(end)))
            else:
                pages.append(int(part) - 1)

        return pages

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI."""
        self.progress_bar.set(progress / 100)
        self.progress_label.configure(text=message)

    def _handle_complete(self, result):
        """Handle operation complete."""
        self.run_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.progress_bar.set(1)

        if result.result:
            success_count = sum(1 for r in result.result if r and r.success)
            self.progress_label.configure(text=f"Termine - {success_count} fichier(s) traite(s)")
            self.log_success(f"Operation terminee: {success_count} fichier(s)")
        else:
            self.progress_label.configure(text="Termine")
            self.log_success("Operation terminee")


    def _create_web_to_pdf_options(self):
        """Create web to PDF options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="URL de la page web",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.web_url = ctk.StringVar(value="https://")
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.web_url,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: https://fr.wikipedia.org/wiki/PDF"
        ).pack(fill="x")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Collez l'URL complete avec https:// ou http://",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        ).pack(anchor="w", pady=(4, 0))

    def _create_extract_forms_options(self):
        """Create extract form fields options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format d'export",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.form_export_format = ctk.StringVar(value="json")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["json", "csv", "txt"],
            variable=self.form_export_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary
        ).pack(fill="x")

    def _create_pdf_info_options(self):
        """Create PDF info options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format d'export",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.info_export_format = ctk.StringVar(value="json")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["json", "html", "txt"],
            variable=self.info_export_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary
        ).pack(fill="x")

    def _create_images_to_pdf_options(self):
        """Dedicated image selector for the IMAGES_TO_PDF operation.

        The main PDF ``FileListPanel`` on the left only accepts ``*.pdf``,
        which is meaningless for this operation. We therefore show a
        separate picker that accepts common raster formats and stores the
        selection in ``self.image_files``. The main file panel is left
        alone so the user can switch back to any other operation without
        losing their PDF list.
        """
        container = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)

        ctk.CTkLabel(
            container,
            text="Images a inclure dans le PDF",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        # Buttons row
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="+ Ajouter des images",
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            font=("Segoe UI", 11),
            command=self._add_images,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Vider",
            height=32, width=70,
            fg_color=self.colors.surface,
            hover_color=self.colors.error,
            font=("Segoe UI", 11),
            command=self._clear_images,
        ).pack(side="left")

        # Image list (scrollable)
        self.images_list_frame = ctk.CTkScrollableFrame(
            container,
            fg_color=self.colors.bg_dark,
            height=160,
            corner_radius=8,
        )
        self.images_list_frame.pack(fill="both", expand=True, pady=(0, 6))

        self.images_count_label = ctk.CTkLabel(
            container,
            text="0 image(s) selectionnee(s)",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        )
        self.images_count_label.pack(anchor="w")

        ctk.CTkLabel(
            container,
            text="Formats acceptes : PNG, JPG, JPEG, BMP, TIFF, WEBP",
            font=("Segoe UI", 9),
            text_color=self.colors.text_muted,
        ).pack(anchor="w")

        # Refresh display (in case user switched away and came back with
        # images already in the list)
        self._refresh_images_list()

    def _add_images(self):
        """Open file dialog to add image files."""
        from tkinter import filedialog
        files = filedialog.askopenfilenames(
            title="Selectionner des images",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp"),
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("BMP", "*.bmp"),
                ("TIFF", "*.tif *.tiff"),
                ("WebP", "*.webp"),
                ("Tous les fichiers", "*.*"),
            ],
        )
        if not files:
            return
        for f in files:
            if f not in self.image_files:
                self.image_files.append(f)
        self._refresh_images_list()

    def _clear_images(self):
        """Clear the image file list."""
        self.image_files = []
        self._refresh_images_list()

    def _remove_image(self, path: str):
        """Remove one image from the list."""
        if path in self.image_files:
            self.image_files.remove(path)
            self._refresh_images_list()

    def _refresh_images_list(self):
        """Repopulate the image list widget from self.image_files."""
        if not hasattr(self, "images_list_frame"):
            return
        for widget in self.images_list_frame.winfo_children():
            widget.destroy()

        if not self.image_files:
            ctk.CTkLabel(
                self.images_list_frame,
                text="Aucune image selectionnee",
                font=("Segoe UI", 11),
                text_color=self.colors.text_muted,
            ).pack(pady=20)
        else:
            for i, path in enumerate(self.image_files):
                row = ctk.CTkFrame(self.images_list_frame, fg_color="transparent")
                row.pack(fill="x", pady=2, padx=4)

                ctk.CTkLabel(
                    row,
                    text=f"{i + 1}. {Path(path).name}",
                    font=("Segoe UI", 10),
                    text_color=self.colors.text_primary,
                    anchor="w",
                ).pack(side="left", fill="x", expand=True)

                ctk.CTkButton(
                    row,
                    text="X", width=24, height=22,
                    fg_color=self.colors.surface,
                    hover_color=self.colors.error,
                    font=("Segoe UI", 10),
                    command=lambda p=path: self._remove_image(p),
                ).pack(side="right")

        self.images_count_label.configure(
            text=f"{len(self.image_files)} image(s) selectionnee(s)"
        )
        # Enable the main run button as soon as the user has images loaded,
        # even if no PDF is selected in the left panel.
        if self.current_operation == OperationType.IMAGES_TO_PDF and self.image_files:
            self.run_btn.configure(state="normal")

    def _create_reorder_options(self):
        """Interactive drag-and-drop page reorder widget."""
        container = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)

        ctk.CTkLabel(
            container,
            text="Reorganisation des pages",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.reorder_widget = PageReorderPanel(container)
        self.reorder_widget.pack(fill="both", expand=True, pady=4)

        ctk.CTkLabel(
            container,
            text="Glissez chaque page ou utilisez les boutons < / > pour reordonner.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        hint = ctk.CTkLabel(
            container,
            text="L'ordre affiche sera applique au premier fichier selectionne.",
            font=("Segoe UI", 9),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        )
        hint.pack(anchor="w")

        # If a file is already selected, load it immediately
        if self.files:
            count = self.reorder_widget.load_pdf(self.files[0])
            self.log_info(f"Reorganisation: {count} page(s) chargee(s) depuis {Path(self.files[0]).name}")

    def _get_workflow_steps(self) -> List[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> List[OptionDefinition]:
        """Get options."""
        return []
