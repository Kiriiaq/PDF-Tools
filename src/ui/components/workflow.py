"""
Workflow panel component for PDF Tools Pro.
Displays processing steps with status indicators.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

import customtkinter as ctk

from ..theme import Theme, Themeable, _walk_and_recolor


class StepStatus(Enum):
    """Workflow step status."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    SKIPPED = "skipped"


@dataclass
class WorkflowStep:
    """Workflow step definition."""

    id: str
    name: str
    description: str = ""
    status: StepStatus = StepStatus.PENDING
    enabled: bool = True
    progress: float = 0.0
    message: str = ""


class WorkflowStepWidget(ctk.CTkFrame):
    """Widget for a single workflow step."""

    def __init__(self, master, step: WorkflowStep, on_toggle: Callable[[str, bool], None] | None = None, **kwargs) -> None:
        """Initialize step widget."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(master, fg_color=self.colors.surface, corner_radius=8, **kwargs)

        self.step = step
        self.on_toggle = on_toggle

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create step widgets.

        Lot 2.2 (audit vocal #2) : layout en deux rangées.

        Rangée 1 (haute, alignée verticalement) :
            [icon] [titre]                              [switch]
        Rangée 2 (description) :
            [    ] [description]
        Rangée 3 (message dynamique) :
            [    ] [Traitement... 42 %]

        Avant cette refonte, le switch était à droite de l'``info_frame``
        complet (icon + nom + desc + message), donc visuellement centré
        verticalement contre 3 lignes de texte. Le testeur disait
        "les toggles ne sont pas au même niveau que les titres".
        """
        # Container principal
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=10)

        # ----- Rangée 1 : icon + titre (gauche) + switch (droite) -----
        top_row = ctk.CTkFrame(content, fg_color="transparent")
        top_row.pack(fill="x")

        # Status icon
        self.status_label = ctk.CTkLabel(
            top_row, text=self.theme.get_status_icon(self.step.status.value), font=("Segoe UI", 16), width=30
        )
        self.status_label.pack(side="left")

        # Titre (à côté de l'icon)
        self.name_label = ctk.CTkLabel(
            top_row,
            text=self.step.name,
            font=("Segoe UI", 13, "bold"),
            text_color=self.colors.text_primary,
            anchor="w",
        )
        self.name_label.pack(side="left", fill="x", expand=True, padx=10)

        # Switch (extrême droite, sur la même ligne que le titre)
        self.switch = ctk.CTkSwitch(
            top_row,
            text="",
            width=40,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
            command=self._on_switch_toggle,
        )
        self.switch.pack(side="right")

        if self.step.enabled:
            self.switch.select()
        else:
            self.switch.deselect()

        # ----- Rangée 2 + 3 : description + message (sous le titre) ----
        # Indenté à 40 px à gauche pour s'aligner sous le titre (icon
        # = 30 px + padx 10 = 40 px).
        info_frame = ctk.CTkFrame(content, fg_color="transparent")
        info_frame.pack(fill="x", padx=(40, 0))

        if self.step.description:
            self.desc_label = ctk.CTkLabel(
                info_frame,
                text=self.step.description,
                font=("Segoe UI", 11),
                text_color=self.colors.text_secondary,
                anchor="w",
            )
            self.desc_label.pack(fill="x")

        # Message label (for status updates)
        self.message_label = ctk.CTkLabel(
            info_frame, text="", font=("Segoe UI", 10), text_color=self.colors.text_muted, anchor="w"
        )
        self.message_label.pack(fill="x")

        # Progress bar (initially hidden)
        self.progress_frame = ctk.CTkFrame(self, fg_color="transparent")

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame, fg_color=self.colors.bg_light, progress_color=self.colors.primary, height=4
        )
        self.progress_bar.pack(fill="x", padx=12, pady=(0, 8))
        self.progress_bar.set(0)

    def _on_switch_toggle(self) -> None:
        """Handle switch toggle."""
        enabled = self.switch.get()
        self.step.enabled = enabled

        if self.on_toggle:
            self.on_toggle(self.step.id, enabled)

    def update_status(self, status: StepStatus, message: str = "") -> None:
        """Update step status."""
        self.step.status = status
        self.step.message = message

        # Update icon
        self.status_label.configure(text=self.theme.get_status_icon(status.value))

        # Update message
        self.message_label.configure(text=message)

        # Update colors based on status
        if status == StepStatus.RUNNING:
            self.configure(border_width=2, border_color=self.colors.primary)
            self.progress_frame.pack(fill="x")
        elif status == StepStatus.SUCCESS:
            self.configure(border_width=2, border_color=self.colors.success)
            self.progress_frame.pack_forget()
        elif status == StepStatus.ERROR:
            self.configure(border_width=2, border_color=self.colors.error)
            self.progress_frame.pack_forget()
        else:
            self.configure(border_width=0)
            self.progress_frame.pack_forget()

    def update_progress(self, progress: float, message: str = "") -> None:
        """Update step progress."""
        self.step.progress = progress
        self.progress_bar.set(progress / 100)

        if message:
            self.message_label.configure(text=message)

    def set_enabled(self, enabled: bool) -> None:
        """Set step enabled state."""
        self.step.enabled = enabled
        if enabled:
            self.switch.select()
        else:
            self.switch.deselect()


