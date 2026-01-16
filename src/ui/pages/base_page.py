"""
Base page class for PDF Tools Pro.
All module pages inherit from this.
"""

import customtkinter as ctk
from typing import Optional, Callable, List, Dict, Any
from abc import ABC, abstractmethod

from ..theme import Theme
from ..components.file_list import FileListPanel
from ..components.workflow import WorkflowPanel, WorkflowStep, StepStatus
from ..components.options_panel import OptionsPanel, OptionDefinition
from ..components.log_panel import LogPanel
from ...core.logger import LogLevel
from ...core.config import Config
from ...utils.threading_utils import WorkerThread, TaskResult


class BasePage(ctk.CTkFrame, ABC):
    """Base class for all module pages."""

    def __init__(self, master,
                 log_callback: Optional[Callable[[LogLevel, str, str], None]] = None,
                 **kwargs):
        """Initialize base page."""
        self.theme = Theme()
        self.colors = self.theme.colors
        self.config = Config()

        super().__init__(
            master,
            fg_color="transparent",
            **kwargs
        )

        self.log_callback = log_callback
        self.title = ""
        self.description = ""
        self.module_name = "Base"

        self._worker: Optional[WorkerThread] = None
        self._is_processing = False

        self._create_layout()
        self._create_widgets()
        self._load_settings()

    def _create_layout(self):
        """Create page layout structure."""
        # Main horizontal split: left (files + options), right (workflow + actions)
        self.left_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.left_panel.pack(side="left", fill="both", expand=True)

        self.right_panel = ctk.CTkFrame(self, fg_color="transparent", width=400)
        self.right_panel.pack(side="right", fill="y", padx=(15, 0))
        self.right_panel.pack_propagate(False)

    @abstractmethod
    def _create_widgets(self):
        """Create page-specific widgets. Override in subclass."""
        pass

    @abstractmethod
    def _get_workflow_steps(self) -> List[WorkflowStep]:
        """Get workflow steps for this page. Override in subclass."""
        return []

    @abstractmethod
    def _get_options(self) -> List[OptionDefinition]:
        """Get options for this page. Override in subclass."""
        return []

    def _load_settings(self):
        """Load settings from config."""
        pass

    def _save_settings(self):
        """Save settings to config."""
        pass

    def on_show(self):
        """Called when page is shown."""
        pass

    def on_hide(self):
        """Called when page is hidden."""
        pass

    def log(self, level: LogLevel, message: str):
        """Log a message."""
        if self.log_callback:
            self.log_callback(level, message, self.module_name)

    def log_info(self, message: str):
        """Log info message."""
        self.log(LogLevel.INFO, message)

    def log_success(self, message: str):
        """Log success message."""
        self.log(LogLevel.SUCCESS, message)

    def log_warning(self, message: str):
        """Log warning message."""
        self.log(LogLevel.WARNING, message)

    def log_error(self, message: str):
        """Log error message."""
        self.log(LogLevel.ERROR, message)

    def log_debug(self, message: str):
        """Log debug message."""
        self.log(LogLevel.DEBUG, message)

    def start_processing(self, target: Callable, *args, **kwargs):
        """Start background processing."""
        if self._is_processing:
            self.log_warning("Traitement déjà en cours")
            return

        self._is_processing = True

        self._worker = WorkerThread(
            target=target,
            args=args,
            kwargs=kwargs,
            on_progress=self._on_progress,
            on_complete=self._on_complete,
            on_error=self._on_error
        )
        self._worker.start()

    def cancel_processing(self):
        """Cancel current processing."""
        if self._worker and self._is_processing:
            self._worker.cancel()
            self.log_warning("Traitement annulé")

    def _on_progress(self, progress: float, message: str):
        """Handle progress update."""
        self.after(0, lambda: self._update_progress(progress, message))

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI thread."""
        # Override in subclass to update specific UI elements
        pass

    def _on_complete(self, result: TaskResult):
        """Handle processing complete."""
        self._is_processing = False
        self.after(0, lambda: self._handle_complete(result))

    def _handle_complete(self, result: TaskResult):
        """Handle complete in UI thread."""
        # Override in subclass
        pass

    def _on_error(self, error: str):
        """Handle processing error."""
        self._is_processing = False
        self.after(0, lambda: self.log_error(f"Erreur: {error}"))

    @property
    def is_processing(self) -> bool:
        """Check if currently processing."""
        return self._is_processing

    def create_file_list_panel(self, parent) -> FileListPanel:
        """Create a file list panel."""
        return FileListPanel(
            parent,
            on_files_changed=self._on_files_changed
        )

    def _on_files_changed(self, files: List[str]):
        """Handle files changed."""
        # Override in subclass
        pass

    def create_workflow_panel(self, parent, steps: List[WorkflowStep]) -> WorkflowPanel:
        """Create a workflow panel."""
        return WorkflowPanel(
            parent,
            steps=steps,
            on_step_toggle=self._on_step_toggle
        )

    def _on_step_toggle(self, step_id: str, enabled: bool):
        """Handle step toggle."""
        # Override in subclass
        pass

    def create_options_panel(self, parent, options: List[OptionDefinition]) -> OptionsPanel:
        """Create an options panel."""
        return OptionsPanel(
            parent,
            options=options,
            on_change=self._on_option_change
        )

    def _on_option_change(self, option_id: str, value: Any):
        """Handle option change."""
        # Override in subclass
        pass

    def create_action_button(self, parent, text: str, command: Callable,
                              style: str = "primary", **kwargs) -> ctk.CTkButton:
        """Create a styled action button."""
        btn_styles = self.theme.get_widget_styles()
        style_config = btn_styles.get(f"button_{style}", btn_styles["button_primary"])

        btn = ctk.CTkButton(
            parent,
            text=text,
            command=command,
            height=44,
            corner_radius=8,
            font=("Segoe UI", 13, "bold"),
            **style_config,
            **kwargs
        )
        return btn
