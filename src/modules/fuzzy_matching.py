"""Fuzzy matching helpers (H3) — Audit Lot Phase 5.

4 niveaux de matching textuel :
    1. ``exact``       : egalite stricte (comportement actuel)
    2. ``accents``     : insensible aux accents et casse (unidecode)
    3. ``stem``        : stemming francais leger (pure python)
    4. ``levenshtein`` : distance Levenshtein <= max_distance

Le mode ``levenshtein`` necessite ``rapidfuzz`` ; les autres
modes sont pure Python.
"""

from __future__ import annotations

try:
    from unidecode import unidecode

    _UNIDECODE_AVAILABLE = True
except ImportError:
    _UNIDECODE_AVAILABLE = False

    def unidecode(s: str) -> str:  # type: ignore[no-redef]
        return s


try:
    from rapidfuzz.distance import Levenshtein

    _RAPIDFUZZ_AVAILABLE = True
except ImportError:
    _RAPIDFUZZ_AVAILABLE = False


# Suffixes francais les plus communs pour stemming naif
_FR_SUFFIXES = (
    "ements", "ement", "ations", "ation", "tions", "tion",
    "ances", "ance", "ences", "ence", "ables", "able",
    "ibles", "ible", "issent", "issant", "issons", "issez",
    "iront", "irent", "irais", "irait", "irions", "iriez",
    "aient", "aions", "aiez", "ais", "ait",
    "ant", "ent", "eut", "ions", "iez",
    "es", "er", "ez", "ee", "es",
    "s", "e",
)


def stem_fr(word: str) -> str:
    """Stemmer francais minimaliste — retire les suffixes courants.

    Pour un vrai stemmer, utiliser ``nltk.stem.snowball.FrenchStemmer``.
    Ce stub couvre les flexions verbales et nominales les plus
    frequentes sans dependance externe.
    """
    if not word:
        return word
    w = unidecode(word.lower())
    for suffix in _FR_SUFFIXES:
        if len(w) > len(suffix) + 2 and w.endswith(suffix):
            return w[: -len(suffix)]
    return w


def normalize_accents(s: str) -> str:
    """Retire accents + lowercase via unidecode (fallback : lower)."""
    return unidecode(s).lower()


def is_match(
    candidate: str,
    query: str,
    mode: str = "exact",
    max_distance: int = 2,
    case_sensitive: bool = False,
) -> bool:
    """Indique si ``candidate`` correspond a ``query`` selon le mode.

    Args:
        candidate: mot trouve dans le document.
        query: mot recherche.
        mode: ``"exact"`` | ``"accents"`` | ``"stem"`` | ``"levenshtein"``.
        max_distance: distance max en mode ``"levenshtein"``.
    """
    if not candidate or not query:
        return False

    if mode == "exact":
        return candidate == query if case_sensitive else candidate.lower() == query.lower()

    if mode == "accents":
        return normalize_accents(candidate) == normalize_accents(query)

    if mode == "stem":
        return stem_fr(candidate) == stem_fr(query)

    if mode == "levenshtein":
        if not _RAPIDFUZZ_AVAILABLE:
            # Fallback : pure python edit distance (O(n*m))
            return _pure_levenshtein(
                normalize_accents(candidate), normalize_accents(query)
            ) <= max_distance
        return (
            Levenshtein.distance(
                normalize_accents(candidate), normalize_accents(query)
            )
            <= max_distance
        )

    return False


def _pure_levenshtein(a: str, b: str) -> int:
    """Edit distance Levenshtein en pure python (fallback sans rapidfuzz)."""
    if len(a) < len(b):
        return _pure_levenshtein(b, a)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        current = [i + 1]
        for j, cb in enumerate(b):
            cost = 0 if ca == cb else 1
            current.append(min(current[j] + 1, previous[j + 1] + 1, previous[j] + cost))
        previous = current
    return previous[-1]


def find_variants(
    page_words: list[str],
    query: str,
    mode: str = "accents",
    max_distance: int = 2,
) -> list[str]:
    """Liste les variantes uniques de ``query`` presentes dans les mots."""
    found: set[str] = set()
    for w in page_words:
        if is_match(w, query, mode=mode, max_distance=max_distance):
            found.add(w)
    return sorted(found)
