"""Page organization module (T8-T11) — Audit Lot Phase 2.

Operations avancees sur les pages d'un PDF :
    - T8  split_by_bookmarks : decoupe selon le TOC
    - T9  split_by_size      : decoupe selon une taille max (Mo)
    - T10 split_by_pattern   : decoupe selon un regex texte
    - T11 make_nup           : imposition N-up (2/4/6/8/9/16)
    - T11 make_booklet       : reimposition livret pour reliure
"""

from __future__ import annotations

import io
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import fitz  # PyMuPDF

    _FITZ_AVAILABLE = True
except ImportError:
    _FITZ_AVAILABLE = False


# Caracteres interdits sous Windows pour un nom de fichier
_FORBIDDEN_FS_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def _sanitize_filename(name: str, max_length: int = 100) -> str:
    """Rend une chaine utilisable comme nom de fichier Windows."""
    # Normaliser puis retirer les caracteres interdits
    name = unicodedata.normalize("NFKD", name)
    name = _FORBIDDEN_FS_CHARS.sub("_", name)
    name = name.strip(" .")
    if len(name) > max_length:
        name = name[:max_length].rstrip()
    return name or "untitled"


@dataclass
class SplitResult:
    """Resultat d'une operation de split."""

    success: bool
    input_path: str = ""
    output_files: list[str] = field(default_factory=list)
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


# ============================================================
# T8 — Split par signets / bookmarks
# ============================================================


