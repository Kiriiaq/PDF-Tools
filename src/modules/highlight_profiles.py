"""Highlight profiles (H1) — Audit Lot Phase 5.

Profils multi-listes x multi-couleurs : un passage unique sur un
PDF surligne plusieurs categories (Risques en rouge, Definitions
en vert, etc.) avec une politique de collision configurable.

Persistence : JSON dans ``%APPDATA%/PDFToolsPro/profiles/``.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .highlighter import HighlightWord


@dataclass
class HighlightList:
    """Une liste de mots avec sa couleur et son style."""

    name: str
    color: str = "#FFFF00"
    words: list[str] = field(default_factory=list)
    case_sensitive: bool = False
    whole_word: bool = True
    style: str = "highlight"  # H5
    match_mode: str = "exact"  # H3
    comment_template: str | None = None  # H6


@dataclass
class HighlightProfile:
    """Profil = collection de listes + politique de collision.

    Politiques de collision (pour un mot present dans plusieurs listes) :
        - ``priority`` : la 1re liste de la collection gagne
        - ``last``     : la derniere liste gagne
        - ``multi``    : on applique les deux (chevauchement de couleurs)
    """

    name: str
    lists: list[HighlightList] = field(default_factory=list)
    collision: str = "priority"
    description: str = ""

    def to_words(self) -> list[HighlightWord]:
        """Convertit le profil en liste plate de HighlightWord."""
        words: list[HighlightWord] = []
        for lst in self.lists:
            for w in lst.words:
                words.append(
                    HighlightWord(
                        word=w,
                        color=lst.color,
                        case_sensitive=lst.case_sensitive,
                        whole_word=lst.whole_word,
                        style=lst.style,
                        match_mode=lst.match_mode,
                        comment_template=lst.comment_template,
                        category=lst.name,
                    )
                )
        return words


def get_profiles_dir() -> Path:
    """Retourne le dossier de stockage des profils utilisateur."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~/.PDFToolsPro")
    folder = Path(base) / "PDFToolsPro" / "highlight_profiles"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_profile(profile: HighlightProfile, path: str | None = None) -> str:
    """Persiste un profil en JSON. Retourne le chemin du fichier."""
    target = Path(path) if path else (get_profiles_dir() / f"{profile.name}.json")
    data = {
        "name": profile.name,
        "description": profile.description,
        "collision": profile.collision,
        "lists": [
            {
                "name": lst.name,
                "color": lst.color,
                "words": lst.words,
                "case_sensitive": lst.case_sensitive,
                "whole_word": lst.whole_word,
                "style": lst.style,
                "match_mode": lst.match_mode,
                "comment_template": lst.comment_template,
            }
            for lst in profile.lists
        ],
    }
    target.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(target)


def load_profile(path_or_name: str) -> HighlightProfile:
    """Charge un profil depuis un chemin ou un nom (cherche dans dir defaut)."""
    p = Path(path_or_name)
    if not p.exists():
        p = get_profiles_dir() / f"{path_or_name}.json"
    raw: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    return HighlightProfile(
        name=raw["name"],
        description=raw.get("description", ""),
        collision=raw.get("collision", "priority"),
        lists=[
            HighlightList(
                name=lst["name"],
                color=lst.get("color", "#FFFF00"),
                words=list(lst.get("words", [])),
                case_sensitive=bool(lst.get("case_sensitive", False)),
                whole_word=bool(lst.get("whole_word", True)),
                style=lst.get("style", "highlight"),
                match_mode=lst.get("match_mode", "exact"),
                comment_template=lst.get("comment_template"),
            )
            for lst in raw.get("lists", [])
        ],
    )


def list_profiles() -> list[str]:
    """Retourne les noms de profils disponibles dans le dossier defaut."""
    return [p.stem for p in get_profiles_dir().glob("*.json")]


# ============================================================
# Profils livres par defaut (academique / juridique / medical)
# ============================================================


def builtin_profiles() -> dict[str, HighlightProfile]:
    """Retourne les profils livres avec PDF Tools."""
    return {
        "academique": HighlightProfile(
            name="academique",
            description="Profil par defaut pour le review d'articles scientifiques",
            lists=[
                HighlightList(
                    name="Important",
                    color="#FFFF00",
                    words=[],
                    style="highlight",
                ),
                HighlightList(
                    name="Definition",
                    color="#90EE90",
                    words=[],
                    style="underline",
                ),
                HighlightList(
                    name="Question",
                    color="#FFA500",
                    words=[],
                    style="squiggly",
                    comment_template="A clarifier: {word} (p.{page})",
                ),
            ],
        ),
        "juridique": HighlightProfile(
            name="juridique",
            description="Profil pour revue de contrats / clauses",
            lists=[
                HighlightList(
                    name="Risque",
                    color="#FF6B6B",
                    words=["resiliation", "force majeure", "penalite", "indemnite"],
                    style="highlight",
                    comment_template="Risque a evaluer: {word}",
                ),
                HighlightList(
                    name="Obligation",
                    color="#FFFF00",
                    words=["doit", "obligation", "engage"],
                    style="highlight",
                ),
                HighlightList(
                    name="Definition",
                    color="#90EE90",
                    words=["designe", "signifie", "entend par"],
                    style="underline",
                ),
            ],
        ),
        "medical": HighlightProfile(
            name="medical",
            description="Profil pour revue de protocoles / dossiers cliniques",
            lists=[
                HighlightList(
                    name="Posologie",
                    color="#FF6B6B",
                    words=["mg/jour", "mg/kg", "perfusion", "intraveineuse"],
                    style="highlight",
                ),
                HighlightList(
                    name="Contre-indication",
                    color="#FFA500",
                    words=["contre-indique", "incompatible", "allergie"],
                    style="highlight",
                ),
            ],
        ),
    }
