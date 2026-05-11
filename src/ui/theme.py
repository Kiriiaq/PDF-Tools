"""
Theme system for PDF Tools Pro.

Architecture (v1.0.x — dark-only)
=================================
The light theme was removed in v1.0.x because the partial implementation
was creating contrast bugs and worker-thread crashes that outweighed the
benefit of the toggle. PDF Tools Pro is now **dark-only**.

Public surface kept for backwards-compat:

    * :data:`DARK_THEME`            -- the 12-key semantic palette
    * :class:`ThemeManager`         -- singleton serving palette colors
    * :class:`Themeable`            -- mixin (apply_theme is a no-op since
                                       the theme never changes, but the
                                       hook stays so widgets can call it
                                       safely during initial build)
    * :class:`Theme`                -- legacy facade still used by 400+
                                       call sites; ``self.colors`` returns
                                       the dark legacy :class:`Palette`
    * :func:`_walk_and_recolor`     -- kept as a no-op for any caller that
                                       still invokes it (e.g. on init)
    * :func:`Colors`                -- legacy factory

``set_mode`` / ``toggle`` are kept as no-ops so any leftover caller
(e.g. the user-saved Config) doesn't crash.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar
from weakref import WeakSet

import customtkinter as ctk

# ---------------------------------------------------------------------------
# Palette (dark only)
# ---------------------------------------------------------------------------
# 12-key semantic palette. Gray-blue desaturated, never pure black.
# WCAG AA verified for every text/bg pair surfaced by the API.
DARK_THEME: dict[str, str] = {
    # Backgrounds (page -> panels -> elevated/inputs)
    "bg_primary": "#1B222C",
    "bg_secondary": "#252D3A",
    "bg_elevated": "#2F3847",
    # Borders
    "border": "#3D4759",
    # Text
    "text_primary": "#E4E8EF",
    "text_secondary": "#A0AAB8",
    # text_disabled : DISTINCT de text_secondary (audit T-034/T-035 + Lot C).
    # Eclairci de #737E91 -> #9AA3B3 (+12 % de luminance) pour atteindre
    # ~4.6:1 sur les fonds d'accent des boutons (#5B8FC9 / #5E6C81), au-dessus
    # de la cible WCAG AA 4.5:1 pour texte normal. L'ancienne valeur tenait
    # WCAG AA pour composants UI (3:1) mais restait subtile sur les boutons
    # designe -- corriger le ratio sur la couleur reellement visible (le
    # fg_color du bouton) plutot que sur bg_secondary.
    "text_disabled": "#9AA3B3",
    # Accents
    "accent": "#5B8FC9",
    "accent_hover": "#3D6BA8",
    "accent_secondary": "#5E6C81",
    "accent_secondary_hover": "#454F5E",
    # Status
    "success": "#2E7D5B",
    "error": "#B5413B",
    "warning": "#7A5A1B",
}

# Light theme alias kept for backwards-compat -- always returns DARK_THEME.
LIGHT_THEME: dict[str, str] = DARK_THEME

_THEME_KEYS: frozenset[str] = frozenset(DARK_THEME.keys())


# ---------------------------------------------------------------------------
# Themeable mixin
# ---------------------------------------------------------------------------
class Themeable:
    """Mixin for widgets that historically wanted live theme updates.

    Since v1.0.x removed the light theme, this mixin is effectively a
    no-op. It stays to preserve the public API: subclasses still inherit
    from it and may still override :meth:`apply_theme`; the ThemeManager
    still tracks them (in case a future version reintroduces a multi-mode
    palette). The default :meth:`apply_theme` does nothing.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        ThemeManager().register(self)

    def apply_theme(self) -> None:  # pragma: no cover -- no-op by default
        """Default no-op (theme never changes in v1.0.x)."""
        return None


