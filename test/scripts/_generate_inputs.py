"""Generateur des inputs manquants pour la matrice de qualification.

Cree :
- test/inputs/input_caracteres_speciaux.pdf : metadata + texte UTF-8/I&C
  (degres, +-, micro, ohm, Sigma, accents francais et grecs)
- test/inputs/input_limite_basse.pdf : 1 page seule (cas borne basse)
- test/inputs/input_limite_haute.pdf : 200 pages (cas borne haute)

Les inputs deja presents (input_nominal, input_vide, input_corrompu, etc.)
sont conserves.

Usage :
    python test/scripts/_generate_inputs.py
"""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF


INPUTS_DIR = Path(__file__).resolve().parents[1] / "inputs"


def make_special_chars() -> Path:
    """PDF avec contenu et metadonnees UTF-8 (T-064 / REQ-IN-05)."""
    out = INPUTS_DIR / "input_caracteres_speciaux.pdf"
    doc = fitz.open()
    page = doc.new_page()

    # Bloc de texte couvrant les symboles I&C cibles + accents
    lines = [
        "Validation UTF-8 / accents et caractères spéciaux",
        "",
        "Symboles instrumentation et controle :",
        "  - Temperature : 25 °C ± 0.5 °C",
        "  - Resistance  : 4.7 Ω (tolerance ± 1 %)",
        "  - Frequence   : 50 Hz, marge ± 0.05 Hz",
        "  - Microvolts  : 12 µV (± 0.3 µV)",
        "  - Debit       : 1.2 m³/h",
        "  - Phase       : Σ phases = 0 (Kirchhoff)",
        "  - Pression    : ΔP = 0.8 bar",
        "",
        "Accents francais :",
        "  àâäçéèêëîïôöùûüÿ – À Â Ä Ç É È Ê Ë Î Ï Ô Ö Ù Û Ü Ÿ",
        "",
        "Symboles techniques additionnels :",
        "  ≈ ≠ ≤ ≥ √ ∞ π α β γ θ λ ρ φ ψ ω Ω",
        "",
        "Test de stabilite encodage : aucune corruption attendue.",
    ]
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontname="helv", fontsize=11)
        y += 18

    # Metadonnees UTF-8
    doc.set_metadata({
        "title": "Validation UTF-8 — résistance 4.7 Ω, ± 0.5 °C",
        "author": "QA Team",
        "subject": "Test caractères spéciaux ° ± µ Ω π Σ Δ",
        "keywords": "UTF-8, I&C, caractères spéciaux, validation",
        "creator": "PDF Tools Pro test generator v1.0",
    })

    doc.save(str(out))
    doc.close()
    return out


def make_limite_basse() -> Path:
    """PDF d'une seule page (T-068 / REQ-LIM-01)."""
    out = INPUTS_DIR / "input_limite_basse.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 100),
                      "Limite basse — PDF d'une seule page.\n"
                      "Cible : T-068 (merge sur 1 fichier).",
                      fontname="helv", fontsize=12)
    doc.save(str(out))
    doc.close()
    return out


def make_limite_haute() -> Path:
    """PDF de 200 pages (T-069 / REQ-LIM-02)."""
    out = INPUTS_DIR / "input_limite_haute.pdf"
    doc = fitz.open()
    for i in range(1, 201):
        page = doc.new_page()
        page.insert_text((72, 72),
                          f"Page {i} / 200 — Limite haute.",
                          fontname="helv", fontsize=14)
        page.insert_text((72, 110),
                          "Cible : T-069 (merge sur 50+ fichiers / split sur grand PDF).",
                          fontname="helv", fontsize=10)
    doc.save(str(out))
    doc.close()
    return out


def make_scanned() -> Path:
    """PDF avec pages images-only pour T1 OCR (T-105 / REQ-IN-15).

    On rasterise a 96 DPI puis on compresse en JPEG pour limiter la
    taille a quelques centaines de KB (au lieu de 19 MB avec PNG 150 DPI).
    """
    out = INPUTS_DIR / "input_scanned.pdf"
    doc = fitz.open()
    for i in range(1, 4):
        page = doc.new_page()
        text = f"Page {i} -- ceci est un PDF scanne (image-only)"
        tmp_doc = fitz.open()
        tmp_page = tmp_doc.new_page()
        tmp_page.insert_text((72, 100), text, fontsize=18)
        tmp_page.insert_text((72, 200), f"Document de demonstration OCR (T1) page {i}", fontsize=14)
        pix = tmp_page.get_pixmap(dpi=96)
        tmp_doc.close()
        # Compression JPEG pour reduire la taille
        jpg_bytes = pix.tobytes("jpeg", jpg_quality=70)
        page.insert_image(page.rect, stream=jpg_bytes)
    doc.save(str(out), garbage=4, deflate=True)
    doc.close()
    return out


