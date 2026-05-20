"""
Core PDF Engine for PDF Tools Pro.
Unified PDF manipulation using PyMuPDF (fitz) as primary and PyPDF2 as secondary.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

# Primary PDF library - PyMuPDF (fitz). When unavailable, ``fitz`` stays
# bound to ``None`` and runtime guards (``if FITZ_AVAILABLE``) gate every
# usage. Type annotations elsewhere use ``Any`` to keep mypy honest.
try:
    import fitz

    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False
    fitz = None

# Secondary PDF library — preference pour pypdf (PyPDF2 est deprecated
# depuis 2024 et emet un DeprecationWarning a chaque import). Fallback
# vers PyPDF2 si pypdf est absent (pour les environnements legacy).
# PdfMerger a ete retire dans pypdf 5+ : on utilise PdfWriter().append()
# (cf. merge_pdfs ci-dessous). Les noms exposes ici sont stables.
# We assign Any to the class names on the failure path so mypy doesn't
# infer ``None`` as a type substitute for the missing imports.
PdfReader: Any
PdfWriter: Any
PdfMerger: Any
PDF_BACKEND: str = "none"
try:
    from pypdf import PdfReader, PdfWriter

    PdfMerger = None  # retire dans pypdf 5+, on utilise PdfWriter.append()
    PYPDF2_AVAILABLE = True
    PDF_BACKEND = "pypdf"
except ImportError:
    try:
        from PyPDF2 import PdfMerger, PdfReader, PdfWriter  # type: ignore[no-redef]

        PYPDF2_AVAILABLE = True
        PDF_BACKEND = "PyPDF2"
    except ImportError:
        PYPDF2_AVAILABLE = False
        PdfReader = None
        PdfWriter = None
        PdfMerger = None

# For PDF generation
try:
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from .logger import get_logger


class CompressionLevel(Enum):
    """PDF compression levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ImageFormat(Enum):
    """Image export formats."""

    PNG = "png"
    JPEG = "jpeg"
    TIFF = "tiff"


@dataclass
class PDFMetadata:
    """PDF metadata container."""

    title: str = ""
    author: str = ""
    subject: str = ""
    keywords: str = ""
    creator: str = ""
    producer: str = ""
    creation_date: str = ""
    modification_date: str = ""
    page_count: int = 0
    file_size: int = 0
    encrypted: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "title": self.title,
            "author": self.author,
            "subject": self.subject,
            "keywords": self.keywords,
            "creator": self.creator,
            "producer": self.producer,
            "creation_date": self.creation_date,
            "modification_date": self.modification_date,
            "page_count": self.page_count,
            "file_size": self.file_size,
            "encrypted": self.encrypted,
        }


@dataclass
class PageInfo:
    """PDF page information."""

    number: int
    width: float
    height: float
    rotation: int
    has_text: bool = True
    has_images: bool = False


@dataclass
class AnnotationData:
    """PDF annotation data."""

    type: str
    page: int
    rect: tuple[float, float, float, float]
    content: str = ""
    author: str = ""
    color: tuple[float, float, float] | None = None
    created: str = ""
    modified: str = ""
    subject: str = ""
    opacity: float = 1.0


