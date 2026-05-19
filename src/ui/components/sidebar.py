"""
Sidebar navigation component for PDF Tools Pro.

Since v1.0.x the sidebar also hosts a small **Paramètres** section at
the bottom (continue_on_error toggle + max_workers slider). The
header-mounted ⚙ gear and the standalone Settings page were both
removed; everything fits in the sidebar so the user finds the app's
config in one consistent place.
"""

from collections.abc import Callable
from dataclasses import dataclass

import customtkinter as ctk

from ..theme import Theme


@dataclass
class SidebarItem:
    """Sidebar menu item."""

    id: str
    label: str
    icon: str
    tooltip: str = ""


class Sidebar(ctk.CTkFrame):
    """Modern sidebar navigation (dark-only since v1.0.x)."""

    def __init__(self, master, items: list[SidebarItem], on_select: Callable[[str], None] | None = None, **kwargs) -> None:
        """Initialize sidebar."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(master, fg_color=self.colors.bg_dark, corner_radius=0, **kwargs)

        self.items = items
        self.on_select = on_select
        self.selected_id: str | None = None
        self.buttons: dict = {}

        # Late import to dodge a circular dependency (Config is a leaf
        # module, but at import-time it pulls in the logger which pulls
        # in the theme).
        from ...core.config import Config

        self._config = Config()

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create sidebar widgets."""
        # Logo/Title area
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=16, pady=(20, 10))

        # App icon
        icon_label = ctk.CTkLabel(title_frame, text="📄", font=("Segoe UI", 32))
        icon_label.pack(pady=(0, 5))

        # App title
        self._title_label = ctk.CTkLabel(
            title_frame, text="PDF Tools Pro", font=("Segoe UI", 16, "bold"), text_color=self.colors.text_primary
        )
        self._title_label.pack()

        # Version
        self._version_label = ctk.CTkLabel(
            title_frame, text="v1.0.0", font=("Segoe UI", 10), text_color=self.colors.text_muted
        )
        self._version_label.pack()

        # Separator
        self._separator = ctk.CTkFrame(self, fg_color=self.colors.border, height=1)
        self._separator.pack(fill="x", padx=16, pady=15)

        # Navigation items
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.pack(fill="x", padx=8)

        for item in self.items:
            btn = self._create_nav_button(nav_frame, item)
            self.buttons[item.id] = btn

        # Spacer pushes the settings + help block to the bottom of the
        # sidebar regardless of how many nav items are present.
        spacer = ctk.CTkFrame(self, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        # ---- Settings panel (inlined, replaces removed Settings page) --
        self._build_settings_section()

        # ---- Help row --------------------------------------------------
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="x", padx=8, pady=(8, 16))

        self._help_btn = ctk.CTkButton(
            bottom_frame,
            text="❓  Aide",
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=self.colors.bg_light,
            text_color=self.colors.text_secondary,
            anchor="w",
            height=40,
            command=lambda: self._on_item_click("help"),
        )
        self._help_btn.pack(fill="x", pady=2)

    def _build_settings_section(self) -> None:
        """Create the inlined Paramètres panel at the bottom of the sidebar.

        Wired settings (all persisted via Config so they survive a
        restart):

            * ``continue_on_error`` -- continue a batch run when one
              file fails (default True).
            * ``max_workers``       -- parallelism cap (1..8, default 4).
        """
        section = ctk.CTkFrame(self, fg_color=self.colors.bg_medium, corner_radius=10)
        section.pack(fill="x", padx=8, pady=(0, 4))

        # Header
        header_row = ctk.CTkFrame(section, fg_color="transparent")
        header_row.pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkLabel(
            header_row,
            text="⚙  Paramètres",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
            anchor="w",
        ).pack(side="left")

        # continue_on_error toggle
        self._coe_var = ctk.BooleanVar(value=bool(self._config.get("continue_on_error", True)))

        def _on_coe_toggle() -> None:
            self._config.set("continue_on_error", self._coe_var.get())

        ctk.CTkSwitch(
            section,
            text="Continuer en cas d'erreur",
            variable=self._coe_var,
            command=_on_coe_toggle,
            font=("Segoe UI", 10),
            text_color=self.colors.text_secondary,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(fill="x", padx=8, pady=(0, 6))

        # Workers row
        workers_row = ctk.CTkFrame(section, fg_color="transparent")
        workers_row.pack(fill="x", padx=8, pady=(0, 4))

        ctk.CTkLabel(
            workers_row,
            text="Threads",
            font=("Segoe UI", 10),
            text_color=self.colors.text_secondary,
        ).pack(side="left")

        self._workers_value_label = ctk.CTkLabel(
            workers_row,
            text=str(int(self._config.get("max_workers", 4))),
            font=("Segoe UI", 10, "bold"),
            text_color=self.colors.text_primary,
            width=20,
        )
        self._workers_value_label.pack(side="right")

        self._workers_var = ctk.IntVar(value=int(self._config.get("max_workers", 4)))

        def _on_workers_change(value: float) -> None:
            n = int(value)
            self._workers_var.set(n)
            self._workers_value_label.configure(text=str(n))
            self._config.set("max_workers", n)

        ctk.CTkSlider(
            section,
            from_=1,
            to=8,
            number_of_steps=7,
            variable=self._workers_var,
            command=_on_workers_change,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(fill="x", padx=8, pady=(0, 10))

    def _create_nav_button(self, parent, item: SidebarItem) -> ctk.CTkButton:
        """Create navigation button."""
        btn = ctk.CTkButton(
            parent,
            text=f"{item.icon}  {item.label}",
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color=self.colors.bg_light,
            text_color=self.colors.text_primary,
            anchor="w",
            height=44,
            corner_radius=8,
            command=lambda i=item.id: self._on_item_click(i),
        )
        btn.pack(fill="x", pady=2)

        # Add tooltip
        if item.tooltip:
            from .tooltip import ToolTip

            ToolTip(btn, item.tooltip)

        return btn

    def _on_item_click(self, item_id: str) -> None:
        """Handle item click."""
        self.select(item_id)
        if self.on_select:
            self.on_select(item_id)

    def select(self, item_id: str) -> None:
        """Select an item."""
        # Deselect previous
        if self.selected_id and self.selected_id in self.buttons:
            self.buttons[self.selected_id].configure(fg_color="transparent", text_color=self.colors.text_primary)
        # Select new -- white text on accent for clear focus state
        if item_id in self.buttons:
            self.buttons[item_id].configure(fg_color=self.colors.primary, text_color="#FFFFFF")
        self.selected_id = item_id

    def get_selected(self) -> str | None:
        """Get selected item ID."""
        return self.selected_id


# Default sidebar items
DEFAULT_SIDEBAR_ITEMS = [
    SidebarItem("toolkit", "Boîte à outils", "🧰", "Opérations PDF avancées — incluant OCR, PDF/A, découpages avancés, filigrane image, métadonnées XMP (Ctrl+1)"),
    SidebarItem("extractor", "Extracteur", "📤", "Extraire les annotations — incluant export Markdown, filtres et gestionnaire d'URI (Ctrl+2)"),
    SidebarItem("highlighter", "Surlignage", "🖍", "Surligner — incluant profils multi-listes, détection d'entités, groupes nommés et 4 styles (Ctrl+3)"),
    SidebarItem("annotator", "Annotateur", "📝", "Annoter — incluant notes ancrées, lot CSV, remplissage de formulaires (Ctrl+4)"),
    SidebarItem("renamer", "Renommeur", "🏷", "Renommer — incluant CrossRef, arborescence automatique, exports bibliographiques (Ctrl+5)"),
]