def split_by_bookmarks(
    input_path: str,
    output_dir: str,
    level: int = 1,
    name_prefix: str = "",
    progress_callback: Callable[[float, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> SplitResult:
    """Decoupe un PDF selon les signets d'un niveau donne.

    Args:
        level: profondeur de signets a considerer (1 = top-level).
    """
    result = SplitResult(input_path=input_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(input_path)
    try:
        toc = doc.get_toc()  # [[lvl, title, page], …]
        sections = [t for t in toc if t[0] == level]

        if not sections:
            result.error = "Aucun signet au niveau demandé"
            result.details["toc_size"] = len(toc)
            return result

        pages_total = doc.page_count
        prefix = (name_prefix + "_") if name_prefix else ""

        for i, (_, title, start) in enumerate(sections):
            if is_cancelled and is_cancelled():
                result.error = "Opération annulée"
                return result

            if progress_callback:
                progress_callback(i / len(sections) * 100, f"{title[:40]}")

            end = (sections[i + 1][2] - 1) if i + 1 < len(sections) else pages_total
            if end < start:
                continue

            sub = fitz.open()
            try:
                sub.insert_pdf(doc, from_page=start - 1, to_page=end - 1)
                safe = _sanitize_filename(title)
                out = out_dir / f"{prefix}{i + 1:02d}_{safe}.pdf"
                sub.save(str(out))
                result.output_files.append(str(out))
            finally:
                sub.close()

        result.success = True
        result.details["sections"] = len(sections)
    finally:
        doc.close()
    return result


# ============================================================
# T9 — Split par taille maximale
# ============================================================


def _estimate_size_bytes(doc: fitz.Document) -> int:
    """Estime la taille en bytes d'un document via sauvegarde memoire."""
    buf = io.BytesIO()
    doc.save(buf, garbage=3, deflate=True)
    return buf.tell()


def split_by_size(
    input_path: str,
    output_dir: str,
    max_mb: float = 25,
    progress_callback: Callable[[float, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> SplitResult:
    """Decoupe un PDF en parts dont chacune <= max_mb megaoctets.

    Algorithme greedy : ajoute les pages une a une jusqu'a depassement,
    puis ferme la part et en commence une nouvelle.
    """
    result = SplitResult(input_path=input_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result

    max_bytes = int(max_mb * 1024 * 1024)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = Path(input_path).stem

    src = fitz.open(input_path)
    try:
        total = src.page_count
        current = fitz.open()
        part_idx = 1
        part_start_page = 1  # 1-based pour le nom de fichier

        for i in range(total):
            if is_cancelled and is_cancelled():
                result.error = "Opération annulée"
                return result

            current.insert_pdf(src, from_page=i, to_page=i)
            size = _estimate_size_bytes(current)

            if size > max_bytes and current.page_count > 1:
                # On retire la derniere page et on sauve la part
                current.delete_page(-1)
                end_page = i  # 1-based : le i+1 du loop precedent
                out = out_dir / f"{base}_p{part_start_page}-{end_page}.pdf"
                current.save(str(out), garbage=3, deflate=True)
                result.output_files.append(str(out))
                current.close()
                # Nouvelle part demarrant avec la page courante
                current = fitz.open()
                current.insert_pdf(src, from_page=i, to_page=i)
                part_start_page = i + 1
                part_idx += 1
            elif current.page_count == 1 and size > max_bytes:
                # Page seule depasse deja la limite : on l'accepte
                # avec avertissement
                result.details.setdefault("oversized_pages", []).append(i + 1)

            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Page {i + 1}/{total}")

        # Derniere part
        if current.page_count:
            end_page = total
            out = out_dir / f"{base}_p{part_start_page}-{end_page}.pdf"
            current.save(str(out), garbage=3, deflate=True)
            result.output_files.append(str(out))
        current.close()
    finally:
        src.close()

    result.success = True
    result.details["max_mb"] = max_mb
    result.details["parts"] = len(result.output_files)
    return result


# ============================================================
# T10 — Split par regex texte
# ============================================================


def split_by_pattern(
    input_path: str,
    output_dir: str,
    pattern: str,
    name_template: str = "{1}",
    progress_callback: Callable[[float, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> SplitResult:
    """Decoupe un PDF a chaque page ou ``pattern`` est trouve.

    Args:
        pattern: regex multiligne. Le premier groupe (s'il existe)
            sert au nom de fichier via ``name_template``.
        name_template: ``"{1}"`` insere le 1er groupe capture,
            ``"{n}"`` un index sequentiel, ``"{page}"`` la page.
    """
    result = SplitResult(input_path=input_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result

    try:
        regex = re.compile(pattern, re.MULTILINE)
    except re.error as e:
        result.error = f"Regex invalide: {e}"
        return result

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(input_path)
    try:
        cuts: list[tuple[int, str]] = []  # (page_start, captured_name)
        for i in range(doc.page_count):
            if is_cancelled and is_cancelled():
                result.error = "Opération annulée"
                return result
            text = doc[i].get_text()
            m = regex.search(text)
            if m:
                captured = m.group(1) if m.groups() else f"part{len(cuts) + 1}"
                cuts.append((i, captured))

        if not cuts:
            result.error = "Aucune correspondance trouvée"
            return result

        cuts.append((doc.page_count, ""))  # sentinelle

        for idx in range(len(cuts) - 1):
            start, name = cuts[idx]
            end = cuts[idx + 1][0] - 1

            if progress_callback:
                progress_callback(idx / (len(cuts) - 1) * 100, f"{name[:30]}")

            sub = fitz.open()
            try:
                sub.insert_pdf(doc, from_page=start, to_page=end)
                # Resolution du template
                rendered = name_template.replace("{1}", name)
                rendered = rendered.replace("{n}", str(idx + 1))
                rendered = rendered.replace("{page}", str(start + 1))
                safe = _sanitize_filename(rendered)
                out = out_dir / f"{safe}.pdf"
                # Disambiguation si collision
                counter = 2
                while out.exists():
                    out = out_dir / f"{safe}_{counter}.pdf"
                    counter += 1
                sub.save(str(out))
                result.output_files.append(str(out))
            finally:
                sub.close()

        result.success = True
        result.details["matches"] = len(cuts) - 1
    finally:
        doc.close()
    return result


# ============================================================
# T11 — Imposition N-up et Booklet
# ============================================================


_GRID_LAYOUTS = {
    1: (1, 1),
    2: (2, 1),
    4: (2, 2),
    6: (3, 2),
    8: (4, 2),
    9: (3, 3),
    16: (4, 4),
}


def _grid_for(n: int) -> tuple[int, int]:
    """Retourne (cols, rows) pour ``n`` cellules."""
    if n in _GRID_LAYOUTS:
        return _GRID_LAYOUTS[n]
    # Fallback : grille carree approchee
    import math

    cols = int(math.ceil(math.sqrt(n)))
    rows = int(math.ceil(n / cols))
    return cols, rows


def make_nup(
    input_path: str,
    output_path: str,
    n: int = 4,
    margin_pt: float = 14.17,  # 5 mm
    paper: str = "a4",
    rtl: bool = False,
    progress_callback: Callable[[float, str], None] | None = None,
) -> SplitResult:
    """Imposition N-up : place ``n`` pages source sur 1 feuille.

    Args:
        n: 1, 2, 4, 6, 8, 9, ou 16.
        margin_pt: marge en points (1 mm ~ 2.83 pt).
        paper: ``"a4"`` ou ``"letter"``.
        rtl: ordre droite-a-gauche (arabe, hebreu).
    """
    result = SplitResult(input_path=input_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result

    try:
        page_w, page_h = fitz.paper_size(paper)
    except Exception:  # noqa: BLE001
        page_w, page_h = fitz.paper_size("a4")

    cols, rows = _grid_for(n)
    cell_w = (page_w - margin_pt * 2) / cols
    cell_h = (page_h - margin_pt * 2) / rows

    src = fitz.open(input_path)
    dst = fitz.open()
    try:
        total = src.page_count
        for chunk_start in range(0, total, n):
            new_page = dst.new_page(width=page_w, height=page_h)
            for idx in range(n):
                src_idx = chunk_start + idx
                if src_idx >= total:
                    break
                col, row = idx % cols, idx // cols
                if rtl:
                    col = cols - 1 - col
                x0 = margin_pt + col * cell_w
                y0 = margin_pt + row * cell_h
                rect = fitz.Rect(x0, y0, x0 + cell_w, y0 + cell_h)
                new_page.show_pdf_page(rect, src, src_idx)
            if progress_callback:
                progress_callback(
                    chunk_start / max(total, 1) * 100,
                    f"Imposition {chunk_start + 1}/{total}",
                )
        dst.save(output_path, garbage=3, deflate=True)
        result.output_files = [output_path]
        result.success = True
        result.details = {"n": n, "pages_in": total, "pages_out": dst.page_count}
    finally:
        src.close()
        dst.close()
    return result


def _booklet_order(num_pages: int) -> list[int | None]:
    """Calcule l'ordre des pages pour un booklet.

    Le booklet impose 4 pages par feuille (2 recto + 2 verso) selon
    l'ordre canonique : (N, 1, 2, N-1, N-2, 3, 4, N-3, ...).
    Si num_pages n'est pas multiple de 4, on padde avec None.
    """
    # Pad a multiple de 4
    padded = num_pages
    while padded % 4 != 0:
        padded += 1
    pages: list[int | None] = []
    left = 1
    right = padded
    while left < right:
        pages.append(right if right <= num_pages else None)
        pages.append(left if left <= num_pages else None)
        pages.append(left + 1 if left + 1 <= num_pages else None)
        pages.append(right - 1 if right - 1 <= num_pages else None)
        left += 2
        right -= 2
    return pages


def make_booklet(
    input_path: str,
    output_path: str,
    paper: str = "a4",
    progress_callback: Callable[[float, str], None] | None = None,
) -> SplitResult:
    """Reimposition livret pour impression recto-verso et pliage centre.

    Produit un PDF dont l'impression recto-verso (retournement bord
    long) puis le pliage central donne un livret lisible.
    """
    result = SplitResult(input_path=input_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result

    try:
        sheet_w, sheet_h = fitz.paper_size(paper)
    except Exception:  # noqa: BLE001
        sheet_w, sheet_h = fitz.paper_size("a4")
    # Une feuille horizontale (paysage) qui contient 2 pages portrait
    sheet_w, sheet_h = sheet_h, sheet_w  # rotation 90°
    half_w = sheet_w / 2

    src = fitz.open(input_path)
    dst = fitz.open()
    try:
        order = _booklet_order(src.page_count)
        total = len(order)

        for sheet_idx in range(0, total, 2):
            new_page = dst.new_page(width=sheet_w, height=sheet_h)
            # Page gauche
            left_idx = order[sheet_idx]
            if left_idx is not None:
                rect = fitz.Rect(0, 0, half_w, sheet_h)
                new_page.show_pdf_page(rect, src, left_idx - 1)
            # Page droite
            if sheet_idx + 1 < total:
                right_idx = order[sheet_idx + 1]
                if right_idx is not None:
                    rect = fitz.Rect(half_w, 0, sheet_w, sheet_h)
                    new_page.show_pdf_page(rect, src, right_idx - 1)

            if progress_callback:
                progress_callback(
                    sheet_idx / max(total, 1) * 100,
                    f"Booklet sheet {sheet_idx // 2 + 1}",
                )

        dst.save(output_path, garbage=3, deflate=True)
        result.output_files = [output_path]
        result.success = True
        result.details = {"pages_in": src.page_count, "sheets_out": dst.page_count}
    finally:
        src.close()
        dst.close()
    return result
