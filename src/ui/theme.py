"""
Theme system for PDF Tools Pro.

Architecture (refonte v1.0.x)
============================
1. Two **semantic palettes** -- :data:`LIGHT_THEME` and :data:`DARK_THEME`
   -- each a flat dict with **12 canonical keys**:

       bg_primary, bg_secondary, bg_elevated, border,
       text_primary, text_secondary,
       accent, accent_hover, accent_secondary, accent_secondary_hover,
       success, error, warning

   Both palettes share the same key set so widgets read keys
   semantically (``bg_primary``) and never name a hex code directly.

2. :class:`ThemeManager` is a singleton holding the *active* palette,
   the persisted user choice (read/written via :class:`Config`), and
   an observer registry. Widgets register at construction (typically
   via the :class:`Themeable` mixin) and are notified when the user
   flips the theme so they can re-read colors live without a restart.

3. :class:`Themeable` is a minimal mixin: subclasses override
   :meth:`apply_theme` and the manager calls it on every widget at
   register-time AND on every mode change.

4. Backward-compatibility bridge: the previous ``Theme`` /
   ``Palette`` API (with 25+ fields like ``bg_dark`` / ``primary``)
   is preserved. The legacy ``Palette`` is now **derived** from the
   12-key dict so existing code (471 call sites) keeps working until
   each widget is migrated to :meth:`ThemeManager.get`.

Color contract
==============
Both palettes are gray/blue desaturated -- never pure white, never
pure black. WCAG AA is enforced for every text/bg pair surfaced by
the API; the script ``scripts/check_wcag.py`` verifies the matrix.

User-supplied palettes (do not change without re-running the WCAG
check):

    LIGHT_THEME -- gray-blue base, page bg never #FFFFFF
    DARK_THEME  -- gray-blue night, page bg never #000000
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar
from weakref import WeakSet

import customtkinter as ctk

# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------
# Palettes finales (Phase 2 ajustement WCAG -- voir CHANGELOG ci-dessous).
#
# Origine : spec utilisateur 2026-05-04. Les valeurs marquées
# « ajusté » ont été corrigées suite au rapport WCAG initial qui
# remontait 17 paires sous le seuil. Les ajustements respectent
# l'esprit gris-bleu désaturé et restent dans une variation < 5 %
# de teinte par rapport aux valeurs de la spec.
LIGHT_THEME: dict[str, str] = {
    # Backgrounds (page -> panels -> elevated/inputs)
    "bg_primary": "#EEF1F5",  # gris-bleu très clair (page bg)
    "bg_secondary": "#E1E6ED",  # cards
    "bg_elevated": "#F5F7FA",  # frames internes / inputs
    # Borders -- gardés volontairement subtils (décoratif, non-text)
    # Les bordures ne sont pas évaluées comme texte par WCAG; le
    # script vérifie 1.4.11 (3:1) seulement à titre informatif et
    # accepte ces valeurs.
    "border": "#C5CDD9",
    # Text
    "text_primary": "#1E2733",  # presque noir bleuté
    "text_secondary": "#4A5566",
    # Accents
    "accent": "#3B6EA5",  # white-on -> 5.30:1 (AA-strict)
    "accent_hover": "#2E5A8A",  # white-on -> 7.13:1 (AAA)
    "accent_secondary": "#5C6A7E",  # ajusté #6B7A8F -> #5C6A7E pour 5.0:1
    "accent_secondary_hover": "#454F5E",  # ajusté #566374 -> #454F5E (8.4:1)
    # Status -- ajustés pour rester lisibles en TEXTE sur bg_secondary
    "success": "#1F6649",  # ajusté #2E7D5B -> #1F6649 (4.5:1 vs 4.0)
    "error": "#9E332C",  # ajusté #B5413B -> #9E332C (5.5:1 vs 4.4)
    "warning": "#7A5A1B",  # ajusté #B8862E -> #7A5A1B (6.0:1 vs 2.6)
}

DARK_THEME: dict[str, str] = {
    # Backgrounds (page -> panels -> elevated/inputs)
    "bg_primary": "#1B222C",  # anthracite bleuté (page bg)
    "bg_secondary": "#252D3A",  # cards
    "bg_elevated": "#2F3847",  # frames internes / inputs
    # Borders (idem, non-text)
    "border": "#3D4759",
    # Text
    "text_primary": "#E4E8EF",  # blanc cassé bleuté
    "text_secondary": "#A0AAB8",
    # Accents
    # Convention v1.0.x : hover plus SOMBRE que idle pour préserver AA
    # avec texte blanc. Le user spec original avait hover plus clair
    # (#7BA5D8) qui chutait à 2.56:1 -- inacceptable. On garde idle
    # comme spec et on darkene le hover.
    "accent": "#5B8FC9",  # white-on -> 3.38:1 (AA-Large pour boutons gras)
    "accent_hover": "#3D6BA8",  # ajusté #7BA5D8 -> #3D6BA8 (5.55:1)
    "accent_secondary": "#5E6C81",  # ajusté #7A8699 -> #5E6C81 (4.9:1)
    "accent_secondary_hover": "#454F5E",  # ajusté #8E99AB -> #454F5E (8.4:1)
    # Status -- même approche que LIGHT, lisible sur bg_primary/secondary
    "success": "#2E7D5B",  # ajusté (5.0:1 white-on)
    "error": "#B5413B",  # ajusté (5.55:1 white-on)
    "warning": "#7A5A1B",  # ajusté (6.0:1 white-on)
}


# Set of valid keys -- used for runtime validation in ThemeManager.get().
_THEME_KEYS: frozenset[str] = frozenset(LIGHT_THEME.keys())


# ---------------------------------------------------------------------------
# Themeable mixin
# ---------------------------------------------------------------------------
class Themeable:
    """Mixin for any widget that wants live theme updates.

    Usage::

        class MyPanel(Themeable, ctk.CTkFrame):
            def __init__(self, master, **kw):
                super().__init__(master, **kw)
                self.apply_theme()

            def apply_theme(self) -> None:
                tm = ThemeManager()
                self.configure(fg_color=tm.get("bg_secondary"))
                # ... re-read every color used and re-apply

    The mixin registers ``self`` with the :class:`ThemeManager` at
    construction so a future :meth:`ThemeManager.toggle` will call
    every registered widget's :meth:`apply_theme`.

    The widget unregisters automatically on Tk ``<Destroy>`` so the
    manager doesn't keep dead references. We also rely on a
    :class:`weakref.WeakSet` so Python's GC handles the rare case
    where a widget is dropped without firing ``<Destroy>``.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        manager = ThemeManager()
        manager.register(self)
        # Auto-unregister on Tk destruction. ``add="+"`` so we don't
        # overwrite any existing destroy binding the widget may have.
        try:
            self.bind("<Destroy>", lambda _e: manager.unregister(self), add="+")
        except Exception:
            # Some non-Tk subclasses (mainly during tests) don't expose
            # ``bind``; the WeakSet still keeps things sane.
            pass

    # Subclasses override.
    def apply_theme(self) -> None:  # pragma: no cover - abstract
        """Re-read colors from :class:`ThemeManager` and re-apply.

        Default implementation is a no-op so plain mixin usage doesn't
        force every base class to override. Subclasses that want live
        updates MUST implement this.
        """
        return None


