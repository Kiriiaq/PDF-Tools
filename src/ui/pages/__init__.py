"""UI pages for PDF Tools Pro.

``SettingsPage`` retire en Lot E -- la page de Parametres a ete inlinee
dans la sidebar depuis v1.0.x (commit 32d1e8f) et n'etait plus enregistree
dans le router. Le module n'etait ni instancie ni teste ; il etait
neanmoins embarque dans l'EXE PyInstaller. Le test
``test_no_settings_page`` continue de garder qu'aucune page "settings"
n'est exposee dans le registry.
"""

from .annotator_page import AnnotatorPage
from .base_page import BasePage
from .extractor_page import ExtractorPage
from .help_page import HelpPage
from .highlighter_page import HighlighterPage
from .renamer_page import RenamerPage
from .toolkit_page import ToolkitPage

__all__ = [
    "BasePage",
    "AnnotatorPage",
    "ExtractorPage",
    "HighlighterPage",
    "RenamerPage",
    "ToolkitPage",
    "HelpPage",
]
