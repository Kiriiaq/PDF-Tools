"""
Generator for outputs_reference/ - creates canonical outputs by actually
running the production backend modules against inputs/.

This is how the reference baseline is frozen.  Regenerate only when the
backend semantics change and the new behaviour is confirmed correct.

Mapping:
    ref_T-032_highlight.pdf     - Highlighter on input_nominal.pdf, word 'page'
    ref_T-033_extract.xlsx      - Extractor xlsx format
    ref_T-033_extract.csv       - Extractor csv format
    ref_T-033_extract.json      - Extractor json format
    ref_T-034_renamed.txt       - Renamer dry-run output (name preview)
    ref_T-035_merge.pdf         - MERGE nominal + annotations
    ref_T-036_split_001.pdf .. - SPLIT output file (first split page)
    ref_T-037_compress.pdf      - COMPRESS of input_volumineux.pdf
    ref_T-051_whole_word.json   - Highlighter whole_word hit positions
    ref_T-052_allpages.pdf      - Annotator add_annotation_to_pages
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Add project src/ to path so we can import backend modules
HERE = Path(__file__).resolve().parent
QA_ROOT = HERE.parent
PROJECT_ROOT = QA_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

INPUTS = QA_ROOT / "inputs"
REFS = QA_ROOT / "outputs_reference"
REFS.mkdir(parents=True, exist_ok=True)


def build_highlight_reference() -> None:
    """T-032: highlight 'page' on input_nominal.pdf."""
    from src.modules.highlighter import PDFHighlighter, HighlightWord
    out = REFS / "ref_T-032_highlight.pdf"
    h = PDFHighlighter()
    words = [HighlightWord(word="page", color="#FFFF00",
                            case_sensitive=False, whole_word=False)]
    result = h.highlight_words(str(INPUTS / "input_nominal.pdf"), str(out),
                                words)
    print(f"  T-032: {out.name} "
          f"({'OK' if result.success else 'FAIL'}, "
          f"{result.total_highlights} highlights)")


def build_extractor_references() -> None:
    """T-033: extract to xlsx, csv, json."""
    try:
        from src.modules.extractor import PDFExtractor
    except ImportError:
        print("  T-033: extractor module not found, skipping")
        return
    e = PDFExtractor()
    # Single extraction, then serialize in 3 formats
    try:
        result = e.extract_annotations(
            str(INPUTS / "input_annotations.pdf"),
            include_screenshots=False,
        )
    except Exception as exc:
        print(f"  T-033: extract_annotations ERROR - {exc}")
        return

    for fmt, exporter in [
        ("xlsx", e.export_to_excel),
        ("csv",  e.export_to_csv),
        ("json", e.export_to_json),
    ]:
        out = REFS / f"ref_T-033_extract.{fmt}"
        try:
            ok = exporter(result, str(out))
            print(f"  T-033 {fmt}: {out.name} "
                  f"({'OK' if ok else 'FAIL'}, "
                  f"{result.annotation_count} annotations)")
        except Exception as exc:
            print(f"  T-033 {fmt}: ERROR - {exc}")


def build_renamer_reference() -> None:
    """T-034: dry-run preview."""
    try:
        from src.modules.renamer import PDFRenamer
    except ImportError:
        print("  T-034: renamer module not found, skipping")
        return
    r = PDFRenamer()
    out = REFS / "ref_T-034_renamed.txt"
    target = str(INPUTS / "input_nominal.pdf")
    try:
        res = r.preview_rename(target)
        # RenameResult exposes: original_name, new_name, success, error, ...
        new_name = getattr(res, "new_name", str(res))
    except Exception as exc:
        new_name = f"ERROR: {exc}"
    out.write_text(f"Source: {target}\nCible (preview): {new_name}\n",
                    encoding="utf-8")
    print(f"  T-034: {out.name} -> {new_name}")


def build_toolkit_references() -> None:
    """T-035/036/037: MERGE, SPLIT, COMPRESS."""
    try:
        from src.modules.toolkit import PDFToolkit
    except ImportError:
        print("  T-035..037: toolkit module not found, skipping")
        return
    tk = PDFToolkit()

    # T-035: MERGE
    merge_out = REFS / "ref_T-035_merge.pdf"
    try:
        res = tk.merge_pdfs(
            [str(INPUTS / "input_nominal.pdf"),
             str(INPUTS / "input_annotations.pdf")],
            str(merge_out))
        print(f"  T-035: {merge_out.name} "
              f"({'OK' if res.success else 'FAIL'})")
    except Exception as exc:
        print(f"  T-035: ERROR - {exc}")

    # T-036: SPLIT (just capture the first output)
    split_dir = REFS / "ref_T-036_split"
    split_dir.mkdir(exist_ok=True)
    try:
        res = tk.split_pdf(str(INPUTS / "input_nominal.pdf"),
                            str(split_dir))
        files = sorted(split_dir.glob("*.pdf"))
        print(f"  T-036: {split_dir.name}/ ({len(files)} files)")
    except Exception as exc:
        print(f"  T-036: ERROR - {exc}")

    # T-037: COMPRESS
    compress_out = REFS / "ref_T-037_compress.pdf"
    try:
        res = tk.compress_pdf(str(INPUTS / "input_volumineux.pdf"),
                               str(compress_out))
        src_size = (INPUTS / "input_volumineux.pdf").stat().st_size
        if compress_out.exists():
            ratio = compress_out.stat().st_size / src_size
            print(f"  T-037: {compress_out.name} "
                  f"(ratio={ratio:.2%})")
        else:
            print(f"  T-037: OUTPUT MISSING")
    except Exception as exc:
        print(f"  T-037: ERROR - {exc}")


def build_whole_word_reference() -> None:
    """T-051: regression whole_word -- JSON listing matches."""
    from src.modules.highlighter import PDFHighlighter, HighlightWord
    out = REFS / "ref_T-051_whole_word.json"
    h = PDFHighlighter()
    result = h.highlight_words(
        str(INPUTS / "input_nominal.pdf"),
        str(REFS / "_tmp_whole_word.pdf"),
        [HighlightWord(word="Test", color="#FFFF00",
                        case_sensitive=True, whole_word=True)],
    )
    (REFS / "_tmp_whole_word.pdf").unlink(missing_ok=True)
    out.write_text(json.dumps({
        "word": "Test",
        "case_sensitive": True,
        "whole_word": True,
        "total_highlights": result.total_highlights,
        "pages_modified": result.pages_modified,
        "success": result.success,
    }, indent=2), encoding="utf-8")
    print(f"  T-051: {out.name} (highlights={result.total_highlights})")


def build_annotator_reference() -> None:
    """T-052: annotator add_annotation_to_pages with pages=None (all)."""
    try:
        from src.modules.annotator import PDFAnnotator, AnnotationType
    except ImportError:
        print("  T-052: annotator module not found, skipping")
        return
    out = REFS / "ref_T-052_allpages.pdf"
    a = PDFAnnotator()
    try:
        result = a.add_annotation_to_pages(
            str(INPUTS / "input_nominal.pdf"), str(out),
            text="[QA marker]", x=50, y=50,
            pages=None,  # all pages
            annotation_type=AnnotationType.TEXT,
        )
        # Count annotations in the output
        import fitz
        doc = fitz.open(str(out))
        total = sum(len(list(p.annots())) for p in doc)
        doc.close()
        print(f"  T-052: {out.name} "
              f"({'OK' if result.success else 'FAIL'}, "
              f"total_annots={total})")
    except Exception as exc:
        print(f"  T-052: ERROR - {exc}")


def main() -> int:
    print(f"Building references in {REFS}")
    build_highlight_reference()
    build_extractor_references()
    build_renamer_reference()
    build_toolkit_references()
    build_whole_word_reference()
    build_annotator_reference()
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
