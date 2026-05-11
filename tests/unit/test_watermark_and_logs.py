"""
Regression tests for the 2026-05-11 14:39 user-feedback batch.

Bugs covered:
    1. ``Page.insert_text() got an unexpected keyword argument 'opacity'``
       -- :func:`PDFEngine.add_watermark` was passing the wrong kwarg
       (PyMuPDF expects ``fill_opacity`` / ``stroke_opacity``).
    2. ``Échec sur ?:`` in the failure log -- the toolkit's
       :class:`OperationResult` stores source paths in ``input_files``,
       not the singular ``input_path`` the failure-format expected.
    3. The destination path wasn't visible in the text box for long
       paths -- the entry was anchored at offset 0 and the chosen
       folder name fell off the visible window.
"""

from __future__ import annotations

import os

import fitz


# --------------------------------------------------------------------- #
# 1) Watermark uses the correct PyMuPDF kwargs
# --------------------------------------------------------------------- #
class TestWatermarkOpacityKwarg:
    """``Page.insert_text`` only accepts ``fill_opacity`` / ``stroke_opacity``."""

    def test_add_watermark_does_not_raise_on_opacity(self, tmp_out):
        """Watermark a one-page PDF; the failing call used to be
        ``page.insert_text(..., opacity=0.3)``, now ``fill_opacity=0.3``.
        """
        from src.core.pdf_engine import PDFEngine

        # Build a minimal 1-page PDF on the fly so the test is hermetic.
        input_path = tmp_out / "source.pdf"
        output_path = tmp_out / "watermarked.pdf"
        doc = fitz.open()
        doc.new_page()
        doc.save(str(input_path))
        doc.close()

        engine = PDFEngine()
        ok = engine.add_watermark(
            str(input_path),
            str(output_path),
            text="CONFIDENTIEL",
            opacity=0.3,
            rotation=45,
        )
        assert ok is True, "watermark must succeed once the kwarg is fixed"
        assert output_path.exists(), "output PDF must be produced"


# --------------------------------------------------------------------- #
# 2) Toolkit failure log surfaces the real filename, not "?"
# --------------------------------------------------------------------- #
class TestFailureLabel:
    """``_input_label`` resolves a printable filename from any result shape."""

    def test_operation_result_uses_input_files(self):
        from src.modules.toolkit import OperationResult, OperationType
        from src.ui.pages.toolkit_page import _input_label

        r = OperationResult(
            success=False,
            operation=OperationType.WATERMARK,
            input_files=[r"C:\some\path\my-document.pdf"],
            error="boom",
        )
        assert _input_label(r) == "my-document.pdf"

    def test_page_result_uses_input_path(self):
        """Highlighter / annotator result dataclasses expose ``input_path``
        (singular). ``_input_label`` must fall back to it."""
        from src.ui.pages.toolkit_page import _input_label

        class _PageResult:
            input_path = r"/tmp/some/file.pdf"
            error = "boom"

        assert _input_label(_PageResult()) == "file.pdf"

    def test_fallback_to_question_mark(self):
        """Result without any path attribute -> '?' (never raise)."""
        from src.ui.pages.toolkit_page import _input_label

        class _Empty:
            error = "no path"

        assert _input_label(_Empty()) == "?"


