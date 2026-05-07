"""
Base page class for PDF Tools Pro.
All module pages inherit from this.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import customtkinter as ctk

from ...core.config import Config
from ...core.logger import LogLevel
from ...utils.threading_utils import TaskResult, WorkerThread
from ..components.file_list import FileListPanel
from ..components.options_panel import OptionDefinition, OptionsPanel
from ..components.workflow import WorkflowPanel, WorkflowStep
from ..theme import Theme, Themeable, _walk_and_recolor

if TYPE_CHECKING:
    from ..components.destination_panel import DestinationPanel


class BasePage(Themeable, ctk.CTkFrame, ABC):
    """Base class for all module pages.

    Themeable: every concrete page benefits from live re-coloring on
    theme switch via :meth:`apply_theme`, which delegates to the
    recursive walker :func:`_walk_and_recolor`. Pages that need finer
    control may override ``apply_theme`` and either call ``super()``
    or do the walk themselves.
    """

    def __init__(self, master, log_callback: Callable[[LogLevel, str, str], None] | None = None, **kwargs):
        """Initialize base page."""
        self.theme = Theme()
        self.colors = self.theme.colors
        self.config = Config()

        super().__init__(master, fg_color="transparent", **kwargs)

        self.log_callback = log_callback
        self.title = ""
        self.description = ""
        self.module_name = "Base"

        self._worker: WorkerThread | None = None
        self._is_processing = False

        # Shared destination + actions panel, owned by MainWindow and
        # injected via :meth:`set_destination_panel` after construction.
        # Pages call ``self.destination_panel`` to drive run/cancel/
        # progress; the panel survives page switches.
        self.destination_panel: DestinationPanel | None = None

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
    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps for this page. Override in subclass."""
        return []

    @abstractmethod
    def _get_options(self) -> list[OptionDefinition]:
        """Get options for this page. Override in subclass."""
        return []

    def _load_settings(self):
        """Load settings from config."""
        pass

    def _save_settings(self):
        """Save settings to config."""
        pass

    def apply_theme(self) -> None:
        """Re-color every captured palette color on a theme switch.

        Default implementation walks the page subtree and remaps any
        widget whose ``_fg_color`` / ``_text_color`` / etc. matches a
        value from the off-mode palette to the equivalent value in the
        active palette. This catches every widget built via
        ``self.colors.X`` (the legacy bridge) so a page-level migration
        no longer needs a per-widget rewrite.

        Subclasses may override for finer control but should call
        ``super().apply_theme()`` to keep the walker firing on
        descendants.
        """
        # Sync the legacy bridge so any later self.colors access reads
        # the active palette.
        self.colors = self.theme.colors
        try:
            _walk_and_recolor(self)
        except Exception:
            # The walker should never crash the UI; on rare CTk version
            # mismatches we silently skip so the rest of the app keeps
            # working.
            pass

    def on_show(self):
        """Called when page is shown.

        Subclasses that use the shared destination panel should
        override and re-bind their action handlers via
        ``self.destination_panel.bind_actions(self._run_xxx,
        self.cancel_processing)`` so the panel always points at the
        currently visible page.
        """
        pass

    def on_hide(self):
        """Called when page is hidden.

        Default implementation clears the destination panel's bindings
        so a stale page doesn't accidentally receive run/cancel events.
        """
        if self.destination_panel is not None:
            self.destination_panel.bind_actions(None, None)

    def set_destination_panel(self, panel: "DestinationPanel") -> None:
        """Inject the shared destination panel.

        Called once by MainWindow after the page is constructed so the
        page can drive run / cancel / progress widgets that live
        outside its own subtree.
        """
        self.destination_panel = panel

    def publish_actions(
        self,
        run_label: str,
        on_run: Callable[[], None],
        run_enabled: bool = False,
    ) -> None:
        """Wire the destination panel to this page's actions.

        Convenience helper that the page's :meth:`on_show` typically
        calls so the shared bottom panel reflects the right run-button
        label, the right run handler, and binds Cancel back to
        :meth:`cancel_processing`.

        Args:
            run_label: caption for the Run button (e.g. "Surligner").
            on_run: callable invoked when the user clicks Run.
            run_enabled: whether to enable the button immediately
                (typically False until at least one input file is
                selected; the page toggles via
                ``self.destination_panel.set_run_enabled(...)`` later).
        """
        if self.destination_panel is None:
            return
        self.destination_panel.set_run_label(run_label)
        self.destination_panel.bind_actions(on_run, self.cancel_processing)
        self.destination_panel.set_run_enabled(run_enabled)
        self.destination_panel.set_cancel_enabled(False)
        self.destination_panel.reset_progress("Prêt")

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
        # Mirror the run/cancel state on the shared destination panel.
        if self.destination_panel is not None:
            self.destination_panel.set_run_enabled(False)
            self.destination_panel.set_cancel_enabled(True)
            self.destination_panel.reset_progress("Démarrage...")

        self._worker = WorkerThread(
            target=target,
            args=args,
            kwargs=kwargs,
            on_progress=self._on_progress,
            on_complete=self._on_complete,
            on_error=self._on_error,
        )
        self._worker.start()

    def cancel_processing(self):
        """Cancel current processing."""
        if self._worker and self._is_processing:
            self._worker.cancel()
            self.log_warning("Traitement annulé")
            if self.destination_panel is not None:
                self.destination_panel.set_cancel_enabled(False)

    def _on_progress(self, progress: float, message: str):
        """Handle progress update."""
        self.after(0, lambda: self._update_progress(progress, message))

    def _update_progress(self, progress: float, message: str):
        """Update progress in UI thread.

        Default implementation forwards to the shared destination
        panel so individual pages no longer need to own a progress
        bar. Subclasses MAY still override for extra side-effects
        but should call ``super()._update_progress(...)`` to keep
        the panel in sync.
        """
        if self.destination_panel is not None:
            self.destination_panel.set_progress(progress, message)

    def _on_complete(self, result: TaskResult):
        """Handle processing complete."""
        self._is_processing = False
        if self.destination_panel is not None:
            # Re-enable the run button and freeze the cancel button.
            # ``after(0, ...)`` so the state change happens on the UI
            # thread (the WorkerThread callback runs off-thread).
            def _reset_panel() -> None:
                if self.destination_panel is not None:
                    self.destination_panel.set_run_enabled(True)
                    self.destination_panel.set_cancel_enabled(False)
                    self.destination_panel.set_progress(100, "Terminé")

            self.after(0, _reset_panel)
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
        return FileListPanel(parent, on_files_changed=self._on_files_changed)

    def _on_files_changed(self, files: list[str]):
        """Handle files changed."""
        # Override in subclass
        pass

    def create_workflow_panel(self, parent, steps: list[WorkflowStep]) -> WorkflowPanel:
        """Create a workflow panel."""
        return WorkflowPanel(parent, steps=steps, on_step_toggle=self._on_step_toggle)

    def _on_step_toggle(self, step_id: str, enabled: bool):
        """Handle step toggle."""
        # Override in subclass
        pass

    def create_options_panel(self, parent, options: list[OptionDefinition]) -> OptionsPanel:
        """Create an options panel."""
        return OptionsPanel(parent, options=options, on_change=self._on_option_change)

    def _on_option_change(self, option_id: str, value: Any):
        """Handle option change."""
        # Override in subclass
        pass

    def create_action_button(
        self, parent, text: str, command: Callable, style: str = "primary", **kwargs
    ) -> ctk.CTkButton:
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
            **kwargs,
        )
        return btn