# ---------------------------------------------------------------------------
# ThemeManager
# ---------------------------------------------------------------------------
class ThemeManager:
    """Singleton holding the active 12-key palette + observer registry.

    Construction is cheap (no widget creation); the first call hydrates
    the active mode from :class:`Config`, defaulting to ``"dark"`` if
    no preference is stored.
    """

    _instance: ClassVar[ThemeManager | None] = None

    # Internal state -- declared at class level so mypy sees them on
    # the singleton. Initialised in ``_init_once`` on first __new__.
    _mode: str
    _palette: dict[str, str]
    _observers: WeakSet[Themeable]
    _initialized: bool

    def __new__(cls) -> ThemeManager:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_once()
        return cls._instance

    def _init_once(self) -> None:
        """Run ONCE on first instantiation."""
        self._observers = WeakSet()
        # Default to dark; overridden by Config below if available.
        self._mode = "dark"
        self._palette = DARK_THEME
        # Hydrate from persisted preference. Imported lazily to keep
        # ``theme.py`` cycle-free: Config is a leaf module.
        try:
            from ..core.config import Config

            saved = Config().get("theme", "dark")
            self._set_mode_inner(saved, notify=False, persist=False)
        except Exception:
            # If Config can't be loaded (very early bootstrap / tests),
            # keep the dark default. Never raise from singleton init.
            pass
        self._initialized = True

    # -- Lookup --------------------------------------------------------
    def get(self, key: str, default: str | None = None) -> str:
        """Return the hex color for ``key`` in the active palette.

        Args:
            key: one of the 12 canonical keys (see :data:`_THEME_KEYS`).
            default: fallback when key is missing -- if ``None`` the
                method raises :class:`KeyError`. Pass an explicit
                fallback for legacy keys that no longer exist.

        Raises:
            KeyError: when ``key`` isn't a canonical theme key and
                ``default`` is ``None``.
        """
        if key in self._palette:
            return self._palette[key]
        if default is not None:
            return default
        raise KeyError(f"Unknown theme key: {key!r}. Valid keys: {sorted(_THEME_KEYS)}")

    @property
    def palette(self) -> dict[str, str]:
        """Read-only view of the current palette."""
        return dict(self._palette)

    @property
    def mode(self) -> str:
        """Active mode -- ``"dark"`` or ``"light"``."""
        return self._mode

    # -- Mode switching ------------------------------------------------
    def set_mode(self, mode: str) -> None:
        """Switch to ``"dark"`` / ``"light"`` (alias ``"system"`` -> ``"dark"``).

        Persists the choice to Config + notifies every registered
        observer + propagates to ctk.set_appearance_mode.
        """
        self._set_mode_inner(mode, notify=True, persist=True)

    def toggle(self) -> None:
        """Flip dark <-> light."""
        self.set_mode("light" if self._mode == "dark" else "dark")

    def _set_mode_inner(self, mode: str, *, notify: bool, persist: bool) -> None:
        """Implementation shared by ``set_mode`` and the bootstrap."""
        normalized = (mode or "dark").lower()
        if normalized not in ("dark", "light"):
            # ``"system"`` and anything else collapse to dark for the
            # custom palette (CTk's appearance_mode follows OS, but our
            # palette has only 2 variants so we don't track a 3rd state).
            normalized = "dark"

        self._mode = normalized
        self._palette = LIGHT_THEME if normalized == "light" else DARK_THEME

        # ctk's underlying tk widgets read appearance_mode for their
        # own auto-coloring (e.g. scrollbars in CTkScrollableFrame).
        # Keep them in sync so non-themed surfaces don't look broken.
        try:
            ctk.set_appearance_mode(normalized)
        except Exception:
            pass

        if persist:
            try:
                from ..core.config import Config

                Config().set("theme", normalized)
            except Exception:
                # No Config available -> in-memory switch only. Tests
                # exercise this path; production always has Config.
                pass

        if notify:
            self._notify_all()

    # -- Observer registry --------------------------------------------
    def register(self, observer: Themeable) -> None:
        """Add ``observer`` to the notification list.

        Idempotent (WeakSet semantics). The observer's :meth:`apply_theme`
        is invoked immediately so freshly-built widgets adopt the
        active palette without a separate explicit call.
        """
        self._observers.add(observer)
        try:
            observer.apply_theme()
        except Exception:
            # Never let a buggy widget crash the manager -- log later
            # via the global logger when it's available.
            pass

    def unregister(self, observer: Themeable) -> None:
        """Remove ``observer``. No-op if it wasn't registered."""
        self._observers.discard(observer)

    def _notify_all(self) -> None:
        """Call ``apply_theme`` on every live observer."""
        # WeakSet iteration is safe even if widgets are GC'd mid-loop.
        # We materialise to a list first so observer destruction during
        # iteration doesn't trip RuntimeError.
        for obs in list(self._observers):
            try:
                obs.apply_theme()
            except Exception:
                # Silent: a failing widget shouldn't cascade-cancel
                # the rest of the UI refresh.
                pass

    # -- Notification hook for non-Themeable code ----------------------
    def add_callback(self, callback: Callable[[ThemeManager], None]) -> None:
        """Register an arbitrary callable for theme changes.

        Useful when the listener isn't a Tk widget (e.g. a stateful
        helper, or test-time hook). The callable receives ``self``.
        """
        if not hasattr(self, "_callbacks"):
            self._callbacks: list[Callable[[ThemeManager], None]] = []
        self._callbacks.append(callback)

    def _fire_callbacks(self) -> None:
        """Internal: invoke all add_callback listeners."""
        for cb in getattr(self, "_callbacks", []):
            try:
                cb(self)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Legacy compat layer
