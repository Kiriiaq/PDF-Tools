"""
UI smoke tests for PDF Tools Pro v1.0.x.

Covers:
    * Every page constructs cleanly and exposes the expected attributes.
    * Each page wires the shared :class:`DestinationPanel` via
      :meth:`publish_actions` in :meth:`on_show`.
    * No page exposes the per-page run_btn / cancel_btn / progress_bar
      that used to duplicate the shared panel (architectural guard).
    * Sidebar settings + theme dark-only contract.

We don't drive the mainloop -- only the constructors and the
``on_show`` lifecycle are exercised. The shared :func:`ctk_root`
fixture (defined in ``conftest.py``) is reused across modules so
Tkinter's "one root per process" constraint is honoured.
"""

from __future__ import annotations

import pytest


@pytest.fixture()
def root(ctk_root):
    """Alias the session-scoped CTk root under the legacy name."""
    return ctk_root


@pytest.fixture()
def destination_panel(root):
    """Provide a fresh :class:`DestinationPanel` for tests that wire one."""
    from src.ui.components.destination_panel import DestinationPanel

    panel = DestinationPanel(root)
    yield panel
    try:
        panel.destroy()
    except Exception:
        pass


# ---------------------------------------------------------------------
# Page constructors
# ---------------------------------------------------------------------
class TestPageInstantiation:
    """Every concrete page constructs without raising."""

    def test_toolkit_page(self, root):
        from src.ui.pages.toolkit_page import ToolkitPage

        page = ToolkitPage(root)
        assert page is not None
        # Must expose the new image-files state for IMAGES_TO_PDF.
        assert page.image_files == []
        page.destroy()

    def test_extractor_page(self, root):
        from src.ui.pages.extractor_page import ExtractorPage

        page = ExtractorPage(root)
        assert page is not None
        # New visible toggle.
        assert hasattr(page, "extract_annotations")
        assert page.extract_annotations.get() is True
        page.destroy()

    def test_highlighter_page(self, root):
        from src.ui.pages.highlighter_page import HighlighterPage

        page = HighlighterPage(root)
        assert page is not None
        # First row is added on construction so the user can type immediately.
        assert len(page.word_rows) == 1
        page.destroy()

    def test_annotator_page(self, root):
        from src.ui.pages.annotator_page import AnnotatorPage

        page = AnnotatorPage(root)
        assert page is not None
        page.destroy()

    def test_renamer_page(self, root):
        from src.ui.pages.renamer_page import RenamerPage

        page = RenamerPage(root)
        assert page is not None
        page.destroy()

    def test_help_page(self, root):
        from src.ui.pages.help_page import HelpPage

        page = HelpPage(root)
        assert page is not None
        page.destroy()


# ---------------------------------------------------------------------
# Architectural guard: pages must NOT recreate run_btn / cancel_btn /
# progress_bar. The shared DestinationPanel owns them all in v1.0.x.
# ---------------------------------------------------------------------
class TestNoDuplicateActionWidgets:
    """Regression guard for the v1.0.x architecture cleanup."""

    FORBIDDEN_ATTRS = ("run_btn", "cancel_btn", "progress_bar", "progress_label", "progress_frame")

    def _assert_clean(self, page) -> None:
        for attr in self.FORBIDDEN_ATTRS:
            assert not hasattr(page, attr), (
                f"Page {type(page).__name__} re-introduced {attr!r}; "
                "this widget belongs on DestinationPanel since v1.0.x"
            )

    def test_toolkit(self, root):
        from src.ui.pages.toolkit_page import ToolkitPage

        page = ToolkitPage(root)
        self._assert_clean(page)
        page.destroy()

    def test_extractor(self, root):
        from src.ui.pages.extractor_page import ExtractorPage

        page = ExtractorPage(root)
        self._assert_clean(page)
        page.destroy()

    def test_highlighter(self, root):
        from src.ui.pages.highlighter_page import HighlighterPage

        page = HighlighterPage(root)
        self._assert_clean(page)
        page.destroy()

    def test_annotator(self, root):
        from src.ui.pages.annotator_page import AnnotatorPage

        page = AnnotatorPage(root)
        self._assert_clean(page)
        page.destroy()

    def test_renamer(self, root):
        from src.ui.pages.renamer_page import RenamerPage

        page = RenamerPage(root)
        self._assert_clean(page)
        page.destroy()


