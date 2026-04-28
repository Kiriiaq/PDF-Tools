"""
PDF Highlighter Module - Highlight words/expressions in PDFs.
Consolidated from PDF Highlight Comment functionality.
"""

import os
from typing import Optional, List, Dict, Any, Callable, Tuple
from dataclasses import dataclass, field
from pathlib import Path

try:
    import fitz
    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False

from ..core.logger import get_logger
from ..utils.file_utils import FileUtils


# Predefined color palettes
COLOR_PALETTES = {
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
    "cyan_light": "#E0FFFF"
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
    """
    word: str
    color: str = "#FFFF00"
    case_sensitive: bool = False
    whole_word: bool = False


@dataclass
class HighlightResult:
    """Result of highlight operation."""
    success: bool
    input_path: str
    output_path: str = ""
    words_found: Dict[str, int] = field(default_factory=dict)
    total_highlights: int = 0
    pages_modified: int = 0
    error: str = ""


class PDFHighlighter:
    """PDF word highlighter module."""

    def __init__(self):
        """Initialize highlighter."""
        self.logger = get_logger()

        if not FITZ_AVAILABLE:
            self.logger.error("PyMuPDF (fitz) is required for highlighting", "Highlighter")

    @staticmethod
    def hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
        """Convert hex color to RGB tuple (0-1 range)."""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255
        g = int(hex_color[2:4], 16) / 255
        b = int(hex_color[4:6], 16) / 255
        return (r, g, b)

    @staticmethod
    def get_color_by_name(name: str) -> str:
        """Get hex color by name from palette."""
        return COLOR_PALETTES.get(name.lower(), name)

    def highlight_words(self, input_path: str, output_path: str,
                         words: List[HighlightWord],
                         progress_callback: Optional[Callable[[float, str], None]] = None,
                         is_cancelled: Optional[Callable[[], bool]] = None) -> HighlightResult:
        """Highlight specified words in PDF."""
        result = HighlightResult(
            success=False,
            input_path=input_path,
            output_path=output_path
        )

        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF required"
            return result

        if not words:
            result.error = "No words specified"
            return result

        try:
            import re
            doc = fitz.open(input_path)
            total_pages = doc.page_count
            words_found = {w.word: 0 for w in words}
            total_highlights = 0
            pages_modified = set()

            for page_num in range(total_pages):
                if is_cancelled and is_cancelled():
                    break

                if progress_callback:
                    progress_callback(
                        (page_num + 1) / total_pages * 100,
                        f"Processing page {page_num + 1}/{total_pages}"
                    )

                page = doc[page_num]
                page_modified = False

                # Enumerate word rectangles once per page (only needed for
                # whole-word mode, but the call is cheap enough to amortize).
                page_words_cache = None

                for highlight_word in words:
                    text_instances: List = []

                    if highlight_word.whole_word:
                        # TRUE word-boundary matching: enumerate every word
                        # rectangle via PyMuPDF's word layout and compare after
                        # stripping leading/trailing punctuation, so "Test." on
                        # the page still matches the query "Test".
                        if page_words_cache is None:
                            page_words_cache = page.get_text("words")
                        target = highlight_word.word
                        target_cmp = target if highlight_word.case_sensitive else target.lower()
                        for word_tuple in page_words_cache:
                            # Tuple shape: (x0, y0, x1, y1, text, block, line, word)
                            x0, y0, x1, y1, word_text, *_ = word_tuple
                            stripped = re.sub(r"^\W+|\W+$", "", word_text, flags=re.UNICODE)
                            cmp_val = stripped if highlight_word.case_sensitive else stripped.lower()
                            if cmp_val == target_cmp:
                                text_instances.append(fitz.Rect(x0, y0, x1, y1))
                    else:
                        # Substring search (matches "running" inside "runnings")
                        # PyMuPDF's search_for is case-insensitive by default.
                        quads = page.search_for(highlight_word.word, quads=True)
                        if highlight_word.case_sensitive:
                            # Post-filter: re-extract the text under each quad
                            # and drop rectangles whose text casing differs.
                            filtered = []
                            for q in quads:
                                rect = q.rect if hasattr(q, "rect") else q
                                actual = page.get_textbox(rect) or ""
                                if highlight_word.word in actual:
                                    filtered.append(q)
                            text_instances = filtered
                        else:
                            text_instances = list(quads)

                    if not text_instances:
                        continue

                    # Apply highlights
                    color = self.hex_to_rgb(self.get_color_by_name(highlight_word.color))

                    for quad in text_instances:
                        try:
                            annot = page.add_highlight_annot(quad)
                            annot.set_colors(stroke=color)
                            annot.set_opacity(0.5)
                            annot.update()

                            words_found[highlight_word.word] += 1
                            total_highlights += 1
                            page_modified = True

                        except Exception as e:
                            self.logger.warning(f"Failed to highlight: {e}", "Highlighter")

                if page_modified:
                    pages_modified.add(page_num)

            # Save the document
            doc.save(output_path)
            doc.close()

            result.success = True
            result.words_found = words_found
            result.total_highlights = total_highlights
            result.pages_modified = len(pages_modified)

            self.logger.success(
                f"Highlighted {total_highlights} instances across {len(pages_modified)} pages",
                "Highlighter"
            )

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Failed to highlight PDF: {e}", "Highlighter")

        return result

    def highlight_from_list(self, input_path: str, output_path: str,
                             words_colors: List[Tuple[str, str]],
                             case_sensitive: bool = False,
                             progress_callback: Optional[Callable[[float, str], None]] = None,
                             is_cancelled: Optional[Callable[[], bool]] = None) -> HighlightResult:
        """Highlight words from a list of (word, color) tuples."""
        words = [
            HighlightWord(word=word, color=color, case_sensitive=case_sensitive)
            for word, color in words_colors
        ]
        return self.highlight_words(input_path, output_path, words,
                                   progress_callback, is_cancelled)

    def highlight_batch(self, input_files: List[str],
                         output_dir: str,
                         words: List[HighlightWord],
                         suffix: str = "_highlighted",
                         progress_callback: Optional[Callable[[float, str], None]] = None,
                         is_cancelled: Optional[Callable[[], bool]] = None) -> List[HighlightResult]:
        """Highlight words in multiple PDFs."""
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

            # Generate output path
            output_path = FileUtils.get_output_path(input_path, suffix, output_dir)

            result = self.highlight_words(input_path, output_path, words)
            results.append(result)

        return results

    def highlight_with_patterns(self, input_path: str, output_path: str,
                                 patterns: Dict[str, str],
                                 use_regex: bool = False,
                                 progress_callback: Optional[Callable[[float, str], None]] = None,
                                 is_cancelled: Optional[Callable[[], bool]] = None) -> HighlightResult:
        """Highlight text matching patterns (words or regex)."""
        result = HighlightResult(
            success=False,
            input_path=input_path,
            output_path=output_path
        )

        if not FITZ_AVAILABLE:
            result.error = "PyMuPDF required"
            return result

        try:
            import re
            doc = fitz.open(input_path)
            total_pages = doc.page_count
            patterns_found = {p: 0 for p in patterns.keys()}
            total_highlights = 0
            pages_modified = set()

            for page_num in range(total_pages):
                if is_cancelled and is_cancelled():
                    break

                if progress_callback:
                    progress_callback(
                        (page_num + 1) / total_pages * 100,
                        f"Processing page {page_num + 1}/{total_pages}"
                    )

                page = doc[page_num]
                page_text = page.get_text()
                page_modified = False

                for pattern, color in patterns.items():
                    if use_regex:
                        # Find all regex matches
                        matches = list(re.finditer(pattern, page_text, re.IGNORECASE))
                        for match in matches:
                            match_text = match.group()
                            quads = page.search_for(match_text, quads=True)

                            for quad in quads:
                                try:
                                    rgb = self.hex_to_rgb(self.get_color_by_name(color))
                                    annot = page.add_highlight_annot(quad)
                                    annot.set_colors(stroke=rgb)
                                    annot.set_opacity(0.5)
                                    annot.update()

                                    patterns_found[pattern] += 1
                                    total_highlights += 1
                                    page_modified = True
                                except Exception:
                                    pass
                    else:
                        # Simple word search
                        quads = page.search_for(pattern, quads=True)

                        for quad in quads:
                            try:
                                rgb = self.hex_to_rgb(self.get_color_by_name(color))
                                annot = page.add_highlight_annot(quad)
                                annot.set_colors(stroke=rgb)
                                annot.set_opacity(0.5)
                                annot.update()

                                patterns_found[pattern] += 1
                                total_highlights += 1
                                page_modified = True
                            except Exception:
                                pass

                if page_modified:
                    pages_modified.add(page_num)

            doc.save(output_path)
            doc.close()

            result.success = True
            result.words_found = patterns_found
            result.total_highlights = total_highlights
            result.pages_modified = len(pages_modified)

        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Failed to highlight patterns: {e}", "Highlighter")

        return result

    def remove_highlights(self, input_path: str, output_path: str,
                           pages: Optional[List[int]] = None) -> bool:
        """Remove all highlight annotations from PDF."""
        if not FITZ_AVAILABLE:
            return False

        try:
            doc = fitz.open(input_path)
            page_range = pages if pages else range(doc.page_count)

            for page_num in page_range:
                if not (0 <= page_num < doc.page_count):
                    continue

                page = doc[page_num]

                # Find highlight annotations
                annots_to_remove = []
                for annot in page.annots():
                    if annot.type[0] == 8:  # Highlight type
                        annots_to_remove.append(annot)

                # Remove in reverse order
                for annot in reversed(annots_to_remove):
                    page.delete_annot(annot)

            doc.save(output_path)
            doc.close()

            self.logger.success("Removed highlights from PDF", "Highlighter")
            return True

        except Exception as e:
            self.logger.error(f"Failed to remove highlights: {e}", "Highlighter")
            return False

    def get_highlight_summary(self, input_path: str) -> Dict[str, Any]:
        """Get summary of highlights in PDF."""
        summary = {
            "total_highlights": 0,
            "pages_with_highlights": 0,
            "colors_used": {},
            "by_page": {}
        }

        if not FITZ_AVAILABLE:
            return summary

        try:
            doc = fitz.open(input_path)

            for page_num in range(doc.page_count):
                page = doc[page_num]
                page_highlights = 0

                for annot in page.annots():
                    if annot.type[0] == 8:  # Highlight
                        page_highlights += 1

                        # Get color
                        colors = annot.colors
                        if colors and colors.get("stroke"):
                            color_hex = "#{:02x}{:02x}{:02x}".format(
                                int(colors["stroke"][0] * 255),
                                int(colors["stroke"][1] * 255),
                                int(colors["stroke"][2] * 255)
                            )
                            summary["colors_used"][color_hex] = \
                                summary["colors_used"].get(color_hex, 0) + 1

                if page_highlights > 0:
                    summary["by_page"][page_num + 1] = page_highlights
                    summary["total_highlights"] += page_highlights
                    summary["pages_with_highlights"] += 1

            doc.close()

        except Exception as e:
            self.logger.error(f"Failed to get highlight summary: {e}", "Highlighter")

        return summary

    @staticmethod
    def get_available_colors() -> Dict[str, str]:
        """Get available color palette."""
        return COLOR_PALETTES.copy()