class WorkflowPanel(Themeable, ctk.CTkScrollableFrame):
    """Panel displaying workflow steps. Themeable: live re-color."""

    def __init__(
        self,
        master,
        steps: list[WorkflowStep] | None = None,
        on_step_toggle: Callable[[str, bool], None] | None = None,
        **kwargs,
    ):
        """Initialize workflow panel."""
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(master, fg_color=self.colors.bg_medium, corner_radius=12, **kwargs)

        self.steps = steps or []
        self.on_step_toggle = on_step_toggle
        self.step_widgets: dict = {}

        self._create_widgets()

    def apply_theme(self) -> None:
        """Re-color via the recursive walker."""
        self.colors = self.theme.colors
        try:
            _walk_and_recolor(self)
        except Exception:
            pass

    def _create_widgets(self) -> None:
        """Create workflow widgets."""
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(8, 12))

        title = ctk.CTkLabel(
            header, text="🔄 Étapes du workflow", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        )
        title.pack(side="left")

        # Step count
        self.count_label = ctk.CTkLabel(
            header, text=f"{len(self.steps)} étapes", font=("Segoe UI", 11), text_color=self.colors.text_muted
        )
        self.count_label.pack(side="right")

        # Steps
        for step in self.steps:
            self._add_step_widget(step)

    def _add_step_widget(self, step: WorkflowStep) -> None:
        """Add step widget."""
        widget = WorkflowStepWidget(self, step, on_toggle=self._on_step_toggle)
        widget.pack(fill="x", padx=8, pady=4)
        self.step_widgets[step.id] = widget

    def _on_step_toggle(self, step_id: str, enabled: bool) -> None:
        """Handle step toggle."""
        if self.on_step_toggle:
            self.on_step_toggle(step_id, enabled)

    def set_steps(self, steps: list[WorkflowStep]) -> None:
        """Set workflow steps."""
        # Clear existing
        for widget in self.step_widgets.values():
            widget.destroy()
        self.step_widgets.clear()

        # Add new steps
        self.steps = steps
        for step in steps:
            self._add_step_widget(step)

        self.count_label.configure(text=f"{len(steps)} étapes")

    def update_step_status(self, step_id: str, status: StepStatus, message: str = "") -> None:
        """Update step status."""
        if step_id in self.step_widgets:
            self.step_widgets[step_id].update_status(status, message)

    def update_step_progress(self, step_id: str, progress: float, message: str = "") -> None:
        """Update step progress."""
        if step_id in self.step_widgets:
            self.step_widgets[step_id].update_progress(progress, message)

    def reset_all(self) -> None:
        """Reset all steps to pending."""
        for widget in self.step_widgets.values():
            widget.update_status(StepStatus.PENDING, "")

    def get_enabled_steps(self) -> list[str]:
        """Get list of enabled step IDs."""
        return [step_id for step_id, widget in self.step_widgets.items() if widget.step.enabled]
