"""Audit features page — Audit Lot.

Expose les 33 nouvelles features livrees par la branche
``feat/audit-implementations``, groupees par module dans un
CTkTabview compact.

Cette page joue le role de **"console power-user"** : chaque
operation est exposee avec ses parametres essentiels et un
bouton ``Executer`` qui delegue aux modules metier deja
implementes. Elle complete (sans remplacer) les pages
Toolkit / Extracteur / Surligneur / Renommeur / Annotateur
qui restent les chemins UX principaux.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk

from ..components.options_panel import OptionDefinition
from ..components.workflow import WorkflowStep
from .base_page import BasePage


class AuditFeaturesPage(BasePage):
    """Page exposant les 33 features audit dans un tabview compact."""

    def __init__(self, master, **kwargs) -> None:
        self.selected_file: str | None = None
        self.output_dir: str | None = None
        super().__init__(master, **kwargs)
        self.module_name = "Audit Features"
        self.title = "Audit features"
        self.description = "33 nouvelles operations de l'audit Phase 1-7"

    def on_show(self) -> None:
        super().on_show()
        # Cette page ne s'integre pas dans le run/cancel global :
        # chaque card a son propre bouton Executer.
        self.publish_actions(run_label="(par operation)", on_run=lambda: None, run_enabled=False)
        if self.destination_panel is not None:
            self.destination_panel.set_hint(
                "Selectionnez un PDF puis cliquez 'Executer' dans la carte de votre choix."
            )

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        return []

    def _get_options(self) -> list[OptionDefinition]:
        return []

    def _create_widgets(self) -> None:
        # Selecteur de fichier en haut
        top = ctk.CTkFrame(self.left_panel, fg_color=self.colors.surface, corner_radius=8)
        top.pack(fill="x", pady=(0, 10), padx=4)

        ctk.CTkLabel(
            top,
            text="📄 PDF source :",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left", padx=(12, 6), pady=10)

        self.file_label = ctk.CTkLabel(
            top, text="(aucun)", anchor="w", text_color=self.colors.text_muted
        )
        self.file_label.pack(side="left", fill="x", expand=True, padx=4)

        ctk.CTkButton(
            top, text="📂 Parcourir", width=110, command=self._pick_file
        ).pack(side="right", padx=(6, 6), pady=8)
        ctk.CTkButton(
            top, text="📁 Sortie", width=110, command=self._pick_output_dir
        ).pack(side="right", padx=(6, 0), pady=8)

        # Output dir label
        out_row = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        out_row.pack(fill="x", pady=(0, 10), padx=4)
        ctk.CTkLabel(
            out_row, text="📁 Dossier de sortie :",
            font=ctk.CTkFont(size=12),
        ).pack(side="left", padx=(8, 4))
        self.output_label = ctk.CTkLabel(
            out_row, text="(meme dossier que le source)",
            text_color=self.colors.text_muted,
            anchor="w",
        )
        self.output_label.pack(side="left", fill="x", expand=True)

        # Tabview principal
        self.tabview = ctk.CTkTabview(self.left_panel, anchor="w")
        self.tabview.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        for tab_name in (
            "Conversions",
            "Pages",
            "Filigrane/Meta",
            "Extracteur",
            "Surligneur",
            "Renommeur",
            "Annotations",
        ):
            self.tabview.add(tab_name)

        self._build_conversions_tab(self.tabview.tab("Conversions"))
        self._build_pages_tab(self.tabview.tab("Pages"))
        self._build_watermark_tab(self.tabview.tab("Filigrane/Meta"))
        self._build_extractor_tab(self.tabview.tab("Extracteur"))
        self._build_highlighter_tab(self.tabview.tab("Surligneur"))
        self._build_renamer_tab(self.tabview.tab("Renommeur"))
        self._build_annotator_tab(self.tabview.tab("Annotations"))

        # Console de logs internes
        right = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        right.pack(fill="both", expand=True)
        ctk.CTkLabel(
            right, text="Resultats",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", pady=(0, 6))
        self.console = ctk.CTkTextbox(right, height=600, font=ctk.CTkFont(size=11))
        self.console.pack(fill="both", expand=True)

    # ============================================================
    # Helpers UI
    # ============================================================

    def _pick_file(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("PDF", "*.pdf"), ("Tous", "*.*")],
            title="Selectionner un PDF",
        )
        if path:
            self.selected_file = path
            self.file_label.configure(
                text=Path(path).name, text_color=self.colors.text
            )

    def _pick_output_dir(self) -> None:
        path = filedialog.askdirectory(title="Dossier de sortie")
        if path:
            self.output_dir = path
            self.output_label.configure(
                text=path, text_color=self.colors.text
            )

    def _resolved_output(self, suffix: str, ext: str = ".pdf") -> str | None:
        """Construit un chemin de sortie a partir du source + suffixe."""
        if not self.selected_file:
            messagebox.showerror("Erreur", "Selectionnez d'abord un PDF source.")
            return None
        src = Path(self.selected_file)
        out_dir = Path(self.output_dir) if self.output_dir else src.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        return str(out_dir / f"{src.stem}{suffix}{ext}")

    def _resolved_output_dir(self) -> str | None:
        """Retourne le dossier de sortie utilise pour les splits."""
        if not self.selected_file:
            messagebox.showerror("Erreur", "Selectionnez d'abord un PDF source.")
            return None
        src = Path(self.selected_file)
        out_dir = Path(self.output_dir) if self.output_dir else src.parent / f"{src.stem}_split"
        out_dir.mkdir(parents=True, exist_ok=True)
        return str(out_dir)

    def _log(self, message: str, tag: str = "info") -> None:
        """Ecrit dans la console interne (thread-safe via after)."""
        def _do():
            self.console.insert("end", f"{message}\n")
            self.console.see("end")

        if threading.current_thread() is threading.main_thread():
            _do()
        else:
            self.after(0, _do)

    def _run_async(self, fn: Callable[[], Any], label: str) -> None:
        """Lance une operation dans un thread pour ne pas bloquer l'UI."""
        if not self.selected_file:
            messagebox.showerror("Erreur", "Selectionnez d'abord un PDF source.")
            return
        self._log(f"\n▶ {label}...", "info")

        def runner():
            try:
                result = fn()
                self._log(f"  OK -> {result}", "success")
            except Exception as e:  # noqa: BLE001
                self._log(f"  ECHEC: {e}", "error")
                self.log_warning(f"{label}: {e}")

        threading.Thread(target=runner, daemon=True).start()

    def _make_card(self, parent, title: str, desc: str) -> ctk.CTkFrame:
        """Construit une card visuelle avec titre + description."""
        card = ctk.CTkFrame(parent, fg_color=self.colors.surface, corner_radius=6)
        card.pack(fill="x", pady=4, padx=2)
        ctk.CTkLabel(
            card, text=title,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).pack(fill="x", padx=10, pady=(8, 2))
        ctk.CTkLabel(
            card, text=desc,
            font=ctk.CTkFont(size=11),
            text_color=self.colors.text_muted,
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=10, pady=(0, 6))
        return card

    # ============================================================
    # Tab Conversions (T1-T4)
    # ============================================================

    def _build_conversions_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)

        # T1 OCR
        card = self._make_card(
            scroll, "T1 — OCR", "Rendre cherchable un PDF scanne (Tesseract + Poppler requis)."
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Langues:").pack(side="left")
        self.ocr_lang = ctk.CTkEntry(row, width=120)
        self.ocr_lang.insert(0, "fra+eng")
        self.ocr_lang.pack(side="left", padx=6)
        ctk.CTkLabel(row, text="DPI:").pack(side="left", padx=(8, 0))
        self.ocr_dpi = ctk.CTkEntry(row, width=60)
        self.ocr_dpi.insert(0, "300")
        self.ocr_dpi.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_ocr).pack(side="right")

        # T2 PDF -> Excel
        card = self._make_card(
            scroll, "T2 — PDF → Excel", "Extrait toutes les tables vers un classeur multi-feuilles."
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Strategie:").pack(side="left")
        self.t2_strategy = ctk.CTkOptionMenu(row, values=["auto", "lattice", "stream"], width=120)
        self.t2_strategy.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_pdf_to_excel).pack(side="right")

        # T3 PDF -> Markdown
        card = self._make_card(
            scroll, "T3 — PDF → Markdown", "Conversion structuree via pymupdf4llm."
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        self.t3_images = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row, text="Extraire images", variable=self.t3_images).pack(side="left", padx=4)
        self.t3_chunks = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row, text="Un fichier par page", variable=self.t3_chunks).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_pdf_to_markdown).pack(side="right")

        # T4 PDF/A
        card = self._make_card(
            scroll, "T4 — PDF/A", "Conversion vers PDF/A pour archivage long terme (pikepdf)."
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Niveau:").pack(side="left")
        self.t4_level = ctk.CTkOptionMenu(row, values=["1b", "2b", "2u", "3b"], width=80)
        self.t4_level.set("2b")
        self.t4_level.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_pdfa).pack(side="right")

    def _do_ocr(self):
        out = self._resolved_output("_ocr")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.ocr_pdf(
                self.selected_file, out,
                langs=self.ocr_lang.get(),
                dpi=int(self.ocr_dpi.get() or 300),
            ).message or "OCR effectue",
            "T1 OCR",
        )

    def _do_pdf_to_excel(self):
        out = self._resolved_output("_tables", ".xlsx")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.pdf_to_excel(
                self.selected_file, out, strategy=self.t2_strategy.get()
            ).message or "Extrait",
            "T2 PDF -> Excel",
        )

    def _do_pdf_to_markdown(self):
        out = self._resolved_output("", ".md")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.pdf_to_markdown(
                self.selected_file, out,
                write_images=self.t3_images.get(),
                page_chunks=self.t3_chunks.get(),
            ).message or "MD genere",
            "T3 PDF -> Markdown",
        )

    def _do_pdfa(self):
        out = self._resolved_output(f"_pdfa{self.t4_level.get()}")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.pdf_to_pdfa(
                self.selected_file, out, level=self.t4_level.get()
            ).message or "PDF/A genere",
            f"T4 PDF/A-{self.t4_level.get()}",
        )

    # ============================================================
    # Tab Pages (T8-T11)
    # ============================================================

    def _build_pages_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)

        # T8 Split par signets
        card = self._make_card(
            scroll, "T8 — Split par signets",
            "Decoupe selon le TOC (1 chapitre = 1 PDF).",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Niveau:").pack(side="left")
        self.t8_level = ctk.CTkEntry(row, width=60)
        self.t8_level.insert(0, "1")
        self.t8_level.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_split_bookmarks).pack(side="right")

        # T9 Split par taille
        card = self._make_card(
            scroll, "T9 — Split par taille",
            "Decoupe en parts de taille max (Mo).",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Max Mo:").pack(side="left")
        self.t9_size = ctk.CTkEntry(row, width=80)
        self.t9_size.insert(0, "25")
        self.t9_size.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_split_size).pack(side="right")

        # T10 Split par regex
        card = self._make_card(
            scroll, "T10 — Split par regex",
            "Decoupe a chaque page ou un motif texte apparait.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        self.t10_pattern = ctk.CTkEntry(col, placeholder_text=r"^FACTURE N°(\d+)")
        self.t10_pattern.pack(fill="x", pady=2)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Nom:").pack(side="left")
        self.t10_name = ctk.CTkEntry(row, width=180)
        self.t10_name.insert(0, "{1}")
        self.t10_name.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_split_pattern).pack(side="right")

        # T11 N-up
        card = self._make_card(
            scroll, "T11 — Imposition N-up / Booklet",
            "Plusieurs pages par feuille ou mode livret recto-verso.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="N par feuille:").pack(side="left")
        self.t11_n = ctk.CTkOptionMenu(row, values=["2", "4", "6", "8", "9", "16"], width=80)
        self.t11_n.set("4")
        self.t11_n.pack(side="left", padx=6)
        ctk.CTkButton(row, text="N-up", width=80, command=self._do_nup).pack(side="left", padx=6)
        ctk.CTkButton(row, text="Booklet", width=80, command=self._do_booklet).pack(side="left", padx=6)

    def _do_split_bookmarks(self):
        out_dir = self._resolved_output_dir()
        if not out_dir:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.split_by_bookmarks(
                self.selected_file, out_dir, level=int(self.t8_level.get() or 1)
            ).message or "split done",
            "T8 Split signets",
        )

    def _do_split_size(self):
        out_dir = self._resolved_output_dir()
        if not out_dir:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.split_by_size(
                self.selected_file, out_dir, max_mb=float(self.t9_size.get() or 25)
            ).message or "split done",
            "T9 Split taille",
        )

    def _do_split_pattern(self):
        out_dir = self._resolved_output_dir()
        if not out_dir:
            return
        pattern = self.t10_pattern.get().strip()
        if not pattern:
            messagebox.showerror("Erreur", "Saisissez un pattern regex.")
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.split_by_pattern(
                self.selected_file, out_dir,
                pattern=pattern,
                name_template=self.t10_name.get() or "{1}",
            ).message or "split done",
            "T10 Split pattern",
        )

    def _do_nup(self):
        n = int(self.t11_n.get())
        out = self._resolved_output(f"_nup{n}")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.make_nup(self.selected_file, out, n=n).message or "N-up done",
            f"T11 N-up {n}",
        )

    def _do_booklet(self):
        out = self._resolved_output("_booklet")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.make_booklet(self.selected_file, out).message or "Booklet done",
            "T11 Booklet",
        )

    # ============================================================
    # Tab Filigrane / Meta (T22-T24)
    # ============================================================

    def _build_watermark_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)

        # T22 Filigrane image
        card = self._make_card(
            scroll, "T22 — Filigrane image",
            "Ajoute un logo avec ancrage / rotation / opacite / tile.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row1 = ctk.CTkFrame(col, fg_color="transparent")
        row1.pack(fill="x", pady=2)
        ctk.CTkLabel(row1, text="Image:").pack(side="left")
        self.t22_image = ctk.CTkEntry(row1)
        self.t22_image.pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(row1, text="...", width=40, command=self._pick_image_t22).pack(side="left", padx=2)

        row2 = ctk.CTkFrame(col, fg_color="transparent")
        row2.pack(fill="x", pady=2)
        ctk.CTkLabel(row2, text="Anchor:").pack(side="left")
        self.t22_anchor = ctk.CTkOptionMenu(
            row2,
            values=[
                "top-left", "top-center", "top-right",
                "middle-left", "center", "middle-right",
                "bottom-left", "bottom-center", "bottom-right",
            ],
            width=140,
        )
        self.t22_anchor.set("center")
        self.t22_anchor.pack(side="left", padx=6)
        self.t22_tile = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row2, text="Tile", variable=self.t22_tile).pack(side="left", padx=8)
        ctk.CTkButton(row2, text="Executer", width=100, command=self._do_watermark_image).pack(side="right")

        # T23 Suppression filigrane
        card = self._make_card(
            scroll, "T23 — Suppression filigrane",
            "Mode safe = nos tags PDFToolsPro, mode heuristic = images recurrentes.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Mode:").pack(side="left")
        self.t23_mode = ctk.CTkOptionMenu(row, values=["safe", "heuristic"], width=120)
        self.t23_mode.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_remove_watermark).pack(side="right")

        # T24 XMP
        card = self._make_card(
            scroll, "T24 — XMP metadata",
            "Edition Dublin Core (15 champs) + licences CC.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        for f, ph in (("title", "Titre"), ("creator", "Auteur"), ("subject", "Sujet"), ("rights", "Droits")):
            row = ctk.CTkFrame(col, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=f"{f}:", width=70).pack(side="left")
            entry = ctk.CTkEntry(row, placeholder_text=ph)
            entry.pack(side="left", fill="x", expand=True, padx=4)
            setattr(self, f"t24_{f}", entry)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text="Licence:").pack(side="left")
        self.t24_license = ctk.CTkOptionMenu(
            row,
            values=["", "CC0", "CC-BY", "CC-BY-SA", "CC-BY-NC", "CC-BY-ND", "CC-BY-NC-SA", "CC-BY-NC-ND"],
            width=140,
        )
        self.t24_license.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_set_xmp).pack(side="right")

    def _pick_image_t22(self):
        path = filedialog.askopenfilename(
            filetypes=[("Images", "*.png *.jpg *.jpeg"), ("Tous", "*.*")]
        )
        if path:
            self.t22_image.delete(0, "end")
            self.t22_image.insert(0, path)

    def _do_watermark_image(self):
        image_path = self.t22_image.get().strip()
        if not image_path:
            messagebox.showerror("Erreur", "Selectionnez une image.")
            return
        out = self._resolved_output("_watermarked")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.add_image_watermark(
                self.selected_file, out, image_path,
                anchor=self.t22_anchor.get(),
                tile=self.t22_tile.get(),
            ).message or "watermark done",
            "T22 Filigrane image",
        )

    def _do_remove_watermark(self):
        out = self._resolved_output("_cleaned")
        if not out:
            return
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.remove_watermark(
                self.selected_file, out, mode=self.t23_mode.get()
            ).message or "cleaned",
            "T23 Suppression filigrane",
        )

    def _do_set_xmp(self):
        out = self._resolved_output("_xmp")
        if not out:
            return
        dc_fields = {}
        for f in ("title", "creator", "subject", "rights"):
            entry = getattr(self, f"t24_{f}", None)
            if entry and entry.get().strip():
                dc_fields[f] = entry.get().strip()
        license_val = self.t24_license.get() or None
        from ...modules.toolkit import PDFToolkit

        toolkit = PDFToolkit()
        self._run_async(
            lambda: toolkit.set_xmp_metadata(
                self.selected_file, out, dc_fields=dc_fields, license=license_val
            ).message or "XMP done",
            "T24 XMP",
        )

    # ============================================================
    # Tab Extracteur (E2/E3/E5/E9)
    # ============================================================

    def _build_extractor_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)

        # E2 Markdown
        card = self._make_card(
            scroll, "E2 — Export Markdown",
            "Annotations vers Obsidian / Notion / Standard.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Flavor:").pack(side="left")
        self.e2_flavor = ctk.CTkOptionMenu(row, values=["obsidian", "notion", "standard"], width=120)
        self.e2_flavor.pack(side="left", padx=6)
        self.e2_pdftools_links = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row, text="Liens pdftools://", variable=self.e2_pdftools_links).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_export_markdown).pack(side="right")

        # E9 URI handler
        card = self._make_card(
            scroll, "E9 — Enregistrer handler URI",
            "Active les liens pdftools:// dans Windows (Excel / Markdown).",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkButton(
            row, text="Enregistrer handler", width=200,
            command=self._do_register_uri,
        ).pack(side="left", padx=6)

        # E3 + E5 supplements
        self._add_e3_e5_cards(scroll)

    def _do_export_markdown(self):
        out = self._resolved_output("_annotations", ".md")
        if not out:
            return
        from ...modules.extractor import PDFExtractor

        extractor = PDFExtractor()

        def task():
            result = extractor.extract_annotations(self.selected_file)
            if not result.success:
                return f"echec extraction: {result.error}"
            ok = extractor.export_to_markdown(
                result, out,
                flavor=self.e2_flavor.get(),
                use_pdftools_links=self.e2_pdftools_links.get(),
            )
            return f"{result.annotation_count} annotations -> {out}" if ok else "echec export"

        self._run_async(task, "E2 Export Markdown")

    def _do_register_uri(self):
        from ...modules.extractor import register_uri_handler

        def task():
            ok = register_uri_handler()
            return "Handler URI enregistre" if ok else "Echec (Windows uniquement)"

        self._run_async(task, "E9 URI handler")

    def _add_e3_e5_cards(self, scroll) -> None:
        """E3 + E5 cards appended after E2/E9."""
        # E3 group_by_color
        card = self._make_card(
            scroll, "E3 — Statistiques par couleur",
            "Compte les annotations par categorie (mapping couleur->label).",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkButton(row, text="Analyser", width=120, command=self._do_color_stats).pack(side="right")

        # E5 filtres
        card = self._make_card(
            scroll, "E5 — Filtres d'annotations",
            "Filtre par auteur / type / page / regex avant export Excel.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Auteurs (CSV):").pack(side="left")
        self.e5_authors = ctk.CTkEntry(row, placeholder_text="alice,bob")
        self.e5_authors.pack(side="left", fill="x", expand=True, padx=6)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Regex contenu:").pack(side="left")
        self.e5_regex = ctk.CTkEntry(row, placeholder_text=r"\\bimportant\\b")
        self.e5_regex.pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(col, text="Filtrer + export Excel", command=self._do_filter_export).pack(pady=4)

    def _do_color_stats(self):
        from ...modules.extractor import PDFExtractor

        extractor = PDFExtractor()

        def task():
            result = extractor.extract_annotations(self.selected_file)
            if not result.success:
                return result.error
            groups = PDFExtractor.group_by_color(result.annotations)
            return " | ".join(f"{k}={len(v)}" for k, v in sorted(groups.items()))

        self._run_async(task, "E3 Statistiques couleur")

    def _do_filter_export(self):
        from ...modules.extractor import AnnotationFilter, PDFExtractor

        out = self._resolved_output("_filtered", ".xlsx")
        if not out:
            return
        authors = {a.strip() for a in self.e5_authors.get().split(",") if a.strip()}
        regex = self.e5_regex.get().strip() or None
        flt = AnnotationFilter(
            authors=authors or None,
            content_regex=regex,
        )
        extractor = PDFExtractor()

        def task():
            result = extractor.extract_annotations(self.selected_file)
            if not result.success:
                return result.error
            filtered = result.filter(flt)
            extractor.export_to_excel(filtered, out)
            return f"{filtered.annotation_count}/{result.annotation_count} apres filtre"

        self._run_async(task, "E5 Filtre + Excel")

    # ============================================================
    # Tab Surligneur (H1-H10 — sample uniquement)
    # ============================================================

    def _build_highlighter_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)

        # H1 Profils
        card = self._make_card(
            scroll, "H1 — Profil multi-listes",
            "Choisir un profil builtin (academique / juridique / medical) ou charger un JSON.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        self.h1_profile = ctk.CTkOptionMenu(
            row, values=["academique", "juridique", "medical"], width=140
        )
        self.h1_profile.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_highlight_profile).pack(side="right")

        # H4 NER auto
        card = self._make_card(
            scroll, "H4 — NER automatique",
            "Detecte EMAIL, PHONE, IBAN, DATE, MONEY, PERCENT, URL.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkButton(row, text="Executer", width=120, command=self._do_highlight_ner).pack(side="right")

        # H10 Regex named groups
        card = self._make_card(
            scroll, "H10 — Regex named groups",
            "Chaque groupe nomme dans la regex prend sa propre couleur.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        self.h10_pattern = ctk.CTkEntry(
            col, placeholder_text=r"(?P<date>\d{4}-\d{2}-\d{2}).*?(?P<amount>\d+€)"
        )
        self.h10_pattern.pack(fill="x", pady=2)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Groupes->couleurs (a=#hex,b=#hex):").pack(side="left")
        self.h10_colors = ctk.CTkEntry(row, width=300)
        self.h10_colors.insert(0, "date=#FFFF00,amount=#FF6B6B")
        self.h10_colors.pack(side="left", padx=6, fill="x", expand=True)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_highlight_named).pack(side="right")

        # H2 Import Excel/CSV
        card = self._make_card(
            scroll, "H2 — Surligner depuis Excel/CSV",
            "Importe une liste de mots (colonnes word,color,category,style,...).",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Fichier:").pack(side="left")
        self.h2_file = ctk.CTkEntry(row)
        self.h2_file.pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(row, text="...", width=40, command=self._pick_h2_file).pack(side="left")
        ctk.CTkButton(col, text="Executer", command=self._do_highlight_from_xlsx).pack(pady=4)

        # H3 Fuzzy matching
        card = self._make_card(
            scroll, "H3 — Fuzzy matching (test rapide)",
            "Verifie un mot vs une variante : exact/accents/stem/levenshtein.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        self.h3_word1 = ctk.CTkEntry(row, placeholder_text="Mot 1", width=150)
        self.h3_word1.pack(side="left", padx=2)
        self.h3_word2 = ctk.CTkEntry(row, placeholder_text="Mot 2", width=150)
        self.h3_word2.pack(side="left", padx=2)
        self.h3_mode = ctk.CTkOptionMenu(
            row, values=["exact", "accents", "stem", "levenshtein"], width=120
        )
        self.h3_mode.pack(side="left", padx=2)
        ctk.CTkButton(row, text="Tester", width=80, command=self._do_fuzzy_test).pack(side="left", padx=2)

        # H5 Styles + H6 Comments
        card = self._make_card(
            scroll, "H5+H6 — Mot avec style + commentaire",
            "Surligne un mot precis avec un style et un commentaire popup.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        self.h5_word = ctk.CTkEntry(row, placeholder_text="Mot a marquer")
        self.h5_word.pack(side="left", fill="x", expand=True, padx=2)
        self.h5_style = ctk.CTkOptionMenu(
            row, values=["highlight", "underline", "strikeout", "squiggly"], width=120
        )
        self.h5_style.pack(side="left", padx=2)
        row2 = ctk.CTkFrame(col, fg_color="transparent")
        row2.pack(fill="x", pady=2)
        self.h5_comment = ctk.CTkEntry(row2, placeholder_text="Commentaire {word} {page} (optionnel)")
        self.h5_comment.pack(side="left", fill="x", expand=True, padx=2)
        ctk.CTkButton(row2, text="Executer", width=100, command=self._do_highlight_styled).pack(side="right")

        # H9 Export occurrences (apres highlight)
        card = self._make_card(
            scroll, "H9 — Surligner + exporter occurrences",
            "Surligne un mot et exporte un Excel des occurrences avec contexte.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        self.h9_word = ctk.CTkEntry(col, placeholder_text="Mot a surligner")
        self.h9_word.pack(fill="x", pady=2)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Contexte (chars):").pack(side="left")
        self.h9_context = ctk.CTkEntry(row, width=80)
        self.h9_context.insert(0, "40")
        self.h9_context.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_export_occurrences).pack(side="right")

    def _pick_h2_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Tous", "*.*")]
        )
        if path:
            self.h2_file.delete(0, "end")
            self.h2_file.insert(0, path)

    def _do_highlight_from_xlsx(self):
        path = self.h2_file.get().strip()
        if not path:
            messagebox.showerror("Erreur", "Selectionnez un fichier Excel/CSV.")
            return
        out = self._resolved_output("_h2")
        if not out:
            return
        from ...modules.highlighter import PDFHighlighter, load_words_from_xlsx

        def task():
            words = load_words_from_xlsx(path)
            if not words:
                return "aucun mot charge"
            highlighter = PDFHighlighter()
            result = highlighter.highlight_words(self.selected_file, out, words)
            return f"{result.total_highlights} matches ({len(words)} mots charges)"

        self._run_async(task, "H2 Import Excel/CSV")

    def _do_fuzzy_test(self):
        from ...modules.fuzzy_matching import is_match

        def task():
            w1 = self.h3_word1.get()
            w2 = self.h3_word2.get()
            mode = self.h3_mode.get()
            result = is_match(w1, w2, mode=mode, max_distance=2)
            return f"'{w1}' vs '{w2}' mode={mode} -> {result}"

        self._run_async(task, "H3 Fuzzy test")

    def _do_highlight_styled(self):
        from ...modules.highlighter import HighlightWord, PDFHighlighter

        word = self.h5_word.get().strip()
        if not word:
            messagebox.showerror("Erreur", "Saisissez un mot.")
            return
        out = self._resolved_output("_h5")
        if not out:
            return
        hw = HighlightWord(
            word=word,
            color="#FFFF00",
            style=self.h5_style.get(),
            comment_template=self.h5_comment.get() or None,
        )
        highlighter = PDFHighlighter()
        self._run_async(
            lambda: f"{highlighter.highlight_words(self.selected_file, out, [hw]).total_highlights} matches",
            "H5+H6 Styles + comments",
        )

    def _do_export_occurrences(self):
        from ...modules.highlighter import HighlightWord, PDFHighlighter

        word = self.h9_word.get().strip()
        if not word:
            messagebox.showerror("Erreur", "Saisissez un mot.")
            return
        out_pdf = self._resolved_output("_h9")
        out_xlsx = self._resolved_output("_h9_occurrences", ".xlsx")
        if not out_pdf or not out_xlsx:
            return
        try:
            ctx = int(self.h9_context.get() or 40)
        except ValueError:
            ctx = 40
        hw = HighlightWord(word=word)
        highlighter = PDFHighlighter()

        def task():
            result = highlighter.highlight_words(self.selected_file, out_pdf, [hw])
            highlighter.export_occurrences(result, out_xlsx, context_chars=ctx)
            return f"{result.total_highlights} matches -> {out_xlsx}"

        self._run_async(task, "H9 Export occurrences")

    def _do_highlight_profile(self):
        out = self._resolved_output("_highlighted")
        if not out:
            return
        from ...modules.highlight_profiles import builtin_profiles
        from ...modules.highlighter import PDFHighlighter

        profile = builtin_profiles().get(self.h1_profile.get())
        if not profile or not any(lst.words for lst in profile.lists):
            messagebox.showwarning(
                "Profil vide",
                f"Le profil '{self.h1_profile.get()}' ne contient pas de mots. "
                "Editez-le ou chargez un profil custom.",
            )
            return
        highlighter = PDFHighlighter()
        self._run_async(
            lambda: f"{highlighter.highlight_with_profile(self.selected_file, out, profile).total_highlights} matches",
            f"H1 Profile {self.h1_profile.get()}",
        )

    def _do_highlight_ner(self):
        out = self._resolved_output("_ner")
        if not out:
            return
        from ...modules.highlighter import PDFHighlighter

        highlighter = PDFHighlighter()
        self._run_async(
            lambda: f"{highlighter.highlight_with_entities(self.selected_file, out).total_highlights} entites",
            "H4 NER",
        )

    def _do_highlight_named(self):
        out = self._resolved_output("_named")
        if not out:
            return
        # Parser "a=#hex,b=#hex"
        mapping = {}
        for pair in self.h10_colors.get().split(","):
            if "=" in pair:
                k, v = pair.split("=", 1)
                mapping[k.strip()] = v.strip()
        from ...modules.highlighter import PDFHighlighter

        highlighter = PDFHighlighter()
        self._run_async(
            lambda: f"{highlighter.highlight_named_groups(self.selected_file, out, self.h10_pattern.get(), mapping).total_highlights} matches",
            "H10 Named groups",
        )

    # ============================================================
    # Tab Renommeur (R1/R4/R7/R8/R10)
    # ============================================================

    def _build_renamer_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)
        self._renamer_scroll = scroll  # reference utilisee par _do_rename_tree

        # R1 CrossRef
        card = self._make_card(
            scroll, "R1 — Enrichir via CrossRef",
            "Recupere titre/auteurs/journal canoniques depuis DOI.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Email politeness:").pack(side="left")
        self.r1_email = ctk.CTkEntry(row, width=200)
        self.r1_email.insert(0, "contact@pdftools.app")
        self.r1_email.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_crossref).pack(side="right")

        # R7 Arborescence
        card = self._make_card(
            scroll, "R7 — Range dans arborescence",
            "Template avec / cree des sous-dossiers automatiquement.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        self.r7_template = ctk.CTkEntry(col)
        self.r7_template.insert(0, "{YYYY}/{Jabbr}/{A3etal}_{Tshort}.pdf")
        self.r7_template.pack(fill="x", pady=2)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Mode:").pack(side="left")
        self.r7_mode = ctk.CTkOptionMenu(row, values=["copy", "move"], width=100)
        self.r7_mode.pack(side="left", padx=6)
        self.r7_crossref = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row, text="Enrichir CrossRef", variable=self.r7_crossref).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_rename_tree).pack(side="right")

        # R4 + R8 + R10 supplements
        self._add_renamer_extras()

    def _do_crossref(self):
        from ...modules.renamer import PDFRenamer

        renamer = PDFRenamer()

        def task():
            metadata = renamer.extract_metadata(self.selected_file)
            if not metadata.doi:
                return "Aucun DOI detecte dans le PDF"
            enriched = renamer.enrich_via_crossref(metadata, email=self.r1_email.get())
            return f"DOI={enriched.doi} | titre={enriched.title[:60]} | annee={enriched.year}"

        self._run_async(task, "R1 CrossRef")

    def _do_rename_tree(self):
        out_dir = self.output_dir or str(Path(self.selected_file).parent / "_renamed")
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        from ...modules.renamer import PDFRenamer

        renamer = PDFRenamer()
        self._run_async(
            lambda: renamer.rename_with_tree(
                self.selected_file, out_dir,
                template=self.r7_template.get(),
                mode=self.r7_mode.get(),
                use_crossref=self.r7_crossref.get(),
            ).output_path or "echec",
            "R7 Arborescence",
        )

    def _add_renamer_extras(self) -> None:
        """Cards R4/R8/R10 ajoutees dans _build_renamer_tab."""
        scroll = self._renamer_scroll

        # R4 Templates conditionnels
        card = self._make_card(
            scroll,
            "R4 — Templates conditionnels (test)",
            "Teste un template avec syntaxes {var?sep}, {[var]}, {var|fallback}.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        self.r4_template = ctk.CTkEntry(col)
        self.r4_template.insert(0, "{YYYY?-}{A1?-}{T}")
        self.r4_template.pack(fill="x", pady=2)
        ctk.CTkButton(col, text="Tester sur PDF source", command=self._do_test_template).pack(pady=4)

        # R8 Doublons
        card = self._make_card(
            scroll,
            "R8 — Detection doublons (dossier entier)",
            "Scanne tous les PDFs du dossier de sortie + recommande.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Niveau:").pack(side="left")
        self.r8_level = ctk.CTkOptionMenu(
            row, values=["hash", "doi", "title", "text"], width=120
        )
        self.r8_level.pack(side="left", padx=6)
        ctk.CTkButton(row, text="Scanner", width=100, command=self._do_find_duplicates).pack(side="right")

        # R10 Biblio exports
        card = self._make_card(
            scroll,
            "R10 — Export bibliographique",
            "Genere BibTeX / RIS / CSL-JSON depuis le PDF source.",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkButton(row, text="BibTeX", width=90, command=lambda: self._do_export_biblio("bib")).pack(side="left", padx=2)
        ctk.CTkButton(row, text="RIS", width=90, command=lambda: self._do_export_biblio("ris")).pack(side="left", padx=2)
        ctk.CTkButton(row, text="CSL-JSON", width=90, command=lambda: self._do_export_biblio("json")).pack(side="left", padx=2)

    def _do_test_template(self):
        from ...modules.renamer import PDFRenamer

        renamer = PDFRenamer()

        def task():
            metadata = renamer.extract_metadata(self.selected_file)
            rendered = renamer.build_filename(metadata, self.r4_template.get())
            return f"-> {rendered}"

        self._run_async(task, "R4 Test template")

    def _do_find_duplicates(self):
        from ...modules.renamer import PDFRenamer

        renamer = PDFRenamer()
        # On scanne le dossier du PDF source
        folder = Path(self.selected_file).parent
        pdfs = [str(p) for p in folder.glob("*.pdf")]
        if len(pdfs) < 2:
            messagebox.showinfo("Info", "Au moins 2 PDFs requis dans le dossier source.")
            return

        def task():
            groups = renamer.find_duplicates(pdfs, level=self.r8_level.get())
            if not groups:
                return "Aucun doublon trouve"
            summary = " | ".join(f"groupe de {len(g)}" for g in groups)
            return f"{len(groups)} groupe(s): {summary}"

        self._run_async(task, "R8 Doublons")

    def _do_export_biblio(self, fmt: str):
        from ...modules.renamer import PDFRenamer

        ext_map = {"bib": ".bib", "ris": ".ris", "json": ".json"}
        out = self._resolved_output("", ext_map[fmt])
        if not out:
            return
        renamer = PDFRenamer()

        def task():
            metadata = renamer.extract_metadata(self.selected_file)
            if fmt == "bib":
                ok = renamer.export_bibtex([metadata], out)
            elif fmt == "ris":
                ok = renamer.export_ris([metadata], out)
            else:
                ok = renamer.export_csl_json([metadata], out)
            return f"OK -> {out}" if ok else "echec"

        self._run_async(task, f"R10 {fmt.upper()}")

    # ============================================================
    # Tab Annotations (A4-A8)
    # ============================================================

    def _build_annotator_tab(self, parent: Any) -> None:
        scroll = ctk.CTkScrollableFrame(parent)
        scroll.pack(fill="both", expand=True)

        # A4 Anchored notes
        card = self._make_card(
            scroll, "A4 — Notes ancrees au texte",
            "Cree une note popup sur chaque occurrence d'un mot.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        self.a4_query = ctk.CTkEntry(col, placeholder_text="Mot/phrase a annoter")
        self.a4_query.pack(fill="x", pady=2)
        self.a4_comment = ctk.CTkEntry(col, placeholder_text="Comment template avec {word} {page}")
        self.a4_comment.insert(0, "Note: {word} (p.{page})")
        self.a4_comment.pack(fill="x", pady=2)
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        self.a4_mode = ctk.CTkOptionMenu(row, values=["all", "first_per_page"], width=140)
        self.a4_mode.pack(side="left", padx=6)
        self.a4_regex = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row, text="Regex", variable=self.a4_regex).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_anchored).pack(side="right")

        # A7 Form fill batch
        card = self._make_card(
            scroll, "A7 — Remplissage formulaires (batch)",
            "Un PDF template + un Excel = N PDFs remplis.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Data file:").pack(side="left")
        self.a7_data = ctk.CTkEntry(row)
        self.a7_data.pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(row, text="...", width=40, command=self._pick_data_a7).pack(side="left")
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Nom:").pack(side="left")
        self.a7_name = ctk.CTkEntry(row, width=200)
        self.a7_name.insert(0, "{file_index}.pdf")
        self.a7_name.pack(side="left", padx=6)
        self.a7_flatten = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(row, text="Aplatir", variable=self.a7_flatten).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Executer", width=100, command=self._do_form_fill).pack(side="right")

        # A5 CSV annotations
        card = self._make_card(
            scroll, "A5 — Annotations depuis CSV/Excel",
            "1 ligne = 1 annotation. Voir assets/templates/annotations_template.csv",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row = ctk.CTkFrame(col, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Fichier:").pack(side="left")
        self.a5_file = ctk.CTkEntry(row)
        self.a5_file.pack(side="left", fill="x", expand=True, padx=6)
        ctk.CTkButton(row, text="...", width=40, command=self._pick_a5_file).pack(side="left")
        ctk.CTkButton(col, text="Executer", command=self._do_annotate_from_csv).pack(pady=4)

        # A6 Create form field
        card = self._make_card(
            scroll, "A6 — Creer un champ AcroForm",
            "Ajoute un champ text/checkbox/combo/signature dans le PDF.",
        )
        col = ctk.CTkFrame(card, fg_color="transparent")
        col.pack(fill="x", padx=10, pady=(0, 8))
        row1 = ctk.CTkFrame(col, fg_color="transparent")
        row1.pack(fill="x", pady=2)
        ctk.CTkLabel(row1, text="Page (1-N):").pack(side="left")
        self.a6_page = ctk.CTkEntry(row1, width=60)
        self.a6_page.insert(0, "1")
        self.a6_page.pack(side="left", padx=4)
        ctk.CTkLabel(row1, text="Type:").pack(side="left", padx=(8, 0))
        self.a6_type = ctk.CTkOptionMenu(
            row1, values=["text", "checkbox", "combo", "signature"], width=120
        )
        self.a6_type.pack(side="left", padx=4)
        row2 = ctk.CTkFrame(col, fg_color="transparent")
        row2.pack(fill="x", pady=2)
        ctk.CTkLabel(row2, text="Nom:").pack(side="left")
        self.a6_name = ctk.CTkEntry(row2, width=200)
        self.a6_name.insert(0, "field_1")
        self.a6_name.pack(side="left", padx=4)
        ctk.CTkLabel(row2, text="Rect x,y,w,h:").pack(side="left", padx=(8, 0))
        self.a6_rect = ctk.CTkEntry(row2, width=200)
        self.a6_rect.insert(0, "100,100,200,30")
        self.a6_rect.pack(side="left", padx=4)
        ctk.CTkButton(col, text="Executer", command=self._do_add_form_field).pack(pady=4)

        # A8 Ink demo (saut + lignes droites pre-definies)
        card = self._make_card(
            scroll, "A8 — Ink strokes (demo)",
            "Persiste une trace ink predefinie (capture stylet reste UI canvas).",
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkLabel(row, text="Couleur:").pack(side="left")
        self.a8_color = ctk.CTkEntry(row, width=100)
        self.a8_color.insert(0, "#0000FF")
        self.a8_color.pack(side="left", padx=4)
        ctk.CTkLabel(row, text="Epaisseur:").pack(side="left", padx=(8, 0))
        self.a8_width = ctk.CTkEntry(row, width=60)
        self.a8_width.insert(0, "1.5")
        self.a8_width.pack(side="left", padx=4)
        ctk.CTkButton(row, text="Demo signature", width=140, command=self._do_ink_demo).pack(side="right")

    def _do_anchored(self):
        out = self._resolved_output("_anchored")
        if not out:
            return
        query = self.a4_query.get().strip()
        if not query:
            messagebox.showerror("Erreur", "Saisissez un mot ou regex.")
            return
        from ...modules.annotator import PDFAnnotator

        annotator = PDFAnnotator()
        self._run_async(
            lambda: f"{annotator.add_anchored_notes(self.selected_file, out, query, comment_template=self.a4_comment.get(), use_regex=self.a4_regex.get(), mode=self.a4_mode.get()).annotations_added} notes",
            "A4 Anchored",
        )

    def _pick_data_a7(self):
        path = filedialog.askopenfilename(
            filetypes=[("Excel / CSV", "*.xlsx *.xls *.csv"), ("Tous", "*.*")]
        )
        if path:
            self.a7_data.delete(0, "end")
            self.a7_data.insert(0, path)

    def _do_form_fill(self):
        data_file = self.a7_data.get().strip()
        if not data_file:
            messagebox.showerror("Erreur", "Selectionnez un fichier de donnees.")
            return
        out_dir = self.output_dir or str(Path(self.selected_file).parent / "_filled")
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        from ...modules.annotator import PDFAnnotator

        annotator = PDFAnnotator()
        self._run_async(
            lambda: f"{len(annotator.fill_form_batch(self.selected_file, data_file, out_dir, name_template=self.a7_name.get(), flatten=self.a7_flatten.get()))} PDFs generes",
            "A7 Form fill",
        )

    def _pick_a5_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Excel/CSV", "*.xlsx *.xls *.csv"), ("Tous", "*.*")]
        )
        if path:
            self.a5_file.delete(0, "end")
            self.a5_file.insert(0, path)

    def _do_annotate_from_csv(self):
        path = self.a5_file.get().strip()
        if not path:
            messagebox.showerror("Erreur", "Selectionnez un CSV/Excel.")
            return
        out_dir = self.output_dir or str(Path(self.selected_file).parent / "_annotated")
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        from ...modules.annotator import PDFAnnotator

        annotator = PDFAnnotator()
        self._run_async(
            lambda: f"{sum(r.annotations_added for r in annotator.annotate_from_csv(path, out_dir, default_pdf=self.selected_file))} annotations creees",
            "A5 Annotations CSV",
        )

    def _do_add_form_field(self):
        try:
            page = int(self.a6_page.get()) - 1
            parts = [float(x.strip()) for x in self.a6_rect.get().split(",")]
            if len(parts) != 4:
                raise ValueError("Rect doit etre 'x,y,w,h'")
            x, y, w, h = parts
        except ValueError as e:
            messagebox.showerror("Erreur", f"Parametre invalide: {e}")
            return
        out = self._resolved_output("_form")
        if not out:
            return
        from ...modules.annotator import PDFAnnotator

        annotator = PDFAnnotator()
        self._run_async(
            lambda: "champ cree" if annotator.add_form_field(
                self.selected_file, out, page,
                self.a6_type.get(),
                (x, y, x + w, y + h),
                self.a6_name.get(),
            ) else "echec",
            f"A6 Form field {self.a6_type.get()}",
        )

    def _do_ink_demo(self):
        """Demo : trace une 'signature' bidon en milieu de page 1."""
        out = self._resolved_output("_ink")
        if not out:
            return
        try:
            width = float(self.a8_width.get())
        except ValueError:
            width = 1.5
        color = self.a8_color.get() or "#0000FF"

        # Signature stylisee : 4 points formant un trait + boucle
        strokes = [
            [(100, 200), (150, 195), (200, 210), (250, 200), (300, 215)],
            [(120, 230), (140, 220), (160, 240), (180, 235)],
        ]
        from ...modules.annotator import PDFAnnotator

        annotator = PDFAnnotator()
        self._run_async(
            lambda: "ink ajoute" if annotator.save_ink_strokes(
                self.selected_file, out, 0, strokes, color=color, width=width
            ) else "echec",
            "A8 Ink demo",
        )
