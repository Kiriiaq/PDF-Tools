"""CrossRef metadata enrichment (R1) — Audit Lot Phase 6.

Interroge l'API publique CrossRef pour enrichir les metadonnees
d'un PDF a partir de son DOI. Cache local en JSON pour eviter
les requetes repetees.

Politeness pool : le User-Agent inclut un mailto comme recommande
par CrossRef (https://api.crossref.org/swagger-ui/index.html).

Dependance optionnelle : ``requests``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING

try:
    import requests

    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False

if TYPE_CHECKING:
    from .renamer import PDFMetadataExtended


DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE)


def get_cache_dir() -> Path:
    """Retourne le dossier de cache CrossRef."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~/.PDFToolsPro")
    folder = Path(base) / "PDFToolsPro" / "crossref_cache"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def extract_doi(text: str) -> str | None:
    """Extrait le 1er DOI valide d'un texte."""
    if not text:
        return None
    m = DOI_RE.search(text)
    return m.group(0).rstrip(".,)") if m else None


def fetch_crossref(
    doi: str,
    email: str = "contact@pdftools.app",
    timeout: float = 10.0,
    use_cache: bool = True,
) -> dict | None:
    """Recupere les metadonnees CrossRef pour un DOI.

    Returns:
        Dict ``message`` de la reponse CrossRef, ou None si echec.
    """
    if not doi or not _REQUESTS_AVAILABLE:
        return None

    cache_dir = get_cache_dir()
    cache_file = cache_dir / f"{hashlib.md5(doi.encode()).hexdigest()}.json"

    if use_cache and cache_file.exists():
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass

    headers = {"User-Agent": f"PDFToolsPro/1.0 (mailto:{email})"}
    try:
        response = requests.get(
            f"https://api.crossref.org/works/{doi}",
            headers=headers,
            timeout=timeout,
        )
        response.raise_for_status()
        message = response.json().get("message", {})
        if use_cache:
            try:
                cache_file.write_text(
                    json.dumps(message, ensure_ascii=False), encoding="utf-8"
                )
            except OSError:
                pass
        return message
    except Exception:  # noqa: BLE001
        return None


def enrich_metadata(
    metadata: "PDFMetadataExtended",
    email: str = "contact@pdftools.app",
) -> "PDFMetadataExtended":
    """Enrichit ``metadata`` via CrossRef si DOI present.

    Les valeurs CrossRef ecrasent les valeurs locales (CrossRef =
    source canonique). En cas d'echec reseau, retourne metadata
    inchangee.
    """
    if not metadata.doi:
        return metadata

    data = fetch_crossref(metadata.doi, email=email)
    if not data:
        return metadata

    # Titre
    titles = data.get("title", [])
    if isinstance(titles, list) and titles:
        metadata.title = titles[0]

    # Auteurs
    authors = data.get("author", [])
    if authors and isinstance(authors, list):
        formatted: list[str] = []
        for a in authors:
            given = a.get("given", "")
            family = a.get("family", "")
            if family:
                formatted.append(f"{family}, {given}".strip(", "))
        if formatted:
            metadata.authors = formatted

    # Journal
    container = data.get("container-title", [])
    if isinstance(container, list) and container:
        metadata.journal = container[0]
    short_container = data.get("short-container-title", [])
    if isinstance(short_container, list) and short_container:
        metadata.journal_abbr = short_container[0]

    # Annee / mois
    issued = data.get("issued", {})
    date_parts = issued.get("date-parts", [[]])
    if date_parts and date_parts[0]:
        parts = date_parts[0]
        if len(parts) >= 1:
            metadata.year = str(parts[0])
        if len(parts) >= 2:
            metadata.month = f"{parts[1]:02d}"

    return metadata


def is_available() -> bool:
    """Indique si CrossRef est utilisable (requests installe)."""
    return _REQUESTS_AVAILABLE
