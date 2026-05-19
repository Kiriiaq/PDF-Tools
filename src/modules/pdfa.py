"""PDF/A conversion module (T4) — Audit Lot Phase 1.

Convertit un PDF standard vers PDF/A pour archivage long terme
(ISO 19005). Trois niveaux supportes :
    - PDF/A-1b : strict, texte uniquement (le plus contraint)
    - PDF/A-2b : transparence JPEG2000 autorisee
    - PDF/A-3b : autorise pieces jointes (ex. facture electronique FR)

Dependance externe : ``pikepdf>=8.0`` (optionnelle).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

try:
    import pikepdf

    _PIKEPDF_AVAILABLE = True
except ImportError:
    _PIKEPDF_AVAILABLE = False


VALID_LEVELS = {"1b", "2b", "2u", "3b"}


class PdfaUnavailableError(RuntimeError):
    """Raised when pikepdf is missing."""


@dataclass
class PdfaResult:
    """Resultat d'une conversion PDF/A."""

    success: bool
    input_path: str = ""
    output_path: str = ""
    level: str = ""
    issues: list[str] = field(default_factory=list)
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def is_available() -> tuple[bool, list[str]]:
    """Indique si la conversion PDF/A est disponible."""
    if not _PIKEPDF_AVAILABLE:
        return False, ["pikepdf (pip install pikepdf)"]
    return True, []


def check_compliance(pdf_path: str) -> list[str]:
    """Detecte les elements problematiques pour PDF/A.

    Retourne une liste de messages d'avertissement (vide si OK).
    Cette verification est heuristique et ne remplace pas un
    validateur formel comme VeraPDF.
    """
    if not _PIKEPDF_AVAILABLE:
        return ["pikepdf non disponible pour la verification"]

    issues: list[str] = []
    try:
        with pikepdf.open(pdf_path) as pdf:
            # 1. Encryption
            if pdf.is_encrypted:
                issues.append("Le PDF est chiffre (interdit en PDF/A)")

            # 2. JavaScript / actions interdites
            root = pdf.Root
            if "/Names" in root and "/JavaScript" in root.Names:
                issues.append("JavaScript present (interdit en PDF/A)")
            if "/OpenAction" in root:
                issues.append("OpenAction present (a verifier)")

            # 3. Detection sommaire fontes non-embarquees
            unembedded_fonts: set[str] = set()
            for page in pdf.pages:
                resources = page.get("/Resources", {})
                fonts = resources.get("/Font", {}) if "/Font" in resources else {}
                for font_name, font in fonts.items():
                    descriptor = font.get("/FontDescriptor", {})
                    if descriptor and not any(
                        k in descriptor for k in ("/FontFile", "/FontFile2", "/FontFile3")
                    ):
                        unembedded_fonts.add(str(font_name))
            if unembedded_fonts:
                issues.append(
                    f"Fontes non embarquees ({len(unembedded_fonts)}): "
                    + ", ".join(list(unembedded_fonts)[:5])
                )

    except Exception as e:  # noqa: BLE001
        issues.append(f"Erreur d'analyse: {e}")

    return issues


def convert_to_pdfa(
    input_path: str,
    output_path: str,
    level: str = "2b",
    progress_callback: Callable[[float, str], None] | None = None,
) -> PdfaResult:
    """Convertit un PDF vers PDF/A.

    Cette implementation realise les operations sans Ghostscript :
        - Linearisation du fichier
        - Injection des metadonnees XMP (``pdfaid:part`` + ``pdfaid:conformance``)
        - Nettoyage des objets non referencs

    Pour une conformite formelle stricte, un passage par Ghostscript
    ``-dPDFA -sProcessColorModel=DeviceRGB`` reste recommande -- voir
    le wizard d'installation.
    """
    result = PdfaResult(input_path=input_path, output_path=output_path, level=level, success=False)

    available, missing = is_available()
    if not available:
        result.error = "PDF/A indisponible : " + ", ".join(missing)
        raise PdfaUnavailableError(result.error)

    if level not in VALID_LEVELS:
        result.error = f"Niveau invalide « {level} » (attendu : {sorted(VALID_LEVELS)})"
        return result

    # 1. Vérification pré-conversion
    if progress_callback:
        progress_callback(10, "Vérification de conformité...")
    issues = check_compliance(input_path)
    result.issues = issues

    if progress_callback:
        progress_callback(40, "Injection des métadonnées XMP...")

    try:
        with pikepdf.open(input_path) as pdf:
            # Injection metadonnees PDF/A
            part = level[0]  # '1', '2', '3'
            conformance = level[1].upper()  # 'B' ou 'U'

            with pdf.open_metadata() as meta:
                meta["pdfaid:part"] = part
                meta["pdfaid:conformance"] = conformance
                # Marqueur producteur pour traceabilite
                meta["pdf:Producer"] = (
                    f"PDF Tools Pro (PDF/A-{level} via pikepdf)"
                )

            if progress_callback:
                progress_callback(80, "Sauvegarde linearisee...")

            pdf.save(
                output_path,
                linearize=True,
                fix_metadata_version=True,
            )

        result.success = True
        result.details = {"level": f"PDF/A-{level}", "issues_count": len(issues)}

        if progress_callback:
            progress_callback(100, f"PDF/A-{level} généré")

    except Exception as e:  # noqa: BLE001
        result.error = f"Échec de la conversion : {e}"

    return result