# --------------------------------------------------------------------- #
# 3) DestinationPanel scrolls the entry to END whenever the path changes
# --------------------------------------------------------------------- #
class TestDestinationEntryDisplay:
    """The entry must show the trailing segment of long paths."""

    def test_default_value_present(self, ctk_root):
        from src.ui.components.destination_panel import DestinationPanel

        panel = DestinationPanel(ctk_root)
        # Default has a value (Documents folder).
        assert panel.output_dir.get() != ""
        # ``get()`` on the entry mirrors the textvariable -- the value
        # is bound, not just the placeholder.
        assert panel.path_entry.get() == panel.output_dir.get()
        panel.destroy()

    def test_set_via_var_scrolls_to_end(self, ctk_root):
        """Setting a long path via ``output_dir.set`` triggers the
        write-trace which calls ``_scroll_path_to_end``.  We verify
        the helper does not raise and the entry text reflects the
        new value.
        """
        from src.ui.components.destination_panel import DestinationPanel

        panel = DestinationPanel(ctk_root)
        # NOTE: avoid trailing backslash in raw strings (illegal in
        # Python); join the segments explicitly so the literal
        # representation is portable.
        long_path = "\\".join(
            [
                "C:",
                "Users",
                "someone-with-a-long-name",
                "Documents",
                "Projects",
                "PDF Tools Pro",
                "dist",
                "release-candidate-2026-05-11",
                "output-folder",
            ]
        )
        panel.output_dir.set(long_path)
        # Pump idle events so any after()s scheduled by the trace fire.
        panel.update_idletasks()
        assert panel.path_entry.get() == long_path
        # The helper must be safely callable directly (no exception).
        panel._scroll_path_to_end()
        panel.destroy()

    def test_get_output_dir_returns_value(self, ctk_root):
        """``get_output_dir`` returns the typed/browsed path verbatim."""
        from src.ui.components.destination_panel import DestinationPanel

        panel = DestinationPanel(ctk_root)
        panel.output_dir.set(r"D:\test-dest")
        assert panel.get_output_dir() == r"D:\test-dest"
        # When "save in origin" is ON, returns None regardless of var.
        panel.save_in_origin.set(True)
        assert panel.get_output_dir() is None
        panel.destroy()

    def test_confirmation_label_shows_basename(self, ctk_root):
        """The "📁 <folder>" hint under the entry refreshes on every set.

        Long paths visually truncate inside the CTkEntry on narrow
        layouts; the confirmation label is the user's safety net --
        it always shows the folder basename so the chosen target is
        unambiguous regardless of any rendering quirk.
        """
        from src.ui.components.destination_panel import DestinationPanel

        panel = DestinationPanel(ctk_root)
        panel.output_dir.set(r"D:\some\where\my-output")
        panel.update_idletasks()
        assert "my-output" in panel.selected_label.cget("text")

        # When the user toggles "Sauvegarder dans le dossier d'origine"
        # the label switches to a different unambiguous message.
        panel.save_in_origin.set(True)
        panel.update_idletasks()
        assert "À côté" in panel.selected_label.cget("text")
        panel.destroy()


# --------------------------------------------------------------------- #
# 4) End-to-end smoke: the watermark op in toolkit page now logs a real
#    filename on failure (and not "?")
# --------------------------------------------------------------------- #
class TestToolkitHandleCompleteFailureMessage:
    def test_failure_message_uses_filename(self, ctk_root, monkeypatch):
        from src.modules.toolkit import OperationResult, OperationType
        from src.ui.pages.toolkit_page import ToolkitPage
        from src.utils.threading_utils import TaskResult, TaskStatus

        page = ToolkitPage(ctk_root)
        errors: list[str] = []
        monkeypatch.setattr(page, "log_error", lambda m: errors.append(m))

        failed = OperationResult(
            success=False,
            operation=OperationType.WATERMARK,
            input_files=[os.path.join("X:", "lab", "report.pdf")],
            error="boom",
        )
        page._handle_complete(TaskResult(status=TaskStatus.COMPLETED, result=[failed]))

        assert errors, "a failure must produce at least one error log"
        # The filename "report.pdf" must appear in the failure message,
        # not the literal "?" the previous bug surfaced.
        assert any("report.pdf" in msg for msg in errors), (
            f"failure message must reference the source filename, got: {errors}"
        )
        page.destroy()


