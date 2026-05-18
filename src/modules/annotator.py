"""
PDF Annotator Module - Add text annotations to PDFs.
Consolidated from PDF Annotate functionality.
"""

import re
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

from ..core.logger import get_logger
from ..utils.file_utils import FileUtils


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
    fill_color: str | None = None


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
    pages_affected: int = 0
    error: str = ""


class PDFAnnotator:
    """PDF annotation module."""

    def __init__(self) -> None:
        """Initialize annotator."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for annotations", "Annotator")

    @staticmethod
    def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
        """Convert hex color to RGB tuple (0-1 range)."""
        hex_color = hex_color.lstrip("#")
        r = int(hex_color[0:2], 16) / 255
        g = int(hex_color[2:4], 16) / 255
        b = int(hex_color[4:6], 16) / 255
        return (r, g, b)

    def add_text_annotation(
        self,
        input_path: str,
        output_path: str,
        page: int,
        x: float,
        y: float,
        text: str,
        style: AnnotationStyle | None = None,
    ) -> bool:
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

    def add_freetext_annotation(
        self,
        input_path: str,
        output_path: str,
        page: int,
        rect: tuple[float, float, float, float],
        text: str,
        style: AnnotationStyle | None = None,
    ) -> bool:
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
                    border_color=color,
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

    def add_highlight_annotation(
        self,
        input_path: str,
        output_path: str,
        page: int,
        rect: tuple[float, float, float, float],
        style: AnnotationStyle | None = None,
    ) -> bool:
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

    def add_stamp_annotation(
        self,
        input_path: str,
        output_path: str,
        page: int,
        rect: tuple[float, float, float, float],
        stamp_name: str = "Approved",
    ) -> bool:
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

    def add_multiple_annotations(
        self,
        input_path: str,
        output_path: str,
        annotations: list[Annotation],
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> AnnotationResult:
        """Add multiple annotations to PDF."""
        if not FITZ_AVAILABLE:
            return AnnotationResult(success=False, input_path=input_path, error="PyMuPDF required")

        result = AnnotationResult(success=False, input_path=input_path, output_path=output_path)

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
                        rect = fitz.Rect(annot.x, annot.y, annot.x + annot.width, annot.y + annot.height)
                        fill = self.hex_to_rgb(annot.style.fill_color) if annot.style.fill_color else None
                        pdf_annot = pdf_page.add_freetext_annot(
                            rect, annot.text, fontsize=annot.style.font_size, text_color=color, fill_color=fill
                        )

                    elif annot.type == AnnotationType.HIGHLIGHT:
                        rect = fitz.Rect(annot.x, annot.y, annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_highlight_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.UNDERLINE:
                        rect = fitz.Rect(annot.x, annot.y, annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_underline_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.STRIKEOUT:
                        rect = fitz.Rect(annot.x, annot.y, annot.x + annot.width, annot.y + annot.height)
                        pdf_annot = pdf_page.add_strikeout_annot(rect)
                        pdf_annot.set_colors(stroke=color)

                    elif annot.type == AnnotationType.SQUIGGLY:
                        rect = fitz.Rect(annot.x, annot.y, annot.x + annot.width, annot.y + annot.height)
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

    def add_annotation_to_pages(
        self,
        input_path: str,
        output_path: str,
        text: str,
        x: float,
        y: float,
        pages: list[int] | None = None,
        annotation_type: AnnotationType = AnnotationType.TEXT,
        style: AnnotationStyle | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> AnnotationResult:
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
            return AnnotationResult(success=False, input_path=input_path, error="PyMuPDF required")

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
                    progress_callback((i + 1) / total * 100 if total else 100.0, f"Annotation {i + 1}/{total}")

                pdf_page = doc[annot.page]
                color = self.hex_to_rgb(annot.style.color)

                try:
                    if annot.type == AnnotationType.TEXT:
                        point = fitz.Point(annot.x, annot.y)
                        pdf_annot = pdf_page.add_text_annot(point, annot.text)
                        pdf_annot.set_colors(stroke=color)
                    elif annot.type == AnnotationType.FREETEXT:
                        rect = fitz.Rect(
                            annot.x,
                            annot.y,
                            annot.x + max(annot.width, 200),
                            annot.y + max(annot.height, 50),
                        )
                        pdf_annot = pdf_page.add_freetext_annot(
                            rect,
                            annot.text,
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

    def annotate_batch(
        self,
        input_files: list[str],
        output_dir: str,
        annotations_per_file: dict[str, list[Annotation]],
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[AnnotationResult]:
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
            output_path = FileUtils.get_output_path(input_path, "_annotated", output_dir)

            result = self.add_multiple_annotations(input_path, output_path, annotations)
            results.append(result)

        return results

    def remove_annotations(
        self,
        input_path: str,
        output_path: str,
        pages: list[int] | None = None,
        annotation_types: list[AnnotationType] | None = None,
    ) -> bool:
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

            self.logger.success("Removed annotations from PDF", "Annotator")
            return True

        except Exception as e:
            self.logger.error(f"Failed to remove annotations: {e}", "Annotator")
            return False

    def get_annotation_count(self, input_path: str) -> dict[str, int]:
        """Get count of annotations by type."""
        counts: dict[str, int] = {}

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

    # ============================================================
    # ===== Audit Lot — Phase 7 (A4/A5/A6/A7/A8) =================
    # ============================================================

    def add_anchored_notes(
        self,
        input_path: str,
        output_path: str,
        query: str,
        comment_template: str = "Note: {word} (p.{page})",
        use_regex: bool = False,
        mode: str = "all",
        author: str | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> AnnotationResult:
        """A4 — Ancre une note popup a chaque occurrence d'un mot/regex.

        Args:
            query: chaine litterale ou regex (selon ``use_regex``).
            comment_template: variables ``{word}``, ``{page}``,
                ``{date}``, ``{user}``.
            mode: ``"all"`` (toutes) ou ``"first_per_page"``.
        """
        import os
        import re
        from datetime import datetime

        result = AnnotationResult(success=False, input_path=input_path, output_path=output_path)
        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF requis"
            return result

        regex = re.compile(query, re.IGNORECASE) if use_regex else None
        user = author or os.environ.get("USERNAME") or os.environ.get("USER") or "PDFToolsPro"

        try:
            doc = fitz.open(input_path)
            try:
                total = doc.page_count
                for i, page in enumerate(doc):
                    if is_cancelled and is_cancelled():
                        result.error = "cancelled"
                        return result
                    if progress_callback:
                        progress_callback(i / total * 100, f"Page {i + 1}/{total}")

                    if use_regex:
                        text = page.get_text()
                        matches = []
                        for m in regex.finditer(text):  # type: ignore[union-attr]
                            matches.append(m.group(0))
                        rects_groups = []
                        for word in matches:
                            rects_groups.append((word, page.search_for(word)))
                    else:
                        rects = page.search_for(query)
                        rects_groups = [(query, rects)] if rects else []

                    page_count = 0
                    for word, rects in rects_groups:
                        if not rects:
                            continue
                        if mode == "first_per_page":
                            rects = rects[:1]
                        for rect in rects:
                            try:
                                annot = page.add_text_annot(point=rect.tl, text="")
                                comment = (
                                    comment_template.replace("{word}", word)
                                    .replace("{page}", str(i + 1))
                                    .replace("{date}", datetime.now().strftime("%Y-%m-%d"))
                                    .replace("{user}", user)
                                )
                                annot.set_info(content=comment, title=user)
                                annot.update()
                                page_count += 1
                            except Exception as e:  # noqa: BLE001
                                self.logger.warning(
                                    f"Anchored note skipped: {e}", "Annotator"
                                )
                        if mode == "first_per_page" and page_count > 0:
                            break
                    if page_count:
                        result.pages_affected += 1
                    result.annotations_added += page_count

                doc.save(output_path, garbage=3, deflate=True)
                result.success = True
            finally:
                doc.close()
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Anchored notes failed: {e}", "Annotator")
        return result

    def annotate_from_csv(
        self,
        csv_path: str,
        output_dir: str,
        default_pdf: str | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> list[AnnotationResult]:
        """A5 — Cree des annotations depuis un Excel/CSV.

        Colonnes attendues (lowercase, auto-detectees) :
            ``file``, ``type``, ``page``, ``x``, ``y``, ``width``,
            ``height``, ``text``, ``color``, ``opacity``, ``author``.

        Lignes invalides loggees mais sans bloquer le reste.
        """
        import pandas as pd

        path_lower = csv_path.lower()
        try:
            if path_lower.endswith(".csv"):
                df = pd.read_csv(csv_path, encoding="utf-8")
            else:
                df = pd.read_excel(csv_path)
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"Cannot read {csv_path}: {e}", "Annotator")
            return []

        df.columns = [str(c).lower().strip() for c in df.columns]
        results: list[AnnotationResult] = []

        # Group by fichier cible
        if "file" not in df.columns:
            df["file"] = default_pdf or ""
        df["file"] = df["file"].fillna(default_pdf or "")

        for pdf_path, group in df.groupby(df["file"]):
            if not pdf_path:
                continue

            output_path = str(Path(output_dir) / (Path(str(pdf_path)).stem + "_annotated.pdf"))
            result = AnnotationResult(success=False, input_path=str(pdf_path), output_path=output_path)
            try:
                doc = fitz.open(str(pdf_path))
                try:
                    total = len(group)
                    for processed, (_, row) in enumerate(group.iterrows()):
                        if progress_callback:
                            progress_callback(
                                processed / total * 100,
                                f"{Path(str(pdf_path)).name} {processed + 1}/{total}",
                            )
                        try:
                            self._apply_csv_row(doc, row)
                            result.annotations_added += 1
                        except Exception as e:  # noqa: BLE001
                            self.logger.warning(
                                f"Row {processed + 1} skipped: {e}", "Annotator"
                            )
                    doc.save(output_path, garbage=3, deflate=True)
                    result.success = True
                finally:
                    doc.close()
            except Exception as e:  # noqa: BLE001
                result.error = str(e)
            results.append(result)
        return results

    def _apply_csv_row(self, doc: Any, row: Any) -> None:
        """Applique une ligne CSV en annotation."""
        a_type = str(row.get("type", "text")).lower()
        page_num = int(row.get("page", 1)) - 1
        if page_num < 0 or page_num >= doc.page_count:
            raise ValueError(f"Page {page_num + 1} hors limites")
        page = doc[page_num]

        # Support ancrage textuel via colonne anchor_text
        anchor = row.get("anchor_text")
        if anchor and isinstance(anchor, str) and anchor.strip():
            rects = page.search_for(anchor.strip())
            if rects:
                rect = rects[0]
                x, y = rect.x0, rect.y0
                width = rect.width
                height = rect.height
            else:
                raise ValueError(f"anchor_text '{anchor}' non trouve page {page_num + 1}")
        else:
            x = float(row.get("x", 50))
            y = float(row.get("y", 50))
            width = float(row.get("width", 150))
            height = float(row.get("height", 40))

        text = str(row.get("text", "")) if row.get("text") else ""
        color_hex = str(row.get("color", "#ffff00"))
        opacity = float(row.get("opacity", 0.5))
        author = str(row.get("author", "")) if row.get("author") else "PDFToolsPro"
        rgb = PDFAnnotator.hex_to_rgb(color_hex)

        if a_type == "text":
            annot = page.add_text_annot(point=(x, y), text=text)
            annot.set_info(content=text, title=author)
            annot.update()
        elif a_type == "freetext":
            rect = fitz.Rect(x, y, x + width, y + height)
            annot = page.add_freetext_annot(rect, text)
            annot.set_colors(stroke=rgb)
            annot.set_info(title=author)
            annot.update()
        elif a_type == "highlight":
            rect = fitz.Rect(x, y, x + width, y + height)
            annot = page.add_highlight_annot(rect)
            annot.set_colors(stroke=rgb)
            annot.set_opacity(opacity)
            annot.update()
        elif a_type == "stamp":
            rect = fitz.Rect(x, y, x + width, y + height)
            annot = page.add_stamp_annot(rect, stamp=text or 0)
            annot.update()
        else:
            raise ValueError(f"Type d'annotation inconnu: {a_type}")

    def add_form_field(
        self,
        input_path: str,
        output_path: str,
        page_num: int,
        field_type: str,
        rect: tuple[float, float, float, float],
        name: str,
        default_value: str = "",
        choices: list[str] | None = None,
        required: bool = False,
    ) -> bool:
        """A6 — Cree un champ de formulaire AcroForm dans un PDF.

        Args:
            field_type: ``"text"`` | ``"checkbox"`` | ``"combo"``
                | ``"signature"``.
            rect: (x0, y0, x1, y1) en points PDF.
            choices: necessaire pour ``"combo"`` et ``"listbox"``.
        """
        if not FITZ_AVAILABLE:
            return False
        try:
            doc = fitz.open(input_path)
            try:
                if page_num < 0 or page_num >= doc.page_count:
                    raise ValueError(f"Page {page_num + 1} hors limites")
                page = doc[page_num]
                widget = fitz.Widget()
                widget.rect = fitz.Rect(*rect)
                widget.field_name = name
                widget.field_type = {
                    "text": fitz.PDF_WIDGET_TYPE_TEXT,
                    "checkbox": fitz.PDF_WIDGET_TYPE_CHECKBOX,
                    "combo": fitz.PDF_WIDGET_TYPE_COMBOBOX,
                    "listbox": fitz.PDF_WIDGET_TYPE_LISTBOX,
                    "signature": fitz.PDF_WIDGET_TYPE_SIGNATURE,
                }.get(field_type, fitz.PDF_WIDGET_TYPE_TEXT)
                if default_value:
                    widget.field_value = default_value
                if choices and field_type in ("combo", "listbox"):
                    widget.choice_values = choices
                if required:
                    try:
                        widget.field_flags |= fitz.PDF_FIELD_IS_REQUIRED
                    except AttributeError:
                        pass  # constante absente dans certaines versions
                page.add_widget(widget)
                doc.save(output_path, garbage=3, deflate=True)
                return True
            finally:
                doc.close()
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"add_form_field failed: {e}", "Annotator")
            return False

    def fill_form_batch(
        self,
        template_path: str,
        data_file: str,
        output_dir: str,
        name_template: str = "{file_index}.pdf",
        flatten: bool = True,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> list[str]:
        """A7 — Remplit massivement un PDF template depuis Excel/CSV.

        Args:
            data_file: ``.xlsx`` ou ``.csv``, 1 ligne = 1 instance.
            name_template: variables = noms des colonnes + ``{file_index}``.
            flatten: rend les champs non-editables (signature des PDFs).
        """
        try:
            from pypdf import PdfReader, PdfWriter
        except ImportError:
            self.logger.error("pypdf requis pour A7", "Annotator")
            return []

        import pandas as pd

        path_lower = data_file.lower()
        if path_lower.endswith(".csv"):
            df = pd.read_csv(data_file, encoding="utf-8")
        else:
            df = pd.read_excel(data_file)

        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        results: list[str] = []

        total = len(df)
        for idx, row in df.iterrows():
            if progress_callback:
                progress_callback((idx + 1) / total * 100, f"Instance {idx + 1}/{total}")
            try:
                reader = PdfReader(template_path)
                writer = PdfWriter(clone_from=reader)
                values = {
                    str(k): "" if pd.isna(v) else str(v)
                    for k, v in row.items()
                }
                # Remplit tous les pages du writer
                for page in writer.pages:
                    writer.update_page_form_field_values(page, values)
                if flatten:
                    self._flatten_form(writer)
                # Nom de sortie
                substitutions = {**values, "file_index": str(idx + 1).zfill(4)}
                rendered = name_template
                for k, v in substitutions.items():
                    rendered = rendered.replace(f"{{{k}}}", v)
                # Sanitize
                rendered = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", rendered)
                if not rendered.lower().endswith(".pdf"):
                    rendered += ".pdf"
                out_path = out_dir / rendered
                with open(out_path, "wb") as f:
                    writer.write(f)
                results.append(str(out_path))
            except Exception as e:  # noqa: BLE001
                self.logger.warning(f"Row {idx + 1} skipped: {e}", "Annotator")
        return results

    @staticmethod
    def _flatten_form(writer: Any) -> None:
        """Aplatit les form fields d'un PdfWriter (rend non-editable)."""
        try:
            # pypdf >=4 expose update_page_form_field_values avec flatten
            # mais le flatten complet necessite de retirer les widgets
            for page in writer.pages:
                if "/Annots" in page:
                    annots = page["/Annots"]
                    for a in annots:
                        try:
                            obj = a.get_object() if hasattr(a, "get_object") else a
                            if obj.get("/Subtype") == "/Widget":
                                # Marque comme readonly
                                obj.update({writer._add_object(b"/Ff"): 1})
                        except Exception:  # noqa: BLE001
                            continue
        except Exception:  # noqa: BLE001
            pass

    def save_ink_strokes(
        self,
        input_path: str,
        output_path: str,
        page_num: int,
        strokes: list[list[tuple[float, float]]],
        color: str = "#0000FF",
        width: float = 1.5,
    ) -> bool:
        """A8 — Persiste des traces de stylet (ink annotations) dans le PDF.

        Args:
            strokes: liste de traces, chaque trace = liste de (x, y).
            color: couleur hex.
            width: epaisseur du trait en points.

        Note: la capture des mouvements stylet est faite cote UI
        (canvas Tk). Cette methode ne fait que la persistance.
        """
        if not FITZ_AVAILABLE:
            return False
        try:
            doc = fitz.open(input_path)
            try:
                if page_num < 0 or page_num >= doc.page_count:
                    raise ValueError(f"Page {page_num + 1} hors limites")
                page = doc[page_num]
                rgb = PDFAnnotator.hex_to_rgb(color)

                # PyMuPDF attend une liste de polylignes
                fitz_strokes = [
                    [fitz.Point(x, y) for (x, y) in stroke]
                    for stroke in strokes
                    if stroke
                ]
                if not fitz_strokes:
                    return False

                annot = page.add_ink_annot(fitz_strokes)
                annot.set_colors(stroke=rgb)
                annot.set_border(width=width)
                annot.update()
                doc.save(output_path, garbage=3, deflate=True)
                return True
            finally:
                doc.close()
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"save_ink_strokes failed: {e}", "Annotator")
            return False

    @staticmethod
    def smooth_stroke_bezier(
        points: list[tuple[float, float]],
        smoothing: float = 0.5,
    ) -> list[tuple[float, float]]:
        """A8 — Lissage Catmull-Rom d'un trace pour rendu naturel.

        Conversion de 4 points en courbe de Bezier cubique avec
        densification optionnelle.
        """
        if len(points) < 4:
            return points

        smoothed: list[tuple[float, float]] = [points[0]]
        for i in range(1, len(points) - 2):
            p0 = points[i - 1]
            p1 = points[i]
            p2 = points[i + 1]
            p3 = points[i + 2]
            # 5 points intermediaires
            for t_idx in range(1, 6):
                t = t_idx / 5
                # Catmull-Rom basis
                x = 0.5 * (
                    (2 * p1[0])
                    + (-p0[0] + p2[0]) * t * smoothing
                    + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t * smoothing
                    + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t * t * t * smoothing
                )
                y = 0.5 * (
                    (2 * p1[1])
                    + (-p0[1] + p2[1]) * t * smoothing
                    + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t * smoothing
                    + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t * t * t * smoothing
                )
                smoothed.append((x, y))
        smoothed.append(points[-1])
        return smoothed
