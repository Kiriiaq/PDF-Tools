"""
PDF Annotator Module - Add text annotations to PDFs.
Consolidated from PDF Annotate functionality.
"""

import os
from typing import Optional, List, Dict, Any, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

try:
    import fitz
    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

from ..core.logger import get_logger
from ..utils.file_utils import FileUtils
from ..utils.validators import Validators


class AnnotationType(Enum):
    """Types of annotations."""
    TEXT = "text"
    HIGHLIGHT = "highlight"
    UNDERLINE = "underline"
    STRIKEOUT = "strikeout"
    SQUIGGLY = "squiggly"
    FREETEXT = "freetext"
    STAMP = "stamp"
    COMMENT = "comment"


@dataclass
class AnnotationStyle:
    """Annotation styling options."""
    color: str = "#FFFF00"  # Yellow
    opacity: float = 0.8
    font_size: int = 12
    font_name: str = "Helvetica"
    border_width: float = 1.0
    fill_color: Optional[str] = None


@dataclass
class Annotation:
    """Annotation data structure."""
    type: AnnotationType
    page: int
    x: float
    y: float
    text: str = ""
    width: float = 0
    height: float = 0
    style: AnnotationStyle = field(default_factory=AnnotationStyle)


@dataclass
class AnnotationResult:
    """Result of annotation operation."""
    success: bool
    input_path: str
    output_path: str = ""
    annotations_added: int = 0
    error: str = ""


