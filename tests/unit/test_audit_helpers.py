"""Tests unitaires des helpers purs de la branche feat/audit-implementations.

Couvre les modules livres dans les 7 phases d'audit, en se concentrant
sur les fonctions pures (sans I/O, sans dependances externes lourdes).

Les tests d'integration (OCR/CrossRef/PDF reels) sont volontairement
exclus -- ils necessitent des fixtures binaires et dependances
optionnelles qui ne doivent pas bloquer le CI.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest


# ============================================================
# R4 — render_template_conditional
# ============================================================


class TestTemplateConditional:
    """R4 : syntaxes {var?sep}, {?sep var}, {[var]}, {var|fallback}."""

    def setup_method(self):
        from src.modules.renamer import render_template_conditional

        self.render = render_template_conditional

    def test_standard_substitution(self):
        assert self.render("{a}-{b}", {"a": "x", "b": "y"}) == "x-y"

    def test_empty_var_renders_empty(self):
        assert self.render("{a}-{b}", {"a": "x", "b": ""}) == "x-"

    def test_suffix_conditional_keeps_separator(self):
        assert self.render("{a?-}{b}", {"a": "x", "b": "y"}) == "x-y"

    def test_suffix_conditional_drops_when_empty(self):
        assert self.render("{a?-}{b}", {"a": "", "b": "y"}) == "y"

    def test_prefix_conditional_drops_when_empty(self):
        assert self.render("{? - a}", {"a": ""}) == ""

    def test_bracket_conditional(self):
        assert self.render("{[YYYY]}", {"YYYY": "2026"}) == "[2026]"
        assert self.render("{[YYYY]}", {"YYYY": ""}) == ""

    def test_fallback_when_empty(self):
        assert self.render('{YYYY|"sans_date"}', {"YYYY": ""}) == "sans_date"

    def test_fallback_ignored_when_present(self):
        assert self.render('{YYYY|"sans_date"}', {"YYYY": "2026"}) == "2026"

    def test_complex_template_no_dangling_separators(self):
        # Le cas type "2024 -  - .pdf"
        out = self.render(
            "{YYYY?-}{A1?-}{T}",
            {"YYYY": "", "A1": "", "T": "Untitled"},
        )
        assert out == "Untitled"


# ============================================================
# E5 — AnnotationFilter
# ============================================================


class TestAnnotationFilter:
    def _make_annot(self, **kwargs):
        from src.modules.extractor import ExtractedAnnotation

        defaults = dict(
            page=1, type="Highlight", type_code=8,
            content="hello world", author="alice", subject="",
            created="2026-01-01 00:00:00", modified="2026-01-01 00:00:00",
            rect=(0, 0, 100, 20), color="#ffff00", opacity=1.0, flags=0,
            name="", popup_text="", reply_to="", irt_name="",
            border_width=0, border_style="", icon="", state="",
            state_model="", vertices="", line_ends="", quadpoints="",
            rich_text="",
        )
        defaults.update(kwargs)
        return ExtractedAnnotation(**defaults)

    def test_no_filter_accepts_all(self):
        from src.modules.extractor import AnnotationFilter

        f = AnnotationFilter()
        assert f.accepts(self._make_annot()) is True

    def test_author_filter(self):
        from src.modules.extractor import AnnotationFilter

        f = AnnotationFilter(authors={"alice"})
        assert f.accepts(self._make_annot(author="alice"))
        assert not f.accepts(self._make_annot(author="bob"))

    def test_pages_filter(self):
        from src.modules.extractor import AnnotationFilter

        f = AnnotationFilter(pages={1, 3, 5})
        assert f.accepts(self._make_annot(page=3))
        assert not f.accepts(self._make_annot(page=2))

    def test_content_regex(self):
        from src.modules.extractor import AnnotationFilter

        f = AnnotationFilter(content_regex=r"\bworld\b")
        assert f.accepts(self._make_annot(content="hello world"))
        assert not f.accepts(self._make_annot(content="goodbye"))

    def test_combined_filters_and_logic(self):
        from src.modules.extractor import AnnotationFilter

        f = AnnotationFilter(authors={"alice"}, types={"Highlight"})
        assert f.accepts(self._make_annot(author="alice", type="Highlight"))
        assert not f.accepts(self._make_annot(author="alice", type="Note"))
        assert not f.accepts(self._make_annot(author="bob", type="Highlight"))

    def test_color_normalization(self):
        from src.modules.extractor import AnnotationFilter

        f = AnnotationFilter(colors={"#FFFF00"})  # uppercase
        assert f.accepts(self._make_annot(color="#ffff00"))  # lowercase
        assert f.accepts(self._make_annot(color="#FFFF00"))


# ============================================================
# E3 — group_by_color
# ============================================================


class TestGroupByColor:
    def _make_annot(self, color):
        from src.modules.extractor import ExtractedAnnotation

        return ExtractedAnnotation(
            page=1, type="Highlight", type_code=8, content="", author="",
            subject="", created="", modified="", rect=(0, 0, 0, 0),
            color=color, opacity=1.0, flags=0, name="", popup_text="",
            reply_to="", irt_name="", border_width=0, border_style="",
            icon="", state="", state_model="", vertices="", line_ends="",
            quadpoints="", rich_text="",
        )

    def test_default_mapping(self):
        from src.modules.extractor import PDFExtractor

        annots = [
            self._make_annot("#ffff00"),  # Important
            self._make_annot("#90ee90"),  # Definition
            self._make_annot("#123456"),  # Inconnu -> Autre
        ]
        groups = PDFExtractor.group_by_color(annots)
        assert "Important" in groups
        assert "Definition" in groups
        assert "Autre" in groups
        assert len(groups["Important"]) == 1

    def test_custom_mapping_overrides(self):
        from src.modules.extractor import PDFExtractor

        annots = [self._make_annot("#FF0000")]
        groups = PDFExtractor.group_by_color(annots, {"#ff0000": "Erreur"})
        assert "Erreur" in groups
        assert len(groups["Erreur"]) == 1

    def test_normalize_color_strips_hash(self):
        from src.modules.extractor import PDFExtractor

        assert PDFExtractor._normalize_color("FFFF00") == "#ffff00"
        assert PDFExtractor._normalize_color("#FFFF00") == "#ffff00"
        # Avec alpha (RGBA hex) on enleve l'alpha
        assert PDFExtractor._normalize_color("#ffff00ff") == "#ffff00"


# ============================================================
# E9 — URI builders
# ============================================================


class TestUriBuilders:
    def test_pdftools_link(self, tmp_path):
        from src.modules.extractor import build_pdftools_link

        f = tmp_path / "doc.pdf"
        f.write_bytes(b"%PDF-1.4")
        link = build_pdftools_link(str(f), 5)
        assert link.startswith("pdftools://open?file=")
        assert "page=5" in link

    def test_file_link_uses_hash_page(self, tmp_path):
        from src.modules.extractor import build_file_link

        f = tmp_path / "doc.pdf"
        f.write_bytes(b"%PDF-1.4")
        link = build_file_link(str(f), 3)
        assert link.startswith("file:///")
        assert link.endswith("#page=3")


# ============================================================
# H3 — fuzzy_matching
# ============================================================


class TestFuzzyMatching:
    def test_exact_mode(self):
        from src.modules.fuzzy_matching import is_match

        assert is_match("hello", "hello", mode="exact")
        assert not is_match("Hello", "hello", mode="exact", case_sensitive=True)
        assert is_match("Hello", "hello", mode="exact")  # case insensitive default

    def test_accents_mode(self):
        from src.modules.fuzzy_matching import is_match

        assert is_match("evenement", "événement", mode="accents")
        assert is_match("francais", "FRANCAIS", mode="accents")
        assert not is_match("hello", "world", mode="accents")

    def test_levenshtein_typo(self):
        from src.modules.fuzzy_matching import is_match

        # 1 caractere inverse
        assert is_match("contart", "contrat", mode="levenshtein", max_distance=2)
        # Trop different
        assert not is_match("xyz", "contrat", mode="levenshtein", max_distance=2)

    def test_stem_fr_basic(self):
        from src.modules.fuzzy_matching import stem_fr

        # Suffixes verbaux retires
        assert stem_fr("mangeant") != "mangeant"
        # Stable sur deja-stems
        s = stem_fr("manger")
        assert isinstance(s, str)

    def test_pure_levenshtein_no_dep(self):
        from src.modules.fuzzy_matching import _pure_levenshtein

        assert _pure_levenshtein("", "abc") == 3
        assert _pure_levenshtein("abc", "abc") == 0
        assert _pure_levenshtein("abc", "axc") == 1


# ============================================================
# H4 — NER regex
# ============================================================


class TestNerRegex:
    def test_extract_emails(self):
        from src.modules.ner import extract_entities_regex

        text = "Contact: alice@example.com et bob.dupont@test.fr"
        ents = extract_entities_regex(text, categories=["EMAIL"])
        emails = [e.text for e in ents]
        assert "alice@example.com" in emails
        assert "bob.dupont@test.fr" in emails

    def test_extract_phones_fr(self):
        from src.modules.ner import extract_entities_regex

        text = "Tel: 01 23 45 67 89 ou +33 6 12 34 56 78"
        ents = extract_entities_regex(text, categories=["PHONE"])
        assert len(ents) >= 1

    def test_extract_iban(self):
        from src.modules.ner import extract_entities_regex

        text = "IBAN: FR76 3000 4012 3456 7890 1234 567"
        ents = extract_entities_regex(text, categories=["IBAN"])
        assert any("FR76" in e.text for e in ents)

    def test_extract_money(self):
        from src.modules.ner import extract_entities_regex

        text = "Montant : 1 234,56 EUR ou 1234.56 €"
        ents = extract_entities_regex(text, categories=["MONEY"])
        assert len(ents) >= 1

    def test_categories_filter(self):
        from src.modules.ner import extract_entities_regex

        text = "alice@x.com 50% 100€"
        only_percent = extract_entities_regex(text, categories=["PERCENT"])
        assert all(e.label == "PERCENT" for e in only_percent)

    def test_entities_sorted_by_position(self):
        from src.modules.ner import extract_entities_regex

        text = "first@x.com puis 100€ puis second@y.com"
        ents = extract_entities_regex(text)
        positions = [e.start for e in ents]
        assert positions == sorted(positions)


# ============================================================
# R10 — make_citation_key
# ============================================================


class TestCitationKey:
    def _meta(self, **kwargs):
        from src.modules.renamer import PDFMetadataExtended

        defaults = dict(
            title="A study on quantum mechanics",
            authors=["Smith, John"],
            year="2024",
        )
        defaults.update(kwargs)
        return PDFMetadataExtended(**defaults)

    def test_basic(self):
        from src.modules.biblio import make_citation_key

        meta = self._meta()
        key = make_citation_key(meta)
        assert "Smith" in key
        assert "2024" in key

    def test_no_authors_uses_anon(self):
        from src.modules.biblio import make_citation_key

        meta = self._meta(authors=[])
        key = make_citation_key(meta)
        assert key.startswith("Anon")

    def test_strips_special_chars(self):
        from src.modules.biblio import make_citation_key

        meta = self._meta(authors=["O'Brien-Smith, John"])
        key = make_citation_key(meta)
        # Pas de quotes ni tirets
        assert "'" not in key
        assert "-" not in key

    def test_picks_first_significant_title_word(self):
        from src.modules.biblio import make_citation_key

        meta = self._meta(title="The on a fast quantum")
        key = make_citation_key(meta)
        # "The"/"on"/"a" sont <= 3 chars => skip, "fast" est le 1er > 3
        assert "Fast" in key


# ============================================================
# T8/T10 — _sanitize_filename
# ============================================================


class TestSanitizeFilename:
    def test_replaces_forbidden_chars(self):
        from src.modules.page_organizer import _sanitize_filename

        assert "/" not in _sanitize_filename("a/b")
        assert "\\" not in _sanitize_filename("a\\b")
        assert "?" not in _sanitize_filename("a?b")
        assert "*" not in _sanitize_filename("a*b")

    def test_truncates_to_max_length(self):
        from src.modules.page_organizer import _sanitize_filename

        long = "x" * 200
        assert len(_sanitize_filename(long, max_length=50)) <= 50

    def test_strips_leading_trailing_dots_spaces(self):
        from src.modules.page_organizer import _sanitize_filename

        assert _sanitize_filename(" . hello . ").strip() == "hello"

    def test_empty_fallback(self):
        from src.modules.page_organizer import _sanitize_filename

        assert _sanitize_filename("") == "untitled"


# ============================================================
# T11 — _grid_for, _booklet_order
# ============================================================


class TestImpositionLayout:
    def test_grid_for_standard_n(self):
        from src.modules.page_organizer import _grid_for

        assert _grid_for(1) == (1, 1)
        assert _grid_for(2) == (2, 1)
        assert _grid_for(4) == (2, 2)
        assert _grid_for(9) == (3, 3)
        assert _grid_for(16) == (4, 4)

    def test_grid_for_unusual_n(self):
        from src.modules.page_organizer import _grid_for

        cols, rows = _grid_for(7)
        assert cols * rows >= 7

    def test_booklet_order_multiple_of_4(self):
        from src.modules.page_organizer import _booklet_order

        # 4 pages -> [4, 1, 2, 3]
        order = _booklet_order(4)
        assert order == [4, 1, 2, 3]

    def test_booklet_order_pads_with_none(self):
        from src.modules.page_organizer import _booklet_order

        # 3 pages -> padding a 4
        order = _booklet_order(3)
        assert None in order
        # La derniere case (page 4 absente) doit etre None
        assert len(order) == 4


# ============================================================
# R8 — file_sha256
# ============================================================


class TestFileSha256:
    def test_same_content_same_hash(self, tmp_path):
        from src.modules.dedup import file_sha256

        f1 = tmp_path / "a.bin"
        f2 = tmp_path / "b.bin"
        content = b"hello world" * 1000
        f1.write_bytes(content)
        f2.write_bytes(content)
        assert file_sha256(str(f1)) == file_sha256(str(f2))

    def test_different_content_different_hash(self, tmp_path):
        from src.modules.dedup import file_sha256

        f1 = tmp_path / "a.bin"
        f2 = tmp_path / "b.bin"
        f1.write_bytes(b"hello")
        f2.write_bytes(b"world")
        assert file_sha256(str(f1)) != file_sha256(str(f2))

    def test_streaming_consistent(self, tmp_path):
        """Le streaming chunk-by-chunk donne le meme hash que all-at-once."""
        from hashlib import sha256
        from src.modules.dedup import file_sha256

        f = tmp_path / "big.bin"
        f.write_bytes(b"x" * (65536 * 3 + 100))  # 3 chunks complets + queue
        expected = sha256(f.read_bytes()).hexdigest()
        assert file_sha256(str(f)) == expected


# ============================================================
# A8 — smooth_stroke_bezier
# ============================================================


class TestBezierSmoothing:
    def test_short_stroke_returned_as_is(self):
        from src.modules.annotator import PDFAnnotator

        pts = [(0, 0), (1, 1), (2, 2)]
        # < 4 points : pas de lissage
        assert PDFAnnotator.smooth_stroke_bezier(pts) == pts

    def test_longer_stroke_densified(self):
        from src.modules.annotator import PDFAnnotator

        pts = [(0, 0), (1, 1), (2, 0), (3, 1), (4, 0)]
        smoothed = PDFAnnotator.smooth_stroke_bezier(pts)
        # Plus dense que l'original
        assert len(smoothed) > len(pts)
        # Premier et dernier points preserves
        assert smoothed[0] == pts[0]
        assert smoothed[-1] == pts[-1]


# ============================================================
# H2 — load_words_from_xlsx
# ============================================================


class TestLoadWordsXlsx:
    def test_csv_minimal(self, tmp_path):
        from src.modules.highlighter import load_words_from_xlsx

        csv = tmp_path / "words.csv"
        csv.write_text("word,color\nhello,#FF0000\nworld,#00FF00\n", encoding="utf-8")
        words = load_words_from_xlsx(str(csv))
        assert len(words) == 2
        assert words[0].word == "hello"
        assert words[0].color == "#FF0000"
        assert words[1].word == "world"

    def test_csv_with_category_h1_ready(self, tmp_path):
        from src.modules.highlighter import load_words_from_xlsx

        csv = tmp_path / "words.csv"
        csv.write_text(
            "word,color,category\nrisque,#FF0000,Critique\ndefini,#00FF00,Glossaire\n",
            encoding="utf-8",
        )
        words = load_words_from_xlsx(str(csv))
        cats = {w.category for w in words}
        assert "Critique" in cats
        assert "Glossaire" in cats

    def test_csv_skips_empty_words(self, tmp_path):
        from src.modules.highlighter import load_words_from_xlsx

        csv = tmp_path / "words.csv"
        csv.write_text("word,color\nhello,#FF0000\n,#00FF00\n", encoding="utf-8")
        words = load_words_from_xlsx(str(csv))
        assert len(words) == 1

    def test_csv_only_word_column_falls_back(self, tmp_path):
        from src.modules.highlighter import load_words_from_xlsx

        csv = tmp_path / "words.csv"
        csv.write_text("term\nhello\nworld\n", encoding="utf-8")  # nom de col different
        words = load_words_from_xlsx(str(csv))
        assert len(words) == 2  # premier colonne mappee a "word"


# ============================================================
# H1 — HighlightProfile persistence
# ============================================================


class TestHighlightProfilePersistence:
    def test_save_and_load_roundtrip(self, tmp_path):
        from src.modules.highlight_profiles import (
            HighlightList, HighlightProfile, load_profile, save_profile,
        )

        profile = HighlightProfile(
            name="test",
            description="unit test profile",
            lists=[
                HighlightList(
                    name="Important",
                    color="#FF0000",
                    words=["alpha", "beta"],
                    style="highlight",
                ),
                HighlightList(
                    name="Question",
                    color="#FFA500",
                    words=["pourquoi", "comment"],
                    style="squiggly",
                    comment_template="A clarifier: {word}",
                ),
            ],
        )
        path = tmp_path / "test.json"
        save_profile(profile, str(path))
        loaded = load_profile(str(path))
        assert loaded.name == "test"
        assert len(loaded.lists) == 2
        assert loaded.lists[1].comment_template == "A clarifier: {word}"

    def test_builtin_profiles_loadable(self):
        from src.modules.highlight_profiles import builtin_profiles

        profiles = builtin_profiles()
        assert "academique" in profiles
        assert "juridique" in profiles
        assert "medical" in profiles

    def test_profile_to_words(self):
        from src.modules.highlight_profiles import HighlightList, HighlightProfile

        p = HighlightProfile(
            name="t",
            lists=[
                HighlightList(name="L1", color="#FF0000", words=["a", "b"]),
                HighlightList(name="L2", color="#00FF00", words=["c"]),
            ],
        )
        words = p.to_words()
        assert len(words) == 3
        # Categorie preservee
        assert {w.category for w in words} == {"L1", "L2"}


# ============================================================
# T2 — _coerce_numeric
# ============================================================


class TestCoerceNumeric:
    def test_int_passthrough(self):
        from src.modules.table_extractor import _coerce_numeric

        assert _coerce_numeric("42") == 42

    def test_french_decimal(self):
        from src.modules.table_extractor import _coerce_numeric

        assert _coerce_numeric("1234,56") == 1234.56

    def test_french_thousand_separator(self):
        from src.modules.table_extractor import _coerce_numeric

        assert _coerce_numeric("1 234,56") == 1234.56

    def test_us_thousand_separator(self):
        from src.modules.table_extractor import _coerce_numeric

        assert _coerce_numeric("1,234.56") == 1234.56

    def test_non_numeric_stays_string(self):
        from src.modules.table_extractor import _coerce_numeric

        assert _coerce_numeric("hello") == "hello"

    def test_none_passthrough(self):
        from src.modules.table_extractor import _coerce_numeric

        assert _coerce_numeric(None) is None


# ============================================================
# T22/T23 — Watermark anchors
# ============================================================


class TestWatermarkAnchors:
    def test_valid_anchor_set(self):
        from src.modules.watermark_advanced import _ANCHORS

        # 9 ancres standard
        assert len(_ANCHORS) == 9
        assert "center" in _ANCHORS
        assert "top-left" in _ANCHORS
        assert "bottom-right" in _ANCHORS