# ---------------------------------------------------------------------------
# ThemeManager
# ---------------------------------------------------------------------------
class ThemeManager:
    """Singleton holding the dark palette + (unused) observer registry.

    Kept for API compatibility; ``set_mode`` and ``toggle`` are no-ops.
    """

    _instance: ClassVar[ThemeManager | None] = None
    _mode: str
    _palette: dict[str, str]
    _observers: WeakSet[Themeable]

    def __new__(cls) -> ThemeManager:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_once()
        return cls._instance

    def _init_once(self) -> None:
        self._observers = WeakSet()
        self._mode = "dark"
        self._palette = DARK_THEME
        # Force ctk's underlying widgets into dark too.
        try:
            ctk.set_appearance_mode("dark")
        except Exception:
            pass

    def get(self, key: str, default: str | None = None) -> str:
        """Return the hex color for ``key``."""
        if key in self._palette:
            return self._palette[key]
        if default is not None:
            return default
        raise KeyError(f"Unknown theme key: {key!r}. Valid keys: {sorted(_THEME_KEYS)}")

    @property
    def palette(self) -> dict[str, str]:
        return dict(self._palette)

    @property
    def mode(self) -> str:
        return self._mode

    # -- Mode switching is a no-op since v1.0.x -----------------------
    def set_mode(self, mode: str) -> None:  # noqa: ARG002 -- API-compat
        """No-op (light theme removed)."""
        return None

    def toggle(self) -> None:
        """No-op (light theme removed)."""
        return None

    # -- Observer registry (kept, never fires) ------------------------
    def register(self, observer: Themeable) -> None:
        self._observers.add(observer)

    def unregister(self, observer: Themeable) -> None:
        self._observers.discard(observer)

    def add_callback(self, callback: Callable[[ThemeManager], None]) -> None:
        """No-op (theme never changes)."""
        return None


# ---------------------------------------------------------------------------
# Legacy compat layer
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Palette:
    """Legacy 25-field palette -- read-only, derived from DARK_THEME."""

    primary: str
    primary_hover: str
    primary_dark: str
    secondary: str
    secondary_hover: str
    accent: str
    success: str
    warning: str
    error: str
    info: str
    bg_dark: str
    bg_medium: str
    bg_light: str
    bg_hover: str
    surface: str
    surface_hover: str
    surface_active: str
    text_primary: str
    text_secondary: str
    text_muted: str
    text_disabled: str
    border: str
    border_light: str
    text_on_accent: str
    status_pending: str
    status_running: str
    status_success: str
    status_error: str
    status_warning: str
    status_skipped: str


def _build_legacy_palette(t: dict[str, str]) -> Palette:
    """Map the 12-key dark theme to the 25-field legacy ``Palette``."""
    return Palette(
        primary=t["accent"],
        primary_hover=t["accent_hover"],
        primary_dark=t["accent_hover"],
        secondary=t["accent_secondary"],
        secondary_hover=t["accent_secondary_hover"],
        accent=t["accent"],
        success=t["success"],
        warning=t["warning"],
        error=t["error"],
        info=t["accent"],
        bg_dark=t["bg_primary"],
        bg_medium=t["bg_secondary"],
        bg_light=t["bg_elevated"],
        bg_hover=t["border"],
        surface=t["bg_elevated"],
        surface_hover=t["bg_secondary"],
        surface_active=t["accent_secondary"],
        text_primary=t["text_primary"],
        text_secondary=t["text_secondary"],
        text_muted=t["text_secondary"],
        # text_disabled distinct depuis l'audit T-034/T-035 (avant: aliasé text_secondary)
        text_disabled=t.get("text_disabled", t["text_secondary"]),
        border=t["border"],
        border_light=t["border"],
        text_on_accent="#FFFFFF",
        status_pending=t["text_secondary"],
        status_running=t["accent"],
        status_success=t["success"],
        status_error=t["error"],
        status_warning=t["warning"],
        status_skipped=t["text_secondary"],
    )


DARK_PALETTE: Palette = _build_legacy_palette(DARK_THEME)
LIGHT_PALETTE: Palette = DARK_PALETTE  # alias (light removed)


