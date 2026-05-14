"""
Tooltip component for PDF Tools Pro.
"""

import tkinter as tk

import customtkinter as ctk

from ..theme import ThemeManager


class ToolTip:
    """Tooltip widget that appears on hover.

    Bug-fix v1.0.x (T-009): CTkButton's hover_color is implemented
    via internal Enter/Leave bindings on its inner canvas, NOT on the
    outer ctk frame. Calling ``widget.bind("<Enter>", ...)`` without
    ``add="+"`` would replace those internals and the tooltip never
    fired (or fired only intermittently depending on the geometry).
    The fix:
      * use ``add="+"`` so we stack over existing bindings
      * also bind on the inner ``_canvas`` when CTkButton exposes it,
        because that's the widget that actually receives mouse Enter
        before the outer frame on some CTk versions.
    """

    def __init__(self, widget: ctk.CTkBaseClass, text: str, delay: int = 500, wrap_length: int = 300) -> None:
        """Initialize tooltip."""
        self.widget = widget
        self.text = text
        self.delay = delay
        self.wrap_length = wrap_length

        self.tooltip_window: tk.Toplevel | None = None
        self.after_id: str | None = None

        # Stack on top of any existing bindings (notably CTkButton's
        # internal hover handler) instead of replacing them.
        self.widget.bind("<Enter>", self._on_enter, add="+")
        self.widget.bind("<Leave>", self._on_leave, add="+")
        self.widget.bind("<ButtonPress>", self._on_leave, add="+")

        # Some CTk widgets nest a tk Canvas; bind to it too so we
        # catch the hover whether the cursor enters through the
        # outer frame or the inner canvas.
        inner = getattr(widget, "_canvas", None)
        if inner is not None and hasattr(inner, "bind"):
            inner.bind("<Enter>", self._on_enter, add="+")
            inner.bind("<Leave>", self._on_leave, add="+")

    def _on_enter(self, event=None) -> None:
        """Handle mouse enter."""
        self._schedule_show()

    def _on_leave(self, event=None) -> None:
        """Handle mouse leave."""
        self._cancel_schedule()
        self._hide()

    def _schedule_show(self) -> None:
        """Schedule tooltip to show after delay."""
        self._cancel_schedule()
        self.after_id = self.widget.after(self.delay, self._show)

    def _cancel_schedule(self) -> None:
        """Cancel scheduled show."""
        if self.after_id:
            self.widget.after_cancel(self.after_id)
            self.after_id = None

    def _show(self) -> None:
        """Show tooltip."""
        if self.tooltip_window:
            return

        # Get widget position
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5

        # Use a vanilla tk.Toplevel: CTkToplevel sometimes mis-handles
        # ``wm_overrideredirect(True)`` (the title bar reappears on
        # Windows) which made the tooltip flicker / show as a normal
        # window. tk.Toplevel + an inner CTk frame gives us the look
        # without the window-manager artefacts.
        tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tw.wm_attributes("-topmost", True)
        # ``transient`` makes the tooltip not appear in the taskbar
        # and follow the parent's z-order on minimization.
        try:
            tw.transient(self.widget.winfo_toplevel())
        except Exception:
            pass

        self.tooltip_window = tw

        # Pull the active theme colors at SHOW time -- ensures every
        # newly-shown tooltip respects the current mode without us
        # having to register a Themeable on a never-shown Toplevel.
        tm = ThemeManager()
        # Tooltips look better with a contrasting bg vs the active mode:
        # in dark mode use a slightly elevated dark; in light mode use a
        # dark backdrop to pop against a bright surface.
        if tm.mode == "light":
            tt_bg = "#1E2733"  # match LIGHT_THEME.text_primary -- legible white-on-dark
            tt_border = "#4A5566"
            tt_fg = "#FFFFFF"
        else:
            tt_bg = tm.get("bg_elevated")
            tt_border = tm.get("border")
            tt_fg = tm.get("text_primary")

        frame = ctk.CTkFrame(tw, fg_color=tt_bg, corner_radius=6, border_width=1, border_color=tt_border)
        frame.pack(fill="both", expand=True)

        label = ctk.CTkLabel(
            frame,
            text=self.text,
            text_color=tt_fg,
            font=("Segoe UI", 11),
            wraplength=self.wrap_length,
            justify="left",
            padx=10,
            pady=6,
        )
        label.pack()

    def _hide(self) -> None:
        """Hide tooltip."""
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

    def update_text(self, text: str) -> None:
        """Update tooltip text."""
        self.text = text
        if self.tooltip_window:
            self._hide()
            self._show()


def add_tooltip(widget: ctk.CTkBaseClass, text: str, **kwargs) -> ToolTip:
    """Convenience function to add tooltip to widget."""
    return ToolTip(widget, text, **kwargs)
