"""OCR module (T1) — Audit Lot Phase 1.

Rend cherchable un PDF scanne (images-only) en ajoutant un calque
texte invisible via Tesseract OCR.

Dependances RUNTIME externes (jamais embarquees dans le binaire) :
    - pytesseract (wrapper Python pip)
    - pdf2image    (wrapper poppler pip)
    - Tesseract.exe (installation OS via choco / installer)
    - Poppler     (installation OS, indispensable a pdf2image)

Le module est gracieux si ces dependances manquent : ``ocr_pdf()``
leve ``OcrUnavailableError`` avec un message actionnable.
"""

from __future__ import annotations

import os
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import fitz  # PyMuPDF

    _FITZ_AVAILABLE = True
except ImportError:
    _FITZ_AVAILABLE = False

try:
    import pytesseract
    from pytesseract import Output

    _PYTESSERACT_AVAILABLE = True
except ImportError:
    _PYTESSERACT_AVAILABLE = False

try:
    # Import sentinel - presence verifiee par try/except, jamais appele
    # directement (la rasterisation se fait via fitz.get_pixmap).
    from pdf2image import convert_from_path  # noqa: F401

    _PDF2IMAGE_AVAILABLE = True
except ImportError:
    _PDF2IMAGE_AVAILABLE = False

try:
    from PIL import Image

    _PIL_AVAILABLE = True
except ImportError:
    _PIL_AVAILABLE = False


class OcrUnavailableError(RuntimeError):
    """Raised when OCR dependencies (Tesseract / Poppler) are missing."""


@dataclass
class OcrResult:
    """Resultat d'une operation OCR."""

    success: bool
    input_path: str = ""
    output_path: str = ""
    pages_processed: int = 0
    pages_skipped: int = 0
    confidence_avg: float = 0.0
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def locate_tesseract() -> str | None:
    """Localise Tesseract sur Windows.

    Ordre de recherche :
        1. PATH systeme (``shutil.which``)
        2. ``%PROGRAMFILES%\\Tesseract-OCR\\tesseract.exe``
        3. ``%LOCALAPPDATA%\\Programs\\Tesseract-OCR\\tesseract.exe``
        4. Cle registre ``HKLM\\Software\\Tesseract-OCR``
    """
    # 1. PATH
    found = shutil.which("tesseract")
    if found:
        return found

    # 2-3. Chemins typiques Windows
    candidates = []
    if sys.platform == "win32":
        for env_var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_var, "")
            if base:
                candidates.extend([
                    Path(base) / "Tesseract-OCR" / "tesseract.exe",
                    Path(base) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
                ])

    for c in candidates:
        if c.exists():
            return str(c)

    # 4. Registry (Windows only)
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Tesseract-OCR") as k:
                value, _ = winreg.QueryValueEx(k, "InstallDir")
                exe = Path(value) / "tesseract.exe"
                if exe.exists():
                    return str(exe)
        except (OSError, FileNotFoundError):
            pass

    return None


def is_available() -> tuple[bool, list[str]]:
    """Verifie la disponibilite OCR.

    Returns:
        (available, missing) -- list des composants manquants
    """
    missing: list[str] = []
    if not _PYTESSERACT_AVAILABLE:
        missing.append("pytesseract (pip install pytesseract)")
    if not _PDF2IMAGE_AVAILABLE:
        missing.append("pdf2image (pip install pdf2image)")
    if not _PIL_AVAILABLE:
        missing.append("Pillow (deja dans requirements)")
    if not _FITZ_AVAILABLE:
        missing.append("PyMuPDF (deja dans requirements)")

    if _PYTESSERACT_AVAILABLE:
        tess_path = locate_tesseract()
        if not tess_path:
            missing.append("Tesseract.exe (installer via choco install tesseract)")

    return (len(missing) == 0, missing)


def needs_ocr(pdf_path: str) -> list[int]:
    """Retourne les indices (0-based) des pages necessitant un OCR.

    Une page est consideree "scannee" si elle ne contient pas de
    texte extractible (heuristique simple).
    """
    if not _FITZ_AVAILABLE:
        return []
    needed: list[int] = []
    doc = fitz.open(pdf_path)
    try:
        for i, page in enumerate(doc):
            text = page.get_text("text").strip()
            if not text:
                needed.append(i)
    finally:
        doc.close()
    return needed


