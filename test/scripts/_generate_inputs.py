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
        "Validation UTF-8 / I&C — industriel",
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


def main() -> None:
    INPUTS_DIR.mkdir(parents=True, exist_ok=True)
    print("Generation des inputs manquants :")
    for fn in (make_special_chars, make_limite_basse, make_limite_haute):
        out = fn()
        size_kb = out.stat().st_size / 1024
        print(f"  OK : {out.name}  ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
