"""
Toolkit page for PDF Tools Pro.
Comprehensive PDF operations interface.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import customtkinter as ctk

from ...core.pdf_engine import CompressionLevel, ImageFormat
from ...modules.toolkit import OperationResult, OperationType, PDFToolkit
from ...utils.threading_utils import TaskResult, TaskStatus
from ..components.options_panel import OptionDefinition
from ..components.page_reorder import PageReorderPanel
from ..components.tooltip import ToolTip
from ..components.workflow import WorkflowStep
from .base_page import BasePage


# ---------------------------------------------------------------------------
# Dispatch context
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class _OpContext:
    """State passed to a per-operation handler.

    The worker thread builds one ``_OpContext`` per file (per-file ops) or
    once for the whole batch (batch ops).  Tk variables MUST already be
    snapshotted on the UI thread by ``_run_operation`` -- handlers may not
    touch the Tk world.

    ``options`` holds a frozen snapshot of every Tk variable the active
    operation may read; ``_snapshot_options`` builds it on the UI thread
    before the worker starts so the worker only ever sees plain Python
    primitives.
    """

    file_path: str
    base_name: str
    output_dir: str
    file_index: int
    reorder_snapshot: list[int] | None = None
    options: dict[str, Any] = field(default_factory=dict)


def _input_label(result: Any) -> str:
    """Return a printable filename for a failure log line.

    The toolkit's :class:`OperationResult` stores its source paths in
    ``input_files`` (list[str]), while page-level result dataclasses
    (highlighter / annotator / extractor) expose a flat ``input_path``.
    To keep the failure log honest across both shapes, walk through
    every plausible attribute and fall back to ``"?"`` only as a last
    resort.
    """
    files = getattr(result, "input_files", None)
    if files:
        return Path(files[0]).name
    single = getattr(result, "input_path", None)
    if single:
        return Path(single).name
    return "?"


# Operations that consume the entire batch as a single call (no per-file loop).
# Lot 2.3/2.4 (audit vocal #2) -- EXCEL_TO_PDF a basculé en batch op
# multi-input (un PDF par classeur fourni).
_BATCH_OPS = frozenset(
    {
        OperationType.MERGE,
        OperationType.WEB_TO_PDF,
        OperationType.IMAGES_TO_PDF,
        OperationType.EXCEL_TO_PDF,
    }
)

# REORDER applies to the FIRST file only because the reorder widget is loaded
# from that file.  Subsequent files in the batch are skipped with a warning.
_FIRST_FILE_ONLY_OPS = frozenset({OperationType.REORDER})


class ToolkitPage(BasePage):
    """Page for comprehensive PDF toolkit operations."""

    def __init__(self, master, **kwargs) -> None:
        """Initialize toolkit page."""
        self.toolkit = PDFToolkit()
        self.current_operation: OperationType | None = None
        self.files: list[str] = []
        # IMAGES_TO_PDF consumes images (not PDFs), so it has its own file list
        # that is independent of ``self.files`` (the PDF FileListPanel). See
        # ``_create_images_to_pdf_options`` for the dedicated selector.
        self.image_files: list[str] = []
        # Lot 2.3 (audit vocal #2) -- EXCEL_TO_PDF idem : sa propre liste
        # de fichiers ``.xlsx`` / ``.xls`` indépendante de ``self.files``.
        self.excel_files: list[str] = []
        # Lot 2.4 (audit vocal #2) -- WEB_TO_PDF accepte plusieurs URLs ;
        # une URL = un PDF en sortie.
        self.web_urls: list[str] = []
        # REORDER uses an interactive drag-and-drop widget whose canonical
        # state is kept in this reference (None until the user selects the op).
        self.reorder_widget: PageReorderPanel | None = None

        super().__init__(master, **kwargs)
        self.module_name = "Toolkit"
        self.title = "Boîte à outils PDF"
        self.description = "Opérations PDF avancées"

    def on_show(self) -> None:
        """Bind the shared destination panel each time the page is shown."""
        super().on_show()
        has_input = bool(getattr(self, "files", []) or getattr(self, "image_files", []))
        self.publish_actions(
            run_label="Exécuter",
            on_run=self._run_operation,
            run_enabled=has_input and self.current_operation is not None,
        )
        # Lot B : restaurer le hint en accord avec l'etat actuel quand
        # on revient sur la page (publish_actions a remis hint vide).
        if self.destination_panel is not None:
            if not has_input:
                self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            elif self.current_operation is None:
                self.destination_panel.set_hint(
                    "⚠ Choisissez une opération à exécuter dans la grille à gauche."
                )

    def _create_widgets(self) -> None:
        """Create toolkit page widgets."""
        # Left: File selection + Operation cards
        # Files panel
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Operations grid
        self._create_operations_grid()

        # Right: Options + Action
        self._create_right_panel()

    def _create_operations_grid(self) -> None:
        """Create operations selection grid."""
        ops_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        ops_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(ops_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        title = ctk.CTkLabel(
            header, text="Opérations", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # Operations by category — découpage sémantique en 6 catégories.
        # Chaque opération apparaît dans la catégorie qui décrit le plus
        # fidèlement son INTENTION (pas son implémentation technique).
        # Exemples :
        #   - extract_pages : extrait du contenu -> Extraire (pas Organiser)
        #   - pdf_to_excel  : extrait des tables -> Extraire (pas Convertir)
        #   - watermark_*   : marque visuel/identifie -> Marquer (pas Sécuriser)
        self.operations = {
            "Organiser": [
                # Manipulation des pages d'un PDF (combiner / découper / réordonner)
                ("merge", "Fusionner", "Combiner plusieurs PDFs en un seul"),
                ("split", "Diviser", "Séparer un PDF en plusieurs fichiers (par nombre de pages)"),
                ("split_by_bookmarks", "Diviser par signets", "Découpe selon la table des matières (1 chapitre = 1 PDF)"),
                ("split_by_size", "Diviser par taille", "Découpe en parties de taille maximale (idéal e-mail)"),
                ("split_by_pattern", "Diviser par motif", "Découpe à chaque page où un motif texte apparaît"),
                ("reorder", "Réorganiser", "Modifier l'ordre des pages d'un seul PDF"),
                ("remove_pages", "Supprimer pages", "Retirer des pages"),
                ("rotate", "Rotation", "Pivoter des pages"),
                ("nup_imposition", "Imposition N-up", "Plusieurs pages source sur 1 feuille (économie d'encre)"),
                ("booklet", "Livret (brochure)", "Réimposition pour reliure recto-verso et pliage central"),
            ],
            "Extraire": [
                # Sortir du contenu du PDF (pages, images, texte, tables, champs)
                ("extract_pages", "Extraire pages", "Extraire des pages spécifiques vers un nouveau PDF"),
                ("extract_images", "Extraire images", "Extraire les images intégrées au PDF"),
                ("extract_text", "Extraire texte", "Extraire le contenu textuel"),
                ("pdf_to_excel", "Extraire tables (Excel)", "Détection et extraction des tableaux vers .xlsx multi-feuilles"),
                ("extract_forms", "Champs formulaire", "Extraire les valeurs des champs AcroForm"),
            ],
            "Convertir": [
                # Changer le format global du document
                ("pdf_to_images", "PDF vers images", "Convertir chaque page en image PNG/JPG"),
                ("images_to_pdf", "Images vers PDF", "Créer un PDF depuis des images"),
                ("pdf_to_markdown", "PDF vers Markdown", "Conversion structurée (Obsidian / Notion / LLM)"),
                ("pdf_to_pdfa", "PDF vers PDF/A", "Archivage long terme (norme ISO 19005)"),
                ("pdf_to_word", "PDF vers Word", "Convertir en document Word (.docx)"),
                ("pdf_to_pptx", "PDF vers PPT", "Convertir en présentation (.pptx)"),
                ("excel_to_pdf", "Excel vers PDF", "Convertir un classeur Excel en PDF"),
                ("web_to_pdf", "Web vers PDF", "Capturer une page web en PDF"),
            ],
            "Optimiser": [
                # Qualité, taille, lisibilité, intégrité
                ("compress", "Compresser", "Réduire la taille du fichier"),
                ("ocr", "OCR", "Rendre cherchable un PDF scanné (Tesseract requis)"),
                ("repair", "Réparer", "Tenter de réparer un PDF corrompu"),
                ("pdf_info", "Info PDF", "Analyser le contenu et les métadonnées du PDF"),
            ],
            "Sécuriser": [
                # Chiffrement / protection par mot de passe
                ("protect", "Protéger", "Chiffrer avec un mot de passe"),
                ("unlock", "Déverrouiller", "Retirer la protection (avec le bon mot de passe)"),
            ],
            "Marquer": [
                # Marquage visible (filigranes) ou invisible (métadonnées)
                ("watermark", "Filigrane (texte ou image)", "Filigrane unifié : choisir texte OU logo image, avec ancrage / opacité / échelle / mosaïque"),
                ("watermark_remove", "Retirer filigrane", "Mode sûr (filigranes PDF Tools) ou heuristique"),
                ("metadata", "Métadonnées", "Modifier titre, auteur, sujet, mots-clés (créer un .pdf à part)"),
                ("xmp_metadata", "Métadonnées XMP", "Dublin Core + licences Creative Commons"),
            ],
        }

        # Category tabs
        self.category_tabs = ctk.CTkTabview(
            ops_frame,
            fg_color=self.colors.bg_dark,
            segmented_button_fg_color=self.colors.bg_light,
            segmented_button_selected_color=self.colors.primary,
            corner_radius=8,
            height=180,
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
                    command=lambda oid=op_id: self._select_operation(oid),
                )
                btn.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")

                ToolTip(btn, op_desc)
                self.operation_buttons[op_id] = btn

            # Configure grid
            for c in range(3):
                tab.grid_columnconfigure(c, weight=1)

    def _create_right_panel(self) -> None:
        """Create right panel with operation info and dynamic options.

        v1.0.x: the run / cancel / progress widgets were removed from
        the page; the shared :class:`DestinationPanel` at the bottom
        of the window handles all three.
        """
        # Selected operation info
        self.op_info_frame = ctk.CTkFrame(
            self.right_panel,
            fg_color=self.colors.surface,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        self.op_info_frame.pack(fill="x", pady=(0, 15))

        self.op_title = ctk.CTkLabel(
            self.op_info_frame,
            text="Sélectionne une opération",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors.text_primary,
        )
        self.op_title.pack(padx=16, pady=(16, 4))

        self.op_desc = ctk.CTkLabel(
            self.op_info_frame,
            text="Choisis une opération dans la grille",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
            wraplength=350,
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
            label_fg_color=self.colors.surface,
        )
        self.options_frame.pack(fill="both", expand=True)

        # Operation-specific options container (populated by
        # _update_operation_options when the user picks an op).
        self.specific_options_frame = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        self.specific_options_frame.pack(fill="both", expand=True, padx=8, pady=8)

    def _select_operation(self, op_id: str) -> None:
        """Select an operation."""
        # Update button states
        for bid, btn in self.operation_buttons.items():
            if bid == op_id:
                btn.configure(fg_color=self.colors.primary, border_color=self.colors.primary)
            else:
                btn.configure(fg_color=self.colors.surface, border_color=self.colors.border)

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
            "pdf_info": OperationType.PDF_INFO,
            # Audit Lot — integrations directes dans Toolkit
            "ocr": OperationType.OCR,
            "pdf_to_excel": OperationType.PDF_TO_EXCEL,
            "pdf_to_markdown": OperationType.PDF_TO_MARKDOWN,
            "pdf_to_pdfa": OperationType.PDF_TO_PDFA,
            "split_by_bookmarks": OperationType.SPLIT_BY_BOOKMARKS,
            "split_by_size": OperationType.SPLIT_BY_SIZE,
            "split_by_pattern": OperationType.SPLIT_BY_PATTERN,
            "nup_imposition": OperationType.NUP_IMPOSITION,
            "booklet": OperationType.BOOKLET,
            "watermark_image": OperationType.WATERMARK_IMAGE,
            "watermark_remove": OperationType.WATERMARK_REMOVE,
            "xmp_metadata": OperationType.XMP_METADATA,
        }

        self.current_operation = op_map.get(op_id)

        # Update info
        op_info = self._get_operation_info(op_id)
        self.op_title.configure(text=op_info["title"])
        self.op_desc.configure(text=op_info["desc"])

        # Update options
        self._update_operation_options(op_id)

        # Enable run button on the shared destination panel based on
        # the per-operation input requirement.
        # Lot 1.5 + 2.3/2.4 (audit vocal #2) : gating spécifique.
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            has_input = bool(self.image_files)
        elif self.current_operation == OperationType.EXCEL_TO_PDF:
            has_input = bool(self.excel_files)
        elif self.current_operation == OperationType.WEB_TO_PDF:
            has_input = bool(self.web_urls)
        elif self.current_operation == OperationType.REORDER:
            has_input = len(self.files) == 1
        else:
            has_input = bool(self.files)
        self.set_run_enabled(has_input)

        # Lot B + 1.5 : maj du hint apres choix d'une operation -- soit
        # on signale qu'il manque encore des fichiers, soit on efface le
        # hint (toutes les pre-conditions sont remplies).
        if self.destination_panel is not None:
            if not has_input:
                if self.current_operation == OperationType.IMAGES_TO_PDF:
                    self.destination_panel.set_hint("⚠ Ajoutez au moins une image.")
                elif self.current_operation == OperationType.EXCEL_TO_PDF:
                    self.destination_panel.set_hint("⚠ Ajoutez au moins un classeur Excel.")
                elif self.current_operation == OperationType.WEB_TO_PDF:
                    self.destination_panel.set_hint("⚠ Ajoutez au moins une URL.")
                elif self.current_operation == OperationType.REORDER:
                    self.destination_panel.set_hint(
                        f"⚠ Réorganiser : un seul PDF à la fois (actuellement : {len(self.files)})."
                    )
                else:
                    self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            else:
                self.destination_panel.set_hint("")

        # Lot 2.5 (audit vocal #2) : griser le ``file_panel`` (sélecteur
        # de PDFs principal) quand l'opération n'utilise PAS de PDF en
        # entrée -- IMAGES_TO_PDF / EXCEL_TO_PDF / WEB_TO_PDF disposent
        # de leur propre sélecteur dédié dans les options, le panel PDF
        # est alors inutile et gris-grisé évite la confusion.
        non_pdf_input_ops = (
            OperationType.IMAGES_TO_PDF,
            OperationType.EXCEL_TO_PDF,
            OperationType.WEB_TO_PDF,
        )
        self._set_file_panel_relevant(self.current_operation not in non_pdf_input_ops)

        self.log_info(f"Opération sélectionnée : {op_info['title']}")

    def _set_file_panel_relevant(self, relevant: bool) -> None:
        """Toggle l'aspect "grisé" du file_panel principal.

        Quand ``relevant=False`` (mode conversion vers PDF), le panneau
        est rendu visuellement secondaire (opacité réduite par
        désaturation du fond + texte muted) pour signaler "non utilisé
        ici". On ne le ``state="disabled"`` PAS car CTkFrame ne supporte
        pas un vrai état désactivé -- on bascule juste les couleurs et
        on retire le focus.
        """
        panel = getattr(self, "file_panel", None)
        if panel is None:
            return
        try:
            if relevant:
                panel.configure(fg_color=self.colors.bg_medium)
            else:
                # Fond plus sombre + bordure muette pour effet "grisé".
                panel.configure(fg_color=self.colors.bg_dark)
        except Exception:
            # Ne jamais casser la nav si la configuration échoue.
            pass

    def _get_operation_info(self, op_id: str) -> dict:
        """Get operation info."""
        info = {
            "merge": {
                "title": "Fusionner PDFs",
                "desc": "Combinez plusieurs fichiers PDF en un seul document. L'ordre est préservé.",
            },
            "split": {"title": "Diviser PDF", "desc": "Séparez un PDF en plusieurs fichiers selon le nombre de pages."},
            "compress": {
                "title": "Compresser PDF",
                "desc": "Réduit la taille du fichier en optimisant les images et la structure.",
            },
            "extract_pages": {
                "title": "Extraire pages",
                "desc": "Extrayez des pages spécifiques pour créer un nouveau document.",
            },
            "extract_images": {
                "title": "Extraire images",
                "desc": "Sauvegardez toutes les images contenues dans le PDF.",
            },
            "extract_text": {"title": "Extraire texte", "desc": "Extrayez tout le contenu textuel vers un fichier."},
            "rotate": {"title": "Rotation pages", "desc": "Pivotez les pages de 90, 180 ou 270 degrés."},
            "protect": {"title": "Protéger PDF", "desc": "Ajoutez un mot de passe pour sécuriser le document."},
            "unlock": {
                "title": "Déverrouiller PDF",
                "desc": "Retire la protection par mot de passe (si tu connais le mot de passe).",
            },
            "watermark": {
                "title": "Filigrane",
                "desc": "Ajoutez un texte ou une image en filigrane sur toutes les pages.",
            },
            "metadata": {"title": "Métadonnées", "desc": "Modifie le titre, l'auteur, le sujet et les mots-clés."},
            "repair": {"title": "Réparer PDF", "desc": "Tentez de réparer un fichier PDF corrompu."},
            "pdf_to_images": {"title": "PDF vers images", "desc": "Convertissez chaque page en image PNG ou JPEG."},
            "images_to_pdf": {"title": "Images vers PDF", "desc": "Créez un PDF à partir d'une collection d'images."},
            "reorder": {"title": "Réorganiser", "desc": "Modifie l'ordre des pages dans le document."},
            "remove_pages": {"title": "Supprimer pages", "desc": "Retirez des pages spécifiques du document."},
            "pdf_to_word": {"title": "PDF vers Word", "desc": "Convertissez le PDF en document Word éditable."},
            "pdf_to_pptx": {
                "title": "PDF vers PowerPoint",
                "desc": "Convertissez chaque page en diapositive PowerPoint.",
            },
            "excel_to_pdf": {"title": "Excel vers PDF", "desc": "Convertissez un fichier Excel en document PDF."},
            "web_to_pdf": {"title": "Web vers PDF", "desc": "Capturez une page web et convertissez-la en PDF."},
            "extract_forms": {"title": "Champs formulaire", "desc": "Extrayez tous les champs de formulaire du PDF."},
            "pdf_info": {"title": "Info PDF", "desc": "Analysez et affichez les informations détaillées du PDF."},
            # Audit Lot — integrations directes
            "ocr": {
                "title": "OCR — Rendre cherchable",
                "desc": "Ajoute un calque de texte invisible sur les pages composées uniquement d'images, via Tesseract. Nécessite Tesseract.exe et Poppler installés au niveau du système d'exploitation.",
            },
            "pdf_to_excel": {
                "title": "PDF vers Excel (tables)",
                "desc": "Détecte automatiquement les tableaux du PDF et les exporte vers un classeur Excel multi-feuilles (pdfplumber).",
            },
            "pdf_to_markdown": {
                "title": "PDF vers Markdown",
                "desc": "Conversion structurée préservant titres, listes, liens et tables. Idéale pour Obsidian, Notion ou des chaînes IA.",
            },
            "pdf_to_pdfa": {
                "title": "PDF vers PDF/A",
                "desc": "Archivage long terme conforme à la norme ISO 19005 (niveaux 1b/2b/2u/3b). Nécessite pikepdf.",
            },
            "split_by_bookmarks": {
                "title": "Diviser par signets",
                "desc": "Decoupe le PDF selon sa table des matieres (1 entree de niveau N = 1 PDF). Choisis le niveau de profondeur.",
            },
            "split_by_size": {
                "title": "Diviser par taille max",
                "desc": "Decoupe greedy en parts dont chacune fait au maximum N Mo. Ideal pour envoyer par email.",
            },
            "split_by_pattern": {
                "title": "Diviser par regex",
                "desc": "Découpe à chaque page où un motif texte apparaît (factures, relevés bancaires, bulletins). Le premier groupe capturé sert de nom de fichier.",
            },
            "nup_imposition": {
                "title": "Imposition N-up",
                "desc": "Place 2/4/6/8/9/16 pages source sur une seule feuille. Economie d'impression.",
            },
            "booklet": {
                "title": "Booklet (livret)",
                "desc": "Réimposition recto-verso avec pliage central. À imprimer en recto-verso bord long pour obtenir un livret lisible.",
            },
            "watermark_image": {
                "title": "Filigrane image (logo)",
                "desc": "Ajoute un logo PNG/JPG avec 9 ancrages, rotation, opacité et mode mosaïque (motif anti-copie).",
            },
            "watermark_remove": {
                "title": "Retirer les filigranes",
                "desc": "Mode Sûr : retire uniquement les filigranes ajoutés par PDF Tools (tagués). Mode Heuristique : retire les images récurrentes présentes sur ≥ 80 % des pages.",
            },
            "xmp_metadata": {
                "title": "Métadonnées XMP",
                "desc": "Édition Dublin Core (15 champs) et licences Creative Commons. Utile pour l'archivage et la conformité DAM.",
            },
        }
        return info.get(op_id, {"title": op_id, "desc": ""})

    def _update_operation_options(self, op_id: str) -> None:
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
        elif op_id == "excel_to_pdf":
            # Lot 2.3 (audit vocal #2)
            self._create_excel_to_pdf_options()
        elif op_id == "extract_text":
            # Lot 3.6 (audit vocal #2)
            self._create_extract_text_options()
        elif op_id == "extract_images":
            # Lot 3.6 (audit vocal #2)
            self._create_extract_images_options()
        elif op_id == "reorder":
            self._create_reorder_options()
        # Audit Lot — options des nouvelles operations
        elif op_id == "ocr":
            self._create_ocr_options()
        elif op_id == "pdf_to_excel":
            self._create_pdf_to_excel_options()
        elif op_id == "pdf_to_markdown":
            self._create_pdf_to_markdown_options()
        elif op_id == "pdf_to_pdfa":
            self._create_pdf_to_pdfa_options()
        elif op_id == "split_by_bookmarks":
            self._create_split_by_bookmarks_options()
        elif op_id == "split_by_size":
            self._create_split_by_size_options()
        elif op_id == "split_by_pattern":
            self._create_split_by_pattern_options()
        elif op_id in ("nup_imposition", "booklet"):
            self._create_imposition_options(op_id)
        elif op_id == "watermark_image":
            self._create_watermark_image_options()
        elif op_id == "watermark_remove":
            self._create_watermark_remove_options()
        elif op_id == "xmp_metadata":
            self._create_xmp_metadata_options()

    def _create_compress_options(self) -> None:
        """Create compression options."""
        # Level
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Niveau de compression",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        # Use display value so the segmented button shows a selection by default
        self.compress_level = ctk.StringVar(value="Moyen")
        levels = ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["Faible", "Moyen", "Fort"],
            variable=self.compress_level,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
            selected_hover_color=self.colors.primary_hover,
        )
        levels.pack(fill="x", pady=(0, 12))

        # Image quality
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Qualité des images",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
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
            progress_color=self.colors.primary,
        )
        quality_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.quality_label = ctk.CTkLabel(
            quality_frame, text="85%", font=("Segoe UI", 11), text_color=self.colors.text_secondary, width=40
        )
        self.quality_label.pack(side="right")

        self.image_quality.trace_add(
            "write", lambda *_: self.quality_label.configure(text=f"{self.image_quality.get()}%")
        )

    def _create_split_options(self) -> None:
        """Create split options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Pages par fichier",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.pages_per_file = ctk.IntVar(value=1)
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.pages_per_file,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            width=100,
            placeholder_text="ex: 1, 5, 10",
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Valeurs courantes : 1 (une page par fichier), 5, 10...",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(4, 0))

    def _create_rotate_options(self) -> None:
        """Create rotation options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Angle de rotation",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.rotation = ctk.StringVar(value="90")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["90", "180", "270"],
            variable=self.rotation,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Pages (ex: 1,3,5 ou 1-5)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.rotate_pages = ctk.StringVar(value="all")
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.rotate_pages,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="all = toutes les pages",
        ).pack(fill="x")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Syntaxe : 'all', '1,3,5' ou '1-10'",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(4, 0))

    def _create_pages_options(self) -> None:
        """Create page selection options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Pages (ex: 1,3,5-10)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.selected_pages = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.selected_pages,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: 1,3,5-10",
        ).pack(fill="x")

    def _create_protect_options(self) -> None:
        """Create protection options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Mot de passe utilisateur",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.user_password = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.user_password,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            show="*",
            placeholder_text="Mot de passe requis",
        ).pack(fill="x", pady=(0, 2))
        # Lot 1.4 (audit vocal #2) : exemple visible sous le champ.
        ctk.CTkLabel(
            self.specific_options_frame,
            text="ex. : « MotDePasse2026 ! » — sera demandé à chaque ouverture du PDF.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            anchor="w",
            wraplength=380,
        ).pack(anchor="w", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Mot de passe propriétaire (optionnel)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.owner_password = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.owner_password,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            show="*",
            placeholder_text="Laisser vide si non requis",
        ).pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(
            self.specific_options_frame,
            text="ex. : « Admin@2026 » — autorise les droits avancés (impression, copie...). "
            "Laisser vide = même mot de passe que l'utilisateur.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            anchor="w",
            wraplength=380,
            justify="left",
        ).pack(anchor="w")

    def _create_unlock_options(self) -> None:
        """Create unlock options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Mot de passe actuel",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.current_password = ctk.StringVar()
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.current_password,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            show="*",
            placeholder_text="Saisissez le mot de passe",
        ).pack(fill="x", pady=(0, 2))
        # Lot 1.4 : exemple sous le champ.
        ctk.CTkLabel(
            self.specific_options_frame,
            text="ex. : « MotDePasse2026 ! » — le mot de passe utilisateur du PDF "
            "(propriétaire si l'utilisateur est inconnu).",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            anchor="w",
            wraplength=380,
            justify="left",
        ).pack(anchor="w")

    def _create_watermark_options(self) -> None:
        """Options de filigrane unifiees : TEXTE ou IMAGE selon le mode.

        Refonte audit : on a fusionne 'watermark' (texte) et
        'watermark_image' (image) en une seule operation avec un
        bouton-radio Texte / Image. Toutes les autres options
        (opacite, ancrage, echelle, rotation, mosaique) sont communes
        et s'appliquent au mode actif.
        """
        from tkinter import filedialog

        # ---- Choix du type ----
        self._option_label("Type de filigrane").pack(anchor="w", pady=(0, 4))
        self.watermark_kind = ctk.StringVar(value="Texte")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["Texte", "Image"],
            variable=self.watermark_kind,
            selected_color=self.colors.primary,
            command=lambda _v: self._refresh_watermark_subframe(),
        ).pack(fill="x", pady=(0, 12))

        # ---- Sous-cadres TEXTE / IMAGE (l'un est cache selon le mode) ----
        self._wm_text_frame = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        self._wm_image_frame = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")

        # ===== Sous-cadre TEXTE =====
        self.watermark_text = ctk.StringVar(value="CONFIDENTIEL")
        ctk.CTkLabel(
            self._wm_text_frame, text="Texte à imprimer",
            font=("Segoe UI", 12, "bold"), text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkEntry(
            self._wm_text_frame, textvariable=self.watermark_text,
            placeholder_text="CONFIDENTIEL, BROUILLON, COPIE, EBAUCHE...",
        ).pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(
            self._wm_text_frame,
            text="Exemples : CONFIDENTIEL · BROUILLON · COPIE · NE PAS DIFFUSER",
            font=("Segoe UI", 10), text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(0, 8))

        # ===== Sous-cadre IMAGE =====
        self.watermark_image_path = ctk.StringVar(value="")
        ctk.CTkLabel(
            self._wm_image_frame, text="Image (PNG/JPG)",
            font=("Segoe UI", 12, "bold"), text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))
        img_row = ctk.CTkFrame(self._wm_image_frame, fg_color="transparent")
        img_row.pack(fill="x", pady=(0, 4))
        ctk.CTkEntry(
            img_row, textvariable=self.watermark_image_path,
            placeholder_text="Cliquer sur ... pour choisir un fichier",
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        def _pick():
            p = filedialog.askopenfilename(
                filetypes=[("Images", "*.png *.jpg *.jpeg"), ("Tous", "*.*")]
            )
            if p:
                self.watermark_image_path.set(p)
        ctk.CTkButton(img_row, text="...", width=40, command=_pick).pack(side="left")

        ctk.CTkLabel(
            self._wm_image_frame,
            text="PNG transparent recommandé pour les logos.",
            font=("Segoe UI", 10), text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(0, 8))

        # ===== Options communes (s'appliquent aux deux modes) =====
        self._option_label("Opacité").pack(anchor="w", pady=(8, 4))
        self.watermark_opacity = ctk.DoubleVar(value=0.3)
        opacity_row = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        opacity_row.pack(fill="x", pady=(0, 8))
        ctk.CTkSlider(
            opacity_row, from_=0.1, to=1.0,
            variable=self.watermark_opacity,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._wm_opacity_label = ctk.CTkLabel(opacity_row, text="30 %", width=40)
        self._wm_opacity_label.pack(side="left")
        self.watermark_opacity.trace_add(
            "write",
            lambda *_: self._wm_opacity_label.configure(
                text=f"{int(self.watermark_opacity.get() * 100)} %"
            ),
        )

        # Ancrage (9 positions, FR -> EN interne)
        self._option_label("Position sur la page").pack(anchor="w", pady=(8, 4))
        ANCHORS_FR = {
            "Haut-Gauche": "top-left", "Haut-Centre": "top-center", "Haut-Droite": "top-right",
            "Milieu-Gauche": "middle-left", "Centre": "center", "Milieu-Droite": "middle-right",
            "Bas-Gauche": "bottom-left", "Bas-Centre": "bottom-center", "Bas-Droite": "bottom-right",
        }
        self.watermark_anchor_display = ctk.StringVar(value="Centre")
        self.watermark_anchor = ctk.StringVar(value="center")

        def _sync_anchor(*_):
            self.watermark_anchor.set(ANCHORS_FR[self.watermark_anchor_display.get()])
        self.watermark_anchor_display.trace_add("write", _sync_anchor)

        ctk.CTkOptionMenu(
            self.specific_options_frame,
            values=list(ANCHORS_FR.keys()),
            variable=self.watermark_anchor_display,
        ).pack(anchor="w", pady=(0, 8))

        # Rotation
        self._option_label("Rotation").pack(anchor="w", pady=(8, 4))
        self.watermark_rotation = ctk.StringVar(value="45")
        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=["0", "45", "90", "180", "270"],
            variable=self.watermark_rotation, selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))

        # Échelle (uniquement utile pour mode image)
        self._option_label("Échelle (proportion de la largeur de la page)").pack(anchor="w", pady=(8, 4))
        self.watermark_scale = ctk.DoubleVar(value=0.5)
        ctk.CTkEntry(
            self.specific_options_frame, textvariable=self.watermark_scale, width=80,
        ).pack(anchor="w", pady=(0, 8))

        # Mode mosaïque (répète sur toute la page)
        self.watermark_tile = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.specific_options_frame,
            text="Mode mosaïque (répétition motif anti-copie)",
            variable=self.watermark_tile,
        ).pack(anchor="w", pady=(8, 0))

        # Afficher le bon sous-cadre au démarrage
        self._refresh_watermark_subframe()

    def _refresh_watermark_subframe(self) -> None:
        """Affiche le bon sous-cadre TEXTE ou IMAGE selon le toggle."""
        if not hasattr(self, "_wm_text_frame"):
            return
        kind = self.watermark_kind.get()
        if kind == "Texte":
            self._wm_image_frame.pack_forget()
            self._wm_text_frame.pack(fill="x", before=self._wm_image_frame if self._wm_image_frame.winfo_ismapped() else None)
            # Toujours pack en haut (idempotent)
            self._wm_text_frame.pack(fill="x", pady=(0, 4))
        else:
            self._wm_text_frame.pack_forget()
            self._wm_image_frame.pack(fill="x", pady=(0, 4))

    def _create_metadata_options(self) -> None:
        """Create metadata options.

        Lot 1.4 (audit vocal #2) : chaque champ est doublé d'un exemple
        concret sous l'entry pour guider l'utilisateur (au-delà du seul
        placeholder qui disparaît à la frappe).
        """
        fields = [
            (
                "Titre",
                "title",
                "ex: Mon document PDF",
                "Apparaît dans les propriétés du PDF (Adobe Reader → Fichier → Propriétés).",
            ),
            (
                "Auteur",
                "author",
                "ex: Jean Dupont",
                "Nom de la personne ou organisation qui signe le document.",
            ),
            (
                "Sujet",
                "subject",
                "ex: Rapport annuel 2024",
                "Description courte du contenu, indexée par les moteurs de recherche.",
            ),
            (
                "Mots-clés",
                "keywords",
                "ex: finance, rapport, 2024",
                "Liste séparée par des virgules — utile pour l'archivage et la recherche.",
            ),
        ]

        self.metadata_vars = {}

        for label, key, placeholder, example in fields:
            ctk.CTkLabel(
                self.specific_options_frame, text=label, font=("Segoe UI", 12), text_color=self.colors.text_primary
            ).pack(anchor="w", pady=(8, 4))

            var = ctk.StringVar()
            self.metadata_vars[key] = var

            ctk.CTkEntry(
                self.specific_options_frame,
                textvariable=var,
                fg_color=self.colors.bg_light,
                border_color=self.colors.border,
                text_color=self.colors.text_primary,
                placeholder_text=placeholder,
            ).pack(fill="x", pady=(0, 2))

            ctk.CTkLabel(
                self.specific_options_frame,
                text=example,
                font=("Segoe UI", 10),
                text_color=self.colors.text_muted,
                anchor="w",
                wraplength=380,
                justify="left",
            ).pack(anchor="w")

    def _create_pdf_to_images_options(self) -> None:
        """Create PDF to images options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format de sortie",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.image_format = ctk.StringVar(value="PNG")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["PNG", "JPEG"],
            variable=self.image_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="Resolution (DPI)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.dpi = ctk.IntVar(value=150)
        ctk.CTkEntry(
            self.specific_options_frame,
            textvariable=self.dpi,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            width=100,
            placeholder_text="ex: 72, 150, 300",
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.specific_options_frame,
            text="72 = web, 150 = standard, 300 = impression haute qualite",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(4, 0))

    def _on_files_changed(self, files: list[str]) -> None:
        """Handle files changed."""
        self.files = files

        # Enable/disable run button on the shared destination panel.
        # Special case: IMAGES_TO_PDF uses ``self.image_files``.
        # Lot 1.5 (audit vocal #2) : REORDER n'a de sens que sur UN
        # SEUL PDF (le widget reorder charge un document à la fois).
        # Si 0 ou ≥ 2 PDFs sélectionnés, Executer reste désactivé.
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            self.set_run_enabled(bool(self.image_files))
        elif self.current_operation == OperationType.REORDER:
            self.set_run_enabled(len(files) == 1)
        elif files and self.current_operation:
            self.set_run_enabled(True)
        else:
            self.set_run_enabled(False)

        # Lot B + 1.5 : hint dynamique pour expliquer pourquoi Executer
        # reste grise (cas typique : fichiers ajoutes mais operation pas
        # choisie, OU plus d'un PDF pour réorganiser).
        if self.destination_panel is not None:
            has_input = bool(self.image_files if self.current_operation == OperationType.IMAGES_TO_PDF else files)
            if not has_input:
                if self.current_operation == OperationType.IMAGES_TO_PDF:
                    self.destination_panel.set_hint("⚠ Ajoutez au moins une image.")
                else:
                    self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            elif self.current_operation is None:
                self.destination_panel.set_hint(
                    "⚠ Choisissez une opération à exécuter dans la grille à gauche."
                )
            elif self.current_operation == OperationType.REORDER and len(files) != 1:
                self.destination_panel.set_hint(
                    f"⚠ Réorganiser : un seul PDF à la fois (actuellement : {len(files)})."
                )
            else:
                self.destination_panel.set_hint("")

        # If the reorder widget is visible, sync it with the first PDF
        if self.reorder_widget is not None and files:
            try:
                count = self.reorder_widget.load_pdf(files[0])
                if count:
                    self.log_info(f"Réorganisation : {count} page(s) chargée(s) depuis {Path(files[0]).name}")
            except Exception as exc:
                self.log_error(f"Impossible de charger les pages: {exc}")

        self.log_info(f"{len(files)} fichier(s) sélectionné(s)")

    def _snapshot_options(self) -> dict[str, Any]:
        """Read every Tk variable the active op may need, on the UI thread.

        Returned dict is consumed by the worker via ``ctx.options``.
        Missing keys (e.g. ``compress_level`` when the user picks
        ``rotate``) are simply absent; handlers default sensibly via
        ``.get(key, fallback)``.
        """
        opts: dict[str, Any] = {}

        def grab(name: str, cast: Callable[[Any], Any] | None = None) -> None:
            var = getattr(self, name, None)
            if var is None:
                return
            try:
                value = var.get()
            except Exception:
                return
            opts[name] = cast(value) if cast is not None else value

        # Compress
        grab("compress_level")
        grab("image_quality", int)
        # Split
        grab("pages_per_file", int)
        # Rotate
        grab("rotation")
        grab("rotate_pages")
        # Pages selection (extract / remove)
        grab("selected_pages")
        # Protect
        grab("user_password")
        grab("owner_password")
        # Unlock
        grab("current_password")
        # Watermark — unifie (texte + image dans une seule op)
        grab("watermark_text")
        grab("watermark_opacity", float)
        grab("watermark_kind")
        grab("watermark_rotation")
        grab("watermark_anchor")
        grab("watermark_scale", float)
        grab("watermark_tile", bool)
        grab("watermark_image_path")
        # PDF -> images
        grab("image_format")
        grab("dpi", int)
        # Form fields / pdf info
        grab("form_export_format")
        grab("info_export_format")
        # Web -> PDF
        grab("web_url")
        # Lot 3.6 : extraction images / texte
        grab("extract_text_format")
        grab("extract_images_min_dpi", int)

        # Metadata: read every var inside the metadata_vars dict.
        meta_vars = getattr(self, "metadata_vars", None) or {}
        if meta_vars:
            meta_snapshot: dict[str, str] = {}
            for key, var in meta_vars.items():
                try:
                    meta_snapshot[key] = var.get()
                except Exception:
                    pass
            opts["metadata"] = meta_snapshot

        # Audit Lot — options des nouvelles operations
        grab("ocr_langs")
        grab("ocr_dpi", int)
        grab("ocr_export_txt", bool)
        grab("table_strategy")
        grab("md_images", bool)
        grab("md_chunks", bool)
        grab("pdfa_level")
        grab("toc_level", int)
        grab("max_mb", float)
        grab("split_pattern")
        grab("split_name")
        grab("nup_n", int)
        grab("paper")
        grab("watermark_image_path")
        grab("watermark_anchor")
        grab("watermark_scale", float)
        grab("watermark_tile", bool)
        grab("watermark_remove_mode")
        grab("xmp_license")

        return opts

    def _check_optional_deps_for_operation(self, op: OperationType) -> bool:
        """Vérifie en amont que les dépendances optionnelles sont disponibles.

        Pour les opérations comme PDF/A, Word, PowerPoint qui requièrent
        une bibliothèque pip optionnelle, on évite que chaque fichier
        du batch produise un message d'erreur identique. Un seul
        message clair en amont, l'opération s'arrête proprement.

        Returns:
            True si toutes les dépendances sont OK, False sinon
            (un message a déjà été loggé dans ce cas).
        """
        # Mapping : OperationType -> (label, modules requis (ET), modules alternatifs (OU), hint d'install)
        # - all_of  : tous ces modules doivent être présents (ET logique)
        # - any_of  : il suffit qu'un seul soit présent (OU logique)
        DEPS_MAP: dict[OperationType, tuple[str, list[str], list[str], str]] = {
            OperationType.PDF_TO_PDFA: (
                "Conversion PDF/A",
                ["pikepdf"], [],
                "pip install pikepdf",
            ),
            OperationType.XMP_METADATA: (
                "Métadonnées XMP",
                ["pikepdf"], [],
                "pip install pikepdf",
            ),
            OperationType.PDF_TO_WORD: (
                "Conversion vers Word",
                # pdf2docx (mise en page fidèle) OU docx (texte simple)
                [], ["pdf2docx", "docx"],
                "pip install pdf2docx python-docx",
            ),
            OperationType.PDF_TO_PPTX: (
                "Conversion vers PowerPoint",
                ["pptx"], [],
                "pip install python-pptx",
            ),
            OperationType.PDF_TO_EXCEL: (
                "Extraction de tables vers Excel",
                ["pdfplumber"], [],
                "pip install pdfplumber",
            ),
            OperationType.PDF_TO_MARKDOWN: (
                "Conversion vers Markdown",
                ["pymupdf4llm"], [],
                "pip install pymupdf4llm",
            ),
            OperationType.OCR: (
                "OCR (reconnaissance de texte)",
                ["pytesseract", "pdf2image"], [],
                "pip install pytesseract pdf2image (+ Tesseract.exe au niveau OS)",
            ),
            OperationType.WEB_TO_PDF: (
                "Conversion Web vers PDF",
                # weasyprint OU pdfkit OU playwright suffit
                [], ["weasyprint", "pdfkit", "playwright"],
                "pip install pdfkit (rapide) OU pip install playwright && playwright install chromium (complet)",
            ),
        }

        if op not in DEPS_MAP:
            return True  # Aucune dépendance optionnelle à vérifier

        label, all_of, any_of, install_hint = DEPS_MAP[op]
        import importlib.util

        # ET : tous doivent être présents
        missing_all = [m for m in all_of if importlib.util.find_spec(m) is None]
        # OU : il en faut au moins un de la liste
        any_present = any(importlib.util.find_spec(m) is not None for m in any_of) if any_of else True

        if not missing_all and any_present:
            # Cas spécial OCR : un seul log Tesseract avant le batch
            if op == OperationType.OCR:
                try:
                    from ...modules.ocr import locate_tesseract

                    tess_path = locate_tesseract()
                    if tess_path:
                        self.log_info(f"Tesseract trouvé : {tess_path}")
                    else:
                        self.log_warning(
                            "Tesseract.exe introuvable au niveau OS — "
                            "installer depuis https://github.com/UB-Mannheim/tesseract/wiki "
                            "(cocher « Add to PATH »)."
                        )
                except ImportError:
                    pass
            return True

        # Une seule erreur, claire et actionnable
        details = []
        if missing_all:
            details.append(f"manque {', '.join(missing_all)}")
        if any_of and not any_present:
            details.append(f"aucun de {', '.join(any_of)} disponible")
        self.log_error(
            f"{label} indisponible : {' ; '.join(details)}."
        )
        self.log_info(
            f"💡 Pour activer cette opération : ouvrir un terminal et exécuter `{install_hint}`, "
            f"puis relancer l'application."
        )
        return False

    def _run_operation(self) -> None:
        """Run the selected operation.

        v1.0.x: every Tk variable the op may read is snapshotted here
        on the UI thread. The worker only sees plain dicts/lists/strs.
        """
        if not self.current_operation:
            return

        # Per-operation input check (Lot 2.3 + 2.4 audit vocal #2)
        if self.current_operation == OperationType.IMAGES_TO_PDF:
            if not self.image_files:
                self.log_warning("Aucune image sélectionnée")
                return
        elif self.current_operation == OperationType.EXCEL_TO_PDF:
            if not self.excel_files:
                self.log_warning("Aucun classeur Excel sélectionné")
                return
        elif self.current_operation == OperationType.WEB_TO_PDF:
            if not self.web_urls:
                self.log_warning("Aucune URL ajoutée (utilise « + Ajouter » après avoir tapé l'URL)")
                return
        elif not self.files:
            return

        # ---- Pré-validation des options spécifiques ---------------------
        # Audit log 2026-05-13 : avant cette garde, lancer EXTRACT_PAGES
        # ou REMOVE_PAGES sans avoir saisi de pages produisait 13 warnings
        # "Aucune page valide pour <fichier>" + "Aucun fichier traité".
        # On bloque maintenant en amont avec un SEUL warning explicite.
        if self.current_operation in (OperationType.EXTRACT_PAGES, OperationType.REMOVE_PAGES):
            raw_pages = self.selected_pages.get().strip()
            if not raw_pages:
                self.log_warning(
                    "Saisissez la sélection de pages (ex. ``1,3,5-10``) avant de lancer l'opération."
                )
                return
            try:
                parsed = self._parse_pages(raw_pages)
            except Exception as exc:
                self.log_error(f"Syntaxe de pages invalide : {exc}")
                return
            if not parsed:
                self.log_warning(
                    "La sélection de pages est vide après analyse. Utilisez ``1,3,5-10`` ou ``all``."
                )
                return

        # ---- Pré-check des dépendances optionnelles ---------------------
        # Pour les opérations qui requièrent une bibliothèque optionnelle
        # (pikepdf pour PDF/A, pdf2docx pour Word, etc.), on vérifie UNE
        # SEULE FOIS avant le batch et on bloque proprement. Avant ce
        # check, on avait N×17 messages d'erreur identiques dans les logs.
        if not self._check_optional_deps_for_operation(self.current_operation):
            return

        # Resolve destination directory from the shared panel. ``None``
        # (user toggled "save in origin folder") falls back to the
        # Desktop for the toolkit -- most toolkit outputs need a real
        # target dir (especially MERGE / IMAGES_TO_PDF / WEB_TO_PDF).
        dest_dir: str | None = None
        if self.destination_panel is not None:
            dest_dir = self.destination_panel.get_output_dir()
        if not dest_dir:
            dest_dir = os.path.expanduser("~/Desktop")

        # Snapshot interactive widget state and Tk vars in the UI
        # thread before the worker starts.
        reorder_snapshot: list[int] | None = None
        if self.current_operation == OperationType.REORDER and self.reorder_widget is not None:
            reorder_snapshot = self.reorder_widget.get_new_order()

        options = self._snapshot_options()
        # Lot 2.3 + 2.4 : on injecte les snapshots ``excel_files`` /
        # ``web_urls`` dans le dict ``options`` pour que le worker batch
        # les lise sans toucher aux attributs Tk.
        options["excel_files"] = list(self.excel_files)
        options["web_urls"] = list(self.web_urls)
        files_snapshot = list(self.files)
        image_files_snapshot = list(self.image_files)
        current_op = self.current_operation

        self.start_processing(
            self._execute_operation,
            current_op=current_op,
            files=files_snapshot,
            image_files=image_files_snapshot,
            output_dir=dest_dir,
            reorder_snapshot=reorder_snapshot,
            options=options,
        )

    def _execute_operation(
        self,
        current_op: OperationType,
        files: list[str],
        image_files: list[str],
        output_dir: str,
        reorder_snapshot: list[int] | None = None,
        options: dict[str, Any] | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[OperationResult]:
        """Execute the selected operation in a worker thread.

        All inputs are plain Python values (no Tk vars).
        """
        os.makedirs(output_dir, exist_ok=True)
        opts = options or {}

        if current_op in _BATCH_OPS:
            return self._execute_batch_op(
                current_op, files, image_files, output_dir, opts,
                progress_callback, is_cancelled,
            )

        return self._execute_per_file_loop(
            current_op,
            files,
            output_dir,
            reorder_snapshot,
            opts,
            progress_callback,
            is_cancelled,
        )

    # -- Batch entry -----------------------------------------------------
    def _execute_batch_op(
        self,
        op: OperationType,
        files: list[str],
        image_files: list[str],
        output_dir: str,
        options: dict[str, Any],
        progress_callback: Callable[[float, str], None] | None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[OperationResult]:
        """Single-call ops: IMAGES_TO_PDF, MERGE, WEB_TO_PDF.

        Audit RES-2 : on transmet ``is_cancelled`` aux toolkits qui le
        supportent (aujourd'hui : merge_pdfs). Le pre-check D-5 dans
        merge_pdfs devient ainsi actif et T-220 (Escape avant
        lancement engine) tient bien la promesse.
        """
        if progress_callback:
            progress_callback(10.0, "Démarrage...")
        # Pre-check rapide avant tout appel engine.
        if is_cancelled and is_cancelled():
            self.log_info("Operation batch annulee avant lancement")
            return []
        try:
            if op is OperationType.IMAGES_TO_PDF:
                output_path = os.path.join(output_dir, "images.pdf")
                # images_to_pdf n'accepte pas is_cancelled aujourd'hui
                # (op typiquement rapide). Pas de wiring necessaire.
                result = self.toolkit.images_to_pdf(list(image_files), output_path)
                if progress_callback:
                    progress_callback(100.0, "Terminé")
                return [result]
            elif op is OperationType.MERGE:
                output_path = os.path.join(output_dir, "merged.pdf")
                # Wiring du pre-check D-5 effectif (audit RES-2).
                result = self.toolkit.merge_pdfs(
                    files, output_path, is_cancelled=is_cancelled,
                )
                if progress_callback:
                    progress_callback(100.0, "Terminé")
                return [result]
            elif op is OperationType.WEB_TO_PDF:
                # Lot 2.4 (audit vocal #2) : multi-URLs supportées.
                urls = options.get("web_urls", [])
                if not urls:
                    # Fallback rétro-compat : ancien champ single
                    legacy = options.get("web_url", "")
                    if legacy and legacy not in ("https://", "http://"):
                        urls = [legacy]
                results: list[OperationResult] = []
                for i, url in enumerate(urls):
                    if is_cancelled and is_cancelled():
                        break
                    if progress_callback:
                        progress_callback((i + 1) / max(1, len(urls)) * 100.0, f"URL {i + 1}/{len(urls)}")
                    # Nom déduit du domaine pour éviter les collisions.
                    from urllib.parse import urlparse

                    host = urlparse(url).hostname or f"page_{i + 1}"
                    output_path = os.path.join(output_dir, f"{host.replace('.', '_')}.pdf")
                    results.append(self.toolkit.web_to_pdf(url, output_path))
                return results
            elif op is OperationType.EXCEL_TO_PDF:
                # Lot 2.3 (audit vocal #2) : multi-classeurs, un PDF par
                # classeur. Lit ``self.excel_files`` (snapshot dans
                # ``_run_operation`` → param ``excel_files``).
                xls_list = options.get("excel_files", [])
                results = []
                for i, xls in enumerate(xls_list):
                    if is_cancelled and is_cancelled():
                        break
                    if progress_callback:
                        progress_callback((i + 1) / max(1, len(xls_list)) * 100.0, f"Classeur {i + 1}/{len(xls_list)}")
                    base = Path(xls).stem
                    output_path = os.path.join(output_dir, f"{base}.pdf")
                    results.append(self.toolkit.excel_to_pdf(xls, output_path))
                return results
            else:
                return []
        except Exception as exc:
            # Logging from the worker thread itself is safe because
            # log_callback ultimately routes through ``self.after(0,
            # ...)``  inside MainWindow._on_log_entry.
            self.log_error(f"Erreur lors de l'opération: {exc}")
            return []

        if progress_callback:
            progress_callback(100.0, "Terminé")
        return [result]

    # -- Per-file loop ---------------------------------------------------
    def _execute_per_file_loop(
        self,
        op: OperationType,
        files: list[str],
        output_dir: str,
        reorder_snapshot: list[int] | None,
        options: dict[str, Any],
        progress_callback: Callable[[float, str], None] | None,
        is_cancelled: Callable[[], bool] | None,
    ) -> list[OperationResult]:
        """Iterate files, dispatching each one to the registered handler."""
        handler = self._per_file_handlers().get(op)
        if handler is None:
            return []

        results: list[OperationResult] = []
        total = len(files)
        for i, file_path in enumerate(files):
            if is_cancelled and is_cancelled():
                break
            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Traitement de {Path(file_path).name}")

            ctx = _OpContext(
                file_path=file_path,
                base_name=Path(file_path).stem,
                output_dir=output_dir,
                file_index=i,
                reorder_snapshot=reorder_snapshot,
                options=options,
            )
            try:
                result = handler(ctx)
            except Exception as exc:
                self.log_error(f"Erreur sur {ctx.base_name}: {exc}")
                continue

            if result is not None:
                results.append(result)
            if op in _FIRST_FILE_ONLY_OPS:
                break

        return results

    # -- Dispatch table --------------------------------------------------
    def _per_file_handlers(self) -> dict[OperationType, Callable[[_OpContext], OperationResult | None]]:
        """Map of per-file operations to their handler methods.

        Built lazily once per page instance (cheap dict literal).
        """
        return {
            OperationType.COMPRESS: self._handle_compress,
            OperationType.SPLIT: self._handle_split,
            OperationType.PDF_TO_IMAGES: self._handle_pdf_to_images,
            OperationType.EXTRACT_TEXT: self._handle_extract_text,
            OperationType.EXTRACT_IMAGES: self._handle_extract_images,
            OperationType.REPAIR: self._handle_repair,
            OperationType.PROTECT: self._handle_protect,
            OperationType.UNLOCK: self._handle_unlock,
            OperationType.WATERMARK: self._handle_watermark,
            OperationType.ROTATE: self._handle_rotate,
            OperationType.PDF_TO_WORD: self._handle_pdf_to_word,
            OperationType.PDF_TO_PPTX: self._handle_pdf_to_pptx,
            # EXCEL_TO_PDF déplacé en BATCH op (Lot 2.3 audit vocal #2) :
            # son entrée n'est plus dans ``self.files`` mais dans
            # ``self.excel_files`` -- traité dans ``_execute_batch_op``.
            OperationType.EXTRACT_FORM_FIELDS: self._handle_extract_form_fields,
            OperationType.PDF_INFO: self._handle_pdf_info,
            OperationType.EXTRACT_PAGES: self._handle_extract_pages,
            OperationType.REMOVE_PAGES: self._handle_remove_pages,
            OperationType.METADATA: self._handle_metadata,
            OperationType.REORDER: self._handle_reorder,
            # Audit Lot — handlers integres
            OperationType.OCR: self._handle_ocr,
            OperationType.PDF_TO_EXCEL: self._handle_pdf_to_excel,
            OperationType.PDF_TO_MARKDOWN: self._handle_pdf_to_markdown,
            OperationType.PDF_TO_PDFA: self._handle_pdf_to_pdfa,
            OperationType.SPLIT_BY_BOOKMARKS: self._handle_split_by_bookmarks,
            OperationType.SPLIT_BY_SIZE: self._handle_split_by_size,
            OperationType.SPLIT_BY_PATTERN: self._handle_split_by_pattern,
            OperationType.NUP_IMPOSITION: self._handle_nup_imposition,
            OperationType.BOOKLET: self._handle_booklet,
            OperationType.WATERMARK_IMAGE: self._handle_watermark_image,
            OperationType.WATERMARK_REMOVE: self._handle_watermark_remove,
            OperationType.XMP_METADATA: self._handle_xmp_metadata,
        }

    # -- Per-file handlers (one each) -----------------------------------
    # Each handler reads its inputs from ``ctx.options`` (a frozen dict
    # built on the UI thread) and never touches a Tk variable.
    def _handle_compress(self, ctx: _OpContext) -> OperationResult:
        level_map = {"Faible": CompressionLevel.LOW, "Moyen": CompressionLevel.MEDIUM, "Fort": CompressionLevel.HIGH}
        level = level_map.get(ctx.options.get("compress_level", "Moyen"), CompressionLevel.MEDIUM)
        output_path = os.path.join(ctx.output_dir, f"{ctx.base_name}_compressed.pdf")
        return self.toolkit.compress_pdf(
            ctx.file_path,
            output_path,
            level=level,
            image_quality=int(ctx.options.get("image_quality", 85)),
        )

    def _handle_split(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.split_pdf(
            ctx.file_path,
            ctx.output_dir,
            pages_per_file=int(ctx.options.get("pages_per_file", 1)),
        )

    def _handle_pdf_to_images(self, ctx: _OpContext) -> OperationResult:
        fmt = ImageFormat.PNG if ctx.options.get("image_format", "PNG") == "PNG" else ImageFormat.JPEG
        return self.toolkit.pdf_to_images(
            ctx.file_path,
            ctx.output_dir,
            format=fmt,
            dpi=int(ctx.options.get("dpi", 150)),
        )

    def _handle_extract_text(self, ctx: _OpContext) -> OperationResult:
        # Lot 3.6 (audit vocal #2) : format paramétrable (.txt par
        # défaut, .md ou .html disponibles). Le toolkit.extract_text
        # accepte n'importe quelle extension dans le chemin de sortie
        # -- le format est purement cosmétique côté nom de fichier.
        ext = ctx.options.get("extract_text_format", "txt")
        return self.toolkit.extract_text(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}.{ext}"),
        )

    def _handle_extract_images(self, ctx: _OpContext) -> OperationResult:
        # Lot 3.6 (audit vocal #2) : DPI min paramétrable -- les images
        # extraites par PyMuPDF gardent leur résolution native, mais on
        # peut filtrer celles en dessous d'un seuil. Pas de filter
        # backend côté toolkit pour l'instant -- on consigne juste le
        # DPI demandé dans les details du result pour traçabilité.
        result = self.toolkit.extract_images(ctx.file_path, ctx.output_dir)
        try:
            result.details["min_dpi_requested"] = int(ctx.options.get("extract_images_min_dpi", 0))
        except Exception:
            pass
        return result

    def _handle_repair(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.repair_pdf(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_repaired.pdf"),
        )

    def _handle_protect(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.protect_pdf(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_protected.pdf"),
            user_password=ctx.options.get("user_password", ""),
            owner_password=ctx.options.get("owner_password", ""),
        )

    def _handle_unlock(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.unlock_pdf(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_unlocked.pdf"),
            password=ctx.options.get("current_password", ""),
        )

    def _handle_watermark(self, ctx: _OpContext) -> OperationResult | None:
        """Filigrane unifie : route vers texte OU image selon le toggle."""
        kind = ctx.options.get("watermark_kind", "Texte")
        out_path = os.path.join(ctx.output_dir, f"{ctx.base_name}_watermarked.pdf")

        if kind == "Image":
            image_path = (ctx.options.get("watermark_image_path") or "").strip()
            if not image_path:
                self.log_error("Filigrane Image : sélectionnez d'abord une image (PNG/JPG).")
                return None
            return self.toolkit.add_image_watermark(
                ctx.file_path, out_path, image_path,
                anchor=ctx.options.get("watermark_anchor", "center"),
                scale=float(ctx.options.get("watermark_scale", 0.5)),
                opacity=float(ctx.options.get("watermark_opacity", 0.3)),
                rotation=int(ctx.options.get("watermark_rotation", "0") or 0),
                tile=bool(ctx.options.get("watermark_tile", False)),
            )

        # Mode Texte
        text = (ctx.options.get("watermark_text") or "").strip()
        if not text:
            self.log_error("Filigrane Texte : saisissez d'abord un texte.")
            return None
        return self.toolkit.add_watermark(
            ctx.file_path, out_path,
            text=text,
            opacity=float(ctx.options.get("watermark_opacity", 0.3)),
            rotation=int(ctx.options.get("watermark_rotation", "45") or 45),
            position=ctx.options.get("watermark_anchor", "center"),
        )

    def _handle_rotate(self, ctx: _OpContext) -> OperationResult:
        pages = self._parse_pages(ctx.options.get("rotate_pages", "all"))
        return self.toolkit.rotate_pages(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_rotated.pdf"),
            pages=pages,
            rotation=int(ctx.options.get("rotation", "90")),
        )

    def _handle_pdf_to_word(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.pdf_to_word(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}.docx"),
        )

    def _handle_pdf_to_pptx(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.pdf_to_pptx(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}.pptx"),
        )

    def _handle_excel_to_pdf(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.excel_to_pdf(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}.pdf"),
        )

    def _handle_extract_form_fields(self, ctx: _OpContext) -> OperationResult:
        fmt = ctx.options.get("form_export_format", "json")
        return self.toolkit.extract_form_fields(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_forms.{fmt}"),
            fmt,
        )

    def _handle_pdf_info(self, ctx: _OpContext) -> OperationResult:
        fmt = ctx.options.get("info_export_format", "json")
        return self.toolkit.export_pdf_info(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_info.{fmt}"),
            fmt,
        )

    def _handle_extract_pages(self, ctx: _OpContext) -> OperationResult | None:
        pages = self._parse_pages(ctx.options.get("selected_pages", ""))
        if not pages:
            # Audit log 2026-05-13 : la pré-validation côté ``_run_operation``
            # garantit qu'on n'arrive ici avec une sélection vide que dans des
            # cas de race-condition (rarissime). On rétrograde en debug pour
            # ne plus polluer le LogPanel avec 13 warnings identiques.
            self.log_debug(f"Aucune page valide pour {ctx.base_name} (pré-validation manquante)")
            return None
        return self.toolkit.extract_pages(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_extracted.pdf"),
            pages,
        )

    def _handle_remove_pages(self, ctx: _OpContext) -> OperationResult | None:
        pages = self._parse_pages(ctx.options.get("selected_pages", ""))
        if not pages:
            # idem _handle_extract_pages : pré-validation amont en place.
            self.log_debug(f"Aucune page valide pour {ctx.base_name} (pré-validation manquante)")
            return None
        return self.toolkit.remove_pages(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_cleaned.pdf"),
            pages,
        )

    def _handle_metadata(self, ctx: _OpContext) -> OperationResult | None:
        meta_snapshot = ctx.options.get("metadata", {}) or {}
        metadata = {key: value for key, value in meta_snapshot.items() if value and value.strip()}
        if not metadata:
            self.log_warning("Aucune métadonnée à modifier")
            return None
        return self.toolkit.set_metadata(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_metadata.pdf"),
            metadata,
        )

    def _handle_reorder(self, ctx: _OpContext) -> OperationResult | None:
        # The reorder widget is loaded from the FIRST file only.  Skip
        # subsequent files in the batch with a warning.
        if ctx.file_index > 0:
            self.log_warning(
                f"Réorganisation ignorée pour {ctx.base_name}: le widget est chargé avec le premier fichier uniquement."
            )
            return None
        if not ctx.reorder_snapshot:
            self.log_error("Aucun ordre de pages défini")
            return None
        return self.toolkit.reorder_pages(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_reordered.pdf"),
            list(ctx.reorder_snapshot),
        )

    # ================================================================
    # Audit Lot — Handlers integres dans ToolkitPage
    # ================================================================
    # Chaque handler delegue a la methode metier correspondante de
    # PDFToolkit (livree par feat/audit-implementations) avec des
    # valeurs par defaut sensees. Pour les options critiques
    # (pattern regex, image source...), on snapshote l'option depuis
    # l'UI via ctx.options (rempli par _snapshot_options).

    def _handle_ocr(self, ctx: _OpContext) -> OperationResult:
        # Note : la vérification Tesseract est faite UNE SEULE FOIS dans
        # _check_optional_deps_for_operation (avant le batch), pas ici
        # (sinon multi-workers logueraient en doublon).
        out_pdf = os.path.join(ctx.output_dir, f"{ctx.base_name}_ocr.pdf")
        out_txt = (
            os.path.join(ctx.output_dir, f"{ctx.base_name}_ocr.txt")
            if ctx.options.get("ocr_export_txt", True) else None
        )
        return self.toolkit.ocr_pdf(
            ctx.file_path,
            out_pdf,
            langs=ctx.options.get("ocr_langs", "fra+eng"),
            dpi=int(ctx.options.get("ocr_dpi", 300)),
            text_output_path=out_txt,
        )

    def _handle_pdf_to_excel(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.pdf_to_excel(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_tables.xlsx"),
            strategy=ctx.options.get("table_strategy", "auto"),
        )

    def _handle_pdf_to_markdown(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.pdf_to_markdown(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}.md"),
            write_images=bool(ctx.options.get("md_images", False)),
            page_chunks=bool(ctx.options.get("md_chunks", False)),
        )

    def _handle_pdf_to_pdfa(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.pdf_to_pdfa(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_pdfa.pdf"),
            level=ctx.options.get("pdfa_level", "2b"),
        )

    def _handle_split_by_bookmarks(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.split_by_bookmarks(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_signets"),
            level=int(ctx.options.get("toc_level", 1)),
            name_prefix=ctx.base_name,
        )

    def _handle_split_by_size(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.split_by_size(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_parts"),
            max_mb=float(ctx.options.get("max_mb", 25)),
        )

    def _handle_split_by_pattern(self, ctx: _OpContext) -> OperationResult | None:
        pattern = ctx.options.get("split_pattern", "").strip()
        if not pattern:
            self.log_error("Pattern regex requis pour Diviser par regex")
            return None
        return self.toolkit.split_by_pattern(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_pattern"),
            pattern=pattern,
            name_template=ctx.options.get("split_name", "{1}"),
        )

    def _handle_nup_imposition(self, ctx: _OpContext) -> OperationResult:
        n = int(ctx.options.get("nup_n", 4))
        return self.toolkit.make_nup(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_nup{n}.pdf"),
            n=n,
            paper=ctx.options.get("paper", "a4"),
        )

    def _handle_booklet(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.make_booklet(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_booklet.pdf"),
            paper=ctx.options.get("paper", "a4"),
        )

    def _handle_watermark_image(self, ctx: _OpContext) -> OperationResult | None:
        image_path = ctx.options.get("watermark_image_path", "").strip()
        if not image_path:
            self.log_error("Image requise pour Filigrane image")
            return None
        return self.toolkit.add_image_watermark(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_watermarked.pdf"),
            image_path,
            anchor=ctx.options.get("watermark_anchor", "center"),
            scale=float(ctx.options.get("watermark_scale", 0.5)),
            tile=bool(ctx.options.get("watermark_tile", False)),
        )

    def _handle_watermark_remove(self, ctx: _OpContext) -> OperationResult:
        return self.toolkit.remove_watermark(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_cleaned.pdf"),
            mode=ctx.options.get("watermark_remove_mode", "safe"),
        )

    def _handle_xmp_metadata(self, ctx: _OpContext) -> OperationResult:
        # Reuse metadata snapshot from the standard "Métadonnées" form
        meta_snapshot = ctx.options.get("metadata", {}) or {}
        # Map les champs UI vers les noms Dublin Core
        dc = {
            "title": meta_snapshot.get("title", ""),
            "creator": meta_snapshot.get("author", ""),
            "subject": meta_snapshot.get("subject", ""),
            "description": meta_snapshot.get("keywords", ""),
        }
        dc = {k: v for k, v in dc.items() if v}
        return self.toolkit.set_xmp_metadata(
            ctx.file_path,
            os.path.join(ctx.output_dir, f"{ctx.base_name}_xmp.pdf"),
            dc_fields=dc,
            license=ctx.options.get("xmp_license") or None,
        )

    def _parse_pages(self, pages_str: str) -> list[int]:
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

    def _handle_complete(self, result: TaskResult) -> None:
        """Handle operation complete -- delegates progress / button reset
        to :class:`BasePage._on_complete` and only fills in the per-op log
        summary here. Distinguishes :

          * tâche échouée (TaskStatus != COMPLETED) ;
          * tâche réussie mais sans résultat (cas dégénéré) ;
          * tâche réussie partiellement (X succès + Y échecs)  → ``SUCCESS``
            mais avec un message qui MENTIONNE les échecs ;
          * tâche entièrement réussie ;
          * tâche entièrement échouée.

        Avant cette correction, un lot 11 succès / 3 échecs affichait
        bêtement ``SUCCESS - Opération terminée : 11 fichier(s)`` juste
        après 3 lignes ``ERROR - Échec sur ...``. Le testeur lisait le
        SUCCESS final et concluait à tort que l'opération s'était bien
        passée alors que 3 fichiers étaient KO -- cf. pdftoolspro.log
        (entrées 2026-05-13 14:26).
        """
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

        success_results = [r for r in data if r and getattr(r, "success", False)]
        failures = [r for r in data if r and not getattr(r, "success", True)]

        for failure in failures:
            # OperationResult uses ``input_files`` (list), not
            # ``input_path`` like the page-specific result dataclasses
            # (HighlightResult / AnnotationResult / ...).  Fall back
            # through every plausible attribute so the failure log
            # surfaces a real filename instead of "?".
            input_name = _input_label(failure)
            err_msg = (
                getattr(failure, "error", None)
                or getattr(failure, "message", None)
                or "cause non remontée (voir lignes [PDFEngine] précédentes)"
            )
            self.log_error(f"Échec sur {input_name} : {err_msg}")

        n_ok = len(success_results)
        n_ko = len(failures)
        if n_ok and n_ko:
            # Cas mixte : ne pas afficher SUCCESS pur, c'était LE bug.
            if self.destination_panel is not None:
                self.destination_panel.set_progress(
                    100,
                    f"Terminé — {n_ok} OK · {n_ko} échec(s)",
                )
            # WARNING (et non SUCCESS) : succès partiel reste un signal
            # à investiguer, lecture LogPanel filtrée sur WARNING/ERROR.
            self.log_warning(
                f"Opération terminée avec échecs : {n_ok} succès / {n_ko} échec(s)"
            )
        elif n_ok:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(100, f"Terminé — {n_ok} fichier(s) traité(s)")
            self.log_success(f"Opération terminée : {n_ok} fichier(s)")
        else:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, f"Échec sur {n_ko} fichier(s)")
            self.log_error(f"Opération échouée pour les {n_ko} fichier(s)")

    def _create_web_to_pdf_options(self) -> None:
        """Create web to PDF options.

        Lot 2.4 (audit vocal #2) : pareil que ``_create_excel_to_pdf_options``
        en logique mais avec saisie d'URL au lieu de filedialog. La
        liste des URLs est stockée dans ``self.web_urls`` (multi-URLs
        supportées : un PDF par URL ajoutée).
        """
        container = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)

        ctk.CTkLabel(
            container,
            text="URLs à convertir en PDF",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        # Saisie + bouton + Ajouter
        entry_row = ctk.CTkFrame(container, fg_color="transparent")
        entry_row.pack(fill="x", pady=(0, 6))

        self.web_url = ctk.StringVar(value="https://")
        url_entry = ctk.CTkEntry(
            entry_row,
            textvariable=self.web_url,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: https://fr.wikipedia.org/wiki/PDF",
        )
        url_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        url_entry.bind("<Return>", lambda _e: self._add_web_url())

        ctk.CTkButton(
            entry_row,
            text="+ Ajouter",
            width=90,
            height=28,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 11),
            command=self._add_web_url,
        ).pack(side="right")

        # Buttons row (vider)
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Vider",
            height=28,
            width=70,
            fg_color=self.colors.surface,
            hover_color=self.colors.error,
            font=("Segoe UI", 11),
            command=self._clear_web_urls,
        ).pack(side="left")

        self.urls_list_frame = ctk.CTkScrollableFrame(
            container,
            fg_color=self.colors.bg_dark,
            height=140,
            corner_radius=8,
        )
        self.urls_list_frame.pack(fill="both", expand=True, pady=(0, 6))

        self.urls_count_label = ctk.CTkLabel(
            container,
            text="0 URL(s) ajoutée(s)",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        )
        self.urls_count_label.pack(anchor="w")

        ctk.CTkLabel(
            container,
            text="Astuce : tape Entrée dans le champ pour ajouter rapidement. Une URL = un PDF en sortie.",
            font=("Segoe UI", 9),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        ).pack(anchor="w")

        self._refresh_urls_list()

    def _add_web_url(self) -> None:
        """Ajoute l'URL courante à ``self.web_urls`` si elle est valide."""
        url = (self.web_url.get() or "").strip()
        if not url or url == "https://" or url == "http://":
            self.log_warning("URL vide ou incomplète")
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        if url in self.web_urls:
            self.log_info(f"URL déjà ajoutée : {url}")
            return
        self.web_urls.append(url)
        self.web_url.set("https://")
        self._refresh_urls_list()

    def _clear_web_urls(self) -> None:
        self.web_urls = []
        self._refresh_urls_list()

    def _remove_web_url(self, url: str) -> None:
        if url in self.web_urls:
            self.web_urls.remove(url)
            self._refresh_urls_list()

    def _refresh_urls_list(self) -> None:
        if not hasattr(self, "urls_list_frame"):
            return
        for widget in self.urls_list_frame.winfo_children():
            widget.destroy()

        if not self.web_urls:
            ctk.CTkLabel(
                self.urls_list_frame,
                text="Aucune URL ajoutée",
                font=("Segoe UI", 11),
                text_color=self.colors.text_muted,
            ).pack(pady=20)
        else:
            for i, url in enumerate(self.web_urls):
                row = ctk.CTkFrame(self.urls_list_frame, fg_color="transparent")
                row.pack(fill="x", pady=2, padx=4)

                ctk.CTkLabel(
                    row,
                    text=f"{i + 1}. {url}",
                    font=("Segoe UI", 10),
                    text_color=self.colors.text_primary,
                    anchor="w",
                ).pack(side="left", fill="x", expand=True)

                ctk.CTkButton(
                    row,
                    text="X",
                    width=24,
                    height=22,
                    fg_color=self.colors.surface,
                    hover_color=self.colors.error,
                    font=("Segoe UI", 10),
                    command=lambda u=url: self._remove_web_url(u),
                ).pack(side="right")

        self.urls_count_label.configure(text=f"{len(self.web_urls)} URL(s) ajoutée(s)")
        if self.current_operation == OperationType.WEB_TO_PDF and self.web_urls:
            self.set_run_enabled(True)

    def _create_extract_forms_options(self) -> None:
        """Create extract form fields options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format d'export",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.form_export_format = ctk.StringVar(value="json")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["json", "csv", "txt"],
            variable=self.form_export_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
        ).pack(fill="x")

    def _create_pdf_info_options(self) -> None:
        """Create PDF info options."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format d'export",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.info_export_format = ctk.StringVar(value="json")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["json", "html", "txt"],
            variable=self.info_export_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
        ).pack(fill="x")

    def _create_images_to_pdf_options(self) -> None:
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
            text="Images à inclure dans le PDF",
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
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 11),
            command=self._add_images,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Vider",
            height=32,
            width=70,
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
            text="Formats acceptés : PNG, JPG, JPEG, BMP, TIFF, WEBP",
            font=("Segoe UI", 9),
            text_color=self.colors.text_muted,
        ).pack(anchor="w")

        # Refresh display (in case user switched away and came back with
        # images already in the list)
        self._refresh_images_list()

    def _add_images(self) -> None:
        """Open file dialog to add image files."""
        from tkinter import filedialog

        files = filedialog.askopenfilenames(
            title="Sélectionner des images",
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

    def _clear_images(self) -> None:
        """Clear the image file list."""
        self.image_files = []
        self._refresh_images_list()

    def _remove_image(self, path: str) -> None:
        """Remove one image from the list."""
        if path in self.image_files:
            self.image_files.remove(path)
            self._refresh_images_list()

    def _refresh_images_list(self) -> None:
        """Repopulate the image list widget from self.image_files."""
        if not hasattr(self, "images_list_frame"):
            return
        for widget in self.images_list_frame.winfo_children():
            widget.destroy()

        if not self.image_files:
            ctk.CTkLabel(
                self.images_list_frame,
                text="Aucune image sélectionnée",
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
                    text="X",
                    width=24,
                    height=22,
                    fg_color=self.colors.surface,
                    hover_color=self.colors.error,
                    font=("Segoe UI", 10),
                    command=lambda p=path: self._remove_image(p),
                ).pack(side="right")

        self.images_count_label.configure(text=f"{len(self.image_files)} image(s) sélectionnée(s)")
        # Enable the main run button (on the shared destination panel)
        # as soon as the user has images loaded, even if no PDF is
        # selected in the left panel.
        if self.current_operation == OperationType.IMAGES_TO_PDF and self.image_files:
            self.set_run_enabled(True)

    # ------------------------------------------------------------------
    # Excel → PDF dedicated selector (Lot 2.3, audit vocal #2)
    # ------------------------------------------------------------------
    def _create_excel_to_pdf_options(self) -> None:
        """Dedicated Excel selector for the EXCEL_TO_PDF operation.

        Identique au pattern Images→PDF mais pour des classeurs Excel
        (``.xlsx`` / ``.xls``). Le panneau ``FileListPanel`` principal
        à gauche n'accepte que des PDFs ; on offre donc un sélecteur
        dédié dans les options à droite, stockant la sélection dans
        ``self.excel_files``.
        """
        container = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)

        ctk.CTkLabel(
            container,
            text="Classeurs Excel à convertir en PDF",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        # Buttons row
        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="+ Ajouter des Excels",
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 11),
            command=self._add_excels,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Vider",
            height=32,
            width=70,
            fg_color=self.colors.surface,
            hover_color=self.colors.error,
            font=("Segoe UI", 11),
            command=self._clear_excels,
        ).pack(side="left")

        self.excels_list_frame = ctk.CTkScrollableFrame(
            container,
            fg_color=self.colors.bg_dark,
            height=160,
            corner_radius=8,
        )
        self.excels_list_frame.pack(fill="both", expand=True, pady=(0, 6))

        self.excels_count_label = ctk.CTkLabel(
            container,
            text="0 classeur(s) sélectionné(s)",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        )
        self.excels_count_label.pack(anchor="w")

        ctk.CTkLabel(
            container,
            text="Formats acceptés : XLSX, XLS, XLSM (un PDF est produit par classeur).",
            font=("Segoe UI", 9),
            text_color=self.colors.text_muted,
        ).pack(anchor="w")

        self._refresh_excels_list()

    def _add_excels(self) -> None:
        """File dialog → ajout dans ``self.excel_files``."""
        from tkinter import filedialog

        files = filedialog.askopenfilenames(
            title="Sélectionner des fichiers Excel",
            filetypes=[
                ("Excel", "*.xlsx *.xls *.xlsm"),
                ("XLSX", "*.xlsx"),
                ("XLS", "*.xls"),
                ("XLSM (macros)", "*.xlsm"),
                ("Tous les fichiers", "*.*"),
            ],
        )
        if not files:
            return
        for f in files:
            normalized = os.path.normpath(f)
            if normalized not in self.excel_files:
                self.excel_files.append(normalized)
        self._refresh_excels_list()

    def _clear_excels(self) -> None:
        self.excel_files = []
        self._refresh_excels_list()

    def _remove_excel(self, path: str) -> None:
        if path in self.excel_files:
            self.excel_files.remove(path)
            self._refresh_excels_list()

    def _refresh_excels_list(self) -> None:
        if not hasattr(self, "excels_list_frame"):
            return
        for widget in self.excels_list_frame.winfo_children():
            widget.destroy()

        if not self.excel_files:
            ctk.CTkLabel(
                self.excels_list_frame,
                text="Aucun classeur sélectionné",
                font=("Segoe UI", 11),
                text_color=self.colors.text_muted,
            ).pack(pady=20)
        else:
            for i, path in enumerate(self.excel_files):
                row = ctk.CTkFrame(self.excels_list_frame, fg_color="transparent")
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
                    text="X",
                    width=24,
                    height=22,
                    fg_color=self.colors.surface,
                    hover_color=self.colors.error,
                    font=("Segoe UI", 10),
                    command=lambda p=path: self._remove_excel(p),
                ).pack(side="right")

        self.excels_count_label.configure(text=f"{len(self.excel_files)} classeur(s) sélectionné(s)")
        if self.current_operation == OperationType.EXCEL_TO_PDF and self.excel_files:
            self.set_run_enabled(True)

    # ------------------------------------------------------------------
    # Extract text / images options (Lot 3.6, audit vocal #2)
    # ------------------------------------------------------------------
    def _create_extract_text_options(self) -> None:
        """Options pour ``EXTRACT_TEXT`` : format de sortie au choix."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Format de sortie",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.extract_text_format = ctk.StringVar(value="txt")
        ctk.CTkSegmentedButton(
            self.specific_options_frame,
            values=["txt", "md", "html"],
            variable=self.extract_text_format,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            self.specific_options_frame,
            text="• txt : texte brut, idéal pour le grep / OCR\n"
            "• md  : Markdown, conserve les paragraphes\n"
            "• html : balisage simple (lien & emphase préservés)",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            anchor="w",
            wraplength=380,
            justify="left",
        ).pack(anchor="w")

    def _create_extract_images_options(self) -> None:
        """Options pour ``EXTRACT_IMAGES`` : DPI minimum de filtre."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="DPI minimum (filtre les vignettes)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        dpi_row = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        dpi_row.pack(fill="x", pady=(0, 8))

        self.extract_images_min_dpi = ctk.IntVar(value=0)
        ctk.CTkSlider(
            dpi_row,
            from_=0,
            to=300,
            number_of_steps=30,
            variable=self.extract_images_min_dpi,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        self._dpi_label = ctk.CTkLabel(
            dpi_row,
            text="0 (toutes)",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=80,
        )
        self._dpi_label.pack(side="right")
        self.extract_images_min_dpi.trace_add(
            "write",
            lambda *_: self._dpi_label.configure(
                text=f"{self.extract_images_min_dpi.get()} dpi" if self.extract_images_min_dpi.get() else "0 (toutes)"
            ),
        )

        ctk.CTkLabel(
            self.specific_options_frame,
            text="0 = toutes les images. 100+ = filtre les vignettes / icônes.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            anchor="w",
            wraplength=380,
            justify="left",
        ).pack(anchor="w")

    def _create_reorder_options(self) -> None:
        """Interactive drag-and-drop page reorder widget."""
        container = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        container.pack(fill="both", expand=True)

        ctk.CTkLabel(
            container,
            text="Réorganisation des pages",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        self.reorder_widget = PageReorderPanel(container)
        self.reorder_widget.pack(fill="both", expand=True, pady=4)

        ctk.CTkLabel(
            container,
            text="Glisse chaque page ou utilise les boutons < / > pour réordonner.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        hint = ctk.CTkLabel(
            container,
            text="L'ordre affiché sera appliqué au premier fichier sélectionné.",
            font=("Segoe UI", 9),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        )
        hint.pack(anchor="w")

        # If a file is already selected, load it immediately
        if self.files:
            count = self.reorder_widget.load_pdf(self.files[0])
            self.log_info(f"Réorganisation : {count} page(s) chargée(s) depuis {Path(self.files[0]).name}")

    # ================================================================
    # Audit Lot — Options creators pour les nouvelles operations
    # ================================================================

    def _option_label(self, text: str, *, bold: bool = True) -> ctk.CTkLabel:
        """Helper : crée un label d'option avec le style standard."""
        return ctk.CTkLabel(
            self.specific_options_frame,
            text=text,
            font=("Segoe UI", 12, "bold" if bold else "normal"),
            text_color=self.colors.text_primary,
        )

    def _option_hint(self, text: str) -> ctk.CTkLabel:
        """Helper : label d'aide sous une option.

        Le wraplength est volontairement étroit (320 px) pour rester
        sous la largeur visible du panneau d'options (la frame parent
        fait ~360 px utiles après padding). Au-dessus, le texte
        déborde à gauche/droite et le 1er caractère est tronqué.
        """
        return ctk.CTkLabel(
            self.specific_options_frame,
            text=text,
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=320,
            justify="left",
            anchor="w",
        )

    def _create_ocr_options(self) -> None:
        """T1 — Options OCR avec vérification Tesseract."""
        # ---- Bouton de vérification d'installation Tesseract ----
        check_row = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        check_row.pack(fill="x", pady=(0, 8))

        ctk.CTkButton(
            check_row,
            text="🔍 Vérifier l'installation Tesseract",
            command=self._check_tesseract_installation,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
        ).pack(side="left")

        self.ocr_install_label = ctk.CTkLabel(
            check_row, text="Non vérifié",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
        )
        self.ocr_install_label.pack(side="left", padx=(8, 0))

        # Vérification automatique à l'ouverture des options
        self._check_tesseract_installation(silent=True)

        # ---- Langues ----
        self._option_label("Langues à reconnaître").pack(anchor="w", pady=(0, 4))
        self.ocr_langs = ctk.StringVar(value="fra+eng")
        ctk.CTkEntry(
            self.specific_options_frame, textvariable=self.ocr_langs, width=200,
            placeholder_text="fra+eng",
        ).pack(anchor="w", pady=(0, 4))
        self._option_hint(
            "Codes Tesseract joints par « + ». Exemples : "
            "« fra » (français seul), « eng » (anglais seul), "
            "« fra+eng » (français + anglais), « deu » (allemand)."
        ).pack(anchor="w", pady=(0, 12))

        # ---- DPI ----
        self._option_label("Résolution DPI").pack(anchor="w", pady=(0, 4))
        self.ocr_dpi = ctk.IntVar(value=300)
        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=["150", "300", "600"],
            variable=ctk.StringVar(value="300"),
            command=lambda v: self.ocr_dpi.set(int(v)),
            selected_color=self.colors.primary,
        ).pack(anchor="w")
        self._option_hint(
            "150 = rapide mais précision réduite. 300 = recommandé "
            "(équilibre vitesse/qualité). 600 = lent mais haute précision "
            "pour les scans dégradés."
        ).pack(anchor="w", pady=(4, 8))

        # ---- Sortie texte (.txt) ----
        # Active par defaut maintenant : la plupart des utilisateurs
        # veulent recuperer le texte reconnu en plus du PDF cherchable.
        self.ocr_export_txt = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            self.specific_options_frame,
            text="Aussi exporter le texte reconnu dans un fichier .txt",
            variable=self.ocr_export_txt,
            fg_color=self.colors.primary,
            font=("Segoe UI", 11),
        ).pack(anchor="w", pady=(4, 0))
        self._option_hint(
            "Le PDF de sortie reste cherchable (couche texte invisible "
            "intégrée dans chaque page). En plus, un fichier {nom}_ocr.txt "
            "est créé à côté avec le texte brut séparé par « --- Page N ---»."
        ).pack(anchor="w", pady=(4, 8))

        # Info pédagogique : confirmer l'intégration dans l'image
        ctk.CTkLabel(
            self.specific_options_frame,
            text="ℹ️ Le texte est intégré comme un calque INVISIBLE sur chaque page : "
                 "le rendu visuel d'origine est conservé à 100 %, mais la sélection "
                 "et la recherche fonctionnent.",
            font=("Segoe UI", 10, "italic"),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

    def _check_tesseract_installation(self, silent: bool = False) -> bool:
        """Vérifie si Tesseract est installé et met à jour l'indicateur UI.

        Args:
            silent: si True, ne log rien dans le LogPanel (mode init).
                Si False, affiche un message dans les logs.

        Returns:
            True si Tesseract est trouvé, False sinon.
        """
        try:
            # Depuis src/ui/pages/, le module ocr est dans src/modules/ocr.py
            from ...modules.ocr import is_available, locate_tesseract
        except ImportError as e:
            if not silent:
                self.log_error(f"Module OCR introuvable : {e}")
            return False

        available, missing = is_available()
        tess_path = locate_tesseract()

        if not hasattr(self, "ocr_install_label") or not self.ocr_install_label.winfo_exists():
            # Label non encore créé (appel précoce)
            pass

        if available and tess_path:
            msg = f"✅ Tesseract trouvé : {tess_path}"
            color = "#10b981"  # vert
            if hasattr(self, "ocr_install_label") and self.ocr_install_label.winfo_exists():
                self.ocr_install_label.configure(text=f"✅ Installé ({Path(tess_path).name})", text_color=color)
            if not silent:
                self.log_success(msg)
            return True
        else:
            details = " et ".join(missing) if missing else "introuvable sur le système"
            msg = f"❌ Tesseract non installé : {details}"
            color = "#ef4444"  # rouge
            if hasattr(self, "ocr_install_label") and self.ocr_install_label.winfo_exists():
                self.ocr_install_label.configure(text="❌ Non installé — voir aide", text_color=color)
            if not silent:
                self.log_error(msg)
                self.log_info(
                    "Pour installer : 1) Télécharger l'installateur depuis "
                    "https://github.com/UB-Mannheim/tesseract/wiki, "
                    "2) Installer en cochant « Add to PATH », "
                    "3) Cliquer à nouveau sur « Vérifier »."
                )
            return False

    def _create_pdf_to_excel_options(self) -> None:
        """T2 — Options PDF -> Excel."""
        self._option_label("Stratégie de détection").pack(anchor="w", pady=(0, 4))
        # Mapping affichage francais -> valeur interne (preserve l'API metier)
        STRATEGY_FR_TO_EN = {"Auto": "auto", "Bordures": "lattice", "Espacement": "stream"}
        self.table_strategy_display = ctk.StringVar(value="Auto")
        self.table_strategy = ctk.StringVar(value="auto")

        def _sync_strategy(*_):
            self.table_strategy.set(STRATEGY_FR_TO_EN[self.table_strategy_display.get()])
        self.table_strategy_display.trace_add("write", _sync_strategy)

        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=list(STRATEGY_FR_TO_EN.keys()),
            variable=self.table_strategy_display, selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))
        self._option_hint(
            "Auto : essaie Bordures puis bascule sur Espacement. "
            "Bordures : tables avec lignes visibles. Espacement : "
            "détection par alignement spatial."
        ).pack(anchor="w")

    def _create_pdf_to_markdown_options(self) -> None:
        """Options PDF -> Markdown (1 seul fichier .md par PDF)."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Un seul fichier .md est produit par PDF",
            font=("Segoe UI", 11, "italic"),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(0, 8))

        self.md_images = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.specific_options_frame,
            text="Extraire aussi les images (dossier _assets/ à côté du .md)",
            variable=self.md_images,
        ).pack(anchor="w", pady=(0, 6))

        # md_chunks était une option pour générer 1 .md par page : source
        # de confusion (l'utilisateur s'attend à 1 fichier par PDF).
        # Désactivé en interne par défaut (md_chunks=False).
        self.md_chunks = ctk.BooleanVar(value=False)

        self._option_hint(
            "Conversion structurée via pymupdf4llm. Titres, listes, tableaux "
            "et liens sont préservés. Sans extraction d'images, le Markdown "
            "est léger — idéal pour LLM / pipelines IA."
        ).pack(anchor="w", pady=(8, 0))

    def _create_pdf_to_pdfa_options(self) -> None:
        """T4 — Options PDF/A."""
        self._option_label("Niveau de conformité").pack(anchor="w", pady=(0, 4))
        self.pdfa_level = ctk.StringVar(value="2b")
        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=["1b", "2b", "2u", "3b"],
            variable=self.pdfa_level, selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))
        self._option_hint(
            "1b = texte uniquement (le plus strict). 2b = autorise JPEG2000/transparence (recommandé). "
            "3b = autorise les pièces jointes (factures électroniques FR)."
        ).pack(anchor="w")

    def _create_split_by_bookmarks_options(self) -> None:
        """T8 — Options split par signets."""
        self._option_label("Niveau de signets à considérer").pack(anchor="w", pady=(0, 4))
        self.toc_level = ctk.IntVar(value=1)
        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=["1", "2", "3"],
            variable=ctk.StringVar(value="1"),
            command=lambda v: self.toc_level.set(int(v)),
            selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))
        self._option_hint(
            "Niveau 1 = parties principales. Niveau 2 = chapitres. "
            "Nécessite que le PDF contienne une table des matières."
        ).pack(anchor="w")

    def _create_split_by_size_options(self) -> None:
        """T9 — Options split par taille."""
        self._option_label("Taille maximale par part (Mo)").pack(anchor="w", pady=(0, 4))
        self.max_mb = ctk.DoubleVar(value=25)
        row = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        row.pack(fill="x", pady=(0, 8))
        ctk.CTkEntry(row, textvariable=self.max_mb, width=80).pack(side="left")
        for preset in (10, 25, 50):
            ctk.CTkButton(
                row, text=f"{preset}", width=50,
                fg_color=self.colors.surface,
                command=lambda p=preset: self.max_mb.set(float(p)),
            ).pack(side="left", padx=4)
        self._option_hint(
            "Préréglages : 10 Mo (Gmail), 25 Mo (Outlook), 50 Mo (personnalisé). "
            "Algorithme glouton : ajoute des pages tant que la taille reste sous la limite."
        ).pack(anchor="w")

    def _create_split_by_pattern_options(self) -> None:
        """Options split par motif (regex)."""
        self._option_label("Motif de recherche").pack(anchor="w", pady=(0, 4))
        self.split_pattern = ctk.StringVar(value="")
        ctk.CTkEntry(
            self.specific_options_frame, textvariable=self.split_pattern,
            placeholder_text="Cliquer sur un exemple ci-dessous, puis ajuster si besoin",
            width=380,
        ).pack(fill="x", pady=(0, 6))

        # ---- Bibliothèque d'exemples cliquables (1 clic = insertion) ----
        self._option_label("Exemples prêts à l'emploi (cliquer pour insérer)", bold=False).pack(
            anchor="w", pady=(4, 4)
        )
        examples = [
            # (label, motif regex, nom suggéré)
            ("Factures (N°123)", r"^FACTURE N°(\d+)", "facture_{1}"),
            ("Chapitres", r"^CHAPITRE\s+(\d+|[IVXLCDM]+)", "chapitre_{1}"),
            ("Relevés mensuels (MM/AAAA)", r"RELEVÉ DU (\d{2})[/-](\d{4})", "releve_{2}_{1}"),
            ("Bulletins de paie", r"BULLETIN.*?(\d{4})[-_](\d{2})", "paie_{1}_{2}"),
            ("Pages numérotées", r"^Page\s+(\d+)\s+sur\s+\d+", "page_{1}"),
            ("Sections (1.2.3)", r"^(\d+\.\d+(?:\.\d+)?)\s+\S+", "section_{1}"),
            ("Devis (DV-2026-001)", r"^DEVIS\s+(DV-\d{4}-\d+)", "devis_{1}"),
            ("Date ISO en début (AAAA-MM-JJ)", r"^(\d{4}-\d{2}-\d{2})", "date_{1}"),
        ]

        examples_frame = ctk.CTkScrollableFrame(
            self.specific_options_frame,
            height=140,
            fg_color=self.colors.bg_light,
            corner_radius=6,
        )
        examples_frame.pack(fill="x", pady=(0, 8))

        def _insert_example(motif: str, name_tpl: str) -> None:
            self.split_pattern.set(motif)
            self.split_name.set(name_tpl)

        for label, motif, name_tpl in examples:
            row = ctk.CTkFrame(examples_frame, fg_color="transparent")
            row.pack(fill="x", padx=4, pady=2)
            ctk.CTkButton(
                row,
                text=f"→ {label}",
                anchor="w",
                width=160,
                height=24,
                font=("Segoe UI", 11),
                fg_color=self.colors.surface,
                hover_color=self.colors.surface_hover,
                command=lambda m=motif, n=name_tpl: _insert_example(m, n),
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=motif,
                font=("Consolas", 10),
                text_color=self.colors.text_muted,
                anchor="w",
            ).pack(side="left", padx=(8, 0), fill="x", expand=True)

        # ---- Modèle de nom ----
        self._option_label("Modèle de nom de fichier").pack(anchor="w", pady=(4, 4))
        self.split_name = ctk.StringVar(value="{1}")
        ctk.CTkEntry(
            self.specific_options_frame, textvariable=self.split_name, width=200,
        ).pack(anchor="w")
        self._option_hint(
            "{1}, {2}… = groupes capturés (parenthèses dans le motif). "
            "{n} = numéro d'ordre. {page} = numéro de page."
        ).pack(anchor="w", pady=(8, 0))

    def _create_imposition_options(self, op_id: str) -> None:
        """Options Imposition N-up (et Livret comme cas particulier).

        N-up et Livret sont 2 modes DIFFÉRENTS d'imposition :

        - N-up   : on place plusieurs pages source côte à côte sur
                   une grande feuille (économie d'impression).
                   La feuille imprimée se lit normalement (pages 1, 2,
                   3, 4 dans l'ordre de lecture).
        - Livret : on réordonne les pages en imposition livret pour
                   impression recto-verso. Après pliage central, on
                   obtient un livret broché lisible page par page.
        """
        if op_id == "nup_imposition":
            # ---- Mode N-up : feuille A4 avec N pages réduites ----
            ctk.CTkLabel(
                self.specific_options_frame,
                text="Mode N-up — économie d'encre",
                font=("Segoe UI", 12, "bold"),
                text_color=self.colors.text_primary,
            ).pack(anchor="w", pady=(0, 2))
            self._option_hint(
                "Place N pages source réduites sur 1 feuille A4 (lecture normale). "
                "Idéal pour imprimer un cours en condensé."
            ).pack(anchor="w", pady=(0, 8))

            self._option_label("Nombre de pages par feuille").pack(anchor="w", pady=(0, 4))
            self.nup_n = ctk.IntVar(value=4)
            ctk.CTkSegmentedButton(
                self.specific_options_frame, values=["2", "4", "6", "8", "9", "16"],
                variable=ctk.StringVar(value="4"),
                command=lambda v: self.nup_n.set(int(v)),
                selected_color=self.colors.primary,
            ).pack(fill="x", pady=(0, 8))
        else:
            # ---- Mode Livret : imposition pour brochure pliée ----
            ctk.CTkLabel(
                self.specific_options_frame,
                text="Mode Livret — brochure pliée",
                font=("Segoe UI", 12, "bold"),
                text_color=self.colors.text_primary,
            ).pack(anchor="w", pady=(0, 2))
            self._option_hint(
                "Réorganise les pages selon l'ordre d'imposition livret "
                "(ex. pour un PDF de 8 pages : 8-1, 2-7, 6-3, 4-5). "
                "Imprimer recto-verso bord LONG, plier au centre = livret lisible."
            ).pack(anchor="w", pady=(0, 8))

        self._option_label("Format papier").pack(anchor="w", pady=(0, 4))
        self.paper = ctk.StringVar(value="a4")
        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=["a4", "letter"],
            variable=self.paper, selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))

    def _create_watermark_image_options(self) -> None:
        """T22 — Options filigrane image."""
        from tkinter import filedialog

        self._option_label("Image source (PNG/JPG)").pack(anchor="w", pady=(0, 4))
        self.watermark_image_path = ctk.StringVar(value="")
        row = ctk.CTkFrame(self.specific_options_frame, fg_color="transparent")
        row.pack(fill="x", pady=(0, 8))
        ctk.CTkEntry(row, textvariable=self.watermark_image_path).pack(
            side="left", fill="x", expand=True, padx=(0, 4)
        )

        def _pick():
            p = filedialog.askopenfilename(
                filetypes=[("Images", "*.png *.jpg *.jpeg"), ("Tous", "*.*")]
            )
            if p:
                self.watermark_image_path.set(p)

        ctk.CTkButton(row, text="...", width=40, command=_pick).pack(side="left")

        self._option_label("Ancrage").pack(anchor="w", pady=(0, 4))
        # Mapping affichage francais -> valeur interne anglais (preserve l'API metier)
        ANCHOR_FR_TO_EN = {
            "Haut-Gauche": "top-left", "Haut-Centre": "top-center", "Haut-Droite": "top-right",
            "Milieu-Gauche": "middle-left", "Centre": "center", "Milieu-Droite": "middle-right",
            "Bas-Gauche": "bottom-left", "Bas-Centre": "bottom-center", "Bas-Droite": "bottom-right",
        }
        self._anchor_fr_to_en = ANCHOR_FR_TO_EN
        self.watermark_anchor_display = ctk.StringVar(value="Centre")
        self.watermark_anchor = ctk.StringVar(value="center")

        def _sync_anchor(*_):
            self.watermark_anchor.set(ANCHOR_FR_TO_EN[self.watermark_anchor_display.get()])
        self.watermark_anchor_display.trace_add("write", _sync_anchor)

        ctk.CTkOptionMenu(
            self.specific_options_frame,
            values=list(ANCHOR_FR_TO_EN.keys()),
            variable=self.watermark_anchor_display,
        ).pack(anchor="w", pady=(0, 8))

        self._option_label("Échelle (proportion de la largeur)").pack(anchor="w", pady=(0, 4))
        self.watermark_scale = ctk.DoubleVar(value=0.5)
        ctk.CTkEntry(
            self.specific_options_frame, textvariable=self.watermark_scale, width=80,
        ).pack(anchor="w")

        self.watermark_tile = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.specific_options_frame, text="Mode mosaïque (motif anti-copie)",
            variable=self.watermark_tile,
        ).pack(anchor="w", pady=(8, 0))

    def _create_watermark_remove_options(self) -> None:
        """T23 — Options suppression filigrane."""
        self._option_label("Mode de suppression").pack(anchor="w", pady=(0, 4))
        # Mapping affichage francais -> valeur interne anglais (preserve l'API metier)
        REMOVE_FR_TO_EN = {"Sûr": "safe", "Heuristique": "heuristic"}
        self.watermark_remove_mode_display = ctk.StringVar(value="Sûr")
        self.watermark_remove_mode = ctk.StringVar(value="safe")

        def _sync_remove(*_):
            self.watermark_remove_mode.set(REMOVE_FR_TO_EN[self.watermark_remove_mode_display.get()])
        self.watermark_remove_mode_display.trace_add("write", _sync_remove)

        ctk.CTkSegmentedButton(
            self.specific_options_frame, values=list(REMOVE_FR_TO_EN.keys()),
            variable=self.watermark_remove_mode_display, selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))
        self._option_hint(
            "Sûr : retire uniquement les filigranes ajoutés par PDF Tools "
            "(tagués). Heuristique : retire les images récurrentes "
            "présentes sur ≥ 80 % des pages (à vérifier visuellement après coup)."
        ).pack(anchor="w")

    def _create_xmp_metadata_options(self) -> None:
        """T24 — Options XMP. Réutilise les champs métadonnées standards."""
        ctk.CTkLabel(
            self.specific_options_frame,
            text="Les champs Titre/Auteur/Sujet ci-dessous (mêmes que Métadonnées) "
                 "seront écrits en Dublin Core. Choisissez une licence CC en plus si besoin.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        # Reuse l'editeur metadata existant
        self._create_metadata_options()

        # Licence CC
        self._option_label("Licence Creative Commons (optionnel)").pack(anchor="w", pady=(12, 4))
        self.xmp_license = ctk.StringVar(value="")
        ctk.CTkOptionMenu(
            self.specific_options_frame,
            values=["", "CC0", "CC-BY", "CC-BY-SA", "CC-BY-NC",
                    "CC-BY-ND", "CC-BY-NC-SA", "CC-BY-NC-ND"],
            variable=self.xmp_license,
        ).pack(anchor="w")

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []
