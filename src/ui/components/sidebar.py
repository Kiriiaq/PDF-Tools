"""
Sidebar navigation component for PDF Tools Pro.
"""

from collections.abc import Callable
from dataclasses import dataclass

import customtkinter as ctk

from ..theme import Theme, Themeable, ThemeManager


@dataclass
class SidebarItem:
    """Sidebar menu item."""

    id: str
    label: str
    icon: str
    tooltip: str = ""


class Sidebar(Themeable, ctk.CTkFrame):
    """Modern sidebar navigation. Themeable: live re-color on switch."""

    def __init__(self, master, items: list[SidebarItem], on_select: Callable[[str], None] | None = None, **kwargs):
        """Initialize sidebar."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(master, fg_color=self.colors.bg_dark, corner_radius=0, **kwargs)

        self.items = items
        self.on_select = on_select
        self.selected_id: str | None = None
        self.buttons: dict = {}

        self._create_widgets()

    def _create_widgets(self):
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
        nav_frame.pack(fill="both", expand=True, padx=8)

        for item in self.items:
            btn = self._create_nav_button(nav_frame, item)
            self.buttons[item.id] = btn

        # Bottom section
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="x", padx=8, pady=16)

        # NOTE: the Paramètres button used to live here. The Settings
        # page was removed in v1.0.x because every setting it exposed
        # is now reachable from the spot where it actually applies:
        #     * Theme        -> ☀/🌙 toggle in the page header
        #     * Log level    -> dropdown in the LogPanel header
        #     * Save logs    -> 💾 toggle in the LogPanel header
        #     * Log dir      -> 📁 picker in the LogPanel header
        #     * Compression  -> per-op options in Toolkit
        # The "settings" item id is also removed from the dispatcher
        # so any leftover Ctrl+6 binding becomes a no-op rather than
        # crash. Help stays since it remains a static page.

        # Help button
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

    # ------------------------------------------------------------------
    # Themeable contract
    # ------------------------------------------------------------------
    def apply_theme(self) -> None:
        """Re-read every color from :class:`ThemeManager` and re-apply."""
        tm = ThemeManager()
        self.colors = self.theme.colors  # legacy bridge sync
        try:
            self.configure(fg_color=tm.get("bg_primary"))
        except Exception:
            return
        if hasattr(self, "_title_label"):
            self._title_label.configure(text_color=tm.get("text_primary"))
        if hasattr(self, "_version_label"):
            self._version_label.configure(text_color=tm.get("text_secondary"))
        if hasattr(self, "_separator"):
            self._separator.configure(fg_color=tm.get("border"))
        if hasattr(self, "_help_btn"):
            self._help_btn.configure(
                hover_color=tm.get("bg_elevated"),
                text_color=tm.get("text_secondary"),
            )
        # Nav buttons: re-color all + repaint the selected one
        for btn_id, btn in self.buttons.items():
            if btn_id == self.selected_id:
                btn.configure(fg_color=tm.get("accent"), text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=tm.get("text_primary"))
            btn.configure(hover_color=tm.get("bg_elevated"))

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

    def _on_item_click(self, item_id: str):
        """Handle item click."""
        self.select(item_id)
        if self.on_select:
            self.on_select(item_id)

    def select(self, item_id: str):
        """Select an item."""
        tm = ThemeManager()
        # Deselect previous
        if self.selected_id and self.selected_id in self.buttons:
            self.buttons[self.selected_id].configure(fg_color="transparent", text_color=tm.get("text_primary"))
        # Select new -- white text on accent for clear focus state
        if item_id in self.buttons:
            self.buttons[item_id].configure(fg_color=tm.get("accent"), text_color="#FFFFFF")
        self.selected_id = item_id

    def get_selected(self) -> str | None:
        """Get selected item ID."""
        return self.selected_id


# Default sidebar items
DEFAULT_SIDEBAR_ITEMS = [
    SidebarItem("annotator", "Annotateur", "📝", "Ajouter des annotations aux PDFs"),
    SidebarItem("extractor", "Extracteur", "📤", "Extraire les annotations des PDFs"),
    SidebarItem("highlighter", "Surlignage", "🖍", "Surligner des mots dans les PDFs"),
    SidebarItem("renamer", "Renommeur", "🏷", "Renommer intelligemment les PDFs"),
    SidebarItem("toolkit", "Boîte à outils", "🧰", "Opérations PDF avancées"),
]
