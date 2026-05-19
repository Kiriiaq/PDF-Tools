"""
Highlighter page for PDF Tools Pro.
Highlight words/expressions in PDFs.
"""

import os
from pathlib import Path

import customtkinter as ctk

from ...modules.highlighter import (
    COLOR_DISPLAY_NAMES,
    COLOR_PALETTES,
    HighlightWord,
    PDFHighlighter,
)
from ...utils.threading_utils import TaskResult, TaskStatus
from ..components.options_panel import OptionDefinition
from ..components.workflow import WorkflowStep
from .base_page import BasePage

# Build the palette consumed by the row dropdown directly from the
# backend's catalog. This keeps the UI in sync with the master list
# and removes a place where a new color could be forgotten.
COLOR_PALETTE: dict[str, str] = {display: COLOR_PALETTES[key] for display, key in COLOR_DISPLAY_NAMES.items()}


class WordHighlightRow(ctk.CTkFrame):
    """Row for word/color pair entry.

    v1.0.x word-capture fix
    =======================
    The previous version relied solely on the ``StringVar`` to surface
    the typed word back to the parent page. On some Tk builds the var
    isn't refreshed synchronously on key events (the value is only
    pushed when focus leaves the entry), which produced the
    "il faut rentrer un deuxième mot" symptom: clicking *Surligner*
    while focus was still in the entry returned an empty string and
    the page falsely concluded that no word was defined.

    The fix is twofold:

      1. Read the live content via ``self.word_entry.get()`` (which
         goes through Tk's ``-textvariable`` proxy) AND fall back to
         the underlying ``StringVar``; whichever is non-empty wins.
      2. Force ``update_idletasks()`` on the parent before reading so
         any pending ``<KeyRelease>`` events are flushed.
    """

    def __init__(self, master, on_delete=None, on_change=None, **kwargs) -> None:
        """Initialize row.

        Audit RES-6 : ``on_change`` permet a la page parente de
        re-evaluer l'etat du bouton Executer quand l'utilisateur edite
        un mot (sinon, Executer reste actif/inactif a contre-temps).
        """
        super().__init__(master, fg_color="transparent", **kwargs)

        self.on_delete = on_delete
        self.on_change = on_change
        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create row widgets."""
        # Word entry
        self.word_var = ctk.StringVar()
        self.word_entry = ctk.CTkEntry(
            self,
            textvariable=self.word_var,
            placeholder_text="ex: resultat, conclusion, p<0.05",
            width=220,
            height=36,
            font=("Segoe UI", 11),
        )
        self.word_entry.pack(side="left", padx=(0, 8))
        # Audit RES-6 : remonte chaque frappe au parent pour
        # synchroniser l'etat du bouton Executer.
        if self.on_change is not None:
            self.word_entry.bind("<KeyRelease>", lambda _e: self.on_change())

        # Color dropdown
        self.color_var = ctk.StringVar(value="Jaune")
        self.color_menu = ctk.CTkOptionMenu(
            self,
            values=list(COLOR_PALETTE.keys()),
            variable=self.color_var,
            width=120,
            height=36,
            font=("Segoe UI", 11),
            command=self._update_preview,
        )
        self.color_menu.pack(side="left", padx=(0, 8))

        # Color preview
        self.color_preview = ctk.CTkFrame(self, width=36, height=36, fg_color=COLOR_PALETTE["Jaune"], corner_radius=6)
        self.color_preview.pack(side="left", padx=(0, 8))

        # Delete button -- "danger" style sourced from the active theme.
        from ..theme import ThemeManager

        _tm = ThemeManager()
        delete_btn = ctk.CTkButton(
            self,
            text="X",
            width=36,
            height=36,
            fg_color=_tm.get("error"),
            hover_color=_tm.get("error"),
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            command=self._on_delete,
        )
        delete_btn.pack(side="left")

    def _update_preview(self, color_name: str) -> None:
        """Update color preview."""
        color = COLOR_PALETTE.get(color_name, "#FFFF00")
        self.color_preview.configure(fg_color=color)

    def _on_delete(self) -> None:
        """Handle delete."""
        if self.on_delete:
            self.on_delete(self)

    def get_data(self) -> tuple[str, str]:
        """Return ``(word, color)`` for this row.

        Reads BOTH ``self.word_entry.get()`` and ``self.word_var.get()``
        and picks whichever is non-empty. See class docstring for the
        rationale (mismatched updates on certain Tk builds).
        """
        # Flush any pending key events so the entry's internal state
        # matches what the user typed.
        try:
            self.update_idletasks()
        except Exception:
            pass

        live = ""
        try:
            live = self.word_entry.get()
        except Exception:
            live = ""
        var_value = self.word_var.get() or ""

        # Prefer the entry's live content; fall back to the StringVar
        # if the entry returned empty.
        word = live.strip() or var_value.strip()

        color = COLOR_PALETTE.get(self.color_var.get(), "#FFFF00")
        return word, color


class HighlighterPage(BasePage):
    """Page for highlighting words in PDFs."""

    def __init__(self, master, **kwargs) -> None:
        """Initialize highlighter page."""
        self.highlighter = PDFHighlighter()
        self.files: list[str] = []
        self.word_rows: list[WordHighlightRow] = []

        super().__init__(master, **kwargs)
        self.module_name = "Highlighter"
        self.title = "Surlignage PDF"
        self.description = "Surligner des mots automatiquement"

    def on_show(self) -> None:
        """Bind the shared destination panel each time the page is shown."""
        super().on_show()
        self.publish_actions(
            run_label="Exécuter",
            on_run=self._run_highlighting,
            run_enabled=bool(self.files),
        )
        # Lot B : restaure hint coherent avec l'etat (publish_actions
        # vient de l'effacer, _refresh_run_ready le repose si besoin).
        self._refresh_run_ready()

    def _create_widgets(self) -> None:
        """Create highlighter page widgets."""
        # Left panel: Files + Words
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Words panel
        self._create_words_panel()

        # Right panel: Options only (the run/cancel/progress widgets
        # live on the shared DestinationPanel since v1.0.x).
        self._create_options()

    def _create_words_panel(self) -> None:
        """Create words configuration panel."""
        words_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        words_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(words_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header, text="Mots à surligner", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        ).pack(side="left")

        # Lot 1.3 (audit vocal #2) : bouton "+ Mot supplémentaire" pour
        # bien marquer qu'il sert à AJOUTER un mot, pas à valider/lancer.
        # La simple frappe dans le champ ci-dessous est déjà comptée
        # comme recherche -- pas besoin de cliquer pour "confirmer".
        add_btn = ctk.CTkButton(
            header,
            text="+ Mot",
            width=90,
            height=32,
            fg_color=self.colors.primary,
            hover_color=self.colors.primary_hover,
            text_color=self.colors.text_on_accent,
            font=("Segoe UI", 12),
            command=self._add_word_row,
        )
        add_btn.pack(side="right")

        # Hint inline pour lever toute ambiguïté (Lot 1.3) : l'utilisateur
        # voyait le bouton "+ Ajouter" et pensait qu'il fallait l'appuyer
        # pour valider le mot tapé. On précise que la simple frappe suffit.
        ctk.CTkLabel(
            words_frame,
            text="Tape directement ton mot ci-dessous — la recherche est "
            "active dès la première lettre. Le bouton « + Mot » sert à ajouter "
            "des mots supplémentaires (avec couleurs différentes).",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=520,
            justify="left",
        ).pack(fill="x", padx=12, pady=(0, 6))

        # Words container
        self.words_container = ctk.CTkScrollableFrame(words_frame, fg_color="transparent", height=180)
        self.words_container.pack(fill="x", padx=12, pady=(0, 12))

        # Add initial row
        self._add_word_row()

    def _add_word_row(self) -> None:
        """Add a new word row.

        Audit RES-6 : on_change=self._refresh_run_ready garantit que
        l'etat du bouton Executer se met a jour a chaque frappe dans
        un mot a surligner.
        """
        row = WordHighlightRow(
            self.words_container,
            on_delete=self._remove_word_row,
            on_change=self._refresh_run_ready,
        )
        row.pack(fill="x", pady=4)
        self.word_rows.append(row)
        # Re-evalue immediatement (le rang vient d'etre cree, vide).
        self._refresh_run_ready()

    def _remove_word_row(self, row: WordHighlightRow) -> None:
        """Remove a word row."""
        if len(self.word_rows) > 1:
            row.destroy()
            self.word_rows.remove(row)
            # Audit RES-6 : la suppression peut faire retomber a 0 mot.
            self._refresh_run_ready()

    def _create_options(self) -> None:
        """Create options panel."""
        options_frame = ctk.CTkScrollableFrame(
            self.right_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        options_frame.pack(fill="both", expand=True)

        # Header
        header = ctk.CTkFrame(options_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(header, text="Options", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary).pack(
            side="left"
        )

        # Options content
        content = ctk.CTkFrame(options_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        # Case sensitive
        self.case_sensitive = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Sensible à la casse",
            variable=self.case_sensitive,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Whole word
        self.whole_word = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Mots entiers uniquement",
            variable=self.whole_word,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # Lot 3.5 (audit vocal #2) — options recherche avancées
        # =====================================================
        # 1. Première occurrence par page seulement -- utile pour les
        #    documents répétitifs (ex. nom de société dans un en-tête).
        self.first_occurrence_only = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Seulement la 1ʳᵉ occurrence par page",
            variable=self.first_occurrence_only,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 8))

        # 2. Limite max d'occurrences total (anti-runaway sur très gros
        #    PDFs ; 0 = pas de limite).
        ctk.CTkLabel(
            content,
            text="Limite d'occurrences par fichier (0 = illimité)",
            font=("Segoe UI", 12),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))
        limit_row = ctk.CTkFrame(content, fg_color="transparent")
        limit_row.pack(fill="x", pady=(0, 8))
        self.max_highlights = ctk.IntVar(value=0)
        ctk.CTkSlider(
            limit_row,
            from_=0,
            to=500,
            number_of_steps=25,
            variable=self.max_highlights,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._max_hl_label = ctk.CTkLabel(
            limit_row, text="0 (illimité)", font=("Segoe UI", 11),
            text_color=self.colors.text_secondary, width=80,
        )
        self._max_hl_label.pack(side="right")
        self.max_highlights.trace_add(
            "write",
            lambda *_: self._max_hl_label.configure(
                text=f"{self.max_highlights.get()}" if self.max_highlights.get() else "0 (illimité)"
            ),
        )

        # Output suffix
        ctk.CTkLabel(
            content, text="Suffixe du fichier de sortie", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))

        self.output_suffix = ctk.StringVar(value="_highlighted")
        ctk.CTkEntry(
            content,
            textvariable=self.output_suffix,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            font=("Segoe UI", 11),
            width=150,
            placeholder_text="ex: _highlighted, _surlig",
        ).pack(anchor="w", pady=(0, 2))

        ctk.CTkLabel(
            content,
            text="document.pdf → document_highlighted.pdf",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w")

        # ============================================================
        # Audit Lot — H1/H2/H4/H5/H10 integration
        # ============================================================
        ctk.CTkFrame(content, fg_color=self.colors.border, height=1).pack(fill="x", pady=(12, 12))

        ctk.CTkLabel(
            content, text="Modes avancés (audit)",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))

        # H5 — Style d'annotation
        ctk.CTkLabel(
            content, text="Style (H5)",
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(4, 2))
        # Mapping affichage francais -> valeur interne (preserve l'API metier)
        STYLE_FR_TO_EN = {
            "Surligner": "highlight",
            "Souligner": "underline",
            "Barrer": "strikeout",
            "Onduler": "squiggly",
        }
        self.annot_style_display = ctk.StringVar(value="Surligner")
        self.annot_style = ctk.StringVar(value="highlight")

        def _sync_style(*_):
            self.annot_style.set(STYLE_FR_TO_EN[self.annot_style_display.get()])
        self.annot_style_display.trace_add("write", _sync_style)

        ctk.CTkSegmentedButton(
            content,
            values=list(STYLE_FR_TO_EN.keys()),
            variable=self.annot_style_display,
            selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 8))

        # H1 — Profil multi-listes builtin
        ctk.CTkLabel(
            content, text="Profil multi-listes (H1)",
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(4, 2))
        # Mapping affichage francais -> nom interne du profil (cf. highlight_profiles.py)
        PROFILE_FR_TO_EN = {
            "Aucun": "",
            "Académique": "academique",
            "Juridique": "juridique",
            "Médical": "medical",
        }
        self.builtin_profile_display = ctk.StringVar(value="Aucun")
        self.builtin_profile = ctk.StringVar(value="")

        def _sync_profile(*_):
            self.builtin_profile.set(PROFILE_FR_TO_EN[self.builtin_profile_display.get()])
        self.builtin_profile_display.trace_add("write", _sync_profile)

        ctk.CTkOptionMenu(
            content,
            values=list(PROFILE_FR_TO_EN.keys()),
            variable=self.builtin_profile_display,
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Si un profil est sélectionné, il remplace la liste manuelle de mots. "
                 "Chaque liste du profil applique sa couleur et son style.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        # H4 — NER auto
        self.ner_mode = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="Surligner les entités nommées (H4 — détection automatique)",
            variable=self.ner_mode,
            fg_color=self.colors.primary,
            font=("Segoe UI", 12),
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Détection par motifs : courriel, téléphone, IBAN, date, montant, pourcentage, URL.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        # H2 — Import Excel/CSV
        ctk.CTkButton(
            content, text="Importer des mots depuis Excel/CSV (H2)",
            command=self._import_words_xlsx,
            fg_color=self.colors.surface,
            hover_color=self.colors.surface_hover,
            border_width=1, border_color=self.colors.border,
        ).pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Colonnes : word (obligatoire), color, category, style, "
                 "case_sensitive, whole_word. Voir le modèle dans assets/templates/.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        # H10 — Regex named groups (champ pattern + bouton dedie)
        ctk.CTkLabel(
            content, text="Regex named groups (H10)",
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(4, 2))
        self.named_pattern = ctk.StringVar(value="")
        ctk.CTkEntry(
            content, textvariable=self.named_pattern,
            placeholder_text=r"(?P<date>\d{4}-\d{2}-\d{2})|(?P<email>[\w.]+@[\w.]+)",
        ).pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Si ce champ est rempli, il court-circuite la liste manuelle. "
                 "Chaque groupe nommé prend la couleur de la ligne correspondante dans la liste.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360,
            justify="left",
        ).pack(anchor="w")

    def _import_words_xlsx(self) -> None:
        """H2 — Importe une liste de mots depuis un fichier Excel ou CSV."""
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Tous", "*.*")],
            title="Sélectionner un Excel/CSV de mots à surligner",
        )
        if not path:
            return
        try:
            from ...modules.highlighter import load_words_from_xlsx
            words = load_words_from_xlsx(path)
            if not words:
                self.log_warning("Aucun mot chargé depuis le fichier")
                return
            # Vide la liste actuelle et reinjecte
            for row in list(self.word_rows):
                self._remove_word_row(row)
            for w in words:
                self._add_word_row()
                if self.word_rows:
                    last_row = self.word_rows[-1]
                    last_row.word_var.set(w.word)
                    # Choisir un nom de couleur predefini si possible
                    last_row.color_var.set(self._color_label_for_hex(w.color))
            self.log_success(f"{len(words)} mot(s) chargé(s) depuis {Path(path).name}")
        except Exception as e:  # noqa: BLE001
            self.log_error(f"Échec de l'import : {e}")

    @staticmethod
    def _color_label_for_hex(hex_color: str) -> str:
        """Mapping hex -> label palette (fallback Jaune)."""
        try:
            from ...modules.highlighter import COLOR_PALETTES
            inverse = {v: k for k, v in COLOR_PALETTES.items()}
            return inverse.get(hex_color.lower(), "Jaune")
        except Exception:  # noqa: BLE001
            return "Jaune"

    def _on_files_changed(self, files: list[str]) -> None:
        """Handle files changed.

        Audit RES-6 : Executer ne s'active que si TOUTES les
        pre-conditions sont satisfaites (fichiers + au moins 1 mot saisi).
        """
        self.files = files
        self._refresh_run_ready()
        self.log_info(f"{len(files)} fichier(s) sélectionné(s)")

    def _has_required_inputs(self) -> bool:
        """Audit RES-6 : pre-conditions Surlignage.

        Au moins 1 fichier + au moins 1 mot non-vide dans les rangs.
        """
        if not self.files:
            return False
        try:
            for row in self.word_rows:
                word, _color = row.get_data()
                if word and word.strip():
                    return True
        except Exception:
            pass
        return False

    def _refresh_run_ready(self) -> None:
        """Recalcule l'etat du bouton Executer (audit RES-6 + Lot B).

        En plus de basculer l'activation du bouton, on affiche un hint
        explicite dans la zone `DestinationPanel.hint_label` quand des
        pre-conditions manquent -- sinon le testeur croit que les
        fichiers n'ont pas ete pris en compte (T-030..T-033).
        """
        ready = self._has_required_inputs()
        self.set_run_enabled(ready)
        # Hint dynamique : on signale TOUJOURS la condition manquante la
        # plus probable. Files d'abord (cas le plus frequent), puis mot.
        if self.destination_panel is not None:
            if not self.files:
                self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            elif not ready:
                self.destination_panel.set_hint(
                    "⚠ Saisissez au moins un mot à surligner."
                )
            else:
                self.destination_panel.set_hint("")

    def _get_words_and_colors(self) -> list[tuple[str, str]]:
        """Get words and colors from UI."""
        # Flush all pending key events so every row's entry reflects
        # the user's latest input.  Calling on the page rather than
        # each row catches text in BOTH the entry's internal Tk state
        # and the StringVar.
        try:
            self.update_idletasks()
        except Exception:
            pass

        words_colors: list[tuple[str, str]] = []
        for row in self.word_rows:
            word, color = row.get_data()
            if word:
                words_colors.append((word, color))
        return words_colors

    def _run_highlighting(self) -> None:
        """Run highlighting operation.

        v1.0.x: every Tk variable is snapshotted HERE on the UI thread
        before ``start_processing`` spawns the worker -- accessing
        them from the worker is what previously raised
        "main thread is not in main loop".
        """
        if not self.files:
            self.log_warning("Aucun fichier sélectionné")
            return

        # ------ Tk var snapshots (must happen on the UI thread) ----------
        case_sensitive = bool(self.case_sensitive.get())
        whole_word = bool(self.whole_word.get())
        suffix = self.output_suffix.get() or "_highlighted"
        dest_dir = self.destination_panel.get_output_dir() if self.destination_panel is not None else None
        files_snapshot = list(self.files)

        # Audit Lot — snapshots des modes alternatifs
        style = self.annot_style.get() if hasattr(self, "annot_style") else "highlight"
        profile_name = self.builtin_profile.get() if hasattr(self, "builtin_profile") else ""
        ner_mode = bool(self.ner_mode.get()) if hasattr(self, "ner_mode") else False
        named_pattern = self.named_pattern.get().strip() if hasattr(self, "named_pattern") else ""

        # Determine quel mode actif (priorite : named > ner > profile > liste manuelle)
        mode = "manual"
        if named_pattern:
            mode = "named_groups"
        elif ner_mode:
            mode = "ner"
        elif profile_name:
            mode = "profile"

        if mode == "manual":
            words_colors = self._get_words_and_colors()
            if not words_colors:
                self.log_warning("Aucun mot à surligner défini")
                return
            highlight_words: list[HighlightWord] = [
                HighlightWord(
                    word=w,
                    color=c,
                    case_sensitive=case_sensitive,
                    whole_word=whole_word,
                    style=style,
                )
                for w, c in words_colors
            ]
        else:
            highlight_words = []  # ignore en modes alternatifs

        # En mode named_groups : on extrait les couleurs des lignes
        # (1re ligne = 1er groupe nomme dans l'ordre)
        named_colors: dict[str, str] = {}
        if mode == "named_groups":
            words_colors = self._get_words_and_colors()
            import re
            try:
                pat = re.compile(named_pattern)
                group_names = list(pat.groupindex)
            except re.error as e:
                self.log_error(f"Expression régulière invalide : {e}")
                return
            if not group_names:
                self.log_error("Le motif ne contient aucun groupe nommé (?P<nom>...)")
                return
            # Mapping group_name -> color depuis word_rows (par index)
            for i, name in enumerate(group_names):
                if i < len(words_colors):
                    named_colors[name] = words_colors[i][1]
                else:
                    named_colors[name] = "#FFFF00"

        self.start_processing(
            self._execute_highlighting,
            highlight_words=highlight_words,
            files=files_snapshot,
            suffix=suffix,
            output_dir=dest_dir,
            mode=mode,
            profile_name=profile_name,
            named_pattern=named_pattern,
            named_colors=named_colors,
        )

    def _execute_highlighting(
        self,
        highlight_words: list[HighlightWord],
        files: list[str],
        suffix: str,
        output_dir: str | None,
        progress_callback=None,
        is_cancelled=None,
        # Audit Lot — modes alternatifs (defaults retrocompatibles)
        mode: str = "manual",
        profile_name: str = "",
        named_pattern: str = "",
        named_colors: dict[str, str] | None = None,
    ):
        """Execute highlighting in background.

        All inputs are plain Python values -- no Tk vars touched here.

        Args:
            output_dir: snapshot of the user-chosen output dir, or
                ``None`` to write each result next to its source file
                (``Path(input).parent``).
            mode: ``"manual"`` (defaut) | ``"profile"`` | ``"ner"``
                | ``"named_groups"``.
        """
        results = []
        total = len(files)
        named_colors = named_colors or {}

        if total == 0:
            return results

        # En mode manual il faut des highlight_words
        if mode == "manual" and not highlight_words:
            return results

        # Resolution du profil (mode profile)
        profile = None
        if mode == "profile" and profile_name:
            from ...modules.highlight_profiles import builtin_profiles
            profile = builtin_profiles().get(profile_name)

        for i, file_path in enumerate(files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).stem
            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Traitement de {base_name}")

            # Determine output path
            if output_dir:
                output_path = os.path.join(output_dir, f"{base_name}{suffix}.pdf")
            else:
                parent_dir = Path(file_path).parent
                output_path = os.path.join(parent_dir, f"{base_name}{suffix}.pdf")

            # Dispatch selon le mode
            if mode == "profile" and profile is not None:
                result = self.highlighter.highlight_with_profile(
                    file_path, output_path, profile,
                )
                results.append(result)
                continue
            if mode == "ner":
                result = self.highlighter.highlight_with_entities(
                    file_path, output_path,
                )
                results.append(result)
                continue
            if mode == "named_groups":
                result = self.highlighter.highlight_named_groups(
                    file_path, output_path,
                    pattern=named_pattern,
                    group_colors=named_colors,
                )
                results.append(result)
                continue

            # Mode manual standard
            result = self.highlighter.highlight_words(
                file_path,
                output_path,
                highlight_words,
                is_cancelled=is_cancelled,
            )
            results.append(result)

        return results

    def _handle_complete(self, result: TaskResult) -> None:
        """Handle highlighting complete.

        v1.0.x fix: distinguish between "task succeeded but nothing
        was processed" and "task succeeded with results". The previous
        version fired the SUCCESS log unconditionally in the ``else``
        branch which produced "Surlignage terminé" right after an
        actual error.
        """
        if result.status != TaskStatus.COMPLETED:
            # _on_error already logged the exception; just keep the
            # destination_panel label sensible.
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Échec")
            return

        data = getattr(result, "result", None) or []
        if not data:
            # No PDFs were actually processed (e.g. the words list was
            # empty after dedup, or every file was cancelled).
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Aucun fichier traité")
            self.log_warning("Aucun fichier n'a été traité")
            return

        success_results = [r for r in data if r and r.success]
        failures = [r for r in data if r and not r.success]
        total_highlights = sum(getattr(r, "total_highlights", 0) for r in success_results)

        # Failure logs first, before the summary, so the user reads
        # them in chronological order.
        for failure in failures:
            self.log_error(f"Échec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}")

        if success_results:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(
                    100,
                    f"Terminé — {total_highlights} occurrence(s) dans {len(success_results)} fichier(s)",
                )
            self.log_success(
                f"Surlignage terminé : {total_highlights} occurrence(s) dans {len(success_results)} fichier(s)"
            )
        else:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, f"Échec sur {len(failures)} fichier(s)")
            self.log_error(f"Surlignage échoué pour les {len(failures)} fichier(s)")

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []
