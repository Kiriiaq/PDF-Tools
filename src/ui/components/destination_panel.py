"""
Destination + action panel.

Hosts the four widgets that every operation page needs in the same
position so the user always finds them at the same place:

    +-------------------------------------------+
    | Destination                                |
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

Pilot widget for the v1.0.x theme refonte
=========================================
This class is the **reference implementation** for the new
:class:`Themeable` pattern (see :mod:`src.ui.theme`):

    1. Inherits from :class:`Themeable` so every change to the active
       theme automatically calls :meth:`apply_theme`.
    2. :meth:`apply_theme` re-reads each color from
       :class:`ThemeManager` via the 12 canonical keys and
       re-applies them via ``configure(...)`` -- no widget recreation
       needed.
    3. Holds **only widget references** in ``self``; no captured
       color values, so a theme switch never leaves stale colors.

Other widgets should follow the same pattern. The legacy
``self.colors`` access is intentionally removed here.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from ..theme import Themeable, ThemeManager


class DestinationPanel(Themeable, ctk.CTkFrame):
    """Shared bottom-right panel: destination + run + cancel + progress."""

    def __init__(
        self,
        master: ctk.CTkBaseClass | ctk.CTk,
        *,
        width: int = 380,
        **kwargs,
    ) -> None:
        # CTk requires fg_color at construction; we re-apply via
        # apply_theme() below to keep the style live.
        tm = ThemeManager()
        super().__init__(
            master,
            width=width,
            fg_color=tm.get("bg_secondary"),
            corner_radius=12,
            border_width=1,
            border_color=tm.get("border"),
            **kwargs,
        )
        self.pack_propagate(False)

        self._run_handler: Callable[[], None] | None = None
        self._cancel_handler: Callable[[], None] | None = None

        # Default output path (per-page override via set_output_dir).
        # Use a Documents subfolder so the default value is meaningful;
        # the empty-string + placeholder combo confused CTk on some
        # platforms and the path was invisible even after browse.
        self.output_dir = ctk.StringVar(value=str(Path.home() / "Documents"))
        self.save_in_origin = ctk.BooleanVar(value=False)

        self._build_widgets()
        self._wire_save_in_origin_toggle()
        # On every output_dir write:
        #   1. Scroll the entry to end so long paths show their
        #      trailing segment instead of being clipped at the
        #      drive letter.
        #   2. Refresh the confirmation label so the user always
        #      sees a "📁 <folder>" line even when the entry view
        #      hasn't caught up yet.
        self.output_dir.trace_add("write", lambda *_: self._on_path_changed())
        # Final apply_theme: re-reads everything (idempotent), in case
        # ctk applied default colors after super().__init__ above.
        self.apply_theme()
        # Force the initial scroll AFTER the widget has been laid out
        # so the default path (e.g. ~/Documents) shows its tail too.
        self.after(0, self._scroll_path_to_end)

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------
    def _build_widgets(self) -> None:
        tm = ThemeManager()

        # --- Destination block --------------------------------------------
        self.dest_label = ctk.CTkLabel(
            self,
            text="Destination",
            font=("Segoe UI", 12, "bold"),
            text_color=tm.get("text_primary"),
            anchor="w",
        )
        self.dest_label.pack(fill="x", padx=12, pady=(10, 4))

        self.entry_row = ctk.CTkFrame(self, fg_color="transparent")
        self.entry_row.pack(fill="x", padx=12)

        # NB: placeholder_text intentionally omitted -- the StringVar
        # has a sensible default and CTk's placeholder overlays
        # confused users who couldn't tell whether the field was
        # empty or just visually clipped at the prefix.
        self.path_entry = ctk.CTkEntry(
            self.entry_row,
            textvariable=self.output_dir,
            font=("Segoe UI", 11),
            fg_color=tm.get("bg_elevated"),
            border_color=tm.get("border"),
            text_color=tm.get("text_primary"),
        )
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.browse_btn = ctk.CTkButton(
            self.entry_row,
            text="...",
            width=36,
            height=28,
            fg_color=tm.get("bg_elevated"),
            hover_color=tm.get("border"),
            text_color=tm.get("text_primary"),
            border_width=1,
            border_color=tm.get("border"),
            font=("Segoe UI", 11, "bold"),
            command=self._browse,
        )
        self.browse_btn.pack(side="right")

        # Confirmation label: shows the BASENAME of the chosen folder
        # (e.g. "📁 my-output") right under the path entry. The entry
        # itself may visually truncate very long paths to their drive
        # prefix; this label guarantees the user sees the folder they
        # actually picked even when the entry's xview falls behind.
        self.selected_label = ctk.CTkLabel(
            self,
            text=self._format_selected(self.output_dir.get()),
            font=("Segoe UI", 10),
            text_color=tm.get("text_secondary"),
            anchor="w",
        )
        self.selected_label.pack(fill="x", padx=12, pady=(2, 0))

        self.origin_switch = ctk.CTkSwitch(
            self,
            text="Sauvegarder dans le dossier d'origine",
            variable=self.save_in_origin,
            font=("Segoe UI", 11),
            text_color=tm.get("text_secondary"),
            progress_color=tm.get("accent"),
        )
        self.origin_switch.pack(fill="x", padx=12, pady=(8, 12))

        # --- Action buttons -----------------------------------------------
        self.actions_row = ctk.CTkFrame(self, fg_color="transparent")
        self.actions_row.pack(fill="x", padx=12, pady=(0, 8))

        # Run button — audit T-034 : couleur de texte disabled distincte
        # + bordure renforcee pour rester reperable a l'etat desactive.
        self.run_btn = ctk.CTkButton(
            self.actions_row,
            text="Exécuter",
            height=42,
            fg_color=tm.get("accent"),
            hover_color=tm.get("accent_hover"),
            text_color="#FFFFFF",
            text_color_disabled=tm.get("text_disabled", tm.get("text_secondary")),
            border_width=2,
            border_color=tm.get("accent"),
            font=("Segoe UI", 13, "bold"),
            state="disabled",
            command=self._invoke_run,
        )
        self.run_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        # Cancel button — audit T-035 + Lot C D-7 : bordure 2px en **accent**
        # (et non plus `accent_secondary`) -- l'ancienne couleur fusionnait
        # avec le panel `bg_secondary` (contraste 3.2:1) ce qui rendait le
        # bouton invisible a l'etat desactive (etat par defaut au demarrage).
        # `accent` donne ~4.2:1 et differencie clairement le bouton du panel.
        self.cancel_btn = ctk.CTkButton(
            self.actions_row,
            text="Annuler",
            height=42,
            fg_color=tm.get("accent_secondary"),
            hover_color=tm.get("accent_secondary_hover"),
            text_color="#FFFFFF",
            text_color_disabled=tm.get("text_disabled", tm.get("text_secondary")),
            border_width=2,
            border_color=tm.get("accent"),
            font=("Segoe UI", 12, "bold"),
            state="disabled",
            command=self._invoke_cancel,
        )
        self.cancel_btn.pack(side="right", fill="x", expand=True)

        # --- Hint zone (Lot B) --------------------------------------------
        # Ligne dynamique sous les boutons d'action : signale ce qui manque
        # pour activer "Executer" (au moins 1 fichier + une operation, un
        # mot, un texte d'annotation, un template de renommage...). Cette
        # zone est mise a jour via :meth:`set_hint` par chaque page selon
        # sa propre logique `_refresh_run_ready`. Vide par defaut, ne
        # consomme aucune place visuelle quand non utilisee.
        self.hint_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 10),
            text_color=tm.get("warning"),
            anchor="w",
            justify="left",
            wraplength=380,
        )
        self.hint_label.pack(fill="x", padx=12, pady=(0, 6))

        # --- Progress (audit T-036 + Lot C) ------------------------------
        # 1. Titre "Progression" explicite au-dessus (l'ancienne version
        #    avait juste un label dynamique "Pret -- 0%" qui ne nommait
        #    pas la zone -- le testeur disait "je ne sais pas ou elle est").
        # 2. Hauteur 14 -> 18 px pour augmenter la presence visuelle.
        # 3. pady (6,4) -> (8,4) pour aerer.
        # 4. corner_radius pour differencier visuellement du label statique.
        self.progress_section_label = ctk.CTkLabel(
            self,
            text="Progression",
            font=("Segoe UI", 11, "bold"),
            text_color=tm.get("text_primary"),
            anchor="w",
        )
        self.progress_section_label.pack(fill="x", padx=12, pady=(0, 2))

        self.progress_bar = ctk.CTkProgressBar(
            self,
            height=18,
            fg_color=tm.get("bg_elevated"),
            progress_color=tm.get("accent"),
            border_width=1,
            border_color=tm.get("border"),
            corner_radius=4,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=12, pady=(8, 4))

        # Le libelle dynamique inclut explicitement "0%" pour donner un
        # point d'ancrage textuel quand la barre reste subtile.
        self.progress_label = ctk.CTkLabel(
            self,
            text="Prêt — 0%",
            font=("Segoe UI", 11, "bold"),
            text_color=tm.get("text_primary"),
            anchor="w",
        )
        self.progress_label.pack(fill="x", padx=12, pady=(0, 10))

    def _wire_save_in_origin_toggle(self) -> None:
        """Disable the entry + browse button when "save in origin" is on
        and rewrite the confirmation label so the active behaviour is
        unambiguous to the user.
        """

        def _on_toggle(*_a) -> None:
            on = self.save_in_origin.get()
            state = "disabled" if on else "normal"
            self.path_entry.configure(state=state)
            self.browse_btn.configure(state=state)
            # Surface the actual write target on the confirmation line.
            label = getattr(self, "selected_label", None)
            if label is not None:
                if on:
                    label.configure(text="📁 À côté de chaque fichier source")
                else:
                    label.configure(text=self._format_selected(self.output_dir.get()))

        self.save_in_origin.trace_add("write", _on_toggle)

    # ------------------------------------------------------------------
    # Themeable contract
    # ------------------------------------------------------------------
    def apply_theme(self) -> None:
        """Re-read every color from :class:`ThemeManager` and re-apply.

        Called automatically by :class:`ThemeManager.set_mode` so the
        entire panel updates in-place without a restart. ``configure``
        on each Tk widget is the cheapest way to live-update a CTk
        composite -- no need to destroy and rebuild.
        """
        tm = ThemeManager()
        # Outer frame (bg + border)
        try:
            self.configure(fg_color=tm.get("bg_secondary"), border_color=tm.get("border"))
        except Exception:
            # Widget not yet built (called from __init__'s super() chain
            # before _build_widgets) -- just skip; the explicit
            # apply_theme() call at the end of __init__ will re-do it.
            return

        # Labels
        # Audit RES-3 + Lot C : progress_label + progress_section_label
        # utilisent text_primary pour rester lisibles des l'etat initial.
        # hint_label utilise `warning` pour signaler "il manque qqch".
        for lbl, key in (
            (getattr(self, "dest_label", None), "text_primary"),
            (getattr(self, "progress_section_label", None), "text_primary"),
            (getattr(self, "progress_label", None), "text_primary"),
            (getattr(self, "selected_label", None), "text_secondary"),
            (getattr(self, "hint_label", None), "warning"),
        ):
            if lbl is not None:
                lbl.configure(text_color=tm.get(key))

        # Entry + browse + switch
        if hasattr(self, "path_entry"):
            self.path_entry.configure(
                fg_color=tm.get("bg_elevated"),
                border_color=tm.get("border"),
                text_color=tm.get("text_primary"),
            )
        if hasattr(self, "browse_btn"):
            self.browse_btn.configure(
                fg_color=tm.get("bg_elevated"),
                hover_color=tm.get("border"),
                text_color=tm.get("text_primary"),
                border_color=tm.get("border"),
            )
        if hasattr(self, "origin_switch"):
            self.origin_switch.configure(
                text_color=tm.get("text_secondary"),
                progress_color=tm.get("accent"),
            )

        # Action buttons
        if hasattr(self, "run_btn"):
            self.run_btn.configure(
                fg_color=tm.get("accent"),
                hover_color=tm.get("accent_hover"),
                text_color="#FFFFFF",
                # Audit T-034 : couleur disabled distincte
                text_color_disabled=tm.get("text_disabled", tm.get("text_secondary")),
                border_color=tm.get("accent"),
            )
        if hasattr(self, "cancel_btn"):
            self.cancel_btn.configure(
                fg_color=tm.get("accent_secondary"),
                hover_color=tm.get("accent_secondary_hover"),
                text_color="#FFFFFF",
                # Audit T-035 + Lot C D-7 : couleur disabled distincte +
                # bordure en `accent` (et non plus accent_secondary) pour
                # ressortir sur le panel bg_secondary.
                text_color_disabled=tm.get("text_disabled", tm.get("text_secondary")),
                border_color=tm.get("accent"),
            )

        # Progress bar (audit T-036 : track plus contrastee vs panel bg)
        if hasattr(self, "progress_bar"):
            self.progress_bar.configure(
                fg_color=tm.get("bg_elevated"),
                progress_color=tm.get("accent"),
                border_color=tm.get("border"),
            )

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
            # ``output_dir.set`` fires the write-trace which scrolls
            # the entry to its end (see ``_scroll_path_to_end``); we
            # don't need to repeat the xview call here.
            self.output_dir.set(path)

    def _scroll_path_to_end(self) -> None:
        """Anchor the entry view to the END of the current path.

        Long destination paths used to display as
        ``C:/Users/longname/...`` truncated at the visible width,
        hiding the actual chosen folder name.  Scrolling to the end
        flips the visible window so the trailing segment (the most
        informative part) is what the user reads.

        Safe to call at any time -- swallows the rare case where the
        entry widget has been destroyed or hasn't been laid out yet.
        """
        try:
            self.path_entry.icursor("end")
            self.path_entry.xview_moveto(1.0)
        except Exception:
            pass

    def _on_path_changed(self) -> None:
        """Refresh both the entry view and the confirmation label."""
        self._scroll_path_to_end()
        self._refresh_selected_label()

    def _refresh_selected_label(self) -> None:
        """Update the "📁 <folder>" hint under the entry."""
        try:
            label = getattr(self, "selected_label", None)
            if label is not None:
                label.configure(text=self._format_selected(self.output_dir.get()))
        except Exception:
            pass

    @staticmethod
    def _format_selected(path: str) -> str:
        """Build the "📁 <basename>" line shown under the entry.

        Returns a placeholder hint when the path is empty so the row
        always carries some visible cue.
        """
        if not path:
            return "Aucun dossier sélectionné"
        try:
            name = Path(path).name or path
        except Exception:
            name = path
        return f"📁 {name}"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def bind_actions(
        self,
        run: Callable[[], None] | None,
        cancel: Callable[[], None] | None,
    ) -> None:
        """Bind page-specific run/cancel handlers."""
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
        """Update the progress bar (0..100) and the status label.

        Audit T-036 : le pourcentage est systematiquement injecte dans
        le libelle quand un message est fourni (et meme sans message)
        pour que la barre reste lisible meme quand elle est subtile.
        """
        clamped = max(0.0, min(100.0, percent))
        self.progress_bar.set(clamped / 100.0)
        # Affiche "<message> - X%" ou juste "X%" si pas de message.
        if message:
            display = f"{message} — {int(clamped)}%"
        else:
            display = f"{int(clamped)}%"
        self.progress_label.configure(text=display)

    def reset_progress(self, label: str = "Prêt") -> None:
        """Audit T-036 : libelle initial integre toujours "0%" pour
        rendre la barre lisible meme a l'etat zero."""
        self.progress_bar.set(0)
        self.progress_label.configure(text=f"{label} — 0%")

    def set_hint(self, text: str = "") -> None:
        """Affiche / masque la zone "hint" sous les boutons d'action.

        Lot B : signale a l'utilisateur ce qui manque pour activer
        Executer (au moins 1 fichier + une operation choisie / un mot
        a surligner / un texte d'annotation / un template de renommage).
        Une chaine vide (`""`) masque la zone.

        Le label utilise la couleur `warning` (orange/jaune sombre) pour
        attirer l'oeil sans crier "erreur".
        """
        if hasattr(self, "hint_label"):
            self.hint_label.configure(text=text or "")

    def get_output_dir(self) -> str | None:
        """Return the user-chosen dir or ``None`` for "save in origin"."""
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