def make_tables() -> Path:
    """PDF avec tableau pour T2 extraction tables (T-106 / REQ-IN-16)."""
    out = INPUTS_DIR / "input_tables.pdf"
    doc = fitz.open()
    page = doc.new_page()

    # En-tete
    page.insert_text((72, 60), "Tableau de mesures I&C", fontsize=16)

    # Tableau avec bordures
    rows = [
        ["Capteur", "Valeur", "Unite", "Tolerance"],
        ["T-001", "25.4", "deg C", "+/- 0.5"],
        ["P-101", "1013.2", "hPa", "+/- 2.0"],
        ["F-202", "1.245", "m3/h", "+/- 0.010"],
        ["V-303", "230.0", "V", "+/- 5.0"],
        ["I-404", "2.450", "A", "+/- 0.005"],
    ]

    y = 100
    col_widths = [80, 90, 80, 90]
    x_start = 72
    row_h = 22

    for ri, row in enumerate(rows):
        x = x_start
        for ci, cell in enumerate(row):
            # Rectangle de la cellule
            rect = fitz.Rect(x, y, x + col_widths[ci], y + row_h)
            page.draw_rect(rect, color=(0, 0, 0), width=0.5)
            # Texte centre
            page.insert_text((x + 6, y + 14), cell,
                             fontname="helv",
                             fontsize=10)
            x += col_widths[ci]
        y += row_h

    # 2e tableau
    y += 30
    page.insert_text((72, y), "Releve des etalonnages", fontsize=14)
    y += 25
    rows2 = [
        ["Date", "Operateur", "Equipement", "Resultat"],
        ["2026-01-15", "J. Dupond", "Multimetre Fluke 87V", "OK"],
        ["2026-02-20", "M. Martin", "Manometre WIKA", "OK"],
        ["2026-03-10", "C. Bernard", "Sonde Pt100", "Derive < 0.1 %"],
    ]
    col_widths2 = [80, 80, 130, 90]
    for ri, row in enumerate(rows2):
        x = x_start
        for ci, cell in enumerate(row):
            rect = fitz.Rect(x, y, x + col_widths2[ci], y + row_h)
            page.draw_rect(rect, color=(0, 0, 0), width=0.5)
            page.insert_text((x + 6, y + 14), cell,
                             fontname="helv",
                             fontsize=10)
            x += col_widths2[ci]
        y += row_h

    doc.save(str(out))
    doc.close()
    return out


def make_with_toc() -> Path:
    """PDF avec table des matieres pour T8 split bookmarks (T-107)."""
    out = INPUTS_DIR / "input_with_toc.pdf"
    doc = fitz.open()
    chapters = [
        ("1. Introduction", "Contexte du systeme I&C"),
        ("2. Architecture", "Schema bloc des systemes critiques"),
        ("3. Capteurs", "Inventaire des capteurs et leurs specifications"),
        ("4. Validation", "Procedure de qualification operationnelle"),
        ("5. Conclusion", "Bilan et perspectives"),
    ]
    for title, content in chapters:
        page = doc.new_page()
        page.insert_text((72, 80), title, fontsize=20)
        page.insert_text((72, 140), content, fontsize=12)
        # Quelques pages de contenu
        for sub in range(2):
            sub_page = doc.new_page()
            sub_page.insert_text((72, 80), f"{title} (suite {sub + 1})", fontsize=14)
            sub_page.insert_text((72, 130), "Contenu detaille...", fontsize=11)

    # Construire la TOC
    toc = []
    page_num = 1
    for title, _ in chapters:
        toc.append([1, title, page_num])
        page_num += 3  # 1 page intro + 2 pages contenu

    doc.set_toc(toc)
    doc.save(str(out))
    doc.close()
    return out


def make_with_doi() -> Path:
    """PDF avec DOI dans le texte pour R1 CrossRef (T-110)."""
    out = INPUTS_DIR / "input_with_doi.pdf"
    doc = fitz.open()
    page = doc.new_page()

    page.insert_text((72, 72), "Article scientifique de demonstration", fontsize=18)
    page.insert_text(
        (72, 110),
        "Auteurs : Marie Curie, Pierre Curie",
        fontsize=12,
    )
    page.insert_text(
        (72, 135),
        "Journal : Physical Review Letters, 2026",
        fontsize=12,
    )
    page.insert_text(
        (72, 170),
        "DOI: 10.1103/PhysRevLett.999.012345",
        fontsize=12,
    )
    page.insert_text(
        (72, 230),
        "Abstract: Demonstration de l'extraction de DOI pour le module Renommeur R1.",
        fontsize=11,
    )
    page.insert_text(
        (72, 260),
        "Le DOI ci-dessus permet d'enrichir les metadonnees via api.crossref.org.",
        fontsize=11,
    )

    doc.set_metadata({
        "title": "Article test DOI",
        "author": "Curie, Marie; Curie, Pierre",
        "subject": "Test extraction CrossRef R1",
    })
    doc.save(str(out))
    doc.close()
    return out


