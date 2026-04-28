"""
PDF Extractor Module - Extract annotations from PDFs.
Consolidated from PDF Extract Comment functionality.
"""

import os
import re
from typing import Optional, List, Dict, Any, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


# Control characters openpyxl rejects (NULL ... US, except TAB/LF/CR).
# See D2-007 in audit/DIAGNOSTIC.md.
_EXCEL_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _sanitize_excel(value: Any) -> Any:
    """Strip control chars from string values; pass-through other types.

    openpyxl raises ``IllegalCharacterError`` if a string cell contains
    NULL or other ASCII control bytes. PDFs that came through OCR or
    legacy tooling sometimes embed these in annotation text.
    """
    if isinstance(value, str):
        return _EXCEL_ILLEGAL.sub("", value)
    return value

try:
    import fitz
    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

try:
    import pandas as pd
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils.dataframe import dataframe_to_rows
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from ..core.logger import get_logger
from ..utils.file_utils import FileUtils


# Annotation type mapping
ANNOTATION_TYPES = {
    0: "Text",
    1: "Link",
    2: "FreeText",
    3: "Line",
    4: "Square",
    5: "Circle",
    6: "Polygon",
    7: "PolyLine",
    8: "Highlight",
    9: "Underline",
    10: "Squiggly",
    11: "StrikeOut",
    12: "Stamp",
    13: "Caret",
    14: "Ink",
    15: "Popup",
    16: "FileAttachment",
    17: "Sound",
    18: "Movie",
    19: "Widget",
    20: "Screen",
    21: "PrinterMark",
    22: "TrapNet",
    23: "Watermark",
    24: "3D",
    25: "Redact"
}


@dataclass
class ExtractedAnnotation:
    """Extracted annotation data."""
    page: int
    type: str
    type_code: int
    content: str
    author: str
    subject: str
    created: str
    modified: str
    rect: Tuple[float, float, float, float]
    color: Optional[str]
    opacity: float
    flags: int
    name: str
    popup_text: str
    reply_to: str
    irt_name: str
    border_width: float
    border_style: str
    icon: str
    state: str
    state_model: str
    vertices: str
    line_ends: str
    quadpoints: str
    rich_text: str


@dataclass
class ExtractionResult:
    """Result of annotation extraction."""
    success: bool
    input_path: str
    output_path: str = ""
    annotation_count: int = 0
    annotations: List[ExtractedAnnotation] = field(default_factory=list)
    screenshots: List[str] = field(default_factory=list)
    error: str = ""


