"""
PDF Toolkit Module - Comprehensive PDF operations.
Consolidated from PDF Toolkit functionality.
"""

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

try:
    import fitz

    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

# Preference pour pypdf (PyPDF2 deprecated). PdfMerger n'existe plus
# dans pypdf 5+ -- ce module ne l'utilise pas directement de toute
# facon (merge_pdfs delegue a PDFEngine), donc on importe seulement
# PdfReader/PdfWriter. Le fallback vers PyPDF2 reste pour la compat.
try:
    from pypdf import PdfReader, PdfWriter

    PdfMerger = None  # backend pypdf ne l'expose plus
    PYPDF2_AVAILABLE = True
except ImportError:
    try:
        from PyPDF2 import PdfMerger, PdfReader, PdfWriter  # type: ignore[no-redef]

        PYPDF2_AVAILABLE = True
    except ImportError:
        PYPDF2_AVAILABLE = False

try:
    from PIL import Image

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from ..core.logger import get_logger
from ..core.pdf_engine import CompressionLevel, ImageFormat, PDFEngine, PDFMetadata
from ..utils.file_utils import FileUtils


class OperationType(Enum):
    """Types of PDF operations."""

    MERGE = "merge"
    SPLIT = "split"
    COMPRESS = "compress"
    EXTRACT_PAGES = "extract_pages"
    EXTRACT_IMAGES = "extract_images"
    EXTRACT_TEXT = "extract_text"
    ROTATE = "rotate"
    PROTECT = "protect"
    UNLOCK = "unlock"
    WATERMARK = "watermark"
    METADATA = "metadata"
    REPAIR = "repair"
    PDF_TO_IMAGES = "pdf_to_images"
    IMAGES_TO_PDF = "images_to_pdf"
    REORDER = "reorder"
    REMOVE_PAGES = "remove_pages"
    PDF_TO_WORD = "pdf_to_word"
    PDF_TO_PPTX = "pdf_to_pptx"
    EXCEL_TO_PDF = "excel_to_pdf"
    WEB_TO_PDF = "web_to_pdf"
    EXTRACT_FORM_FIELDS = "extract_form_fields"
    PDF_INFO = "pdf_info"
    # ----- Audit Lot Phase 1 (T1-T4 conversions) -----
    OCR = "ocr"
    PDF_TO_EXCEL = "pdf_to_excel"
    PDF_TO_MARKDOWN = "pdf_to_markdown"
    PDF_TO_PDFA = "pdf_to_pdfa"
    # ----- Audit Lot Phase 2 (T8-T11 organisation) -----
    SPLIT_BY_BOOKMARKS = "split_by_bookmarks"
    SPLIT_BY_SIZE = "split_by_size"
    SPLIT_BY_PATTERN = "split_by_pattern"
    NUP_IMPOSITION = "nup_imposition"
    BOOKLET = "booklet"
    # ----- Audit Lot Phase 3 (T22-T24 filigrane/meta) -----
    WATERMARK_IMAGE = "watermark_image"
    WATERMARK_REMOVE = "watermark_remove"
    XMP_METADATA = "xmp_metadata"
    # ----- Audit Lot Phase 7 (A4-A8 annotations programmatiques) -----
    ANNOTATE_FROM_CSV = "annotate_from_csv"
    FORM_BUILD = "form_build"
    FORM_FILL = "form_fill"


@dataclass
class OperationResult:
    """Result of a toolkit operation.

    Audit D-A4 (Lot E) — Le toolkit gère des opérations multi-input
    (merge, images_to_pdf) et stocke donc ses sources dans
    ``input_files: list[str]`` plutôt que dans un ``input_path``
    singulier. Pour éviter que chaque consommateur ait à connaître
    les deux conventions, on expose ``input_label`` renvoyant un
    basename humain — API uniforme partagée avec :class:`RenameResult`.
    """

    success: bool
    operation: OperationType
    input_files: list[str] = field(default_factory=list)
    output_files: list[str] = field(default_factory=list)
    message: str = ""
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def input_label(self) -> str:
        """Basename du premier input ou ``"?"`` si absent (audit D-A4)."""
        if self.input_files:
            from pathlib import Path

            return Path(self.input_files[0]).name
        return "?"