def ocr_pdf(
    input_path: str,
    output_path: str,
    langs: str = "fra+eng",
    dpi: int = 300,
    force: bool = False,
    text_output_path: str | None = None,
    progress_callback: Callable[[float, str], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> OcrResult:
    """Applique l'OCR sur les pages d'un PDF non cherchable.

    Args:
        input_path: PDF source.
        output_path: PDF destination (cherchable).
        langs: codes Tesseract joints par ``+`` (ex. ``"fra+eng"``).
        dpi: resolution de rasterisation (300 recommande).
        force: si True, retraite meme les pages deja cherchables.
        text_output_path: si fourni, ecrit aussi le texte reconnu dans
            ce fichier ``.txt`` (1 ligne d'en-tete ``--- Page N ---``
            par page suivie du texte concatene).
        progress_callback: callback ``(pct: float, msg: str)``.
        is_cancelled: callback retournant True pour annuler.

    Raises:
        OcrUnavailableError: si Tesseract ou Poppler manquent.
    """
    result = OcrResult(input_path=input_path, output_path=output_path, success=False)

    available, missing = is_available()
    if not available:
        result.error = "OCR indisponible : " + ", ".join(missing)
        raise OcrUnavailableError(result.error)

    # Configuration explicite de Tesseract si trouve hors PATH
    tess_exe = locate_tesseract()
    if tess_exe:
        pytesseract.pytesseract.tesseract_cmd = tess_exe

    doc = fitz.open(input_path)
    try:
        total_pages = doc.page_count
        target_pages = list(range(total_pages)) if force else needs_ocr(input_path)
        confidences: list[float] = []
        # Audit UX : collecte du texte reconnu pour export TXT optionnel
        text_per_page: dict[int, list[str]] = {}

        if not target_pages:
            # Rien a faire : copie le fichier tel quel
            doc.save(output_path)
            result.success = True
            result.pages_skipped = total_pages
            result.details["note"] = "Toutes les pages sont déjà cherchables"
            return result

        for processed_idx, page_idx in enumerate(target_pages):
            if is_cancelled and is_cancelled():
                result.error = "Opération annulée"
                return result

            if progress_callback:
                pct = (processed_idx / max(len(target_pages), 1)) * 100
                progress_callback(pct, f"OCR page {page_idx + 1}/{total_pages}")

            page = doc[page_idx]
            pix = page.get_pixmap(dpi=dpi)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

            data = pytesseract.image_to_data(
                img,
                lang=langs,
                output_type=Output.DICT,
            )

            # Scale image -> PDF coordinates
            scale_x = page.rect.width / pix.width
            scale_y = page.rect.height / pix.height

            page_confidences: list[float] = []
            page_words: list[str] = []  # pour export TXT optionnel
            for i, txt in enumerate(data["text"]):
                if not txt.strip():
                    continue
                page_words.append(txt)
                try:
                    conf = float(data["conf"][i])
                except (ValueError, TypeError):
                    conf = -1.0
                if conf >= 0:
                    page_confidences.append(conf)

                # Coordonnees du mot dans l'image
                x0 = data["left"][i] * scale_x
                y0 = data["top"][i] * scale_y
                w = data["width"][i] * scale_x
                h = data["height"][i] * scale_y

                rect = fitz.Rect(x0, y0, x0 + w, y0 + h)
                # Insere texte invisible (render_mode=3)
                try:
                    page.insert_textbox(
                        rect,
                        txt,
                        fontsize=max(h * 0.8, 1),
                        render_mode=3,  # invisible
                        overlay=True,
                    )
                except Exception:  # noqa: BLE001
                    # Certains caracteres exotiques peuvent echouer ;
                    # on continue pour ne pas perdre la page entiere
                    continue

            if page_confidences:
                confidences.append(sum(page_confidences) / len(page_confidences))
            result.pages_processed += 1
            text_per_page[page_idx] = page_words

        result.pages_skipped = total_pages - result.pages_processed
        result.confidence_avg = (
            sum(confidences) / len(confidences) if confidences else 0.0
        )

        doc.save(output_path, garbage=4, deflate=True)
        result.success = True

        # Audit UX — export TXT optionnel
        if text_output_path and text_per_page:
            try:
                lines: list[str] = []
                for page_idx in sorted(text_per_page):
                    lines.append(f"--- Page {page_idx + 1} ---")
                    lines.append(" ".join(text_per_page[page_idx]))
                    lines.append("")
                Path(text_output_path).write_text("\n".join(lines), encoding="utf-8")
                result.details["text_output_path"] = text_output_path
            except OSError as e:
                result.details["text_export_error"] = str(e)

        if progress_callback:
            progress_callback(100, "OCR termine")

    finally:
        doc.close()

    return result
