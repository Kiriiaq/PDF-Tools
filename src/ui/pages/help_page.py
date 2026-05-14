"""
Help page for PDF Tools Pro.

v1.0.x: when this page is shown, MainWindow hides the entire bottom
panel (logs + destination + run/cancel/progress). This page therefore
needs no run binding -- it's a passive documentation surface.
"""

from collections.abc import Callable

import customtkinter as ctk

from ..components.options_panel import OptionDefinition
from ..components.workflow import WorkflowStep
from .base_page import BasePage


class HelpPage(BasePage):
    """Help and documentation page."""

    def __init__(self, master, log_callback: Callable | None = None, **kwargs) -> None:
        """Initialize help page."""
        self.module_name = "Help"
        super().__init__(master, log_callback, **kwargs)
        self.title = "Aide"
        self.description = "Documentation et support"

    def on_show(self) -> None:
        """Help is passive: no run binding required.

        MainWindow.select_page() also hides ``bottom_panel`` (logs +
        destination) so the user sees a clean documentation surface.
        """
        # Intentionally NOT calling publish_actions -- the shared panel
        # is hidden by MainWindow while this page is active.
        if self.destination_panel is not None:
            self.destination_panel.bind_actions(None, None)
        self.log_info("Page d'aide affichée")

    def on_hide(self) -> None:
        """Reset any state on hide (kept minimal)."""
        super().on_hide()

    def _create_widgets(self) -> None:
        """Create help page widgets (full-width single-column layout)."""
        # Hide the default right_panel -- help uses full width.
        self.right_panel.pack_forget()

        # Main scroll container
        scroll_frame = ctk.CTkScrollableFrame(self.left_panel, fg_color="transparent")
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Welcome section
        self._create_section(
            scroll_frame,
            "Bienvenue",
            [
                "PDF Tools Pro est une application complète pour manipuler vos documents PDF.",
                "Cette application unifie plusieurs outils en une seule interface moderne.",
            ],
        )

        # Features section
        features = [
            ("Boîte à outils", "Compression, fusion, division, rotation, conversion et plus."),
            ("Extracteur", "Extrayez toutes les annotations vers un fichier Excel avec captures d'écran."),
            ("Surlignage", "Surlignez automatiquement des mots ou expressions dans vos documents."),
            ("Annotateur", "Ajoutez des annotations, commentaires et notes à vos PDFs."),
            ("Renommeur", "Renommez intelligemment vos PDFs académiques selon leurs métadonnées."),
        ]

        features_frame = ctk.CTkFrame(scroll_frame, fg_color=self.colors.bg_light, corner_radius=10)
        features_frame.pack(fill="x", pady=15)

        title = ctk.CTkLabel(
            features_frame, text="Fonctionnalités", font=("Segoe UI", 18, "bold"), text_color=self.colors.text_primary
        )
        title.pack(anchor="w", padx=20, pady=(15, 10))

        for name, desc in features:
            item_frame = ctk.CTkFrame(features_frame, fg_color="transparent")
            item_frame.pack(fill="x", padx=20, pady=5)

            name_label = ctk.CTkLabel(
                item_frame, text=f"• {name}:", font=("Segoe UI", 13, "bold"), text_color=self.colors.primary
            )
            name_label.pack(anchor="w")

            desc_label = ctk.CTkLabel(
                item_frame, text=f"  {desc}", font=("Segoe UI", 12), text_color=self.colors.text_secondary
            )
            desc_label.pack(anchor="w")

        ctk.CTkFrame(features_frame, height=15, fg_color="transparent").pack()

        # Keyboard shortcuts
        shortcuts = [
            ("Ctrl+1", "Boîte à outils"),
            ("Ctrl+2", "Extracteur"),
            ("Ctrl+3", "Surlignage"),
            ("Ctrl+4", "Annotateur"),
            ("Ctrl+5", "Renommeur"),
            ("Ctrl+6", "Aide"),
            ("Ctrl+O", "Ouvrir des fichiers PDF"),
            ("Ctrl+Q", "Quitter l'application"),
            ("F1", "Afficher l'aide"),
            ("F5", "Actualiser la page courante"),
            ("Échap", "Annuler l'opération en cours"),
        ]

        shortcuts_frame = ctk.CTkFrame(scroll_frame, fg_color=self.colors.bg_light, corner_radius=10)
        shortcuts_frame.pack(fill="x", pady=15)

        title = ctk.CTkLabel(
            shortcuts_frame,
            text="Raccourcis clavier",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors.text_primary,
        )
        title.pack(anchor="w", padx=20, pady=(15, 10))

        for shortcut, action in shortcuts:
            item_frame = ctk.CTkFrame(shortcuts_frame, fg_color="transparent")
            item_frame.pack(fill="x", padx=20, pady=3)

            key_label = ctk.CTkLabel(
                item_frame, text=shortcut, font=("Consolas", 12, "bold"), text_color=self.colors.accent, width=90
            )
            key_label.pack(side="left")

            action_label = ctk.CTkLabel(
                item_frame, text=action, font=("Segoe UI", 12), text_color=self.colors.text_secondary
            )
            action_label.pack(side="left", padx=10)

        ctk.CTkFrame(shortcuts_frame, height=15, fg_color="transparent").pack()

        # Support section
        support_frame = ctk.CTkFrame(scroll_frame, fg_color=self.colors.bg_light, corner_radius=10)
        support_frame.pack(fill="x", pady=15)

        title = ctk.CTkLabel(
            support_frame, text="Support et contact", font=("Segoe UI", 18, "bold"), text_color=self.colors.text_primary
        )
        title.pack(anchor="w", padx=20, pady=(15, 10))

        info_label = ctk.CTkLabel(
            support_frame,
            text="Pour signaler un bug ou suggérer une amélioration,\nveuillez contacter l'équipe de développement.",
            font=("Segoe UI", 12),
            text_color=self.colors.text_secondary,
            justify="left",
        )
        info_label.pack(anchor="w", padx=20, pady=10)

        ctk.CTkFrame(support_frame, height=15, fg_color="transparent").pack()

        # Version info
        version_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        version_frame.pack(fill="x", pady=20)

        version_label = ctk.CTkLabel(
            version_frame,
            text="PDF Tools Pro v1.0.0 | Licence MIT",
            font=("Segoe UI", 11),
            text_color=self.colors.text_muted,
        )
        version_label.pack()

    def _get_workflow_steps(self) -> list[WorkflowStep]:
        """Get workflow steps - not used for help page."""
        return []

    def _get_options(self) -> list[OptionDefinition]:
        """Get options - not used for help page."""
        return []

    def _create_section(self, parent, title: str, paragraphs: list) -> None:
        """Create a text section."""
        frame = ctk.CTkFrame(parent, fg_color=self.colors.bg_light, corner_radius=10)
        frame.pack(fill="x", pady=10)

        title_label = ctk.CTkLabel(
            frame, text=title, font=("Segoe UI", 18, "bold"), text_color=self.colors.text_primary
        )
        title_label.pack(anchor="w", padx=20, pady=(15, 10))

        for para in paragraphs:
            para_label = ctk.CTkLabel(
                frame,
                text=para,
                font=("Segoe UI", 12),
                text_color=self.colors.text_secondary,
                wraplength=700,
                justify="left",
            )
            para_label.pack(anchor="w", padx=20, pady=5)

        ctk.CTkFrame(frame, height=15, fg_color="transparent").pack()