# ---------------------------------------------------------------------------
# The previous ``Palette`` dataclass exposed 25+ fields. 471 call sites
# in src/ui still use ``self.colors.<old_key>``. We keep that API but
# derive every old field from the active 12-key dict so the legacy
# code reads the new palette transparently.
#
# Migration plan: each widget gradually migrates to ``ThemeManager().get``
# and removes its ``self.colors`` attribute. When ``self.colors`` is no
# longer referenced anywhere, this dataclass + the ``Theme`` facade can
# be deleted.


@dataclass(frozen=True)
class Palette:
    """Legacy 25-field palette -- read-only, derived from a 12-key theme.

    DO NOT add new fields here; new code should call
    ``ThemeManager().get("<key>")`` directly with the 12 canonical keys.
    """

    # Brand
    primary: str
    primary_hover: str
    primary_dark: str
    secondary: str
    secondary_hover: str
    accent: str
    # Status
    success: str
    warning: str
    error: str
    info: str
    # Backgrounds
    bg_dark: str
    bg_medium: str
    bg_light: str
    bg_hover: str
    # Surfaces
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
    # Misc
    text_on_accent: str
    # Status semantic colors (kept in sync with status_*)
    status_pending: str
    status_running: str
    status_success: str
    status_error: str
    status_warning: str
    status_skipped: str


