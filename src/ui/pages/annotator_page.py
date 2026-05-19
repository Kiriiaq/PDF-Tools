"""
Annotator page for PDF Tools Pro.
Add annotations to PDFs.
"""

import os
from pathlib import Path

import customtkinter as ctk

from ...modules.annotator import (
    AnnotationStyle,
    AnnotationType,
    PDFAnnotator,
)
from ...utils.threading_utils import TaskResult, TaskStatus
from ..components.options_panel import OptionDefinition
from ..components.workflow import WorkflowStep
from .base_page import BasePage


class AnnotatorPage(BasePage):
    """Page for adding annotations to PDFs."""

    def __init__(self, master, **kwargs) -> None:
        """Initialize annotator page."""
        self.annotator = PDFAnnotator()
        self.files: list[str] = []

        super().__init__(master, **kwargs)
        self.module_name = "Annotator"
        self.title = "Annotateur PDF"

    def on_show(self) -> None:
        """Bind the shared destination panel each time the page is shown."""
        super().on_show()
        self.publish_actions(
            run_label="Exécuter",
            on_run=self._run_annotation,
            run_enabled=bool(getattr(self, "files", [])),
        )
        self.description = "Ajouter des annotations aux PDFs"
        # Lot B : restaure hint coherent avec l'etat.
        self._refresh_run_ready()

    def _create_widgets(self) -> None:
        """Create annotator page widgets."""
        # Left panel: Files
        self.file_panel = self.create_file_list_panel(self.left_panel)
        self.file_panel.pack(fill="both", expand=True, pady=(0, 15))

        # Annotation text panel
        self._create_annotation_panel()

        # Right panel: Options only (run/cancel/progress are on the
        # shared DestinationPanel since v1.0.x).
        self._create_options()

    def _create_annotation_panel(self) -> None:
        """Create annotation text panel."""
        annot_frame = ctk.CTkFrame(
            self.left_panel,
            fg_color=self.colors.bg_medium,
            corner_radius=12,
            border_width=1,
            border_color=self.colors.border,
        )
        annot_frame.pack(fill="x")

        # Header
        header = ctk.CTkFrame(annot_frame, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(
            header, text="Texte de l'annotation", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        ).pack(side="left")

        # Text area
        self.annotation_text = ctk.CTkTextbox(
            annot_frame,
            height=100,
            fg_color=self.colors.bg_light,
            font=("Segoe UI", 12),
            corner_radius=8,
            border_width=1,
            border_color=self.colors.border,
        )
        self.annotation_text.pack(fill="x", padx=12, pady=(0, 12))

        # Placeholder behavior
        self._annot_placeholder = "ex: Confidentiel - Ne pas diffuser\nex: Révision 3 - Approuvé le 01/01/2025"
        self._annot_placeholder_active = True
        self.annotation_text.insert("1.0", self._annot_placeholder)
        self.annotation_text.configure(text_color=self.colors.text_muted)
        self.annotation_text.bind("<FocusIn>", self._on_annot_focus_in)
        self.annotation_text.bind("<FocusOut>", self._on_annot_focus_out)
        # Audit RES-6 : re-evaluer l'etat du bouton Executer a chaque
        # frappe (le texte d'annotation est une pre-condition).
        self.annotation_text.bind("<KeyRelease>", lambda _e: self._refresh_run_ready())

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

        ctk.CTkLabel(
            header, text="Options d'annotation", font=("Segoe UI", 14, "bold"), text_color=self.colors.text_primary
        ).pack(side="left")

        # Options content
        content = ctk.CTkFrame(options_frame, fg_color="transparent")
        content.pack(fill="x", padx=12, pady=(0, 12))

        # Position
        ctk.CTkLabel(content, text="Position", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        pos_frame = ctk.CTkFrame(content, fg_color="transparent")
        pos_frame.pack(fill="x", pady=(0, 2))

        self.pos_x = ctk.IntVar(value=50)
        self.pos_y = ctk.IntVar(value=50)

        ctk.CTkLabel(pos_frame, text="X:", font=("Segoe UI", 11)).pack(side="left")
        ctk.CTkEntry(
            pos_frame,
            textvariable=self.pos_x,
            width=60,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="0-600",
        ).pack(side="left", padx=(4, 12))

        ctk.CTkLabel(pos_frame, text="Y:", font=("Segoe UI", 11)).pack(side="left")
        ctk.CTkEntry(
            pos_frame,
            textvariable=self.pos_y,
            width=60,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="0-800",
        ).pack(side="left", padx=(4, 0))

        ctk.CTkLabel(
            content,
            text="Astuce : X entre 0 et 600, Y entre 0 et 800 (points PDF). "
            "L'origine (0, 0) est en HAUT-GAUCHE.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(0, 6))

        # Lot 3.2 (audit vocal #2) : preview visuelle de la position.
        # Mini-canvas à l'échelle d'une page PDF (200×267 = ratio A4)
        # avec un rectangle rouge qui suit X/Y/font_size en temps réel.
        # Origine PDF (0,0) en haut-gauche → conversion directe vers
        # coordonnées canvas Tk (qui ont aussi (0,0) en haut-gauche).
        preview_label = ctk.CTkLabel(
            content,
            text="Aperçu de la position :",
            font=("Segoe UI", 11),
            text_color=self.colors.text_secondary,
        )
        preview_label.pack(anchor="w", pady=(0, 4))

        import tkinter as _tk

        self._preview_canvas_w = 200
        self._preview_canvas_h = 267  # ratio A4 ~ 600×800 → ÷3
        self._preview_canvas = _tk.Canvas(
            content,
            width=self._preview_canvas_w,
            height=self._preview_canvas_h,
            bg=self.colors.bg_light,
            highlightthickness=1,
            highlightbackground=self.colors.border,
            bd=0,
        )
        self._preview_canvas.pack(anchor="w", pady=(0, 12))

        # Rafraîchir le preview à chaque changement de X / Y / font_size.
        self.pos_x.trace_add("write", lambda *_: self._refresh_position_preview())
        self.pos_y.trace_add("write", lambda *_: self._refresh_position_preview())
        # font_size est créée plus bas -- on connecte sa trace après.

        # Font size
        ctk.CTkLabel(content, text="Taille de police", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        size_frame = ctk.CTkFrame(content, fg_color="transparent")
        size_frame.pack(fill="x", pady=(0, 12))

        self.font_size = ctk.IntVar(value=12)
        ctk.CTkSlider(
            size_frame,
            from_=8,
            to=24,
            variable=self.font_size,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.font_label = ctk.CTkLabel(
            size_frame, text="12pt", font=("Segoe UI", 11), text_color=self.colors.text_secondary, width=40
        )
        self.font_label.pack(side="right")

        self.font_size.trace_add("write", lambda *_: self.font_label.configure(text=f"{self.font_size.get()}pt"))
        # Lot 3.2 : re-render preview à chaque changement de taille de police.
        self.font_size.trace_add("write", lambda *_: self._refresh_position_preview())
        # Premier rendu après que tous les widgets soient créés.
        self.after(0, self._refresh_position_preview)

        # Color
        ctk.CTkLabel(content, text="Couleur", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        color_frame = ctk.CTkFrame(content, fg_color="transparent")
        color_frame.pack(fill="x", pady=(0, 12))

        self.annotation_color = ctk.StringVar(value="#FFFF00")
        self.color_buttons = {}

        # Lot 3.1 (audit vocal #2) : palette élargie 6 → 16 couleurs.
        # Disposée sur 2 lignes de 8, classée par famille (jaunes / oranges /
        # rouges / verts / bleus / violets / neutres) pour repérage rapide.
        colors_palette = [
            # Ligne 1 : couleurs vives "marker"
            "#FFFF00", "#FFA500", "#FF6B6B", "#FF00FF",
            "#00FFFF", "#45B7D1", "#4ECDC4", "#96CEB4",
            # Ligne 2 : couleurs douces "pastel"
            "#FFEAA7", "#FFD3B6", "#FFAAA5", "#FF8B94",
            "#A8E6CF", "#DCEDC1", "#C7CEEA", "#B5B9FF",
        ]
        # Sub-frame pour 2 rangées
        for row_idx in range(2):
            row_frame = ctk.CTkFrame(color_frame, fg_color="transparent")
            row_frame.pack(fill="x", pady=1)
            for col_idx in range(8):
                color = colors_palette[row_idx * 8 + col_idx]
                btn = ctk.CTkButton(
                    row_frame,
                    text="",
                    width=28,
                    height=28,
                    fg_color=color,
                    hover_color=color,
                    corner_radius=4,
                    border_width=3,
                    border_color=color,
                    command=lambda c=color: self._select_color(c),
                )
                btn.pack(side="left", padx=2)
                self.color_buttons[color] = btn

        # Highlight default selection
        self.color_buttons["#FFFF00"].configure(border_color=self.colors.text_primary)

        # Opacity
        ctk.CTkLabel(content, text="Opacité", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        opacity_frame = ctk.CTkFrame(content, fg_color="transparent")
        opacity_frame.pack(fill="x", pady=(0, 12))

        self.opacity = ctk.DoubleVar(value=0.8)
        ctk.CTkSlider(
            opacity_frame,
            from_=0.1,
            to=1.0,
            variable=self.opacity,
            fg_color=self.colors.bg_light,
            progress_color=self.colors.primary,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.opacity_label = ctk.CTkLabel(
            opacity_frame, text="80%", font=("Segoe UI", 11), text_color=self.colors.text_secondary, width=40
        )
        self.opacity_label.pack(side="right")

        self.opacity.trace_add(
            "write", lambda *_: self.opacity_label.configure(text=f"{int(self.opacity.get() * 100)}%")
        )

        # Pages
        ctk.CTkLabel(content, text="Pages", font=("Segoe UI", 12), text_color=self.colors.text_primary).pack(
            anchor="w", pady=(0, 4)
        )

        self.pages = ctk.StringVar(value="1")
        ctk.CTkEntry(
            content,
            textvariable=self.pages,
            fg_color=self.colors.bg_light,
            border_color=self.colors.border,
            text_color=self.colors.text_primary,
            placeholder_text="ex: 1,3,5-10 ou 'all'",
        ).pack(fill="x")

        ctk.CTkLabel(
            content,
            text="Syntaxe : '1', '1,3,5', '1-10', ou 'all' pour toutes",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
        ).pack(anchor="w", pady=(4, 12))

        # Lot 3.3 (audit vocal #2) — options avancées d'annotation
        # =====================================================
        # 1. Famille de police (helv = Helvetica, cour = Courier,
        #    tiro = Times Roman). PyMuPDF accepte ces 3 noms standards
        #    sans embarquer de TTF, donc pas de soucis de polices
        #    manquantes au runtime.
        ctk.CTkLabel(
            content, text="Police", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))
        self.annotation_font = ctk.StringVar(value="Helvetica")
        ctk.CTkSegmentedButton(
            content,
            values=["Helvetica", "Courier", "Times"],
            variable=self.annotation_font,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
        ).pack(fill="x", pady=(0, 12))

        # 2. Rotation du texte (en degrés : 0 / 90 / 180 / 270).
        ctk.CTkLabel(
            content, text="Rotation", font=("Segoe UI", 12), text_color=self.colors.text_primary
        ).pack(anchor="w", pady=(0, 4))
        self.annotation_rotation = ctk.StringVar(value="0")
        ctk.CTkSegmentedButton(
            content,
            values=["0°", "90°", "180°", "270°"],
            variable=self.annotation_rotation,
            fg_color=self.colors.bg_light,
            selected_color=self.colors.primary,
            command=lambda _v: self._refresh_position_preview(),
        ).pack(fill="x", pady=(0, 12))

        # ============================================================
        # Audit Lot — A4 ancrees + A5 CSV + A7 form fill batch
        # ============================================================
        ctk.CTkFrame(content, fg_color=self.colors.border, height=1).pack(fill="x", pady=(8, 12))

        ctk.CTkLabel(
            content, text="Modes par lot (audit)",
            font=("Segoe UI", 12, "bold"),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 8))

        # A4 — Notes ancrees au texte
        ctk.CTkLabel(
            content, text="A4 — Notes ancrées à un mot ou un motif",
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))
        self.anchor_query = ctk.StringVar(value="")
        ctk.CTkEntry(
            content, textvariable=self.anchor_query,
            placeholder_text="Mot ou motif à annoter (ex. : confidentiel)",
        ).pack(fill="x", pady=(0, 4))
        self.anchor_template = ctk.StringVar(value="Note: {word} (p.{page})")
        ctk.CTkEntry(
            content, textvariable=self.anchor_template,
            placeholder_text="Modèle de commentaire avec {word} {page} {date} {user}",
        ).pack(fill="x", pady=(0, 4))
        anchor_row = ctk.CTkFrame(content, fg_color="transparent")
        anchor_row.pack(fill="x", pady=(0, 4))
        self.anchor_regex = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            anchor_row, text="Motif (regex)", variable=self.anchor_regex,
        ).pack(side="left")
        self.anchor_first_only = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            anchor_row, text="1ʳᵉ par page", variable=self.anchor_first_only,
        ).pack(side="left", padx=10)
        ctk.CTkButton(
            content, text="Exécuter A4 (notes ancrées)",
            command=self._run_anchored_notes,
            fg_color=self.colors.surface, hover_color=self.colors.surface_hover,
            border_width=1, border_color=self.colors.border,
        ).pack(fill="x", pady=(4, 12))

        # A5 — Annotations CSV
        ctk.CTkLabel(
            content, text="A5 — Annotations depuis un fichier Excel ou CSV",
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="1 ligne = 1 annotation. Voir le modèle dans assets/templates/annotations_template.csv",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360, justify="left",
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkButton(
            content, text="Importer et appliquer un fichier CSV",
            command=self._run_annotate_from_csv,
            fg_color=self.colors.surface, hover_color=self.colors.surface_hover,
            border_width=1, border_color=self.colors.border,
        ).pack(fill="x", pady=(0, 12))

        # A7 — Form fill batch
        ctk.CTkLabel(
            content, text="A7 — Remplissage de formulaire en masse",
            font=("Segoe UI", 11),
            text_color=self.colors.text_primary,
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(
            content,
            text="Le 1er PDF chargé sert de modèle AcroForm. Le fichier Excel contient 1 ligne par PDF à générer.",
            font=("Segoe UI", 10),
            text_color=self.colors.text_muted,
            wraplength=360, justify="left",
        ).pack(anchor="w", pady=(0, 4))
        ctk.CTkButton(
            content, text="Lancer le remplissage par lot",
            command=self._run_form_fill,
            fg_color=self.colors.surface, hover_color=self.colors.surface_hover,
            border_width=1, border_color=self.colors.border,
        ).pack(fill="x", pady=(0, 4))

    def _run_anchored_notes(self) -> None:
        """A4 — Notes ancrées aux occurrences d'un mot ou motif."""
        if not self.files:
            self.log_warning("Sélectionnez d'abord un ou plusieurs PDF")
            return
        query = self.anchor_query.get().strip()
        if not query:
            self.log_warning("Saisissez un mot ou un motif à annoter")
            return
        template = self.anchor_template.get() or "Note: {word} (p.{page})"
        use_regex = bool(self.anchor_regex.get())
        mode = "first_per_page" if self.anchor_first_only.get() else "all"

        for f in self.files:
            out_path = os.path.join(
                Path(f).parent, f"{Path(f).stem}_anchored.pdf"
            )
            result = self.annotator.add_anchored_notes(
                f, out_path, query=query,
                comment_template=template,
                use_regex=use_regex, mode=mode,
            )
            if result.success:
                self.log_success(
                    f"{Path(f).name} : {result.annotations_added} note(s) ancrée(s) → {out_path}"
                )
            else:
                self.log_error(f"{Path(f).name} : {result.error}")

    def _run_annotate_from_csv(self) -> None:
        """A5 — Charge un fichier Excel ou CSV et applique les annotations."""
        if not self.files:
            self.log_warning("Sélectionnez d'abord un PDF cible")
            return
        from tkinter import filedialog
        csv_path = filedialog.askopenfilename(
            filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Tous", "*.*")],
            title="Sélectionner le fichier d'annotations",
        )
        if not csv_path:
            return
        out_dir = str(Path(self.files[0]).parent)
        results = self.annotator.annotate_from_csv(
            csv_path, out_dir, default_pdf=self.files[0],
        )
        for r in results:
            if r.success:
                self.log_success(f"{Path(r.input_path).name} : {r.annotations_added} annotation(s)")
            else:
                self.log_error(f"{Path(r.input_path).name} : {r.error}")

    def _run_form_fill(self) -> None:
        """A7 — Remplissage de formulaire par lot."""
        if not self.files:
            self.log_warning("Sélectionnez d'abord un PDF modèle AcroForm")
            return
        from tkinter import filedialog
        data_file = filedialog.askopenfilename(
            filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Tous", "*.*")],
            title="Données à injecter (1 ligne = 1 PDF)",
        )
        if not data_file:
            return
        out_dir = filedialog.askdirectory(title="Dossier de sortie")
        if not out_dir:
            return
        results = self.annotator.fill_form_batch(
            self.files[0], data_file, out_dir,
            name_template="{file_index}.pdf",
            flatten=True,
        )
        self.log_success(f"{len(results)} PDF(s) généré(s) dans {out_dir}")

    def _on_annot_focus_in(self, _event=None) -> None:
        """Clear placeholder on focus."""
        if self._annot_placeholder_active:
            self.annotation_text.delete("1.0", "end")
            self.annotation_text.configure(text_color=self.colors.text_primary)
            self._annot_placeholder_active = False
        # Audit RES-6 : etat du run button re-evalue (placeholder vient
        # de disparaitre -- mais le texte est toujours vide).
        self._refresh_run_ready()

    def _on_annot_focus_out(self, _event=None) -> None:
        """Restore placeholder if empty."""
        if not self.annotation_text.get("1.0", "end").strip():
            self.annotation_text.insert("1.0", self._annot_placeholder)
            self.annotation_text.configure(text_color=self.colors.text_muted)
            self._annot_placeholder_active = True
        # Audit RES-6 : etat du run button re-evalue (placeholder a pu
        # etre re-active si le champ est vide).
        self._refresh_run_ready()

    def _select_color(self, color: str) -> None:
        """Select annotation color."""
        for c, btn in self.color_buttons.items():
            btn.configure(border_color=self.colors.text_primary if c == color else c)
        self.annotation_color.set(color)
        # Lot 3.2 : couleur affichée dans le rectangle preview.
        self._refresh_position_preview()

    def _refresh_position_preview(self) -> None:
        """Lot 3.2 (audit vocal #2) — repaint le rectangle d'aperçu.

        Conversion coordonnées PDF (origine haut-gauche, 600×800 pts)
        vers coordonnées canvas Tk (origine haut-gauche, 200×267 px).
        Le facteur est exactement 1/3 (canvas dimensionné A4-like).
        """
        canvas = getattr(self, "_preview_canvas", None)
        if canvas is None:
            return
        try:
            canvas.delete("all")
        except Exception:
            return

        # Lecture safe des Tk vars (peut échouer si elles ne sont pas
        # encore créées dans le ordre d'init).
        try:
            x = int(self.pos_x.get())
            y = int(self.pos_y.get())
            font_pt = int(self.font_size.get())
        except Exception:
            return
        color = self.annotation_color.get() if hasattr(self, "annotation_color") else "#FFFF00"

        # Échelle PDF → canvas (600 pt → 200 px ; 800 pt → 267 px).
        scale_x = self._preview_canvas_w / 600.0
        scale_y = self._preview_canvas_h / 800.0
        cx = x * scale_x
        cy = y * scale_y
        # Largeur estimée = font_pt * 4 (suffisant pour un mot court),
        # hauteur = font_pt. Échelle identique.
        w = (font_pt * 4) * scale_x
        h = font_pt * scale_y * 1.2  # 1.2 = leading typique

        # Clamp dans le canvas pour éviter les rectangles hors-cadre.
        cx = max(0, min(cx, self._preview_canvas_w - 4))
        cy = max(0, min(cy, self._preview_canvas_h - 4))
        x2 = min(cx + max(8, w), self._preview_canvas_w - 1)
        y2 = min(cy + max(6, h), self._preview_canvas_h - 1)

        # Rectangle de l'annotation (couleur de fond légère + bordure).
        canvas.create_rectangle(
            cx, cy, x2, y2,
            fill=color,
            outline=self.colors.text_primary,
            width=1,
        )
        # Petit indicateur "(X,Y)" à proximité du coin haut-gauche.
        canvas.create_text(
            min(cx + 4, self._preview_canvas_w - 30),
            max(cy - 8, 4),
            text=f"({x},{y})",
            fill=self.colors.text_secondary,
            font=("Segoe UI", 7),
            anchor="w",
        )

    def _on_files_changed(self, files: list[str]) -> None:
        """Handle files changed.

        Audit RES-6 : le bouton Executer ne s'active que si TOUTES les
        pre-conditions metier sont satisfaites (fichiers + texte
        d'annotation saisi, non-placeholder).
        """
        self.files = files
        self._refresh_run_ready()
        self.log_info(f"{len(files)} fichier(s) sélectionné(s)")

    def _has_required_inputs(self) -> bool:
        """Audit RES-6 : pre-conditions pour activer Executer.

        Pour Annotateur : au moins 1 fichier ET un texte d'annotation
        non-vide non-placeholder.
        """
        if not self.files:
            return False
        if getattr(self, "_annot_placeholder_active", False):
            return False
        try:
            text = self.annotation_text.get("1.0", "end").strip()
        except Exception:
            return False
        return bool(text)

    def _refresh_run_ready(self) -> None:
        """Recalcule l'etat du bouton Executer (audit RES-6 + Lot B).

        En plus de basculer l'activation du bouton, on affiche un hint
        explicite dans la zone `DestinationPanel.hint_label` quand des
        pre-conditions manquent (cf. T-030..T-033 -- l'utilisateur ne
        savait pas pourquoi Executer restait grise apres ajout des
        fichiers).
        """
        ready = self._has_required_inputs()
        self.set_run_enabled(ready)
        if self.destination_panel is not None:
            if not self.files:
                self.destination_panel.set_hint("⚠ Ajoutez au moins un fichier PDF.")
            elif getattr(self, "_annot_placeholder_active", False) or not ready:
                self.destination_panel.set_hint(
                    "⚠ Saisissez un texte d'annotation."
                )
            else:
                self.destination_panel.set_hint("")

    def _parse_pages(self, pages_str: str) -> list[int]:
        """Parse page string to list."""
        if pages_str.lower() == "all" or not pages_str:
            return []  # Empty means all

        pages = []
        parts = pages_str.replace(" ", "").split(",")

        for part in parts:
            if "-" in part:
                start, end = part.split("-")
                pages.extend(range(int(start) - 1, int(end)))
            else:
                pages.append(int(part) - 1)

        return pages

    def _run_annotation(self) -> None:
        """Run annotation operation.

        v1.0.x: every Tk variable is snapshotted on the UI thread
        BEFORE start_processing spawns the worker. The worker only
        ever sees plain Python primitives.
        """
        if not self.files:
            self.log_warning("Aucun fichier sélectionné")
            return

        # Flush pending key events.
        try:
            self.update_idletasks()
        except Exception:
            pass

        # Pull the text BEFORE the placeholder check so the user typing
        # immediately before clicking Run sees their text captured.
        text = self.annotation_text.get("1.0", "end").strip()
        if not text or self._annot_placeholder_active:
            self.log_warning("Aucun texte d'annotation défini")
            return

        # ------ Tk var snapshots --------------------------------------
        style = AnnotationStyle(
            color=self.annotation_color.get(),
            opacity=float(self.opacity.get()),
            font_size=int(self.font_size.get()),
        )
        x = int(self.pos_x.get())
        y = int(self.pos_y.get())
        requested_pages = self._parse_pages(self.pages.get())
        pages_arg = requested_pages if requested_pages else None
        dest_dir = self.destination_panel.get_output_dir() if self.destination_panel is not None else None
        files_snapshot = list(self.files)

        self.start_processing(
            self._execute_annotation,
            text=text,
            x=x,
            y=y,
            pages_arg=pages_arg,
            style=style,
            files=files_snapshot,
            output_dir=dest_dir,
        )

    def _execute_annotation(
        self,
        text: str,
        x: int,
        y: int,
        pages_arg: list[int] | None,
        style: AnnotationStyle,
        files: list[str],
        output_dir: str | None,
        progress_callback=None,
        is_cancelled=None,
    ):
        """Execute annotation in background.

        All inputs are plain Python values (no Tk vars).
        """
        results = []
        total = len(files)

        for i, file_path in enumerate(files):
            if is_cancelled and is_cancelled():
                break

            base_name = Path(file_path).stem
            if progress_callback:
                progress_callback((i + 1) / total * 100, f"Annotation de {base_name}")

            # Per-file output path: explicit dest_dir, else next to source.
            if output_dir:
                output_path = os.path.join(output_dir, f"{base_name}_annotated.pdf")
            else:
                parent_dir = Path(file_path).parent
                output_path = os.path.join(parent_dir, f"{base_name}_annotated.pdf")

            result = self.annotator.add_annotation_to_pages(
                input_path=file_path,
                output_path=output_path,
                text=text,
                x=x,
                y=y,
                pages=pages_arg,
                annotation_type=AnnotationType.TEXT,
                style=style,
                progress_callback=None,
                is_cancelled=is_cancelled,
            )
            results.append(result)

        return results

    def _handle_complete(self, result: TaskResult) -> None:
        """Handle annotation complete (success / failure parity)."""
        if result.status != TaskStatus.COMPLETED:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Échec")
            return

        data = getattr(result, "result", None) or []
        if not data:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, "Aucun fichier traité")
            self.log_warning("Aucun fichier n'a été traité")
            return

        success_results = [r for r in data if r and r.success]
        failures = [r for r in data if r and not r.success]
        total_annotations = sum(getattr(r, "annotations_added", 0) for r in success_results)

        for failure in failures:
            self.log_error(f"Échec sur {Path(failure.input_path).name}: {failure.error or 'erreur inconnue'}")

        if success_results:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(
                    100,
                    f"Terminé — {len(success_results)} fichier(s), {total_annotations} annotation(s)",
                )
            self.log_success(
                f"Annotation terminée : {len(success_results)} fichier(s), {total_annotations} annotation(s)"
            )
        else:
            if self.destination_panel is not None:
                self.destination_panel.set_progress(0, f"Échec sur {len(failures)} fichier(s)")
            self.log_error(f"Annotation échouée pour les {len(failures)} fichier(s)")

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options."""
        return []
