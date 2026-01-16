"""
PDF Extractor Module - Extract annotations from PDFs.
Consolidated from PDF Extract Comment functionality.
"""

import os
from typing import Optional, List, Dict, Any, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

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

    def __init__(self):
        """Initialize extractor."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for extraction", "Extractor")

    @staticmethod
    def _color_to_hex(color: tuple) -> Optional[str]:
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

    def extract_annotations(self, input_path: str,
                             include_screenshots: bool = False,
                             screenshot_dir: Optional[str] = None,
                             screenshot_context_px: int = 300,
                             progress_callback: Optional[Callable[[float, str], None]] = None,
                             is_cancelled: Optional[Callable[[], bool]] = None) -> ExtractionResult:
        """Extract all annotations from PDF."""
        result = ExtractionResult(
            success=False,
            input_path=input_path
        )

        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF required"
            return result

        try:
            doc = fitz.open(input_path)
            total_pages = doc.page_count
            annotations = []
            screenshots = []

            for page_num in range(total_pages):
                if is_cancelled and is_cancelled():
                    break

                if progress_callback:
                    progress_callback(
                        (page_num + 1) / total_pages * 100,
                        f"Extracting page {page_num + 1}/{total_pages}"
                    )

                page = doc[page_num]

                for annot in page.annots():
                    try:
                        info = annot.info

                        # Get colors
                        colors = annot.colors
                        stroke_color = self._color_to_hex(colors.get("stroke")) if colors else None
                        fill_color = self._color_to_hex(colors.get("fill")) if colors else None
                        color = stroke_color or fill_color

                        # Get annotation type
                        annot_type_code = annot.type[0]
                        annot_type = ANNOTATION_TYPES.get(annot_type_code, f"Unknown ({annot_type_code})")

                        # Build annotation data
                        extracted = ExtractedAnnotation(
                            page=page_num + 1,
                            type=annot_type,
                            type_code=annot_type_code,
                            content=info.get("content", "") or "",
                            author=info.get("title", "") or "",
                            subject=info.get("subject", "") or "",
                            created=self._parse_date(info.get("creationDate", "")),
                            modified=self._parse_date(info.get("modDate", "")),
                            rect=tuple(annot.rect),
                            color=color,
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
                            rich_text=info.get("RC", "") or ""
                        )

                        annotations.append(extracted)

                        # Capture screenshot if requested
                        if include_screenshots and screenshot_dir:
                            screenshot_path = self._capture_screenshot(
                                page, annot, page_num,
                                len(annotations),
                                screenshot_dir,
                                screenshot_context_px
                            )
                            if screenshot_path:
                                screenshots.append(screenshot_path)

                    except Exception as e:
                        self.logger.warning(f"Error extracting annotation: {e}", "Extractor")

            doc.close()

            result.success = True
            result.annotation_count = len(annotations)
            result.annotations = annotations
            result.screenshots = screenshots

            self.logger.success(
                f"Extracted {len(annotations)} annotations from {input_path}",
                "Extractor"
            )

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Failed to extract annotations: {e}", "Extractor")

        return result

    def _capture_screenshot(self, page, annot, page_num: int,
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

    def export_to_excel(self, result: ExtractionResult,
                         output_path: str,
                         include_all_fields: bool = False) -> bool:
        """Export extracted annotations to Excel."""
        if not EXCEL_AVAILABLE:
            self.logger.error("pandas and openpyxl required for Excel export", "Extractor")
            return False

        try:
            # Prepare data
            if include_all_fields:
                data = [
                    {
                        "Page": a.page,
                        "Type": a.type,
                        "Content": a.content,
                        "Author": a.author,
                        "Subject": a.subject,
                        "Created": a.created,
                        "Modified": a.modified,
                        "Color": a.color,
                        "Opacity": a.opacity,
                        "Rect X0": a.rect[0],
                        "Rect Y0": a.rect[1],
                        "Rect X1": a.rect[2],
                        "Rect Y1": a.rect[3],
                        "Icon": a.icon,
                        "State": a.state,
                        "Name": a.name
                    }
                    for a in result.annotations
                ]
            else:
                data = [
                    {
                        "Page": a.page,
                        "Type": a.type,
                        "Content": a.content,
                        "Author": a.author,
                        "Created": a.created,
                        "Color": a.color
                    }
                    for a in result.annotations
                ]

            df = pd.DataFrame(data)

            # Create Excel workbook with formatting
            wb = Workbook()
            ws = wb.active
            ws.title = "Annotations"

            # Write headers
            headers = list(data[0].keys()) if data else []
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center")

            # Write data
            for row_idx, row_data in enumerate(data, 2):
                for col_idx, (key, value) in enumerate(row_data.items(), 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)

                    # Color the color column
                    if key == "Color" and value:
                        try:
                            cell.fill = PatternFill(
                                start_color=value.lstrip('#'),
                                end_color=value.lstrip('#'),
                                fill_type="solid"
                            )
                        except Exception:
                            pass

            # Adjust column widths
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except Exception:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column].width = adjusted_width

            # Add borders
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
                for cell in row:
                    cell.border = thin_border

            wb.save(output_path)

            self.logger.success(f"Exported annotations to {output_path}", "Extractor")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export to Excel: {e}", "Extractor")
            return False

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
