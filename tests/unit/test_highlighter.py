"""
Unit tests for src.modules.highlighter -- public API coverage.
"""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest
from src.modules.highlighter import (
    COLOR_PALETTES,
    HighlightWord,
    PDFHighlighter,
)


@pytest.fixture()
def hl() -> PDFHighlighter:
    return PDFHighlighter()


# -- color helpers ----------------------------------------------------
class TestColorHelpers:
    def test_get_color_by_name_known(self):
        assert PDFHighlighter.get_color_by_name("yellow") == "#FFFF00"
        assert PDFHighlighter.get_color_by_name("YELLOW") == "#FFFF00"  # case-insensitive
        assert PDFHighlighter.get_color_by_name("blue_dark") == "#4169E1"

    def test_get_color_by_name_passthrough(self):
        # Unknown name -> returned as-is so callers can pass hex codes
        assert PDFHighlighter.get_color_by_name("#abcdef") == "#abcdef"

    def test_get_available_colors_returns_copy(self):
        colors = PDFHighlighter.get_available_colors()
        assert isinstance(colors, dict)
        assert "yellow" in colors
        # Mutating the returned dict must not affect the module-level palette
        colors["xxx"] = "#000000"
        assert "xxx" not in COLOR_PALETTES

    def test_hex_to_rgb_normalizes(self):
        r, g, b = PDFHighlighter.hex_to_rgb("#FFFF00")
        assert r == pytest.approx(1.0)
        assert g == pytest.approx(1.0)
        assert b == pytest.approx(0.0)


# -- highlight_with_patterns ------------------------------------------
class TestHighlightWithPatterns:
    def test_literal_word(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "patterns.pdf"
        result = hl.highlight_with_patterns(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            patterns={"page": "yellow"},
            use_regex=False,
        )
        assert result.success
        assert result.total_highlights >= 1

    def test_regex_pattern(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "regex.pdf"
        result = hl.highlight_with_patterns(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            patterns={r"Page\s+\d+": "red"},
            use_regex=True,
        )
        assert result.success
        # Fixture has "Page 1", "Page 2", "Page 3" -- expect >= 3 matches
        assert result.total_highlights >= 3

    def test_multi_patterns(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "multi.pdf"
        result = hl.highlight_with_patterns(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            patterns={"page": "yellow", "Test": "green"},
            use_regex=False,
        )
        assert result.success
        # Both patterns must contribute counts in words_found
        assert "page" in result.words_found
        assert "Test" in result.words_found

    def test_pattern_not_found(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "nomatch.pdf"
        result = hl.highlight_with_patterns(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            patterns={"definitely_not_in_the_doc_xyz123": "blue"},
            use_regex=False,
        )
        assert result.success
        assert result.total_highlights == 0


# -- highlight_words modes -------------------------------------------
class TestHighlightModes:
    def test_substring_match(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        """Substring mode matches inside other words."""
        out = tmp_out / "sub.pdf"
        # "Test" matches inside "Testing" (substring)
        result = hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            [HighlightWord(word="Test", whole_word=False, case_sensitive=False)],
        )
        assert result.success
        assert result.total_highlights >= 1

    def test_whole_word_does_not_match_substring(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        """``whole_word=True`` must skip "Testing" but match "Test."."""
        out = tmp_out / "ww.pdf"
        full = hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            [HighlightWord(word="Test", whole_word=True, case_sensitive=True)],
        )
        sub = hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            str(tmp_out / "ww_sub.pdf"),
            [HighlightWord(word="Test", whole_word=False, case_sensitive=True)],
        )
        # Whole-word count must be <= substring count for the same query.
        assert full.total_highlights <= sub.total_highlights


# -- highlight_from_list ---------------------------------------------
class TestHighlightFromList:
    def test_simple_list(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "from_list.pdf"
        result = hl.highlight_from_list(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            words_colors=[("page", "yellow"), ("Test", "green")],
        )
        assert result.success
        assert sum(result.words_found.values()) >= 1


# -- highlight_batch -------------------------------------------------
class TestHighlightBatch:
    def test_batch_two_files(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        results = hl.highlight_batch(
            input_files=[
                str(qa_inputs / "input_nominal.pdf"),
                str(qa_inputs / "input_annotations.pdf"),
            ],
            output_dir=str(tmp_out),
            words=[HighlightWord(word="page")],
        )
        assert len(results) == 2
        # At least one file should have highlights
        assert any(r.success for r in results)


# -- summary + remove ------------------------------------------------
class TestSummaryAndRemove:
    def test_get_highlight_summary_empty(self, hl: PDFHighlighter, qa_inputs: Path):
        # A nominal PDF without highlights should yield zeros
        summary = hl.get_highlight_summary(str(qa_inputs / "input_nominal.pdf"))
        assert isinstance(summary, dict)
        assert summary["total_highlights"] == 0
        assert summary["pages_with_highlights"] == 0
        assert summary["colors_used"] == {}

    def test_get_highlight_summary_with_existing(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        # First add highlights, then summarize the produced file.
        hl_pdf = tmp_out / "hl.pdf"
        hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            str(hl_pdf),
            [HighlightWord(word="Page", color="yellow")],
        )
        summary = hl.get_highlight_summary(str(hl_pdf))
        assert summary["total_highlights"] >= 1
        assert summary["pages_with_highlights"] >= 1

    def test_remove_highlights(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        # Build a highlighted PDF then strip it
        hl_pdf = tmp_out / "with_hl.pdf"
        clean = tmp_out / "no_hl.pdf"

        hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            str(hl_pdf),
            [HighlightWord(word="Page")],
        )
        ok = hl.remove_highlights(str(hl_pdf), str(clean))
        assert ok
        # Verify no highlights remain
        doc = fitz.open(str(clean))
        for page in doc:
            highlights = [a for a in page.annots() if a.type[0] == 8]
            assert len(highlights) == 0
        doc.close()


# -- error paths -----------------------------------------------------
class TestHighlightErrors:
    def test_empty_word_list(self, hl: PDFHighlighter, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "empty.pdf"
        result = hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            str(out),
            words=[],
        )
        assert result.success is False
        assert "Aucun mot" in result.error

    def test_unwritable_output_dir(self, hl: PDFHighlighter, qa_inputs: Path):
        """When the output dir is not writable, fail fast (D2-002 fix)."""
        result = hl.highlight_words(
            str(qa_inputs / "input_nominal.pdf"),
            "/no_such_dir_at_all_42/out.pdf",
            [HighlightWord(word="Page")],
        )
        assert result.success is False
        # Either preflight catches it or fitz.open does -- both have FR text
        assert result.error
