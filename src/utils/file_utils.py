"""
File utility functions for PDF Tools Pro.
"""

import sys
import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
from datetime import datetime


def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and PyInstaller .exe."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath(os.path.dirname(__file__)), '..', '..', relative_path)


class FileUtils:
    """Utility class for file operations."""

    SUPPORTED_PDF_EXTENSIONS = {'.pdf'}
    SUPPORTED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.tiff', '.tif', '.bmp', '.gif'}
    SUPPORTED_OFFICE_EXTENSIONS = {'.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'}

    @staticmethod
    def is_pdf(path: str) -> bool:
        """Check if file is a PDF."""
        return Path(path).suffix.lower() in FileUtils.SUPPORTED_PDF_EXTENSIONS

    @staticmethod
    def is_image(path: str) -> bool:
        """Check if file is an image."""
        return Path(path).suffix.lower() in FileUtils.SUPPORTED_IMAGE_EXTENSIONS

    @staticmethod
    def is_office(path: str) -> bool:
        """Check if file is an Office document."""
        return Path(path).suffix.lower() in FileUtils.SUPPORTED_OFFICE_EXTENSIONS

    @staticmethod
    def get_pdf_files(folder: str, recursive: bool = False) -> List[str]:
        """Get all PDF files in a folder."""
        pdf_files = []

        if recursive:
            for root, _, files in os.walk(folder):
                for file in files:
                    if FileUtils.is_pdf(file):
                        pdf_files.append(os.path.join(root, file))
        else:
            for file in os.listdir(folder):
                path = os.path.join(folder, file)
                if os.path.isfile(path) and FileUtils.is_pdf(file):
                    pdf_files.append(path)

        return sorted(pdf_files)

    @staticmethod
    def get_image_files(folder: str, recursive: bool = False) -> List[str]:
        """Get all image files in a folder."""
        image_files = []

        if recursive:
            for root, _, files in os.walk(folder):
                for file in files:
                    if FileUtils.is_image(file):
                        image_files.append(os.path.join(root, file))
        else:
            for file in os.listdir(folder):
                path = os.path.join(folder, file)
                if os.path.isfile(path) and FileUtils.is_image(file):
                    image_files.append(path)

        return sorted(image_files)

    @staticmethod
    def ensure_dir(path: str) -> str:
        """Ensure directory exists, create if not."""
        Path(path).mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def get_unique_path(path: str) -> str:
        """Get unique file path, adding suffix if exists."""
        if not os.path.exists(path):
            return path

        base = Path(path)
        stem = base.stem
        suffix = base.suffix
        parent = base.parent
        counter = 1

        while os.path.exists(path):
            path = str(parent / f"{stem}_{counter}{suffix}")
            counter += 1

        return path

    @staticmethod
    def get_temp_path(extension: str = ".pdf") -> str:
        """Get temporary file path."""
        fd, path = tempfile.mkstemp(suffix=extension)
        os.close(fd)
        return path

    @staticmethod
    def get_temp_dir() -> str:
        """Get temporary directory."""
        return tempfile.mkdtemp()

    @staticmethod
    def safe_delete(path: str) -> bool:
        """Safely delete file or directory."""
        try:
            if os.path.isfile(path):
                os.remove(path)
            elif os.path.isdir(path):
                shutil.rmtree(path)
            return True
        except Exception:
            return False

    @staticmethod
    def copy_file(src: str, dst: str) -> bool:
        """Copy file to destination."""
        try:
            shutil.copy2(src, dst)
            return True
        except Exception:
            return False

    @staticmethod
    def move_file(src: str, dst: str) -> bool:
        """Move file to destination."""
        try:
            shutil.move(src, dst)
            return True
        except Exception:
            return False

    @staticmethod
    def get_file_info(path: str) -> dict:
        """Get file information."""
        try:
            stat = os.stat(path)
            return {
                "name": os.path.basename(path),
                "path": path,
                "size": stat.st_size,
                "size_formatted": FileUtils.format_size(stat.st_size),
                "created": datetime.fromtimestamp(stat.st_ctime),
                "modified": datetime.fromtimestamp(stat.st_mtime),
                "extension": Path(path).suffix.lower()
            }
        except Exception:
            return {}

    @staticmethod
    def format_size(size: int) -> str:
        """Format file size to human readable."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    @staticmethod
    def sanitize_filename(filename: str, replacement: str = "_") -> str:
        """Sanitize filename by removing invalid characters."""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, replacement)

        # Remove leading/trailing spaces and dots
        filename = filename.strip('. ')

        # Limit length
        max_length = 200
        if len(filename) > max_length:
            name, ext = os.path.splitext(filename)
            filename = name[:max_length - len(ext)] + ext

        return filename or "unnamed"

    @staticmethod
    def get_output_path(input_path: str, suffix: str = "_output",
                        output_dir: Optional[str] = None,
                        extension: Optional[str] = None) -> str:
        """Generate output path from input path."""
        path = Path(input_path)
        name = path.stem + suffix
        ext = extension or path.suffix

        if output_dir:
            return str(Path(output_dir) / (name + ext))
        return str(path.parent / (name + ext))

    @staticmethod
    def backup_file(path: str) -> Optional[str]:
        """Create backup of file."""
        if not os.path.exists(path):
            return None

        backup_path = path + ".backup"
        counter = 1

        while os.path.exists(backup_path):
            backup_path = f"{path}.backup{counter}"
            counter += 1

        try:
            shutil.copy2(path, backup_path)
            return backup_path
        except Exception:
            return None
