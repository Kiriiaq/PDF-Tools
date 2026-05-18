"""
PDF Extractor Module - Extract annotations from PDFs.
Consolidated from PDF Extract Comment functionality.
"""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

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
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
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
    25: "Redact",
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
    rect: tuple[float, float, float, float]
    color: str | None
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


# ============================================================
# Audit Lot — Phase 4 (E9) : URI handler & liens retour PDF
# ============================================================
from urllib.parse import quote


def build_pdftools_link(pdf_path: str, page: int, zoom: str = "fit") -> str:
    """E9 — Construit une URI ``pdftools://open?file=...&page=N``.

    Necessite que l'utilisateur ait enregistre le handler URI via
    :func:`register_uri_handler` (Windows uniquement).
    """
    abs_path = str(Path(pdf_path).resolve())
    return f"pdftools://open?file={quote(abs_path)}&page={page}&zoom={zoom}"


def build_file_link(pdf_path: str, page: int) -> str:
    """E9 — Lien ``file:///`` ouvrable dans Acrobat / Edge.

    Format universel (#page=N), pas besoin de handler enregistre.
    """
    abs_path = Path(pdf_path).resolve().as_posix()
    return f"file:///{abs_path}#page={page}"


def register_uri_handler(exe_path: str | None = None) -> bool:
    """E9 — Enregistre le handler ``pdftools://`` dans le registre Windows.

    Args:
        exe_path: chemin vers ``PDFToolsPro.exe``. Si None, utilise
            ``sys.executable`` (utile en dev).

    Returns:
        True si l'enregistrement a reussi.
    """
    import sys

    if sys.platform != "win32":
        return False
    try:
        import winreg

        exe = exe_path or sys.executable
        key_root = "Software\\Classes\\pdftools"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_root) as k:
            winreg.SetValue(k, "", winreg.REG_SZ, "URL:PDF Tools Pro")
            winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{key_root}\\shell\\open\\command") as k:
            winreg.SetValue(k, "", winreg.REG_SZ, f'"{exe}" --open-uri "%1"')
        return True
    except Exception:  # noqa: BLE001
        return False


# ============================================================
# Audit Lot — Phase 4 (E3) : Mapping couleur -> categorie
# ============================================================
#
# Mapping par defaut (academique francais). L'utilisateur peut
# surcharger via :meth:`PDFExtractor.set_color_labels`.
DEFAULT_COLOR_LABELS: dict[str, str] = {
    "#ffff00": "Important",
    "#90ee90": "Definition",
    "#ffa500": "Question",
    "#ff6b6b": "A verifier",
    "#add8e6": "Citation",
    "#dda0dd": "Methode",
    "#ffc0cb": "Exemple",
    "#fafad2": "Resume",
}


@dataclass
class AnnotationFilter:
    """E5 — Filtres combinables pour ``ExtractionResult.filter()``.

    Tous les champs sont optionnels (None = pas de filtrage).
    Logique : AND entre les criteres definis.
    """

    authors: set[str] | None = None
    types: set[str] | None = None
    pages: set[int] | None = None
    colors: set[str] | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    content_regex: str | None = None

    def __post_init__(self) -> None:
        self._compiled_regex = re.compile(self.content_regex) if self.content_regex else None

    def accepts(self, annot: "ExtractedAnnotation") -> bool:
        """Indique si une annotation passe les filtres."""
        if self.authors and annot.author not in self.authors:
            return False
        if self.types and annot.type not in self.types:
            return False
        if self.pages and annot.page not in self.pages:
            return False
        if self.colors:
            col = (annot.color or "").lower()
            if col not in {c.lower() for c in self.colors}:
                return False
        if self._compiled_regex and not self._compiled_regex.search(annot.content or ""):
            return False
        if self.date_from or self.date_to:
            dt = _try_parse_date(annot.modified or annot.created)
            if dt is None:
                return False
            if self.date_from and dt < self.date_from:
                return False
            if self.date_to and dt > self.date_to:
                return False
        return True