class PDFEngine:
    """Core PDF manipulation engine.

    Audit pdftoolspro.log 2026-05-13 — chaque méthode qui retourne
    ``bool`` (merge / split / compress / unlock / watermark / ...) stocke
    son dernier message d'erreur dans :attr:`last_error` AVANT de
    renvoyer ``False``. Cela permet au caller (typiquement le toolkit
    module) de propager une erreur explicite dans ``OperationResult.error``
    au lieu de laisser la chaîne vide ("Échec sur X:" sans contexte).
    """

    def __init__(self) -> None:
        """Initialize PDF engine."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE and not PYPDF2_AVAILABLE:
            raise RuntimeError("No PDF library available. Install PyMuPDF or PyPDF2.")

        self._current_doc: Any | None = None
        self._current_path: str | None = None
        # Dernier message d'erreur observé par une méthode publique.
        # Lu par les callers qui retournent ``OperationResult`` pour
        # éviter les ``error=""`` dans le log applicatif.
        self.last_error: str = ""

    def _set_error(self, msg: str, module: str = "PDFEngine") -> None:
        """Log + cache le dernier message d'erreur sur l'instance."""
        self.last_error = msg
        self.logger.error(msg, module)

    @property
    def has_fitz(self) -> bool:
        """Check if PyMuPDF is available."""
        return FITZ_AVAILABLE

    @property
    def has_pypdf2(self) -> bool:
        """Check if PyPDF2 is available."""
        return PYPDF2_AVAILABLE

    # ==================== File Operations ====================

    def open(self, path: str, password: str = "") -> bool:
        """Open a PDF file."""
        try:
            if FITZ_AVAILABLE:
                self._current_doc = fitz.open(path)
                if self._current_doc.is_encrypted:
                    if password:
                        self._current_doc.authenticate(password)
                    else:
                        self.logger.warning(f"PDF is encrypted: {path}", "PDFEngine")
            else:
                self._current_doc = PdfReader(path)
                if self._current_doc.is_encrypted:
                    if password:
                        self._current_doc.decrypt(password)

            self._current_path = path
            self.logger.debug(f"Opened PDF: {path}", "PDFEngine")
            return True
        except Exception as e:
            self.logger.error(f"Failed to open PDF: {e}", "PDFEngine")
            return False

    def close(self) -> None:
        """Close current PDF."""
        if self._current_doc and FITZ_AVAILABLE:
            self._current_doc.close()
        self._current_doc = None
        self._current_path = None

    def save(self, output_path: str, **kwargs: Any) -> bool:
        """Save current PDF to path."""
        try:
            if FITZ_AVAILABLE and self._current_doc:
                self._current_doc.save(
                    output_path,
                    garbage=kwargs.get("garbage", 4),
                    deflate=kwargs.get("deflate", True),
                    clean=kwargs.get("clean", True),
                )
            self.logger.success(f"Saved PDF: {output_path}", "PDFEngine")
            return True
        except Exception as e:
            self.logger.error(f"Failed to save PDF: {e}", "PDFEngine")
            return False

    # ==================== Metadata Operations ====================

    def get_metadata(self, path: str | None = None) -> PDFMetadata:
        """Get PDF metadata."""
        close_after = False

        if path and path != self._current_path:
            self.open(path)
            close_after = True

        metadata = PDFMetadata()

        try:
            if FITZ_AVAILABLE and self._current_doc:
                doc = self._current_doc
                meta = doc.metadata
                metadata.title = meta.get("title", "") or ""
                metadata.author = meta.get("author", "") or ""
                metadata.subject = meta.get("subject", "") or ""
                metadata.keywords = meta.get("keywords", "") or ""
                metadata.creator = meta.get("creator", "") or ""
                metadata.producer = meta.get("producer", "") or ""
                metadata.creation_date = meta.get("creationDate", "") or ""
                metadata.modification_date = meta.get("modDate", "") or ""
                metadata.page_count = doc.page_count
                metadata.encrypted = doc.is_encrypted

                if path:
                    metadata.file_size = os.path.getsize(path)
                elif self._current_path:
                    metadata.file_size = os.path.getsize(self._current_path)

            elif PYPDF2_AVAILABLE and self._current_doc:
                doc = self._current_doc
                info = doc.metadata or {}
                metadata.title = str(info.get("/Title", ""))
                metadata.author = str(info.get("/Author", ""))
                metadata.subject = str(info.get("/Subject", ""))
                metadata.keywords = str(info.get("/Keywords", ""))
                metadata.creator = str(info.get("/Creator", ""))
                metadata.producer = str(info.get("/Producer", ""))
                metadata.page_count = len(doc.pages)
                metadata.encrypted = doc.is_encrypted

        except Exception as e:
            self.logger.error(f"Failed to get metadata: {e}", "PDFEngine")

        if close_after:
            self.close()

        return metadata

    def set_metadata(self, path: str, metadata: dict[str, str], output_path: str | None = None) -> bool:
        """Set PDF metadata."""
        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)
                doc.set_metadata(metadata)
                doc.save(output_path or path, incremental=(output_path is None), encryption=0)
                doc.close()
            else:
                reader = PdfReader(path)
                writer = PdfWriter()

                for page in reader.pages:
                    writer.add_page(page)

                writer.add_metadata(metadata)

                with open(output_path or path, "wb") as f:
                    writer.write(f)

            self.logger.success(f"Updated metadata for: {path}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to set metadata: {e}", "PDFEngine")
            return False

    # ==================== Page Operations ====================

    def get_page_count(self, path: str | None = None) -> int:
        """Get number of pages in PDF."""
        if path:
            meta = self.get_metadata(path)
            return meta.page_count

        if FITZ_AVAILABLE and self._current_doc:
            return int(self._current_doc.page_count)
        elif PYPDF2_AVAILABLE and self._current_doc:
            return len(self._current_doc.pages)
        return 0

    def get_page_info(self, page_num: int) -> PageInfo | None:
        """Get information about a specific page."""
        if not self._current_doc:
            return None

        try:
            if FITZ_AVAILABLE:
                page = self._current_doc[page_num]
                return PageInfo(
                    number=page_num,
                    width=page.rect.width,
                    height=page.rect.height,
                    rotation=page.rotation,
                    has_text=bool(page.get_text()),
                    has_images=bool(page.get_images()),
                )
        except Exception as e:
            self.logger.error(f"Failed to get page info: {e}", "PDFEngine")
        return None

    def extract_pages(self, path: str, pages: list[int], output_path: str) -> bool:
        """Extract specific pages from PDF."""
        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)
                new_doc = fitz.open()

                for page_num in pages:
                    if 0 <= page_num < doc.page_count:
                        new_doc.insert_pdf(doc, from_page=page_num, to_page=page_num)

                new_doc.save(output_path)
                new_doc.close()
                doc.close()
            else:
                reader = PdfReader(path)
                writer = PdfWriter()

                for page_num in pages:
                    if 0 <= page_num < len(reader.pages):
                        writer.add_page(reader.pages[page_num])

                with open(output_path, "wb") as f:
                    writer.write(f)

            self.logger.success(f"Extracted {len(pages)} pages to: {output_path}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to extract pages: {e}", "PDFEngine")
            return False

    def rotate_pages(self, path: str, pages: list[int], rotation: int, output_path: str) -> bool:
        """Rotate specific pages in PDF.

        Si ``pages`` est vide ou None, toutes les pages du document
        sont pivotées (équivalent au mode « all » dans l'UI).
        """
        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)

                # Mode "all" : si la liste est vide, on pivote toutes les pages
                pages_to_rotate = pages if pages else list(range(doc.page_count))

                for page_num in pages_to_rotate:
                    if 0 <= page_num < doc.page_count:
                        page = doc[page_num]
                        # Combine l'angle existant + le nouvel angle
                        # (set_rotation absolue serait OK aussi sur PDF normal)
                        page.set_rotation((page.rotation + rotation) % 360)

                doc.save(output_path)
                doc.close()
            else:
                reader = PdfReader(path)
                writer = PdfWriter()

                # Mode "all" : si la liste est vide, on pivote toutes les pages
                pages_set = set(pages) if pages else set(range(len(reader.pages)))

                for i, page in enumerate(reader.pages):
                    if i in pages_set:
                        page.rotate(rotation)
                    writer.add_page(page)

                with open(output_path, "wb") as f:
                    writer.write(f)

            self.logger.success(f"Rotated pages in: {output_path}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to rotate pages: {e}", "PDFEngine")
            return False

    def remove_pages(self, path: str, pages: list[int], output_path: str) -> bool:
        """Remove specific pages from PDF."""
        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)
                pages_to_keep = [i for i in range(doc.page_count) if i not in pages]
                new_doc = fitz.open()

                for page_num in pages_to_keep:
                    new_doc.insert_pdf(doc, from_page=page_num, to_page=page_num)

                new_doc.save(output_path)
                new_doc.close()
                doc.close()
            else:
                reader = PdfReader(path)
                writer = PdfWriter()

                for i, page in enumerate(reader.pages):
                    if i not in pages:
                        writer.add_page(page)

                with open(output_path, "wb") as f:
                    writer.write(f)

            self.logger.success(f"Removed {len(pages)} pages from: {path}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to remove pages: {e}", "PDFEngine")
            return False

    def reorder_pages(self, path: str, new_order: list[int], output_path: str) -> bool:
        """Reorder pages in PDF."""
        return self.extract_pages(path, new_order, output_path)

    # ==================== Merge & Split ====================

    def merge_pdfs(self, paths: list[str], output_path: str) -> bool:
        """Fusionne plusieurs PDFs en un seul.

        Robustesse : chaque source est ouverte individuellement avec
        gestion d'exception. Les fichiers chiffrés / corrompus / vides
        sont skippés avec un avertissement, et la fusion continue avec
        les sources valides. Si aucune source n'est valide, retourne
        False avec un message d'erreur clair.
        """
        if FITZ_AVAILABLE:
            result = None
            skipped: list[tuple[str, str]] = []
            merged_count = 0
            try:
                result = fitz.open()

                for path in paths:
                    # Ouverture défensive : on attrape tout (chiffrement,
                    # format invalide, fichier introuvable...) sans
                    # casser la fusion globale.
                    try:
                        doc = fitz.open(path)
                    except Exception as open_err:
                        skipped.append((path, f"ouverture impossible : {open_err}"))
                        continue

                    try:
                        if doc.is_encrypted or doc.needs_pass:
                            skipped.append((path, "PDF chiffré (déverrouillez-le d'abord)"))
                            continue
                        # Tester l'accès à page_count dans un try sépéré :
                        # certains PDFs déclenchent l'exception PyMuPDF
                        # 'returned a result with an exception set' à cet
                        # appel précisément.
                        try:
                            n_pages = doc.page_count
                        except Exception as pc_err:
                            skipped.append((path, f"PDF corrompu : {pc_err}"))
                            continue
                        if n_pages == 0:
                            skipped.append((path, "PDF vide (0 page)"))
                            continue

                        result.insert_pdf(doc)
                        merged_count += 1
                    finally:
                        doc.close()

                # Aucun PDF valide à fusionner
                if merged_count == 0:
                    detail = "; ".join(f"{Path(p).name}: {r}" for p, r in skipped[:3])
                    if len(skipped) > 3:
                        detail += f" (+{len(skipped) - 3} autres)"
                    self._set_error(
                        f"Fusion impossible : aucun PDF valide parmi {len(paths)} source(s). {detail}"
                    )
                    return False

                result.save(output_path)
                if skipped:
                    self.logger.warning(
                        f"Fusion partielle : {merged_count} fusionné(s), {len(skipped)} ignoré(s)",
                        "PDFEngine",
                    )
                    for p, reason in skipped:
                        self.logger.warning(f"  Ignoré {Path(p).name} : {reason}", "PDFEngine")
                self.logger.success(
                    f"Fusionné {merged_count}/{len(paths)} PDF(s) vers : {output_path}",
                    "PDFEngine",
                )
                return True
            except Exception as e:
                self._set_error(f"Échec de la fusion : {e}")
                return False
            finally:
                if result:
                    result.close()
        else:
            # Backend pypdf : PdfMerger a ete retire en pypdf 5+, on
            # utilise PdfWriter.append(). Le fallback PyPDF2 (PdfMerger
            # toujours dispo) est conserve pour les anciens environnements.
            try:
                if PdfMerger is not None:
                    merger = PdfMerger()
                    try:
                        for path in paths:
                            merger.append(path)
                        merger.write(output_path)
                    finally:
                        merger.close()
                else:
                    writer = PdfWriter()
                    try:
                        for path in paths:
                            writer.append(path)
                        with open(output_path, "wb") as fh:
                            writer.write(fh)
                    finally:
                        # PdfWriter dispose d'un close() depuis pypdf 4.x
                        if hasattr(writer, "close"):
                            writer.close()
                self.logger.success(f"Merged {len(paths)} PDFs to: {output_path}", "PDFEngine")
                return True
            except Exception as e:
                self._set_error(f"Failed to merge PDFs: {e}")
                return False

    def split_pdf(self, path: str, output_dir: str, pages_per_split: int = 1) -> list[str]:
        """Split PDF into multiple files."""
        output_files = []

        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)
                base_name = Path(path).stem

                for i in range(0, doc.page_count, pages_per_split):
                    new_doc = fitz.open()
                    end_page = min(i + pages_per_split, doc.page_count)
                    new_doc.insert_pdf(doc, from_page=i, to_page=end_page - 1)

                    output_path = os.path.join(output_dir, f"{base_name}_part{i // pages_per_split + 1}.pdf")
                    new_doc.save(output_path)
                    new_doc.close()
                    output_files.append(output_path)

                doc.close()
            else:
                reader = PdfReader(path)
                base_name = Path(path).stem

                for i in range(0, len(reader.pages), pages_per_split):
                    writer = PdfWriter()
                    end_page = min(i + pages_per_split, len(reader.pages))

                    for j in range(i, end_page):
                        writer.add_page(reader.pages[j])

                    output_path = os.path.join(output_dir, f"{base_name}_part{i // pages_per_split + 1}.pdf")
                    with open(output_path, "wb") as f:
                        writer.write(f)
                    output_files.append(output_path)

            self.logger.success(f"Split PDF into {len(output_files)} files", "PDFEngine")

        except Exception as e:
            self._set_error(f"Failed to split PDF: {e}")

        return output_files

    # ==================== Compression ====================

    def compress_pdf(
        self, path: str, output_path: str, level: CompressionLevel = CompressionLevel.MEDIUM, image_quality: int = 85
    ) -> bool:
        """Compress PDF to reduce file size."""
        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Compression requires PyMuPDF", "PDFEngine")
                return False

            doc = fitz.open(path)

            # Set compression parameters based on level
            if level == CompressionLevel.LOW:
                garbage = 1
                deflate = False
                image_qual = 95
            elif level == CompressionLevel.MEDIUM:
                garbage = 3
                deflate = True
                image_qual = image_quality
            else:  # HIGH
                garbage = 4
                deflate = True
                image_qual = max(50, image_quality - 30)

            # Compress images on each page
            for page in doc:
                images = page.get_images(full=True)
                for img in images:
                    try:
                        xref = img[0]
                        pix = fitz.Pixmap(doc, xref)
                        if pix.n >= 5:  # CMYK
                            pix = fitz.Pixmap(fitz.csRGB, pix)

                        # Reduce image quality
                        img_data = pix.tobytes("jpeg", jpg_quality=image_qual)
                        doc.xref_stream_raw(xref, img_data)
                    except Exception:
                        pass

            doc.save(output_path, garbage=garbage, deflate=deflate, clean=True, pretty=False)
            doc.close()

            # Report compression results
            original_size = os.path.getsize(path)
            new_size = os.path.getsize(output_path)
            reduction = ((original_size - new_size) / original_size) * 100

            self.logger.success(
                f"Compressed PDF: {reduction:.1f}% reduction ({original_size // 1024}KB → {new_size // 1024}KB)",
                "PDFEngine",
            )
            return True

        except Exception as e:
            self._set_error(f"Failed to compress PDF: {e}")
            return False

    # ==================== Text Extraction ====================

    def extract_text(self, path: str | None = None, pages: list[int] | None = None) -> str:
        """Extract text from PDF."""
        close_after = False

        if path and path != self._current_path:
            self.open(path)
            close_after = True

        text_parts = []

        try:
            if FITZ_AVAILABLE and self._current_doc:
                doc = self._current_doc
                page_range = pages if pages else range(doc.page_count)

                for page_num in page_range:
                    if 0 <= page_num < doc.page_count:
                        page = doc[page_num]
                        text_parts.append(page.get_text())

            elif PYPDF2_AVAILABLE and self._current_doc:
                doc = self._current_doc
                page_range = pages if pages else range(len(doc.pages))

                for page_num in page_range:
                    if 0 <= page_num < len(doc.pages):
                        text_parts.append(doc.pages[page_num].extract_text() or "")

        except Exception as e:
            self.logger.error(f"Failed to extract text: {e}", "PDFEngine")

        if close_after:
            self.close()

        return "\n".join(text_parts)

    # ==================== Image Operations ====================

    def extract_images(
        self, path: str, output_dir: str, format: ImageFormat = ImageFormat.PNG, min_size: int = 100
    ) -> list[str]:
        """Extract images from PDF."""
        output_files = []

        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Image extraction requires PyMuPDF", "PDFEngine")
                return []

            doc = fitz.open(path)
            base_name = Path(path).stem

            for page_num in range(doc.page_count):
                page = doc[page_num]
                images = page.get_images(full=True)

                for img_idx, img in enumerate(images):
                    try:
                        xref = img[0]
                        pix = fitz.Pixmap(doc, xref)

                        if pix.width < min_size or pix.height < min_size:
                            continue

                        if pix.n >= 5:  # CMYK
                            pix = fitz.Pixmap(fitz.csRGB, pix)

                        ext = format.value
                        output_path = os.path.join(output_dir, f"{base_name}_p{page_num + 1}_img{img_idx + 1}.{ext}")

                        if format == ImageFormat.JPEG:
                            pix.save(output_path, "jpeg")
                        else:
                            pix.save(output_path)

                        output_files.append(output_path)
                    except Exception:
                        pass

            doc.close()
            self.logger.success(f"Extracted {len(output_files)} images", "PDFEngine")

        except Exception as e:
            self.logger.error(f"Failed to extract images: {e}", "PDFEngine")

        return output_files

    def pdf_to_images(
        self,
        path: str,
        output_dir: str,
        format: ImageFormat = ImageFormat.PNG,
        dpi: int = 150,
        pages: list[int] | None = None,
    ) -> list[str]:
        """Convert PDF pages to images."""
        output_files = []

        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Page to image requires PyMuPDF", "PDFEngine")
                return []

            doc = fitz.open(path)
            base_name = Path(path).stem

            zoom = dpi / 72
            mat = fitz.Matrix(zoom, zoom)

            page_range = pages if pages else range(doc.page_count)

            for page_num in page_range:
                if 0 <= page_num < doc.page_count:
                    page = doc[page_num]
                    pix = page.get_pixmap(matrix=mat)

                    ext = format.value
                    output_path = os.path.join(output_dir, f"{base_name}_page{page_num + 1}.{ext}")

                    if format == ImageFormat.JPEG:
                        pix.save(output_path, "jpeg")
                    else:
                        pix.save(output_path)

                    output_files.append(output_path)

            doc.close()
            self.logger.success(f"Converted {len(output_files)} pages to images", "PDFEngine")

        except Exception as e:
            self.logger.error(f"Failed to convert pages to images: {e}", "PDFEngine")

        return output_files

    # ==================== Security ====================

    def protect_pdf(
        self, path: str, output_path: str, user_password: str = "", owner_password: str = "", permissions: int = -1
    ) -> bool:
        """Add password protection to PDF."""
        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)

                perm = fitz.PDF_PERM_PRINT | fitz.PDF_PERM_COPY
                if permissions != -1:
                    perm = permissions

                doc.save(
                    output_path,
                    encryption=fitz.PDF_ENCRYPT_AES_256,
                    user_pw=user_password,
                    owner_pw=owner_password or user_password,
                    permissions=perm,
                )
                doc.close()
            else:
                reader = PdfReader(path)
                writer = PdfWriter()

                for page in reader.pages:
                    writer.add_page(page)

                writer.encrypt(user_password=user_password, owner_password=owner_password or user_password)

                with open(output_path, "wb") as f:
                    writer.write(f)

            self.logger.success(f"Protected PDF: {output_path}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to protect PDF: {e}", "PDFEngine")
            return False

    def unlock_pdf(self, path: str, password: str, output_path: str) -> bool:
        """Remove password protection from PDF."""
        try:
            if FITZ_AVAILABLE:
                doc = fitz.open(path)

                if doc.is_encrypted:
                    if not doc.authenticate(password):
                        self.logger.error("Invalid password", "PDFEngine")
                        doc.close()
                        return False

                # PDF_ENCRYPT_NONE strips encryption; the previous value
                # ``encryption=0`` is PDF_ENCRYPT_KEEP, which preserves
                # the cipher and keeps the user prompt active.
                doc.save(output_path, encryption=fitz.PDF_ENCRYPT_NONE)
                doc.close()
            else:
                reader = PdfReader(path)

                if reader.is_encrypted:
                    reader.decrypt(password)

                writer = PdfWriter()
                for page in reader.pages:
                    writer.add_page(page)

                with open(output_path, "wb") as f:
                    writer.write(f)

            self.logger.success(f"Unlocked PDF: {output_path}", "PDFEngine")
            return True

        except Exception as e:
            self._set_error(f"Failed to unlock PDF: {e}")
            return False

    # ==================== Annotations ====================

    def get_annotations(self, path: str | None = None) -> list[AnnotationData]:
        """Get all annotations from PDF."""
        close_after = False

        if path and path != self._current_path:
            self.open(path)
            close_after = True

        annotations = []

        try:
            if FITZ_AVAILABLE and self._current_doc:
                doc = self._current_doc

                for page_num in range(doc.page_count):
                    page = doc[page_num]

                    for annot in page.annots():
                        ann_data = AnnotationData(
                            type=annot.type[1],
                            page=page_num,
                            rect=tuple(annot.rect),
                            content=annot.info.get("content", ""),
                            author=annot.info.get("title", ""),
                            subject=annot.info.get("subject", ""),
                            created=annot.info.get("creationDate", ""),
                            modified=annot.info.get("modDate", ""),
                            opacity=annot.opacity,
                        )

                        if annot.colors:
                            ann_data.color = annot.colors.get("stroke") or annot.colors.get("fill")

                        annotations.append(ann_data)

        except Exception as e:
            self.logger.error(f"Failed to get annotations: {e}", "PDFEngine")

        if close_after:
            self.close()

        return annotations

    def add_text_annotation(
        self,
        path: str,
        page_num: int,
        x: float,
        y: float,
        text: str,
        output_path: str,
        color: tuple[float, float, float] = (1, 1, 0),
        font_size: int = 12,
    ) -> bool:
        """Add text annotation to PDF."""
        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Annotations require PyMuPDF", "PDFEngine")
                return False

            doc = fitz.open(path)

            if 0 <= page_num < doc.page_count:
                page = doc[page_num]
                point = fitz.Point(x, y)

                annot = page.add_text_annot(point, text)
                annot.set_colors(stroke=color)
                annot.update()

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Added annotation to page {page_num + 1}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add annotation: {e}", "PDFEngine")
            return False

    def add_highlight(
        self,
        path: str,
        page_num: int,
        rect: tuple[float, float, float, float],
        output_path: str,
        color: tuple[float, float, float] = (1, 1, 0),
    ) -> bool:
        """Add highlight annotation to PDF."""
        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Highlights require PyMuPDF", "PDFEngine")
                return False

            doc = fitz.open(path)

            if 0 <= page_num < doc.page_count:
                page = doc[page_num]
                annot = page.add_highlight_annot(fitz.Rect(rect))
                annot.set_colors(stroke=color)
                annot.update()

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Added highlight to page {page_num + 1}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add highlight: {e}", "PDFEngine")
            return False

    # ==================== Watermark ====================

    def add_watermark(
        self,
        path: str,
        output_path: str,
        text: str = "",
        image_path: str = "",
        opacity: float = 0.3,
        rotation: float = 45,
        position: str = "center",
    ) -> bool:
        """Add watermark to PDF."""
        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Watermarks require PyMuPDF", "PDFEngine")
                return False

            doc = fitz.open(path)

            for page in doc:
                rect = page.rect

                if text:
                    # Text watermark
                    font_size = min(rect.width, rect.height) / 10

                    if position == "center":
                        point = fitz.Point(rect.width / 2, rect.height / 2)
                    elif position == "top":
                        point = fitz.Point(rect.width / 2, rect.height / 4)
                    else:
                        point = fitz.Point(rect.width / 2, rect.height * 3 / 4)

                    # PyMuPDF's ``Page.insert_text`` accepts:
                    #   - rotate: int multiple of 90 (0/90/180/270);
                    #     ``45`` raises ``bad rotate value``.
                    #   - fill_opacity / stroke_opacity (NOT a bare
                    #     ``opacity=`` kwarg, which raises a TypeError).
                    # We round the user-supplied rotation to the
                    # nearest valid step so callers can keep passing
                    # 45 without crashing the run.
                    safe_rotate = int(round(float(rotation) / 90.0) * 90) % 360
                    page.insert_text(
                        point,
                        text,
                        fontsize=font_size,
                        rotate=safe_rotate,
                        color=(0.5, 0.5, 0.5),
                        fill_opacity=opacity,
                        stroke_opacity=opacity,
                    )

                elif image_path and os.path.exists(image_path):
                    # Image watermark
                    img_rect = fitz.Rect(rect.width / 4, rect.height / 4, rect.width * 3 / 4, rect.height * 3 / 4)
                    page.insert_image(img_rect, filename=image_path, overlay=True)

            doc.save(output_path)
            doc.close()

            self.logger.success("Added watermark to PDF", "PDFEngine")
            return True

        except Exception as e:
            self._set_error(f"Failed to add watermark: {e}")
            return False

    # ==================== Repair ====================

    def repair_pdf(self, path: str, output_path: str) -> bool:
        """Attempt to repair corrupted PDF."""
        try:
            if not FITZ_AVAILABLE:
                self.logger.error("Repair requires PyMuPDF", "PDFEngine")
                return False

            # Try to open with repair option
            doc = fitz.open(path)

            # Save with clean/garbage collection
            doc.save(output_path, garbage=4, deflate=True, clean=True, pretty=False)
            doc.close()

            self.logger.success(f"Repaired PDF: {output_path}", "PDFEngine")
            return True

        except Exception as e:
            self.logger.error(f"Failed to repair PDF: {e}", "PDFEngine")
            return False
