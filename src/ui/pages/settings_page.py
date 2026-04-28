"""
Settings page for PDF Tools Pro.
Application configuration interface.
"""

import os

import customtkinter as ctk

from ..components.options_panel import OptionDefinition
from ..components.workflow import WorkflowStep
from .base_page import BasePage


class SettingsPage(BasePage):
    """Page for application settings."""

    def __init__(self, master, **kwargs):
        """Initialize settings page."""
        super().__init__(master, **kwargs)
        self.module_name = "Settings"
        self.title = "Paramètres"
        self.description = "Configuration de l'application"
        # Captured on _setup_auto_save so we know whether the user
        # actually changed the theme during this session and therefore
        # whether the restart banner should be shown.
        self._initial_theme: str = ""

    def _create_widgets(self):
        """Create settings page widgets."""
        # Main scrollable container
        main_scroll = ctk.CTkScrollableFrame(self.left_panel, fg_color="transparent")
        main_scroll.pack(fill="both", expand=True)

        # General settings
        self._create_general_settings(main_scroll)

        # Processing settings
        self._create_processing_settings(main_scroll)

        # Logging settings
        self._create_logging_settings(main_scroll)

        # Module settings
        self._create_module_settings(main_scroll)

        # Actions in right panel
        self._create_actions()

        # Auto-save on any setting change
        self._setup_auto_save()

    def _create_section(self, parent, title: str, icon: str = "") -> ctk.CTkFrame:
        """Create a settings section."""
        frame = ctk.CTkFrame(parent, fg_color=self.colors.bg_medium, corner_radius=12)
        frame.pack(fill="x", pady=(0, 15))

        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(
            header,
            text=f"{icon} {title}" if icon else title,
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors.text_primary,
        ).pack(side="left")

        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="x", padx=16, pady=(0, 16))

        return content

    def _create_general_settings(self, parent):
        """Create general settings section."""
        content = self._create_section(parent, "Général", "")

        # Theme
        ctk.CTkLabel(content, text="Thème", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        # Map internal config value ("dark") -> display value ("Sombre")
        theme_display_map = {"dark": "Sombre", "light": "Clair", "system": "Système"}
        self.theme_var = ctk.StringVar(value=theme_display_map.get(self.config.get("theme", "dark"), "Sombre"))
        theme_menu = ctk.CTkSegmentedButton(
            content,
            values=["Sombre", "Clair", "Système"],
            variable=self.theme_var,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
            selected_hover_color=self.colors.primary_hover,
        )
        theme_menu.pack(fill="x", pady=(0, 6))

        # Inline notice that surfaces only after the user actually
        # changes the theme (kept hidden initially).
        self.theme_restart_banner = ctk.CTkLabel(
            content,
            text="ⓘ Redémarre l'application pour appliquer entièrement le nouveau thème.",
            font=("Segoe UI", 10),
            text_color=self.colors.warning,
            anchor="w",
            wraplength=420,
            justify="left",
        )
        self.theme_restart_banner.pack(anchor="w", pady=(0, 12))
        self.theme_restart_banner.pack_forget()  # hidden until needed

        # Language: French only -- EN was unimplemented (no i18n
        # back-end) and removed in v1.0.x. Display is read-only for
        # transparency. The config field stays "fr" and isn't writable
        # from the UI anymore.
        ctk.CTkLabel(content, text="Langue", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )
        ctk.CTkLabel(
            content,
            text="Français (seule langue prise en charge)",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
            anchor="w",
        ).pack(anchor="w")

    def _create_processing_settings(self, parent):
        """Create processing settings section."""
        content = self._create_section(parent, "Traitement", "")

        # Continue on error
        self.continue_on_error = ctk.BooleanVar(value=self.config.get("continue_on_error", True))
        ctk.CTkCheckBox(
            content,
            text="Continuer en cas d'erreur",
            variable=self.continue_on_error,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Max workers
        ctk.CTkLabel(
            content, text="Nombre de threads de traitement", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        workers_frame = ctk.CTkFrame(content, fg_color="transparent")
        workers_frame.pack(fill="x")

        self.max_workers = ctk.IntVar(value=self.config.get("max_workers", 4))
        workers_slider = ctk.CTkSlider(
            workers_frame,
            from_=1,
            to=8,
            variable=self.max_workers,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        )
        workers_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.workers_label = ctk.CTkLabel(
            workers_frame,
            text=str(self.max_workers.get()),
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=30,
        )
        self.workers_label.pack(side="right")

        self.max_workers.trace_add(
            "write", lambda *_: self.workers_label.configure(text=str(int(self.max_workers.get())))
        )

    def _create_logging_settings(self, parent):
        """Create logging settings section."""
        content = self._create_section(parent, "Journalisation", "")

        # Log level
        ctk.CTkLabel(content, text="Niveau de log", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        self.log_level = ctk.StringVar(value=self.config.get("log_level", "INFO"))
        level_menu = ctk.CTkOptionMenu(
            content,
            values=["DEBUG", "INFO", "WARNING", "ERROR"],
            variable=self.log_level,
            fg_color=self.colors.bg_light,
            button_color=self.colors.primary,
            dropdown_fg_color=self.colors.surface,
        )
        level_menu.pack(anchor="w", pady=(0, 12))

        # Save logs
        self.save_logs = ctk.BooleanVar(value=self.config.get("save_logs", True))
        ctk.CTkCheckBox(
            content,
            text="Sauvegarder les logs dans un fichier",
            variable=self.save_logs,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Log directory
        ctk.CTkLabel(content, text="Dossier des logs", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        log_frame = ctk.CTkFrame(content, fg_color="transparent")
        log_frame.pack(fill="x")

        self.log_dir = ctk.StringVar(value=self.config.get("log_dir", ""))
        log_entry = ctk.CTkEntry(
            log_frame,
            textvariable=self.log_dir,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Segoe UI", 11),
            placeholder_text="ex: C:\\Users\\...\\logs",
        )
        log_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        browse_btn = ctk.CTkButton(
            log_frame,
            text="...",
            width=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            command=self._browse_log_dir,
        )
        browse_btn.pack(side="right")

    def _create_module_settings(self, parent):
        """Create module-specific settings."""
        # Toolkit settings
        content = self._create_section(parent, "Boite a outils", "")

        ctk.CTkLabel(
            content, text="Niveau de compression par defaut", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        toolkit_settings = self.config.get_module_settings("toolkit")

        # Map internal ("medium") -> display ("Moyen")
        level_display_map = {"low": "Faible", "medium": "Moyen", "high": "Fort"}
        self.compression_level = ctk.StringVar(
            value=level_display_map.get(toolkit_settings.get("compression_level", "medium"), "Moyen")
        )
        ctk.CTkSegmentedButton(
            content,
            values=["Faible", "Moyen", "Fort"],
            variable=self.compression_level,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
            selected_hover_color=self.colors.primary_hover,
        ).pack(fill="x", pady=(0, 12))

        # Image quality
        ctk.CTkLabel(
            content, text="Qualite d'image par defaut", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        quality_frame = ctk.CTkFrame(content, fg_color="transparent")
        quality_frame.pack(fill="x")

        self.image_quality = ctk.IntVar(value=toolkit_settings.get("image_quality", 85))
        quality_slider = ctk.CTkSlider(
            quality_frame,
            from_=30,
            to=100,
            variable=self.image_quality,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        )
        quality_slider.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.quality_label = ctk.CTkLabel(
            quality_frame,
            text=f"{self.image_quality.get()}%",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            width=40,
        )
        self.quality_label.pack(side="right")

        self.image_quality.trace_add(
            "write", lambda *_: self.quality_label.configure(text=f"{self.image_quality.get()}%")
        )

    def _create_actions(self):
        """Create action buttons in right panel."""
        # Info card
        info_frame = ctk.CTkFrame(self.right_panel, fg_color=self.colors.surface, corner_radius=12)
        info_frame.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            info_frame, text="PDF Tools Pro", font=("Segoe UI", 18, "bold"), text_color=self.colors.text_primary
        ).pack(padx=16, pady=(16, 4))

        ctk.CTkLabel(info_frame, text="Version 1.0.0", font=("Segoe UI", 12), text_color=self.colors.text_muted).pack(
            padx=16
        )

        ctk.CTkLabel(
            info_frame,
            text="Application unifiee de manipulation PDF",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            wraplength=350,
        ).pack(padx=16, pady=(8, 16))

        # Action buttons
        action_frame = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        action_frame.pack(fill="x")

        # Save button
        save_btn = ctk.CTkButton(
            action_frame,
            text="Sauvegarder les paramètres",
            height=48,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 14, "bold"),
            command=self._save_settings,
        )
        save_btn.pack(fill="x", pady=(0, 8))

        # Reset button
        reset_btn = ctk.CTkButton(
            action_frame,
            text="Reinitialiser par defaut",
            height=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.error,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            command=self._reset_settings,
        )
        reset_btn.pack(fill="x", pady=(0, 8))

        # Open config folder
        open_folder_btn = ctk.CTkButton(
            action_frame,
            text="Ouvrir le dossier de configuration",
            height=40,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            command=self._open_config_folder,
        )
        open_folder_btn.pack(fill="x")

    # Display label -> stored key (kept here so _on_setting_changed and
    # _do_save share the exact same source of truth).
    _THEME_DISPLAY_TO_KEY = {"Sombre": "dark", "Clair": "light", "Système": "system"}

    def _setup_auto_save(self):
        """Setup auto-save traces on all settings variables."""
        self._save_job = None
        # Snapshot the theme as displayed in the UI to detect a real
        # change vs a cosmetic write. Used by the restart banner.
        self._initial_theme = self.theme_var.get()
        for var in (
            self.theme_var,
            self.continue_on_error,
            self.max_workers,
            self.log_level,
            self.save_logs,
            self.log_dir,
            self.compression_level,
            self.image_quality,
        ):
            var.trace_add("write", self._on_setting_changed)

    def _on_setting_changed(self, *_args):
        """Apply theme live and debounce config save."""
        # Theme: the singleton owns both the palette swap AND the call
        # to ctk.set_appearance_mode. Custom colors captured at
        # construction won't refresh until restart -> show a banner
        # but only after a real change vs the initial value.
        theme_key = self._THEME_DISPLAY_TO_KEY.get(self.theme_var.get(), "dark")
        from ..theme import Theme

        Theme.set_mode(theme_key)

        if self._initial_theme and self.theme_var.get() != self._initial_theme:
            self.theme_restart_banner.pack(anchor="w", pady=(0, 12))
        else:
            self.theme_restart_banner.pack_forget()

        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(300, self._do_save)

    def _do_save(self):
        """Persist all settings to config file."""
        self.config.set("theme", self._THEME_DISPLAY_TO_KEY.get(self.theme_var.get(), "dark"))
        # Language is fixed to French in v1.0.x (see _create_general_settings).
        self.config.set("language", "fr")

        self.config.set("continue_on_error", self.continue_on_error.get())
        self.config.set("max_workers", int(self.max_workers.get()))

        self.config.set("log_level", self.log_level.get())
        self.config.set("save_logs", self.save_logs.get())
        self.config.set("log_dir", self.log_dir.get())

        level_map = {"Faible": "low", "Moyen": "medium", "Fort": "high"}
        self.config.update_module_settings(
            "toolkit",
            {
                "compression_level": level_map.get(self.compression_level.get(), "medium"),
                "image_quality": self.image_quality.get(),
            },
        )

        self.config.save()
        self._save_job = None

    def _browse_log_dir(self):
        """Browse for log directory."""
        from tkinter import filedialog

        path = filedialog.askdirectory(title="Dossier des logs")
        if path:
            self.log_dir.set(path)

    def _save_settings(self):
        """Save all settings (manual button)."""
        self._do_save()
        self.log_success("Paramètres sauvegardés")

    def _reset_settings(self):
        """Reset settings to defaults."""
        self.config.reset_to_defaults()
        self.log_info("Paramètres réinitialisés")

        from tkinter import messagebox

        messagebox.showinfo(
            "Paramètres réinitialisés",
            "Les paramètres ont été réinitialisés. Redémarre l'application pour appliquer les changements.",
        )

    def _open_config_folder(self):
        """Open configuration folder."""
        import subprocess
        import sys

        config_dir = str(self.config.CONFIG_DIR)

        if sys.platform == "win32":  # Windows
            os.startfile(config_dir)
        elif sys.platform == "darwin":  # macOS
            subprocess.run(["open", config_dir])
        else:  # Linux and other POSIX
            subprocess.run(["xdg-open", config_dir])

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []
