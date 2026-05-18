"""
PDF Renamer Module - Intelligent PDF renaming based on metadata.
Consolidated from PDF Renamer functionality.
"""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import fitz

    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

try:
    from unidecode import unidecode

    UNIDECODE_AVAILABLE = True
except ImportError:
    UNIDECODE_AVAILABLE = False

from ..core.logger import get_logger
from ..utils.file_utils import FileUtils

# Default template tags
TEMPLATE_TAGS = {
    "{YYYY}": "Year (4 digits)",
    "{YY}": "Year (2 digits)",
    "{MM}": "Month (2 digits)",
    "{MMM}": "Month (abbreviated)",
    "{A1}": "First author (last name)",
    "{A3}": "First 3 authors",
    "{A3etal}": "First 3 authors + et al. if more",
    "{Aall}": "All authors",
    "{T}": "Full title",
    "{Tshort}": "Title (first 50 chars)",
    "{J}": "Journal name",
    "{Jabbr}": "Journal abbreviation",
    "{DOI}": "DOI identifier",
    "{EXT}": "Original extension",
}


@dataclass
class PDFMetadataExtended:
    """Extended metadata for renaming."""

    title: str = ""
    authors: list[str] = field(default_factory=list)
    year: str = ""
    month: str = ""
    journal: str = ""
    journal_abbr: str = ""
    doi: str = ""
    keywords: list[str] = field(default_factory=list)
    abstract: str = ""
    original_filename: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "month": self.month,
            "journal": self.journal,
            "journal_abbr": self.journal_abbr,
            "doi": self.doi,
            "keywords": self.keywords,
            "original_filename": self.original_filename,
        }


@dataclass
class RenameResult:
    """Result of rename operation.

    Audit D-A4 (Lot E) — Expose ``input_label`` (basename humain) pour
    fournir la MEME API que :class:`OperationResult` (toolkit) côté
    consommateur. Les logs UI / rapports peuvent désormais s'écrire
    ``result.input_label`` quel que soit le module.
    """

    success: bool
    input_path: str
    output_path: str = ""
    original_name: str = ""
    new_name: str = ""
    metadata: PDFMetadataExtended | None = None
    error: str = ""

    @property
    def input_label(self) -> str:
        """Basename du fichier source ou ``"?"`` si absent (audit D-A4)."""
        if self.input_path:
            from pathlib import Path

            return Path(self.input_path).name
        return "?"


