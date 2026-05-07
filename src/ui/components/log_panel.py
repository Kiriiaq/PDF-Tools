"""
Log panel component for PDF Tools Pro.
Real-time log display with filtering.

v1.0.x: this panel hosts every log-related setting that used to
live in the dedicated Settings page so the user manages logs from
the same spot they read them. Wired settings:

    * log_level    persisted via Config("log_level")
    * save_logs    persisted via Config("save_logs"); when ON the
                   global logger writes to ``log_dir/pdftoolspro.log``
    * log_dir      pickable via 📁; persisted via Config("log_dir")
"""

import os
from datetime import datetime
from tkinter import filedialog

import customtkinter as ctk

from ...core.config import Config
from ...core.logger import LogEntry, LogLevel, get_logger
from ..theme import Theme


class LogPanel(ctk.CTkFrame):
    """Panel for displaying real-time logs."""

    def __init__(self, master, **kwargs):
        """Initialize log panel."""
        self.theme = Theme()
        self.colors = self.theme.colors
        self.config = Config()

        super().__init__(master, fg_color=self.colors.bg_medium, corner_radius=12, **kwargs)

        # Hydrate the log level from config so reopening the app
        # restores the user's last filter choice.
        try:
            saved_level = self.config.get("log_level", "INFO")
            self.log_level = LogLevel[saved_level]
        except (KeyError, ValueError):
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
        title = ctk.CTkLabel(header, text="📋 Logs", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary)
        title.pack(side="left")

        # Controls
        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        # Log level filter (persisted in Config since v1.0.x)
        self.level_menu = ctk.CTkOptionMenu(
            controls,
            values=["DEBUG", "INFO", "WARNING", "ERROR"],
            command=self._on_level_change,
            width=100,
            height=28,
            fg_color=self.colors.bg_light,
            button_color=self.colors.primary,
            dropdown_fg_color=self.colors.surface,
            font=("Segoe UI", 11),
        )
        self.level_menu.set(self.log_level.name)
        self.level_menu.pack(side="left", padx=4)

        # Save-logs-to-file toggle (replaces the old Settings checkbox).
        # When ON, the global logger writes to ``log_dir/pdftoolspro.log``.
        self.save_logs_var = ctk.BooleanVar(value=bool(self.config.get("save_logs", True)))
        save_switch = ctk.CTkSwitch(
            controls,
            text="💾 fichier",
            width=40,
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
            variable=self.save_logs_var,
            command=self._on_save_logs_toggle,
        )
        save_switch.pack(side="left", padx=4)

        # Auto-scroll toggle
        self.auto_scroll_switch = ctk.CTkSwitch(
            controls,
            text="Auto-scroll",
            width=40,
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
            command=self._on_auto_scroll_toggle,
        )
        self.auto_scroll_switch.select()
        self.auto_scroll_switch.pack(side="left", padx=4)

        # Pick log directory (replaces the Settings entry + browse button).
        log_dir_btn = ctk.CTkButton(
            controls,
            text="📁",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self._on_pick_log_dir,
        )
        log_dir_btn.pack(side="left", padx=2)

        # Clear button
        clear_btn = ctk.CTkButton(
            controls,
            text="🗑️",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self.clear,
        )
        clear_btn.pack(side="left", padx=2)

        # Export button (text dump, distinct from save_logs which is
        # the running file handler).
        export_btn = ctk.CTkButton(
            controls,
            text="📤",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self._on_export,
        )
        export_btn.pack(side="left")

        # Log text area
        self.log_text = ctk.CTkTextbox(
            self,
            fg_color=self.colors.bg_dark,
            text_color=self.colors.text_primary,
            font=("Consolas", 11),
            corner_radius=8,
            state="disabled",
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
        """Handle log level change.

        Persists into Config so reopening the app restores the filter.
        """
        self.log_level = LogLevel[level]
        self.config.set("log_level", level)

    def _on_auto_scroll_toggle(self):
        """Handle auto-scroll toggle (session-local, not persisted)."""
        self.auto_scroll = self.auto_scroll_switch.get()

    def _on_save_logs_toggle(self) -> None:
        """Wire / un-wire the file handler on the global logger.

        The behaviour mirrors what main.py does on startup, so a
        toggle off-then-on at runtime cleanly re-attaches the file.
        """
        save = self.save_logs_var.get()
        self.config.set("save_logs", save)
        log_dir = self.config.get("log_dir") or ""
        logger = get_logger()
        if save and log_dir:
            try:
                logger.set_log_file(os.path.join(log_dir, "pdftoolspro.log"))
            except Exception as exc:
                logger.error(f"Impossible d'activer le fichier de logs : {exc}", "Logs")

    def _on_pick_log_dir(self) -> None:
        """Let the user choose the directory where logs are saved."""
        initial = self.config.get("log_dir") or os.path.expanduser("~")
        path = filedialog.askdirectory(title="Dossier des logs", initialdir=initial)
        if not path:
            return
        self.config.set("log_dir", path)
        # If save-logs is currently ON, rotate to the new file location.
        if self.save_logs_var.get():
            try:
                get_logger().set_log_file(os.path.join(path, "pdftoolspro.log"))
            except Exception:
                pass

    def _on_export(self):
        """Handle export button click (one-shot text dump)."""
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Exporter les logs",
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
        entry = LogEntry(timestamp=datetime.now(), level=level, message=message, module=module)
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
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def set_log_level(self, level: LogLevel):
        """Set minimum log level."""
        self.log_level = level
        self.level_menu.set(level.name)
