"""
Destination + action panel.

Hosts the four widgets that every operation page needs in the same
position so the user always finds them at the same place:

    +-------------------------------------------+
    | Destination du fichier                    |
    | [ chemin .................. ] [ ... ]     |
    | [ ] Sauvegarder dans le dossier d'origine |
    +-------------------------------------------+
    | [    Exécuter    ]    [   Annuler   ]     |
    | [============= 0/100 =============]       |
    | Statut...                                 |
    +-------------------------------------------+

The panel is owned by :class:`MainWindow` and lives at the bottom of
the content area, sitting to the right of :class:`LogPanel`. Each page
binds its own *run* / *cancel* handlers via :meth:`bind_actions` when
it is shown -- nothing is hard-coded to a particular module so the
panel survives page switches cleanly.

When ``Sauvegarder dans le dossier d'origine`` is checked, the entry
+ browse button are disabled and :meth:`get_output_dir` returns
``None``, signalling to the caller that each input file should be
written next to its source.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from ..theme import Theme


class DestinationPanel(ctk.CTkFrame):
    """Shared bottom-right panel: destination + run + cancel + progress."""

    def __init__(
        self,
        master: ctk.CTkBaseClass | ctk.CTk,
        *,
        width: int = 380,
        **kwargs,
    ) -> None:
        self.theme = Theme()
        self.colors = self.theme.colors

        super().__init__(
            master,
            width=width,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
            **kwargs,
        )
        self.pack_propagate(False)

        self._run_handler: Callable[[], None] | None = None
        self._cancel_handler: Callable[[], None] | None = None

        # Default output path (per-page override via set_output_dir)
        self.output_dir = ctk.StringVar(value=str(Path.home() / "Documents"))
        self.save_in_origin = ctk.BooleanVar(value=False)

        self._build_widgets()
        self._wire_save_in_origin_toggle()

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------
    def _build_widgets(self) -> None:
        # --- Destination block --------------------------------------------
        dest_label = ctk.CTkLabel(
            self,
            text="Destination",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
            anchor="w",
        )
        dest_label.pack(fill="x", padx=12, pady=(10, 4))

        entry_row = ctk.CTkFrame(self, fg_color="transparent")
        entry_row.pack(fill="x", padx=12)

        self.path_entry = ctk.CTkEntry(
            entry_row,
            textvariable=self.output_dir,
            placeholder_text="Sélectionne ou saisis un chemin...",
            font=("Segoe UI", 11),
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
        )
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.browse_btn = ctk.CTkButton(
            entry_row,
            text="...",
            width=36,
            height=28,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            text_color=self.colors.text_primary,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 11, "bold"),
            command=self._browse,
        )
        self.browse_btn.pack(side="right")

        self.origin_switch = ctk.CTkSwitch(
            self,
            text="Sauvegarder dans le dossier d'origine",
            variable=self.save_in_origin,
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
            progress_color=self.colors.primary,
        )
        self.origin_switch.pack(fill="x", padx=12, pady=(8, 12))

        # --- Action buttons -----------------------------------------------
        actions_row = ctk.CTkFrame(self, fg_color="transparent")
        actions_row.pack(fill="x", padx=12, pady=(0, 8))

        self.run_btn = ctk.CTkButton(
            actions_row,
            text="Exécuter",
            height=42,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 13, "bold"),
            state="disabled",
            command=self._invoke_run,
        )
        self.run_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.cancel_btn = ctk.CTkButton(
            actions_row,
            text="Annuler",
            height=42,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            text_color=self.colors.text_primary,
            border_width=1,
            border_color=self.colors.border,
            font=("Segoe UI", 12),
            state="disabled",
            command=self._invoke_cancel,
        )
        self.cancel_btn.pack(side="right", fill="x", expand=True)

        # --- Progress -----------------------------------------------------
        self.progress_bar = ctk.CTkProgressBar(
            self,
            height=8,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=12, pady=(4, 4))

        self.progress_label = ctk.CTkLabel(
            self,
            text="Prêt",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            anchor="w",
        )
        self.progress_label.pack(fill="x", padx=12, pady=(0, 10))

    def _wire_save_in_origin_toggle(self) -> None:
        """Disable the entry + browse button when "save in origin" is on."""

        def _on_toggle(*_a) -> None:
            on = self.save_in_origin.get()
            state = "disabled" if on else "normal"
            self.path_entry.configure(state=state)
            self.browse_btn.configure(state=state)

        self.save_in_origin.trace_add("write", _on_toggle)

    # ------------------------------------------------------------------
    # Browse dialog
    # ------------------------------------------------------------------
    def _browse(self) -> None:
        if self.save_in_origin.get():
            return
        path = filedialog.askdirectory(
            title="Dossier de destination",
            initialdir=self.output_dir.get() or str(Path.home()),
        )
        if path:
            self.output_dir.set(path)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def bind_actions(
        self,
        run: Callable[[], None] | None,
        cancel: Callable[[], None] | None,
    ) -> None:
        """Bind page-specific run/cancel handlers.

        Called by :class:`BasePage.on_show` so that the destination
        panel always points at the currently visible page. Pass
        ``None`` to clear the binding (defaults are no-ops).
        """
        self._run_handler = run
        self._cancel_handler = cancel

    def set_run_label(self, text: str) -> None:
        """Update the run button caption (e.g. "Surligner les PDFs")."""
        self.run_btn.configure(text=text)

    def set_run_enabled(self, enabled: bool) -> None:
        self.run_btn.configure(state="normal" if enabled else "disabled")

    def set_cancel_enabled(self, enabled: bool) -> None:
        self.cancel_btn.configure(state="normal" if enabled else "disabled")

    def set_progress(self, percent: float, message: str = "") -> None:
        """Update the progress bar (0..100) and the status label."""
        self.progress_bar.set(max(0.0, min(1.0, percent / 100.0)))
        if message:
            self.progress_label.configure(text=message)

    def reset_progress(self, label: str = "Prêt") -> None:
        self.progress_bar.set(0)
        self.progress_label.configure(text=label)

    def get_output_dir(self) -> str | None:
        """Return the user-chosen dir or ``None`` for "save in origin".

        Pages that handle "save next to source" should treat ``None``
        as the signal to compute ``Path(input_file).parent`` themselves.
        """
        if self.save_in_origin.get():
            return None
        return self.output_dir.get() or None

    def set_output_dir(self, path: str) -> None:
        self.output_dir.set(path)

    # ------------------------------------------------------------------
    # Internal callbacks
    # ------------------------------------------------------------------
    def _invoke_run(self) -> None:
        if self._run_handler is not None:
            self._run_handler()

    def _invoke_cancel(self) -> None:
        if self._cancel_handler is not None:
            self._cancel_handler()
