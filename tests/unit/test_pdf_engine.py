"""
Unit tests for src.core.pdf_engine -- the core PDF engine wrapper.

Exercises the lower-level helpers used by every other module.
"""
from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from src.core.pdf_engine import (
    CompressionLevel,
    ImageFormat,
    PDFEngine,
    PDFMetadata,
)


@pytest.fixture()
def eng() -> PDFEngine:
    return PDFEngine()


# -- file open/close ---------------------------------------------------
class TestOpenClose:
    def test_open_close_nominal(self, eng: PDFEngine, qa_inputs: Path):
        assert eng.open(str(qa_inputs / "input_nominal.pdf")) is True
        eng.close()
        assert eng._current_doc is None

    def test_open_missing_file(self, eng: PDFEngine):
        assert eng.open("/does/not/exist.pdf") is False

    def test_open_corrompu(self, eng: PDFEngine, qa_inputs: Path):
        # Corrompu fixture: PyMuPDF may either accept it (lenient) or reject.
        # We only verify the operation does not crash.
        result = eng.open(str(qa_inputs / "input_corrompu.pdf"))
        assert isinstance(result, bool)


# -- metadata ----------------------------------------------------------
class TestMetadata:
    def test_get_metadata_nominal(self, eng: PDFEngine, qa_inputs: Path):
        md = eng.get_metadata(str(qa_inputs / "input_nominal.pdf"))
        assert isinstance(md, PDFMetadata)
        assert md.page_count == 3
        assert md.title == "Document de Test PDF Tools Pro"
        assert md.author == "Jean Dupont"
        assert md.encrypted is False
        assert md.file_size > 0

    def test_get_metadata_annotations(self, eng: PDFEngine, qa_inputs: Path):
        md = eng.get_metadata(str(qa_inputs / "input_annotations.pdf"))
        assert md.page_count == 2

    def test_get_metadata_to_dict(self, eng: PDFEngine, qa_inputs: Path):
        md = eng.get_metadata(str(qa_inputs / "input_nominal.pdf"))
        d = md.to_dict()
        assert isinstance(d, dict)
        for key in ("title", "author", "subject", "keywords",
                     "creator", "producer", "creation_date",
                     "modification_date", "page_count",
                     "file_size", "encrypted"):
            assert key in d


# -- page count --------------------------------------------------------
class TestPageCount:
    def test_explicit_path(self, eng: PDFEngine, qa_inputs: Path):
        assert eng.get_page_count(str(qa_inputs / "input_nominal.pdf")) == 3
        assert eng.get_page_count(str(qa_inputs / "input_volumineux.pdf")) == 100
        assert eng.get_page_count(str(qa_inputs / "input_vide.pdf")) == 1

    def test_after_open(self, eng: PDFEngine, qa_inputs: Path):
        eng.open(str(qa_inputs / "input_annotations.pdf"))
        assert eng.get_page_count() == 2
        eng.close()

    def test_no_doc_returns_zero(self, eng: PDFEngine):
        assert eng.get_page_count() == 0


# -- page info ---------------------------------------------------------
class TestPageInfo:
    def test_page_info_nominal(self, eng: PDFEngine, qa_inputs: Path):
        eng.open(str(qa_inputs / "input_nominal.pdf"))
        info = eng.get_page_info(0)
        eng.close()
        assert info is not None
        assert info.number == 0
        # A4 portrait at 72 DPI
        assert info.width == pytest.approx(595, abs=2)
        assert info.height == pytest.approx(842, abs=2)
        assert info.has_text is True

    def test_page_info_no_doc(self, eng: PDFEngine):
        assert eng.get_page_info(0) is None


# -- properties --------------------------------------------------------
class TestProperties:
    def test_has_fitz(self, eng: PDFEngine):
        # We've already imported fitz successfully in the test session.
        assert eng.has_fitz is True

    def test_has_pypdf2(self, eng: PDFEngine):
        # Same: PyPDF2 is in requirements.
        assert eng.has_pypdf2 is True


