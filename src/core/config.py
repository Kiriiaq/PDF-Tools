"""
Configuration management for PDF Tools Pro.
Unified configuration system using JSON.
"""

import json
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional, List
from pathlib import Path
from enum import Enum


class LogLevel(Enum):
    """Log level enumeration."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass
class AppSettings:
    """Application settings dataclass."""
    # General
    theme: str = "dark"
    language: str = "fr"

    # Processing
    continue_on_error: bool = True
    max_workers: int = 4

    # Logging
    log_level: str = "INFO"
    save_logs: bool = True
    log_dir: str = ""

    # UI
    window_width: int = 1400
    window_height: int = 900
    sidebar_expanded: bool = True

    # Modules settings
    annotator: Dict[str, Any] = field(default_factory=lambda: {
        "default_font_size": 12,
        "default_color": "#FFFF00",
        "default_opacity": 0.8
    })

    extractor: Dict[str, Any] = field(default_factory=lambda: {
        "include_screenshots": True,
        "screenshot_context_px": 300,
        "export_format": "xlsx"
    })

    highlighter: Dict[str, Any] = field(default_factory=lambda: {
        "default_colors": ["#FFFF00", "#90EE90", "#ADD8E6"],
        "case_sensitive": False
    })

    renamer: Dict[str, Any] = field(default_factory=lambda: {
        "template": "{YYYY} - {A3etal} - {T}",
        "handle_duplicates": True
    })

    toolkit: Dict[str, Any] = field(default_factory=lambda: {
        "compression_level": "medium",
        "image_quality": 85,
        "ocr_enabled": False
    })

    # Recent files
    recent_files: List[str] = field(default_factory=list)
    recent_folders: List[str] = field(default_factory=list)


class Config:
    """Configuration manager with JSON persistence."""

    CONFIG_DIR = Path.home() / ".PDFToolsPro"
    CONFIG_FILE = CONFIG_DIR / "config.json"
    MAX_RECENT = 10

    _instance: Optional['Config'] = None
    _settings: Optional[AppSettings] = None

    def __new__(cls):
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        """Initialize configuration."""
        self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self._settings = self._load()

        # Set default log directory
        if not self._settings.log_dir:
            self._settings.log_dir = str(self.CONFIG_DIR / "logs")
            Path(self._settings.log_dir).mkdir(parents=True, exist_ok=True)

    def _load(self) -> AppSettings:
        """Load configuration from file."""
        if self.CONFIG_FILE.exists():
            try:
                with open(self.CONFIG_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return AppSettings(**data)
            except (json.JSONDecodeError, TypeError):
                pass
        return AppSettings()

    def save(self):
        """Save configuration to file."""
        with open(self.CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(asdict(self._settings), f, indent=2, ensure_ascii=False)

    @property
    def settings(self) -> AppSettings:
        """Get current settings."""
        return self._settings

    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value by key."""
        return getattr(self._settings, key, default)

    def set(self, key: str, value: Any):
        """Set a setting value."""
        if hasattr(self._settings, key):
            setattr(self._settings, key, value)
            self.save()

    def add_recent_file(self, path: str):
        """Add a file to recent files list."""
        if path in self._settings.recent_files:
            self._settings.recent_files.remove(path)
        self._settings.recent_files.insert(0, path)
        self._settings.recent_files = self._settings.recent_files[:self.MAX_RECENT]
        self.save()

    def add_recent_folder(self, path: str):
        """Add a folder to recent folders list."""
        if path in self._settings.recent_folders:
            self._settings.recent_folders.remove(path)
        self._settings.recent_folders.insert(0, path)
        self._settings.recent_folders = self._settings.recent_folders[:self.MAX_RECENT]
        self.save()

    def get_module_settings(self, module: str) -> Dict[str, Any]:
        """Get settings for a specific module."""
        return getattr(self._settings, module, {})

    def update_module_settings(self, module: str, settings: Dict[str, Any]):
        """Update settings for a specific module."""
        current = getattr(self._settings, module, {})
        current.update(settings)
        setattr(self._settings, module, current)
        self.save()

    def reset_to_defaults(self):
        """Reset all settings to defaults."""
        self._settings = AppSettings()
        self.save()