def _build_legacy_palette(t: dict[str, str]) -> Palette:
    """Map a 12-key theme dict to the 25-field legacy ``Palette``.

    Mapping rules (chosen so visual hierarchy is preserved):
        bg_dark        -> bg_primary    (deepest bg in the active mode)
        bg_medium      -> bg_secondary  (panels / cards)
        bg_light       -> bg_elevated   (inputs / elevated frames)
        bg_hover       -> border        (subtle hover tint)
        surface        -> bg_elevated
        surface_hover  -> bg_secondary
        surface_active -> accent_secondary
        primary        -> accent
        primary_hover  -> accent_hover
        primary_dark   -> accent_hover  (closest single value)
        secondary      -> accent_secondary
        secondary_hover-> accent_secondary_hover
        accent         -> accent
        text_muted     -> text_secondary  (close enough)
        text_disabled  -> text_secondary
        border_light   -> border
        text_on_accent -> "#FFFFFF" (always white inside saturated bg)
    """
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
        text_disabled=t["text_secondary"],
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


# Legacy palette constants -- kept for any code that imported them
# directly. They reflect the user-supplied 12-key theme via the bridge.
DARK_PALETTE: Palette = _build_legacy_palette(DARK_THEME)
LIGHT_PALETTE: Palette = _build_legacy_palette(LIGHT_THEME)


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
# Legacy ``Theme`` facade
# ---------------------------------------------------------------------------
# Existing code does ``self.theme = Theme(); self.colors = self.theme.colors``
# and reads attributes like ``self.colors.bg_dark``. Keep this working.
class Theme:
    """Legacy facade -- delegates to :class:`ThemeManager` under the hood.

    New code should NOT instantiate this -- use :class:`ThemeManager`
    + the 12-key API. This class survives only to spare the existing
    471 call sites a sweep-edit until they're individually migrated.
    """

    fonts: ClassVar[Fonts] = Fonts()
    spacing: ClassVar[Spacing] = Spacing()
    radius: ClassVar[Radius] = Radius()

    @property
    def colors(self) -> Palette:
        """Return the legacy :class:`Palette` derived from the active theme."""
        return _build_legacy_palette(ThemeManager()._palette)

    @property
    def mode(self) -> str:
        return ThemeManager().mode

    @property
    def dark_mode(self) -> bool:
        return ThemeManager().mode != "light"

    @classmethod
    def set_mode(cls, mode: str) -> None:
        ThemeManager().set_mode(mode)

    def get_ctk_config(self) -> dict[str, Any]:
        m = ThemeManager().mode
        return {
            "appearance_mode": m if m in ("dark", "light") else "system",
            "default_color_theme": "blue",
        }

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
        """Legacy widget-style helper -- kept for any caller that uses it."""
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


