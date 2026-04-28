"""UI pages for PDF Tools Pro."""

from .annotator_page import AnnotatorPage
from .base_page import BasePage
from .extractor_page import ExtractorPage
from .help_page import HelpPage
from .highlighter_page import HighlighterPage
from .renamer_page import RenamerPage
from .settings_page import SettingsPage
from .toolkit_page import ToolkitPage

__all__ = [
    "BasePage",
    "AnnotatorPage",
    "ExtractorPage",
    "HighlighterPage",
    "RenamerPage",
    "ToolkitPage",
    "SettingsPage",
    "HelpPage",
]
