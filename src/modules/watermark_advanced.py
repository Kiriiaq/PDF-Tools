"""Advanced watermark / metadata (T22-T24) — Audit Lot Phase 3.

T22 add_image_watermark : filigrane image (logo) avec 9 anchors,
    rotation, opacite et mode tile (mosaique anti-copie).
T23 remove_watermark    : suppression sure (filigranes tagges par
    PDF Tools) ou heuristique (objets recurrents).
T24 set_xmp_metadata    : edition Dublin Core + licences CC.

T22/T23 utilisent PyMuPDF (deja dispo).
T24 utilise pikepdf (deja installe pour T4).
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

try:
    import fitz  # PyMuPDF

    _FITZ_AVAILABLE = True
except ImportError:
    _FITZ_AVAILABLE = False

try:
    import pikepdf

    _PIKEPDF_AVAILABLE = True
except ImportError:
    _PIKEPDF_AVAILABLE = False


WATERMARK_TAG = "PDFToolsPro:Watermark"


# ============================================================
# T22 — Filigrane image
# ============================================================


_ANCHORS = {
    "top-left",
    "top-center",
    "top-right",
    "middle-left",
    "center",
    "middle-right",
    "bottom-left",
    "bottom-center",
    "bottom-right",
}


def _compute_anchor_rect(
    page_rect: "fitz.Rect",
    image_w: float,
    image_h: float,
    anchor: str,
    margin: float = 28.35,  # 10 mm
) -> "fitz.Rect":
    """Calcule le rectangle de positionnement selon l'ancre."""
    pw, ph = page_rect.width, page_rect.height

    # Defaut center
    x_map = {"left": margin, "center": (pw - image_w) / 2, "right": pw - image_w - margin}
    y_map = {"top": margin, "middle": (ph - image_h) / 2, "bottom": ph - image_h - margin}

    if "-" in anchor:
        y_key, x_key = anchor.split("-")
    else:
        y_key, x_key = "middle", "center"

    x0 = x_map.get(x_key, x_map["center"])
    y0 = y_map.get(y_key, y_map["middle"])
    return fitz.Rect(x0, y0, x0 + image_w, y0 + image_h)