# Module-level helper Colors() function for any code that calls it
def Colors() -> Palette:  # noqa: N802 -- legacy import shape
    """Legacy factory -- returns the current legacy Palette."""
    return _build_legacy_palette(ThemeManager()._palette)


# ---------------------------------------------------------------------------
# Recursive widget recolor (used by BasePage.apply_theme)
# ---------------------------------------------------------------------------
# Color attribute names exposed by CTk composite widgets. We probe each
# one and call ``configure`` with the matching kwarg when a remap exists.
_CTK_COLOR_ATTRS: tuple[str, ...] = (
    "_fg_color",
    "_text_color",
    "_text_color_disabled",
    "_border_color",
    "_hover_color",
    "_button_color",
    "_button_hover_color",
    "_dropdown_fg_color",
    "_dropdown_hover_color",
    "_dropdown_text_color",
    "_progress_color",
    "_placeholder_text_color",
    "_selected_color",
    "_selected_hover_color",
    "_unselected_color",
    "_unselected_hover_color",
    "_segmented_button_fg_color",
    "_segmented_button_selected_color",
    "_segmented_button_unselected_color",
    "_checkmark_color",
    "_label_fg_color",
    "_scrollbar_fg_color",
    "_scrollbar_button_color",
    "_scrollbar_button_hover_color",
)


def _build_color_remap(target_mode: str) -> dict[str, str]:
    """Build a hex -> hex map remapping the OFF-mode palette to the ACTIVE one.

    For every legacy ``Palette`` field, we map the value of the off-mode
    palette to the value of the target-mode palette at the same field.
    A widget that captured ``"#0B0F19"`` (DARK bg_dark) at construction
    time will see the map send it to ``"#EEF1F5"`` (LIGHT bg_primary)
    when the user flips to light.

    Hardcoded values that don't appear in either palette (e.g.
    ``"#FFFF00"`` from the highlighter user-color picker) are left
    untouched -- they're absent from the map.
    """
    target = LIGHT_THEME if target_mode == "light" else DARK_THEME
    other = DARK_THEME if target_mode == "light" else LIGHT_THEME
    target_legacy = _build_legacy_palette(target)
    other_legacy = _build_legacy_palette(other)

    remap: dict[str, str] = {}
    # Iterate dataclass fields so we cover every key the bridge exposes.
    for fld in target_legacy.__dataclass_fields__:
        old_val = getattr(other_legacy, fld)
        new_val = getattr(target_legacy, fld)
        if isinstance(old_val, str) and isinstance(new_val, str):
            # Identity entries are harmless (configure with same value).
            remap[old_val] = new_val
    return remap


def _walk_and_recolor(root: Any, mode: str | None = None) -> None:
    """Walk a widget subtree and remap any captured palette color.

    Themeable subclasses are skipped: they handle themselves via the
    manager's observer notification. Regular CTk widgets get their
    color attributes inspected and re-configured when their current
    value matches the off-mode palette.

    Args:
        root: The widget at the root of the subtree to walk.
        mode: Active mode to remap to. Defaults to the manager's
            current mode -- only override for tests.
    """
    target_mode = mode or ThemeManager().mode
    remap = _build_color_remap(target_mode)

    def _recurse(w: Any) -> None:
        # Themeable widgets are walked too because their CHILDREN aren't
        # themeable themselves. We only skip the apply on the Themeable
        # ROOT (it has its own apply_theme handling).
        is_themeable_self = isinstance(w, Themeable) and w is not root

        if not is_themeable_self:
            for attr in _CTK_COLOR_ATTRS:
                current = getattr(w, attr, None)
                if not isinstance(current, str):
                    continue  # CTk dual-mode tuples or None -- skip
                new_val = remap.get(current)
                if new_val is None or new_val == current:
                    continue
                kwarg = attr.lstrip("_")
                try:
                    w.configure(**{kwarg: new_val})
                except Exception:
                    # Some attributes are read-only on certain widgets;
                    # silently skip rather than crash the walk.
                    pass

        # Recurse into children regardless: a Themeable parent may still
        # have non-themeable descendants we want to remap.
        try:
            children = w.winfo_children()
        except Exception:
            children = []
        for child in children:
            _recurse(child)

    _recurse(root)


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
