"""Comparateur outputs_reels/ vs outputs_reference/ pour non-regression.

Produit un rapport texte + JSON. Differents comparateurs selon l'extension :

- ``.pdf``   : nombre de pages identique, taille +- tolerance (par defaut 5%),
               texte extrait identique (apres normalisation des espaces).
- ``.xlsx``  : memes feuilles, meme nombre de lignes, contenu cellule par
               cellule (premiere divergence rapportee).
- ``.csv``   : meme nombre de lignes, contenu identique (UTF-8).
- ``.json``  : json.load des deux + comparaison structurelle (dict/list).
- ``.txt`` / autres : diff texte brut.

Usage :
    python test/scripts/compare_outputs.py            # tous les T-XXX
    python test/scripts/compare_outputs.py T-070      # un seul
    python test/scripts/compare_outputs.py --strict   # tolerance 0 sur taille

Codes retour :
    0 : toutes les paires comparables sont conformes
    1 : au moins une divergence depassant la tolerance
    2 : erreur d'execution (fichier manquant, format invalide)

Le comparateur cherche d'abord un fichier ``ref_T-XXX_*.<ext>`` exact ;
faute de quoi il tente ``ref_T-XXX.<ext>`` puis ``T-XXX_*.<ext>`` sans
prefixe ``ref_``. Cela permet une certaine souplesse sur le nommage
historique des references.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REELS = ROOT / "test" / "outputs_reels"
REFS = ROOT / "test" / "outputs_reference"


# ---------------------------------------------------------------------------
# Resolution de la paire (reel, reference)
# ---------------------------------------------------------------------------

_TID_RE = re.compile(r"^(T-\d+)")


def _list_test_ids() -> list[str]:
    """Inventaire des T-IDs presents en outputs_reels (T-XXX_*.ext)."""
    ids = set()
    for p in REELS.glob("T-*"):
        m = _TID_RE.match(p.name)
        if m:
            ids.add(m.group(1))
    return sorted(ids)


def _find_reference(tid: str, real_path: Path) -> Path | None:
    """Cherche la reference correspondant au fichier reel.

    Cas standards (par ordre de preference) :
        outputs_reference/ref_T-XXX_<suffix>.<ext>
        outputs_reference/ref_T-XXX.<ext>
        outputs_reference/T-XXX_<suffix>.<ext>   (sans 'ref_')
    """
    name = real_path.name
    candidates = [
        REFS / f"ref_{name}",
        REFS / f"ref_{tid}{real_path.suffix}",
        REFS / name,
    ]
    for c in candidates:
        if c.exists():
            return c
    # Recherche elargie par prefixe T-ID + meme extension
    for ref in REFS.glob(f"ref_{tid}_*{real_path.suffix}"):
        return ref
    for ref in REFS.glob(f"{tid}_*{real_path.suffix}"):
        return ref
    return None


# ---------------------------------------------------------------------------
# Comparateurs par format
# ---------------------------------------------------------------------------

def _compare_pdf(real: Path, ref: Path, size_tolerance: float) -> dict[str, Any]:
    try:
        import fitz
    except ImportError:
        return {"ok": False, "reason": "fitz/PyMuPDF non disponible"}

    real_doc = fitz.open(real)
    ref_doc = fitz.open(ref)
    diffs: list[str] = []

    if real_doc.page_count != ref_doc.page_count:
        diffs.append(f"pages: {real_doc.page_count} != {ref_doc.page_count}")

    real_size = real.stat().st_size
    ref_size = ref.stat().st_size
    if ref_size > 0:
        delta = abs(real_size - ref_size) / ref_size
        if delta > size_tolerance:
            diffs.append(
                f"taille hors tolerance: {real_size} vs {ref_size} "
                f"(delta {delta*100:.1f}% > {size_tolerance*100:.1f}%)"
            )

    # Comparaison du texte extrait (normalise)
    def _normalize(t: str) -> str:
        return re.sub(r"\s+", " ", t).strip()

    real_text = _normalize("".join(p.get_text() for p in real_doc))
    ref_text = _normalize("".join(p.get_text() for p in ref_doc))
    if real_text != ref_text:
        diffs.append(f"texte different (len reel={len(real_text)}, ref={len(ref_text)})")

    real_doc.close()
    ref_doc.close()
    return {
        "ok": not diffs,
        "diffs": diffs,
        "real_size": real_size,
        "ref_size": ref_size,
    }


def _compare_xlsx(real: Path, ref: Path) -> dict[str, Any]:
    try:
        from openpyxl import load_workbook
    except ImportError:
        return {"ok": False, "reason": "openpyxl non disponible"}
    real_wb = load_workbook(str(real), data_only=True)
    ref_wb = load_workbook(str(ref), data_only=True)
    diffs: list[str] = []

    if real_wb.sheetnames != ref_wb.sheetnames:
        diffs.append(f"feuilles: {real_wb.sheetnames} != {ref_wb.sheetnames}")

    for sheet in real_wb.sheetnames:
        if sheet not in ref_wb.sheetnames:
            continue
        rs = real_wb[sheet]
        fs = ref_wb[sheet]
        if rs.max_row != fs.max_row:
            diffs.append(f"[{sheet}] lignes: {rs.max_row} != {fs.max_row}")
            continue
        for r in range(1, min(rs.max_row, fs.max_row) + 1):
            for c in range(1, min(rs.max_column, fs.max_column) + 1):
                v1 = rs.cell(r, c).value
                v2 = fs.cell(r, c).value
                if v1 != v2:
                    diffs.append(f"[{sheet}] cell({r},{c}) : {v1!r} != {v2!r}")
                    if len(diffs) > 5:
                        diffs.append("... (limite a 5 differences cellulaires)")
                        return {"ok": False, "diffs": diffs}

    return {"ok": not diffs, "diffs": diffs}


def _compare_csv(real: Path, ref: Path) -> dict[str, Any]:
    diffs: list[str] = []
    with real.open(encoding="utf-8", newline="") as f1, \
         ref.open(encoding="utf-8", newline="") as f2:
        r1 = list(csv.reader(f1))
        r2 = list(csv.reader(f2))
    if len(r1) != len(r2):
        diffs.append(f"lignes: {len(r1)} != {len(r2)}")
    for i, (row1, row2) in enumerate(zip(r1, r2)):
        if row1 != row2:
            diffs.append(f"ligne {i}: {row1!r} != {row2!r}")
            if len(diffs) > 5:
                diffs.append("... (limite a 5 differences)")
                break
    return {"ok": not diffs, "diffs": diffs}


def _compare_json(real: Path, ref: Path) -> dict[str, Any]:
    try:
        a = json.loads(real.read_text(encoding="utf-8"))
        b = json.loads(ref.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"ok": False, "reason": f"JSON invalide: {exc}"}
    return {"ok": a == b, "diffs": [] if a == b else ["contenu json different"]}


def _compare_text(real: Path, ref: Path) -> dict[str, Any]:
    a = real.read_text(encoding="utf-8", errors="replace").splitlines()
    b = ref.read_text(encoding="utf-8", errors="replace").splitlines()
    diffs: list[str] = []
    for i, (la, lb) in enumerate(zip(a, b)):
        if la != lb:
            diffs.append(f"ligne {i}: {la!r} != {lb!r}")
            if len(diffs) > 5:
                diffs.append("... (limite a 5 differences)")
                break
    if len(a) != len(b):
        diffs.append(f"nb lignes: {len(a)} != {len(b)}")
    return {"ok": not diffs, "diffs": diffs}


COMPARATORS = {
    ".pdf":  _compare_pdf,
    ".xlsx": lambda r, f, t=None: _compare_xlsx(r, f),
    ".csv":  lambda r, f, t=None: _compare_csv(r, f),
    ".json": lambda r, f, t=None: _compare_json(r, f),
    ".txt":  lambda r, f, t=None: _compare_text(r, f),
}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def compare_one(real: Path, ref: Path, *, size_tolerance: float) -> dict[str, Any]:
    ext = real.suffix.lower()
    cmp = COMPARATORS.get(ext, _compare_text)
    try:
        if ext == ".pdf":
            return cmp(real, ref, size_tolerance)
        return cmp(real, ref)
    except Exception as exc:
        return {"ok": False, "reason": f"erreur comparateur: {exc}"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                       formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tests", nargs="*", help="T-IDs a comparer (defaut: tous)")
    parser.add_argument("--strict", action="store_true",
                        help="Tolerance 0%% sur la taille PDF (sinon 5%%)")
    parser.add_argument("--tolerance", type=float, default=0.05,
                        help="Tolerance taille PDF (defaut 0.05 = 5%%)")
    args = parser.parse_args(argv)

    tolerance = 0.0 if args.strict else args.tolerance
    test_ids = args.tests if args.tests else _list_test_ids()

    if not test_ids:
        print(f"Aucun fichier de sortie reelle trouve dans {REELS}")
        return 2

    print(f"== Comparaison {len(test_ids)} test(s) "
          f"(tolerance taille = {tolerance*100:.1f}%) ==\n")

    results: list[dict[str, Any]] = []
    overall_ok = True

    for tid in test_ids:
        reals = sorted(REELS.glob(f"{tid}_*")) + sorted(REELS.glob(f"{tid}.*"))
        if not reals:
            print(f"  [SKIP] {tid} : aucun output reel trouve")
            results.append({"id": tid, "status": "skipped", "reason": "output reel absent"})
            continue

        for real in reals:
            ref = _find_reference(tid, real)
            if ref is None:
                print(f"  [SKIP] {tid} : pas de reference pour {real.name}")
                results.append({
                    "id": tid, "real": str(real), "status": "skipped",
                    "reason": "reference absente",
                })
                continue

            cmp_res = compare_one(real, ref, size_tolerance=tolerance)
            status = "OK" if cmp_res.get("ok") else "DIFF"
            if status != "OK":
                overall_ok = False
            print(f"  [{status:>4}] {tid}  {real.name}  vs  {ref.name}")
            for d in cmp_res.get("diffs", []):
                print(f"          - {d}")
            if cmp_res.get("reason"):
                print(f"          ! {cmp_res['reason']}")
            results.append({
                "id": tid, "real": str(real), "reference": str(ref),
                "status": status, **{k: v for k, v in cmp_res.items() if k not in ("ok",)},
            })

    # Rapport JSON
    report = REELS / "_compare_report.json"
    report.write_text(
        json.dumps({"results": results,
                    "tolerance": tolerance,
                    "overall_ok": overall_ok},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nRapport JSON : {report}")
    print(f"Resultat global : {'OK' if overall_ok else 'DIFF'}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
