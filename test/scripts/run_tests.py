"""
Automated runner for the subset of qualification tests that can be
executed headless (no IHM interaction).

Runs back-end tests against inputs/ and produces outputs in
outputs_reels/, then calls compare_outputs.py for diffing against
outputs_reference/.

The runner is intentionally narrow -- it covers the deterministic
backend tests (T-032, T-033, T-035, T-036, T-037, T-045, T-047,
T-051, T-052).  IHM tests (T-001..T-010) and interactive tests
must still be validated via validation_ihm.html.

Exit codes:
    0  tous les tests automatisables passent
    1  au moins un test a echoue
    2  erreur interne / configuration
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from dataclasses import asdict, dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
QA_ROOT = HERE.parent
PROJECT_ROOT = QA_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

INPUTS = QA_ROOT / "inputs"
REFS = QA_ROOT / "outputs_reference"
REELS = QA_ROOT / "outputs_reels"
REELS.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Result model
# ---------------------------------------------------------------------------
@dataclass
class TestRun:
    id: str
    description: str
    status: str = "A faire"      # OK | NOK | NA | Erreur
    duration_s: float = 0.0
    expected: str = ""
    observed: str = ""
    error: str = ""
    outputs: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Runner helpers
# ---------------------------------------------------------------------------
def time_it(fn):
    """Decorator that measures wall-clock duration."""
    def wrapped(run: TestRun, *args, **kwargs):
        t0 = time.perf_counter()
        try:
            fn(run, *args, **kwargs)
        except Exception as exc:
            run.status = "Erreur"
            run.error = f"{type(exc).__name__}: {exc}"
            run.observed = traceback.format_exc(limit=3)
        finally:
            run.duration_s = time.perf_counter() - t0
    return wrapped


def _verdict(run: TestRun, condition: bool, detail: str = "") -> None:
    run.status = "OK" if condition else "NOK"
    if detail:
        run.observed = (run.observed + " | " + detail).strip(" |")


# ---------------------------------------------------------------------------
# Individual tests
# ---------------------------------------------------------------------------
@time_it
def run_T032(run: TestRun) -> None:
    from src.modules.highlighter import PDFHighlighter, HighlightWord
    out = REELS / "T-032_highlight.pdf"
    h = PDFHighlighter()
    res = h.highlight_words(
        str(INPUTS / "input_nominal.pdf"), str(out),
        [HighlightWord(word="page", color="#FFFF00")])
    run.outputs.append(str(out))
    run.observed = (f"success={res.success}, "
                     f"highlights={res.total_highlights}, "
                     f"pages={res.pages_modified}")
    _verdict(run, res.success and res.total_highlights >= 1)


@time_it
def run_T033(run: TestRun) -> None:
    from src.modules.extractor import PDFExtractor
    e = PDFExtractor()
    annot = e.extract_annotations(
        str(INPUTS / "input_annotations.pdf"),
        include_screenshots=False)
    ok = True
    for fmt, exporter in [
        ("xlsx", e.export_to_excel),
        ("csv",  e.export_to_csv),
        ("json", e.export_to_json),
    ]:
        out = REELS / f"T-033_extract.{fmt}"
        ok &= exporter(annot, str(out))
        run.outputs.append(str(out))
    run.observed = f"annotations={annot.annotation_count}, exports_ok={ok}"
    _verdict(run, ok and annot.annotation_count >= 1)


@time_it
def run_T035(run: TestRun) -> None:
    from src.modules.toolkit import PDFToolkit
    tk = PDFToolkit()
    out = REELS / "T-035_merge.pdf"
    res = tk.merge_pdfs(
        [str(INPUTS / "input_nominal.pdf"),
         str(INPUTS / "input_annotations.pdf")],
        str(out))
    run.outputs.append(str(out))
    # Check page count
    import fitz
    doc = fitz.open(str(out))
    pages = doc.page_count
    doc.close()
    expected_pages = 3 + 2  # nominal (3) + annotations (2)
    run.observed = f"success={res.success}, pages={pages}, expected={expected_pages}"
    _verdict(run, res.success and pages == expected_pages)


@time_it
def run_T036(run: TestRun) -> None:
    from src.modules.toolkit import PDFToolkit
    tk = PDFToolkit()
    out_dir = REELS / "T-036_split"
    out_dir.mkdir(exist_ok=True)
    for f in out_dir.glob("*.pdf"):
        f.unlink()
    res = tk.split_pdf(str(INPUTS / "input_nominal.pdf"), str(out_dir))
    files = sorted(out_dir.glob("*.pdf"))
    run.outputs.extend(str(f) for f in files)
    run.observed = f"success={res.success}, files_count={len(files)}"
    _verdict(run, res.success and len(files) == 3)


@time_it
def run_T037(run: TestRun) -> None:
    from src.modules.toolkit import PDFToolkit
    tk = PDFToolkit()
    out = REELS / "T-037_compress.pdf"
    res = tk.compress_pdf(str(INPUTS / "input_volumineux.pdf"), str(out))
    run.outputs.append(str(out))
    src_size = (INPUTS / "input_volumineux.pdf").stat().st_size
    dst_size = out.stat().st_size if out.exists() else 0
    ratio = dst_size / src_size if src_size else 0
    run.observed = (f"success={res.success}, src={src_size}, "
                     f"dst={dst_size}, ratio={ratio:.2%}")
    _verdict(run, res.success and dst_size > 0 and ratio <= 1.0)


@time_it
def run_T045(run: TestRun) -> None:
    """Performance: PDF 100p surligne < 5 min."""
    from src.modules.highlighter import PDFHighlighter, HighlightWord
    out = REELS / "T-045_perf.pdf"
    h = PDFHighlighter()
    t0 = time.perf_counter()
    res = h.highlight_words(
        str(INPUTS / "input_volumineux.pdf"), str(out),
        [HighlightWord(word="page"),
         HighlightWord(word="test"),
         HighlightWord(word="Ligne")])
    dt = time.perf_counter() - t0
    run.outputs.append(str(out))
    run.observed = (f"success={res.success}, duration={dt:.2f}s, "
                     f"highlights={res.total_highlights}")
    _verdict(run, res.success and dt < 300)


@time_it
def run_T047(run: TestRun) -> None:
    """COMPRESS volumineux -- ratio de reduction > 20%."""
    src = INPUTS / "input_volumineux.pdf"
    compressed = REELS / "T-037_compress.pdf"
    if not compressed.exists():
        run.status = "NA"
        run.observed = "T-037 must run first"
        return
    src_size = src.stat().st_size
    dst_size = compressed.stat().st_size
    reduction = 1.0 - dst_size / src_size
    run.observed = f"reduction={reduction:.2%}"
    _verdict(run, reduction > 0.20)


@time_it
def run_T051(run: TestRun) -> None:
    """Regression: whole_word matche 'Test.' mais pas 'Testing'."""
    from src.modules.highlighter import PDFHighlighter, HighlightWord
    out = REELS / "T-051_whole_word.pdf"
    h = PDFHighlighter()
    res = h.highlight_words(
        str(INPUTS / "input_nominal.pdf"), str(out),
        [HighlightWord(word="Test", color="#FFFF00",
                        case_sensitive=True, whole_word=True)])
    run.outputs.append(str(out))
    # Load reference and compare the total_highlights
    ref_path = REFS / "ref_T-051_whole_word.json"
    ref = json.loads(ref_path.read_text(encoding="utf-8")) if ref_path.exists() else {}
    ref_highlights = ref.get("total_highlights", -1)
    run.observed = (f"total_highlights={res.total_highlights}, "
                     f"ref={ref_highlights}")
    _verdict(run, res.success
                  and res.total_highlights == ref_highlights
                  and res.total_highlights >= 1)


@time_it
def run_T052(run: TestRun) -> None:
    """Regression: add_annotation_to_pages ouvre le PDF une fois."""
    import fitz
    from src.modules.annotator import PDFAnnotator, AnnotationType
    out = REELS / "T-052_allpages.pdf"
    a = PDFAnnotator()
    res = a.add_annotation_to_pages(
        str(INPUTS / "input_nominal.pdf"), str(out),
        text="[QA]", x=50, y=50, pages=None,
        annotation_type=AnnotationType.TEXT)
    run.outputs.append(str(out))
    doc = fitz.open(str(out))
    total = sum(len(list(p.annots())) for p in doc)
    doc.close()
    run.observed = f"success={res.success}, total_annots={total}"
    _verdict(run, res.success and total == 3)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
TESTS = [
    ("T-032", "Highlight 'page' sur nominal",           run_T032),
    ("T-033", "Extract xlsx/csv/json",                  run_T033),
    ("T-035", "MERGE nominal + annotations",            run_T035),
    ("T-036", "SPLIT nominal -> 3 fichiers",            run_T036),
    ("T-037", "COMPRESS volumineux",                    run_T037),
    ("T-045", "Perf: 100p highlighte < 5 min",          run_T045),
    ("T-047", "COMPRESS reduction > 20%",               run_T047),
    ("T-051", "Regression whole_word 'Test'",           run_T051),
    ("T-052", "Regression annotator single-open",       run_T052),
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="*",
                         help="Tests specifiques (ex. T-032 T-035). Vide = tous.")
    parser.add_argument("--no-compare", action="store_true",
                         help="Ne pas lancer compare_outputs.py")
    parser.add_argument("--json", metavar="PATH",
                         help="Ecrire les resultats dans un JSON")
    args = parser.parse_args()

    selected = (set(x.upper() for x in args.ids) if args.ids else None)
    runs: list[TestRun] = []

    print(f"Runner -- {len(TESTS)} tests disponibles")
    for tid, desc, fn in TESTS:
        if selected and tid not in selected:
            continue
        run = TestRun(id=tid, description=desc)
        print(f"\n[{tid}] {desc}")
        fn(run)
        symbol = {"OK":"[OK]","NOK":"[NOK]","NA":"[NA]","Erreur":"[ERR]"}.get(
            run.status, "[??]")
        print(f"  {symbol}  {run.status:7s}  ({run.duration_s:.2f}s)")
        if run.observed:
            print(f"        {run.observed}")
        if run.error:
            print(f"        ERROR: {run.error}")
        runs.append(run)

    # Summary
    ok  = sum(1 for r in runs if r.status == "OK")
    nok = sum(1 for r in runs if r.status == "NOK")
    err = sum(1 for r in runs if r.status == "Erreur")
    na  = sum(1 for r in runs if r.status == "NA")
    print(f"\n{'='*60}")
    print(f"Total: {len(runs)}  OK={ok}  NOK={nok}  Erreur={err}  NA={na}")

    # Export JSON
    if args.json:
        Path(args.json).write_text(
            json.dumps({"runs": [asdict(r) for r in runs],
                        "summary": {"ok": ok, "nok": nok,
                                    "erreur": err, "na": na}},
                       indent=2),
            encoding="utf-8")
        print(f"JSON ecrit: {args.json}")

    # Compare outputs
    if not args.no_compare:
        print(f"\nLancement de compare_outputs.py ...")
        import subprocess
        rc = subprocess.call([sys.executable, str(HERE / "compare_outputs.py")])
        print(f"compare_outputs.py returned {rc}")

    return 0 if (nok + err) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
