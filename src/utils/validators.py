"""
Input validation utilities for PDF Tools Pro.
"""

import os
import re
import shutil
from typing import Optional, Tuple, List, Dict, Any
from pathlib import Path
from enum import Enum
from dataclasses import dataclass


class ValidationErrorCode(Enum):
    """Standardized validation error codes."""
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    PERMISSION_DENIED_READ = "PERMISSION_DENIED_READ"
    PERMISSION_DENIED_WRITE = "PERMISSION_DENIED_WRITE"
    FILE_EMPTY = "FILE_EMPTY"
    FILE_CORRUPTED = "FILE_CORRUPTED"
    INVALID_FORMAT = "INVALID_FORMAT"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    PASSWORD_PROTECTED = "PASSWORD_PROTECTED"
    INSUFFICIENT_SPACE = "INSUFFICIENT_SPACE"
    DIRECTORY_NOT_FOUND = "DIRECTORY_NOT_FOUND"
    ENCODING_ERROR = "ENCODING_ERROR"
    INVALID_PAGE_RANGE = "INVALID_PAGE_RANGE"


@dataclass
class ValidationResult:
    """Structured validation result."""
    is_valid: bool
    error_code: Optional[ValidationErrorCode] = None
    error_message: Optional[str] = None
    warnings: List[str] = None
    file_info: Dict[str, Any] = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []
        if self.file_info is None:
            self.file_info = {}

    def to_tuple(self) -> Tuple[bool, str]:
        """Convert to legacy tuple format."""
        return self.is_valid, self.error_message or ""


class Validators:
    """Input validation utilities."""

    @staticmethod
    def validate_file_exists(path: str) -> Tuple[bool, str]:
        """Validate that file exists."""
        if not path:
            return False, "Chemin de fichier vide"
        if not os.path.exists(path):
            return False, f"Fichier non trouvé: {path}"
        if not os.path.isfile(path):
            return False, f"N'est pas un fichier: {path}"
        return True, ""

    @staticmethod
    def validate_pdf_file(path: str) -> Tuple[bool, str]:
        """Validate that file is a valid PDF."""
        valid, msg = Validators.validate_file_exists(path)
        if not valid:
            return valid, msg

        if not path.lower().endswith('.pdf'):
            return False, "Le fichier n'est pas un PDF"

        # Check PDF signature
        try:
            with open(path, 'rb') as f:
                header = f.read(8)
                if not header.startswith(b'%PDF'):
                    return False, "Fichier PDF invalide (signature manquante)"
        except Exception as e:
            return False, f"Impossible de lire le fichier: {e}"

        return True, ""

    @staticmethod
    def validate_directory(path: str, create: bool = False) -> Tuple[bool, str]:
        """Validate that directory exists."""
        if not path:
            return False, "Chemin de dossier vide"

        if not os.path.exists(path):
            if create:
                try:
                    os.makedirs(path)
                    return True, ""
                except Exception as e:
                    return False, f"Impossible de créer le dossier: {e}"
            return False, f"Dossier non trouvé: {path}"

        if not os.path.isdir(path):
            return False, f"N'est pas un dossier: {path}"

        return True, ""

    @staticmethod
    def validate_writable(path: str) -> Tuple[bool, str]:
        """Validate that path is writable."""
        parent = os.path.dirname(path) or "."

        if not os.path.exists(parent):
            return False, f"Dossier parent n'existe pas: {parent}"

        if not os.access(parent, os.W_OK):
            return False, f"Dossier non accessible en écriture: {parent}"

        return True, ""

    @staticmethod
    def validate_page_range(page_range: str, max_pages: int) -> Tuple[bool, str, List[int]]:
        """Validate and parse page range string."""
        if not page_range:
            return False, "Plage de pages vide", []

        pages = []
        try:
            parts = page_range.replace(' ', '').split(',')

            for part in parts:
                if '-' in part:
                    start, end = part.split('-')
                    start = int(start)
                    end = int(end)

                    if start < 1 or end > max_pages:
                        return False, f"Pages hors limite (1-{max_pages})", []

                    if start > end:
                        return False, "Plage invalide (début > fin)", []

                    pages.extend(range(start - 1, end))
                else:
                    page = int(part)
                    if page < 1 or page > max_pages:
                        return False, f"Page {page} hors limite (1-{max_pages})", []
                    pages.append(page - 1)

            return True, "", sorted(set(pages))

        except ValueError:
            return False, "Format de plage invalide", []

    @staticmethod
    def validate_color(color: str) -> Tuple[bool, str]:
        """Validate hex color code."""
        if not color:
            return False, "Couleur vide"

        # Remove # if present
        color = color.lstrip('#')

        # Check format
        if not re.match(r'^[0-9A-Fa-f]{6}$', color):
            return False, "Format de couleur invalide (attendu: #RRGGBB)"

        return True, ""

    @staticmethod
    def validate_password(password: str, min_length: int = 1) -> Tuple[bool, str]:
        """Validate password."""
        if len(password) < min_length:
            return False, f"Mot de passe trop court (minimum {min_length} caractères)"
        return True, ""

    @staticmethod
    def validate_filename(filename: str) -> Tuple[bool, str]:
        """Validate filename."""
        if not filename:
            return False, "Nom de fichier vide"

        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            if char in filename:
                return False, f"Caractère invalide dans le nom: {char}"

        if len(filename) > 255:
            return False, "Nom de fichier trop long (max 255 caractères)"

        return True, ""

    @staticmethod
    def validate_integer(value: str, min_val: Optional[int] = None,
                         max_val: Optional[int] = None) -> Tuple[bool, str, int]:
        """Validate integer value."""
        try:
            num = int(value)

            if min_val is not None and num < min_val:
                return False, f"Valeur trop petite (minimum {min_val})", 0

            if max_val is not None and num > max_val:
                return False, f"Valeur trop grande (maximum {max_val})", 0

            return True, "", num

        except ValueError:
            return False, "Valeur entière invalide", 0

    @staticmethod
    def validate_float(value: str, min_val: Optional[float] = None,
                       max_val: Optional[float] = None) -> Tuple[bool, str, float]:
        """Validate float value."""
        try:
            num = float(value)

            if min_val is not None and num < min_val:
                return False, f"Valeur trop petite (minimum {min_val})", 0.0

            if max_val is not None and num > max_val:
                return False, f"Valeur trop grande (maximum {max_val})", 0.0

            return True, "", num

        except ValueError:
            return False, "Valeur décimale invalide", 0.0

    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """Validate email address."""
        if not email:
            return False, "Email vide"

        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "Format d'email invalide"

        return True, ""

    @staticmethod
    def validate_url(url: str) -> Tuple[bool, str]:
        """Validate URL."""
        if not url:
            return False, "URL vide"

        pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        if not re.match(pattern, url, re.IGNORECASE):
            return False, "Format d'URL invalide"

        return True, ""

    @staticmethod
    def hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
        """Convert hex color to RGB tuple (0-1 range)."""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255
        g = int(hex_color[2:4], 16) / 255
        b = int(hex_color[4:6], 16) / 255
        return (r, g, b)

    @staticmethod
    def rgb_to_hex(r: float, g: float, b: float) -> str:
        """Convert RGB (0-1 range) to hex color."""
        return '#{:02x}{:02x}{:02x}'.format(
            int(r * 255),
            int(g * 255),
            int(b * 255)
        )


