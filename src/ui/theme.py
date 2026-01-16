"""
Theme and styling for PDF Tools Pro.
Modern dark theme configuration.
"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class Colors:
    """Color palette for the application."""
    # Primary colors
    primary: str = "#3B82F6"  # Blue
    primary_hover: str = "#2563EB"
    primary_dark: str = "#1D4ED8"

    # Secondary colors
    secondary: str = "#6366F1"  # Indigo
    secondary_hover: str = "#4F46E5"

    # Accent colors
    accent: str = "#8B5CF6"  # Purple
    success: str = "#22C55E"  # Green
    warning: str = "#F59E0B"  # Amber
    error: str = "#EF4444"  # Red
    info: str = "#3B82F6"  # Blue

    # Background colors
    bg_dark: str = "#0F172A"  # Slate 900
    bg_medium: str = "#1E293B"  # Slate 800
    bg_light: str = "#334155"  # Slate 700
    bg_hover: str = "#475569"  # Slate 600

    # Surface colors
    surface: str = "#1E293B"
    surface_hover: str = "#334155"
    surface_active: str = "#475569"

    # Text colors
    text_primary: str = "#F8FAFC"  # Slate 50
    text_secondary: str = "#CBD5E1"  # Slate 300
    text_muted: str = "#94A3B8"  # Slate 400
    text_disabled: str = "#64748B"  # Slate 500

    # Border colors
    border: str = "#334155"
    border_light: str = "#475569"

    # Status colors for workflow
    status_pending: str = "#64748B"  # Gray
    status_running: str = "#3B82F6"  # Blue
    status_success: str = "#22C55E"  # Green
    status_error: str = "#EF4444"  # Red
    status_warning: str = "#F59E0B"  # Amber
    status_skipped: str = "#6B7280"  # Gray


@dataclass
class Fonts:
    """Font configuration."""
    family: str = "Segoe UI"
    family_mono: str = "Consolas"

    size_xs: int = 10
    size_sm: int = 11
    size_md: int = 12
    size_lg: int = 14
    size_xl: int = 16
    size_2xl: int = 20
    size_3xl: int = 24

    weight_normal: str = "normal"
    weight_bold: str = "bold"


@dataclass
class Spacing:
    """Spacing and padding values."""
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32


@dataclass
class Radius:
    """Border radius values."""
    sm: int = 4
    md: int = 6
    lg: int = 8
    xl: int = 12
    full: int = 9999


class Theme:
    """Application theme configuration."""

    def __init__(self, dark_mode: bool = True):
        """Initialize theme."""
        self.dark_mode = dark_mode
        self.colors = Colors()
        self.fonts = Fonts()
        self.spacing = Spacing()
        self.radius = Radius()

    def get_ctk_config(self) -> Dict[str, Any]:
        """Get CustomTkinter configuration."""
        return {
            "appearance_mode": "dark" if self.dark_mode else "light",
            "default_color_theme": "blue"
        }

    def get_widget_styles(self) -> Dict[str, Dict[str, Any]]:
        """Get widget style configurations."""
        c = self.colors
        f = self.fonts
        s = self.spacing

        return {
            "frame": {
                "fg_color": c.bg_medium,
                "corner_radius": self.radius.lg
            },
            "frame_dark": {
                "fg_color": c.bg_dark,
                "corner_radius": self.radius.lg
            },
            "button_primary": {
                "fg_color": c.primary,
                "hover_color": c.primary_hover,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md)
            },
            "button_secondary": {
                "fg_color": c.surface,
                "hover_color": c.surface_hover,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "border_width": 1,
                "border_color": c.border,
                "font": (f.family, f.size_md)
            },
            "button_danger": {
                "fg_color": c.error,
                "hover_color": "#DC2626",
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md)
            },
            "button_success": {
                "fg_color": c.success,
                "hover_color": "#16A34A",
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md)
            },
            "entry": {
                "fg_color": c.bg_light,
                "border_color": c.border,
                "text_color": c.text_primary,
                "placeholder_text_color": c.text_muted,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md)
            },
            "label": {
                "text_color": c.text_primary,
                "font": (f.family, f.size_md)
            },
            "label_secondary": {
                "text_color": c.text_secondary,
                "font": (f.family, f.size_sm)
            },
            "label_title": {
                "text_color": c.text_primary,
                "font": (f.family, f.size_xl, f.weight_bold)
            },
            "checkbox": {
                "fg_color": c.primary,
                "hover_color": c.primary_hover,
                "border_color": c.border,
                "text_color": c.text_primary,
                "font": (f.family, f.size_md)
            },
            "switch": {
                "fg_color": c.bg_light,
                "progress_color": c.primary,
                "button_color": c.text_primary,
                "button_hover_color": c.text_secondary
            },
            "dropdown": {
                "fg_color": c.bg_light,
                "button_color": c.primary,
                "button_hover_color": c.primary_hover,
                "dropdown_fg_color": c.surface,
                "dropdown_hover_color": c.surface_hover,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md)
            },
            "textbox": {
                "fg_color": c.bg_light,
                "border_color": c.border,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family_mono, f.size_sm)
            },
            "progressbar": {
                "fg_color": c.bg_light,
                "progress_color": c.primary,
                "corner_radius": self.radius.sm
            },
            "slider": {
                "fg_color": c.bg_light,
                "progress_color": c.primary,
                "button_color": c.text_primary,
                "button_hover_color": c.primary
            },
            "scrollbar": {
                "fg_color": c.bg_dark,
                "button_color": c.bg_light,
                "button_hover_color": c.bg_hover
            },
            "tabview": {
                "fg_color": c.bg_medium,
                "segmented_button_fg_color": c.bg_dark,
                "segmented_button_selected_color": c.primary,
                "segmented_button_unselected_color": c.bg_light,
                "text_color": c.text_primary,
                "corner_radius": self.radius.lg
            },
            "sidebar": {
                "fg_color": c.bg_dark,
                "corner_radius": 0
            },
            "card": {
                "fg_color": c.surface,
                "corner_radius": self.radius.lg,
                "border_width": 1,
                "border_color": c.border
            }
        }

    def get_status_color(self, status: str) -> str:
        """Get color for workflow status."""
        status_map = {
            "pending": self.colors.status_pending,
            "waiting": self.colors.status_pending,
            "running": self.colors.status_running,
            "in_progress": self.colors.status_running,
            "success": self.colors.status_success,
            "completed": self.colors.status_success,
            "ok": self.colors.status_success,
            "error": self.colors.status_error,
            "failed": self.colors.status_error,
            "warning": self.colors.status_warning,
            "skipped": self.colors.status_skipped,
            "disabled": self.colors.status_skipped
        }
        return status_map.get(status.lower(), self.colors.text_muted)

    def get_status_icon(self, status: str) -> str:
        """Get icon for workflow status."""
        icon_map = {
            "pending": "⏳",
            "waiting": "⏳",
            "running": "🔄",
            "in_progress": "🔄",
            "success": "✅",
            "completed": "✅",
            "ok": "✅",
            "error": "❌",
            "failed": "❌",
            "warning": "⚠️",
            "skipped": "⏭️",
            "disabled": "🚫"
        }
        return icon_map.get(status.lower(), "•")
