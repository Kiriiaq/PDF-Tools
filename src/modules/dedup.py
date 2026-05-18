"""Duplicate detection (R8) — Audit Lot Phase 6.

4 niveaux de detection de doublons :
    1. ``hash``  : SHA-256 du fichier (doublons exacts, le plus rapide)
    2. ``doi``   : meme DOI extrait (doublons logiques)
    3. ``title`` : similarite >= 95% sur le titre normalise
    4. ``text``  : similarite sur les 5000 premiers chars

Les niveaux 3 et 4 utilisent rapidfuzz si disponible, sinon
fallback pure-python (plus lent).
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Any

try:
    import fitz

    _FITZ_AVAILABLE = True
except ImportError:
    _FITZ_AVAILABLE = False

try:
    from rapidfuzz import fuzz

    _RAPIDFUZZ_AVAILABLE = True
except ImportError:
    _RAPIDFUZZ_AVAILABLE = False

if TYPE_CHECKING:
    from .renamer import PDFRenamer


def file_sha256(path: str, chunk_size: int = 65536) -> str:
    """SHA-256 streaming d'un fichier."""
    h = sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_snippet(path: str, max_chars: int = 5000) -> str:
    """Extrait les N premiers caracteres de texte d'un PDF."""
    if not _FITZ_AVAILABLE:
        return ""
    try:
        doc = fitz.open(path)
        try:
            buf: list[str] = []
            count = 0
            for page in doc:
                t = page.get_text("text")
                if not t:
                    continue
                buf.append(t)
                count += len(t)
                if count >= max_chars:
                    break
            return "".join(buf)[:max_chars]
        finally:
            doc.close()
    except Exception:  # noqa: BLE001
        return ""


def _similar(a: str, b: str) -> float:
    """Score de similarite 0-100 entre deux chaines."""
    if not a or not b:
        return 0.0
    if _RAPIDFUZZ_AVAILABLE:
        return float(fuzz.token_set_ratio(a, b))
    # Fallback : Jaccard sur les tokens
    set_a = set(a.lower().split())
    set_b = set(b.lower().split())
    if not set_a or not set_b:
        return 0.0
    return 100.0 * len(set_a & set_b) / len(set_a | set_b)


def _cluster_similar(
    items: dict[str, str],
    threshold: float = 95.0,
) -> list[list[str]]:
    """Regroupe par similarite >= ``threshold``.

    Algorithme O(n²) suffisant pour <500 fichiers. Pour de plus gros
    corpus, prevoir un index (simhash, MinHash).
    """
    paths = list(items.keys())
    n = len(paths)
    visited: set[int] = set()
    groups: list[list[str]] = []
    for i in range(n):
        if i in visited:
            continue
        group = [paths[i]]
        visited.add(i)
        for j in range(i + 1, n):
            if j in visited:
                continue
            if _similar(items[paths[i]], items[paths[j]]) >= threshold:
                group.append(paths[j])
                visited.add(j)
        if len(group) > 1:
            groups.append(group)
    return groups


def find_duplicates(
    files: list[str],
    level: str = "hash",
    renamer: "PDFRenamer | None" = None,
) -> list[list[str]]:
    """Trouve les doublons selon ``level``.

    Args:
        files: liste de chemins PDF.
        level: ``"hash"`` | ``"doi"`` | ``"title"`` | ``"text"``.
        renamer: PDFRenamer (necessaire pour ``doi`` et ``title``,
            sinon utilise un extracteur basique).
    """
    if not files:
        return []

    if level == "hash":
        buckets: dict[str, list[str]] = {}
        for f in files:
            try:
                h = file_sha256(f)
                buckets.setdefault(h, []).append(f)
            except OSError:
                continue
        return [v for v in buckets.values() if len(v) > 1]

    if level == "doi":
        from . import crossref

        doi_map: dict[str, list[str]] = {}
        for f in files:
            doi: str | None = None
            if renamer:
                try:
                    meta = renamer.extract_metadata(f)
                    doi = meta.doi or None
                except Exception:  # noqa: BLE001
                    doi = None
            if not doi:
                snippet = _extract_snippet(f, max_chars=2000)
                doi = crossref.extract_doi(snippet)
            if doi:
                doi_map.setdefault(doi.lower(), []).append(f)
        return [v for v in doi_map.values() if len(v) > 1]

    if level == "title":
        titles: dict[str, str] = {}
        for f in files:
            if renamer:
                try:
                    meta = renamer.extract_metadata(f)
                    titles[f] = (meta.title or Path(f).stem).strip().lower()
                except Exception:  # noqa: BLE001
                    titles[f] = Path(f).stem.lower()
            else:
                titles[f] = Path(f).stem.lower()
        return _cluster_similar(titles, threshold=95.0)

    if level == "text":
        snippets: dict[str, str] = {}
        for f in files:
            snippets[f] = _extract_snippet(f, max_chars=5000)
        return _cluster_similar(snippets, threshold=90.0)

    return []


def recommend_keep(
    group: list[str],
    strategy: str = "newest",
) -> tuple[str, list[str]]:
    """Recommande le fichier a garder dans un groupe.

    Args:
        strategy: ``"newest"`` (mtime), ``"largest"`` (taille),
            ``"shortest_name"``.

    Returns:
        ``(keep, to_remove)``
    """
    if not group:
        return "", []

    if strategy == "newest":
        keep = max(group, key=lambda p: Path(p).stat().st_mtime)
    elif strategy == "largest":
        keep = max(group, key=lambda p: Path(p).stat().st_size)
    elif strategy == "shortest_name":
        keep = min(group, key=lambda p: len(Path(p).name))
    else:
        keep = group[0]

    return keep, [f for f in group if f != keep]
