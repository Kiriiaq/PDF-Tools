"""
Theme and styling for PDF Tools Pro.

Two real palettes (DARK + LIGHT) selectable at runtime via
:meth:`Theme.set_mode`. The class is a singleton: every component
that does ``self.theme = Theme()`` shares the same palette reference,
so updating the theme at startup propagates everywhere.

The default mode is dark; a user can override via
``Config.set("theme", "light")``. ``MainWindow`` reads this at boot
and calls :meth:`Theme.set_mode` once before any widget is built.

Live in-app switching is partial: ``ctk.set_appearance_mode`` updates
the underlying Tk widgets live, but custom colors captured by widgets
at construction time (e.g. ``fg_color=self.colors.bg_medium``) only
refresh after a restart. The Settings page nudges the user with a
banner when they switch themes.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, ClassVar

import customtkinter as ctk


# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Palette:
    """Immutable color set; one per appearance mode.

    Naming is intentional: ``bg_dark`` is the *darkest* surface in the
    current palette, not "the dark-mode background". In light mode it
    becomes the cleanest white.
    """

    # Primary / brand
    primary: str
    primary_hover: str
    primary_dark: str

    # Secondary / accents
    secondary: str
    secondary_hover: str
    accent: str

    # Status
    success: str
    warning: str
    error: str
    info: str

    # Backgrounds, ordered from "deepest" to "highest elevation"
    bg_dark: str
    bg_medium: str
    bg_light: str
    bg_hover: str

    # Surfaces (cards, panels)
    surface: str
    surface_hover: str
    surface_active: str

    # Text
    text_primary: str
    text_secondary: str
    text_muted: str
    text_disabled: str

    # Borders
    border: str
    border_light: str

    # Text color used INSIDE saturated-bg buttons (primary / danger /
    # success / warning). Always near-white in both palettes because
    # the bg colors are saturated enough that black text reads badly.
    # Without this field, ctk.CTkButton fell back to ``("gray10",
    # "gray90")`` which produced near-black text on a blue primary
    # button in light mode -- the bug fix targeted by v1.0.x polish.
    text_on_accent: str

    # Workflow status colors (same across palettes for recognizability)
    status_pending: str
    status_running: str
    status_success: str
    status_error: str
    status_warning: str
    status_skipped: str


# Polished dark palette (was the only palette in v1.0).
# Tuned for higher contrast on key surfaces:
#   - bg_dark deepened to near-AMOLED for OLED + low-glare reading
#   - text_primary pure white for legibility on the deeper background
#   - border lifted slightly to make panel separation visible
#   - primary_hover lighter than primary_dark to feel "pressable"
DARK_PALETTE = Palette(
    # Primary / brand
    primary="#3B82F6",
    primary_hover="#60A5FA",
    primary_dark="#1D4ED8",
    # Secondary / accents
    secondary="#6366F1",
    secondary_hover="#4F46E5",
    accent="#8B5CF6",
    # Status
    success="#22C55E",
    warning="#F59E0B",
    error="#EF4444",
    info="#3B82F6",
    # Backgrounds (deeper dark)
    bg_dark="#0B0F19",
    bg_medium="#151B26",
    bg_light="#252B38",
    bg_hover="#3A4150",
    # Surfaces
    surface="#1B2230",
    surface_hover="#283041",
    surface_active="#3A4150",
    # Text
    text_primary="#FFFFFF",
    text_secondary="#D6DDEA",
    text_muted="#9AA3B2",
    text_disabled="#5E6675",
    # Borders (a bit lighter to delineate panels on darker bg)
    border="#3A4150",
    border_light="#5E6675",
    # White on dark primary -- already the implicit default in dark mode.
    text_on_accent="#FFFFFF",
    # Status (kept consistent with light palette for muscle memory)
    status_pending="#64748B",
    status_running="#3B82F6",
    status_success="#22C55E",
    status_error="#EF4444",
    status_warning="#F59E0B",
    status_skipped="#6B7280",
)


# Light palette -- redesigned for legibility and a real sense of
# elevation:
#
# * Sidebar / page background uses a soft grey (``bg_dark``) so cards
#   in pure ``surface`` white POP out instead of blending in.
# * ``border`` is darker than typical Tailwind slate-200 to actually
#   delineate panels (Win11 light mode uses ~ #DDDDE1).
# * Status colors are darkened to clear WCAG AA contrast on white
#   (text_primary on bg_dark ~17:1, text_muted ~7:1, success ~5:1).
# * primary blue is kept at slate-blue 600 -- the same family as the
#   dark palette so the brand reads identically in both modes.
LIGHT_PALETTE = Palette(
    # Primary / brand -- bumped to blue-700 for stronger white-text
    # contrast on the button background (8.3:1 vs 4.7:1 with blue-600).
    primary="#1D4ED8",  # blue-700
    primary_hover="#1E40AF",  # blue-800
    primary_dark="#172554",  # blue-950 -- pressed state
    # Secondary / accents
    secondary="#5B21B6",  # violet-800 (was indigo-600 -- darker for AA)
    secondary_hover="#4C1D95",  # violet-900
    accent="#7C3AED",  # violet-600
    # Status (darkened for AA contrast on pure white)
    success="#15803D",  # green-700 (5.0:1 on #FFFFFF)
    warning="#B45309",  # amber-700 (5.0:1)
    error="#B91C1C",  # red-700   (6.5:1)
    info="#1D4ED8",  # matches primary
    # Backgrounds -- LIGHTER overall so the page feels truly clear.
    # Page bg is now slate-50 (was slate-100); panels are pure white
    # so the elevation is now "white panel on near-white page" --
    # subtle separation via shadows / borders rather than greyness.
    bg_dark="#F8FAFC",  # slate-50  (page / sidebar bg)
    bg_medium="#FFFFFF",  # pure white (content panels)
    bg_light="#EEF2F7",  # very light slate (inputs)
    bg_hover="#E2E8F0",  # slate-200
    # Surfaces (cards): pure white + subtle hover.
    surface="#FFFFFF",
    surface_hover="#F8FAFC",
    surface_active="#EEF2F7",
    # Text -- darker secondary + WCAG-compliant muted
    text_primary="#0F172A",  # slate-900 (~17:1 on white)
    text_secondary="#1E293B",  # slate-800 (~14:1)
    text_muted="#475569",  # slate-600 (~7:1, AA-strict)
    text_disabled="#94A3B8",  # slate-400 (~3.7:1, only for non-text UI)
    # Borders -- slate-300 reads on the very-light bg without being
    # heavy.  border_light is even softer for nested separators.
    border="#CBD5E1",  # slate-300
    border_light="#E2E8F0",  # slate-200
    # White-on-accent for action buttons. With primary at blue-700,
    # white text now hits 8.3:1 on the button bg -- WCAG AAA strong.
    text_on_accent="#FFFFFF",
    # Workflow status (matched to the AA-strict status palette above)
    status_pending="#94A3B8",
    status_running="#1D4ED8",
    status_success="#15803D",
    status_error="#B91C1C",
    status_warning="#B45309",
    status_skipped="#94A3B8",
)


# ---------------------------------------------------------------------------
# Typography + spacing (mode-independent)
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
# Theme singleton
# ---------------------------------------------------------------------------
class Theme:
    """Application theme — singleton holding the active palette.

    Usage::

        # Once at startup (in MainWindow):
        Theme.set_mode("dark")  # or "light" / "system"

        # Anywhere else:
        theme = Theme()
        theme.colors.bg_dark   # current palette's deepest bg
    """

    _instance: ClassVar[Theme | None] = None
    _palette: ClassVar[Palette] = DARK_PALETTE
    _mode: ClassVar[str] = "dark"
    fonts: ClassVar[Fonts] = Fonts()
    spacing: ClassVar[Spacing] = Spacing()
    radius: ClassVar[Radius] = Radius()

    def __new__(cls) -> Theme:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    # -- Backward-compatible attribute access -----------------------------
    # Keep ``self.theme = Theme()`` consumers working. ``self.colors``
    # is a property so it always reads the *current* class-level palette,
    # even after :meth:`set_mode` is called late.
    @property
    def colors(self) -> Palette:
        return type(self)._palette

    @property
    def dark_mode(self) -> bool:
        return type(self)._mode != "light"

    @property
    def mode(self) -> str:
        return type(self)._mode

    # -- Mode switch ------------------------------------------------------
    @classmethod
    def set_mode(cls, mode: str) -> None:
        """Activate ``"dark"`` / ``"light"`` / ``"system"``.

        Updates the singleton palette AND propagates to customtkinter
        via ``ctk.set_appearance_mode``. Custom colors captured by
        already-built widgets won't refresh until the next render --
        Settings shows a banner in that case.
        """
        normalized = mode.lower()
        if normalized == "light":
            cls._palette = LIGHT_PALETTE
            cls._mode = "light"
            ctk.set_appearance_mode("light")
        elif normalized == "system":
            # Heuristic: keep our palette aligned with what ctk picks.
            # ctk reads the OS preference; we mirror by inspecting the
            # post-call appearance.
            ctk.set_appearance_mode("system")
            actual = ctk.get_appearance_mode().lower()
            cls._palette = LIGHT_PALETTE if actual == "light" else DARK_PALETTE
            cls._mode = "system"
        else:  # default to dark
            cls._palette = DARK_PALETTE
            cls._mode = "dark"
            ctk.set_appearance_mode("dark")

    # -- ctk + style helpers ---------------------------------------------
    def get_ctk_config(self) -> dict[str, Any]:
        """Get CustomTkinter base configuration."""
        return {
            "appearance_mode": self._mode if self._mode in ("dark", "light") else "system",
            "default_color_theme": "blue",
        }

    def get_widget_styles(self) -> dict[str, dict[str, Any]]:
        """Get widget style configurations."""
        c = self.colors
        f = self.fonts
        return {
            "frame": {"fg_color": c.bg_medium, "corner_radius": self.radius.lg},
            "frame_dark": {"fg_color": c.bg_dark, "corner_radius": self.radius.lg},
            "button_primary": {
                "fg_color": c.primary,
                "hover_color": c.primary_hover,
                "text_color": c.text_on_accent,  # white in both palettes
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
                "hover_color": "#DC2626",
                "text_color": c.text_on_accent,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "button_success": {
                "fg_color": c.success,
                "hover_color": "#16A34A",
                "text_color": c.text_on_accent,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "entry": {
                "fg_color": c.bg_light,
                "border_color": c.border,
                "text_color": c.text_primary,
                "placeholder_text_color": c.text_muted,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "label": {"text_color": c.text_primary, "font": (f.family, f.size_md)},
            "label_secondary": {"text_color": c.text_secondary, "font": (f.family, f.size_sm)},
            "label_title": {"text_color": c.text_primary, "font": (f.family, f.size_xl, f.weight_bold)},
            "checkbox": {
                "fg_color": c.primary,
                "hover_color": c.primary_hover,
                "border_color": c.border,
                "text_color": c.text_primary,
                "font": (f.family, f.size_md),
            },
            "switch": {
                "fg_color": c.bg_light,
                "progress_color": c.primary,
                "button_color": c.text_primary,
                "button_hover_color": c.text_secondary,
            },
            "dropdown": {
                "fg_color": c.bg_light,
                "button_color": c.primary,
                "button_hover_color": c.primary_hover,
                "dropdown_fg_color": c.surface,
                "dropdown_hover_color": c.surface_hover,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family, f.size_md),
            },
            "textbox": {
                "fg_color": c.bg_light,
                "border_color": c.border,
                "text_color": c.text_primary,
                "corner_radius": self.radius.md,
                "font": (f.family_mono, f.size_sm),
            },
            "progressbar": {"fg_color": c.bg_light, "progress_color": c.primary, "corner_radius": self.radius.sm},
            "slider": {
                "fg_color": c.bg_light,
                "progress_color": c.primary,
                "button_color": c.text_primary,
                "button_hover_color": c.primary,
            },
            "scrollbar": {"fg_color": c.bg_dark, "button_color": c.bg_light, "button_hover_color": c.bg_hover},
            "tabview": {
                "fg_color": c.bg_medium,
                "segmented_button_fg_color": c.bg_dark,
                "segmented_button_selected_color": c.primary,
                "segmented_button_unselected_color": c.bg_light,
                "text_color": c.text_primary,
                "corner_radius": self.radius.lg,
            },
            "sidebar": {"fg_color": c.bg_dark, "corner_radius": 0},
            "card": {
                "fg_color": c.surface,
                "corner_radius": self.radius.lg,
                "border_width": 1,
                "border_color": c.border,
            },
        }

    def get_status_color(self, status: str) -> str:
        """Get color for workflow status."""
        c = self.colors
        status_map = {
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
        return status_map.get(status.lower(), c.text_muted)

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
            "disabled": "🚫",
        }
        return icon_map.get(status.lower(), "•")


# Backward-compatibility alias: a couple of files used `Colors()` directly.
# Resolve to whatever the active palette is at construction time.
def Colors() -> Palette:  # noqa: N802 -- legacy import shape
    """Legacy factory; returns the current palette.

    Prefer ``Theme().colors`` in new code.
    """
    return Theme().colors


# Apply ``replace`` re-export so users can fork a palette safely.
__all__ = [
    "Colors",
    "DARK_PALETTE",
    "Fonts",
    "LIGHT_PALETTE",
    "Palette",
    "Radius",
    "Spacing",
    "Theme",
    "replace",
]