# ---------------------------------------------------------------------
# Shared destination panel wiring
# ---------------------------------------------------------------------
class TestDestinationPanelWiring:
    """Each page's ``on_show`` publishes 'Exécuter' actions to the shared panel."""

    def _wire(self, page, panel):
        page.set_destination_panel(panel)
        page.on_show()

    @pytest.mark.parametrize(
        "page_cls_path",
        [
            "src.ui.pages.toolkit_page:ToolkitPage",
            "src.ui.pages.extractor_page:ExtractorPage",
            "src.ui.pages.highlighter_page:HighlighterPage",
            "src.ui.pages.annotator_page:AnnotatorPage",
            "src.ui.pages.renamer_page:RenamerPage",
        ],
    )
    def test_publishes_executer_label(self, root, destination_panel, page_cls_path):
        mod_name, cls_name = page_cls_path.split(":")
        mod = __import__(mod_name, fromlist=[cls_name])
        page_cls = getattr(mod, cls_name)

        page = page_cls(root)
        self._wire(page, destination_panel)
        # Every operation page must label its run button "Exécuter".
        assert destination_panel.run_btn.cget("text") == "Exécuter"
        page.destroy()

    def test_help_does_not_bind_destination(self, root, destination_panel):
        """Help page is passive: on_show clears the panel's bindings."""
        from src.ui.pages.help_page import HelpPage

        # Pre-set a sentinel so we can detect that on_show cleared it.
        destination_panel.bind_actions(lambda: None, lambda: None)
        page = HelpPage(root)
        page.set_destination_panel(destination_panel)
        page.on_show()
        # _run_handler should be None after help's on_show
        assert destination_panel._run_handler is None
        assert destination_panel._cancel_handler is None
        page.destroy()


# ---------------------------------------------------------------------
# Highlighter word capture (the regression that motivated the test)
# ---------------------------------------------------------------------
class TestHighlighterWordCapture:
    """Words typed in a row must be captured on first read."""

    def test_first_word_is_captured(self, root):
        from src.ui.pages.highlighter_page import HighlighterPage

        page = HighlighterPage(root)
        row = page.word_rows[0]
        # Insert "test" directly into the entry (simulates a user typing).
        row.word_entry.insert(0, "test")
        words = page._get_words_and_colors()
        # The row must surface "test" without requiring focus-out.
        assert any(w == "test" for w, _ in words)
        page.destroy()

    def test_empty_row_is_filtered_out(self, root):
        from src.ui.pages.highlighter_page import HighlighterPage

        page = HighlighterPage(root)
        # Row 0 is empty; _get_words_and_colors must filter it out.
        assert page._get_words_and_colors() == []
        page.destroy()


# ---------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------
class TestComponents:
    def test_file_list_panel(self, root):
        from src.ui.components.file_list import FileListPanel

        panel = FileListPanel(root)
        assert panel is not None
        assert isinstance(panel.get_files(), list)
        panel.destroy()

    def test_log_panel(self, root):
        from src.ui.components.log_panel import LogPanel

        panel = LogPanel(root)
        assert panel is not None
        panel.destroy()

    def test_workflow_panel(self, root):
        from src.ui.components.workflow import WorkflowPanel, WorkflowStep

        panel = WorkflowPanel(
            root,
            steps=[WorkflowStep("step1", "Step 1"), WorkflowStep("step2", "Step 2")],
        )
        assert panel is not None
        panel.destroy()

    def test_page_reorder_panel(self, root):
        from src.ui.components.page_reorder import PageReorderPanel

        panel = PageReorderPanel(root)
        assert panel.get_page_count() == 0
        assert panel.get_new_order() == []
        panel.destroy()

    def test_destination_panel_has_executer_label(self, root):
        from src.ui.components.destination_panel import DestinationPanel

        panel = DestinationPanel(root)
        assert panel.run_btn.cget("text") == "Exécuter"
        assert panel.cancel_btn.cget("text") == "Annuler"
        panel.destroy()


# ---------------------------------------------------------------------
# Sidebar settings (inlined since v1.0.x)
# ---------------------------------------------------------------------
class TestSidebarSettings:
    def test_settings_inlined(self, root):
        from src.ui.components.sidebar import DEFAULT_SIDEBAR_ITEMS, Sidebar

        sb = Sidebar(root, items=DEFAULT_SIDEBAR_ITEMS)
        # The settings panel exists inline -- exposed via these attrs.
        assert hasattr(sb, "_coe_var")
        assert hasattr(sb, "_workers_var")
        # Default values
        assert sb._workers_var.get() in range(1, 9)
        sb.destroy()

    def test_no_settings_nav_button(self, root):
        from src.ui.components.sidebar import DEFAULT_SIDEBAR_ITEMS, Sidebar

        sb = Sidebar(root, items=DEFAULT_SIDEBAR_ITEMS)
        assert "settings" not in sb.buttons, "Settings was removed as a navigable page"
        sb.destroy()


# ---------------------------------------------------------------------
# Theme is dark-only since v1.0.x
# ---------------------------------------------------------------------
class TestThemeDarkOnly:
    def test_set_mode_is_noop(self):
        from src.ui.theme import ThemeManager

        tm = ThemeManager()
        assert tm.mode == "dark"
        tm.set_mode("light")  # should NOT switch
        assert tm.mode == "dark"

    def test_toggle_is_noop(self):
        from src.ui.theme import ThemeManager

        tm = ThemeManager()
        before = tm.mode
        tm.toggle()
        assert tm.mode == before == "dark"

    def test_light_palette_aliased_to_dark(self):
        from src.ui.theme import DARK_PALETTE, LIGHT_PALETTE

        assert LIGHT_PALETTE is DARK_PALETTE
