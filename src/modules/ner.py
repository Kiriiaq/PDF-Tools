"""Named Entity Recognition (H4) — Audit Lot Phase 5.

Detection d'entites nommees pour surlignage automatique. Deux modes :

    - **Mode regex (default)** : zero dependance, couvre les entites
      structurees (DATE, EMAIL, PHONE, IBAN, MONEY, PERCENT, URL).
    - **Mode spaCy (optionnel)** : detection PER/LOC/ORG via modele
      ``fr_core_news_sm`` si installe (telechargement a la demande).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

try:
    import spacy

    _SPACY_AVAILABLE = True
except ImportError:
    _SPACY_AVAILABLE = False


# Couleurs par defaut pour chaque categorie d'entite
DEFAULT_ENTITY_COLORS: dict[str, str] = {
    "EMAIL": "#FFA500",
    "PHONE": "#FFFF00",
    "IBAN": "#FF6B6B",
    "DATE": "#90EE90",
    "MONEY": "#ADD8E6",
    "PERCENT": "#DDA0DD",
    "URL": "#ADD8E6",
    "PER": "#FFFF00",   # spaCy
    "LOC": "#90EE90",   # spaCy
    "ORG": "#FFA500",   # spaCy
}


# Patterns regex pour le mode "rapide" (sans modele IA)
_PATTERNS: dict[str, re.Pattern[str]] = {
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "PHONE": re.compile(
        r"\b(?:\+33|0)[1-9](?:[\s.-]?\d{2}){4}\b"
        r"|\b\+?\d{1,3}[\s.-]?\(?\d{2,4}\)?(?:[\s.-]?\d{2,4}){2,4}\b"
    ),
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){4,7}\b"),
    "DATE": re.compile(
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"
        r"|\b\d{4}-\d{2}-\d{2}\b"
        r"|\b\d{1,2}\s+(?:janvier|fevrier|mars|avril|mai|juin|juillet|"
        r"aout|septembre|octobre|novembre|decembre)\s+\d{4}\b",
        re.IGNORECASE,
    ),
    "MONEY": re.compile(
        r"\b\d{1,3}(?:[\s.,]\d{3})*(?:[.,]\d{1,2})?\s?(?:€|EUR|\$|USD|£|GBP|CHF)\b"
    ),
    "PERCENT": re.compile(r"\b\d{1,3}(?:[.,]\d{1,2})?\s?%\b"),
    "URL": re.compile(r"https?://[^\s)>\]]+"),
}


@dataclass
class Entity:
    """Une entite detectee dans un texte."""

    label: str
    text: str
    start: int
    end: int


def extract_entities_regex(text: str, categories: list[str] | None = None) -> list[Entity]:
    """Mode rapide : detection via regex pures.

    Args:
        categories: filtrer les categories. None = toutes.
    """
    targets = _PATTERNS if categories is None else {
        k: v for k, v in _PATTERNS.items() if k in categories
    }
    found: list[Entity] = []
    for label, pattern in targets.items():
        for m in pattern.finditer(text):
            found.append(Entity(label=label, text=m.group(0), start=m.start(), end=m.end()))
    # Tri par position pour rendu predictible
    found.sort(key=lambda e: e.start)
    return found


def extract_entities_spacy(
    text: str,
    model_name: str = "fr_core_news_sm",
    categories: list[str] | None = None,
) -> list[Entity]:
    """Mode complet : detection PER/LOC/ORG via spaCy.

    Raises:
        RuntimeError: si spaCy n'est pas installe ou si le modele
            n'est pas telecharge.
    """
    if not _SPACY_AVAILABLE:
        raise RuntimeError(
            "spaCy non installe. Installer via: pip install spacy && "
            f"python -m spacy download {model_name}"
        )

    try:
        nlp = spacy.load(model_name)  # type: ignore[name-defined]
    except OSError as e:
        raise RuntimeError(
            f"Modele spaCy '{model_name}' non telecharge. "
            f"Lancer: python -m spacy download {model_name}"
        ) from e

    doc = nlp(text)
    targets = set(categories) if categories else None
    found: list[Entity] = []
    for ent in doc.ents:
        if targets and ent.label_ not in targets:
            continue
        found.append(Entity(label=ent.label_, text=ent.text, start=ent.start_char, end=ent.end_char))
    return found


def get_available_categories(use_spacy: bool = False) -> list[str]:
    """Retourne les categories detectables selon le mode."""
    base = list(_PATTERNS.keys())
    if use_spacy and _SPACY_AVAILABLE:
        return base + ["PER", "LOC", "ORG"]
    return base


def is_spacy_available() -> bool:
    """Indique si spaCy est installe (le modele peut quand meme manquer)."""
    return _SPACY_AVAILABLE
