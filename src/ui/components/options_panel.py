"""
Options panel component for PDF Tools Pro.
Advanced options configuration.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import customtkinter as ctk

from ..theme import Theme, Themeable, _walk_and_recolor
from .tooltip import ToolTip


@dataclass
class OptionDefinition:
    """Option definition."""

    id: str
    label: str
    type: str  # "bool", "int", "float", "str", "choice", "color", "file", "folder"
    default: Any
    tooltip: str = ""
    choices: list[str] = None
    min_value: float = None
    max_value: float = None
    step: float = 1


class OptionsPanel(Themeable, ctk.CTkScrollableFrame):
    """Panel for advanced options configuration. Themeable: live re-color."""

    def __init__(
        self,
        master,
        options: list[OptionDefinition] | None = None,
        on_change: Callable[[str, Any], None] | None = None,
        **kwargs,
    ):
        """Initialize options panel."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(master, fg_color=self.colors.bg_medium, corner_radius=12, **kwargs)

        self.options = options or []
        self.on_change = on_change
        self.widgets: dict[str, Any] = {}
        self.values: dict[str, Any] = {}

        self._create_widgets()

    def apply_theme(self) -> None:
        """Re-color via the recursive walker."""
        self.colors = self.theme.colors
        try:
            _walk_and_recolor(self)
        except Exception:
            pass

    def _create_widgets(self) -> None:
        """Create options widgets."""
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(8, 12))

        title = ctk.CTkLabel(
            header, text="⚙️ Options avancées", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # Reset button
        reset_btn = ctk.CTkButton(
            header,
            text="↺ Réinitialiser",
            width=100,
            height=28,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 11),
            command=self.reset_to_defaults,
        )
        reset_btn.pack(side="right")

        # Options
        for option in self.options:
            self._create_option_widget(option)

    def _create_option_widget(self, option: OptionDefinition) -> None:
        """Create widget for an option."""
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", padx=8, pady=6)

        # Label
        label = ctk.CTkLabel(
            frame, text=option.label, font=("Segoe UI", 12), text_color=self.colors.text_primary, anchor="w"
        )
        label.pack(fill="x")

        # Add tooltip
        if option.tooltip:
            ToolTip(label, option.tooltip)

        # Initialize value
        self.values[option.id] = option.default

        # Create appropriate widget based on type
        if option.type == "bool":
            widget = self._create_bool_widget(frame, option)
        elif option.type == "int":
            widget = self._create_int_widget(frame, option)
        elif option.type == "float":
            widget = self._create_float_widget(frame, option)
        elif option.type == "str":
            widget = self._create_str_widget(frame, option)
        elif option.type == "choice":
            widget = self._create_choice_widget(frame, option)
        elif option.type == "color":
            widget = self._create_color_widget(frame, option)
        elif option.type == "file":
            widget = self._create_file_widget(frame, option)
        elif option.type == "folder":
            widget = self._create_folder_widget(frame, option)
        else:
            widget = None

        self.widgets[option.id] = widget

    def _create_bool_widget(self, parent, option: OptionDefinition):
        """Create boolean switch widget."""
        var = ctk.BooleanVar(value=option.default)

        switch = ctk.CTkSwitch(
            parent,
            text="Activé" if option.default else "Désactivé",
            variable=var,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
            font=("Segoe UI", 11),
            command=lambda: self._on_bool_change(option.id, var, switch),
        )
        switch.pack(anchor="w", pady=4)

        return {"var": var, "widget": switch}

    def _on_bool_change(self, option_id: str, var, switch) -> None:
        """Handle boolean change."""
        value = var.get()
        self.values[option_id] = value
        switch.configure(text="Activé" if value else "Désactivé")

        if self.on_change:
            self.on_change(option_id, value)

    def _create_int_widget(self, parent, option: OptionDefinition):
        """Create integer input widget."""
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", pady=4)

        var = ctk.IntVar(value=option.default)

        if option.min_value is not None and option.max_value is not None:
            # Use slider
            slider = ctk.CTkSlider(
                container,
                from_=option.min_value,
                to=option.max_value,
                variable=var,
                fg_color=self.colors.bg_light,
                progress_color=self.colors.primary,
                command=lambda v: self._on_slider_change(option.id, var, value_label),
            )
            slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

            value_label = ctk.CTkLabel(
                container,
                text=str(option.default),
                font=("Segoe UI", 11),
                text_color=self.colors.text_secondary,
                width=50,
            )
            value_label.pack(side="right")

            return {"var": var, "widget": slider, "label": value_label}
        else:
            # Use entry
            entry = ctk.CTkEntry(
                container,
                textvariable=var,
                width=100,
                fg_color=self.colors.bg_light,
                border_color=self.colors.border,
                font=("Segoe UI", 11),
            )
            entry.pack(anchor="w")
            entry.bind("<FocusOut>", lambda e: self._on_entry_change(option.id, var))

            return {"var": var, "widget": entry}

    def _on_slider_change(self, option_id: str, var, label) -> None:
        """Handle slider change."""
        value = int(var.get())
        self.values[option_id] = value
        label.configure(text=str(value))

        if self.on_change:
            self.on_change(option_id, value)

    def _on_entry_change(self, option_id: str, var) -> None:
        """Handle entry change."""
        try:
            value = var.get()
            self.values[option_id] = value

            if self.on_change:
                self.on_change(option_id, value)
        except Exception:
            pass

    def _create_float_widget(self, parent, option: OptionDefinition):
        """Create float input widget."""
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", pady=4)

        var = ctk.DoubleVar(value=option.default)

        if option.min_value is not None and option.max_value is not None:
            slider = ctk.CTkSlider(
                container,
                from_=option.min_value,
                to=option.max_value,
                variable=var,
                fg_color=self.colors.bg_light,
                progress_color=self.colors.primary,
                command=lambda v: self._on_float_slider_change(option.id, var, value_label),
            )
            slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

            value_label = ctk.CTkLabel(
                container,
                text=f"{option.default:.2f}",
                font=("Segoe UI", 11),
                text_color=self.colors.text_secondary,
                width=50,
            )
            value_label.pack(side="right")

            return {"var": var, "widget": slider, "label": value_label}
        else:
            entry = ctk.CTkEntry(
                container,
                textvariable=var,
                width=100,
                fg_color=self.colors.bg_light,
                border_color=self.colors.border,
                font=("Segoe UI", 11),
            )
            entry.pack(anchor="w")

            return {"var": var, "widget": entry}

    def _on_float_slider_change(self, option_id: str, var, label) -> None:
        """Handle float slider change."""
        value = var.get()
        self.values[option_id] = value
        label.configure(text=f"{value:.2f}")

        if self.on_change:
            self.on_change(option_id, value)

    def _create_str_widget(self, parent, option: OptionDefinition):
        """Create string input widget."""
        var = ctk.StringVar(value=option.default)

        entry = ctk.CTkEntry(
            parent,
            textvariable=var,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            font=("Segoe UI", 11),
        )
        entry.pack(fill="x", pady=4)
        entry.bind("<FocusOut>", lambda e: self._on_str_change(option.id, var))

        return {"var": var, "widget": entry}

    def _on_str_change(self, option_id: str, var) -> None:
        """Handle string change."""
        value = var.get()
        self.values[option_id] = value

        if self.on_change:
            self.on_change(option_id, value)

    def _create_choice_widget(self, parent, option: OptionDefinition):
        """Create choice dropdown widget."""
        var = ctk.StringVar(value=option.default)

        dropdown = ctk.CTkOptionMenu(
            parent,
            values=option.choices or [],
            variable=var,
            fg_color=self.colors.bg_light,
            button_color=self.colors.primary,
            dropdown_fg_color=self.colors.surface,
            font=("Segoe UI", 11),
            command=lambda v: self._on_choice_change(option.id, v),
        )
        dropdown.pack(anchor="w", pady=4)

        return {"var": var, "widget": dropdown}

    def _on_choice_change(self, option_id: str, value: str) -> None:
        """Handle choice change."""
        self.values[option_id] = value

        if self.on_change:
            self.on_change(option_id, value)

    def _create_color_widget(self, parent, option: OptionDefinition):
        """Create color picker widget."""
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", pady=4)

        var = ctk.StringVar(value=option.default)

        color_preview = ctk.CTkFrame(container, width=32, height=32, fg_color=option.default, corner_radius=4)
        color_preview.pack(side="left", padx=(0, 8))

        entry = ctk.CTkEntry(
            container,
            textvariable=var,
            width=100,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            font=("Segoe UI", 11),
        )
        entry.pack(side="left")
        entry.bind("<FocusOut>", lambda e: self._on_color_change(option.id, var, color_preview))

        return {"var": var, "widget": entry, "preview": color_preview}

    def _on_color_change(self, option_id: str, var, preview) -> None:
        """Handle color change."""
        value = var.get()
        self.values[option_id] = value

        try:
            preview.configure(fg_color=value)
        except Exception:
            pass

        if self.on_change:
            self.on_change(option_id, value)

    def _create_file_widget(self, parent, option: OptionDefinition):
        """Create file picker widget."""
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", pady=4)

        var = ctk.StringVar(value=option.default)

        entry = ctk.CTkEntry(
            container,
            textvariable=var,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            font=("Segoe UI", 11),
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            container,
            text="...",
            width=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            command=lambda: self._browse_file(option.id, var),
        )
        browse_btn.pack(side="right")

        return {"var": var, "widget": entry}

    def _browse_file(self, option_id: str, var) -> None:
        """Browse for file."""
        from tkinter import filedialog

        path = filedialog.askopenfilename()
        if path:
            var.set(path)
            self.values[option_id] = path

            if self.on_change:
                self.on_change(option_id, path)

    def _create_folder_widget(self, parent, option: OptionDefinition):
        """Create folder picker widget."""
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="x", pady=4)

        var = ctk.StringVar(value=option.default)

        entry = ctk.CTkEntry(
            container,
            textvariable=var,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            font=("Segoe UI", 11),
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            container,
            text="...",
            width=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            command=lambda: self._browse_folder(option.id, var),
        )
        browse_btn.pack(side="right")

        return {"var": var, "widget": entry}

    def _browse_folder(self, option_id: str, var) -> None:
        """Browse for folder."""
        from tkinter import filedialog

        path = filedialog.askdirectory()
        if path:
            var.set(path)
            self.values[option_id] = path

            if self.on_change:
                self.on_change(option_id, path)

    def get_values(self) -> dict[str, Any]:
        """Get all option values."""
        return self.values.copy()

    def get_value(self, option_id: str) -> Any:
        """Get value for specific option."""
        return self.values.get(option_id)

    def set_value(self, option_id: str, value: Any) -> None:
        """Set value for specific option."""
        if option_id in self.widgets:
            self.values[option_id] = value
            widget_data = self.widgets[option_id]

            if "var" in widget_data:
                widget_data["var"].set(value)

    def reset_to_defaults(self) -> None:
        """Reset all options to defaults."""
        for option in self.options:
            self.set_value(option.id, option.default)

    def set_options(self, options: list[OptionDefinition]) -> None:
        """Set new options."""
        # Clear existing
        for widget in self.winfo_children():
            widget.destroy()

        self.options = options
        self.widgets.clear()
        self.values.clear()

        self._create_widgets()