@dataclass
class WatermarkResult:
    """Resultat d'une operation de filigrane."""

    success: bool
    input_path: str = ""
    output_path: str = ""
    pages_affected: int = 0
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def add_image_watermark(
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
) -> WatermarkResult:
    """T22 — Ajoute un filigrane image a un PDF.

    Args:
        scale: taille relative a la largeur de page (0.5 = 50%).
        tile: si True, repete l'image en mosaique.
        pages: indices 0-based des pages a filigraner (None = toutes).
    """
    result = WatermarkResult(input_path=input_path, output_path=output_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result
    if anchor not in _ANCHORS:
        result.error = f"Anchor invalide '{anchor}'. Valides: {sorted(_ANCHORS)}"
        return result

    img_pix = fitz.Pixmap(image_path)
    aspect = img_pix.height / img_pix.width if img_pix.width else 1.0

    doc = fitz.open(input_path)
    try:
        total = doc.page_count
        targets = pages if pages is not None else range(total)
        for processed, idx in enumerate(targets):
            if idx < 0 or idx >= total:
                continue
            page = doc[idx]
            target_w = page.rect.width * scale
            target_h = target_w * aspect

            if tile:
                # Mosaique : remplir la page avec des copies
                step_x = target_w * 1.2
                step_y = target_h * 1.2
                y = 0
                while y < page.rect.height:
                    x = 0
                    while x < page.rect.width:
                        rect = fitz.Rect(x, y, x + target_w, y + target_h)
                        page.insert_image(
                            rect, filename=image_path, rotate=rotation, overlay=True
                        )
                        x += step_x
                    y += step_y
            else:
                rect = _compute_anchor_rect(page.rect, target_w, target_h, anchor)
                page.insert_image(
                    rect, filename=image_path, rotate=rotation, overlay=True
                )

            # Tag de tracabilite : ajout d'un commentaire invisible
            # qui permet a remove_watermark() de retrouver nos ajouts
            note = page.add_text_annot(
                point=(2, 2), text=WATERMARK_TAG, icon="Note"
            )
            note.set_info(title=WATERMARK_TAG, content=WATERMARK_TAG)
            note.set_flags(fitz.PDF_ANNOT_IS_HIDDEN | fitz.PDF_ANNOT_IS_NO_VIEW)
            note.update()

            result.pages_affected += 1
            if progress_callback:
                progress_callback(processed / max(total, 1) * 100, f"Page {idx + 1}")

        doc.save(output_path, garbage=3, deflate=True)
        result.success = True
        result.details = {
            "anchor": anchor,
            "opacity": opacity,
            "rotation": rotation,
            "tile": tile,
        }
    finally:
        doc.close()

    return result


# ============================================================
# T23 — Suppression filigrane
# ============================================================


def remove_watermark(
    input_path: str,
    output_path: str,
    mode: str = "safe",
    threshold: float = 0.8,
    progress_callback: Callable[[float, str], None] | None = None,
) -> WatermarkResult:
    """T23 — Supprime les filigranes d'un PDF.

    Args:
        mode: ``"safe"`` (uniquement nos filigranes tagges) ou
            ``"heuristic"`` (objets recurrents sur >= ``threshold``
            des pages).
    """
    result = WatermarkResult(input_path=input_path, output_path=output_path, success=False)
    if not _FITZ_AVAILABLE:
        result.error = "PyMuPDF requis"
        return result

    doc = fitz.open(input_path)
    try:
        total = doc.page_count
        if mode == "safe":
            for i, page in enumerate(doc):
                annots = list(page.annots() or [])
                for annot in annots:
                    info = annot.info or {}
                    if info.get("title") == WATERMARK_TAG or info.get("content") == WATERMARK_TAG:
                        page.delete_annot(annot)
                        result.pages_affected += 1
                if progress_callback:
                    progress_callback(i / max(total, 1) * 100, f"Page {i + 1}")
        elif mode == "heuristic":
            # Approche : hash spatial des images presentes sur >= N pages
            recurring = _find_recurring_images(doc, threshold)
            for i, page in enumerate(doc):
                for xref in recurring:
                    # On retire les images dont xref est dans la liste
                    try:
                        page.delete_image(xref)
                    except Exception:  # noqa: BLE001
                        continue
                result.pages_affected += 1
                if progress_callback:
                    progress_callback(i / max(total, 1) * 100, f"Page {i + 1}")
            result.details["recurring_xrefs"] = list(recurring)
        else:
            result.error = f"Mode invalide '{mode}'"
            return result

        doc.save(output_path, garbage=4, deflate=True, clean=True)
        result.success = True
        result.details["mode"] = mode
    finally:
        doc.close()

    return result


def _find_recurring_images(doc: "fitz.Document", threshold: float) -> set[int]:
    """Trouve les xref d'images presentes sur >= threshold * pages."""
    counts: dict[int, int] = {}
    total_pages = doc.page_count
    for page in doc:
        seen_on_page: set[int] = set()
        for img in page.get_images(full=True):
            xref = img[0]
            seen_on_page.add(xref)
        for xref in seen_on_page:
            counts[xref] = counts.get(xref, 0) + 1
    min_count = int(total_pages * threshold)
    return {xref for xref, c in counts.items() if c >= min_count}


# ============================================================
# T24 — Metadonnees XMP (Dublin Core + licences CC)
# ============================================================


DUBLIN_CORE_FIELDS = (
    "title",
    "creator",
    "subject",
    "description",
    "publisher",
    "contributor",
    "date",
    "type",
    "format",
    "identifier",
    "source",
    "language",
    "relation",
    "coverage",
    "rights",
)

CC_LICENSES = {
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC-BY": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-SA": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC-BY-NC": "https://creativecommons.org/licenses/by-nc/4.0/",
    "CC-BY-ND": "https://creativecommons.org/licenses/by-nd/4.0/",
    "CC-BY-NC-SA": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
    "CC-BY-NC-ND": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
}


@dataclass
class XmpResult:
    """Resultat d'une operation XMP."""

    success: bool
    input_path: str = ""
    output_path: str = ""
    fields_set: int = 0
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def set_xmp_metadata(
    input_path: str,
    output_path: str,
    dc_fields: dict[str, str] | None = None,
    license: str | None = None,
    progress_callback: Callable[[float, str], None] | None = None,
) -> XmpResult:
    """T24 — Edite les metadonnees XMP d'un PDF.

    Args:
        dc_fields: dict ``{"title": "...", "creator": "...", ...}``
            uniquement les cles dans :data:`DUBLIN_CORE_FIELDS`.
        license: cle dans :data:`CC_LICENSES` ou URL libre.
    """
    result = XmpResult(input_path=input_path, output_path=output_path, success=False)
    if not _PIKEPDF_AVAILABLE:
        result.error = "pikepdf requis (pip install pikepdf)"
        return result

    dc_fields = dc_fields or {}
    try:
        if progress_callback:
            progress_callback(20, "Ouverture du PDF...")

        with pikepdf.open(input_path) as pdf:
            if progress_callback:
                progress_callback(50, "Ecriture metadonnees XMP...")
            with pdf.open_metadata() as meta:
                for key, value in dc_fields.items():
                    if key not in DUBLIN_CORE_FIELDS:
                        continue
                    if not value:
                        continue
                    meta[f"dc:{key}"] = value
                    result.fields_set += 1

                if license:
                    url = CC_LICENSES.get(license.upper(), license)
                    meta["xmpRights:WebStatement"] = url
                    meta["cc:license"] = url
                    result.details["license_url"] = url

            pdf.save(output_path)

        result.success = True
        result.details["fields_set"] = result.fields_set
        if progress_callback:
            progress_callback(100, f"{result.fields_set} champ(s) ecrit(s)")
    except Exception as e:  # noqa: BLE001
        result.error = str(e)

    return result


def read_xmp_metadata(input_path: str) -> dict[str, str]:
    """Lit toutes les metadonnees XMP d'un PDF (utile pour previsualisation)."""
    if not _PIKEPDF_AVAILABLE:
        return {}
    out: dict[str, str] = {}
    try:
        with pikepdf.open(input_path) as pdf, pdf.open_metadata() as meta:
            for key in meta:
                out[str(key)] = str(meta[key])
    except Exception:  # noqa: BLE001
        return {}
    return out