class PDFAnnotator:
    """PDF annotation module."""

    def __init__(self) -> None:
        """Initialize annotator."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for annotations", "Annotator")

    @staticmethod
    def hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
        """Convert hex color to RGB tuple (0-1 range)."""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255
        g = int(hex_color[2:4], 16) / 255
        b = int(hex_color[4:6], 16) / 255
        return (r, g, b)

    def add_text_annotation(self, input_path: str, output_path: str,
                            page: int, x: float, y: float,
                            text: str, style: Optional[AnnotationStyle] = None) -> bool:
        """Add a text annotation to PDF."""
        if not FITZ_AVAILABLE:
            return False

        style = style or AnnotationStyle()

        try:
            doc = fitz.open(input_path)

            if 0 <= page < doc.page_count:
                pdf_page = doc[page]
                point = fitz.Point(x, y)

                color = self.hex_to_rgb(style.color)
                annot = pdf_page.add_text_annot(point, text)
                annot.set_colors(stroke=color)
                annot.set_opacity(style.opacity)
                annot.update()

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Added text annotation to page {page + 1}", "Annotator")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add annotation: {e}", "Annotator")
            return False

    def add_freetext_annotation(self, input_path: str, output_path: str,
                                 page: int, rect: Tuple[float, float, float, float],
                                 text: str, style: Optional[AnnotationStyle] = None) -> bool:
        """Add a free text annotation to PDF."""
        if not FITZ_AVAILABLE:
            return False

        style = style or AnnotationStyle()

        try:
            doc = fitz.open(input_path)

            if 0 <= page < doc.page_count:
                pdf_page = doc[page]

                color = self.hex_to_rgb(style.color)
                fill = self.hex_to_rgb(style.fill_color) if style.fill_color else None

                annot = pdf_page.add_freetext_annot(
                    fitz.Rect(rect),
                    text,
                    fontsize=style.font_size,
                    fontname=style.font_name,
                    text_color=color,
                    fill_color=fill,
                    border_color=color
                )
                annot.set_opacity(style.opacity)
                annot.update()

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Added freetext annotation to page {page + 1}", "Annotator")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add freetext annotation: {e}", "Annotator")
            return False

    def add_highlight_annotation(self, input_path: str, output_path: str,
                                  page: int, rect: Tuple[float, float, float, float],
                                  style: Optional[AnnotationStyle] = None) -> bool:
        """Add a highlight annotation to PDF."""
        if not FITZ_AVAILABLE:
            return False

        style = style or AnnotationStyle()

        try:
            doc = fitz.open(input_path)

            if 0 <= page < doc.page_count:
                pdf_page = doc[page]

                color = self.hex_to_rgb(style.color)
                annot = pdf_page.add_highlight_annot(fitz.Rect(rect))
                annot.set_colors(stroke=color)
                annot.set_opacity(style.opacity)
                annot.update()

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Added highlight to page {page + 1}", "Annotator")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add highlight: {e}", "Annotator")
            return False

    def add_stamp_annotation(self, input_path: str, output_path: str,
                              page: int, rect: Tuple[float, float, float, float],
                              stamp_name: str = "Approved") -> bool:
        """Add a stamp annotation to PDF."""
        if not FITZ_AVAILABLE:
            return False

        try:
            doc = fitz.open(input_path)

            if 0 <= page < doc.page_count:
                pdf_page = doc[page]
                annot = pdf_page.add_stamp_annot(fitz.Rect(rect), stamp=stamp_name)
                annot.update()

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Added stamp to page {page + 1}", "Annotator")
            return True

        except Exception as e:
            self.logger.error(f"Failed to add stamp: {e}", "Annotator")
            return False

    def add_multiple_annotations(self, input_path: str, output_path: str,
                                  annotations: List[Annotation],
                                  progress_callback: Optional[Callable[[float, str], None]] = None,
                                  is_cancelled: Optional[Callable[[], bool]] = None) -> AnnotationResult:
        """Add multiple annotations to PDF."""
        if not FITZ_AVAILABLE:
            return AnnotationResult(
                success=False,
                input_path=input_path,
                error="PyMuPDF required"
            )

        result = AnnotationResult(
            success=False,
            input_path=input_path,
            output_path=output_path
        )

        try:
            doc = fitz.open(input_path)
            total = len(annotations)
            added = 0

            for i, annot in enumerate(annotations):
                # Check cancellation
                if is_cancelled and is_cancelled():
                    break

                # Report progress
                if progress_callback:
                    progress_callback((i + 1) / total * 100, f"Annotation {i + 1}/{total}")

                if not (0 <= annot.page < doc.page_count):
                    continue

                pdf_page = doc[annot.page]
                color = self.hex_to_rgb(annot.style.color)

                try:
                    if annot.type == AnnotationType.TEXT:
                        point = fitz.Point(annot.x, annot.y)
                        pdf_annot = pdf_page.add_text_annot(point, annot.text)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.FREETEXT:
                        rect = fitz.Rect(annot.x, annot.y,
                                        annot.x + annot.width, annot.y + annot.height)
                        fill = self.hex_to_rgb(annot.style.fill_color) if annot.style.fill_color else None
                        pdf_annot = pdf_page.add_freetext_annot(
                            rect, annot.text,
                            fontsize=annot.style.font_size,
                            text_color=color,
                            fill_color=fill
                        )

                    elif annot.type == AnnotationType.HIGHLIGHT:
                        rect = fitz.Rect(annot.x, annot.y,
                                        annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_highlight_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.UNDERLINE:
                        rect = fitz.Rect(annot.x, annot.y,
                                        annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_underline_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.STRIKEOUT:
                        rect = fitz.Rect(annot.x, annot.y,
                                        annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_strikeout_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.SQUIGGLY:
                        rect = fitz.Rect(annot.x, annot.y,
                                        annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_squiggly_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    else:
                        continue

                    pdf_annot.set_opacity(annot.style.opacity)
                    pdf_annot.update()
                    added += 1

                except Exception as e:
                    self.logger.warning(f"Skipped annotation: {e}", "Annotator")

            doc.save(output_path)
            doc.close()

            result.success = True
            result.annotations_added = added
            self.logger.success(f"Added {added} annotations", "Annotator")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Failed to add annotations: {e}", "Annotator")

        return result

    def add_annotation_to_pages(self, input_path: str, output_path: str,
                                 text: str,
                                 x: float, y: float,
                                 pages: Optional[List[int]] = None,
                                 annotation_type: AnnotationType = AnnotationType.TEXT,
                                 style: Optional[AnnotationStyle] = None,
                                 progress_callback: Optional[Callable[[float, str], None]] = None,
                                 is_cancelled: Optional[Callable[[], bool]] = None) -> AnnotationResult:
        """Add the same annotation to one or more pages (or all pages if ``pages`` is None).

        This avoids the "open the PDF twice" anti-pattern (once in the UI to
        count pages, once in the backend to apply annotations) by resolving
        ``pages=None`` to the full page range *inside* this method, using the
        single ``fitz.Document`` instance that will also perform the write.

        Args:
            input_path: source PDF path.
            output_path: destination PDF path.
            text: annotation text content.
            x: horizontal position (PDF points).
            y: vertical position (PDF points).
            pages: 0-indexed page list. ``None`` (or empty list) means "all pages".
            annotation_type: which AnnotationType to create on each page.
            style: annotation style; defaults to :class:`AnnotationStyle`.
            progress_callback: optional per-page progress reporter.
            is_cancelled: optional cancel check.

        Returns:
            An :class:`AnnotationResult` with ``annotations_added`` populated.
        """
        if not FITZ_AVAILABLE:
            return AnnotationResult(
                success=False,
                input_path=input_path,
                error="PyMuPDF required"
            )

        result = AnnotationResult(
            success=False,
            input_path=input_path,
            output_path=output_path,
        )
        style = style or AnnotationStyle()

        try:
            doc = fitz.open(input_path)

            # Resolve "all pages" inside this same document handle; no second open.
            if not pages:
                target_pages = list(range(doc.page_count))
            else:
                target_pages = [p for p in pages if 0 <= p < doc.page_count]

            annotations = [
                Annotation(
                    type=annotation_type,
                    page=p,
                    x=x,
                    y=y,
                    text=text,
                    style=style,
                )
                for p in target_pages
            ]
            total = len(annotations)
            added = 0

            for i, annot in enumerate(annotations):
                if is_cancelled and is_cancelled():
                    break

                if progress_callback:
                    progress_callback(
                        (i + 1) / total * 100 if total else 100.0,
                        f"Annotation {i + 1}/{total}"
                    )

                pdf_page = doc[annot.page]
                color = self.hex_to_rgb(annot.style.color)

                try:
                    if annot.type == AnnotationType.TEXT:
                        point = fitz.Point(annot.x, annot.y)
                        pdf_annot = pdf_page.add_text_annot(point, annot.text)
                        pdf_annot.set_colors(stroke=color)
                    elif annot.type == AnnotationType.FREETEXT:
                        rect = fitz.Rect(
                            annot.x, annot.y,
                            annot.x + max(annot.width, 200),
                            annot.y + max(annot.height, 50),
                        )
                        pdf_annot = pdf_page.add_freetext_annot(
                            rect, annot.text,
                            fontsize=annot.style.font_size,
                            text_color=color,
                        )
                    else:
                        # Unsupported for this helper (callers should use
                        # add_multiple_annotations for rect-based types).
                        continue

                    pdf_annot.set_opacity(annot.style.opacity)
                    pdf_annot.update()
                    added += 1
                except Exception as e:
                    self.logger.warning(f"Skipped annotation: {e}", "Annotator")

            doc.save(output_path)
            doc.close()

            result.success = True
            result.annotations_added = added
            self.logger.success(
                f"Added {added} annotations on {len(target_pages)} page(s)",
                "Annotator",
            )
        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Failed to add annotations: {e}", "Annotator")

        return result

    def annotate_batch(self, input_files: List[str],
                        output_dir: str,
                        annotations_per_file: Dict[str, List[Annotation]],
                        progress_callback: Optional[Callable[[float, str], None]] = None,
                        is_cancelled: Optional[Callable[[], bool]] = None) -> List[AnnotationResult]:
        """Process multiple files with annotations."""
        results = []
        total = len(input_files)

        for i, input_path in enumerate(input_files):
            if is_cancelled and is_cancelled():
                break

            if progress_callback:
                progress_callback(i / total * 100, f"Processing {Path(input_path).name}")

            # Get annotations for this file
            file_key = input_path
            annotations = annotations_per_file.get(file_key, [])

            # Generate output path
            output_path = FileUtils.get_output_path(
                input_path, "_annotated", output_dir
            )

            result = self.add_multiple_annotations(input_path, output_path, annotations)
            results.append(result)

        return results

    def remove_annotations(self, input_path: str, output_path: str,
                            pages: Optional[List[int]] = None,
                            annotation_types: Optional[List[AnnotationType]] = None) -> bool:
        """Remove annotations from PDF."""
        if not FITZ_AVAILABLE:
            return False

        try:
            doc = fitz.open(input_path)
            page_range = pages if pages else range(doc.page_count)

            for page_num in page_range:
                if not (0 <= page_num < doc.page_count):
                    continue

                pdf_page = doc[page_num]

                # Get all annotations on page
                annots_to_remove = []
                for annot in pdf_page.annots():
                    if annotation_types:
                        annot_type_name = annot.type[1].lower()
                        if not any(t.value in annot_type_name for t in annotation_types):
                            continue
                    annots_to_remove.append(annot)

                # Remove annotations (in reverse to avoid index issues)
                for annot in reversed(annots_to_remove):
                    pdf_page.delete_annot(annot)

            doc.save(output_path)
            doc.close()

            self.logger.success(f"Removed annotations from PDF", "Annotator")
            return True

        except Exception as e:
            self.logger.error(f"Failed to remove annotations: {e}", "Annotator")
            return False

    def get_annotation_count(self, input_path: str) -> Dict[str, int]:
        """Get count of annotations by type."""
        counts: Dict[str, int] = {}

        if not FITZ_AVAILABLE:
            return counts

        try:
            doc = fitz.open(input_path)

            for page in doc:
                for annot in page.annots():
                    annot_type = annot.type[1]
                    counts[annot_type] = counts.get(annot_type, 0) + 1

            doc.close()

        except Exception as e:
            self.logger.error(f"Failed to count annotations: {e}", "Annotator")

        return counts
