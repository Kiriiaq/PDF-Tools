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
from ..theme import Theme, Themeable, ThemeManager


class LogPanel(Themeable, ctk.CTkFrame):
    """Panel for displaying real-time logs.

    Themeable: re-applies bg + per-level tag colors when the theme
    flips so the log surface and its level-color scheme follow the
    active palette without a restart.
    """

    def __init__(self, master, **kwargs) -> None:
        """Initialize log panel."""
        self.theme = Theme()
        self.colors = self.theme.colors  # legacy bridge -- still used inside _create_widgets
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

    def _create_widgets(self) -> None:
        """Create log panel widgets."""
        # Header
        self._header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._header_frame.pack(fill="x", padx=12, pady=8)

        # Title
        self._title_label = ctk.CTkLabel(
            self._header_frame,
            text="📋 Logs",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary,
        )
        self._title_label.pack(side="left")

        # Controls
        controls = ctk.CTkFrame(self._header_frame, fg_color="transparent")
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
        self._save_switch = ctk.CTkSwitch(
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
        self._save_switch.pack(side="left", padx=4)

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
        self._log_dir_btn = ctk.CTkButton(
            controls,
            text="📁",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self._on_pick_log_dir,
        )
        self._log_dir_btn.pack(side="left", padx=2)

        # Clear button
        self._clear_btn = ctk.CTkButton(
            controls,
            text="🗑️",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self.clear,
        )
        self._clear_btn.pack(side="left", padx=2)

        # Export button (text dump, distinct from save_logs which is
        # the running file handler).
        self._export_btn = ctk.CTkButton(
            controls,
            text="📤",
            width=32,
            height=28,
            fg_color=self.colors.bg_light,
            hover_color=self.colors.bg_hover,
            command=self._on_export,
        )
        self._export_btn.pack(side="left")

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

        # Configure tags for different log levels.
        # These deliberately use the slightly brighter "status" tones
        # rather than the user-spec accents/success/error/warning so
        # the log text is readable on dark mode (where status colors
        # are tuned for white-text-on-bg, not text-on-dark-bg).
        self._apply_log_tags()

    def _apply_log_tags(self) -> None:
        """Re-apply per-level tag colors based on the active palette."""
        tm = ThemeManager()
        # In dark mode use the bright status family so text is readable
        # on the dark log surface. In light mode the AA-strict darker
        # status colors are used directly (they read on white).
        if tm.mode == "dark":
            level_colors = {
                "DEBUG": tm.get("text_secondary"),
                "INFO": tm.get("text_primary"),
                "SUCCESS": "#4FA980",  # bright green for dark surface
                "WARNING": "#D9A856",  # bright amber
                "ERROR": "#D9655F",  # bright red
            }
        else:
            level_colors = {
                "DEBUG": tm.get("text_secondary"),
                "INFO": tm.get("text_primary"),
                "SUCCESS": tm.get("success"),
                "WARNING": tm.get("warning"),
                "ERROR": tm.get("error"),
            }
        tb = self.log_text._textbox
        for level, color in level_colors.items():
            tb.tag_configure(level, foreground=color)
        tb.tag_configure("timestamp", foreground=tm.get("text_secondary"))
        tb.tag_configure("module", foreground=tm.get("accent"))

    # ------------------------------------------------------------------
    # Themeable contract
    # ------------------------------------------------------------------
    def apply_theme(self) -> None:
        """Re-read every color from :class:`ThemeManager` and re-apply.

        Called by the manager on every theme switch so the log panel
        live-updates without a restart.
        """
        tm = ThemeManager()
        # Sync the legacy bridge so any later read of self.colors gets
        # the freshly-computed palette.
        self.colors = self.theme.colors

        # Outer surface
        try:
            self.configure(fg_color=tm.get("bg_secondary"))
        except Exception:
            return  # widgets not yet built (called during super().__init__)

        # Header title
        if hasattr(self, "_title_label"):
            self._title_label.configure(text_color=tm.get("text_primary"))

        # Toolbar widgets
        if hasattr(self, "level_menu"):
            self.level_menu.configure(
                fg_color=tm.get("bg_elevated"),
                button_color=tm.get("accent"),
                dropdown_fg_color=tm.get("bg_secondary"),
            )
        for attr in ("_save_switch", "auto_scroll_switch"):
            w = getattr(self, attr, None)
            if w is not None:
                w.configure(
                    text_color=tm.get("text_secondary"),
                    fg_color=tm.get("bg_elevated"),
                    progress_color=tm.get("accent"),
                )
        for attr in ("_log_dir_btn", "_clear_btn", "_export_btn"):
            w = getattr(self, attr, None)
            if w is not None:
                w.configure(
                    fg_color=tm.get("bg_elevated"),
                    hover_color=tm.get("border"),
                )

        # Log text area
        if hasattr(self, "log_text"):
            self.log_text.configure(
                fg_color=tm.get("bg_primary"),
                text_color=tm.get("text_primary"),
            )
            # Re-apply per-level tag colors (ours are runtime tk Text
            # tags that ctk's appearance_mode doesn't repaint).
            self._apply_log_tags()

    def _on_level_change(self, level: str) -> None:
        """Handle log level change.

        Persists into Config so reopening the app restores the filter.
        """
        self.log_level = LogLevel[level]
        self.config.set("log_level", level)

    def _on_auto_scroll_toggle(self) -> None:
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

    def _on_export(self) -> None:
        """Handle export button click (one-shot text dump)."""
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Exporter les logs",
        )

        if path:
            self.export_to_file(path)

    def add_log(self, entry: LogEntry) -> None:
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

    def log(self, level: LogLevel, message: str, module: str = "") -> None:
        """Log a message."""
        entry = LogEntry(timestamp=datetime.now(), level=level, message=message, module=module)
        self.add_log(entry)

    def info(self, message: str, module: str = "") -> None:
        """Log info message."""
        self.log(LogLevel.INFO, message, module)

    def success(self, message: str, module: str = "") -> None:
        """Log success message."""
        self.log(LogLevel.SUCCESS, message, module)

    def warning(self, message: str, module: str = "") -> None:
        """Log warning message."""
        self.log(LogLevel.WARNING, message, module)

    def error(self, message: str, module: str = "") -> None:
        """Log error message."""
        self.log(LogLevel.ERROR, message, module)

    def debug(self, message: str, module: str = "") -> None:
        """Log debug message."""
        self.log(LogLevel.DEBUG, message, module)

    def clear(self) -> None:
        """Clear all logs."""
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def export_to_file(self, path: str) -> None:
        """Export logs to file."""
        content = self.log_text.get("1.0", "end")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def set_log_level(self, level: LogLevel) -> None:
        """Set minimum log level."""
        self.log_level = level
        self.level_menu.set(level.name)
