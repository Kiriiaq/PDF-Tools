"""
Generator for inputs/ - produces deterministic test fixtures.

Only recreates files that are missing or below spec.  Rerun is idempotent:
existing files are preserved unless ``--force`` is passed.

Usage:
    python scripts/_build_inputs.py            # fill gaps only
    python scripts/_build_inputs.py --force    # regenerate everything
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUTS = ROOT / "inputs"
IMG_DIR = INPUTS / "input_images"


def ensure_dirs() -> None:
    INPUTS.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pdf_page_with_text(doc: fitz.Document, title: str,
                        body: list[str]) -> None:
    page = doc.new_page(width=595, height=842)  # A4
    page.insert_text((72, 72), title, fontsize=16, fontname="helv")
    y = 110
    for line in body:
        page.insert_text((72, y), line, fontsize=11, fontname="helv")
        y += 16


def _pdf_with_metadata(path: Path, pages: list[tuple[str, list[str]]],
                        title: str = "", author: str = "",
                        subject: str = "") -> None:
    doc = fitz.open()
    for t, lines in pages:
        _pdf_page_with_text(doc, t, lines)
    doc.set_metadata({
        "title": title, "author": author, "subject": subject,
        "keywords": "qualification PDF Tools Pro",
        "creator": "QA Test Suite",
    })
    doc.save(str(path))
    doc.close()


def _needs_build(path: Path, force: bool, min_size: int = 0,
                  min_pages: int = 0) -> bool:
    if force:
        return True
    if not path.exists():
        return True
    if path.stat().st_size < min_size:
        return True
    if min_pages > 0 and path.suffix.lower() == ".pdf":
        try:
            doc = fitz.open(str(path))
            n = doc.page_count
            doc.close()
            if n < min_pages:
                return True
        except Exception:
            return True
    return False


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def build_nominal(force: bool) -> None:
    path = INPUTS / "input_nominal.pdf"
    if not _needs_build(path, force, min_pages=3):
        return
    pages = [
        ("Page 1 - Introduction",
         ["Ce PDF nominal contient 3 pages pour la qualification.",
          "Il expose du texte standard sur une page A4.",
          "Mots cibles pour les tests: test, page, Test, DOCUMENT.",
          "La police est Helvetica 11pt, taille A4."]),
        ("Page 2 - Contenu principal",
         ["Chaque page comporte un titre et quelques paragraphes.",
          "Le mot Test apparait avec une majuscule initiale, ce qui",
          "permet de verifier le parametre 'case sensitive'.",
          "Voici aussi la phrase 'page test' pour le multi-mot."]),
        ("Page 3 - Conclusion",
         ["La derniere page ferme le document.",
          "Test. suivi d'un point permet de valider 'whole word'.",
          "Testing ne doit PAS matcher Test en mode whole_word.",
          "Fin du document nominal."]),
    ]
    _pdf_with_metadata(
        path, pages,
        title="Document nominal qualification",
        author="QA Team",
        subject="Fixture T-001 / T-024",
    )
    print(f"  built {path.name} (3p)")


def build_vide(force: bool) -> None:
    path = INPUTS / "input_vide.pdf"
    if not _needs_build(path, force, min_pages=1):
        return
    doc = fitz.open()
    doc.new_page()
    doc.save(str(path))
    doc.close()
    print(f"  built {path.name} (1p blanche)")


def build_volumineux(force: bool) -> None:
    """PDF volumineux: 100 pages, chacune avec du texte repete pour gonfler."""
    path = INPUTS / "input_volumineux.pdf"
    # Spec: ~100p -- only rebuild if we are below 80p.
    if not _needs_build(path, force, min_pages=80):
        return
    doc = fitz.open()
    for i in range(100):
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 50), f"Page {i + 1} / 100",
                          fontsize=20, fontname="helv")
        # Fill with repeated text to give realistic file weight
        y = 100
        for j in range(40):
            page.insert_text((72, y),
                              f"Ligne {j + 1}: ceci est une page de test "
                              f"volumineuse contenant du texte repete pour "
                              f"le test de performance.",
                              fontsize=10, fontname="helv")
            y += 16
    doc.set_metadata({
        "title": "Document volumineux 100 pages",
        "author": "QA Team",
        "subject": "Fixture T-026 / T-036 / T-045 / T-047",
    })
    doc.save(str(path))
    doc.close()
    size_mb = path.stat().st_size / 1_000_000
    print(f"  built {path.name} (100p, {size_mb:.2f} MB)")


def build_mauvais_format(force: bool) -> None:
    path = INPUTS / "input_mauvais_format.pdf"
    if not _needs_build(path, force, min_size=1):
        return
    # Write a CSV-like text file with .pdf extension
    path.write_bytes(b"id,name,value\n1,foo,42\n2,bar,17\n")
    print(f"  built {path.name} (fake PDF - CSV text)")


def build_eaieuo(force: bool) -> None:
    # The actual accented name needs to stay to test unicode handling
    path = INPUTS / "input_eaieuo_special.pdf"
    if not _needs_build(path, force, min_pages=1):
        return
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72),
                      "Caracteres speciaux : accents, espaces, &amp;@$%",
                      fontsize=12, fontname="helv")
    doc.save(str(path))
    doc.close()
    print(f"  built {path.name}")


def build_images_folder(force: bool) -> None:
    """Populate inputs/input_images/ with PNG, JPG, BMP, TIFF."""
    files_needed = {
        "sample_1.png": "PNG",
        "sample_2.jpg": "JPEG",
        "sample_3.bmp": "BMP",
        "sample_4.tif": "TIFF",
    }
    for name, fmt in files_needed.items():
        target = IMG_DIR / name
        if not force and target.exists() and target.stat().st_size > 0:
            continue
        img = Image.new("RGB", (800, 600), (240, 248, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([20, 20, 780, 580], outline=(31, 78, 120), width=4)
        d.text((60, 60), name, fill=(31, 78, 120))
        d.text((60, 100), f"Format: {fmt}", fill=(0, 0, 0))
        d.text((60, 140), "Image de test qualification", fill=(0, 0, 0))
        img.save(target, fmt)
        print(f"  built input_images/{name}")


def build_nominal_images(force: bool) -> None:
    """Root-level input_nominal.png / .jpg used by T-029."""
    png = INPUTS / "input_nominal.png"
    jpg = INPUTS / "input_nominal.jpg"
    for target, fmt in [(png, "PNG"), (jpg, "JPEG")]:
        if not force and target.exists() and target.stat().st_size > 1000:
            continue
        img = Image.new("RGB", (800, 600), (255, 255, 245))
        d = ImageDraw.Draw(img)
        d.rectangle([20, 20, 780, 580], outline=(120, 31, 78), width=4)
        d.text((60, 60), target.name, fill=(120, 31, 78))
        d.text((60, 100), f"Format: {fmt}", fill=(0, 0, 0))
        img.save(target, fmt)
        print(f"  built {target.name}")


def build_protected(force: bool) -> None:
    path = INPUTS / "input_protege.pdf"
    if not _needs_build(path, force, min_size=1):
        return
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72),
                      "Document protege. User: Test123 / Owner: Admin456",
                      fontsize=12, fontname="helv")
    perm = (fitz.PDF_PERM_PRINT | fitz.PDF_PERM_COPY)
    doc.save(str(path), encryption=fitz.PDF_ENCRYPT_AES_256,
              owner_pw="Admin456", user_pw="Test123", permissions=perm)
    doc.close()
    print(f"  built {path.name} (user=Test123)")


def build_corrompu(force: bool) -> None:
    path = INPUTS / "input_corrompu.pdf"
    if not _needs_build(path, force, min_size=1):
        return
    # Start with a valid PDF then overwrite the xref with nulls
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Will be corrupted", fontsize=12)
    doc.save(str(path))
    doc.close()
    # Corrupt the middle (xref table typically near the end)
    data = bytearray(path.read_bytes())
    corrupt_start = max(0, len(data) // 2)
    for i in range(corrupt_start, min(corrupt_start + 200, len(data))):
        data[i] = 0
    path.write_bytes(bytes(data))
    print(f"  built {path.name} (intentionnellement corrompu)")


def build_formulaire(force: bool) -> None:
    path = INPUTS / "input_formulaire.pdf"
    if not _needs_build(path, force, min_size=1):
        return
    # Use reportlab for form fields (fitz support is limited for creating fields)
    try:
        from reportlab.pdfgen import canvas
        from reportlab.pdfbase.acroform import AcroForm
    except ImportError:
        print(f"  skip {path.name} (reportlab not available)")
        return
    c = canvas.Canvas(str(path))
    c.setFont("Helvetica", 14)
    c.drawString(72, 780, "Formulaire de test")
    c.setFont("Helvetica", 10)
    c.drawString(72, 740, "Nom:");    c.acroForm.textfield(name="nom",    x=140, y=735, width=200, height=18)
    c.drawString(72, 710, "Prenom:"); c.acroForm.textfield(name="prenom", x=140, y=705, width=200, height=18)
    c.drawString(72, 680, "Email:");  c.acroForm.textfield(name="email",  x=140, y=675, width=200, height=18)
    c.save()
    print(f"  built {path.name} (3 champs formulaire)")


def build_annotations(force: bool) -> None:
    """PDF avec annotations pour l'extracteur."""
    path = INPUTS / "input_annotations.pdf"
    if not _needs_build(path, force, min_pages=2):
        return
    doc = fitz.open()
    for i in range(2):
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 72),
                          f"Page {i + 1} avec annotations",
                          fontsize=16, fontname="helv")
        page.insert_text((72, 120),
                          "DOI: 10.1234/example.2024.001",
                          fontsize=10, fontname="helv")
        page.insert_text((72, 140),
                          "Authors: Dupont J., Martin L. (2024)",
                          fontsize=10, fontname="helv")
        # Highlight annotation
        rect = fitz.Rect(72, 100, 400, 155)
        hl = page.add_highlight_annot(rect)
        hl.set_info(content=f"Citation importante p{i+1}")
        hl.update()
        # Text annotation ("sticky note")
        note = page.add_text_annot((500, 110), f"Note sur page {i+1}")
        note.set_info(content=f"Commentaire detaille p{i+1}")
        note.update()

    doc.set_metadata({
        "title": "Article avec annotations",
        "author": "Dupont J.",
        "subject": "Fixture T-021/T-022/T-023/T-031/T-033",
    })
    doc.save(str(path))
    doc.close()
    print(f"  built {path.name} (2p + highlight + note)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true",
                         help="Regenere tout, meme ce qui existe deja")
    args = parser.parse_args()

    ensure_dirs()
    print(f"Building inputs in {INPUTS}")
    build_nominal(args.force)
    build_vide(args.force)
    build_volumineux(args.force)
    build_mauvais_format(args.force)
    build_eaieuo(args.force)
    build_images_folder(args.force)
    build_nominal_images(args.force)
    build_protected(args.force)
    build_corrompu(args.force)
    build_formulaire(args.force)
    build_annotations(args.force)

    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
