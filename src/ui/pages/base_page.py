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
from ...utils.threading_utils import TaskResult, TaskStatus, WorkerThread
from ..components.file_list import FileListPanel
from ..components.options_panel import OptionDefinition, OptionsPanel
from ..components.workflow import WorkflowPanel, WorkflowStep
from ..theme import Theme

if TYPE_CHECKING:
    from ..components.destination_panel import DestinationPanel


class BasePage(ctk.CTkFrame, ABC):
    """Base class for all module pages.

    Architecture (v1.0.x)
    =====================
    * Each page owns its **page-specific** options (file list, options
      panel, workflow steps).
    * The shared :class:`DestinationPanel` (owned by MainWindow) drives
      run / cancel / progress.  Pages call :meth:`publish_actions` in
      :meth:`on_show` to wire it.
    * Per-page ``run_btn`` / ``cancel_btn`` / ``progress_bar`` were
      removed in v1.0.x to avoid duplicating the shared panel.  The
      old attributes are intentionally NOT recreated -- pages that
      need to enable/disable the run button now call
      ``self.destination_panel.set_run_enabled(...)``.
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
        # Worker threads must not touch any Tk widget directly. They
        # report progress/errors via ``self.after(0, ...)``. The
        # ``_alive`` flag lets ``_on_complete`` decide whether the page
        # widget is still mapped (the user may have closed the window
        # mid-run, in which case any after() call would crash).
        self._alive = True

        # Shared destination + actions panel, owned by MainWindow and
        # injected via :meth:`set_destination_panel` after construction.
        # Pages call ``self.destination_panel`` to drive run/cancel/
        # progress; the panel survives page switches.
        self.destination_panel: DestinationPanel | None = None

        # Track destruction so worker-thread callbacks know whether
        # they can still schedule UI work.
        self.bind("<Destroy>", self._on_destroy, add="+")

        self._create_layout()
        self._create_widgets()
        self._load_settings()

    def _on_destroy(self, _event) -> None:
        """Mark the page as unmappable so background callbacks bail out."""
        self._alive = False

    def _create_layout(self) -> None:
        """Create page layout structure."""
        # Main horizontal split: left (files + options), right (workflow + actions)
        self.left_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.left_panel.pack(side="left", fill="both", expand=True)

        self.right_panel = ctk.CTkFrame(self, fg_color="transparent", width=400)
        self.right_panel.pack(side="right", fill="y", padx=(15, 0))
        self.right_panel.pack_propagate(False)

    @abstractmethod
    def _create_widgets(self) -> None:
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

    def _load_settings(self) -> None:
        """Load settings from config."""
        pass

    def _save_settings(self) -> None:
        """Save settings to config."""
        pass

    def apply_theme(self) -> None:  # pragma: no cover -- no-op (dark only)
        """No-op since the light theme was removed in v1.0.x."""
        return None

    def on_show(self) -> None:
        """Called when page is shown.

        Subclasses that use the shared destination panel should
        override and re-bind their action handlers via
        :meth:`publish_actions` so the panel always points at the
        currently visible page.
        """
        pass

    def on_hide(self) -> None:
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

        Args:
            run_label: caption for the Run button (always "Exécuter"
                in v1.0.x for visual consistency, but kept as an arg
                so individual pages can override if needed).
            on_run: callable invoked when the user clicks Run.
            run_enabled: whether to enable the button immediately.
        """
        if self.destination_panel is None:
            return
        self.destination_panel.set_run_label(run_label)
        self.destination_panel.bind_actions(on_run, self.cancel_processing)
        self.destination_panel.set_run_enabled(run_enabled)
        self.destination_panel.set_cancel_enabled(False)
        self.destination_panel.reset_progress("Prêt")
        # Lot B : reset du hint pour ne pas conserver le message
        # d'une page precedente (ex. "Saisissez un mot..." du Surlignage
        # apparaissant sur Toolkit apres switch).
        self.destination_panel.set_hint("")

    def set_run_enabled(self, enabled: bool) -> None:
        """Convenience: update the shared run button only if the
        destination panel was injected.

        Pages call this from their ``_on_files_changed`` instead of
        configuring a local ``self.run_btn`` (which no longer exists).
        """
        if self.destination_panel is not None:
            self.destination_panel.set_run_enabled(enabled)

    def log(self, level: LogLevel, message: str) -> None:
        """Log a message."""
        if self.log_callback:
            self.log_callback(level, message, self.module_name)

    def log_info(self, message: str) -> None:
        """Log info message."""
        self.log(LogLevel.INFO, message)

    def log_success(self, message: str) -> None:
        """Log success message."""
        self.log(LogLevel.SUCCESS, message)

    def log_warning(self, message: str) -> None:
        """Log warning message."""
        self.log(LogLevel.WARNING, message)

    def log_error(self, message: str) -> None:
        """Log error message."""
        self.log(LogLevel.ERROR, message)

    def log_debug(self, message: str) -> None:
        """Log debug message."""
        self.log(LogLevel.DEBUG, message)

    def start_processing(self, target: Callable, *args, **kwargs) -> None:
        """Start background processing.

        IMPORTANT: callers must snapshot any Tk variable values they
        need on the **UI thread** before invoking this method, and
        pass them as ``args``/``kwargs``.  The worker runs in a
        background thread; accessing a Tk var from there raises
        "main thread is not in main loop" on certain Tk builds.

        Audit D-3 : garde anti-double-clic renforcee. Le flag
        ``_is_processing`` est positionne en PREMIERE ligne avant tout
        appel UI / creation de worker, ce qui ferme la fenetre de
        race condition (clic + clic en moins de 50 ms).
        """
        # Audit D-3 : garde atomique en tete -- un second clic durant
        # la latence "self.run_btn.configure(state=disabled)" est neutralise
        # immediatement par cette verif.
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

    def cancel_processing(self) -> None:
        """Cancel current processing.

        Audit T-023 : signal visuel renforce (log warning + libelle
        explicite de la barre de progression) en plus de l'envoi du
        flag ``is_cancelled`` au worker. Le bouton Annuler est
        immediatement desactive pour eviter le double-cancel
        (correspond au comportement attendu de T-220).
        """
        if self._worker and self._is_processing:
            self._worker.cancel()
            self.log_warning("Annulation demandée — arrêt en cours...")
            if self.destination_panel is not None:
                self.destination_panel.set_cancel_enabled(False)
                # Signal visuel immediat : libelle "Annulation..." dans le
                # progress label, sans toucher au pourcentage en cours.
                try:
                    current_pct = float(self.destination_panel.progress_bar.get()) * 100.0
                except Exception:
                    current_pct = 0.0
                try:
                    self.destination_panel.set_progress(current_pct, "Annulation en cours")
                except Exception:
                    pass

    def _safe_after(self, callback: Callable[[], None]) -> None:
        """Schedule ``callback`` on the UI thread, gracefully no-op if
        the page widget was destroyed in the meantime."""
        if not self._alive:
            return
        try:
            self.after(0, callback)
        except Exception:
            # Widget gone between the check and the after() call.
            pass

    def _on_progress(self, progress: float, message: str) -> None:
        """Handle progress update (worker thread -> UI thread)."""
        self._safe_after(lambda: self._update_progress(progress, message))

    def _update_progress(self, progress: float, message: str) -> None:
        """Update progress in UI thread.

        Default implementation forwards to the shared destination
        panel so individual pages no longer need to own a progress
        bar. Subclasses MAY still override for extra side-effects
        but should call ``super()._update_progress(...)`` to keep
        the panel in sync.
        """
        if self.destination_panel is not None:
            self.destination_panel.set_progress(progress, message)

    def _on_complete(self, result: TaskResult) -> None:
        """Handle processing complete (worker thread -> UI thread)."""
        self._is_processing = False

        def _ui_complete() -> None:
            # Re-enable the run button and freeze the cancel button.
            if self.destination_panel is not None:
                self.destination_panel.set_run_enabled(True)
                self.destination_panel.set_cancel_enabled(False)
                # Don't claim 100% / "Terminé" on a failed task -- the
                # per-page _handle_complete will override the label
                # based on actual success/failure counts.
                if result.status == TaskStatus.COMPLETED:
                    self.destination_panel.set_progress(100, "Terminé")
                elif result.status == TaskStatus.FAILED:
                    self.destination_panel.set_progress(0, "Échec")
                elif result.status == TaskStatus.CANCELLED:
                    self.destination_panel.set_progress(0, "Annulé")

            # Per-page hook for richer success/failure handling.
            try:
                self._handle_complete(result)
            except Exception as exc:  # pragma: no cover -- defensive
                self.log_error(f"Erreur post-traitement : {exc}")

        self._safe_after(_ui_complete)

    def _handle_complete(self, result: TaskResult) -> None:
        """Handle complete in UI thread."""
        # Override in subclass
        pass

    def _on_error(self, error: str) -> None:
        """Handle processing error (worker thread -> UI thread).

        Note: WorkerThread invokes BOTH ``on_error`` AND ``on_complete``
        when the target raises, so we only log here -- the panel reset
        + UI cleanup happen in ``_on_complete`` (which sees a FAILED
        status and acts accordingly).
        """
        self._is_processing = False
        self._safe_after(lambda: self.log_error(f"Erreur: {error}"))

    @property
    def is_processing(self) -> bool:
        """Check if currently processing."""
        return self._is_processing

    def create_file_list_panel(self, parent) -> FileListPanel:
        """Create a file list panel."""
        return FileListPanel(parent, on_files_changed=self._on_files_changed)

    def _on_files_changed(self, files: list[str]) -> None:
        """Handle files changed.

        Default implementation syncs the SHARED DestinationPanel run-button
        state automatically (audit T-030..T-035 + D-1).

        Subclasses override for extra side-effects (UI legacy buttons,
        operation-specific gating) but should call
        ``super()._on_files_changed(files)`` to keep the shared panel
        in sync. Failing to do so re-introduces the dual-UI bug where
        the visible "Exécuter" button stays disabled even though files
        have been added.
        """
        self._sync_destination_from_files(files)

    def _sync_destination_from_files(self, files: list[str]) -> None:
        """Reflect the current file selection on the shared destination panel.

        Centralisation pour eviter que chaque page (re)code sa propre
        logique d'activation/desactivation. Si la page utilise une
        condition specifique (ex. toolkit qui exige aussi qu'une
        operation soit selectionnee), elle DOIT override
        ``_on_files_changed`` et appeler ``self.destination_panel
        .set_run_enabled(...)`` directement avec le bon predicat.

        Audit T-030..T-035 : avant cette correction, _on_files_changed
        de chaque page ne touchait que le run_btn legacy local et
        oubliait completement le DestinationPanel partage qui est le
        bouton REELLEMENT visible et clique par l'utilisateur.
        """
        if self.destination_panel is None:
            return
        try:
            self.destination_panel.set_run_enabled(bool(files))
        except Exception as exc:
            self.log_debug(f"sync destination skip: {exc}")

    def create_workflow_panel(self, parent, steps: list[WorkflowStep]) -> WorkflowPanel:
        """Create a workflow panel."""
        return WorkflowPanel(parent, steps=steps, on_step_toggle=self._on_step_toggle)

    def _on_step_toggle(self, step_id: str, enabled: bool) -> None:
        """Handle step toggle."""
        # Override in subclass
        pass

    def create_options_panel(self, parent, options: list[OptionDefinition]) -> OptionsPanel:
        """Create an options panel."""
        return OptionsPanel(parent, options=options, on_change=self._on_option_change)

    def _on_option_change(self, option_id: str, value: Any) -> None:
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
