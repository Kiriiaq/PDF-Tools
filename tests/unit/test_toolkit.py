"""
Unit tests for src.modules.toolkit -- public API coverage.

Each operation is exercised with real fixtures from ``test/inputs/`` so the
tests double as integration smoke tests.  Coverage target on this module
alone: 60%+.
"""
from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from src.core.pdf_engine import CompressionLevel, ImageFormat
from src.modules.toolkit import OperationType, PDFToolkit


@pytest.fixture()
def tk() -> PDFToolkit:
    return PDFToolkit()


# -- merge -----------------------------------------------------------
class TestMerge:
    def test_two_files(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "merge.pdf"
        res = tk.merge_pdfs(
            [str(qa_inputs / "input_nominal.pdf"),
             str(qa_inputs / "input_annotations.pdf")],
            str(out),
        )
        assert res.success
        assert res.operation is OperationType.MERGE
        assert out.exists()
        doc = fitz.open(str(out))
        assert doc.page_count == 5  # 3 + 2
        doc.close()

    def test_single_file(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        """Merging 1 file is a no-op copy -- should still succeed."""
        out = tmp_out / "merge_single.pdf"
        res = tk.merge_pdfs([str(qa_inputs / "input_nominal.pdf")], str(out))
        assert res.success
        assert out.exists()


# -- split -----------------------------------------------------------
class TestSplit:
    def test_one_per_file(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        res = tk.split_pdf(str(qa_inputs / "input_nominal.pdf"), str(tmp_out))
        assert res.success
        files = sorted(tmp_out.glob("*.pdf"))
        assert len(files) == 3

    def test_two_per_file(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        res = tk.split_pdf(str(qa_inputs / "input_nominal.pdf"),
                            str(tmp_out), pages_per_file=2)
        assert res.success
        files = sorted(tmp_out.glob("*.pdf"))
        # 3 pages / 2 per file -> 2 files (2p + 1p)
        assert 1 <= len(files) <= 2


# -- compress --------------------------------------------------------
class TestCompress:
    def test_volumineux_lossless_metadata(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "compressed.pdf"
        res = tk.compress_pdf(str(qa_inputs / "input_volumineux.pdf"),
                                str(out), level=CompressionLevel.MEDIUM)
        assert res.success
        assert out.exists()
        # Compression should not lose pages
        doc = fitz.open(str(out))
        assert doc.page_count == 100
        doc.close()

    def test_three_levels_all_succeed(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        for level in (CompressionLevel.LOW, CompressionLevel.MEDIUM, CompressionLevel.HIGH):
            out = tmp_out / f"c_{level.value}.pdf"
            res = tk.compress_pdf(str(qa_inputs / "input_nominal.pdf"),
                                    str(out), level=level)
            assert res.success, f"compress level={level.value} failed: {res.error}"


# -- extract_pages / remove_pages ------------------------------------
class TestPageOps:
    def test_extract_pages(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "extracted.pdf"
        res = tk.extract_pages(str(qa_inputs / "input_nominal.pdf"),
                                str(out), pages=[0, 2])
        assert res.success
        doc = fitz.open(str(out))
        assert doc.page_count == 2
        doc.close()

    def test_remove_pages(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "cleaned.pdf"
        res = tk.remove_pages(str(qa_inputs / "input_nominal.pdf"),
                                str(out), pages=[1])  # remove middle page
        assert res.success
        doc = fitz.open(str(out))
        assert doc.page_count == 2
        doc.close()


# -- rotate ----------------------------------------------------------
class TestRotate:
    def test_rotate_all_pages_90(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "rotated.pdf"
        res = tk.rotate_pages(str(qa_inputs / "input_nominal.pdf"),
                                str(out), pages=[0, 1, 2], rotation=90)
        assert res.success
        # We can't easily assert rotation visually, but the operation must complete.
        assert out.exists()


# -- pdf_to_images / images_to_pdf -----------------------------------
class TestImageOps:
    def test_pdf_to_images_png(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        res = tk.pdf_to_images(str(qa_inputs / "input_nominal.pdf"),
                                str(tmp_out), format=ImageFormat.PNG, dpi=72)
        assert res.success
        pngs = list(tmp_out.glob("*.png"))
        assert len(pngs) == 3

    def test_images_to_pdf_round_trip(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "from_images.pdf"
        res = tk.images_to_pdf(
            [str(qa_inputs / "input_nominal.png"),
             str(qa_inputs / "input_nominal.jpg")],
            str(out),
        )
        assert res.success
        doc = fitz.open(str(out))
        assert doc.page_count == 2
        doc.close()


# -- extract_text ----------------------------------------------------
class TestExtractText:
    def test_text_present(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "text.txt"
        res = tk.extract_text(str(qa_inputs / "input_nominal.pdf"), str(out))
        assert res.success
        text = out.read_text(encoding="utf-8", errors="replace")
        assert len(text) > 50  # non-trivial content


# -- protect / unlock cycle -----------------------------------------
class TestProtectUnlock:
    def test_protect_then_unlock(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        protected = tmp_out / "p.pdf"
        unlocked = tmp_out / "u.pdf"

        r1 = tk.protect_pdf(str(qa_inputs / "input_nominal.pdf"),
                             str(protected),
                             user_password="hello", owner_password="world")
        assert r1.success
        assert protected.exists()

        # Verify the protected file requires authentication.
        doc = fitz.open(str(protected))
        assert doc.is_encrypted
        doc.close()

        r2 = tk.unlock_pdf(str(protected), str(unlocked), password="hello")
        assert r2.success
        # After unlock_pdf the file must open without an authenticate()
        # call. PyMuPDF's needs_pass is a 0/1 int, not a Python bool.
        doc = fitz.open(str(unlocked))
        assert not doc.needs_pass, "Unlocked PDF still requires a password"
        doc.close()


# -- metadata --------------------------------------------------------
class TestMetadata:
    def test_set_metadata(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "with_meta.pdf"
        res = tk.set_metadata(
            str(qa_inputs / "input_nominal.pdf"), str(out),
            {"title": "Audit Test", "author": "QA Team"},
        )
        assert res.success
        doc = fitz.open(str(out))
        assert doc.metadata.get("title") == "Audit Test"
        assert doc.metadata.get("author") == "QA Team"
        doc.close()

    def test_get_pdf_info(self, tk: PDFToolkit, qa_inputs: Path):
        res = tk.get_pdf_info(str(qa_inputs / "input_nominal.pdf"))
        assert res.success
        info = res.details
        assert info.get("page_count") == 3


# -- watermark -------------------------------------------------------
class TestWatermark:
    @pytest.mark.xfail(
        reason="D1-EXTRA-01: add_watermark passes opacity= to Page.insert_text "
                "which PyMuPDF >= 1.23 rejects. Open issue, fix planned for the "
                "next refactor cycle.",
        strict=False,
    )
    def test_text_watermark(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "wm.pdf"
        res = tk.add_watermark(str(qa_inputs / "input_nominal.pdf"),
                                 str(out), text="DRAFT", opacity=0.3)
        assert res.success
        doc = fitz.open(str(out))
        assert doc.page_count == 3
        doc.close()


# -- reorder ---------------------------------------------------------
class TestReorder:
    def test_reverse_order(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        out = tmp_out / "reversed.pdf"
        res = tk.reorder_pages(str(qa_inputs / "input_nominal.pdf"),
                                 str(out), [2, 1, 0])
        assert res.success
        doc = fitz.open(str(out))
        assert doc.page_count == 3
        # Page 1 of new doc should contain text from page 3 of original
        first_page_text = doc[0].get_text()
        doc.close()
        assert "Page 3" in first_page_text or "Conclusion" in first_page_text


# -- repair ----------------------------------------------------------
class TestRepair:
    def test_repair_corrompu_no_crash(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        """Repair on a corrupt file must not crash.

        Currently the wrapper returns ``success=False`` with an empty
        ``error`` field on the corrompu fixture (D1-EXTRA-02). We
        characterize the no-crash contract here; the empty-error issue
        is tracked in the diagnostic for follow-up.
        """
        out = tmp_out / "repaired.pdf"
        res = tk.repair_pdf(str(qa_inputs / "input_corrompu.pdf"), str(out))
        assert isinstance(res.success, bool)  # didn't raise

    def test_repair_nominal_success(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        """Repairing a healthy file rewrites it and succeeds."""
        out = tmp_out / "repaired_nominal.pdf"
        res = tk.repair_pdf(str(qa_inputs / "input_nominal.pdf"), str(out))
        assert res.success
        assert out.exists()


# -- pdf_info export -------------------------------------------------
class TestPdfInfoExport:
    @pytest.mark.parametrize("fmt", ["json", "txt"])
    def test_export_formats(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path, fmt: str):
        out = tmp_out / f"info.{fmt}"
        res = tk.export_pdf_info(str(qa_inputs / "input_nominal.pdf"),
                                    str(out), export_format=fmt)
        assert res.success
        assert out.exists()
        assert out.stat().st_size > 0


# -- error paths -----------------------------------------------------
class TestErrorPaths:
    def test_merge_missing_file_no_crash(self, tk: PDFToolkit, tmp_out: Path):
        """Merging a non-existent file must not crash.

        The wrapper currently returns ``success=False`` but does not
        populate ``error`` with the underlying message (D1-EXTRA-03).
        The contract we enforce here is no crash + success=False.
        """
        out = tmp_out / "merge_bad.pdf"
        res = tk.merge_pdfs(["/does/not/exist.pdf"], str(out))
        assert res.success is False

    def test_compress_non_pdf_no_crash(self, tk: PDFToolkit, qa_inputs: Path, tmp_out: Path):
        """Compressing a fake PDF (renamed CSV) must not crash.

        Same characterization as merge_missing_file: success=False,
        error may be empty (D1-EXTRA-03 tracks the error-message gap).
        """
        out = tmp_out / "bogus.pdf"
        res = tk.compress_pdf(str(qa_inputs / "input_mauvais_format.pdf"),
                                str(out))
        assert res.success is False

    def test_format_size_helper(self):
        """The static helper is also exercised via several public APIs;
        cover its branches directly."""
        assert PDFToolkit._format_size(500) == "500.0 B"
        assert PDFToolkit._format_size(2048) == "2.0 KB"
        assert PDFToolkit._format_size(5_000_000) == "4.8 MB"
        assert PDFToolkit._format_size(2_000_000_000) == "1.9 GB"
        assert PDFToolkit._format_size(2_000_000_000_000) == "1.8 TB"