def make_words_glossary() -> Path:
    """Excel pour H2 import de mots (T-111 / REQ-IN-21)."""
    from openpyxl import Workbook
    out = INPUTS_DIR / "words_glossary.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Glossaire"
    ws.append(["word", "color", "category", "style", "case_sensitive", "whole_word"])
    rows = [
        ("confidentiel", "#FFFF00", "Sensible", "highlight", False, True),
        ("urgent", "#FF6B6B", "Priorite", "highlight", False, True),
        ("approuve", "#90EE90", "Validation", "highlight", False, True),
        ("rejete", "#FFA500", "Validation", "strikeout", False, True),
        ("revision", "#ADD8E6", "Process", "underline", False, True),
        ("ATTENTION", "#FF0000", "Critique", "highlight", True, True),
        ("note", "#DDA0DD", "Info", "squiggly", False, True),
        ("Section", "#90EE90", "Structure", "underline", True, False),
    ]
    for row in rows:
        ws.append(row)
    wb.save(out)
    return out


def make_annotations_batch() -> Path:
    """CSV pour A5 annotations batch (T-112 / REQ-IN-22)."""
    out = INPUTS_DIR / "annotations_batch.csv"
    rows = [
        "file,type,page,x,y,width,height,text,color,opacity,author,anchor_text",
        # 3 annotations sur la page 1 du PDF cible (default_pdf)
        ",text,1,100,150,150,40,Note importante,#FFFF00,0.8,QA-Tester,",
        ",highlight,1,72,200,400,20,,#FF6B6B,0.5,QA-Tester,",
        ",freetext,1,100,250,300,60,Commentaire de revision,#90EE90,0.7,QA-Tester,",
        # 1 annotation ancree sur un texte
        ",highlight,1,0,0,0,0,,#FFA500,0.6,QA-Tester,confidentiel",
        # 1 annotation sur page 2
        ",text,2,50,80,150,40,A verifier,#ADD8E6,0.8,QA-Tester,",
    ]
    out.write_text("\n".join(rows), encoding="utf-8")
    return out


def make_form_data() -> Path:
    """Excel pour A7 form fill batch (T-113 / REQ-IN-23)."""
    from openpyxl import Workbook
    out = INPUTS_DIR / "form_data.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Donnees"
    # Champs typiques d'un formulaire AcroForm de test
    ws.append(["nom", "prenom", "date", "service", "matricule"])
    rows = [
        ("Dupond", "Jean", "2026-01-15", "Maintenance", "M-001"),
        ("Martin", "Marie", "2026-01-16", "Operations", "O-002"),
        ("Bernard", "Pierre", "2026-01-17", "Qualite", "Q-003"),
        ("Durand", "Sophie", "2026-01-18", "Securite", "S-004"),
    ]
    for row in rows:
        ws.append(row)
    wb.save(out)
    return out


def make_logo() -> Path:
    """PNG logo pour T22 filigrane image (T-114 / REQ-IN-24)."""
    from PIL import Image, ImageDraw, ImageFont
    out = INPUTS_DIR / "logo.png"
    # Logo 200x80 sur fond transparent avec texte
    img = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Cadre rouge transparent
    draw.rectangle([5, 5, 295, 95], outline=(200, 30, 30, 255), width=3)
    # Texte CONFIDENTIEL
    try:
        font = ImageFont.truetype("arial.ttf", 36)
    except OSError:
        font = ImageFont.load_default()
    draw.text((40, 32), "CONFIDENTIEL", fill=(200, 30, 30, 180), font=font)
    img.save(out, "PNG")
    return out


def main() -> None:
    INPUTS_DIR.mkdir(parents=True, exist_ok=True)
    print("Generation des inputs manquants pour la suite de qualification :")
    generators = (
        make_special_chars,
        make_limite_basse,
        make_limite_haute,
        # Audit Lot — inputs pour features T1/T2/T8/R1/H2/A5/A7/T22
        make_scanned,
        make_tables,
        make_with_toc,
        make_with_doi,
        make_words_glossary,
        make_annotations_batch,
        make_form_data,
        make_logo,
    )
    for fn in generators:
        try:
            out = fn()
            size_kb = out.stat().st_size / 1024
            print(f"  OK : {out.name}  ({size_kb:.1f} KB)")
        except Exception as e:  # noqa: BLE001
            print(f"  KO : {fn.__name__}  ({e})")


if __name__ == "__main__":
    main()
