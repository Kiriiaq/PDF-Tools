"""
Smoke tests - 10 workflows critiques.

Couvrent les operations metier les plus utilisees.  Pas de profondeur, juste
la garantie qu'aucun workflow ne crashe et que les sorties existent /
respectent les invariants minimaux.

Reference: REQ-PDFT-* dans test/matrice_tests.xlsx
"""
from __future__ import annotations

from pathlib import Path

import pytest


# REQ-PDFT-020 (T-032)
def test_smoke_highlight_nominal(qa_inputs: Path, tmp_out: Path):
    from src.modules.highlighter import HighlightWord, PDFHighlighter
    out = tmp_out / "smoke_highlight.pdf"
    res = PDFHighlighter().highlight_words(
        str(qa_inputs / "input_nominal.pdf"), str(out),
        [HighlightWord(word="page", color="#FFFF00")])
    assert res.success
    assert out.exists()
    assert out.stat().st_size > 0
    assert res.total_highlights >= 1


# REQ-PDFT-021 (T-033)
@pytest.mark.parametrize("fmt", ["xlsx", "csv", "json"])
def test_smoke_extract_format(qa_inputs: Path, tmp_out: Path, fmt: str):
    from src.modules.extractor import PDFExtractor
    e = PDFExtractor()
    annot = e.extract_annotations(str(qa_inputs / "input_annotations.pdf"),
                                    include_screenshots=False)
    out = tmp_out / f"smoke_extract.{fmt}"
    exporters = {"xlsx": e.export_to_excel,
                  "csv":  e.export_to_csv,
                  "json": e.export_to_json}
    assert exporters[fmt](annot, str(out))
    assert out.exists() and out.stat().st_size > 0


# REQ-PDFT-022 (T-034)
def test_smoke_renamer_preview(qa_inputs: Path):
    from src.modules.renamer import PDFRenamer
    res = PDFRenamer().preview_rename(str(qa_inputs / "input_nominal.pdf"))
    assert res is not None
    assert res.new_name  # non-empty


# REQ-PDFT-023 (T-035)
def test_smoke_merge(qa_inputs: Path, tmp_out: Path):
    import fitz
    from src.modules.toolkit import PDFToolkit
    out = tmp_out / "smoke_merge.pdf"
    res = PDFToolkit().merge_pdfs(
        [str(qa_inputs / "input_nominal.pdf"),
         str(qa_inputs / "input_annotations.pdf")],
        str(out))
    assert res.success
    doc = fitz.open(str(out))
    pages = doc.page_count
    doc.close()
    assert pages == 5  # 3 + 2


# REQ-PDFT-024 (T-036)
def test_smoke_split(qa_inputs: Path, tmp_out: Path):
    from src.modules.toolkit import PDFToolkit
    out_dir = tmp_out / "split"
    out_dir.mkdir()
    res = PDFToolkit().split_pdf(str(qa_inputs / "input_nominal.pdf"),
                                   str(out_dir))
    assert res.success
    files = sorted(out_dir.glob("*.pdf"))
    assert len(files) == 3


# REQ-PDFT-025 (T-037)
def test_smoke_compress(qa_inputs: Path, tmp_out: Path):
    from src.modules.toolkit import PDFToolkit
    src = qa_inputs / "input_volumineux.pdf"
    out = tmp_out / "smoke_compress.pdf"
    res = PDFToolkit().compress_pdf(str(src), str(out))
    assert res.success
    assert out.exists()
    assert out.stat().st_size <= src.stat().st_size
    # Reduction at least 10% on the volumineux fixture
    assert out.stat().st_size <= src.stat().st_size * 0.90


# REQ-PDFT-040 (T-052) - regression : annotator single-open
def test_smoke_annotator_all_pages(qa_inputs: Path, tmp_out: Path):
    import fitz
    from src.modules.annotator import AnnotationType, PDFAnnotator
    out = tmp_out / "smoke_annot_all.pdf"
    res = PDFAnnotator().add_annotation_to_pages(
        str(qa_inputs / "input_nominal.pdf"), str(out),
        text="[smoke]", x=50, y=50, pages=None,
        annotation_type=AnnotationType.TEXT)
    assert res.success
    doc = fitz.open(str(out))
    total = sum(len(list(p.annots())) for p in doc)
    doc.close()
    assert total == 3  # 3 pages, 1 annot each


# REQ-PDFT-039 (T-051) - regression : whole_word
def test_smoke_highlight_whole_word(qa_inputs: Path, tmp_out: Path):
    from src.modules.highlighter import HighlightWord, PDFHighlighter
    out = tmp_out / "smoke_whole_word.pdf"
    res = PDFHighlighter().highlight_words(
        str(qa_inputs / "input_nominal.pdf"), str(out),
        [HighlightWord(word="Test", color="#FFFF00",
                        case_sensitive=True, whole_word=True)])
    assert res.success
    # The fixture has 6 occurrences of bare 'Test' (3 pages x 2 occurrences)
    assert res.total_highlights >= 1


# REQ-PDFT-017 (T-029) - IMAGES_TO_PDF
def test_smoke_images_to_pdf(qa_inputs: Path, tmp_out: Path):
    import fitz
    from src.modules.toolkit import PDFToolkit
    out = tmp_out / "smoke_images.pdf"
    res = PDFToolkit().images_to_pdf(
        [str(qa_inputs / "input_nominal.png"),
         str(qa_inputs / "input_nominal.jpg")],
        str(out))
    assert res.success
    assert out.exists()
    doc = fitz.open(str(out))
    pages = doc.page_count
    doc.close()
    assert pages == 2  # 2 images -> 2 pages


# REQ-PDFT-013 (T-025) - empty PDF doesn't crash
def test_smoke_empty_pdf_does_not_crash(qa_inputs: Path, tmp_out: Path):
    from src.modules.highlighter import HighlightWord, PDFHighlighter
    out = tmp_out / "smoke_empty.pdf"
    res = PDFHighlighter().highlight_words(
        str(qa_inputs / "input_vide.pdf"), str(out),
        [HighlightWord(word="anything", color="#FFFF00")])
    # Doit NE PAS lever, success=True OU success=False mais avec error explicite
    if not res.success:
        assert res.error  # message present
    else:
        assert res.total_highlights == 0