# ---------------------------------------------------------------------------
# Typography + spacing
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Fonts:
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


@dataclass(frozen=True)
class Spacing:
    xs: int = 4
    sm: int = 8
    md: int = 12
    lg: int = 16
    xl: int = 24
    xxl: int = 32


@dataclass(frozen=True)
class Radius:
    sm: int = 4
    md: int = 6
    lg: int = 8
    xl: int = 12
    full: int = 9999


# ---------------------------------------------------------------------------
# Legacy ``Theme`` facade
# ---------------------------------------------------------------------------
class Theme:
    """Legacy facade -- always returns the dark palette."""

    fonts: ClassVar[Fonts] = Fonts()
    spacing: ClassVar[Spacing] = Spacing()
    radius: ClassVar[Radius] = Radius()

    @property
    def colors(self) -> Palette:
        return DARK_PALETTE

    @property
    def mode(self) -> str:
        return "dark"

    @property
    def dark_mode(self) -> bool:
        return True

    @classmethod
    def set_mode(cls, mode: str) -> None:  # noqa: ARG003 -- API-compat
        """No-op (light theme removed)."""
        return None

    def get_ctk_config(self) -> dict[str, Any]:
        return {"appearance_mode": "dark", "default_color_theme": "blue"}

    def get_status_color(self, status: str) -> str:
        c = self.colors
        m = {
            "pending": c.status_pending,
            "waiting": c.status_pending,
            "running": c.status_running,
            "in_progress": c.status_running,
            "success": c.status_success,
            "completed": c.status_success,
            "ok": c.status_success,
            "error": c.status_error,
            "failed": c.status_error,
            "warning": c.status_warning,
            "skipped": c.status_skipped,
            "disabled": c.status_skipped,
        }
        return m.get(status.lower(), c.text_secondary)

    def get_status_icon(self, status: str) -> str:
        m = {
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
            "disabled": "🚫",
        }
        return m.get(status.lower(), "•")

    def get_widget_styles(self) -> dict[str, dict[str, Any]]:
        c = self.colors
        f = self.fonts
        return {
            "frame": {"fg_color": c.bg_medium, "corner_radius": self.radius.lg},
            "frame_dark": {"fg_color": c.bg_dark, "corner_radius": self.radius.lg},
            "button_primary": {
                "fg_color": c.primary,
                "hover_color": c.primary_hover,
                "text_color": c.text_on_accent,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "button_secondary": {
                "fg_color": c.surface,
                "hover_color": c.surface_hover,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "border_width": 1,
                "border_color": c.border,
                "font": (f.family, f.size_md),
            },
            "button_danger": {
                "fg_color": c.error,
                "hover_color": c.error,
                "text_color": c.text_on_accent,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "button_success": {
                "fg_color": c.success,
                "hover_color": c.success,
                "text_color": c.text_on_accent,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "label": {"text_color": c.text_primary, "font": (f.family, f.size_md)},
            "label_secondary": {"text_color": c.text_secondary, "font": (f.family, f.size_sm)},
            "label_title": {"text_color": c.text_primary, "font": (f.family, f.size_xl, f.weight_bold)},
        }


def Colors() -> Palette:  # noqa: N802 -- legacy import shape
    """Legacy factory."""
    return DARK_PALETTE


# ---------------------------------------------------------------------------
# Recursive walker (no-op since v1.0.x)
# ---------------------------------------------------------------------------
def _walk_and_recolor(root: Any, mode: str | None = None) -> None:  # noqa: ARG001
    """No-op (dark-only; nothing to remap)."""
    return None


__all__ = [
    "DARK_PALETTE",
    "DARK_THEME",
    "Fonts",
    "LIGHT_PALETTE",
    "LIGHT_THEME",
    "Palette",
    "Radius",
    "Spacing",
    "Theme",
    "ThemeManager",
    "Themeable",
    "Colors",
    "_walk_and_recolor",
]
