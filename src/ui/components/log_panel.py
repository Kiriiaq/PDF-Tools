"""
Log panel component for PDF Tools Pro.
Real-time log display with filtering.
"""

import customtkinter as ctk
from typing import Optional, Callable
from datetime import datetime

from ..theme import Theme
from ...core.logger import LogLevel, LogEntry


class LogPanel(ctk.CTkFrame):
    """Panel for displaying real-time logs."""

    def __init__(self, master, **kwargs):
        """Initialize log panel."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(
            master,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            **kwargs
        )

        self.log_level = LogLevel.INFO
        self.auto_scroll = True
        self.max_lines = 500

        self._create_widgets()

    def _create_widgets(self):
        """Create log panel widgets."""
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        # Title
        title = ctk.CTkLabel(
            header,
            text="📋 Logs",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # Controls
        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        # Log level filter
        self.level_menu = ctk.CTkOptionMenu(
            controls,
            values=["DEBUG", "INFO", "WARNING", "ERROR"],
            command=self._on_level_change,
            width=100,
            height=28,
            fg_color=self.colors.bg_light,
            button_color=self.colors.primary,
            dropdown_fg_color=self.colors.surface,
            font=("Segoe UI", 11)
        )
        self.level_menu.set("INFO")
        self.level_menu.pack(side="left", padx=4)

        # Auto-scroll toggle
        self.auto_scroll_switch = ctk.CTkSwitch(
            controls,
            text="Auto-scroll",
            width=40,
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
            command=self._on_auto_scroll_toggle
        )
        self.auto_scroll_switch.select()
        self.auto_scroll_switch.pack(side="left", padx=8)

        # Clear button
        clear_btn = ctk.CTkButton(
            controls,
            text="🗑️",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self.clear
        )
        clear_btn.pack(side="left", padx=4)

        # Export button
        export_btn = ctk.CTkButton(
            controls,
            text="💾",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self._on_export
        )
        export_btn.pack(side="left")

        # Log text area
        self.log_text = ctk.CTkTextbox(
            self,
            fg_color=self.colors.bg_dark,
            text_color=self.colors.text_primary,
            font=("Consolas", 11),
            corner_radius=8,
            state="disabled"
        )
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Configure tags for different log levels
        self.log_text._textbox.tag_configure("DEBUG", foreground="#94A3B8")
        self.log_text._textbox.tag_configure("INFO", foreground="#F8FAFC")
        self.log_text._textbox.tag_configure("SUCCESS", foreground="#22C55E")
        self.log_text._textbox.tag_configure("WARNING", foreground="#F59E0B")
        self.log_text._textbox.tag_configure("ERROR", foreground="#EF4444")
        self.log_text._textbox.tag_configure("timestamp", foreground="#64748B")
        self.log_text._textbox.tag_configure("module", foreground="#3B82F6")

    def _on_level_change(self, level: str):
        """Handle log level change."""
        self.log_level = LogLevel[level]

    def _on_auto_scroll_toggle(self):
        """Handle auto-scroll toggle."""
        self.auto_scroll = self.auto_scroll_switch.get()

    def _on_export(self):
        """Handle export button click."""
        from tkinter import filedialog

        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Exporter les logs"
        )

        if path:
            self.export_to_file(path)

    def add_log(self, entry: LogEntry):
        """Add a log entry."""
        if entry.level.value < self.log_level.value:
            return

        self.log_text.configure(state="normal")

        # Format timestamp
        timestamp = entry.timestamp.strftime("[%H:%M:%S]")

        # Insert with tags
        self.log_text._textbox.insert("end", timestamp + " ", "timestamp")

        if entry.module:
            self.log_text._textbox.insert("end", f"[{entry.module}] ", "module")

        self.log_text._textbox.insert("end", f"[{entry.level.name}] ", entry.level.name)
        self.log_text._textbox.insert("end", entry.message + "\n", entry.level.name)

        # Limit lines
        lines = int(self.log_text._textbox.index("end-1c").split(".")[0])
        if lines > self.max_lines:
            self.log_text._textbox.delete("1.0", f"{lines - self.max_lines}.0")

        self.log_text.configure(state="disabled")

        # Auto-scroll
        if self.auto_scroll:
            self.log_text._textbox.see("end")

    def log(self, level: LogLevel, message: str, module: str = ""):
        """Log a message."""
        entry = LogEntry(
            timestamp=datetime.now(),
            level=level,
            message=message,
            module=module
        )
        self.add_log(entry)

    def info(self, message: str, module: str = ""):
        """Log info message."""
        self.log(LogLevel.INFO, message, module)

    def success(self, message: str, module: str = ""):
        """Log success message."""
        self.log(LogLevel.SUCCESS, message, module)

    def warning(self, message: str, module: str = ""):
        """Log warning message."""
        self.log(LogLevel.WARNING, message, module)

    def error(self, message: str, module: str = ""):
        """Log error message."""
        self.log(LogLevel.ERROR, message, module)

    def debug(self, message: str, module: str = ""):
        """Log debug message."""
        self.log(LogLevel.DEBUG, message, module)

    def clear(self):
        """Clear all logs."""
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def export_to_file(self, path: str):
        """Export logs to file."""
        content = self.log_text.get("1.0", "end")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)

    def set_log_level(self, level: LogLevel):
        """Set minimum log level."""
        self.log_level = level
        self.level_menu.set(level.name)