class PDFToolkit:
    """Comprehensive PDF toolkit module."""

    def __init__(self) -> None:
        """Initialize toolkit."""
        self.logger = get_logger()
        self.engine = PDFEngine()

    # ==================== Merge Operations ====================

    def merge_pdfs(
        self,
        input_files: list[str],
        output_path: str,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """Merge multiple PDFs into one.

        Audit D-5 : on verifie ``is_cancelled`` AVANT de lancer
        l'operation (qui est bloquante au niveau de l'engine PyMuPDF).
        L'annulation cooperative en cours de merge necessiterait de
        descendre dans l'engine -- TODO si l'usage le requiert. La
        verification en tete couvre deja le cas "Escape juste apres
        le clic" (cible T-023 + T-220).
        """
        result = OperationResult(success=False, operation=OperationType.MERGE, input_files=input_files)

        try:
            # Pre-check d'annulation : si l'utilisateur a presse Escape
            # entre le clic Executer et l'arrivee du worker ici, on
            # n'enchaine pas sur l'engine.
            if is_cancelled and is_cancelled():
                result.error = "cancelled"
                result.message = "Annule avant lancement"
                self.logger.info("Merge annule avant lancement engine", "Toolkit")
                return result

            if progress_callback:
                progress_callback(0, "Starting merge...")

            success = self.engine.merge_pdfs(input_files, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"{len(input_files)} fichier(s) fusionné(s)"
                result.details["file_count"] = len(input_files)
            else:
                # Audit log 2026-05-13 : ne plus laisser ``error=""``.
                # Engine.last_error porte le vrai message PyMuPDF / PyPDF2.
                result.error = self.engine.last_error or "merge_pdfs returned False (see PDFEngine log)"

            if progress_callback:
                progress_callback(100, "Merge complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la fusion : {e}", "Toolkit")

        return result

    def merge_folder(
        self,
        folder_path: str,
        output_path: str,
        recursive: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Merge all PDFs in a folder."""
        pdf_files = FileUtils.get_pdf_files(folder_path, recursive)
        return self.merge_pdfs(pdf_files, output_path, progress_callback)

    # ==================== Split Operations ====================

    def split_pdf(
        self,
        input_path: str,
        output_dir: str,
        pages_per_file: int = 1,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Split PDF into multiple files."""
        result = OperationResult(success=False, operation=OperationType.SPLIT, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Starting split...")

            FileUtils.ensure_dir(output_dir)
            output_files = self.engine.split_pdf(input_path, output_dir, pages_per_file)

            result.success = True
            result.output_files = output_files
            result.message = f"Divisé en {len(output_files)} fichier(s)"
            result.details["parts"] = len(output_files)

            if progress_callback:
                progress_callback(100, "Division terminée")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la division : {e}", "Toolkit")

        return result

    def split_by_ranges(
        self,
        input_path: str,
        output_dir: str,
        ranges: list[tuple[int, int]],
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """Split PDF by page ranges.

        Audit D-5 : la boucle sur ``ranges`` verifie ``is_cancelled``
        entre chaque range pour permettre une interruption propre.
        """
        result = OperationResult(success=False, operation=OperationType.SPLIT, input_files=[input_path])

        try:
            FileUtils.ensure_dir(output_dir)
            base_name = Path(input_path).stem
            output_files: list[str] = []

            total = len(ranges)
            for i, (start, end) in enumerate(ranges):
                # Verif cooperative entre chaque range
                if is_cancelled and is_cancelled():
                    result.error = "cancelled"
                    result.message = f"Annule a {i}/{total}"
                    result.output_files = output_files  # partiel
                    self.logger.info(f"Division par plages annulée à {i}/{total}", "Toolkit")
                    return result

                if progress_callback:
                    progress_callback((i + 1) / total * 100, f"Extracting range {i + 1}")

                pages = list(range(start, end + 1))
                output_path = os.path.join(output_dir, f"{base_name}_p{start}-{end}.pdf")

                if self.engine.extract_pages(input_path, pages, output_path):
                    output_files.append(output_path)

            result.success = True
            result.output_files = output_files
            result.message = f"{len(output_files)} fichier(s) créé(s)"

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la division par plages : {e}", "Toolkit")

        return result

    # ==================== Compression ====================

    def compress_pdf(
        self,
        input_path: str,
        output_path: str,
        level: CompressionLevel = CompressionLevel.MEDIUM,
        image_quality: int = 85,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Compress PDF to reduce file size."""
        result = OperationResult(success=False, operation=OperationType.COMPRESS, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Compressing...")

            original_size = os.path.getsize(input_path)
            success = self.engine.compress_pdf(input_path, output_path, level, image_quality)

            if success:
                new_size = os.path.getsize(output_path)
                reduction = ((original_size - new_size) / original_size) * 100

                result.success = True
                result.output_files = [output_path]
                result.message = f"Reduced by {reduction:.1f}%"
                result.details = {"original_size": original_size, "new_size": new_size, "reduction_percent": reduction}

            if progress_callback:
                progress_callback(100, "Compression complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la compression : {e}", "Toolkit")

        return result

    def compress_batch(
        self,
        input_files: list[str],
        output_dir: str,
        level: CompressionLevel = CompressionLevel.MEDIUM,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[OperationResult]:
        """Compress multiple PDFs.

        Audit T-023 / D-5 : la boucle verifie ``is_cancelled`` avant
        chaque fichier pour permettre une interruption cooperative
        propre (le fichier en cours termine, mais aucun nouveau ne
        demarre). Si annule, retourne la liste partielle des resultats
        deja produits + un OperationResult final marque "cancelled".
        """
        results = []
        total = len(input_files)

        for i, input_path in enumerate(input_files):
            # Verification cooperative d'annulation entre chaque fichier
            # (audit T-023). On ne tue pas le fichier en cours pour
            # eviter une sortie corrompue.
            if is_cancelled and is_cancelled():
                self.logger.info(f"Compression par lot annulée à {i}/{total}", "Toolkit")
                cancel_result = OperationResult(
                    success=False,
                    operation=OperationType.COMPRESS,
                    input_files=input_files[i:],
                )
                cancel_result.message = f"Annule a {i}/{total}"
                cancel_result.error = "cancelled"
                results.append(cancel_result)
                return results

            if progress_callback:
                progress_callback(i / total * 100, f"Compressing {Path(input_path).name}")

            output_path = FileUtils.get_output_path(input_path, "_compressed", output_dir)
            result = self.compress_pdf(input_path, output_path, level)
            results.append(result)

        return results

    # ==================== Page Operations ====================

    def extract_pages(
        self,
        input_path: str,
        output_path: str,
        pages: list[int],
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Extract specific pages from PDF."""
        result = OperationResult(success=False, operation=OperationType.EXTRACT_PAGES, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Extraction des pages...")

            success = self.engine.extract_pages(input_path, pages, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"{len(pages)} page(s) extraite(s)"
                result.details["pages"] = pages

            if progress_callback:
                progress_callback(100, "Extraction complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de l'extraction de pages : {e}", "Toolkit")

        return result

    def remove_pages(
        self,
        input_path: str,
        output_path: str,
        pages: list[int],
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Remove specific pages from PDF."""
        result = OperationResult(success=False, operation=OperationType.REMOVE_PAGES, input_files=[input_path])

        try:
            success = self.engine.remove_pages(input_path, pages, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"{len(pages)} page(s) supprimée(s)"

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la suppression de pages : {e}", "Toolkit")

        return result

    def rotate_pages(
        self,
        input_path: str,
        output_path: str,
        pages: list[int],
        rotation: int,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Rotate specific pages in PDF."""
        result = OperationResult(success=False, operation=OperationType.ROTATE, input_files=[input_path])

        try:
            success = self.engine.rotate_pages(input_path, pages, rotation, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"{len(pages)} page(s) pivotée(s) de {rotation}°"

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la rotation : {e}", "Toolkit")

        return result

    def reorder_pages(
        self,
        input_path: str,
        output_path: str,
        new_order: list[int],
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Reorder pages in PDF."""
        result = OperationResult(success=False, operation=OperationType.REORDER, input_files=[input_path])

        try:
            success = self.engine.reorder_pages(input_path, new_order, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"{len(new_order)} page(s) réorganisée(s)"

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la réorganisation : {e}", "Toolkit")

        return result

    # ==================== Image Operations ====================

    def extract_images(
        self,
        input_path: str,
        output_dir: str,
        format: ImageFormat = ImageFormat.PNG,
        min_size: int = 100,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Extract images from PDF."""
        result = OperationResult(success=False, operation=OperationType.EXTRACT_IMAGES, input_files=[input_path])

        try:
            FileUtils.ensure_dir(output_dir)

            if progress_callback:
                progress_callback(0, "Extracting images...")

            output_files = self.engine.extract_images(input_path, output_dir, format, min_size)

            result.success = True
            result.output_files = output_files
            result.message = f"{len(output_files)} image(s) extraite(s)"

            if progress_callback:
                progress_callback(100, "Extraction complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de l'extraction d'images : {e}", "Toolkit")

        return result

    def pdf_to_images(
        self,
        input_path: str,
        output_dir: str,
        format: ImageFormat = ImageFormat.PNG,
        dpi: int = 150,
        pages: list[int] | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Convertit chaque page d'un PDF en image."""
        result = OperationResult(success=False, operation=OperationType.PDF_TO_IMAGES, input_files=[input_path])

        try:
            FileUtils.ensure_dir(output_dir)

            if progress_callback:
                progress_callback(0, "Conversion en images...")

            output_files = self.engine.pdf_to_images(input_path, output_dir, format, dpi, pages)

            if output_files:
                result.success = True
                result.output_files = output_files
                result.message = f"{len(output_files)} image(s) créée(s)"
            else:
                # L'engine a échoué silencieusement (PDF chiffré, vide,
                # corrompu...). On fournit un diagnostic clair.
                result.error = self._diagnose_pdf_issue(input_path)

            if progress_callback:
                progress_callback(100, "Conversion terminée")

        except Exception as e:
            result.error = self._diagnose_pdf_issue(input_path) if "encrypted" in str(e).lower() else str(e)
            self.logger.error(f"PDF vers images — {result.error}", "Toolkit")

        return result

    def images_to_pdf(
        self, image_files: list[str], output_path: str, progress_callback: Callable[[float, str], None] | None = None
    ) -> OperationResult:
        """Convert images to PDF."""
        result = OperationResult(success=False, operation=OperationType.IMAGES_TO_PDF, input_files=image_files)

        try:
            if not PIL_AVAILABLE:
                result.error = "PIL est requis pour la conversion d'images"
                return result

            if progress_callback:
                progress_callback(0, "Converting images...")

            images = []
            total = len(image_files)

            for i, img_path in enumerate(image_files):
                if progress_callback:
                    progress_callback((i + 1) / total * 100, f"Processing image {i + 1}")

                # Image.open returns ImageFile; convert returns Image. We
                # always end up with an Image after RGB conversion -- store
                # in an Any-typed local to keep mypy happy without losing
                # runtime semantics.
                opened: Any = Image.open(img_path)
                if opened.mode != "RGB":
                    opened = opened.convert("RGB")
                images.append(opened)

            if images:
                images[0].save(output_path, "PDF", save_all=True, append_images=images[1:])

                result.success = True
                result.output_files = [output_path]
                result.message = f"PDF créé à partir de {len(images)} image(s)"

            if progress_callback:
                progress_callback(100, "Conversion complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de Images vers PDF : {e}", "Toolkit")

        return result

    # ==================== Text Operations ====================

    def extract_text(
        self,
        input_path: str,
        output_path: str,
        pages: list[int] | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Extract text from PDF."""
        result = OperationResult(success=False, operation=OperationType.EXTRACT_TEXT, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Extracting text...")

            text = self.engine.extract_text(input_path, pages)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(text)

            result.success = True
            result.output_files = [output_path]
            result.message = f"{len(text)} caractère(s) extrait(s)"
            result.details["character_count"] = len(text)

            if progress_callback:
                progress_callback(100, "Extraction complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de l'extraction de texte : {e}", "Toolkit")

        return result

    # ==================== Security Operations ====================

    def protect_pdf(
        self,
        input_path: str,
        output_path: str,
        user_password: str = "",
        owner_password: str = "",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Add password protection to PDF."""
        result = OperationResult(success=False, operation=OperationType.PROTECT, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Protecting PDF...")

            success = self.engine.protect_pdf(input_path, output_path, user_password, owner_password)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = "PDF protected successfully"

            if progress_callback:
                progress_callback(100, "Protection complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la protection : {e}", "Toolkit")

        return result

    def unlock_pdf(
        self,
        input_path: str,
        output_path: str,
        password: str,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Remove password protection from PDF."""
        result = OperationResult(success=False, operation=OperationType.UNLOCK, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Unlocking PDF...")

            success = self.engine.unlock_pdf(input_path, password, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = "PDF unlocked successfully"
            else:
                result.error = self.engine.last_error or "unlock_pdf returned False (see PDFEngine log)"

            if progress_callback:
                progress_callback(100, "Unlock complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec du déverrouillage : {e}", "Toolkit")

        return result

    # ==================== Watermark Operations ====================

    def add_watermark(
        self,
        input_path: str,
        output_path: str,
        text: str = "",
        image_path: str = "",
        opacity: float = 0.3,
        rotation: float = 45,
        position: str = "center",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Add watermark to PDF."""
        result = OperationResult(success=False, operation=OperationType.WATERMARK, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Adding watermark...")

            success = self.engine.add_watermark(input_path, output_path, text, image_path, opacity, rotation, position)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = "Filigrane ajouté avec succès"
            else:
                result.error = self.engine.last_error or "add_watermark returned False (see PDFEngine log)"

            if progress_callback:
                progress_callback(100, "Watermark complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec du filigrane : {e}", "Toolkit")

        return result

    # ==================== Metadata Operations ====================

    def get_metadata(self, input_path: str) -> PDFMetadata:
        """Get PDF metadata."""
        return self.engine.get_metadata(input_path)

    def set_metadata(
        self,
        input_path: str,
        output_path: str,
        metadata: dict[str, str],
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Set PDF metadata."""
        result = OperationResult(success=False, operation=OperationType.METADATA, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Updating metadata...")

            success = self.engine.set_metadata(input_path, metadata, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = "Metadata updated successfully"

            if progress_callback:
                progress_callback(100, "Metadata update complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la mise à jour des métadonnées : {e}", "Toolkit")

        return result

    # ==================== Repair Operations ====================

    def repair_pdf(
        self, input_path: str, output_path: str, progress_callback: Callable[[float, str], None] | None = None
    ) -> OperationResult:
        """Tente de réparer un PDF corrompu."""
        result = OperationResult(success=False, operation=OperationType.REPAIR, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Réparation en cours...")

            success = self.engine.repair_pdf(input_path, output_path)

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = "PDF réparé avec succès"
            else:
                # L'engine a échoué sans lever d'exception : pré-analyse
                # pour fournir un message utile (chiffré, format invalide,
                # 0 page, etc.) au lieu de "erreur inconnue".
                result.error = self._diagnose_pdf_issue(input_path)

            if progress_callback:
                progress_callback(100, "Réparation terminée")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de la réparation : {e}", "Toolkit")

        return result

    def _diagnose_pdf_issue(self, input_path: str) -> str:
        """Renvoie un message d'erreur informatif quand un PDF refuse
        de s'ouvrir ou de s'enregistrer.

        Cause typique du log « erreur inconnue » : l'engine échoue
        silencieusement sur un PDF chiffré, vide, ou au mauvais format.
        Cette méthode tente une ouverture minimale pour identifier la
        cause exacte et la formuler clairement à l'utilisateur.
        """
        try:
            import fitz
        except ImportError:
            return "PyMuPDF non disponible"

        try:
            doc = fitz.open(input_path)
            try:
                if doc.is_encrypted or doc.needs_pass:
                    return "PDF chiffré : déverrouillez-le d'abord (Sécuriser puis Déverrouiller)"
                if doc.page_count == 0:
                    return "Le PDF ne contient aucune page"
                if not doc.is_pdf:
                    return "Le fichier n'est pas un PDF valide"
                return "Cause inconnue (voir les logs [PDFEngine] juste au-dessus)"
            finally:
                doc.close()
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "encrypted" in msg.lower() or "password" in msg.lower():
                return "PDF chiffré : déverrouillez-le d'abord (Sécuriser puis Déverrouiller)"
            if "no objects" in msg.lower() or "zero pages" in msg.lower():
                return "PDF vide (0 page)"
            if "fail" in msg.lower() and "open" in msg.lower():
                return "Fichier introuvable, corrompu ou format invalide"
            return f"PDF illisible : {msg}"

    # ==================== Conversion Operations ====================

    def pdf_to_word(
        self, input_path: str, output_path: str, progress_callback: Callable[[float, str], None] | None = None
    ) -> OperationResult:
        """Convertit un PDF en document Word (.docx)."""
        result = OperationResult(success=False, operation=OperationType.PDF_TO_WORD, input_files=[input_path])

        # Pre-check : PDF chiffre ou invalide ?
        diag = self._diagnose_pdf_issue(input_path)
        if "chiffré" in diag.lower() or "corrompu" in diag.lower() or "invalide" in diag.lower():
            result.error = diag
            return result

        try:
            if progress_callback:
                progress_callback(0, "Conversion vers Word...")

            # Try pdf2docx first (mise en page fidele)
            try:
                from pdf2docx import Converter

                cv = Converter(input_path)
                cv.convert(output_path)
                cv.close()
                result.success = True
                result.output_files = [output_path]
                result.message = "Conversion Word réussie (mise en page fidèle)"
            except ImportError:
                # Fallback : extrait le texte et cree un .docx simple
                try:
                    from docx import Document

                    doc = Document()
                    text = self.engine.extract_text(input_path)

                    for paragraph in text.split("\n\n"):
                        if paragraph.strip():
                            doc.add_paragraph(paragraph.strip())

                    doc.save(output_path)
                    result.success = True
                    result.output_files = [output_path]
                    result.message = "Conversion Word (texte seul, sans mise en page)"
                except ImportError:
                    result.error = (
                        "Conversion Word indisponible : pdf2docx ou python-docx requis "
                        "(`pip install pdf2docx python-docx`)."
                    )

            if progress_callback:
                progress_callback(100, "Conversion terminée")

        except Exception as e:
            msg = str(e)
            if "invalid password" in msg.lower() or "encrypted" in msg.lower():
                result.error = "PDF chiffré : déverrouillez-le d'abord (Sécuriser puis Déverrouiller)"
            elif "lxml" in msg.lower():
                result.error = "Module lxml manquant (`pip install lxml`) — requis par pdf2docx"
            else:
                result.error = msg
            self.logger.error(f"PDF vers Word — {result.error}", "Toolkit")

        return result

    def pdf_to_pptx(
        self,
        input_path: str,
        output_path: str,
        dpi: int = 150,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Convert PDF to PowerPoint (PPTX) - each page as a slide."""
        result = OperationResult(success=False, operation=OperationType.PDF_TO_PPTX, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Converting to PowerPoint...")

            try:
                import tempfile

                from pptx import Presentation
                from pptx.util import Inches

                prs = Presentation()
                prs.slide_width = Inches(10)
                prs.slide_height = Inches(7.5)

                # Create temp directory for images
                with tempfile.TemporaryDirectory() as temp_dir:
                    # Convert PDF pages to images
                    images = self.engine.pdf_to_images(input_path, temp_dir, ImageFormat.PNG, dpi)
                    total = len(images)

                    for i, img_path in enumerate(images):
                        if progress_callback:
                            progress_callback((i + 1) / total * 80, f"Creating slide {i + 1}")

                        blank_layout = prs.slide_layouts[6]  # Blank layout
                        slide = prs.slides.add_slide(blank_layout)

                        # Add image to slide
                        slide.shapes.add_picture(
                            img_path, Inches(0), Inches(0), width=prs.slide_width, height=prs.slide_height
                        )

                prs.save(output_path)
                result.success = True
                result.output_files = [output_path]
                result.message = f"{total} diapositive(s) créée(s)"

            except ImportError:
                result.error = "python-pptx required for PowerPoint conversion"

            if progress_callback:
                progress_callback(100, "Conversion complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"PDF to PPTX failed: {e}", "Toolkit")

        return result

    def excel_to_pdf(
        self,
        input_path: str,
        output_path: str,
        fit_to_page: bool = True,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Convert Excel file to PDF."""
        result = OperationResult(success=False, operation=OperationType.EXCEL_TO_PDF, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Converting Excel to PDF...")

            try:
                import pandas as pd
                from reportlab.lib import colors
                from reportlab.lib.pagesizes import A4, landscape
                from reportlab.lib.styles import getSampleStyleSheet
                from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

                # Read Excel file
                xls = pd.ExcelFile(input_path)

                doc = SimpleDocTemplate(output_path, pagesize=landscape(A4))
                elements = []
                styles = getSampleStyleSheet()

                for sheet_name in xls.sheet_names:
                    if progress_callback:
                        progress_callback(50, f"Processing sheet: {sheet_name}")

                    df = pd.read_excel(xls, sheet_name=sheet_name)

                    # Add sheet title
                    elements.append(Paragraph(f"<b>{sheet_name}</b>", styles["Heading2"]))

                    # Convert dataframe to table data
                    data = [df.columns.tolist()] + df.values.tolist()

                    # Truncate long strings
                    data = [[str(cell)[:50] if len(str(cell)) > 50 else str(cell) for cell in row] for row in data]

                    table = Table(data)
                    table.setStyle(
                        TableStyle(
                            [
                                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                                ("FONTSIZE", (0, 0), (-1, 0), 10),
                                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                                ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                                ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
                                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                                ("FONTSIZE", (0, 1), (-1, -1), 8),
                                ("GRID", (0, 0), (-1, -1), 1, colors.black),
                            ]
                        )
                    )
                    elements.append(table)

                doc.build(elements)
                result.success = True
                result.output_files = [output_path]
                result.message = f"Converted {len(xls.sheet_names)} sheets"

            except ImportError as e:
                result.error = f"pandas and reportlab required: {e}"

            if progress_callback:
                progress_callback(100, "Conversion complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de Excel vers PDF : {e}", "Toolkit")

        return result

    def web_to_pdf(
        self,
        url: str,
        output_path: str,
        wait_time: int = 5,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Convert web page to PDF."""
        result = OperationResult(success=False, operation=OperationType.WEB_TO_PDF, input_files=[url])

        try:
            if progress_callback:
                progress_callback(0, "Loading web page...")

            success = False

            # Method 1: Try weasyprint
            try:
                from weasyprint import HTML

                if progress_callback:
                    progress_callback(30, "Converting with WeasyPrint...")
                HTML(url).write_pdf(output_path)
                success = True
            except ImportError:
                pass
            except Exception:
                pass

            # Method 2: Try pdfkit/wkhtmltopdf
            if not success:
                try:
                    import pdfkit

                    if progress_callback:
                        progress_callback(30, "Converting with pdfkit...")
                    pdfkit.from_url(url, output_path)
                    success = True
                except ImportError:
                    pass
                except Exception:
                    pass

            # Method 3: Try playwright
            if not success:
                try:
                    from playwright.sync_api import sync_playwright

                    if progress_callback:
                        progress_callback(30, "Converting with Playwright...")
                    with sync_playwright() as p:
                        browser = p.chromium.launch()
                        page = browser.new_page()
                        page.goto(url, wait_until="networkidle")
                        page.pdf(path=output_path, format="A4")
                        browser.close()
                    success = True
                except ImportError:
                    pass
                except Exception:
                    pass

            if success:
                result.success = True
                result.output_files = [output_path]
                result.message = "Page web convertie en PDF"
            else:
                result.error = "Aucun convertisseur Web → PDF disponible. Installez weasyprint, pdfkit ou playwright."

            if progress_callback:
                progress_callback(100, "Conversion complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Échec de Web vers PDF : {e}", "Toolkit")

        return result

    # ==================== Form Fields Operations ====================

    def extract_form_fields(
        self,
        input_path: str,
        output_path: str,
        export_format: str = "json",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Extract form fields from PDF."""
        result = OperationResult(success=False, operation=OperationType.EXTRACT_FORM_FIELDS, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Extracting form fields...")

            if not FITZ_AVAILABLE:
                result.error = "PyMuPDF est requis pour l'extraction des champs de formulaire"
                return result

            doc = fitz.open(input_path)
            fields = []

            total_pages = len(doc)
            for page_num in range(total_pages):
                if progress_callback:
                    progress_callback((page_num + 1) / total_pages * 80, f"Scanning page {page_num + 1}")

                page = doc[page_num]
                widgets = page.widgets()

                if widgets:
                    for widget in widgets:
                        field_info = {
                            "page": page_num + 1,
                            "name": widget.field_name or "",
                            "type": self._get_field_type_name(widget.field_type),
                            "type_code": widget.field_type,
                            "value": widget.field_value or "",
                            "default_value": widget.field_default_value or "",
                            "rect": list(widget.rect),
                            "flags": widget.field_flags,
                            "is_read_only": bool(widget.field_flags & 1),
                            "is_required": bool(widget.field_flags & 2),
                            "max_length": getattr(widget, "text_maxlen", None),
                            "choices": list(widget.choice_values)
                            if hasattr(widget, "choice_values") and widget.choice_values
                            else [],
                        }
                        fields.append(field_info)

            doc.close()

            # Export based on format
            if export_format.lower() == "json":
                import json

                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(fields, f, indent=2, ensure_ascii=False)
            elif export_format.lower() == "csv":
                import csv

                if fields:
                    with open(output_path, "w", newline="", encoding="utf-8") as f:
                        writer = csv.DictWriter(f, fieldnames=fields[0].keys())
                        writer.writeheader()
                        writer.writerows(fields)
            else:
                # Plain text
                with open(output_path, "w", encoding="utf-8") as f:
                    for field in fields:
                        f.write(f"Page {field['page']}: {field['name']} ({field['type']}) = {field['value']}\\n")

            result.success = True
            result.output_files = [output_path]
            result.message = f"Extracted {len(fields)} form fields"
            result.details = {"field_count": len(fields), "fields": fields}

            if progress_callback:
                progress_callback(100, "Extraction complete")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Form field extraction failed: {e}", "Toolkit")

        return result

    def _get_field_type_name(self, field_type: int) -> str:
        """Get human-readable field type name."""
        field_types = {
            0: "Unknown",
            1: "Button",
            2: "Checkbox",
            3: "RadioButton",
            4: "Text",
            5: "ListBox",
            6: "ComboBox",
            7: "Signature",
        }
        return field_types.get(field_type, f"Type_{field_type}")

    # ==================== PDF Info Operations ====================

    def get_pdf_info(
        self, input_path: str, progress_callback: Callable[[float, str], None] | None = None
    ) -> OperationResult:
        """Get comprehensive PDF information."""
        result = OperationResult(success=False, operation=OperationType.PDF_INFO, input_files=[input_path])

        try:
            if progress_callback:
                progress_callback(0, "Analyzing PDF...")

            if not FITZ_AVAILABLE:
                result.error = "PyMuPDF est requis pour les informations PDF"
                return result

            doc = fitz.open(input_path)

            # Fix : doc.metadata peut être None sur un PDF chiffré ou
            # mal formé. On l'enveloppe dans un dict vide par défaut
            # pour éviter le crash 'NoneType' object has no attribute 'get'.
            metadata = doc.metadata or {}

            # Basic info
            info = {
                "file_path": input_path,
                "file_name": os.path.basename(input_path),
                "file_size": os.path.getsize(input_path),
                "file_size_human": self._format_size(os.path.getsize(input_path)),
                "page_count": len(doc),
                "pdf_version": f"PDF {metadata.get('format', 'Unknown')}",
                "is_encrypted": doc.is_encrypted,
                "is_pdf": doc.is_pdf,
                "needs_pass": doc.needs_pass,
                "permissions": doc.permissions,
            }

            # Metadata
            info["metadata"] = {
                "title": metadata.get("title", ""),
                "author": metadata.get("author", ""),
                "subject": metadata.get("subject", ""),
                "keywords": metadata.get("keywords", ""),
                "creator": metadata.get("creator", ""),
                "producer": metadata.get("producer", ""),
                "creation_date": metadata.get("creationDate", ""),
                "modification_date": metadata.get("modDate", ""),
            }

            # Page info
            page_info = []
            fonts_set = set()
            image_count = 0
            annotation_count = 0

            for page_num in range(len(doc)):
                if progress_callback:
                    progress_callback((page_num + 1) / len(doc) * 80, f"Analyzing page {page_num + 1}")

                page = doc[page_num]
                rect = page.rect

                page_data = {
                    "page_number": page_num + 1,
                    "width": rect.width,
                    "height": rect.height,
                    "rotation": page.rotation,
                    "media_box": list(page.mediabox),
                }
                page_info.append(page_data)

                # Count fonts
                fonts = page.get_fonts()
                for font in fonts:
                    fonts_set.add(font[3] if len(font) > 3 else str(font))

                # Count images
                images = page.get_images()
                image_count += len(images)

                # Count annotations
                annots = page.annots()
                if annots:
                    annotation_count += len(list(annots))

            info["pages"] = page_info
            info["fonts"] = list(fonts_set)
            info["font_count"] = len(fonts_set)
            info["image_count"] = image_count
            info["annotation_count"] = annotation_count

            # Form fields count
            form_fields = 0
            for page in doc:
                widgets = page.widgets()
                if widgets:
                    form_fields += len(list(widgets))
            info["form_field_count"] = form_fields

            # Table of contents
            toc = doc.get_toc()
            info["toc"] = toc
            info["has_toc"] = len(toc) > 0

            doc.close()

            result.success = True
            result.message = f"PDF analysé : {info['page_count']} page(s)"
            result.details = info

            if progress_callback:
                progress_callback(100, "Analysis complete")

        except Exception as e:
            # Message contextuel (PDF chiffré, corrompu, etc.) au lieu
            # d'un brut exception class.attribute peu compréhensible.
            result.error = self._diagnose_pdf_issue(input_path)
            self.logger.error(f"PDF info — {result.error} ({e})", "Toolkit")

        return result

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Format file size in human-readable format."""
        size: float = float(size_bytes)
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def export_pdf_info(
        self,
        input_path: str,
        output_path: str,
        export_format: str = "json",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """Analyze PDF and export info to a file (json | html | txt)."""
        # Run the analysis first; reuse get_pdf_info so we stay DRY.
        info_result = self.get_pdf_info(input_path, progress_callback)
        if not info_result.success:
            return info_result

        info = info_result.details or {}
        fmt = (export_format or "json").lower()

        try:
            if fmt == "json":
                import json

                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(info, f, indent=2, ensure_ascii=False, default=str)

            elif fmt == "html":
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write("<!DOCTYPE html>\n<html><head><meta charset='utf-8'>")
                    f.write(f"<title>PDF Info - {info.get('file_name', '')}</title></head><body>")
                    f.write(f"<h1>{info.get('file_name', 'PDF')}</h1>")
                    f.write("<h2>General</h2><ul>")
                    for key in (
                        "file_size_human",
                        "page_count",
                        "pdf_version",
                        "is_encrypted",
                        "image_count",
                        "font_count",
                        "annotation_count",
                        "form_field_count",
                    ):
                        f.write(f"<li><b>{key}:</b> {info.get(key, '')}</li>")
                    f.write("</ul>")
                    meta = info.get("metadata") or {}
                    if meta:
                        f.write("<h2>Metadata</h2><ul>")
                        for key, value in meta.items():
                            f.write(f"<li><b>{key}:</b> {value}</li>")
                        f.write("</ul>")
                    f.write("</body></html>")

            else:  # txt / fallback
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(f"File: {info.get('file_name', '')}\n")
                    f.write(f"Path: {info.get('file_path', '')}\n")
                    f.write(f"Size: {info.get('file_size_human', '')}\n")
                    f.write(f"Pages: {info.get('page_count', '')}\n")
                    f.write(f"PDF version: {info.get('pdf_version', '')}\n")
                    f.write(f"Encrypted: {info.get('is_encrypted', '')}\n")
                    f.write(f"Images: {info.get('image_count', 0)}\n")
                    f.write(f"Fonts: {info.get('font_count', 0)}\n")
                    f.write(f"Annotations: {info.get('annotation_count', 0)}\n")
                    f.write(f"Form fields: {info.get('form_field_count', 0)}\n")
                    meta = info.get("metadata") or {}
                    if meta:
                        f.write("\n[Metadata]\n")
                        for key, value in meta.items():
                            f.write(f"{key}: {value}\n")

            info_result.output_files = [output_path]
            info_result.message = f"PDF info exporte ({fmt})"
            return info_result

        except Exception as e:
            info_result.success = False
            info_result.error = str(e)
            self.logger.error(f"Export PDF info failed: {e}", "Toolkit")
            return info_result

    # ============================================================
    # ===== Audit Lot — Phase 1 : Conversions (T1-T4) ============
    # ============================================================

    def ocr_pdf(
        self,
        input_path: str,
        output_path: str,
        langs: str = "fra+eng",
        dpi: int = 300,
        force: bool = False,
        text_output_path: str | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """OCR un PDF scanne via Tesseract.

        Ajoute un calque texte invisible sur les pages images-only,
        rendant le PDF cherchable. Necessite Tesseract + Poppler
        installes au niveau OS.

        Args:
            text_output_path: si fourni, ecrit aussi le texte reconnu
                dans ce fichier .txt (1 section par page).
        """
        result = OperationResult(success=False, operation=OperationType.OCR, input_files=[input_path])
        try:
            from . import ocr as ocr_module

            ocr_result = ocr_module.ocr_pdf(
                input_path,
                output_path,
                langs=langs,
                dpi=dpi,
                force=force,
                text_output_path=text_output_path,
                progress_callback=progress_callback,
                is_cancelled=is_cancelled,
            )
            if ocr_result.success:
                result.success = True
                out_files = [output_path]
                if text_output_path and Path(text_output_path).exists():
                    out_files.append(text_output_path)
                result.output_files = out_files
                result.message = f"OCR : {ocr_result.pages_processed} page(s) traitée(s)"
                result.details = {
                    "pages_processed": ocr_result.pages_processed,
                    "pages_skipped": ocr_result.pages_skipped,
                    "confidence_avg": round(ocr_result.confidence_avg, 1),
                }
            else:
                result.error = ocr_result.error
        except ImportError as e:
            result.error = f"Module OCR non disponible : {e}"
            self.logger.error(result.error, "Toolkit")
        except Exception as e:
            result.error = str(e)
            self.logger.error(f"OCR failed: {e}", "Toolkit")
        return result

    def pdf_to_excel(
        self,
        input_path: str,
        output_path: str,
        strategy: str = "auto",
        coerce_numeric: bool = True,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """T2 — Extrait les tables d'un PDF vers Excel multi-feuilles.

        Strategie ``auto`` : lattice (bordures) puis fallback stream.
        Necessite ``pdfplumber`` installe.
        """
        result = OperationResult(success=False, operation=OperationType.PDF_TO_EXCEL, input_files=[input_path])
        try:
            from . import table_extractor

            extraction = table_extractor.extract_tables_to_excel(
                input_path,
                output_path,
                strategy=strategy,
                coerce_numeric=coerce_numeric,
                progress_callback=progress_callback,
                is_cancelled=is_cancelled,
            )
            if extraction.success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"{extraction.tables_found} table(s) extraite(s)"
                result.details = {
                    "tables_found": extraction.tables_found,
                    "pages_with_tables": extraction.pages_with_tables,
                    "strategy": strategy,
                }
            else:
                result.error = extraction.error or "Extraction incomplete"
        except ImportError as e:
            result.error = f"Module d'extraction de tables manquant : {e}"
            self.logger.error(result.error, "Toolkit")
        except Exception as e:
            msg = str(e)
            # Erreurs PDF typiques (chiffré, vide, format invalide) :
            # remonter un diagnostic clair au lieu du trace brut.
            if any(token in msg.lower() for token in ("/root", "encrypted", "password", "no objects", "malformed")):
                result.error = self._diagnose_pdf_issue(input_path)
            elif "permission denied" in msg.lower():
                result.error = (
                    "Fichier de sortie inaccessible (verrouillé par Excel ou autre processus). "
                    "Fermer le .xlsx et réessayer."
                )
            else:
                result.error = msg
            self.logger.error(f"PDF vers Excel — {result.error}", "Toolkit")
        return result

    def pdf_to_markdown(
        self,
        input_path: str,
        output_path: str,
        write_images: bool = False,
        page_chunks: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T3 — Convertit un PDF en Markdown structure.

        Utilise ``pymupdf4llm`` (extension officielle PyMuPDF) qui
        detecte automatiquement la hierarchie de titres, les listes,
        les liens et les tables.

        Args:
            write_images: extraire les images vers ``{base}_assets/``.
            page_chunks: si True, un fichier .md par page.
        """
        result = OperationResult(success=False, operation=OperationType.PDF_TO_MARKDOWN, input_files=[input_path])
        try:
            import pymupdf4llm

            if progress_callback:
                progress_callback(0, "Conversion Markdown...")

            output_path_obj = Path(output_path)
            image_path = None
            if write_images:
                image_path = output_path_obj.parent / f"{output_path_obj.stem}_assets"
                image_path.mkdir(parents=True, exist_ok=True)

            md_text = pymupdf4llm.to_markdown(
                input_path,
                write_images=write_images,
                image_path=str(image_path) if image_path else None,
                page_chunks=page_chunks,
            )

            if page_chunks and isinstance(md_text, list):
                # Un fichier par chunk
                base = output_path_obj.with_suffix("")
                output_files = []
                for i, chunk in enumerate(md_text, start=1):
                    chunk_path = base.parent / f"{base.name}_p{i:03d}.md"
                    chunk_text = chunk.get("text", "") if isinstance(chunk, dict) else str(chunk)
                    chunk_path.write_text(chunk_text, encoding="utf-8")
                    output_files.append(str(chunk_path))
                result.output_files = output_files
                result.message = f"{len(output_files)} fichier(s) Markdown generes"
            else:
                output_path_obj.write_text(md_text if isinstance(md_text, str) else str(md_text), encoding="utf-8")
                result.output_files = [output_path]
                result.message = "Markdown genere"

            if progress_callback:
                progress_callback(100, "Markdown termine")

            result.success = True
            result.details = {"write_images": write_images, "page_chunks": page_chunks}
        except ImportError:
            result.error = "pymupdf4llm non installe (pip install pymupdf4llm)"
            self.logger.error(result.error, "Toolkit")
        except Exception as e:
            result.error = str(e)
            self.logger.error(f"PDF->Markdown failed: {e}", "Toolkit")
        return result

    def pdf_to_pdfa(
        self,
        input_path: str,
        output_path: str,
        level: str = "2b",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T4 — Convertit vers PDF/A pour archivage long terme.

        Niveaux supportes : ``1b``, ``2b``, ``2u``, ``3b``.
        Requiert ``pikepdf`` installe.
        """
        result = OperationResult(success=False, operation=OperationType.PDF_TO_PDFA, input_files=[input_path])
        try:
            from . import pdfa

            pdfa_result = pdfa.convert_to_pdfa(input_path, output_path, level=level, progress_callback=progress_callback)
            if pdfa_result.success:
                result.success = True
                result.output_files = [output_path]
                result.message = f"PDF/A-{level} genere"
                result.details = pdfa_result.details
                result.details["issues"] = pdfa_result.issues
            else:
                result.error = pdfa_result.error
        except ImportError as e:
            result.error = f"Module PDF/A indisponible : {e}"
            self.logger.error(result.error, "Toolkit")
        except Exception as e:
            result.error = str(e)
            self.logger.error(f"PDF/A conversion failed: {e}", "Toolkit")
        return result

    # ============================================================
    # ===== Audit Lot — Phase 2 : Organisation (T8-T11) ==========
    # ============================================================

    def split_by_bookmarks(
        self,
        input_path: str,
        output_dir: str,
        level: int = 1,
        name_prefix: str = "",
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """T8 — Decoupe un PDF selon ses signets a un niveau donne."""
        result = OperationResult(
            success=False, operation=OperationType.SPLIT_BY_BOOKMARKS, input_files=[input_path]
        )
        try:
            from . import page_organizer as po

            split_res = po.split_by_bookmarks(
                input_path, output_dir, level=level, name_prefix=name_prefix,
                progress_callback=progress_callback, is_cancelled=is_cancelled,
            )
            result.success = split_res.success
            result.output_files = split_res.output_files
            result.error = split_res.error
            result.details = split_res.details
            if split_res.success:
                result.message = f"Decoupe en {len(split_res.output_files)} fichier(s) par signets"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Échec de la division par signets : {e}", "Toolkit")
        return result

    def split_by_size(
        self,
        input_path: str,
        output_dir: str,
        max_mb: float = 25,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """T9 — Decoupe un PDF en parts dont chacune <= ``max_mb`` Mo."""
        result = OperationResult(
            success=False, operation=OperationType.SPLIT_BY_SIZE, input_files=[input_path]
        )
        try:
            from . import page_organizer as po

            split_res = po.split_by_size(
                input_path, output_dir, max_mb=max_mb,
                progress_callback=progress_callback, is_cancelled=is_cancelled,
            )
            result.success = split_res.success
            result.output_files = split_res.output_files
            result.error = split_res.error
            result.details = split_res.details
            if split_res.success:
                result.message = f"Decoupe en {len(split_res.output_files)} part(s) <= {max_mb} Mo"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Échec de la division par taille : {e}", "Toolkit")
        return result

    def split_by_pattern(
        self,
        input_path: str,
        output_dir: str,
        pattern: str,
        name_template: str = "{1}",
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> OperationResult:
        """T10 — Decoupe a chaque page ou un regex est trouve."""
        result = OperationResult(
            success=False, operation=OperationType.SPLIT_BY_PATTERN, input_files=[input_path]
        )
        try:
            from . import page_organizer as po

            split_res = po.split_by_pattern(
                input_path, output_dir, pattern=pattern, name_template=name_template,
                progress_callback=progress_callback, is_cancelled=is_cancelled,
            )
            result.success = split_res.success
            result.output_files = split_res.output_files
            result.error = split_res.error
            result.details = split_res.details
            if split_res.success:
                result.message = f"Decoupe en {len(split_res.output_files)} fichier(s) par pattern"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Échec de la division par motif : {e}", "Toolkit")
        return result

    def make_nup(
        self,
        input_path: str,
        output_path: str,
        n: int = 4,
        margin_pt: float = 14.17,
        paper: str = "a4",
        rtl: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T11 — Imposition N-up (2/4/6/8/9/16 pages par feuille)."""
        result = OperationResult(
            success=False, operation=OperationType.NUP_IMPOSITION, input_files=[input_path]
        )
        try:
            from . import page_organizer as po

            nup_res = po.make_nup(
                input_path, output_path, n=n, margin_pt=margin_pt, paper=paper, rtl=rtl,
                progress_callback=progress_callback,
            )
            result.success = nup_res.success
            result.output_files = nup_res.output_files
            result.error = nup_res.error
            result.details = nup_res.details
            if nup_res.success:
                result.message = f"Imposition {n}-up generee"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"N-up failed: {e}", "Toolkit")
        return result

    def make_booklet(
        self,
        input_path: str,
        output_path: str,
        paper: str = "a4",
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T11 — Reimposition booklet (impression livret recto-verso)."""
        result = OperationResult(
            success=False, operation=OperationType.BOOKLET, input_files=[input_path]
        )
        try:
            from . import page_organizer as po

            book_res = po.make_booklet(
                input_path, output_path, paper=paper, progress_callback=progress_callback,
            )
            result.success = book_res.success
            result.output_files = book_res.output_files
            result.error = book_res.error
            result.details = book_res.details
            if book_res.success:
                result.message = "Booklet genere"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Booklet failed: {e}", "Toolkit")
        return result

    # ============================================================
    # ===== Audit Lot — Phase 3 : Filigrane / Meta (T22-T24) =====
    # ============================================================

    def add_image_watermark(
        self,
        input_path: str,
        output_path: str,
        image_path: str,
        opacity: float = 0.3,
        rotation: float = 0,
        anchor: str = "center",
        scale: float = 0.5,
        tile: bool = False,
        pages: list[int] | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T22 — Ajoute un filigrane image avec ancrage et options avancees."""
        result = OperationResult(success=False, operation=OperationType.WATERMARK_IMAGE, input_files=[input_path])
        try:
            from . import watermark_advanced as wa

            wm_res = wa.add_image_watermark(
                input_path, output_path, image_path,
                opacity=opacity, rotation=rotation, anchor=anchor, scale=scale,
                tile=tile, pages=pages, progress_callback=progress_callback,
            )
            result.success = wm_res.success
            result.output_files = [output_path] if wm_res.success else []
            result.error = wm_res.error
            result.details = wm_res.details
            if wm_res.success:
                result.message = f"Filigrane image appliqué sur {wm_res.pages_affected} page(s)"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Image watermark failed: {e}", "Toolkit")
        return result

    def remove_watermark(
        self,
        input_path: str,
        output_path: str,
        mode: str = "safe",
        threshold: float = 0.8,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T23 — Supprime les filigranes (safe = nos tags, heuristic = recurrents)."""
        result = OperationResult(success=False, operation=OperationType.WATERMARK_REMOVE, input_files=[input_path])
        try:
            from . import watermark_advanced as wa

            wm_res = wa.remove_watermark(
                input_path, output_path, mode=mode, threshold=threshold,
                progress_callback=progress_callback,
            )
            result.success = wm_res.success
            result.output_files = [output_path] if wm_res.success else []
            result.error = wm_res.error
            result.details = wm_res.details
            if wm_res.success:
                result.message = f"Filigranes traités sur {wm_res.pages_affected} page(s)"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Remove watermark failed: {e}", "Toolkit")
        return result

    def set_xmp_metadata(
        self,
        input_path: str,
        output_path: str,
        dc_fields: dict[str, str] | None = None,
        license: str | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> OperationResult:
        """T24 — Edite les metadonnees XMP (Dublin Core + licences CC)."""
        result = OperationResult(success=False, operation=OperationType.XMP_METADATA, input_files=[input_path])
        try:
            from . import watermark_advanced as wa

            xmp_res = wa.set_xmp_metadata(
                input_path, output_path, dc_fields=dc_fields, license=license,
                progress_callback=progress_callback,
            )
            result.success = xmp_res.success
            result.output_files = [output_path] if xmp_res.success else []
            result.error = xmp_res.error
            result.details = xmp_res.details
            if xmp_res.success:
                result.message = f"{xmp_res.fields_set} champ(s) XMP ecrit(s)"
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"XMP metadata failed: {e}", "Toolkit")
        return result