def _try_parse_date(s: str) -> datetime | None:
    """Tente de parser un format date PDF deja normalise."""
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


@dataclass
class ExtractionResult:
    """Result of annotation extraction."""

    success: bool
    input_path: str
    output_path: str = ""
    annotation_count: int = 0
    annotations: list[ExtractedAnnotation] = field(default_factory=list)
    screenshots: list[str] = field(default_factory=list)
    error: str = ""

    def filter(self, f: AnnotationFilter) -> "ExtractionResult":
        """E5 — Retourne un nouveau resultat filtre.

        Le resultat original n'est pas modifie. ``annotation_count``
        est recalcule, mais ``screenshots`` est conserve tel quel
        (les vignettes ne sont pas re-tirees).
        """
        kept = [a for a in self.annotations if f.accepts(a)]
        return ExtractionResult(
            success=self.success,
            input_path=self.input_path,
            output_path=self.output_path,
            annotation_count=len(kept),
            annotations=kept,
            screenshots=list(self.screenshots),
            error=self.error,
        )


class PDFExtractor:
    """PDF annotation extractor module."""

    def __init__(self) -> None:
        """Initialize extractor."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for extraction", "Extractor")

    @staticmethod
    def _color_to_hex(color: tuple[float, ...] | None) -> str | None:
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
            date_str = date_str.split("+")[0].split("-")[0].split("Z")[0]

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
    def extract_annotations(
        self,
        input_path: str,
        include_screenshots: bool = False,
        screenshot_dir: str | None = None,
        screenshot_context_px: int = 300,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> ExtractionResult:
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
                doc,
                result,
                capture_screenshots=capture_screenshots,
                screenshot_dir=screenshot_dir or "",
                screenshot_context_px=screenshot_context_px,
                progress_callback=progress_callback,
                is_cancelled=is_cancelled,
            )
            result.success = True
            self.logger.success(
                f"{result.annotation_count} annotation(s) extraite(s) de {Path(input_path).name}",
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

    def _collect_annotations(
        self,
        doc: Any,
        result: ExtractionResult,
        *,
        capture_screenshots: bool,
        screenshot_dir: str,
        screenshot_context_px: int,
        progress_callback: Callable[[float, str], None] | None,
        is_cancelled: Callable[[], bool] | None,
    ) -> None:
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
                    annot,
                    page,
                    page_num,
                    result,
                    capture_screenshots=capture_screenshots,
                    screenshot_dir=screenshot_dir,
                    screenshot_context_px=screenshot_context_px,
                )

    def _collect_one(
        self,
        annot: Any,
        page: Any,
        page_num: int,
        result: ExtractionResult,
        *,
        capture_screenshots: bool,
        screenshot_dir: str,
        screenshot_context_px: int,
    ) -> None:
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
                page,
                annot,
                page_num,
                len(result.annotations),
                screenshot_dir,
                screenshot_context_px,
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

    def _extract_annot_color(self, annot: Any) -> str | None:
        """Pick the most informative color (stroke first, then fill)."""
        colors = getattr(annot, "colors", None) or {}
        stroke = self._color_to_hex(colors.get("stroke"))
        fill = self._color_to_hex(colors.get("fill"))
        return stroke or fill

    def _capture_screenshot(
        self, page: Any, annot: Any, page_num: int, annot_index: int, output_dir: str, context_px: int = 300
    ) -> str | None:
        """Capture screenshot of annotation area."""
        try:
            # Get annotation rect
            rect = annot.rect

            # Expand rect for context
            clip = fitz.Rect(
                max(0, rect.x0 - context_px),
                max(0, rect.y0 - context_px),
                min(page.rect.width, rect.x1 + context_px),
                min(page.rect.height, rect.y1 + context_px),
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
    def export_to_excel(self, result: ExtractionResult, output_path: str, include_all_fields: bool = False) -> bool:
        """Export ``result.annotations`` to a styled .xlsx workbook."""
        if not EXCEL_AVAILABLE:
            self.logger.error("pandas et openpyxl requis pour l'export Excel", "Extractor")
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

    def _build_excel_rows(self, result: ExtractionResult, include_all: bool) -> list[dict[str, Any]]:
        """Project annotations to a flat list of dicts ready for Excel.

        The dict insertion order IS the column order; ``include_all`` adds
        the spatial + state metadata block after ``Color``.
        """
        if include_all:
            return [
                {
                    "Page": a.page,
                    "Type": a.type,
                    "Content": _sanitize_excel(a.content),
                    "Author": _sanitize_excel(a.author),
                    "Subject": _sanitize_excel(a.subject),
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
                    "Name": a.name,
                }
                for a in result.annotations
            ]
        return [
            {
                "Page": a.page,
                "Type": a.type,
                "Content": _sanitize_excel(a.content),
                "Author": _sanitize_excel(a.author),
                "Created": a.created,
                "Color": a.color,
            }
            for a in result.annotations
        ]

    @staticmethod
    def _write_excel_headers(ws: Any, data: list[dict[str, Any]]) -> None:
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
    def _write_excel_rows(ws: Any, data: list[dict[str, Any]]) -> None:
        """Write data rows; color column gets its hex value as background."""
        for row_idx, row_data in enumerate(data, 2):
            for col_idx, (key, value) in enumerate(row_data.items(), 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                if key == "Color" and value and isinstance(value, str):
                    hex_val = value.lstrip("#")
                    if len(hex_val) == 6:
                        cell.fill = PatternFill("solid", fgColor=hex_val.upper())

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
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
            for cell in row:
                cell.border = border

    def export_to_csv(self, result: ExtractionResult, output_path: str) -> bool:
        """Export extracted annotations to CSV."""
        try:
            import csv

            with open(output_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)

                # Headers
                writer.writerow(
                    ["Page", "Type", "Content", "Author", "Subject", "Created", "Modified", "Color", "Opacity"]
                )

                # Data
                for a in result.annotations:
                    writer.writerow(
                        [a.page, a.type, a.content, a.author, a.subject, a.created, a.modified, a.color, a.opacity]
                    )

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
                        "rect": list(a.rect),
                    }
                    for a in result.annotations
                ],
            }

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            self.logger.success(f"Exported annotations to {output_path}", "Extractor")
            return True

        except Exception as e:
            self.logger.error(f"Failed to export to JSON: {e}", "Extractor")
            return False

    # ============================================================
    # ===== Audit Lot — Phase 4 (E2/E3/E9) =======================
    # ============================================================

    @staticmethod
    def _normalize_color(hex_value: str | None) -> str:
        """Normalise une couleur en hex minuscule sans alpha."""
        if not hex_value:
            return ""
        h = hex_value.lower().lstrip("#")
        if len(h) == 8:  # alpha en suffix
            h = h[:6]
        return "#" + h if h else ""

    @staticmethod
    def group_by_color(
        annotations: list[ExtractedAnnotation],
        mapping: dict[str, str] | None = None,
    ) -> dict[str, list[ExtractedAnnotation]]:
        """E3 — Regroupe les annotations par categorie de couleur.

        Args:
            mapping: dict ``{hex_color: label}``. Si None, utilise
                :data:`DEFAULT_COLOR_LABELS`.

        Returns:
            ``{label: [annotation, ...]}`` ; categorie ``"Autre"``
            pour les couleurs non mappees.
        """
        mapping = {k.lower(): v for k, v in (mapping or DEFAULT_COLOR_LABELS).items()}
        out: dict[str, list[ExtractedAnnotation]] = {}
        for a in annotations:
            col = PDFExtractor._normalize_color(a.color)
            label = mapping.get(col, "Autre")
            out.setdefault(label, []).append(a)
        return out

    @staticmethod
    def _color_tag(color: str | None, mapping: dict[str, str] | None = None) -> str:
        """Convertit une couleur en tag Markdown sans espaces."""
        label = "color"
        if color:
            mapping = mapping or DEFAULT_COLOR_LABELS
            normalized = PDFExtractor._normalize_color(color)
            label = mapping.get(normalized, "color")
        # Markdown tag : pas d'espace, lowercase
        return "#" + re.sub(r"\s+", "-", label).lower()

    def export_to_markdown(
        self,
        result: ExtractionResult,
        output_path: str,
        flavor: str = "obsidian",
        color_labels: dict[str, str] | None = None,
        use_pdftools_links: bool = False,
    ) -> bool:
        """E2 — Exporte les annotations vers Markdown / Obsidian / Notion.

        Args:
            flavor: ``"obsidian"`` | ``"notion"`` | ``"standard"``.
            color_labels: surcharge le mapping couleur->categorie.
            use_pdftools_links: utilise les URI ``pdftools://`` (E9)
                pour les liens vers les pages. Sinon ``file:///...``.
        """
        try:
            lines: list[str] = []
            base = Path(result.input_path).name
            # YAML frontmatter
            lines.extend(
                [
                    "---",
                    f'source: "{base}"',
                    f"extracted: {datetime.now():%Y-%m-%d}",
                    f"annotations: {result.annotation_count}",
                    f"flavor: {flavor}",
                    "---",
                    "",
                    f"# Annotations — {Path(result.input_path).stem}",
                    "",
                ]
            )

            mapping = color_labels or DEFAULT_COLOR_LABELS

            # Groupage par page
            by_page: dict[int, list[ExtractedAnnotation]] = {}
            for a in result.annotations:
                by_page.setdefault(a.page, []).append(a)

            for page in sorted(by_page.keys()):
                if use_pdftools_links:
                    link = build_pdftools_link(result.input_path, page)
                    lines.append(f"## [Page {page}]({link})")
                else:
                    link = build_file_link(result.input_path, page)
                    lines.append(f"## [Page {page}]({link})")
                lines.append("")

                for a in by_page[page]:
                    tag = self._color_tag(a.color, mapping)
                    label = mapping.get(self._normalize_color(a.color), "")
                    header = f"{a.author or 'anonyme'}"
                    if label:
                        header += f" · {label}"
                    if flavor == "obsidian":
                        lines.append(f"> [!quote] {header}")
                        for content_line in (a.content or "").splitlines() or [""]:
                            lines.append(f"> {content_line}")
                        lines.append("")
                        lines.append(f"Tags: {tag} #{a.type.lower()}")
                    elif flavor == "notion":
                        lines.append(f"**{header}**")
                        lines.append(f"> {a.content or ''}")
                        lines.append(f"_Tags: {tag} #{a.type.lower()}_")
                    else:  # standard
                        lines.append(f"**{header}**")
                        lines.append(f"> {a.content or ''}")
                        lines.append(f"`{tag}` `#{a.type.lower()}`")
                    lines.append("")

            Path(output_path).write_text("\n".join(lines), encoding="utf-8")
            self.logger.success(f"Markdown exporte vers {output_path}", "Extractor")
            return True
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"Export Markdown echoue: {e}", "Extractor")
            return False

    def create_review_template(
        self, result: ExtractionResult, output_path: str, columns: list[str] | None = None
    ) -> bool:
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

    def extract_batch(
        self,
        input_files: list[str],
        output_dir: str,
        export_format: str = "xlsx",
        include_screenshots: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[ExtractionResult]:
        """Extract annotations from multiple PDFs."""
        results = []
        total = len(input_files)

        for i, input_path in enumerate(input_files):
            if is_cancelled and is_cancelled():
                break

            if progress_callback:
                progress_callback(i / total * 100, f"Processing {Path(input_path).name}")

            # Create output paths
            base_name = Path(input_path).stem
            screenshot_dir = None

            if include_screenshots:
                screenshot_dir = os.path.join(output_dir, f"{base_name}_screenshots")
                os.makedirs(screenshot_dir, exist_ok=True)

            # Extract annotations
            result = self.extract_annotations(
                input_path, include_screenshots=include_screenshots, screenshot_dir=screenshot_dir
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
