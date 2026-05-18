"""Table extraction module (T2) — Audit Lot Phase 1.

Detecte les tableaux dans un PDF et les exporte vers un classeur
Excel multi-feuilles. Utilise pdfplumber (pur Python, pas de
dependance Java/Ghostscript).

Strategies de detection :
    - ``lattice`` : detection par lignes (bordures explicites)
    - ``stream``  : detection par alignement spatial (sans bordures)
    - ``auto``    : tente lattice puis fallback stream

Dependance externe : ``pdfplumber>=0.10`` (optionnelle).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import pdfplumber

    _PDFPLUMBER_AVAILABLE = True
except ImportError:
    _PDFPLUMBER_AVAILABLE = False

try:
    from openpyxl import Workbook

    _OPENPYXL_AVAILABLE = True
except ImportError:
    _OPENPYXL_AVAILABLE = False


class TableExtractorUnavailableError(RuntimeError):
    """Raised when pdfplumber is missing."""


@dataclass
class TableExtractionResult:
    """Resultat d'une extraction de tables."""

    success: bool
    input_path: str = ""
    output_path: str = ""
    tables_found: int = 0
    pages_with_tables: int = 0
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def is_available() -> tuple[bool, list[str]]:
    """Indique si l'extraction de tables est disponible."""
    missing: list[str] = []
    if not _PDFPLUMBER_AVAILABLE:
        missing.append("pdfplumber (pip install pdfplumber)")
    if not _OPENPYXL_AVAILABLE:
        missing.append("openpyxl (deja dans requirements)")
    return (len(missing) == 0, missing)


def _coerce_numeric(value: Any) -> Any:
    """Tente de convertir une cellule string vers nombre.

    Gere les formats FR (``1 234,56``) et US (``1,234.56``).
    """
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None

    # Tentative directe
    try:
        return int(s)
    except ValueError:
        pass

    # Normalisation FR/US
    cleaned = s.replace(" ", "").replace("\xa0", "")
    # Si le dernier separateur est ',' on suppose decimal FR
    if "," in cleaned and "." in cleaned:
        # Format US : 1,234.56
        if cleaned.rfind(".") > cleaned.rfind(","):
            cleaned = cleaned.replace(",", "")
        else:  # Format FR : 1.234,56
            cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        # Decimal FR pur
        cleaned = cleaned.replace(",", ".")

    try:
        return float(cleaned)
    except ValueError:
        return s


def extract_tables_to_excel(
    input_path: str,
    output_path: str,
    strategy: str = "auto",
    coerce_numeric: bool = True,
    progress_callback: Callable[[float, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> TableExtractionResult:
    """Extrait toutes les tables d'un PDF vers un classeur Excel.

    Args:
        input_path: PDF source.
        output_path: chemin de sortie ``.xlsx``.
        strategy: ``"lattice"`` | ``"stream"`` | ``"auto"``.
        coerce_numeric: convertir les cellules numeriques.
        progress_callback: ``(pct, msg)``.
        is_cancelled: callback annulation.
    """
    result = TableExtractionResult(input_path=input_path, output_path=output_path, success=False)

    available, missing = is_available()
    if not available:
        result.error = "Extraction de tables indisponible: " + ", ".join(missing)
        raise TableExtractorUnavailableError(result.error)

    settings_map = {
        "lattice": {"vertical_strategy": "lines", "horizontal_strategy": "lines"},
        "stream": {"vertical_strategy": "text", "horizontal_strategy": "text"},
        "auto": {"vertical_strategy": "lines", "horizontal_strategy": "lines"},
    }
    primary = settings_map.get(strategy, settings_map["auto"])
    fallback = settings_map["stream"] if strategy == "auto" else None

    wb = Workbook()
    # Retirer la feuille par defaut, on les cree au fur et a mesure
    wb.remove(wb.active)

    table_idx = 1
    pages_with_tables = 0

    with pdfplumber.open(input_path) as pdf:
        total = len(pdf.pages)
        for page_num, page in enumerate(pdf.pages, start=1):
            if is_cancelled and is_cancelled():
                result.error = "cancelled"
                break

            if progress_callback:
                progress_callback((page_num - 1) / max(total, 1) * 100, f"Page {page_num}/{total}")

            tables = page.extract_tables(table_settings=primary)
            if not tables and fallback:
                tables = page.extract_tables(table_settings=fallback)

            if tables:
                pages_with_tables += 1

            for tbl in tables:
                if not tbl:
                    continue
                sheet_name = f"P{page_num}_T{table_idx}"[:31]  # Excel limit
                ws = wb.create_sheet(sheet_name)
                for row in tbl:
                    if coerce_numeric:
                        ws.append([_coerce_numeric(c) for c in row])
                    else:
                        ws.append([str(c) if c is not None else "" for c in row])
                table_idx += 1

    # Si aucune table trouvee, on cree quand meme un classeur informatif
    if table_idx == 1:
        ws = wb.create_sheet("Aucune_table")
        ws.append(["Aucune table detectee dans ce PDF."])
        ws.append([f"Strategie utilisee: {strategy}"])

    wb.save(output_path)
    result.tables_found = table_idx - 1
    result.pages_with_tables = pages_with_tables
    result.success = not (is_cancelled and is_cancelled())

    if progress_callback:
        progress_callback(100, f"{result.tables_found} table(s) extraite(s)")

    return result