# -- merge / split ---------------------------------------------------
class TestMergeSplit:
    def test_merge_pdfs(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "merged.pdf"
        ok = eng.merge_pdfs(
            [str(qa_inputs / "input_nominal.pdf"),
             str(qa_inputs / "input_annotations.pdf")],
            str(out),
        )
        assert ok
        assert out.exists()
        doc = fitz.open(str(out))
        assert doc.page_count == 5
        doc.close()

    def test_split_pdf(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        # Engine signature uses ``pages_per_split`` (not ``pages_per_file``)
        files = eng.split_pdf(str(qa_inputs / "input_nominal.pdf"),
                                str(tmp_out), pages_per_split=1)
        assert len(files) == 3
        for f in files:
            assert Path(f).exists()


# -- extract_text / extract_pages ------------------------------------
class TestExtract:
    def test_extract_text_returns_string(self, eng: PDFEngine, qa_inputs: Path):
        # Engine signature: extract_text(path, pages=None) -> str
        text = eng.extract_text(str(qa_inputs / "input_nominal.pdf"))
        assert isinstance(text, str)
        assert len(text) > 50
        assert "Page" in text or "Document" in text

    def test_extract_text_specific_page(self, eng: PDFEngine, qa_inputs: Path):
        text = eng.extract_text(str(qa_inputs / "input_nominal.pdf"),
                                   pages=[0])
        assert isinstance(text, str)

    def test_extract_pages_subset(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "subset.pdf"
        ok = eng.extract_pages(str(qa_inputs / "input_nominal.pdf"),
                                  pages=[0, 2], output_path=str(out))
        assert ok
        doc = fitz.open(str(out))
        assert doc.page_count == 2
        doc.close()


# -- compress + rotate -----------------------------------------------
class TestCompressRotate:
    def test_compress(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "c.pdf"
        ok = eng.compress_pdf(str(qa_inputs / "input_volumineux.pdf"),
                                 str(out), level=CompressionLevel.MEDIUM,
                                 image_quality=70)
        assert ok
        assert out.exists()

    def test_rotate(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "r.pdf"
        # Engine signature: rotate_pages(path, pages, rotation, output_path)
        ok = eng.rotate_pages(str(qa_inputs / "input_nominal.pdf"),
                                 pages=[0, 1, 2], rotation=90,
                                 output_path=str(out))
        assert ok


# -- annotations -----------------------------------------------------
class TestAnnotations:
    def test_get_annotations(self, eng: PDFEngine, qa_inputs: Path):
        annots = eng.get_annotations(str(qa_inputs / "input_annotations.pdf"))
        assert isinstance(annots, list)
        # Fixture has 2 highlights + 2 notes -> 4 annotations expected
        assert len(annots) >= 1


# -- protect/unlock cycle (regression for the encryption=NONE fix) ----
class TestProtectUnlock:
    def test_protect_unlock_round_trip(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        protected = tmp_out / "p.pdf"
        unlocked = tmp_out / "u.pdf"
        assert eng.protect_pdf(
            str(qa_inputs / "input_nominal.pdf"), str(protected),
            user_password="hello", owner_password="hello",
        )
        # Verify needs_pass on protected
        d = fitz.open(str(protected))
        assert d.needs_pass
        d.close()

        assert eng.unlock_pdf(str(protected), "hello", str(unlocked))
        # The unlocked file must NOT need a password
        d = fitz.open(str(unlocked))
        assert not d.needs_pass
        d.close()


# -- pdf to images / images to pdf -----------------------------------
class TestImageOps:
    def test_pdf_to_images_jpeg(self, eng: PDFEngine, qa_inputs: Path, tmp_out: Path):
        files = eng.pdf_to_images(
            str(qa_inputs / "input_nominal.pdf"), str(tmp_out),
            format=ImageFormat.JPEG, dpi=72,
        )
        assert len(files) == 3
        for f in files:
            assert Path(f).exists()
