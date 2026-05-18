"""
PDF Highlighter Module - Highlight words/expressions in PDFs.
Consolidated from PDF Highlight Comment functionality.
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

from ..core.logger import get_logger
from ..utils.file_utils import FileUtils

# Compiled once at module-import: strip leading + trailing punctuation/spaces.
# Used by whole_word matching to neutralize "Test." vs "Test" comparisons.
_PUNCT_STRIP_RE = re.compile(r"^\W+|\W+$", re.UNICODE)


# Predefined color palettes.
# Organised in three families:
#   * highlighter pastels (translucent enough to read text underneath)
#   * standard saturated colors (work for non-overlapping marks)
#   * neutral / utility (black + greys for boxes / borders)
COLOR_PALETTES = {
    # ------------------------------------------------------------------
    # Pastels (the canonical highlighter shades)
    # ------------------------------------------------------------------
    "yellow": "#FFFF00",
    "yellow_light": "#FFFFCC",
    "yellow_dark": "#FFD700",
    "green": "#90EE90",
    "green_light": "#98FB98",
    "green_dark": "#32CD32",
    "blue": "#ADD8E6",
    "blue_light": "#87CEEB",
    "blue_dark": "#4169E1",
    "red": "#FF6B6B",
    "red_light": "#FFA07A",
    "red_dark": "#DC143C",
    "orange": "#FFA500",
    "orange_light": "#FFD580",
    "pink": "#FFB6C1",
    "pink_light": "#FFC0CB",
    "purple": "#DDA0DD",
    "purple_light": "#E6E6FA",
    "cyan": "#00FFFF",
    "cyan_light": "#E0FFFF",
    # ------------------------------------------------------------------
    # Saturated brand colors (Tailwind 500-ish family)
    # ------------------------------------------------------------------
    "red_brand": "#EF4444",
    "orange_brand": "#F97316",
    "amber_brand": "#F59E0B",
    "lime_brand": "#84CC16",
    "emerald_brand": "#10B981",
    "teal_brand": "#14B8A6",
    "sky_brand": "#0EA5E9",
    "indigo_brand": "#6366F1",
    "violet_brand": "#8B5CF6",
    "fuchsia_brand": "#D946EF",
    "rose_brand": "#F43F5E",
    # ------------------------------------------------------------------
    # Deep / dark variants (for borders, box highlights, contrast marks)
    # ------------------------------------------------------------------
    "navy": "#1E3A8A",
    "forest": "#14532D",
    "burgundy": "#7F1D1D",
    "midnight": "#0F172A",
    # ------------------------------------------------------------------
    # Neutral / utility (black + grey scale)
    # ------------------------------------------------------------------
    "black": "#000000",
    "gray_dark": "#374151",
    "gray": "#6B7280",
    "gray_light": "#D1D5DB",
    "white": "#FFFFFF",
}


# Display name -> palette key mapping for the UI dropdown. Kept here so
# the Highlighter page and any scripted callers see the same labels.
COLOR_DISPLAY_NAMES: dict[str, str] = {
    # Pastels
    "Jaune": "yellow",
    "Jaune clair": "yellow_light",
    "Jaune foncé": "yellow_dark",
    "Vert": "green",
    "Vert clair": "green_light",
    "Vert foncé": "green_dark",
    "Bleu": "blue",
    "Bleu clair": "blue_light",
    "Bleu foncé": "blue_dark",
    "Rouge": "red",
    "Rouge clair": "red_light",
    "Rouge foncé": "red_dark",
    "Orange": "orange",
    "Orange clair": "orange_light",
    "Rose": "pink",
    "Rose clair": "pink_light",
    "Violet": "purple",
    "Violet clair": "purple_light",
    "Cyan": "cyan",
    "Cyan clair": "cyan_light",
    # Saturated
    "Rouge vif": "red_brand",
    "Orange vif": "orange_brand",
    "Ambre": "amber_brand",
    "Lime": "lime_brand",
    "Émeraude": "emerald_brand",
    "Sarcelle": "teal_brand",
    "Ciel": "sky_brand",
    "Indigo": "indigo_brand",
    "Violet vif": "violet_brand",
    "Fuchsia": "fuchsia_brand",
    "Magenta": "rose_brand",
    # Deep
    "Marine": "navy",
    "Forêt": "forest",
    "Bordeaux": "burgundy",
    "Minuit": "midnight",
    # Neutrals
    "Noir": "black",
    "Gris foncé": "gray_dark",
    "Gris": "gray",
    "Gris clair": "gray_light",
    "Blanc": "white",
}


@dataclass
class HighlightWord:
    """Word to highlight with its color.

    Attributes:
        word: the literal string to match (no regex).
        color: highlight color (hex or palette name).
        case_sensitive: when True, match only exact casing.
        whole_word: when True, match only complete words. Matching uses
            ``page.get_text('words')`` to enumerate individual word
            rectangles — leading/trailing punctuation is stripped so
            ``"Test."`` still matches ``"Test"``.

    Audit Lot — Phase 5 (extensions retrocompatibles) :
        style: ``"highlight"`` | ``"underline"`` | ``"strikeout"``
            | ``"squiggly"`` (H5).
        match_mode: ``"exact"`` | ``"accents"`` | ``"levenshtein"``
            | ``"stem"`` (H3 — fuzzy matching).
        max_distance: tolerance Levenshtein si ``match_mode`` =
            ``"levenshtein"`` (H3).
        comment_template: template de popup attache a chaque match
            (H6). Variables : ``{word}``, ``{page}``, ``{date}``,
            ``{user}``.
        category: label arbitraire utilise par les profils H1.
    """

    word: str
    color: str = "#FFFF00"
    case_sensitive: bool = False
    whole_word: bool = False
    # ----- Phase 5 audit extensions -----
    style: str = "highlight"
    match_mode: str = "exact"
    max_distance: int = 2
    comment_template: str | None = None
    category: str | None = None


@dataclass
class HighlightOccurrence:
    """H9 — Une occurrence trouvee, exportable avec contexte."""

    page: int
    word: str
    color: str
    context_before: str = ""
    context_after: str = ""
    category: str | None = None


@dataclass
class HighlightResult:
    """Result of highlight operation."""

    success: bool
    input_path: str
    output_path: str = ""
    words_found: dict[str, int] = field(default_factory=dict)
    total_highlights: int = 0
    pages_modified: int = 0
    error: str = ""
    # H9 — occurrences detaillees pour export
    occurrences: list[HighlightOccurrence] = field(default_factory=list)


class PDFHighlighter:
    """PDF word highlighter module."""

    def __init__(self) -> None:
        """Initialize highlighter."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for highlighting", "Highlighter")

    @staticmethod
    def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
        """Convert hex color to RGB tuple (0-1 range)."""
        hex_color = hex_color.lstrip("#")
        r = int(hex_color[0:2], 16) / 255
        g = int(hex_color[2:4], 16) / 255
        b = int(hex_color[4:6], 16) / 255
        return (r, g, b)

    @staticmethod
    def get_color_by_name(name: str) -> str:
        """Get hex color by name from palette."""
        return COLOR_PALETTES.get(name.lower(), name)

    # ------------------------------------------------------------------
    # Public entry: highlight_words (orchestrator only - cc=4)
    # ------------------------------------------------------------------
    def highlight_words(
        self,
        input_path: str,
        output_path: str,
        words: list[HighlightWord],
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> HighlightResult:
        """Highlight every occurrence of ``words`` in ``input_path``.

        Each :class:`HighlightWord` carries its own matching mode:
        ``whole_word=True`` switches to word-boundary matching via
        ``page.get_text('words')`` (with leading/trailing punctuation
        stripped before comparison); otherwise ``page.search_for`` is
        used for substring matching, with optional case-sensitive
        post-filtering.

        Args:
            input_path: source PDF.
            output_path: destination PDF.  Parent directory must be
                writable; if not, the function fails fast with a
                localized error message (D2-002).
            words: highlight specifications.
            progress_callback: receives ``(percent, message)``.
            is_cancelled: returns True to stop iteration.

        Returns:
            :class:`HighlightResult` populated with counters.
        """
        result = HighlightResult(success=False, input_path=input_path, output_path=output_path)
        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF requis pour le surlignage"
            return result
        if not words:
            result.error = "Aucun mot spécifié"
            return result

        # Preflight: output dir must be writable so we don't waste time
        # processing 100 pages just to fail at save time. (D2-002)
        out_dir = os.path.dirname(output_path) or "."
        if out_dir and not os.access(out_dir, os.W_OK):
            result.error = f"Dossier de sortie non accessible en écriture : {out_dir}"
            self.logger.error(result.error, "Highlighter")
            return result

        try:
            doc = fitz.open(input_path)
        except Exception as exc:
            result.error = f"Impossible d'ouvrir le PDF : {exc}"
            self.logger.error(f"Open failed: {exc}", "Highlighter")
            return result

        try:
            self._highlight_loop(
                doc,
                words,
                result,
                progress_callback=progress_callback,
                is_cancelled=is_cancelled,
            )
            doc.save(output_path)
            result.success = True
            self.logger.success(
                f"{result.total_highlights} surlignage(s) sur {result.pages_modified} page(s)",
                "Highlighter",
            )
        except Exception as exc:
            result.error = f"Erreur de surlignage : {exc}"
            self.logger.error(f"Highlight failed: {exc}", "Highlighter")
        finally:
            doc.close()

        return result

    # ------------------------------------------------------------------
    # Helpers (private)
    # ------------------------------------------------------------------
    def _highlight_loop(
        self,
        doc: Any,
        words: list[HighlightWord],
        result: HighlightResult,
        *,
        progress_callback: Callable[[float, str], None] | None,
        is_cancelled: Callable[[], bool] | None,
    ) -> None:
        """Iterate pages and aggregate per-page results. cc<=6."""
        words_found: dict[str, int] = {w.word: 0 for w in words}
        pages_modified: set[int] = set()
        total_highlights = 0
        total_pages = doc.page_count

        for page_num in range(total_pages):
            if is_cancelled and is_cancelled():
                break
            if progress_callback:
                progress_callback(
                    (page_num + 1) / total_pages * 100,
                    f"Page {page_num + 1}/{total_pages}",
                )
            page_modified, page_total = self._highlight_one_page(
                doc[page_num],
                words,
                words_found,
            )
            total_highlights += page_total
            if page_modified:
                pages_modified.add(page_num)

        result.words_found = words_found
        result.total_highlights = total_highlights
        result.pages_modified = len(pages_modified)

    def _highlight_one_page(
        self, page: Any, words: list[HighlightWord], words_found: dict[str, int]
    ) -> tuple[bool, int]:
        """Apply every word's matching mode to ``page``; return modification flag + count.

        Mutates ``words_found`` in place (per-word counters across pages).
        """
        page_words_cache: list[Any] | None = None
        page_modified = False
        page_total = 0
        for hw in words:
            rects = self._find_match_rects(page, hw, page_words_cache)
            if hw.whole_word and page_words_cache is None:
                page_words_cache = page.get_text("words")
            if not rects:
                continue
            applied = self._apply_highlights(page, rects, hw.color)
            if applied <= 0:
                continue
            words_found[hw.word] += applied
            page_total += applied
            page_modified = True
        return page_modified, page_total

    def _find_match_rects(self, page: Any, hw: HighlightWord, page_words_cache: list[Any] | None) -> list[Any]:
        """Dispatch on ``hw.whole_word`` to the appropriate matcher."""
        if hw.whole_word:
            cache = page_words_cache if page_words_cache is not None else page.get_text("words")
            return self._match_whole_word(cache, hw.word, hw.case_sensitive)
        return self._match_substring(page, hw.word, hw.case_sensitive)

    @staticmethod
    def _match_whole_word(page_words: list[Any], query: str, case_sensitive: bool) -> list[Any]:
        """Word-boundary matching using PyMuPDF's word layout. cc<=3."""
        target = query if case_sensitive else query.lower()
        rects: list[Any] = []
        for word_tuple in page_words:
            # Tuple shape: (x0, y0, x1, y1, text, block, line, word)
            x0, y0, x1, y1, word_text, *_ = word_tuple
            stripped = _PUNCT_STRIP_RE.sub("", word_text)
            cmp_val = stripped if case_sensitive else stripped.lower()
            if cmp_val == target:
                rects.append(fitz.Rect(x0, y0, x1, y1))
        return rects

    @staticmethod
    def _match_substring(page: Any, query: str, case_sensitive: bool) -> list[Any]:
        """Substring matching via ``page.search_for``. cc<=3."""
        quads = page.search_for(query, quads=True)
        if not case_sensitive:
            return list(quads)
        # Post-filter: re-extract text under each quad and drop those
        # whose actual text casing differs from the query.
        filtered: list[Any] = []
        for q in quads:
            rect = q.rect if hasattr(q, "rect") else q
            actual = page.get_textbox(rect) or ""
            if query in actual:
                filtered.append(q)
        return filtered

    def _apply_highlights(self, page: Any, rects: list[Any], color_name: str) -> int:
        """Add highlight annotations on ``rects`` and return the count.

        Per-rect failures are logged + skipped (don't tank the whole page).
        """
        rgb = self.hex_to_rgb(self.get_color_by_name(color_name))
        applied = 0
        for rect in rects:
            try:
                annot = page.add_highlight_annot(rect)
                annot.set_colors(stroke=rgb)
                annot.set_opacity(0.5)
                annot.update()
                applied += 1
            except Exception as exc:
                self.logger.warning(
                    f"Surlignage ignoré sur un rectangle : {exc}",
                    "Highlighter",
                )
        return applied

    def highlight_from_list(
        self,
        input_path: str,
        output_path: str,
        words_colors: list[tuple[str, str]],
        case_sensitive: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> HighlightResult:
        """Highlight words from a list of (word, color) tuples."""
        words = [HighlightWord(word=word, color=color, case_sensitive=case_sensitive) for word, color in words_colors]
        return self.highlight_words(input_path, output_path, words, progress_callback, is_cancelled)

    def highlight_batch(
        self,
        input_files: list[str],
        output_dir: str,
        words: list[HighlightWord],
        suffix: str = "_highlighted",
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> list[HighlightResult]:
        """Highlight words in multiple PDFs."""
        results = []
        total = len(input_files)

        for i, input_path in enumerate(input_files):
            if is_cancelled and is_cancelled():
                break

            if progress_callback:
                progress_callback(i / total * 100, f"Processing {Path(input_path).name}")

            # Generate output path
            output_path = FileUtils.get_output_path(input_path, suffix, output_dir)

            result = self.highlight_words(input_path, output_path, words)
            results.append(result)

        return results

    def highlight_with_patterns(
        self,
        input_path: str,
        output_path: str,
        patterns: dict[str, str],
        use_regex: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> HighlightResult:
        """Highlight text matching ``patterns`` (literal words or regex).

        ``patterns`` is a ``{pattern: color}`` mapping.  When ``use_regex``
        is True, each pattern is compiled with :data:`re.IGNORECASE` and
        matched against the per-page text, then the matched substring is
        located on the page via PyMuPDF's ``search_for``.
        """
        result = HighlightResult(success=False, input_path=input_path, output_path=output_path)
        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF requis pour le surlignage"
            return result

        try:
            doc = fitz.open(input_path)
        except Exception as exc:
            result.error = f"Impossible d'ouvrir le PDF : {exc}"
            self.logger.error(f"Open failed: {exc}", "Highlighter")
            return result

        try:
            self._patterns_loop(
                doc,
                patterns,
                use_regex,
                result,
                progress_callback=progress_callback,
                is_cancelled=is_cancelled,
            )
            doc.save(output_path)
            result.success = True
        except Exception as exc:
            result.error = f"Erreur de surlignage : {exc}"
            self.logger.error(f"Pattern highlight failed: {exc}", "Highlighter")
        finally:
            doc.close()

        return result

    def _patterns_loop(
        self,
        doc: Any,
        patterns: dict[str, str],
        use_regex: bool,
        result: HighlightResult,
        *,
        progress_callback: Callable[[float, str], None] | None,
        is_cancelled: Callable[[], bool] | None,
    ) -> None:
        """Page loop driver for ``highlight_with_patterns``. cc<=4."""
        patterns_found: dict[str, int] = {p: 0 for p in patterns}
        pages_modified: set[int] = set()
        total_highlights = 0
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
            page_modified = False
            for pattern, color in patterns.items():
                rects = self._find_pattern_rects(page, pattern, use_regex)
                if not rects:
                    continue
                applied = self._apply_highlights(page, rects, color)
                if applied > 0:
                    patterns_found[pattern] += applied
                    total_highlights += applied
                    page_modified = True
            if page_modified:
                pages_modified.add(page_num)

        result.words_found = patterns_found
        result.total_highlights = total_highlights
        result.pages_modified = len(pages_modified)

    @staticmethod
    def _find_pattern_rects(page: Any, pattern: str, use_regex: bool) -> list[Any]:
        """Find every rectangle matching ``pattern`` on ``page``."""
        if not use_regex:
            return list(page.search_for(pattern, quads=True))
        rects: list[Any] = []
        page_text = page.get_text()
        for match in re.finditer(pattern, page_text, re.IGNORECASE):
            rects.extend(page.search_for(match.group(), quads=True))
        return rects

    def remove_highlights(self, input_path: str, output_path: str, pages: list[int] | None = None) -> bool:
        """Remove every highlight annotation from ``input_path``."""
        if not FITZ_AVAILABLE:
            return False

        try:
            doc = fitz.open(input_path)
        except Exception as exc:
            self.logger.error(f"Impossible d'ouvrir le PDF : {exc}", "Highlighter")
            return False

        try:
            page_range = pages if pages else range(doc.page_count)
            for page_num in page_range:
                if not (0 <= page_num < doc.page_count):
                    continue
                page = doc[page_num]
                annots_to_remove = [a for a in page.annots() if a.type[0] == 8]
                for annot in reversed(annots_to_remove):
                    page.delete_annot(annot)
            doc.save(output_path)
            self.logger.success("Surlignages retirés du PDF", "Highlighter")
            return True
        except Exception as exc:
            self.logger.error(f"Échec du retrait des surlignages : {exc}", "Highlighter")
            return False
        finally:
            doc.close()

    def get_highlight_summary(self, input_path: str) -> dict[str, Any]:
        """Return aggregate stats on the highlights present in ``input_path``."""
        summary: dict[str, Any] = {
            "total_highlights": 0,
            "pages_with_highlights": 0,
            "colors_used": {},
            "by_page": {},
        }
        if not FITZ_AVAILABLE:
            return summary

        try:
            doc = fitz.open(input_path)
        except Exception as exc:
            self.logger.error(f"Impossible d'ouvrir le PDF : {exc}", "Highlighter")
            return summary

        try:
            for page_num in range(doc.page_count):
                page_highlights = self._summarize_page_highlights(doc[page_num], summary)
                if page_highlights > 0:
                    summary["by_page"][page_num + 1] = page_highlights
                    summary["total_highlights"] += page_highlights
                    summary["pages_with_highlights"] += 1
        except Exception as exc:
            self.logger.error(f"Échec du résumé des surlignages : {exc}", "Highlighter")
        finally:
            doc.close()

        return summary

    @staticmethod
    def _summarize_page_highlights(page: Any, summary: dict[str, Any]) -> int:
        """Increment ``summary['colors_used']`` and return the count for ``page``."""
        page_highlights = 0
        for annot in page.annots():
            if annot.type[0] != 8:  # not a highlight
                continue
            page_highlights += 1
            colors = annot.colors
            if colors and colors.get("stroke"):
                stroke = colors["stroke"]
                color_hex = f"#{int(stroke[0] * 255):02x}{int(stroke[1] * 255):02x}{int(stroke[2] * 255):02x}"
                summary["colors_used"][color_hex] = summary["colors_used"].get(color_hex, 0) + 1
        return page_highlights

    @staticmethod
    def get_available_colors() -> dict[str, str]:
        """Get available color palette."""
        return COLOR_PALETTES.copy()

    # ============================================================
    # ===== Audit Lot — Phase 5 (H1/H2/H5/H6/H9/H10) =============
    # ============================================================

    def _apply_annotation(
        self,
        page: Any,
        rects: list[Any],
        color: str,
        style: str = "highlight",
        opacity: float = 0.5,
        comment: str | None = None,
        author: str | None = None,
    ) -> int:
        """H5 + H6 — Applique une annotation textuelle de style configurable.

        Args:
            style: ``"highlight"`` | ``"underline"`` | ``"strikeout"``
                | ``"squiggly"``.
            comment: si fourni, attache un popup texte a chaque rect.
        """
        rgb = self.hex_to_rgb(self.get_color_by_name(color))
        applied = 0
        for rect in rects:
            try:
                if style == "underline":
                    annot = page.add_underline_annot(rect)
                elif style == "strikeout":
                    annot = page.add_strikeout_annot(rect)
                elif style == "squiggly":
                    annot = page.add_squiggly_annot(rect)
                else:  # highlight
                    annot = page.add_highlight_annot(rect)
                annot.set_colors(stroke=rgb)
                annot.set_opacity(opacity)
                if comment:
                    annot.set_info(content=comment, title=author or "PDFToolsPro")
                annot.update()
                applied += 1
            except Exception as exc:  # noqa: BLE001
                self.logger.warning(f"Annotation ignoree: {exc}", "Highlighter")
        return applied

    def _render_comment(self, template: str, word: str, page_num: int) -> str:
        """Resout les variables ``{word}``, ``{page}``, ``{date}``, ``{user}``."""
        import os
        from datetime import datetime

        return (
            template.replace("{word}", word)
            .replace("{page}", str(page_num + 1))
            .replace("{date}", datetime.now().strftime("%Y-%m-%d"))
            .replace("{user}", os.environ.get("USERNAME") or os.environ.get("USER") or "user")
        )

    def highlight_with_profile(
        self,
        input_path: str,
        output_path: str,
        profile: Any,  # HighlightProfile, type evite import circulaire
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> HighlightResult:
        """H1 — Surligne en utilisant un profil multi-listes.

        Le profil convertit en liste plate de HighlightWord et
        delegue a ``highlight_words()``.
        """
        words = profile.to_words()
        result = self.highlight_words(
            input_path, output_path, words,
            progress_callback=progress_callback, is_cancelled=is_cancelled,
        )
        result.error = result.error or ""
        return result

    def highlight_with_entities(
        self,
        input_path: str,
        output_path: str,
        categories: list[str] | None = None,
        colors: dict[str, str] | None = None,
        use_spacy: bool = False,
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> HighlightResult:
        """H4 — Surligne automatiquement les entites nommees detectees.

        Args:
            categories: ``["EMAIL", "DATE", ...]`` (None = toutes).
            colors: surcharge couleurs par categorie.
            use_spacy: ajoute PER/LOC/ORG si spaCy + modele installe.
        """
        from . import ner

        result = HighlightResult(success=False, input_path=input_path, output_path=output_path)
        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF requis"
            return result

        colors = {**ner.DEFAULT_ENTITY_COLORS, **(colors or {})}

        doc = fitz.open(input_path)
        try:
            total = doc.page_count
            for i, page in enumerate(doc):
                if is_cancelled and is_cancelled():
                    result.error = "cancelled"
                    return result
                if progress_callback:
                    progress_callback(i / total * 100, f"NER page {i + 1}/{total}")
                text = page.get_text()
                entities = ner.extract_entities_regex(text, categories=categories)
                if use_spacy:
                    try:
                        entities.extend(ner.extract_entities_spacy(text, categories=categories))
                    except RuntimeError as e:
                        self.logger.warning(f"spaCy indisponible: {e}", "Highlighter")
                page_modified = False
                for ent in entities:
                    color = colors.get(ent.label, "#FFFF00")
                    rects = page.search_for(ent.text)
                    n = self._apply_annotation(page, rects, color, style="highlight")
                    if n:
                        result.total_highlights += n
                        result.words_found[ent.label] = result.words_found.get(ent.label, 0) + n
                        page_modified = True
                if page_modified:
                    result.pages_modified += 1
            doc.save(output_path, garbage=3, deflate=True)
            result.success = True
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"NER highlight failed: {e}", "Highlighter")
        finally:
            doc.close()
        return result

    def highlight_named_groups(
        self,
        input_path: str,
        output_path: str,
        pattern: str,
        group_colors: dict[str, str],
        progress_callback: Callable[[float, str], None] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> HighlightResult:
        """H10 — Surligne chaque groupe nomme d'une regex avec sa couleur.

        Example::

            pattern = r"(?P<date>\\d{4}-\\d{2}-\\d{2}).*?(?P<amount>\\d+€)"
            group_colors = {"date": "#FFFF00", "amount": "#FF6B6B"}
        """
        import re

        result = HighlightResult(success=False, input_path=input_path, output_path=output_path)
        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF requis"
            return result

        try:
            regex = re.compile(pattern, re.MULTILINE | re.IGNORECASE)
        except re.error as e:
            result.error = f"Regex invalide: {e}"
            return result

        doc = fitz.open(input_path)
        try:
            total = doc.page_count
            for i, page in enumerate(doc):
                if is_cancelled and is_cancelled():
                    result.error = "cancelled"
                    return result
                if progress_callback:
                    progress_callback(i / total * 100, f"Page {i + 1}/{total}")
                text = page.get_text()
                page_modified = False
                for m in regex.finditer(text):
                    for name, value in m.groupdict().items():
                        if value is None:
                            continue
                        color = group_colors.get(name, "#FFFF00")
                        rects = page.search_for(value)
                        n = self._apply_annotation(page, rects, color, style="highlight")
                        if n:
                            result.total_highlights += n
                            result.words_found[name] = result.words_found.get(name, 0) + n
                            page_modified = True
                if page_modified:
                    result.pages_modified += 1
            doc.save(output_path, garbage=3, deflate=True)
            result.success = True
        except Exception as e:  # noqa: BLE001
            result.error = str(e)
            self.logger.error(f"Named groups highlight failed: {e}", "Highlighter")
        finally:
            doc.close()
        return result

    def export_occurrences(
        self,
        result: HighlightResult,
        output_path: str,
        context_chars: int = 40,
    ) -> bool:
        """H9 — Exporte la liste des occurrences trouvees vers Excel.

        Necessite que :meth:`highlight_words` ait peuple
        ``result.occurrences`` (capture optionnelle via H9).
        """
        try:
            from openpyxl import Workbook
            from openpyxl.styles import PatternFill

            wb = Workbook()
            ws = wb.active
            ws.title = "Occurrences"
            ws.append(
                ["Fichier", "Page", "Mot", "Couleur", "Categorie", "Contexte avant", "Contexte apres"]
            )
            for occ in result.occurrences:
                ws.append([
                    result.input_path,
                    occ.page,
                    occ.word,
                    occ.color,
                    occ.category or "",
                    (occ.context_before or "")[-context_chars:],
                    (occ.context_after or "")[:context_chars],
                ])
                # Colorer la cellule "Couleur" selon le hex
                try:
                    hex_val = (occ.color or "#FFFFFF").lstrip("#").upper()
                    if len(hex_val) == 6:
                        ws.cell(row=ws.max_row, column=4).fill = PatternFill("solid", fgColor=hex_val)
                except Exception:  # noqa: BLE001
                    pass
            wb.save(output_path)
            self.logger.success(f"Occurrences exportees: {output_path}", "Highlighter")
            return True
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"Export occurrences failed: {e}", "Highlighter")
            return False


# ============================================================
# Helpers H2 — Import depuis Excel/CSV (module-level)
# ============================================================


def load_words_from_xlsx(path: str) -> list[HighlightWord]:
    """H2 — Charge une liste de mots depuis un fichier Excel/CSV.

    Colonnes attendues (auto-detectees, lowercase) :
        ``word`` (obligatoire), ``color``, ``category``,
        ``case_sensitive``, ``whole_word``, ``style``, ``match_mode``,
        ``comment_template``.

    Si ``category`` est present avec >1 valeur distincte, le caller
    peut convertir en profil H1 via ``words_to_profile()``.
    """
    import pandas as pd

    path_lower = path.lower()
    if path_lower.endswith(".csv"):
        df = pd.read_csv(path, encoding="utf-8")
    else:
        df = pd.read_excel(path)

    df.columns = [str(c).lower().strip() for c in df.columns]
    if "word" not in df.columns:
        # Fallback : 1re colonne = word
        df = df.rename(columns={df.columns[0]: "word"})

    out: list[HighlightWord] = []
    for _, row in df.iterrows():
        word = str(row.get("word", "")).strip()
        if not word or word.lower() == "nan":
            continue
        out.append(
            HighlightWord(
                word=word,
                color=str(row.get("color", "#FFFF00")) if row.get("color") else "#FFFF00",
                case_sensitive=_truthy(row.get("case_sensitive", False)),
                whole_word=_truthy(row.get("whole_word", True)),
                style=str(row.get("style", "highlight")) if row.get("style") else "highlight",
                match_mode=str(row.get("match_mode", "exact")) if row.get("match_mode") else "exact",
                comment_template=(
                    str(row.get("comment_template"))
                    if row.get("comment_template") and str(row.get("comment_template")).lower() != "nan"
                    else None
                ),
                category=(
                    str(row.get("category"))
                    if row.get("category") and str(row.get("category")).lower() != "nan"
                    else None
                ),
            )
        )
    return out


def _truthy(value: Any) -> bool:
    """Convertit un booleen Excel laxiste."""
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    return s in {"true", "1", "yes", "oui", "x", "vrai"}
