"""
Sidebar navigation component for PDF Tools Pro.
"""

import customtkinter as ctk
from typing import List, Callable, Optional
from dataclasses import dataclass

from ..theme import Theme, Colors


@dataclass
class SidebarItem:
    """Sidebar menu item."""
    id: str
    label: str
    icon: str
    tooltip: str = ""


class Sidebar(ctk.CTkFrame):
    """Modern sidebar navigation."""

    def __init__(self, master, items: List[SidebarItem],
                 on_select: Optional[Callable[[str], None]] = None,
                 **kwargs):
        """Initialize sidebar."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(
            master,
            fg_color=self.colors.bg_dark,
            corner_radius=0,
            **kwargs
        )

        self.items = items
        self.on_select = on_select
        self.selected_id: Optional[str] = None
        self.buttons: dict = {}

        self._create_widgets()

    def _create_widgets(self):
        """Create sidebar widgets."""
        # Logo/Title area
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=16, pady=(20, 10))

        # App icon
        icon_label = ctk.CTkLabel(
            title_frame,
            text="📄",
            font=("Segoe UI", 32)
        )
        icon_label.pack(pady=(0, 5))

        # App title
        title_label = ctk.CTkLabel(
            title_frame,
            text="PDF Tools Pro",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors.text_primary
        )
        title_label.pack()

        # Version
        version_label = ctk.CTkLabel(
            title_frame,
            text="v1.0.0",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted
        )
        version_label.pack()

        # Separator
        separator = ctk.CTkFrame(self, fg_color=self.colors.border, height=1)
        separator.pack(fill="x", padx=16, pady=15)

        # Navigation items
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, padx=8)

        for item in self.items:
            btn = self._create_nav_button(nav_frame, item)
            self.buttons[item.id] = btn

        # Bottom section
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="x", padx=8, pady=16)

        # Settings button
        settings_btn = ctk.CTkButton(
            bottom_frame,
            text="⚙️  Paramètres",
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=self.colors.bg_light,
            text_color=self.colors.text_secondary,
            anchor="w",
            height=40,
            command=lambda: self._on_item_click("settings")
        )
        settings_btn.pack(fill="x", pady=2)

        # Help button
        help_btn = ctk.CTkButton(
            bottom_frame,
            text="❓  Aide",
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=self.colors.bg_light,
            text_color=self.colors.text_secondary,
            anchor="w",
            height=40,
            command=lambda: self._on_item_click("help")
        )
        help_btn.pack(fill="x", pady=2)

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
            command=lambda i=item.id: self._on_item_click(i)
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
        # Deselect previous
        if self.selected_id and self.selected_id in self.buttons:
            self.buttons[self.selected_id].configure(
                fg_color="transparent",
                text_color=self.colors.text_primary
            )

        # Select new
        if item_id in self.buttons:
            self.buttons[item_id].configure(
                fg_color=self.colors.primary,
                text_color=self.colors.text_primary
            )

        self.selected_id = item_id

    def get_selected(self) -> Optional[str]:
        """Get selected item ID."""
        return self.selected_id


# Default sidebar items
DEFAULT_SIDEBAR_ITEMS = [
    SidebarItem("annotator", "Annotateur", "📝", "Ajouter des annotations aux PDFs"),
    SidebarItem("extractor", "Extracteur", "📤", "Extraire les annotations des PDFs"),
    SidebarItem("highlighter", "Surlignage", "🖍️", "Surligner des mots dans les PDFs"),
    SidebarItem("renamer", "Renommeur", "🏷️", "Renommer intelligemment les PDFs"),
    SidebarItem("toolkit", "Boîte à outils", "🧰", "Opérations PDF avancées"),
]