class PDFRenamer:
    """PDF intelligent renaming module."""

    # Month abbreviations
    MONTHS = {
        "01": "Jan",
        "02": "Feb",
        "03": "Mar",
        "04": "Apr",
        "05": "May",
        "06": "Jun",
        "07": "Jul",
        "08": "Aug",
        "09": "Sep",
        "10": "Oct",
        "11": "Nov",
        "12": "Dec",
    }

    def __init__(self, abbreviations_file: str | None = None):
        """Initialize renamer."""
        self.logger = get_logger()
        self.journal_abbreviations: dict[str, str] = {}

        if abbreviations_file and os.path.exists(abbreviations_file):
            self._load_abbreviations(abbreviations_file)

        if not FITZ_AVAILABLE:
            self.logger.warning("PyMuPDF not available, metadata extraction limited", "Renamer")

    def _load_abbreviations(self, path: str) -> None:
        """Load journal abbreviations from file."""
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if "=" in line:
                        full, abbr = line.split("=", 1)
                        self.journal_abbreviations[full.strip().lower()] = abbr.strip()

            self.logger.info(f"Loaded {len(self.journal_abbreviations)} journal abbreviations", "Renamer")
        except Exception as e:
            self.logger.warning(f"Failed to load abbreviations: {e}", "Renamer")

    def extract_metadata(self, path: str) -> PDFMetadataExtended:
        """Extract metadata from PDF for renaming."""
        metadata = PDFMetadataExtended(original_filename=os.path.basename(path))

        if not FITZ_AVAILABLE:
            return metadata

        try:
            doc = fitz.open(path)
            pdf_meta = doc.metadata

            # Extract title
            metadata.title = self._clean_text(pdf_meta.get("title", "") or "")

            # Extract authors
            author_str = pdf_meta.get("author", "") or ""
            metadata.authors = self._parse_authors(author_str)

            # Extract date/year
            creation_date = pdf_meta.get("creationDate", "") or ""
            metadata.year, metadata.month = self._parse_date(creation_date)

            # Extract keywords
            keywords_str = pdf_meta.get("keywords", "") or ""
            if keywords_str:
                metadata.keywords = [k.strip() for k in keywords_str.split(",")]

            # Try to extract from first page text if metadata is empty
            if not metadata.title or not metadata.authors:
                first_page_text = doc[0].get_text() if doc.page_count > 0 else ""
                self._extract_from_text(metadata, first_page_text)

            # Get journal abbreviation
            if metadata.journal:
                metadata.journal_abbr = self._get_journal_abbr(metadata.journal)

            doc.close()

        except Exception as e:
            self.logger.warning(f"Metadata extraction failed: {e}", "Renamer")

        return metadata

    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""

        # Remove extra whitespace
        text = " ".join(text.split())

        # Transliterate if available
        if UNIDECODE_AVAILABLE:
            text = unidecode(text)

        return text.strip()

    def _parse_authors(self, author_str: str) -> list[str]:
        """Parse author string into list of names."""
        if not author_str:
            return []

        # Handle different separators
        separators = [";", " and ", ", and ", ",", "&"]
        authors = [author_str]

        for sep in separators:
            new_authors = []
            for a in authors:
                new_authors.extend(a.split(sep))
            authors = new_authors

        # Clean and filter
        authors = [self._clean_text(a) for a in authors]
        authors = [a for a in authors if a and len(a) > 1]

        return authors

    def _parse_date(self, date_str: str) -> tuple[str, str]:
        """Parse PDF date to year and month."""
        if not date_str:
            return "", ""

        try:
            # PDF date format: D:YYYYMMDDHHmmSS
            if date_str.startswith("D:"):
                date_str = date_str[2:]

            year = date_str[:4] if len(date_str) >= 4 else ""
            month = date_str[4:6] if len(date_str) >= 6 else ""

            # Validate
            if year and year.isdigit() and 1900 <= int(year) <= 2100:
                return year, month
        except Exception:
            pass

        return "", ""

    def _extract_from_text(self, metadata: PDFMetadataExtended, text: str) -> None:
        """Extract metadata from page text."""
        if not text:
            return

        # Try to find DOI
        doi_pattern = r"10\.\d{4,}/[^\s]+"
        doi_match = re.search(doi_pattern, text)
        if doi_match:
            metadata.doi = doi_match.group()

        # Try to find year in text
        if not metadata.year:
            year_pattern = r"\b(19|20)\d{2}\b"
            year_match = re.search(year_pattern, text[:500])
            if year_match:
                metadata.year = year_match.group()

    def _get_journal_abbr(self, journal: str) -> str:
        """Get journal abbreviation."""
        if not journal:
            return ""

        journal_lower = journal.lower()

        # Check loaded abbreviations
        if journal_lower in self.journal_abbreviations:
            return self.journal_abbreviations[journal_lower]

        # Simple abbreviation (first letters of words)
        words = journal.split()
        if len(words) > 1:
            return ". ".join(w[0].upper() for w in words if len(w) > 2) + "."

        return journal[:10]

    def _get_author_str(self, authors: list[str], style: str = "A3etal") -> str:
        """Format authors according to style."""
        if not authors:
            return "Unknown"

        # Extract last names
        last_names = []
        for author in authors:
            parts = author.replace(",", " ").split()
            if parts:
                # Assume last word is last name (simplified)
                last_names.append(parts[-1] if len(parts) > 1 else parts[0])

        if style == "A1":
            return last_names[0] if last_names else "Unknown"
        elif style == "A3":
            return ", ".join(last_names[:3])
        elif style == "A3etal":
            if len(last_names) <= 3:
                return ", ".join(last_names)
            return ", ".join(last_names[:3]) + " et al."
        elif style == "Aall":
            return ", ".join(last_names)

        return last_names[0] if last_names else "Unknown"

    def build_filename(self, metadata: PDFMetadataExtended, template: str = "{YYYY} - {A3etal} - {T}") -> str:
        """Build filename from metadata using template.

        Audit Lot — Phase 6 (R4) : si le template contient un token
        conditionnel (``{var?sep}``, ``{var|"fallback"}``,
        ``{[var]}``), ``render_template_conditional()`` est invoque
        pour resoudre la syntaxe etendue.
        """
        # R4 — chemin conditionnel si syntax detectee
        if "?" in template or "|" in template or "[" in template:
            context = _metadata_to_context(metadata, self)
            filename = render_template_conditional(template, context)
        else:
            # Chemin legacy (rapide, sans refactor pour conserver la perf)
            filename = template
            filename = filename.replace("{YYYY}", metadata.year or "XXXX")
            filename = filename.replace("{YY}", metadata.year[-2:] if metadata.year else "XX")
            filename = filename.replace("{MM}", metadata.month or "XX")
            month_abbr = self.MONTHS.get(metadata.month, "XXX")
            filename = filename.replace("{MMM}", month_abbr)
            filename = filename.replace("{A1}", self._get_author_str(metadata.authors, "A1"))
            filename = filename.replace("{A3}", self._get_author_str(metadata.authors, "A3"))
            filename = filename.replace("{A3etal}", self._get_author_str(metadata.authors, "A3etal"))
            filename = filename.replace("{Aall}", self._get_author_str(metadata.authors, "Aall"))
            title = metadata.title or metadata.original_filename
            filename = filename.replace("{T}", title)
            filename = filename.replace("{Tshort}", title[:50] if title else "Untitled")
            filename = filename.replace("{J}", metadata.journal or "")
            filename = filename.replace("{Jabbr}", metadata.journal_abbr or "")
            filename = filename.replace("{DOI}", metadata.doi.replace("/", "_") if metadata.doi else "")
            ext = Path(metadata.original_filename).suffix
            filename = filename.replace("{EXT}", ext)

        # Sanitize filename
        filename = FileUtils.sanitize_filename(filename)

        return filename

    def rename_file(
        self,
        input_path: str,
        template: str = "{YYYY} - {A3etal} - {T}",
        output_dir: str | None = None,
        dry_run: bool = False,
    ) -> RenameResult:
        """Rename a PDF file based on metadata.

        Conflict handling contract:
            This method always routes the candidate output path through
            ``FileUtils.get_unique_path``, which silently auto-numbers a target
            that already exists (``foo.pdf`` -> ``foo (2).pdf``). Callers that
            need a different conflict policy (e.g. "fail on collision" or
            "overwrite") must use ``dry_run=True`` to obtain the canonical name,
            then perform the filesystem move themselves. See
            ``RenamerPage._execute_renaming`` for a reference implementation.

        Args:
            input_path: absolute path to the PDF to rename.
            template: naming template using TEMPLATE_TAGS tokens.
            output_dir: optional target directory (defaults to source directory).
            dry_run: when True, only compute the new name without touching disk.

        Returns:
            A ``RenameResult`` with ``success``, ``new_name`` and
            ``output_path`` populated. On failure, ``error`` holds the reason.
        """
        result = RenameResult(success=False, input_path=input_path, original_name=os.path.basename(input_path))

        try:
            # Extract metadata
            metadata = self.extract_metadata(input_path)
            result.metadata = metadata

            # Build new filename
            new_name = self.build_filename(metadata, template)

            # Ensure PDF extension
            if not new_name.lower().endswith(".pdf"):
                new_name += ".pdf"

            result.new_name = new_name

            # Determine output directory
            dest_dir = output_dir or os.path.dirname(input_path)
            output_path = os.path.join(dest_dir, new_name)

            # Handle conflicts
            output_path = FileUtils.get_unique_path(output_path)
            result.output_path = output_path
            result.new_name = os.path.basename(output_path)

            if dry_run:
                result.success = True
                return result

            # Perform rename
            if input_path != output_path:
                os.rename(input_path, output_path)

            result.success = True
            self.logger.success(f"Renamed: {result.original_name} → {result.new_name}", "Renamer")

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Failed to rename: {e}", "Renamer")

        return result

    def rename_batch(
        self,
        input_files: list[str],
        template: str = "{YYYY} - {A3etal} - {T}",
        output_dir: str | None = None,
        dry_run: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[RenameResult]:
        """Rename multiple PDF files."""
        results = []
        total = len(input_files)

        for i, input_path in enumerate(input_files):
            if is_cancelled and is_cancelled():
                break

            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Processing {Path(input_path).name}")

            result = self.rename_file(input_path, template, output_dir, dry_run)
            results.append(result)

        return results

    def preview_rename(self, input_path: str, template: str = "{YYYY} - {A3etal} - {T}") -> RenameResult:
        """Preview rename without actually renaming."""
        return self.rename_file(input_path, template, dry_run=True)

    def preview_batch(self, input_files: list[str], template: str = "{YYYY} - {A3etal} - {T}") -> list[RenameResult]:
        """Preview batch rename."""
        return self.rename_batch(input_files, template, dry_run=True)

    @staticmethod
    def get_template_tags() -> dict[str, str]:
        """Get available template tags and descriptions."""
        return TEMPLATE_TAGS.copy()

    def add_abbreviation(self, full_name: str, abbreviation: str) -> None:
        """Add custom journal abbreviation."""
        self.journal_abbreviations[full_name.lower()] = abbreviation

    def save_abbreviations(self, path: str) -> bool:
        """Save journal abbreviations to file."""
        try:
            with open(path, "w", encoding="utf-8") as f:
                for full, abbr in sorted(self.journal_abbreviations.items()):
                    f.write(f"{full}={abbr}\n")
            return True
        except Exception as e:
            self.logger.error(f"Failed to save abbreviations: {e}", "Renamer")
            return False

    # ============================================================
    # ===== Audit Lot — Phase 6 : R1/R7/R8/R10 ===================
    # ============================================================

    def enrich_via_crossref(
        self,
        metadata: PDFMetadataExtended,
        email: str = "contact@pdftools.app",
    ) -> PDFMetadataExtended:
        """R1 — Enrichit metadata via CrossRef si DOI present.

        Mute ``metadata`` en place et retourne la reference. Fallback
        silencieux en cas d'erreur reseau (les valeurs locales restent).
        """
        try:
            from . import crossref as cr

            return cr.enrich_metadata(metadata, email=email)
        except Exception as e:  # noqa: BLE001
            self.logger.warning(f"CrossRef enrichment failed: {e}", "Renamer")
            return metadata

    def rename_with_tree(
        self,
        input_path: str,
        output_root: str,
        template: str = "{YYYY}/{Jabbr}/{A3etal}_{Tshort}.pdf",
        mode: str = "copy",
        use_crossref: bool = False,
    ) -> RenameResult:
        """R7 — Renomme et range dans une arborescence selon template.

        Args:
            output_root: dossier racine ou creer l'arborescence.
            template: peut contenir des ``/`` qui creent des sous-dossiers.
            mode: ``"copy"`` (sur) ou ``"move"`` (efficace).
            use_crossref: si True, enrichit via R1 avant de construire.
        """
        import shutil

        result = RenameResult(success=False, input_path=input_path, original_name=os.path.basename(input_path))
        try:
            metadata = self.extract_metadata(input_path)
            if use_crossref and metadata.doi:
                metadata = self.enrich_via_crossref(metadata)
            result.metadata = metadata

            # Le template peut contenir des "/"
            relative = self.build_filename(metadata, template)
            target = Path(output_root) / relative

            # Assurer l'extension .pdf
            if not str(target).lower().endswith(".pdf"):
                target = target.with_suffix(".pdf")

            target.parent.mkdir(parents=True, exist_ok=True)
            target = Path(FileUtils.get_unique_path(str(target)))

            if mode == "move":
                shutil.move(input_path, str(target))
            else:
                shutil.copy2(input_path, str(target))

            result.success = True
            result.output_path = str(target)
            result.new_name = target.name
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"rename_with_tree failed: {e}", "Renamer")
        return result

    def find_duplicates(
        self,
        files: list[str],
        level: str = "hash",
    ) -> list[list[str]]:
        """R8 — Detecte les doublons / quasi-doublons d'une liste de PDFs.

        Args:
            level: ``"hash"`` | ``"doi"`` | ``"title"`` | ``"text"``.

        Returns:
            Liste de groupes (chaque groupe = liste de chemins).
        """
        try:
            from . import dedup

            return dedup.find_duplicates(files, level=level, renamer=self)
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"find_duplicates failed: {e}", "Renamer")
            return []

    def export_bibtex(
        self,
        metadatas: list[PDFMetadataExtended],
        output_path: str,
        entry_type: str = "article",
    ) -> bool:
        """R10 — Exporte une liste de metadonnees vers BibTeX."""
        try:
            from . import biblio

            return biblio.export_bibtex(metadatas, output_path, entry_type=entry_type)
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"export_bibtex failed: {e}", "Renamer")
            return False

    def export_ris(self, metadatas: list[PDFMetadataExtended], output_path: str) -> bool:
        """R10 — Exporte vers RIS (Mendeley/EndNote compatible)."""
        try:
            from . import biblio

            return biblio.export_ris(metadatas, output_path)
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"export_ris failed: {e}", "Renamer")
            return False

    def export_csl_json(self, metadatas: list[PDFMetadataExtended], output_path: str) -> bool:
        """R10 — Exporte vers CSL-JSON (Zotero compatible)."""
        try:
            from . import biblio

            return biblio.export_csl_json(metadatas, output_path)
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"export_csl_json failed: {e}", "Renamer")
            return False