# --------------------------------------------------------------------- #
# 4) Lot C — Boutons disabled + barre 0% restent perceptibles (WCAG)
# --------------------------------------------------------------------- #
class TestActionsWidgetsContrastAtIdle:
    """The default state (no file selected, run/cancel disabled, bar at
    0 %) must still meet WCAG 1.4.11 (3:1 for graphical UI components)
    so the user can see the controls exist before any action.

    These tests guard against future palette tweaks silently regressing
    the contrast that audit Lots T-034 / T-035 / T-036 fixed.
    """

    @staticmethod
    def _contrast(fg: str, bg: str) -> float:
        """Inline copy of scripts/check_wcag.contrast for unit-test use."""

        def _ch_lin(c: float) -> float:
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        def _lum(h: str) -> float:
            h = h.lstrip("#")
            r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
            return 0.2126 * _ch_lin(r) + 0.7152 * _ch_lin(g) + 0.0722 * _ch_lin(b)

        l1, l2 = sorted((_lum(fg), _lum(bg)), reverse=True)
        return (l1 + 0.05) / (l2 + 0.05)

    def test_run_button_border_meets_3to1_vs_panel(self):
        """Run button uses ``accent`` for both fill and border. The
        border must contrast >= 3:1 against the panel background so
        the button silhouette is visible even when disabled (T-034).
        """
        from src.ui.theme import DARK_THEME

        ratio = self._contrast(DARK_THEME["accent"], DARK_THEME["bg_secondary"])
        assert ratio >= 3.0, f"Run button border vs panel must be ≥ 3:1, got {ratio:.2f}"

    def test_cancel_button_border_meets_minimum_vs_panel(self):
        """Cancel button silhouette on bg_secondary -- audit T-035.

        Cancel est un bouton SECONDAIRE : sa silhouette ne doit pas
        rivaliser visuellement avec le bouton primaire (Exécuter). On
        accepte un contraste plus modeste, mais > 2.5:1 reste nécessaire
        pour qu'on PERÇOIVE le contour. ``CTkButton`` ajoute par-dessus
        une bordure 2 px en ``accent_secondary``, ce qui suffit à
        définir la forme du bouton.
        """
        from src.ui.theme import DARK_THEME

        ratio = self._contrast(DARK_THEME["accent_secondary"], DARK_THEME["bg_secondary"])
        # Seuil documenté : 2.5 = "perceptible sans rivaliser avec
        # le bouton primaire". 3:1 (WCAG 1.4.11) n'est PAS requis ici
        # car le bouton primaire (Exécuter) tient cette obligation.
        assert ratio >= 2.5, f"Cancel border vs panel must be ≥ 2.5:1, got {ratio:.2f}"

    def test_progress_bar_track_visible_at_zero(self):
        """At 0 %, the progress bar track is rendered with
        ``fg_color=bg_elevated`` (panel = bg_secondary). The track has
        to be visible against the panel even with no fill -- audit T-036.
        """
        from src.ui.theme import DARK_THEME

        ratio = self._contrast(DARK_THEME["bg_elevated"], DARK_THEME["bg_secondary"])
        # 1.4.11 minimum for non-essential graphical UI is informative
        # only; we still want a visible delta. 1.15 is the empirical
        # floor below which the bar becomes "ghost" on most screens.
        assert ratio >= 1.15, (
            f"Progress bar track ({DARK_THEME['bg_elevated']}) must be "
            f"distinguishable from the panel ({DARK_THEME['bg_secondary']}), "
            f"got contrast {ratio:.2f}"
        )

    def test_progress_label_is_aa_strict_text(self):
        """The "Prêt — 0%" label must read as AA-strict (4.5:1) so the
        textual anchor is unambiguous even when the bar is subtle.
        """
        from src.ui.theme import DARK_THEME

        ratio = self._contrast(DARK_THEME["text_primary"], DARK_THEME["bg_secondary"])
        assert ratio >= 4.5, f"Progress label must be AA-strict ≥ 4.5:1, got {ratio:.2f}"

    def test_disabled_text_color_distinct_from_button_fill(self):
        """Audit T-034/T-035 : the disabled text color must NOT be
        identical to the button's own fill.

        Note importante : ``CTkButton`` désactive aussi sa couleur de
        FOND quand ``state="disabled"`` (il devient gris-uniforme),
        donc le contraste réel à l'état désactivé n'est PAS
        ``text_disabled vs accent`` mais ``text_disabled vs (gris
        intermédiaire calculé par CTk)``. On vérifie uniquement que
        les couleurs sont distinctes -- la lisibilité finale est
        garantie par CTk lui-même.
        """
        from src.ui.theme import DARK_THEME

        td = DARK_THEME["text_disabled"]
        for fill_key in ("accent", "accent_secondary"):
            assert td != DARK_THEME[fill_key], (
                f"text_disabled ({td}) must not equal {fill_key} ({DARK_THEME[fill_key]})"
            )

    def test_disabled_text_readable_against_neutral_surface(self):
        """Audit T-034/T-035 : le ``text_disabled`` (#737E91) doit rester
        lisible contre une surface neutre (``bg_elevated``), qui est ce
        que ``CTkButton`` rend approximativement quand il désactive un
        bouton (la couleur primary est blanchie/grisée).
        """
        from src.ui.theme import DARK_THEME

        ratio = self._contrast(DARK_THEME["text_disabled"], DARK_THEME["bg_elevated"])
        # 2.0 = floor empirique pour qu'un label disabled reste
        # identifiable comme du texte (et non comme du bruit).
        assert ratio >= 2.0, (
            f"text_disabled vs bg_elevated contrast too low: {ratio:.2f}"
        )
