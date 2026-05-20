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

        # Recursion guard for the entry <-> StringVar sync: when we
        # delete()+insert() on the entry to force a redraw, the
        # textvariable binding fires the trace, which would re-call
        # _on_path_changed and loop. The flag short-circuits the inner
        # call so the redraw happens exactly once.
        self._sync_in_progress = False

        self._build_widgets()
        self._wire_save_in_origin_toggle()
        # On every output_dir write, force the entry to redraw with the
        # current StringVar value. CTkEntry binds a ``textvariable`` to
        # its inner ``tk.Entry`` but on some builds the displayed text
        # doesn't refresh when ``.set()`` is called programmatically
        # (the user-reported "champ texte vide après browse" bug).
        # Explicit ``delete(0,end) + insert(0,path)`` on the entry is
        # the only reliable way to guarantee the visible text matches
        # the StringVar value.
        self.output_dir.trace_add("write", lambda *_: self._on_path_changed())
        # Final apply_theme: re-reads everything (idempotent), in case
        # ctk applied default colors after super().__init__ above.
        self.apply_theme()
        # Force the initial paint AFTER the widget has been laid out so
        # the default path (e.g. ~/Documents) is shown right at startup.
        self.after(0, self._force_entry_redraw)

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------
    def _build_widgets(self) -> None:
        tm = ThemeManager()

        # --- Destination block --------------------------------------------
        # Lot 2.1 (audit vocal #2) : titre "Destination" + switch
        # "Sauvegarder dans le dossier d'origine" sur la MEME ligne
        # (titre à gauche, switch à droite). Avant cette refonte, le
        # switch occupait une ligne complète sous l'entry, ce qui
        # gaspille un précieux espace vertical dans un panel déjà
        # contraint en hauteur.
        self.header_row = ctk.CTkFrame(self, fg_color="transparent")
        self.header_row.pack(fill="x", padx=12, pady=(10, 4))

        self.dest_label = ctk.CTkLabel(
            self.header_row,
            text="Destination",
            font=("Segoe UI", 12, "bold"),
            text_color=tm.get("text_primary"),
            anchor="w",
        )
        self.dest_label.pack(side="left")

        self.origin_switch = ctk.CTkSwitch(
            self.header_row,
            text="Dossier d'origine",
            variable=self.save_in_origin,
            font=("Segoe UI", 10),
            text_color=tm.get("text_secondary"),
            progress_color=tm.get("accent"),
            switch_width=32,
            switch_height=16,
        )
        self.origin_switch.pack(side="right")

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

        # Bouton "Ouvrir l'explorateur de destination" (R1 audit vocal
        # 2026-05-13) -- ouvre le dossier sélectionné dans l'Explorateur
        # Windows. Utile après un traitement réussi pour aller voir les
        # fichiers produits sans avoir à recopier le chemin à la main.
        self.open_dir_btn = ctk.CTkButton(
            self.entry_row,
            text="📂",
            width=36,
            height=28,
            fg_color=tm.get("bg_elevated"),
            hover_color=tm.get("border"),
            text_color=tm.get("text_primary"),
            border_width=1,
            border_color=tm.get("border"),
            font=("Segoe UI", 12, "bold"),
            command=self._open_destination,
        )
        self.open_dir_btn.pack(side="right", padx=(0, 4))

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

        # NB : le "selected_label" (un libellé "📁 <basename>" sous
        # l'entry) a été retiré -- le path_entry affiche désormais
        # vraiment le chemin choisi (via _force_entry_redraw) donc le
        # rappel sous le champ n'a plus de raison d'exister.
        # NB2 : ``origin_switch`` est maintenant dans ``header_row``
        # à droite du titre (Lot 2.1).

        # --- Action buttons -----------------------------------------------
        # Lot 3 bis (audit vocal #2) : ``pady=(16, 8)`` au lieu de
        # ``(0, 8)`` pour séparer visuellement les boutons Exécuter /
        # Annuler du bloc d'entry/switch au-dessus. Évite que les
        # actions se confondent avec les champs de saisie.
        self.actions_row = ctk.CTkFrame(self, fg_color="transparent")
        self.actions_row.pack(fill="x", padx=12, pady=(16, 8))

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

        # --- Progress ----------------------------------------------------
        # Layout horizontal : étiquette à GAUCHE + barre à DROITE
        # sur la même ligne. Le label « Prêt — 0% » prend une largeur
        # fixe à gauche, la barre occupe le reste de la largeur.
        # Toute la rangée s'aligne en bas (pady bas = 12) avec la fin
        # du textbox du LogPanel à gauche.
        progress_row = ctk.CTkFrame(self, fg_color="transparent")
        progress_row.pack(fill="x", padx=12, pady=(8, 12))

        self.progress_label = ctk.CTkLabel(
            progress_row,
            text="Prêt — 0%",
            font=("Segoe UI", 11, "bold"),
            text_color=tm.get("text_primary"),
            anchor="w",
            width=120,
        )
        self.progress_label.pack(side="left", padx=(0, 8))

        self.progress_bar = ctk.CTkProgressBar(
            progress_row,
            height=18,
            fg_color=tm.get("bg_elevated"),
            progress_color=tm.get("accent"),
            border_width=1,
            border_color=tm.get("border"),
            corner_radius=4,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(side="left", fill="x", expand=True)

    def _wire_save_in_origin_toggle(self) -> None:
        """Disable the entry + browse button when "save in origin" is on."""

        def _on_toggle(*_a) -> None:
            on = self.save_in_origin.get()
            state = "disabled" if on else "normal"
            self.path_entry.configure(state=state)
            self.browse_btn.configure(state=state)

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
            (getattr(self, "progress_label", None), "text_primary"),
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
        if hasattr(self, "open_dir_btn"):
            self.open_dir_btn.configure(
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
            # ``output_dir.set`` fires the write-trace which calls
            # ``_force_entry_redraw`` and physically pushes the chosen
            # path into the entry display.
            self.output_dir.set(path)

    def _open_destination(self) -> None:
        """R1 (audit vocal 2026-05-13) — ouvre le dossier de destination
        dans l'Explorateur Windows.

        Si "Sauvegarder dans le dossier d'origine" est coché, on ne sait
        pas où sont les fichiers (un par dossier source), donc on ouvre
        rien et on log un INFO explicite. Sinon on lance
        ``os.startfile(path)`` qui ouvre l'Explorateur sur le dossier.
        Le bouton ne devrait pas planter l'app si le chemin n'existe
        plus (cas où l'utilisateur a renseigné un dossier puis l'a
        supprimé entre-temps).
        """
        # Import logger lazily to avoid coupling DestinationPanel to the
        # global logger at module import time (used in tests in isolation).
        try:
            from ...core.logger import get_logger

            logger = get_logger()
        except Exception:
            logger = None

        if self.save_in_origin.get():
            if logger is not None:
                logger.info(
                    "Mode « dossier d'origine » : les fichiers sont écrits "
                    "à côté de chaque source, pas dans un dossier unique.",
                    "Destination",
                )
            return

        path = (self.output_dir.get() or "").strip()
        if not path:
            if logger is not None:
                logger.warning("Aucun dossier de destination renseigné", "Destination")
            return

        target = Path(path)
        if not target.exists():
            if logger is not None:
                logger.warning(
                    f"Le dossier '{path}' n'existe pas (encore) — créez-le ou "
                    "lancez une opération pour qu'il soit créé.",
                    "Destination",
                )
            return

        try:
            # ``os.startfile`` est la méthode standard Windows pour
            # ouvrir un dossier dans l'Explorateur. Sur macOS/Linux on
            # tomberait sur AttributeError → fallback subprocess.
            import os as _os

            if hasattr(_os, "startfile"):
                _os.startfile(str(target))  # type: ignore[attr-defined]
            else:
                # Non-Windows fallback : ``xdg-open`` (Linux) / ``open`` (mac)
                import subprocess

                cmd = "open" if _os.uname().sysname == "Darwin" else "xdg-open"  # type: ignore[attr-defined]
                subprocess.Popen([cmd, str(target)])  # noqa: S603,S607
            if logger is not None:
                logger.info(f"Ouverture du dossier : {target}", "Destination")
        except Exception as exc:
            if logger is not None:
                logger.error(f"Impossible d'ouvrir '{target}' : {exc}", "Destination")

    def _on_path_changed(self) -> None:
        """React to a ``output_dir`` write -- repaint the entry display.

        CTkEntry's ``textvariable`` binding has a known limitation: when
        the StringVar is updated programmatically (``output_dir.set(...)``
        from ``_browse`` or from external code), the inner ``tk.Entry``
        does not always refresh its displayed text. This produced the
        "champ texte vide après browse" symptom the user reported.

        The reliable workaround is to perform ``delete(0, end)`` +
        ``insert(0, path)`` directly on the CTkEntry. That mutates the
        widget's visible text AND keeps the textvariable consistent
        (the binding propagates either direction).
        """
        self._force_entry_redraw()

    def _force_entry_redraw(self) -> None:
        """Force ``path_entry`` to display ``output_dir`` verbatim.

        Guarded against re-entrancy: the explicit ``insert`` would
        re-fire the trace, which would recurse into this method --
        ``_sync_in_progress`` short-circuits the inner call.
        """
        if getattr(self, "_sync_in_progress", False):
            return
        self._sync_in_progress = True
        try:
            entry = self.path_entry
            path = self.output_dir.get()
            # CTkEntry refuses ``insert`` while disabled; flip to normal
            # for the duration of the mutation and restore the original
            # state at the end so the user-visible behaviour stays the
            # same (e.g. when "Save in origin folder" is checked).
            was_disabled = str(entry.cget("state")) == "disabled"
            if was_disabled:
                entry.configure(state="normal")
            try:
                entry.delete(0, "end")
                if path:
                    entry.insert(0, path)
                # Anchor the view at the END so long paths display the
                # trailing folder name (the most informative segment)
                # instead of the drive letter.
                entry.icursor("end")
                entry.xview_moveto(1.0)
            finally:
                if was_disabled:
                    entry.configure(state="disabled")
        except Exception:
            # Entry destroyed / not yet built -- swallow silently.
            pass
        finally:
            self._sync_in_progress = False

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