# ============================================================
# Audit Lot — R4 : Templates conditionnels (module-level)
# ============================================================

_TOKEN_RE = re.compile(r"\{([^{}]+)\}")


def render_template_conditional(template: str, context: dict[str, str]) -> str:
    """R4 — Resout les templates avec syntaxe etendue.

    Syntaxes supportees :
        - ``{var}`` : substitution standard
        - ``{var?sep}`` : suffixe ``sep`` rendu seulement si var non vide
        - ``{?sep var}`` : prefixe ``sep`` rendu seulement si var non vide
        - ``{[var]}`` : encadre par ``[ ]`` si var non vide, sinon vide
        - ``{var|"fallback"}`` : valeur de repli si var vide
    """

    def replace(match: "re.Match[str]") -> str:
        token = match.group(1).strip()

        # Encadrant [var]
        if token.startswith("[") and token.endswith("]"):
            var = token[1:-1].strip()
            val = str(context.get(var, "") or "")
            return f"[{val}]" if val else ""

        # Fallback {var|"texte"}
        if "|" in token:
            var, fallback = token.split("|", 1)
            val = str(context.get(var.strip(), "") or "")
            return val or fallback.strip().strip('"').strip("'")

        # Prefixe {?sep var}
        if token.startswith("?"):
            rest = token[1:].lstrip()
            if " " in rest:
                sep, var = rest.split(None, 1)
                val = str(context.get(var.strip(), "") or "")
                return f"{sep}{val}" if val else ""

        # Suffixe {var?sep}
        if "?" in token:
            var, sep = token.split("?", 1)
            val = str(context.get(var.strip(), "") or "")
            return f"{val}{sep}" if val else ""

        # Standard
        return str(context.get(token, "") or "")

    return _TOKEN_RE.sub(replace, template)


def _metadata_to_context(metadata: PDFMetadataExtended, renamer: "PDFRenamer") -> dict[str, str]:
    """Convertit metadata vers un dict utilisable par les templates."""
    title = metadata.title or metadata.original_filename
    return {
        "YYYY": metadata.year or "",
        "YY": metadata.year[-2:] if metadata.year else "",
        "MM": metadata.month or "",
        "MMM": renamer.MONTHS.get(metadata.month, "") if metadata.month else "",
        "A1": renamer._get_author_str(metadata.authors, "A1") if metadata.authors else "",
        "A3": renamer._get_author_str(metadata.authors, "A3") if metadata.authors else "",
        "A3etal": renamer._get_author_str(metadata.authors, "A3etal") if metadata.authors else "",
        "Aall": renamer._get_author_str(metadata.authors, "Aall") if metadata.authors else "",
        "T": title,
        "Tshort": title[:50] if title else "",
        "J": metadata.journal or "",
        "Jabbr": metadata.journal_abbr or "",
        "DOI": metadata.doi.replace("/", "_") if metadata.doi else "",
        "EXT": Path(metadata.original_filename).suffix if metadata.original_filename else "",
    }
