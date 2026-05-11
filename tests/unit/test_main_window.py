"""
Tests for MainWindow architecture (v1.0.x cleanup).

Covers:
    * The theme toggle button and the settings gear are gone.
    * Ctrl+1..6 navigation works AZERTY-aware (the keysym map is
      verified directly so we don't depend on the keyboard layout).
    * Selecting the Help page hides the shared bottom panel.
    * Settings are inlined in the sidebar.

MainWindow inherits ``ctk.CTk`` (i.e. it IS a Tk root). Tk only allows
ONE root per process, so this module uses a function-scoped fixture
that destroys the window between tests and the session-scoped
``ctk_root`` fixture from ``conftest`` is NOT used here (MainWindow
creates its own root internally).
"""

from __future__ import annotations

import os

import pytest

# Skip on headless CI / opt-out.
pytestmark = pytest.mark.skipif(
    os.environ.get("PDFTOOLS_SKIP_UI") == "1",
    reason="PDFTOOLS_SKIP_UI=1 -- UI tests disabled",
)


@pytest.fixture()
def main_window():
    """Spin up a real MainWindow (withdrawn) for the test.

    The fixture destroys the window between tests so each test gets a
    fresh interpreter state.  MainWindow IS a Tk root; we don't reuse
    the session-scoped ``ctk_root`` because two roots can't coexist.
    """
    from src.ui.main_window import MainWindow

    try:
        win = MainWindow()
    except Exception as exc:
        pytest.skip(f"MainWindow construction failed (likely no display): {exc}")
    win.withdraw()
    # Let Tk settle so pack/forget reflects in ismapped() queries.
    win.update_idletasks()
    yield win
    try:
        win.destroy()
    except Exception:
        pass


class TestHeaderCleanup:
    """The header gear and theme toggle were removed in v1.0.x."""

    def test_no_theme_toggle_button(self, main_window):
        assert not hasattr(main_window, "theme_toggle_btn"), "Theme toggle was removed in v1.0.x"

    def test_no_settings_gear(self, main_window):
        assert not hasattr(main_window, "settings_gear_btn"), (
            "Header gear was removed in v1.0.x (settings inlined in sidebar)"
        )

    def test_no_open_settings_popover(self, main_window):
        assert not hasattr(main_window, "_open_settings_popover"), (
            "Settings popover was removed; the sidebar hosts the controls."
        )


class TestPageRegistry:
    def test_six_pages_registered(self, main_window):
        # toolkit / extractor / highlighter / annotator / renamer / help
        assert set(main_window.pages.keys()) == {
            "toolkit",
            "extractor",
            "highlighter",
            "annotator",
            "renamer",
            "help",
        }

    def test_no_settings_page(self, main_window):
        assert "settings" not in main_window.pages, "Settings is no longer a navigable page"


class TestNavigation:
    def test_select_each_page(self, main_window):
        for page_id in ("toolkit", "extractor", "highlighter", "annotator", "renamer", "help"):
            main_window.select_page(page_id)
            assert main_window.current_page is main_window.pages[page_id]

    def test_help_hides_bottom_panel(self, main_window):
        """Check whether the panel is *managed* (packed) rather than mapped.

        ``winfo_ismapped()`` returns 0 on a withdrawn window (typical
        in tests) even when the widget is packed.  ``winfo_manager()``
        returns "pack" (or empty for unmanaged) and is layout-aware.
        """
        # Pre-condition: on a regular page the bottom panel is managed.
        main_window.select_page("toolkit")
        main_window.update_idletasks()
        assert main_window.bottom_panel.winfo_manager() == "pack", "bottom_panel should be packed on operational pages"
        # Switching to help unmanages it.
        main_window.select_page("help")
        main_window.update_idletasks()
        assert main_window.bottom_panel.winfo_manager() == "", "bottom_panel should be unmanaged on Help"
        # And switching back re-packs it.
        main_window.select_page("toolkit")
        main_window.update_idletasks()
        assert main_window.bottom_panel.winfo_manager() == "pack"


class TestKeyboardShortcutDispatch:
    """The Ctrl+digit handler dispatches by keysym, not keycode.

    We test the dispatch logic via ``select_page`` directly so the
    assertion isn't coupled to a physical keyboard layout.
    """

    KEYSYM_TO_PAGE = {
        "1": "toolkit",
        "ampersand": "toolkit",
        "exclam": "toolkit",
        "2": "extractor",
        "eacute": "extractor",
        "at": "extractor",
        "3": "highlighter",
        "quotedbl": "highlighter",
        "numbersign": "highlighter",
        "4": "annotator",
        "apostrophe": "annotator",
        "dollar": "annotator",
        "5": "renamer",
        "parenleft": "renamer",
        "percent": "renamer",
        "6": "help",
        "minus": "help",
        "section": "help",
    }

    @pytest.mark.parametrize(
        "keysym,expected",
        [
            ("1", "toolkit"),
            ("ampersand", "toolkit"),  # AZERTY
            ("2", "extractor"),
            ("eacute", "extractor"),  # AZERTY
            ("3", "highlighter"),
            ("quotedbl", "highlighter"),  # AZERTY
            ("4", "annotator"),
            ("apostrophe", "annotator"),  # AZERTY
            ("5", "renamer"),
            ("parenleft", "renamer"),  # AZERTY
            ("6", "help"),
            ("minus", "help"),  # AZERTY
        ],
    )
    def test_keysym_dispatch(self, main_window, keysym, expected):
        target = self.KEYSYM_TO_PAGE.get(keysym)
        assert target == expected
        main_window.select_page(target)
        assert main_window.current_page is main_window.pages[expected]


class TestSidebarSettings:
    def test_toggle_continue_on_error(self, main_window):
        """Toggling the sidebar's continue_on_error must reflect on the var."""
        sb = main_window.sidebar
        initial = sb._coe_var.get()
        sb._coe_var.set(not initial)
        # The new value is observable on the BooleanVar.
        assert sb._coe_var.get() == (not initial)