# Global utility functions

def validate_disk_space(
    path: str,
    required_mb: float = 100.0
) -> ValidationResult:
    """
    Check if there's enough disk space.

    Args:
        path: Path to check
        required_mb: Required space in MB

    Returns:
        ValidationResult with space info
    """
    try:
        path_obj = Path(path)
        check_path = path_obj if path_obj.exists() else path_obj.parent
        while not check_path.exists() and check_path.parent != check_path:
            check_path = check_path.parent

        usage = shutil.disk_usage(str(check_path))
        free_mb = usage.free / (1024 * 1024)

        if free_mb < required_mb:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.INSUFFICIENT_SPACE,
                error_message=f"Espace insuffisant: {free_mb:.1f} MB disponible, {required_mb:.1f} MB requis",
                file_info={'free_mb': free_mb, 'required_mb': required_mb}
            )

        return ValidationResult(
            is_valid=True,
            file_info={
                'free_mb': free_mb,
                'total_mb': usage.total / (1024 * 1024),
                'used_mb': usage.used / (1024 * 1024)
            }
        )

    except Exception as e:
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_READ,
            error_message=f"Impossible de vérifier l'espace: {e}"
        )


def read_file_with_encoding_fallback(
    file_path: str,
    encodings: List[str] = None
) -> Tuple[Optional[str], str, Optional[str]]:
    """
    Read a text file with automatic encoding detection.

    Args:
        file_path: Path to text file
        encodings: List of encodings to try

    Returns:
        Tuple of (content, detected_encoding, error_message)
    """
    if encodings is None:
        encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']

    path = Path(file_path)

    if not path.exists():
        return None, '', f"Fichier non trouvé: {file_path}"

    for encoding in encodings:
        try:
            with open(path, 'r', encoding=encoding) as f:
                content = f.read()
            return content, encoding, None
        except UnicodeDecodeError:
            continue
        except Exception as e:
            return None, '', f"Erreur de lecture: {e}"

    return None, '', f"Impossible de décoder avec: {encodings}"


def validate_output_path(
    file_path: str,
    required_space_mb: float = 50.0
) -> ValidationResult:
    """
    Validate output path is usable.

    Args:
        file_path: Output file path
        required_space_mb: Required space in MB

    Returns:
        ValidationResult
    """
    path = Path(file_path)
    parent = path.parent

    # Check/create parent directory
    if not parent.exists():
        try:
            parent.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.PERMISSION_DENIED_WRITE,
                error_message=f"Impossible de créer le dossier: {parent}"
            )
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                error_code=ValidationErrorCode.DIRECTORY_NOT_FOUND,
                error_message=f"Erreur création dossier: {e}"
            )

    # Check write permission
    if not os.access(parent, os.W_OK):
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_WRITE,
            error_message=f"Permission refusée: {parent}"
        )

    # Check disk space
    space_result = validate_disk_space(str(parent), required_space_mb)
    if not space_result.is_valid:
        return space_result

    # Check if file exists and is writable
    if path.exists() and not os.access(path, os.W_OK):
        return ValidationResult(
            is_valid=False,
            error_code=ValidationErrorCode.PERMISSION_DENIED_WRITE,
            error_message=f"Impossible d'écraser: {path}"
        )

    return ValidationResult(
        is_valid=True,
        file_info={'path': str(path), 'parent': str(parent)}
    )
