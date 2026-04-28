"""
Golden master tests - characterization tests that capture the current
behaviour of critical pure(-ish) functions on fixed inputs.

After Phase E refactor, these tests must produce IDENTICAL outputs,
or the change is documented as intentional and the golden file is
regenerated.

Regenerate:  pytest tests/unit/test_golden_master.py --golden-update
(see _golden_compare for behaviour)
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

GOLDEN_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "golden"
GOLDEN_DIR.mkdir(parents=True, exist_ok=True)

UPDATE = os.environ.get("GOLDEN_UPDATE", "").lower() in ("1", "true", "yes")


def _golden_compare(name: str, payload: dict | list) -> None:
    """Compare ``payload`` to ``golden/<name>.json`` or write it if missing.

    Set env var ``GOLDEN_UPDATE=1`` to force regeneration.
    """
    path = GOLDEN_DIR / f"{name}.json"
    serialised = json.dumps(payload, indent=2, sort_keys=True,
                              ensure_ascii=False, default=str)
    if UPDATE or not path.exists():
        path.write_text(serialised, encoding="utf-8")
        if not UPDATE:
            pytest.skip(f"Golden missing -> created {path.relative_to(GOLDEN_DIR.parent.parent.parent)}; rerun")
        return
    expected = path.read_text(encoding="utf-8")
    assert serialised == expected, (
        f"Golden master mismatch for {name}.\n"
        f"To accept the new output, rerun with GOLDEN_UPDATE=1.\n"
        f"Or compare:\n  diff <(echo '{expected}') <(echo '{serialised}')")


# ---------------------------------------------------------------------------
# 1. Renamer - extract_metadata sur input_nominal.pdf
# ---------------------------------------------------------------------------
def test_golden_renamer_extract_metadata(qa_inputs: Path):
    from src.modules.renamer import PDFRenamer
    md = PDFRenamer().extract_metadata(str(qa_inputs / "input_nominal.pdf"))
    payload = {
        "title": getattr(md, "title", None),
        "author_str": getattr(md, "author", None),
        "year": getattr(md, "year", None),
        "subject": getattr(md, "subject", None),
        "creator": getattr(md, "creator", None),
        "page_count": getattr(md, "page_count", None),
    }
    _golden_compare("renamer_extract_metadata_nominal", payload)


# ---------------------------------------------------------------------------
# 2. Renamer - build_filename pour 3 templates
# ---------------------------------------------------------------------------
def test_golden_renamer_build_filename(qa_inputs: Path):
    from src.modules.renamer import PDFRenamer
    r = PDFRenamer()
    md = r.extract_metadata(str(qa_inputs / "input_nominal.pdf"))
    payloads = {}
    for tpl in ["{T}", "{YYYY} - {T}", "{YYYY} - {A3etal} - {T}"]:
        payloads[tpl] = r.build_filename(md, template=tpl)
    _golden_compare("renamer_build_filename_three_templates", payloads)


# ---------------------------------------------------------------------------
# 3. PDF engine - get_metadata sur 3 inputs
# ---------------------------------------------------------------------------
def test_golden_pdf_engine_get_metadata(qa_inputs: Path):
    from src.core.pdf_engine import PDFEngine
    eng = PDFEngine()
    payloads = {}
    for f in ["input_nominal.pdf", "input_annotations.pdf", "input_vide.pdf"]:
        try:
            md = eng.get_metadata(str(qa_inputs / f))
            payloads[f] = {
                "title": md.title,
                "author": md.author,
                "subject": md.subject,
                "page_count": md.page_count,
                "encrypted": md.encrypted,
            }
        except Exception as exc:
            payloads[f] = {"error": type(exc).__name__,
                           "msg": str(exc)[:80]}
    _golden_compare("pdf_engine_get_metadata_three_inputs", payloads)


# ---------------------------------------------------------------------------
# 4. Validators - une serie de cas (success / failure)
# ---------------------------------------------------------------------------
def test_golden_validators(qa_inputs: Path, tmp_out: Path):
    from src.utils.validators import Validators
    payloads = {
        "validate_pdf_file_nominal": {
            "valid": Validators.validate_pdf_file(
                str(qa_inputs / "input_nominal.pdf"))[0],
        },
        "validate_pdf_file_corrupted": {
            "valid": Validators.validate_pdf_file(
                str(qa_inputs / "input_corrompu.pdf"))[0],
        },
        "validate_pdf_file_missing": {
            "valid": Validators.validate_pdf_file(
                str(qa_inputs / "does_not_exist.pdf"))[0],
        },
        "validate_color_hex_yellow": {
            "valid": Validators.validate_color("#FFFF00")[0],
        },
        "validate_color_garbage": {
            "valid": Validators.validate_color("not-a-color")[0],
        },
        "validate_email_ok": {
            "valid": Validators.validate_email("a@b.com")[0],
        },
        "validate_email_ko": {
            "valid": Validators.validate_email("nope")[0],
        },
        "hex_to_rgb_yellow": Validators.hex_to_rgb("#FFFF00"),
        # rgb_to_hex expects normalized 0-1 floats (per current impl)
        "rgb_to_hex_yellow_norm": Validators.rgb_to_hex(1.0, 1.0, 0.0),
        "validate_page_range_ok": {
            "valid": Validators.validate_page_range("1-3,5", 10)[0],
        },
        "validate_page_range_oob": {
            "valid": Validators.validate_page_range("1-99", 5)[0],
        },
    }
    _golden_compare("validators_suite", payloads)


# ---------------------------------------------------------------------------
# 5. Extractor - extract_annotations sur input_annotations.pdf (forme stable)
# ---------------------------------------------------------------------------
def test_golden_extractor_annotations(qa_inputs: Path):
    from src.modules.extractor import PDFExtractor
    res = PDFExtractor().extract_annotations(
        str(qa_inputs / "input_annotations.pdf"),
        include_screenshots=False,
    )
    # We freeze the SHAPE, not the page text or screenshots which may be
    # PIL/zlib volatile. We capture annotation_count + the keys present
    # in each annotation dict + simple invariants.
    annots = res.annotations or []
    payload = {
        "success": res.success,
        "annotation_count": res.annotation_count,
        "first_annot_keys": sorted(annots[0].__dict__.keys()) if annots else [],
        "all_have_page": all(getattr(a, "page", None) is not None for a in annots),
    }
    _golden_compare("extractor_annotations_shape", payload)


# ---------------------------------------------------------------------------
# 6. Highlighter - exhaustive sur 4 modes (PR #51 regression)
# ---------------------------------------------------------------------------
def test_golden_highlighter_four_modes(qa_inputs: Path, tmp_out: Path):
    from src.modules.highlighter import HighlightWord, PDFHighlighter
    h = PDFHighlighter()
    payloads = {}
    for case in [True, False]:
        for whole in [True, False]:
            mode = f"case={case}_whole={whole}"
            res = h.highlight_words(
                str(qa_inputs / "input_nominal.pdf"),
                str(tmp_out / f"hl_{mode}.pdf"),
                [HighlightWord(word="Test", color="#FFFF00",
                                case_sensitive=case, whole_word=whole)])
            payloads[mode] = {
                "success": res.success,
                "total_highlights": res.total_highlights,
                "pages_modified": res.pages_modified,
            }
    _golden_compare("highlighter_four_modes_Test", payloads)
