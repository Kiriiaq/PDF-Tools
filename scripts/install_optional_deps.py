#!/usr/bin/env python3
"""Installe les dependances optionnelles de PDF Tools Pro.

Les features de l'audit (T1-A8) sont gracieuses : leur absence ne
casse pas l'application, mais les operations correspondantes restent
inactives. Ce script installe les packages necessaires en quelques
commandes, avec choix granulaire par feature.

Usage:
    python scripts/install_optional_deps.py            # menu interactif
    python scripts/install_optional_deps.py all        # installe tout
    python scripts/install_optional_deps.py ocr        # T1 uniquement
    python scripts/install_optional_deps.py academic   # R1 + R10
    python scripts/install_optional_deps.py --list     # liste disponibles
"""

from __future__ import annotations

import argparse
import subprocess
import sys


# ============================================================
# Catalogue des dependances par feature
# ============================================================

FEATURES: dict[str, dict] = {
    "ocr": {
        "label": "T1 OCR (Tesseract + Poppler externes requis)",
        "packages": ["pytesseract>=0.3.10", "pdf2image>=1.16.0"],
        "external": "Tesseract.exe + Poppler installes au niveau OS",
    },
    "tables": {
        "label": "T2 PDF -> Excel (extraction tables)",
        "packages": ["pdfplumber>=0.10.0"],
    },
    "markdown": {
        "label": "T3 PDF -> Markdown structure",
        "packages": ["pymupdf4llm>=0.0.10"],
    },
    "pdfa": {
        "label": "T4 PDF/A + T24 XMP metadata",
        "packages": ["pikepdf>=8.0.0"],
    },
    "fuzzy": {
        "label": "H3 fuzzy matching + R8 dedup",
        "packages": ["rapidfuzz>=3.0.0"],
    },
    "ner": {
        "label": "H4 NER avance (PER/LOC/ORG via spaCy)",
        "packages": ["spacy>=3.7.0"],
        "post_install": [
            [sys.executable, "-m", "spacy", "download", "fr_core_news_sm"]
        ],
    },
    "crossref": {
        "label": "R1 CrossRef enrichment via DOI",
        "packages": ["requests>=2.31.0"],
    },
    "biblio": {
        "label": "R10 BibTeX import (export natif sans dep)",
        "packages": ["bibtexparser>=1.4.0", "rispy>=0.9.0"],
    },
    "academic": {
        "label": "Bundle academique: CrossRef + biblio + tables + markdown",
        "packages": [
            "requests>=2.31.0",
            "bibtexparser>=1.4.0",
            "rispy>=0.9.0",
            "pdfplumber>=0.10.0",
            "pymupdf4llm>=0.0.10",
        ],
    },
    "all": {
        "label": "Tout (sauf Tesseract.exe/Poppler/spaCy model qui restent externes)",
        "packages": [
            "pytesseract>=0.3.10",
            "pdf2image>=1.16.0",
            "pdfplumber>=0.10.0",
            "pymupdf4llm>=0.0.10",
            "pikepdf>=8.0.0",
            "rapidfuzz>=3.0.0",
            "requests>=2.31.0",
            "bibtexparser>=1.4.0",
            "rispy>=0.9.0",
        ],
    },
}


def install_packages(packages: list[str], dry_run: bool = False) -> int:
    """Installe via pip et retourne le code retour."""
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", *packages]
    print(f"\n>>> {' '.join(cmd)}")
    if dry_run:
        return 0
    return subprocess.call(cmd)


def install_feature(name: str, dry_run: bool = False) -> int:
    """Installe une feature et execute ses post_install."""
    if name not in FEATURES:
        print(f"ERR: feature inconnue '{name}'.", file=sys.stderr)
        print(f"Disponibles: {', '.join(sorted(FEATURES))}", file=sys.stderr)
        return 2

    info = FEATURES[name]
    print(f"\n== {info['label']} ==")
    if external := info.get("external"):
        print(f"   Note: {external}")

    code = install_packages(info["packages"], dry_run=dry_run)
    if code != 0:
        return code

    for cmd in info.get("post_install", []):
        print(f"\n>>> {' '.join(cmd)}")
        if not dry_run:
            code = subprocess.call(cmd)
            if code != 0:
                return code
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "feature",
        nargs="?",
        help=f"Feature a installer ({', '.join(sorted(FEATURES))})",
    )
    parser.add_argument(
        "--list", action="store_true",
        help="Liste les features disponibles et leurs packages",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Affiche les commandes sans les executer",
    )
    args = parser.parse_args()

    if args.list:
        for name, info in FEATURES.items():
            print(f"  {name:10} -- {info['label']}")
            print(f"             packages: {', '.join(info['packages'])}")
            if external := info.get("external"):
                print(f"             externe : {external}")
        return 0

    if not args.feature:
        print("Choisissez une feature a installer :\n")
        for i, (name, info) in enumerate(FEATURES.items(), start=1):
            print(f"  {i}. {name:10} -- {info['label']}")
        try:
            choice = input("\nNumero (ou Entree pour quitter) : ").strip()
        except (EOFError, KeyboardInterrupt):
            return 130
        if not choice:
            return 0
        try:
            idx = int(choice) - 1
            args.feature = list(FEATURES)[idx]
        except (ValueError, IndexError):
            print("ERR: choix invalide.", file=sys.stderr)
            return 2

    return install_feature(args.feature, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
