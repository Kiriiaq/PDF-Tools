"""
UI smoke tests -- each page can be instantiated and destroyed cleanly.

We don't drive the mainloop (that requires an interactive session); we
just exercise the constructors to catch import errors, missing widgets,
and ``__init__`` regressions.
"""
from __future__ import annotations

import os

import pytest

# Skip the whole module on CI / headless without a display
try:
    import customtkinter as ctk

    _root = ctk.CTk()
    _root.withdraw()  # don't pop a window
    _UI_AVAILABLE = True
except Exception as exc:  # noqa: BLE001
    _UI_AVAILABLE = False
    _UI_REASON = f"Tk root unavailable: {exc}"
else:
    _UI_REASON = ""


pytestmark = pytest.mark.skipif(
    not _UI_AVAILABLE or os.environ.get("PDFTOOLS_SKIP_UI") == "1",
    reason=_UI_REASON or "UI smoke disabled by env",
)


# Re-use a single root for the whole module to avoid Tk teardown noise.
@pytest.fixture(scope="module")
def root():
    yield _root
    try:
        _root.destroy()
    except Exception:
        pass


# ---------------------------------------------------------------------
# Page constructors
# ---------------------------------------------------------------------
class TestPageInstantiation:
    def test_toolkit_page(self, root):
        from src.ui.pages.toolkit_page import ToolkitPage
        page = ToolkitPage(root)
        assert page is not None
        page.destroy()

    def test_extractor_page(self, root):
        from src.ui.pages.extractor_page import ExtractorPage
        page = ExtractorPage(root)
        assert page is not None
        page.destroy()

    def test_highlighter_page(self, root):
        from src.ui.pages.highlighter_page import HighlighterPage
        page = HighlighterPage(root)
        assert page is not None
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

    def test_settings_page_archived(self, root):
        """SettingsPage was removed from the live UI in v1.0.x; the
        module still imports and the page constructs (the file is
        kept on disk for rollback / archive). We only verify the
        archive contract -- not that the page is reachable."""
        from src.ui.pages.settings_page import SettingsPage

        page = SettingsPage(root)
        assert page is not None
        page.destroy()

    def test_help_page(self, root):
        from src.ui.pages.help_page import HelpPage
        page = HelpPage(root)
        assert page is not None
        page.destroy()


# ---------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------
class TestComponents:
    def test_file_list_panel(self, root):
        from src.ui.components.file_list import FileListPanel
        panel = FileListPanel(root)
        assert panel is not None
        # Public API
        assert isinstance(panel.get_files(), list)
        panel.destroy()

    def test_log_panel(self, root):
        from src.ui.components.log_panel import LogPanel
        panel = LogPanel(root)
        assert panel is not None
        panel.destroy()

    def test_workflow_panel(self, root):
        from src.ui.components.workflow import WorkflowPanel, WorkflowStep
        panel = WorkflowPanel(root, steps=[
            WorkflowStep("step1", "Step 1"),
            WorkflowStep("step2", "Step 2"),
        ])
        assert panel is not None
        panel.destroy()

    def test_page_reorder_panel(self, root):
        from src.ui.components.page_reorder import PageReorderPanel
        panel = PageReorderPanel(root)
        assert panel.get_page_count() == 0
        assert panel.get_new_order() == []
        panel.destroy()


# ---------------------------------------------------------------------
# MainWindow
# ---------------------------------------------------------------------
class TestMainWindow:
    def test_main_window_constructs(self, root):
        """MainWindow must build all its pages without raising.

        We construct via the class but do not call mainloop().
        """
        # Fresh root since MainWindow inherits CTk
        from src.ui.main_window import MainWindow
        win = MainWindow()
        assert win is not None
        # Must register all 7 pages
        # 6 pages: toolkit/extractor/highlighter/annotator/renamer/help
        # (settings was removed in v1.0.x -- its widgets moved inline)
        assert len(win.pages) >= 6
        win.destroy()
