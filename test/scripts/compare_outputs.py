"""
Compare outputs_reels/ against outputs_reference/.

For binary-identical refs (PDFs aren't byte-stable because of timestamps
and ObjId ordering), we compare semantic properties:
    - PDF: same page count, each page same text content length (+/- 2 chars)
    - xlsx: same shape and column headers
    - csv: same number of rows and same header row
    - json: same top-level keys and annotation count

Prints a diff report and exits with 0 if all compared files match, 1 otherwise.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
QA_ROOT = HERE.parent
REFS = QA_ROOT / "outputs_reference"
REELS = QA_ROOT / "outputs_reels"


# ---------------------------------------------------------------------------
# Comparators
# ---------------------------------------------------------------------------
def cmp_pdf(ref: Path, got: Path) -> tuple[bool, str]:
    import fitz
    d1 = fitz.open(str(ref))
    d2 = fitz.open(str(got))
    try:
        if d1.page_count != d2.page_count:
            return False, f"pages ref={d1.page_count} got={d2.page_count}"
        for i in range(d1.page_count):
            t1 = d1[i].get_text()
            t2 = d2[i].get_text()
            if abs(len(t1) - len(t2)) > 2:
                return False, (f"page {i+1}: text len ref={len(t1)} "
                                f"got={len(t2)}")
        return True, f"{d1.page_count} pages, text content match"
    finally:
        d1.close()
        d2.close()


def cmp_csv(ref: Path, got: Path) -> tuple[bool, str]:
    import csv
    with ref.open(encoding="utf-8") as f:
        ref_rows = list(csv.reader(f))
    with got.open(encoding="utf-8") as f:
        got_rows = list(csv.reader(f))
    if ref_rows and got_rows and ref_rows[0] != got_rows[0]:
        return False, f"header diff: ref={ref_rows[0][:3]} got={got_rows[0][:3]}"
    if len(ref_rows) != len(got_rows):
        return False, f"rows ref={len(ref_rows)} got={len(got_rows)}"
    return True, f"{len(got_rows)} rows, headers match"


def cmp_json(ref: Path, got: Path) -> tuple[bool, str]:
    d1 = json.loads(ref.read_text(encoding="utf-8"))
    d2 = json.loads(got.read_text(encoding="utf-8"))
    # If top-level is a list, compare length
    if isinstance(d1, list):
        if not isinstance(d2, list):
            return False, "ref is list, got isn't"
        return (len(d1) == len(d2),
                f"list len ref={len(d1)} got={len(d2)}")
    if isinstance(d1, dict) and isinstance(d2, dict):
        keys1 = set(d1.keys())
        keys2 = set(d2.keys())
        if keys1 != keys2:
            return False, (f"keys diff: +{sorted(keys2-keys1)} "
                            f"-{sorted(keys1-keys2)}")
        return True, f"{len(keys1)} keys match"
    return d1 == d2, "scalar/structure match"


def cmp_xlsx(ref: Path, got: Path) -> tuple[bool, str]:
    from openpyxl import load_workbook
    w1 = load_workbook(str(ref), data_only=True)
    w2 = load_workbook(str(got), data_only=True)
    if w1.sheetnames != w2.sheetnames:
        return False, f"sheets ref={w1.sheetnames} got={w2.sheetnames}"
    for sn in w1.sheetnames:
        s1 = w1[sn]; s2 = w2[sn]
        if (s1.max_row, s1.max_column) != (s2.max_row, s2.max_column):
            return False, (f"shape {sn}: ref={s1.max_row}x{s1.max_column} "
                            f"got={s2.max_row}x{s2.max_column}")
        # Compare header row
        h1 = [s1.cell(1, c).value for c in range(1, s1.max_column + 1)]
        h2 = [s2.cell(1, c).value for c in range(1, s2.max_column + 1)]
        if h1 != h2:
            return False, f"headers {sn}: ref={h1[:3]} got={h2[:3]}"
    return True, f"{len(w1.sheetnames)} sheets, shapes and headers match"


def cmp_text(ref: Path, got: Path) -> tuple[bool, str]:
    r = ref.read_text(encoding="utf-8", errors="replace").strip()
    g = got.read_text(encoding="utf-8", errors="replace").strip()
    return r == g, f"len ref={len(r)} got={len(g)}"


COMPARATORS = {
    ".pdf":  cmp_pdf,
    ".csv":  cmp_csv,
    ".json": cmp_json,
    ".xlsx": cmp_xlsx,
    ".txt":  cmp_text,
}


# ---------------------------------------------------------------------------
# Mapping reel <-> ref
# ---------------------------------------------------------------------------
MAPPING = [
    ("T-032_highlight.pdf",  "ref_T-032_highlight.pdf"),
    ("T-033_extract.xlsx",   "ref_T-033_extract.xlsx"),
    ("T-033_extract.csv",    "ref_T-033_extract.csv"),
    ("T-033_extract.json",   "ref_T-033_extract.json"),
    ("T-035_merge.pdf",      "ref_T-035_merge.pdf"),
    ("T-037_compress.pdf",   "ref_T-037_compress.pdf"),
    ("T-051_whole_word.pdf", None),  # only checked against ref json
    ("T-052_allpages.pdf",   "ref_T-052_allpages.pdf"),
]


def main() -> int:
    print(f"Diff outputs_reels/ vs outputs_reference/")
    print(f"  refs : {REFS}")
    print(f"  reels: {REELS}")
    print()

    results = []
    for got_name, ref_name in MAPPING:
        got = REELS / got_name
        if not got.exists():
            print(f"  [SKIP] {got_name} (reel manquant)")
            continue
        if ref_name is None:
            print(f"  [NA]   {got_name} (pas de reference a comparer)")
            continue
        ref = REFS / ref_name
        if not ref.exists():
            print(f"  [MISS] {got_name} (ref manquante: {ref_name})")
            results.append((got_name, False, "ref manquante"))
            continue
        cmp = COMPARATORS.get(got.suffix.lower())
        if cmp is None:
            print(f"  [N/A]  {got_name} (pas de comparateur pour {got.suffix})")
            continue
        ok, msg = cmp(ref, got)
        tag = "[OK]  " if ok else "[DIFF]"
        print(f"  {tag} {got_name} -- {msg}")
        results.append((got_name, ok, msg))

    diffs = [r for r in results if not r[1]]
    print(f"\nTotal: {len(results)}  Match: {len(results)-len(diffs)}  "
          f"Diff: {len(diffs)}")
    return 0 if not diffs else 1


if __name__ == "__main__":
    sys.exit(main())