class PDFExtractor:
    """PDF annotation extractor module."""

    def __init__(self) -> None:
        """Initialize extractor."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for extraction", "Extractor")

    @staticmethod
    def _color_to_hex(color: Optional[Tuple[float, ...]]) -> Optional[str]:
        """Convert color tuple to hex string."""
        if not color:
            return None
        try:
            r, g, b = [int(c * 255) for c in color[:3]]
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return None

    @staticmethod
    def _parse_date(date_str: str) -> str:
        """Parse PDF date string to readable format."""
        if not date_str:
            return ""

        try:
            # PDF date format: D:YYYYMMDDHHmmSS
            if date_str.startswith("D:"):
                date_str = date_str[2:]

            # Remove timezone info
            date_str = date_str.split('+')[0].split('-')[0].split('Z')[0]

            if len(date_str) >= 14:
                dt = datetime.strptime(date_str[:14], "%Y%m%d%H%M%S")
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            elif len(date_str) >= 8:
                dt = datetime.strptime(date_str[:8], "%Y%m%d")
                return dt.strftime("%Y-%m-%d")
        except Exception:
            pass

        return date_str

    # ------------------------------------------------------------------
    # Public entry: extract_annotations (orchestrator only - cc=5)
    # ------------------------------------------------------------------
    def extract_annotations(self, input_path: str,
                             include_screenshots: bool = False,
                             screenshot_dir: Optional[str] = None,
                             screenshot_context_px: int = 300,
                             progress_callback: Optional[Callable[[float, str], None]] = None,
                             is_cancelled: Optional[Callable[[], bool]] = None) -> ExtractionResult:
        """Extract every annotation from ``input_path``.

        Args:
            input_path: PDF source path.
            include_screenshots: when True, render a thumbnail of each
                annotation's surroundings into ``screenshot_dir``.
            screenshot_dir: target folder for thumbnails.  If creation
                fails, the option is silently disabled and a warning is
                logged (D2-003).
            screenshot_context_px: padding (in PDF points) around the
                annotation rectangle when capturing the thumbnail.
            progress_callback: receives ``(percent, message)``.
            is_cancelled: returns True to stop iteration.

        Returns:
            :class:`ExtractionResult` with ``success`` set, plus the
            extracted annotations and screenshot paths.
        """
        result = ExtractionResult(success=False, input_path=input_path)
        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF requis pour l'extraction"
            return result

        # Resolve screenshot opt-in -- if dir creation fails, fall back gracefully
        capture_screenshots = bool(include_screenshots and screenshot_dir)
        if capture_screenshots and not self._ensure_screenshot_dir(screenshot_dir or ""):
            capture_screenshots = False

        try:
            doc = fitz.open(input_path)
        except Exception as exc:
            result.error = f"Impossible d'ouvrir le PDF : {exc}"
            self.logger.error(f"Open failed: {exc}", "Extractor")
            return result

        try:
            self._collect_annotations(
                doc, result,
                capture_screenshots=capture_screenshots,
                screenshot_dir=screenshot_dir or "",
                screenshot_context_px=screenshot_context_px,
                progress_callback=progress_callback,
                is_cancelled=is_cancelled,
            )
            result.success = True
            self.logger.success(
                f"{result.annotation_count} annotation(s) extraite(s) de "
                f"{Path(input_path).name}",
                "Extractor",
            )
        except Exception as exc:
            result.error = f"Erreur d'extraction : {exc}"
            self.logger.error(f"Extraction failed: {exc}", "Extractor")
        finally:
            doc.close()

        return result

    # ------------------------------------------------------------------
    # Helpers (private)
    # ------------------------------------------------------------------
    def _ensure_screenshot_dir(self, path: str) -> bool:
        """Create ``path`` if missing, log a warning + return False on failure."""
        try:
            os.makedirs(path, exist_ok=True)
            return True
        except OSError as exc:
            self.logger.warning(
                f"Captures d'écran désactivées : {path} non créable ({exc})",
                "Extractor",
            )
            return False

    def _collect_annotations(self, doc: Any, result: ExtractionResult, *,
                              capture_screenshots: bool,
                              screenshot_dir: str,
                              screenshot_context_px: int,
                              progress_callback: Optional[Callable[[float, str], None]],
                              is_cancelled: Optional[Callable[[], bool]]) -> None:
        """Iterate ``doc`` pages and fill ``result`` in-place. cc<=4."""
        total_pages = doc.page_count
        for page_num in range(total_pages):
            if is_cancelled and is_cancelled():
                break
            if progress_callback:
                progress_callback(
                    (page_num + 1) / total_pages * 100,
                    f"Page {page_num + 1}/{total_pages}",
                )
            page = doc[page_num]
            for annot in page.annots():
                self._collect_one(
                    annot, page, page_num, result,
                    capture_screenshots=capture_screenshots,
                    screenshot_dir=screenshot_dir,
                    screenshot_context_px=screenshot_context_px,
                )

    def _collect_one(self, annot: Any, page: Any, page_num: int,
                      result: ExtractionResult, *,
                      capture_screenshots: bool,
                      screenshot_dir: str,
                      screenshot_context_px: int) -> None:
        """Build one record + optional screenshot. Errors are logged + skipped."""
        try:
            record = self._build_annotation_record(annot, page_num)
        except Exception as exc:
            self.logger.warning(f"Annotation ignorée : {exc}", "Extractor")
            return

        result.annotations.append(record)
        result.annotation_count = len(result.annotations)

        if capture_screenshots:
            path = self._capture_screenshot(
                page, annot, page_num,
                len(result.annotations),
                screenshot_dir, screenshot_context_px,
            )
            if path:
                result.screenshots.append(path)

    def _build_annotation_record(self, annot: Any, page_num: int) -> ExtractedAnnotation:
        """Build a fully populated :class:`ExtractedAnnotation`. cc<=3."""
        info = annot.info
        annot_type_code = annot.type[0]
        annot_type = ANNOTATION_TYPES.get(annot_type_code, f"Unknown ({annot_type_code})")

        return ExtractedAnnotation(
            page=page_num + 1,
            type=annot_type,
            type_code=annot_type_code,
            content=info.get("content", "") or "",
            author=info.get("title", "") or "",
            subject=info.get("subject", "") or "",
            created=self._parse_date(info.get("creationDate", "")),
            modified=self._parse_date(info.get("modDate", "")),
            rect=tuple(annot.rect),
            color=self._extract_annot_color(annot),
            opacity=annot.opacity,
            flags=annot.flags,
            name=info.get("name", "") or "",
            popup_text=info.get("popupText", "") or "",
            reply_to=info.get("IRT", "") or "",
            irt_name=info.get("irtXref", "") or "",
            border_width=annot.border.get("width", 0) if annot.border else 0,
            border_style=annot.border.get("style", "") if annot.border else "",
            icon=info.get("icon", "") or "",
            state=info.get("state", "") or "",
            state_model=info.get("stateModel", "") or "",
            vertices=str(annot.vertices) if annot.vertices else "",
            line_ends=str(annot.line_ends) if annot.line_ends else "",
            quadpoints=str(info.get("QuadPoints", "")) if "QuadPoints" in info else "",
            rich_text=info.get("RC", "") or "",
        )

    def _extract_annot_color(self, annot: Any) -> Optional[str]:
        """Pick the most informative color (stroke first, then fill)."""
        colors = getattr(annot, "colors", None) or {}
        stroke = self._color_to_hex(colors.get("stroke"))
        fill = self._color_to_hex(colors.get("fill"))
        return stroke or fill

    def _capture_screenshot(self, page: Any, annot: Any, page_num: int,
                             annot_index: int, output_dir: str,
                             context_px: int = 300) -> Optional[str]:
        """Capture screenshot of annotation area."""
        try:
            # Get annotation rect
            rect = annot.rect

            # Expand rect for context
            clip = fitz.Rect(
                max(0, rect.x0 - context_px),
                max(0, rect.y0 - context_px),
                min(page.rect.width, rect.x1 + context_px),
                min(page.rect.height, rect.y1 + context_px)
            )

            # Render to pixmap
            mat = fitz.Matrix(2, 2)  # 2x zoom for better quality
            pix = page.get_pixmap(matrix=mat, clip=clip)

            # Save screenshot
            filename = f"page{page_num + 1}_annot{annot_index}.png"
            output_path = os.path.join(output_dir, filename)
            pix.save(output_path)

            return output_path

        except Exception as e:
            self.logger.warning(f"Failed to capture screenshot: {e}", "Extractor")
            return None

    # ------------------------------------------------------------------
    # Excel export (orchestrator + 4 helpers, cc <= 6 each)
    # ------------------------------------------------------------------
    def export_to_excel(self, result: ExtractionResult,
                         output_path: str,
                         include_all_fields: bool = False) -> bool:
        """Export ``result.annotations`` to a styled .xlsx workbook."""
        if not EXCEL_AVAILABLE:
            self.logger.error(
                "pandas et openpyxl requis pour l'export Excel", "Extractor")
            return False

        try:
            data = self._build_excel_rows(result, include_all_fields)
            wb = Workbook()
            ws = wb.active
            ws.title = "Annotations"

            self._write_excel_headers(ws, data)
            self._write_excel_rows(ws, data)
            self._autosize_columns(ws)
            self._apply_excel_borders(ws)

            wb.save(output_path)
            self.logger.success(
                f"Annotations exportées vers {Path(output_path).name}",
                "Extractor",
            )
            return True
        except Exception as exc:
            self.logger.error(f"Export Excel échoué : {exc}", "Extractor")
            return False

    def _build_excel_rows(self, result: ExtractionResult,
                           include_all: bool) -> List[Dict[str, Any]]:
        """Project annotations to a flat list of dicts ready for Excel."""
        if include_all:
            keys = ("Page", "Type", "Content", "Author", "Subject", "Created",
                    "Modified", "Color", "Opacity",
                    "Rect X0", "Rect Y0", "Rect X1", "Rect Y1",
                    "Icon", "State", "Name")
            return [
                {
                    "Page": a.page, "Type": a.type,
                    "Content": _sanitize_excel(a.content),
                    "Author": _sanitize_excel(a.author),
                    "Subject": _sanitize_excel(a.subject),
                    "Created": a.created, "Modified": a.modified,
                    "Color": a.color, "Opacity": a.opacity,
                    "Rect X0": a.rect[0], "Rect Y0": a.rect[1],
                    "Rect X1": a.rect[2], "Rect Y1": a.rect[3],
                    "Icon": a.icon, "State": a.state, "Name": a.name,
                }
                for a in result.annotations
            ]
        return [
            {
                "Page": a.page, "Type": a.type,
                "Content": _sanitize_excel(a.content),
                "Author": _sanitize_excel(a.author),
                "Created": a.created, "Color": a.color,
            }
            for a in result.annotations
        ]

    @staticmethod
    def _write_excel_headers(ws: Any, data: List[Dict[str, Any]]) -> None:
        """Write the first row with bold/white-on-blue formatting."""
        if not data:
            return
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="4472C4")
        for col, header in enumerate(data[0].keys(), 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

    @staticmethod
    def _write_excel_rows(ws: Any, data: List[Dict[str, Any]]) -> None:
        """Write data rows; color column gets its hex value as background."""
        for row_idx, row_data in enumerate(data, 2):
            for col_idx, (key, value) in enumerate(row_data.items(), 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                if key == "Color" and value and isinstance(value, str):
                    hex_val = value.lstrip("#")
                    if len(hex_val) == 6:
                        cell.fill = PatternFill(
                            "solid", fgColor=hex_val.upper())

    @staticmethod
    def _autosize_columns(ws: Any) -> None:
        """Adjust column widths to the longest value (capped at 50)."""
        for col in ws.columns:
            letter = col[0].column_letter
            max_length = max(
                (len(str(c.value)) for c in col if c.value is not None),
                default=8,
            )
            ws.column_dimensions[letter].width = min(max_length + 2, 50)

    @staticmethod
    def _apply_excel_borders(ws: Any) -> None:
        """Apply a thin border to every populated cell."""
        thin = Side(style="thin")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row,
                                  max_col=ws.max_column):
            for cell in row:
                cell.border = border

    def export_to_csv(self, result: ExtractionResult, output_path: str) -> bool:
        """Export extracted annotations to CSV."""
        try:
            import csv

            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                # Headers
                writer.writerow([
                    "Page", "Type", "Content", "Author", "Subject",
                    "Created", "Modified", "Color", "Opacity"
                ])

                # Data
                for a in result.annotations:
                    writer.writerow([
                        a.page, a.type, a.content, a.author, a.subject,
                        a.created, a.modified, a.color, a.opacity
                    ])

            self.logger.success(f"Exported annotations to {output_path}", "Extractor")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export to CSV: {e}", "Extractor")
            return False

    def export_to_json(self, result: ExtractionResult, output_path: str) -> bool:
        """Export extracted annotations to JSON."""
        import json

        try:
            data = {
                "source_file": result.input_path,
                "annotation_count": result.annotation_count,
                "annotations": [
                    {
                        "page": a.page,
                        "type": a.type,
                        "content": a.content,
                        "author": a.author,
                        "subject": a.subject,
                        "created": a.created,
                        "modified": a.modified,
                        "color": a.color,
                        "opacity": a.opacity,
                        "rect": list(a.rect)
                    }
                    for a in result.annotations
                ]
            }

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            self.logger.success(f"Exported annotations to {output_path}", "Extractor")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export to JSON: {e}", "Extractor")
            return False

    def create_review_template(self, result: ExtractionResult,
                                output_path: str,
                                columns: Optional[List[str]] = None) -> bool:
        """Create a review template from annotations."""
        if not EXCEL_AVAILABLE:
            self.logger.error("openpyxl required for review template", "Extractor")
            return False

        default_columns = ["Page", "Original Text", "Comment", "Status", "Response", "Notes"]
        columns = columns or default_columns

        try:
            wb = Workbook()
            ws = wb.active
            ws.title = "Review Template"

            # Header styling
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")

            # Write headers
            for col, header in enumerate(columns, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", wrap_text=True)

            # Write annotation data
            for row_idx, annot in enumerate(result.annotations, 2):
                ws.cell(row=row_idx, column=1, value=annot.page)
                ws.cell(row=row_idx, column=2, value=annot.content)
                ws.cell(row=row_idx, column=3, value="")  # Comment
                ws.cell(row=row_idx, column=4, value="Pending")  # Status
                ws.cell(row=row_idx, column=5, value="")  # Response
                ws.cell(row=row_idx, column=6, value="")  # Notes

            # Set column widths
            widths = [8, 50, 30, 15, 30, 30]
            for col, width in enumerate(widths, 1):
                ws.column_dimensions[chr(64 + col)].width = width

            # Freeze header row
            ws.freeze_panes = "A2"

            wb.save(output_path)

            self.logger.success(f"Created review template: {output_path}", "Extractor")
            return True

        except Exception as e:
            self.logger.error(f"Failed to create review template: {e}", "Extractor")
            return False

    def extract_batch(self, input_files: List[str],
                       output_dir: str,
                       export_format: str = "xlsx",
                       include_screenshots: bool = False,
                       progress_callback: Optional[Callable[[float, str], None]] = None,
                       is_cancelled: Optional[Callable[[], bool]] = None) -> List[ExtractionResult]:
        """Extract annotations from multiple PDFs."""
        results = []
        total = len(input_files)

        for i, input_path in enumerate(input_files):
            if is_cancelled and is_cancelled():
                break

            if progress_callback:
                progress_callback(
                    i / total * 100,
                    f"Processing {Path(input_path).name}"
                )

            # Create output paths
            base_name = Path(input_path).stem
            screenshot_dir = None

            if include_screenshots:
                screenshot_dir = os.path.join(output_dir, f"{base_name}_screenshots")
                os.makedirs(screenshot_dir, exist_ok=True)

            # Extract annotations
            result = self.extract_annotations(
                input_path,
                include_screenshots=include_screenshots,
                screenshot_dir=screenshot_dir
            )

            if result.success and result.annotations:
                # Export based on format
                if export_format == "xlsx":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.xlsx")
                    self.export_to_excel(result, export_path)
                    result.output_path = export_path
                elif export_format == "csv":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.csv")
                    self.export_to_csv(result, export_path)
                    result.output_path = export_path
                elif export_format == "json":
                    export_path = os.path.join(output_dir, f"{base_name}_annotations.json")
                    self.export_to_json(result, export_path)
                    result.output_path = export_path

            results.append(result)

        return results
