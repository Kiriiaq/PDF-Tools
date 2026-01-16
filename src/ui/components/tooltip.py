"""
Tooltip component for PDF Tools Pro.
"""

import customtkinter as ctk
from typing import Optional


class ToolTip:
    """Tooltip widget that appears on hover."""

    def __init__(self, widget: ctk.CTkBaseClass, text: str,
                 delay: int = 500, wrap_length: int = 300):
        """Initialize tooltip."""
        self.widget = widget
        self.text = text
        self.delay = delay
        self.wrap_length = wrap_length

        self.tooltip_window: Optional[ctk.CTkToplevel] = None
        self.after_id: Optional[str] = None

        # Bind events
        self.widget.bind("<Enter>", self._on_enter)
        self.widget.bind("<Leave>", self._on_leave)
        self.widget.bind("<ButtonPress>", self._on_leave)

    def _on_enter(self, event=None):
        """Handle mouse enter."""
        self._schedule_show()

    def _on_leave(self, event=None):
        """Handle mouse leave."""
        self._cancel_schedule()
        self._hide()

    def _schedule_show(self):
        """Schedule tooltip to show after delay."""
        self._cancel_schedule()
        self.after_id = self.widget.after(self.delay, self._show)

    def _cancel_schedule(self):
        """Cancel scheduled show."""
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None

    def _show(self):
        """Show tooltip."""
        if self.tooltip_window:
            return

        # Get widget position
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5

        # Create tooltip window
        self.tooltip_window = ctk.CTkToplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_geometry(f"+{x}+{y}")

        # Make tooltip stay on top
        self.tooltip_window.wm_attributes("-topmost", True)

        # Create tooltip frame
        frame = ctk.CTkFrame(
            self.tooltip_window,
            fg_color="#1E293B",
            corner_radius=6,
            border_width=1,
            border_color="#334155"
        )
        frame.pack(fill="both", expand=True)

        # Create label
        label = ctk.CTkLabel(
            frame,
            text=self.text,
            text_color="#F8FAFC",
            font=("Segoe UI", 11),
            wraplength=self.wrap_length,
            justify="left",
            padx=10,
            pady=6
        )
        label.pack()

    def _hide(self):
        """Hide tooltip."""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

    def update_text(self, text: str):
        """Update tooltip text."""
        self.text = text
        if self.tooltip_window:
            self._hide()
            self._show()


def add_tooltip(widget: ctk.CTkBaseClass, text: str, **kwargs) -> ToolTip:
    """Convenience function to add tooltip to widget."""
    return ToolTip(widget, text, **kwargs)
