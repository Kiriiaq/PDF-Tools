"""Genere test/matrice_tests.xlsx pour la qualification PDF Tools Pro.

Conforme au prompt 'Qualification d'outil a IHM' Company :
    - 8 categories (IHM / Parametres / Entrees / Sorties / Cas limites
      / Performance / Robustesse / Regression)
    - Colonnes : ID_Test, Categorie, Exigence liee, Fonctionnalite,
      Description, Pre-requis, Donnees entree, Resultat attendu,
      Resultat obtenu, Statut, Severite, Testeur, Date, Commentaires
    - Feuille Synthese avec formules de taux OK/NOK/NA par categorie
    - IDs sequentiels T-001 a T-NNN
"""

from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

OUT_PATH = Path(__file__).resolve().parents[1] / "matrice_tests.xlsx"

HEADERS = [
    "ID_Test",
    "Categorie",
    "Exigence",
    "Fonctionnalite",
    "Description",
    "Pre-requis",
    "Donnees entree",
    "Resultat attendu",
    "Resultat obtenu",
    "Statut",
    "Severite",
    "Testeur",
    "Date",
    "Commentaires",
]

CATEGORIES = [
    "IHM",
    "Parametres",
    "Entrees",
    "Sorties",
    "Cas limites",
    "Performance",
    "Robustesse",
    "Regression",
]

SEVERITES = ["Bloquant", "Majeur", "Mineur", "Cosmetique"]

# ============================================================
# Definition des 220 tests
# ============================================================
# Format : (categorie, exigence, fonctionnalite, description,
#           prerequis, donnees, resultat, severite)


def _ihm_tests() -> list[tuple]:
    """Catégorie IHM (~50 tests)."""
    tests = [
        # Sidebar et navigation (10)
        ("IHM", "REQ-UI-01", "Sidebar", "Affiche les 5 items navigables + Help", "App lancee", "-",
         "6 boutons visibles : Toolkit, Extracteur, Surligneur, Annotateur, Renommeur, Help", "Bloquant"),
        ("IHM", "REQ-UI-02", "Sidebar", "Tooltips au survol", "App lancee", "Survol 5 items",
         "Tooltip affichee avec description", "Mineur"),
        ("IHM", "REQ-UI-03", "Navigation Ctrl+1", "Charge Toolkit", "App lancee", "Ctrl+1",
         "Page Toolkit affichee", "Bloquant"),
        ("IHM", "REQ-UI-04", "Navigation Ctrl+2", "Charge Extracteur", "App lancee", "Ctrl+2",
         "Page Extracteur affichee", "Bloquant"),
        ("IHM", "REQ-UI-05", "Navigation Ctrl+3", "Charge Surligneur", "App lancee", "Ctrl+3",
         "Page Surligneur affichee", "Bloquant"),
        ("IHM", "REQ-UI-06", "Navigation Ctrl+4", "Charge Annotateur", "App lancee", "Ctrl+4",
         "Page Annotateur affichee", "Bloquant"),
        ("IHM", "REQ-UI-07", "Navigation Ctrl+5", "Charge Renommeur", "App lancee", "Ctrl+5",
         "Page Renommeur affichee", "Bloquant"),
        ("IHM", "REQ-UI-08", "Navigation Ctrl+6", "Charge Aide", "App lancee", "Ctrl+6",
         "Page Help affichee", "Majeur"),
        ("IHM", "REQ-UI-09", "Navigation clic", "Clic item sidebar fonctionne", "App lancee",
         "Clic 5 items", "Page correspondante", "Bloquant"),
        ("IHM", "REQ-UI-10", "Navigation F5", "Refresh page courante", "Page chargee", "F5",
         "Page refresh sans crash", "Mineur"),

        # FileSelectorPanel (8)
        ("IHM", "REQ-UI-11", "FileSelector Add", "Bouton Ajouter ouvre filedialog", "Toolkit", "Clic Ajouter",
         "filedialog s'ouvre filtrant *.pdf", "Bloquant"),
        ("IHM", "REQ-UI-12", "FileSelector Remove", "Bouton Supprimer retire selection", "1 PDF charge", "Selection + Supprimer",
         "Listbox -1 item", "Majeur"),
        ("IHM", "REQ-UI-13", "FileSelector Clear", "Bouton Vider efface tout", "3 PDFs charges", "Clic Vider",
         "Listbox vide", "Majeur"),
        ("IHM", "REQ-UI-14", "FileSelector DnD", "Drag-drop ajoute fichier", "Toolkit", "Drop 1 PDF",
         "Listbox +1 item", "Majeur"),
        ("IHM", "REQ-UI-15", "FileSelector DnD multi", "Drag-drop multi-fichiers", "Toolkit", "Drop 3 PDFs",
         "Listbox +3 items", "Majeur"),
        ("IHM", "REQ-UI-16", "FileSelector Filtre", "filedialog filtre extension", "Toolkit", "Ajouter -> sel .txt",
         "Fichier rejete ou ignore", "Majeur"),
        ("IHM", "REQ-UI-17", "FileSelector Tri", "Ordre de listbox preserve", "5 PDFs charges", "Verif ordre",
         "Ordre selection respecte", "Mineur"),
        ("IHM", "REQ-UI-18", "FileSelector Doublons", "Pas de doublons silencieux", "1 PDF charge", "Ajouter le meme",
         "Soit refus, soit warning visible", "Mineur"),

        # DestinationPanel (6)
        ("IHM", "REQ-UI-19", "DestPanel Browse", "Bouton Parcourir ouvre filedialog", "Page chargee", "Clic Parcourir",
         "filedialog dossier s'ouvre", "Bloquant"),
        ("IHM", "REQ-UI-20", "DestPanel Default", "Defaut = Desktop ou parent du source", "Toolkit", "Aucun choix manuel",
         "Champ pre-rempli", "Majeur"),
        ("IHM", "REQ-UI-21", "DestPanel Execute disabled", "Bouton Executer grise sans fichier", "Page chargee", "Aucun fichier",
         "btn Executer disabled", "Bloquant"),
        ("IHM", "REQ-UI-22", "DestPanel Execute enabled", "Bouton Executer actif avec fichier+op", "1 PDF + op selectionnee", "-",
         "btn Executer enabled", "Bloquant"),
        ("IHM", "REQ-UI-23", "DestPanel Cancel", "Bouton Annuler stoppe le worker", "Operation en cours", "Clic Annuler",
         "Worker s'arrete <3s + log", "Bloquant"),
        ("IHM", "REQ-UI-24", "DestPanel Progress", "ProgressBar progresse pendant op", "Operation en cours", "-",
         "Progress 0 -> 100% sans saccade", "Majeur"),

        # LogPanel (4)
        ("IHM", "REQ-UI-25", "LogPanel Levels", "Couleurs differentes par niveau", "Op echouee", "-",
         "info=blanc, warning=orange, error=rouge, success=vert", "Mineur"),
        ("IHM", "REQ-UI-26", "LogPanel Clear", "Bouton Effacer vide les logs", "Logs presents", "Clic Effacer",
         "Logs vides", "Mineur"),
        ("IHM", "REQ-UI-27", "LogPanel Export", "Export texte des logs", "Logs presents", "Clic Exporter",
         "filedialog save + .txt produit", "Mineur"),
        ("IHM", "REQ-UI-28", "LogPanel Scroll", "Auto-scroll vers bas", "Logs nombreux", "-",
         "Derniere ligne visible", "Cosmetique"),

        # Toolkit specifics (12)
        ("IHM", "REQ-UI-29", "Toolkit Tabs", "5 onglets de categories", "Toolkit", "-",
         "Organiser, Optimiser, Convertir, Extraire, Securiser", "Bloquant"),
        ("IHM", "REQ-UI-30", "Toolkit Ops Total", "33 boutons operations au total", "Toolkit", "Comptage",
         "33 boutons (22 v1.0 + 11 audit)", "Majeur"),
        ("IHM", "REQ-UI-31", "Toolkit Op Selection", "Clic op active la zone options", "Toolkit", "Clic compress",
         "Options compress visibles", "Bloquant"),
        ("IHM", "REQ-UI-32", "Toolkit Op Switch", "Switch entre 2 ops re-rend options", "Toolkit", "compress -> rotate",
         "Options rotate visibles, anciennes detruites", "Majeur"),
        ("IHM", "REQ-UI-33", "Toolkit Title", "Titre op visible apres selection", "Toolkit", "Clic compress",
         "'Compresser PDF' affiche", "Mineur"),
        ("IHM", "REQ-UI-34", "Toolkit Desc", "Description op visible", "Toolkit", "Clic compress",
         "Texte descriptif affiche", "Mineur"),
        ("IHM", "REQ-UI-35", "Toolkit Org Ops", "11 ops Organiser", "Toolkit/Organiser", "Comptage",
         "merge, split, split_*, nup, booklet, reorder, extract_pages, remove_pages, rotate", "Majeur"),
        ("IHM", "REQ-UI-36", "Toolkit Opt Ops", "4 ops Optimiser", "Toolkit/Optimiser", "Comptage",
         "compress, ocr, repair, pdf_info", "Majeur"),
        ("IHM", "REQ-UI-37", "Toolkit Conv Ops", "9 ops Convertir", "Toolkit/Convertir", "Comptage",
         "pdf_to_*, *_to_pdf (9)", "Majeur"),
        ("IHM", "REQ-UI-38", "Toolkit Ext Ops", "3 ops Extraire", "Toolkit/Extraire", "Comptage",
         "extract_images, extract_text, extract_forms", "Majeur"),
        ("IHM", "REQ-UI-39", "Toolkit Sec Ops", "7 ops Securiser", "Toolkit/Securiser", "Comptage",
         "protect, unlock, watermark, watermark_image, watermark_remove, metadata, xmp_metadata", "Majeur"),
        ("IHM", "REQ-UI-40", "Toolkit Tooltip", "Tooltips au survol des boutons", "Toolkit", "Survol",
         "Tooltip avec description courte", "Mineur"),

        # Extracteur (3)
        ("IHM", "REQ-UI-41", "Extracteur Format radio", "4 formats radio (xlsx/csv/json/markdown)", "Extracteur", "-",
         "4 radio buttons", "Majeur"),
        ("IHM", "REQ-UI-42", "Extracteur MD subframe", "Sous-panneau MD visible si format=markdown", "Extracteur", "format=markdown",
         "Panneau flavor+links visible", "Majeur"),
        ("IHM", "REQ-UI-43", "Extracteur Filtres", "Panneau Filtres avec 2 entries", "Extracteur", "-",
         "Authors + Regex entries", "Majeur"),

        # Surligneur (3)
        ("IHM", "REQ-UI-44", "Surligneur Add row", "Bouton + ajoute une ligne", "Surligneur", "Clic +",
         "Nouvelle ligne mot+couleur", "Majeur"),
        ("IHM", "REQ-UI-45", "Surligneur Remove row", "Bouton - retire une ligne", "2 lignes presentes", "Clic - sur ligne",
         "Ligne supprimee", "Majeur"),
        ("IHM", "REQ-UI-46", "Surligneur 4 modes", "4 modes priorise selon remplissage", "Surligneur", "-",
         "manual / profile / NER / named_groups", "Bloquant"),

        # Annotateur (2)
        ("IHM", "REQ-UI-47", "Annotateur Sections audit", "3 sections batch audit visibles", "Annotateur", "-",
         "A4, A5, A7 visibles", "Majeur"),
        ("IHM", "REQ-UI-48", "Annotateur Type combo", "ComboBox 4 types", "Annotateur", "-",
         "text/freetext/highlight/stamp", "Majeur"),

        # Renommeur (2)
        ("IHM", "REQ-UI-49", "Renommeur Preview", "Treeview preview before/after", "Renommeur + 1 PDF", "Saisie template",
         "Tableau visible : original | propose", "Bloquant"),
        ("IHM", "REQ-UI-50", "Renommeur 3 boutons biblio", "BibTeX/RIS/CSL-JSON visibles", "Renommeur", "-",
         "3 boutons exports biblio", "Majeur"),
    ]
    return tests


def _params_tests() -> list[tuple]:
    """Catégorie Paramètres (~40 tests)."""
    tests = [
        # Compress (4)
        ("Parametres", "REQ-PRM-01", "Compress level Faible", "Niveau Faible donne sortie compressee",
         "Toolkit/compress", "Faible + input_nominal.pdf", "Sortie <= input -10%", "Majeur"),
        ("Parametres", "REQ-PRM-02", "Compress level Moyen", "Niveau Moyen", "Toolkit/compress",
         "Moyen + input_nominal.pdf", "Sortie <= input -30%", "Majeur"),
        ("Parametres", "REQ-PRM-03", "Compress level Fort", "Niveau Fort", "Toolkit/compress",
         "Fort + input_nominal.pdf", "Sortie <= input -50%", "Majeur"),
        ("Parametres", "REQ-PRM-04", "Compress image quality", "Slider qualite 10-100", "Toolkit/compress",
         "image_quality=50", "Pas de crash, ratio respecte", "Mineur"),

        # OCR T1 (3)
        ("Parametres", "REQ-PRM-05", "OCR langs default", "fra+eng par defaut", "Toolkit/ocr",
         "default + input_scanned.pdf", "PDF cherchable", "Majeur"),
        ("Parametres", "REQ-PRM-06", "OCR langs custom", "fra seul accepte", "Toolkit/ocr",
         "fra + input_scanned.pdf", "PDF cherchable francais", "Mineur"),
        ("Parametres", "REQ-PRM-07", "OCR DPI", "300 DPI fonctionne", "Toolkit/ocr",
         "DPI=300", "Texte extractible avec accuracy >=85%", "Majeur"),

        # PDF -> Excel T2 (3)
        ("Parametres", "REQ-PRM-08", "Table strategy auto", "Strategy=auto", "Toolkit/pdf_to_excel",
         "auto + input_tables.pdf", "xlsx avec onglets tables", "Majeur"),
        ("Parametres", "REQ-PRM-09", "Table strategy lattice", "Strategy=lattice", "Toolkit/pdf_to_excel",
         "lattice + input_tables.pdf", "xlsx genere", "Majeur"),
        ("Parametres", "REQ-PRM-10", "Table strategy stream", "Strategy=stream", "Toolkit/pdf_to_excel",
         "stream + input_tables.pdf", "xlsx genere", "Mineur"),

        # PDF -> Markdown T3 (2)
        ("Parametres", "REQ-PRM-11", "Markdown plain", "Sans images sans chunks", "Toolkit/pdf_to_markdown",
         "default + input_nominal.pdf", "1 fichier .md", "Majeur"),
        ("Parametres", "REQ-PRM-12", "Markdown chunks", "page_chunks=True", "Toolkit/pdf_to_markdown",
         "page_chunks ON", "N fichiers .md (1/page)", "Mineur"),

        # PDF/A T4 (4)
        ("Parametres", "REQ-PRM-13", "PDF/A 1b", "Conformite 1b", "Toolkit/pdf_to_pdfa",
         "level=1b + nominal", "XMP avec pdfaid:part=1", "Majeur"),
        ("Parametres", "REQ-PRM-14", "PDF/A 2b", "Conformite 2b (default)", "Toolkit/pdf_to_pdfa",
         "level=2b", "XMP pdfaid:part=2", "Majeur"),
        ("Parametres", "REQ-PRM-15", "PDF/A 2u", "Conformite 2u", "Toolkit/pdf_to_pdfa",
         "level=2u", "XMP pdfaid:part=2u", "Mineur"),
        ("Parametres", "REQ-PRM-16", "PDF/A 3b", "Conformite 3b (pieces jointes)", "Toolkit/pdf_to_pdfa",
         "level=3b", "XMP pdfaid:part=3", "Mineur"),

        # Splits T8/T9/T10 (4)
        ("Parametres", "REQ-PRM-17", "Split bookmarks lvl1", "Niveau 1 par defaut", "Toolkit/split_by_bookmarks",
         "input_with_toc.pdf", "1 PDF par section niveau 1", "Majeur"),
        ("Parametres", "REQ-PRM-18", "Split bookmarks lvl2", "Niveau 2", "Toolkit/split_by_bookmarks",
         "lvl=2", "PDFs sub-sections", "Mineur"),
        ("Parametres", "REQ-PRM-19", "Split size 25Mo", "Default 25 Mo", "Toolkit/split_by_size",
         "input_volumineux.pdf", "Parts ≤25 Mo", "Majeur"),
        ("Parametres", "REQ-PRM-20", "Split pattern regex", "Pattern simple", "Toolkit/split_by_pattern",
         "Pattern=^Chapitre + nominal", "1 PDF par chapitre", "Majeur"),

        # N-up/Booklet T11 (3)
        ("Parametres", "REQ-PRM-21", "N-up 4 pages", "n=4", "Toolkit/nup_imposition",
         "n=4 + nominal 16p", "4 feuilles 4-up", "Majeur"),
        ("Parametres", "REQ-PRM-22", "N-up 16 pages", "n=16", "Toolkit/nup_imposition",
         "n=16", "1 feuille 16-up", "Mineur"),
        ("Parametres", "REQ-PRM-23", "Booklet a4", "Format A4", "Toolkit/booklet",
         "paper=a4 + 8p", "PDF booklet 4 feuilles A4", "Majeur"),

        # Watermark T22 (3)
        ("Parametres", "REQ-PRM-24", "Filigrane image PNG", "PNG transparent", "Toolkit/watermark_image",
         "Logo.png + nominal", "Logo applique 50% taille", "Majeur"),
        ("Parametres", "REQ-PRM-25", "Filigrane ancrages", "9 ancrages", "Toolkit/watermark_image",
         "anchor=top-left/center/bottom-right", "Position correcte", "Mineur"),
        ("Parametres", "REQ-PRM-26", "Filigrane tile mode", "Mode mosaique", "Toolkit/watermark_image",
         "tile=True", "Mosaique anti-copie", "Mineur"),

        # XMP T24 (2)
        ("Parametres", "REQ-PRM-27", "XMP DublinCore", "Champs DC ecrits", "Toolkit/xmp_metadata",
         "Title/Author rempli", "XMP avec dc:title, dc:creator", "Majeur"),
        ("Parametres", "REQ-PRM-28", "XMP Licence CC", "Licence Creative Commons", "Toolkit/xmp_metadata",
         "License=CC-BY", "xmpRights present", "Mineur"),

        # Extracteur E2/E5/E9 (5)
        ("Parametres", "REQ-PRM-29", "Extracteur xlsx", "Format Excel", "Extracteur",
         "format=xlsx + nominal", "annotations.xlsx genere", "Bloquant"),
        ("Parametres", "REQ-PRM-30", "Extracteur markdown obsidian", "Flavor obsidian", "Extracteur",
         "format=markdown flavor=obsidian", "MD avec wikilinks", "Majeur"),
        ("Parametres", "REQ-PRM-31", "Extracteur markdown notion", "Flavor notion", "Extracteur",
         "flavor=notion", "MD adapte Notion", "Mineur"),
        ("Parametres", "REQ-PRM-32", "Extracteur filtre auteur", "Filtre par auteur", "Extracteur",
         "authors='alice,bob'", "Annotations alice/bob only", "Majeur"),
        ("Parametres", "REQ-PRM-33", "Extracteur filtre regex", "Filtre regex contenu", "Extracteur",
         "regex='important'", "Annotations matchant only", "Majeur"),

        # Surligneur H1-H10 (4)
        ("Parametres", "REQ-PRM-34", "Surligneur style highlight", "Style standard", "Surligneur",
         "style=highlight", "Annot Highlight", "Bloquant"),
        ("Parametres", "REQ-PRM-35", "Surligneur style underline", "Soulignement", "Surligneur",
         "style=underline", "Annot Underline", "Majeur"),
        ("Parametres", "REQ-PRM-36", "Surligneur profil juridique", "Profile builtin", "Surligneur",
         "profile=juridique", "Mots de la liste rouges/jaunes", "Majeur"),
        ("Parametres", "REQ-PRM-37", "Surligneur NER auto", "Detection regex pure", "Surligneur",
         "NER=ON", "EMAIL/PHONE surlignes", "Majeur"),

        # Renommeur R1/R7/R10 (3)
        ("Parametres", "REQ-PRM-38", "Renommeur template defaut", "{YYYY} - {A3etal} - {T}", "Renommeur",
         "template default", "Nom correct genere", "Bloquant"),
        ("Parametres", "REQ-PRM-39", "Renommeur CrossRef ON", "Enrichissement DOI", "Renommeur",
         "use_crossref=ON + PDF avec DOI", "Metadata enrichie", "Majeur"),
        ("Parametres", "REQ-PRM-40", "Renommeur arborescence", "Mode arborescence", "Renommeur",
         "template='{YYYY}/{T}'", "Sous-dossier annee cree", "Majeur"),
    ]
    return tests


def _entrees_tests() -> list[tuple]:
    """Catégorie Entrées (~25 tests)."""
    tests = [
        ("Entrees", "REQ-IN-01", "PDF nominal", "Article scientifique 10p avec DOI", "toutes",
         "input_nominal.pdf", "Toutes ops succedent", "Bloquant"),
        ("Entrees", "REQ-IN-02", "PDF vide 0p", "Sans aucune page", "toutes",
         "input_vide.pdf", "Erreur capturee + log explicite", "Majeur"),
        ("Entrees", "REQ-IN-03", "PDF 1p", "Limite basse 1 page", "toutes",
         "input_limite_basse.pdf", "Toutes ops OK", "Majeur"),
        ("Entrees", "REQ-IN-04", "PDF 500p volumineux", "Stress volume", "Toolkit",
         "input_volumineux.pdf", "Pas OOM, duree raisonnable", "Majeur"),
        ("Entrees", "REQ-IN-05", "PDF 10000p (XXL)", "Stress extreme", "Toolkit/pdf_info",
         "input_xxl.pdf", "info_pdf OK ≤60s, pas OOM", "Mineur"),
        ("Entrees", "REQ-IN-06", "PDF chiffre", "Protection mot de passe", "Toolkit",
         "input_protected.pdf sans mdp", "Erreur explicite", "Bloquant"),
        ("Entrees", "REQ-IN-07", "PDF corrompu", "Header invalide", "toutes",
         "input_corrompu.pdf", "Erreur capturee, pas crash", "Bloquant"),
        ("Entrees", "REQ-IN-08", "PDF mauvais format", ".txt renomme .pdf", "toutes",
         "input_mauvais_format.txt", "Rejet propre", "Bloquant"),
        ("Entrees", "REQ-IN-09", "UTF-8 accents", "Caracteres speciaux dans contenu", "Surligneur",
         "input_caracteres_speciaux.pdf + mots UTF-8", "Matches OK avec accents", "Majeur"),
        ("Entrees", "REQ-IN-10", "I&C symboles", "° ± μ Ω dans le texte", "Extracteur",
         "input_caracteres_speciaux.pdf", "Symboles extraits intacts", "Majeur"),
        ("Entrees", "REQ-IN-11", "Chemin avec espaces", "D:\\test dir\\f.pdf", "toutes",
         "Chemin espace", "Ops OK sans warning", "Majeur"),
        ("Entrees", "REQ-IN-12", "Chemin avec accents", "C:\\Etudes\\Théo\\f.pdf", "toutes",
         "Chemin accentue", "Ops OK", "Majeur"),
        ("Entrees", "REQ-IN-13", "Chemin long", ">200 chars (Windows MAX_PATH)", "Renommeur",
         "Path > 200", "Pas de crash, troncature OK", "Majeur"),
        ("Entrees", "REQ-IN-14", "Nom emoji", "Fichier 🚀.pdf", "toutes",
         "input avec emoji", "Ops OK ou rejet propre", "Mineur"),
        ("Entrees", "REQ-IN-15", "PDF scanne", "Pages images only", "Toolkit/ocr",
         "input_scanned.pdf", "OCR injecte calque", "Majeur"),
        ("Entrees", "REQ-IN-16", "PDF avec tables", "Tableaux delimites", "Toolkit/pdf_to_excel",
         "input_tables.pdf", "Tables exportees xlsx", "Majeur"),
        ("Entrees", "REQ-IN-17", "PDF avec TOC", "Table des matieres", "Toolkit/split_by_bookmarks",
         "input_with_toc.pdf", "Splits selon TOC", "Majeur"),
        ("Entrees", "REQ-IN-18", "PDF avec AcroForm", "Champs de formulaire", "Annotateur/A7",
         "input_form.pdf", "Form fields detectes/remplis", "Majeur"),
        ("Entrees", "REQ-IN-19", "PDF avec annotations", "Surlignages/notes presents", "Extracteur",
         "input_annotated.pdf", "Annotations extraites", "Majeur"),
        ("Entrees", "REQ-IN-20", "PDF avec DOI", "DOI 10.xxx/yyy en page 1", "Renommeur",
         "input_with_doi.pdf", "DOI extrait", "Majeur"),
        ("Entrees", "REQ-IN-21", "Excel xlsx valide", "Mots glossaire", "Surligneur/H2",
         "words_glossary.xlsx", "Mots charges", "Majeur"),
        ("Entrees", "REQ-IN-22", "CSV valide", "Annotations batch", "Annotateur/A5",
         "annotations_batch.csv", "N annotations creees", "Majeur"),
        ("Entrees", "REQ-IN-23", "Excel form data", "Donnees remplissage", "Annotateur/A7",
         "form_data.xlsx", "N PDFs generes", "Majeur"),
        ("Entrees", "REQ-IN-24", "Image PNG", "Logo filigrane", "Toolkit/watermark_image",
         "logo.png", "Logo applique", "Majeur"),
        ("Entrees", "REQ-IN-25", "Image JPG", "Logo en JPG", "Toolkit/watermark_image",
         "logo.jpg", "Logo applique", "Mineur"),
    ]
    return tests


def _sorties_tests() -> list[tuple]:
    """Catégorie Sorties (~30 tests)."""
    tests = [
        ("Sorties", "REQ-OUT-01", "xlsx Excel ouvrable", "openpyxl read", "Extracteur",
         "T-019 done", "xlsx parsable", "Bloquant"),
        ("Sorties", "REQ-OUT-02", "csv UTF-8 BOM", "Excel ouverture directe", "Extracteur",
         "T-019 done + format=csv", "CSV avec BOM", "Majeur"),
        ("Sorties", "REQ-OUT-03", "json schema valide", "Schema annotations", "Extracteur",
         "format=json", "json valide", "Majeur"),
        ("Sorties", "REQ-OUT-04", "markdown YAML front", "Frontmatter present", "Extracteur",
         "format=markdown", "--- au debut + meta", "Majeur"),
        ("Sorties", "REQ-OUT-05", "PDF/A XMP injecte", "pdfaid:part present", "Toolkit/pdf_to_pdfa",
         "T-013 done", "XMP avec part=1/2/3", "Majeur"),
        ("Sorties", "REQ-OUT-06", "PDF cherchable apres OCR", "page.get_text() non vide", "Toolkit/ocr",
         "T-005 done", "Text non vide", "Majeur"),
        ("Sorties", "REQ-OUT-07", "xlsx tables N feuilles", "1 onglet par table", "Toolkit/pdf_to_excel",
         "T-008 done sur 3 tables", "3 onglets", "Majeur"),
        ("Sorties", "REQ-OUT-08", "Markdown 1 fichier", "Sans chunks", "Toolkit/pdf_to_markdown",
         "T-011 done", "1 .md", "Majeur"),
        ("Sorties", "REQ-OUT-09", "Markdown N fichiers", "Avec chunks", "Toolkit/pdf_to_markdown",
         "T-012 done sur 10p", "10 .md", "Mineur"),
        ("Sorties", "REQ-OUT-10", "Split bookmarks N PDFs", "1 PDF par section", "Toolkit/split_by_bookmarks",
         "T-017 sur PDF 5 sections", "5 PDFs", "Majeur"),
        ("Sorties", "REQ-OUT-11", "Split size taille", "Chaque part <=25Mo", "Toolkit/split_by_size",
         "T-019 sur 100 Mo", "4-5 parts, ≤25Mo chacune", "Majeur"),
        ("Sorties", "REQ-OUT-12", "Split regex N PDFs", "1 PDF par match", "Toolkit/split_by_pattern",
         "T-020 sur 3 chapitres", "3 PDFs", "Majeur"),
        ("Sorties", "REQ-OUT-13", "N-up rendu correct", "N pages par feuille", "Toolkit/nup_imposition",
         "T-021 n=4 16p", "4 feuilles avec 4 minis chacune", "Majeur"),
        ("Sorties", "REQ-OUT-14", "Booklet ordre pages", "Reimposition correcte", "Toolkit/booklet",
         "T-023 8p", "Ordre 8,1,2,7,6,3,4,5", "Majeur"),
        ("Sorties", "REQ-OUT-15", "Watermark image visible", "Logo present sur toutes les pages", "Toolkit/watermark_image",
         "T-024 done", "Logo visible pages", "Majeur"),
        ("Sorties", "REQ-OUT-16", "Watermark remove safe", "Filigranes PDFTools retires", "Toolkit/watermark_remove",
         "T-024 puis remove", "PDF sans filigrane", "Majeur"),
        ("Sorties", "REQ-OUT-17", "XMP DC champs", "Dublin Core present", "Toolkit/xmp_metadata",
         "T-027 done", "dc:title/creator/subject lisibles", "Majeur"),
        ("Sorties", "REQ-OUT-18", "Surligneur PDF valide", "PDF ouvre dans Acrobat", "Surligneur",
         "T-034 done", "PDF ouvrable, annotations visibles", "Bloquant"),
        ("Sorties", "REQ-OUT-19", "Renommeur fichier", "Renomme correctement", "Renommeur",
         "T-038 done", "Fichier renomme sur disque", "Bloquant"),
        ("Sorties", "REQ-OUT-20", "Renommeur arbo", "Sous-dossiers crees", "Renommeur/R7",
         "T-040 done", "Arborescence YYYY/T", "Majeur"),
        ("Sorties", "REQ-OUT-21", "BibTeX parsable", "Format valide bibtexparser", "Renommeur/R10",
         "Export BibTeX", "Parser ne plante pas", "Majeur"),
        ("Sorties", "REQ-OUT-22", "RIS parsable", "TY/TI/AU/ER presents", "Renommeur/R10",
         "Export RIS", "Structure RIS valide", "Mineur"),
        ("Sorties", "REQ-OUT-23", "CSL-JSON parsable", "Array dicts valides", "Renommeur/R10",
         "Export CSL-JSON", "JSON parsable + schema CSL", "Mineur"),
        ("Sorties", "REQ-OUT-24", "Annotateur ancrees", "Notes attachees aux mots", "Annotateur/A4",
         "T-019 + A4", "N notes ancrees", "Majeur"),
        ("Sorties", "REQ-OUT-25", "Annotateur CSV", "N annots depuis CSV", "Annotateur/A5",
         "T-022 done", "N annotations injectees", "Majeur"),
        ("Sorties", "REQ-OUT-26", "Form fill N PDFs", "N instances generees", "Annotateur/A7",
         "T-023 done", "N PDFs avec form rempli", "Majeur"),
        ("Sorties", "REQ-OUT-27", "PDF non-corruption", "Sortie ouvrable", "toutes",
         "Apres chaque op", "PDF valide Acrobat", "Bloquant"),
        ("Sorties", "REQ-OUT-28", "PDF taille reasonable", "Pas explosion taille", "toutes",
         "T-001 done", "Sortie <= 2x input", "Majeur"),
        ("Sorties", "REQ-OUT-29", "Logs structurees", "Niveau + timestamp + message", "toutes",
         "Apres op", "Logs parsables", "Mineur"),
        ("Sorties", "REQ-OUT-30", "Code retour OperationResult", "success / error / output_files", "toutes",
         "Apres op", "Champs presents", "Bloquant"),
    ]
    return tests


def _limites_tests() -> list[tuple]:
    """Catégorie Cas limites (~20 tests)."""
    tests = [
        ("Cas limites", "REQ-LIM-01", "0 fichier selectionne", "Bouton Executer grise", "Toolkit",
         "Aucun fichier", "btn disabled", "Bloquant"),
        ("Cas limites", "REQ-LIM-02", "1 fichier 0 pages", "Erreur explicite", "toutes",
         "input_vide.pdf", "Erreur capturee", "Majeur"),
        ("Cas limites", "REQ-LIM-03", "100 fichiers batch", "Batch large", "Toolkit/compress",
         "100x input_nominal", "Tous traites + progress", "Majeur"),
        ("Cas limites", "REQ-LIM-04", "Mot vide surligneur", "Word=\"\" ignored", "Surligneur",
         "Row word vide", "Ignoree, warning log", "Majeur"),
        ("Cas limites", "REQ-LIM-05", "Couleur invalide", "Color=#XYZ", "Surligneur",
         "Hex invalide", "Fallback yellow ou erreur", "Mineur"),
        ("Cas limites", "REQ-LIM-06", "Pages out of range", "Pages 99 sur 10p", "Toolkit/extract_pages",
         "selected_pages=99", "Pages invalides ignorees + warning", "Majeur"),
        ("Cas limites", "REQ-LIM-07", "Range inverse", "Pages 10-5", "Toolkit/extract_pages",
         "Range inverse", "Soit re-normalise soit erreur", "Mineur"),
        ("Cas limites", "REQ-LIM-08", "Range single 1-1", "Une seule page", "Toolkit/extract_pages",
         "Pages 1-1", "OK 1 page", "Mineur"),
        ("Cas limites", "REQ-LIM-09", "Template vide", "Template=\"\"", "Renommeur",
         "Template vide", "Warning + Executer disabled", "Majeur"),
        ("Cas limites", "REQ-LIM-10", "Template tags inconnus", "{XXX}", "Renommeur",
         "Template={XXX}", "Tag laisse litteral ou warning", "Mineur"),
        ("Cas limites", "REQ-LIM-11", "Regex invalide H10", "Pattern mal forme", "Surligneur",
         "[abc(", "Erreur ergonomique pas crash", "Majeur"),
        ("Cas limites", "REQ-LIM-12", "Regex sans groupe nomme", "H10 sans (?P<>)", "Surligneur",
         "Pattern simple", "Erreur explicite", "Mineur"),
        ("Cas limites", "REQ-LIM-13", "Max_mb=0", "Taille max nulle", "Toolkit/split_by_size",
         "max_mb=0", "Erreur ou comportement defini", "Mineur"),
        ("Cas limites", "REQ-LIM-14", "DPI=0 OCR", "DPI nul", "Toolkit/ocr",
         "DPI=0", "Default 300 ou erreur", "Mineur"),
        ("Cas limites", "REQ-LIM-15", "Image inexistante watermark", "Path image invalide", "Toolkit/watermark_image",
         "image_path=fake.png", "Erreur explicite", "Majeur"),
        ("Cas limites", "REQ-LIM-16", "Output_dir read-only", "Pas de droits ecriture", "toutes",
         "Output sur D:\\Program Files\\", "Erreur permission", "Majeur"),
        ("Cas limites", "REQ-LIM-17", "Disk full", "Espace insuffisant", "toutes",
         "Disque plein", "Erreur explicite", "Mineur"),
        ("Cas limites", "REQ-LIM-18", "100k caracteres titre", "Titre xxl", "Renommeur",
         "Titre 100k chars", "Troncature OK", "Mineur"),
        ("Cas limites", "REQ-LIM-19", "Word len=1", "Mot 1 char", "Surligneur",
         "Word=\"a\"", "Soit tous les a soit warning", "Mineur"),
        ("Cas limites", "REQ-LIM-20", "Word len=1000", "Mot tres long", "Surligneur",
         "Word=1000 chars", "Cherche sans crash", "Mineur"),
    ]
    return tests


def _perf_tests() -> list[tuple]:
    """Catégorie Performance (~10 tests)."""
    tests = [
        ("Performance", "REQ-PERF-01", "Demarrage app", "T0 -> mainloop", "Cold start",
         "Lancer EXE", "<= 3 s", "Majeur"),
        ("Performance", "REQ-PERF-02", "Navigation page", "Switch sidebar", "App lancee",
         "Ctrl+1 -> Ctrl+5 5x", "Aucun freeze", "Mineur"),
        ("Performance", "REQ-PERF-03", "OCR 1 page", "Tesseract", "Toolkit/ocr",
         "input_scanned 1p", "<= 5s", "Mineur"),
        ("Performance", "REQ-PERF-04", "Compress 100Mo", "Compression lourde", "Toolkit/compress",
         "input_volumineux 100Mo", "<= 60s", "Majeur"),
        ("Performance", "REQ-PERF-05", "Batch 100 PDFs", "Itération 100", "Toolkit/extract_text",
         "100x nominal", "<= 60s total", "Majeur"),
        ("Performance", "REQ-PERF-06", "Surlignage 10k mots", "Liste massive", "Surligneur",
         "10000 mots", "<= 30s sur 10p", "Mineur"),
        ("Performance", "REQ-PERF-07", "CrossRef cache hit", "2eme appel meme DOI", "Renommeur/R1",
         "DOI deja fetched", "<= 50ms", "Mineur"),
        ("Performance", "REQ-PERF-08", "CrossRef cold", "Premier appel", "Renommeur/R1",
         "DOI nouveau", "<= 2s", "Mineur"),
        ("Performance", "REQ-PERF-09", "Memoire au repos", "App ouverte, aucun fichier", "Vue Task Manager",
         "-", "<= 200 Mo RSS", "Mineur"),
        ("Performance", "REQ-PERF-10", "Memoire 500 PDFs", "Batch large", "Toolkit/pdf_info",
         "500 PDFs charges", "<= 1Go RSS", "Mineur"),
    ]
    return tests


def _robustesse_tests() -> list[tuple]:
    """Catégorie Robustesse (~15 tests)."""
    tests = [
        ("Robustesse", "REQ-ROB-01", "Tesseract absent T1", "OCR sans deps", "Toolkit/ocr",
         "Tesseract non installe + run", "Erreur actionnable", "Majeur"),
        ("Robustesse", "REQ-ROB-02", "pdfplumber absent T2", "Tables sans deps", "Toolkit/pdf_to_excel",
         "pdfplumber non installe", "Erreur actionnable", "Majeur"),
        ("Robustesse", "REQ-ROB-03", "pikepdf absent T4", "PDF/A sans deps", "Toolkit/pdf_to_pdfa",
         "pikepdf non installe", "Erreur actionnable", "Majeur"),
        ("Robustesse", "REQ-ROB-04", "requests absent R1", "CrossRef sans deps", "Renommeur",
         "requests non installe + use_crossref ON", "Fallback offline silencieux", "Majeur"),
        ("Robustesse", "REQ-ROB-05", "Reseau coupe CrossRef", "Pas de DNS", "Renommeur/R1",
         "Wi-Fi off + DOI", "Timeout + fallback metadata locale", "Majeur"),
        ("Robustesse", "REQ-ROB-06", "Annulation mid-batch", "Cancel pendant", "Toolkit/compress",
         "10 PDFs + cancel apres 5", "Stop propre + log", "Majeur"),
        ("Robustesse", "REQ-ROB-07", "Fichier supprime pendant", "PDF supprime pendant op", "toutes",
         "Suppression externe", "Erreur capturee", "Mineur"),
        ("Robustesse", "REQ-ROB-08", "Fichier renomme pendant", "Renommage externe", "toutes",
         "Renommage externe", "Erreur OS captee", "Mineur"),
        ("Robustesse", "REQ-ROB-09", "Disque pleinexec", "Espace insuffisant", "toutes",
         "Disque plein", "Erreur disk space", "Mineur"),
        ("Robustesse", "REQ-ROB-10", "Ouvert dans Acrobat", "PDF verrouille par autre app", "toutes",
         "PDF ouvert Acrobat + run", "Erreur lock OS", "Mineur"),
        ("Robustesse", "REQ-ROB-11", "Double-clic exe", "Lance correctement", "Windows Explorer",
         "Double-clic", "App s'ouvre, pas console", "Bloquant"),
        ("Robustesse", "REQ-ROB-12", "Antivirus quarantaine", "Faux positif AV", "Windows Defender",
         "Scan EXE", "Pas de detection", "Majeur"),
        ("Robustesse", "REQ-ROB-13", "Crash UI pendant op", "Process worker isole", "Toolkit",
         "Op longue + close window force", "Worker meurt proprement", "Mineur"),
        ("Robustesse", "REQ-ROB-14", "Threading deadlock", "Cancellation race", "toutes",
         "Run + cancel rapides", "Pas de deadlock", "Mineur"),
        ("Robustesse", "REQ-ROB-15", "Worker exception non-captee", "Bug runtime", "toutes",
         "Trigger exception interne", "Log erreur, app continue", "Bloquant"),
    ]
    return tests


def _regression_tests() -> list[tuple]:
    """Catégorie Régression / Golden Master (~30 tests)."""
    tests = [
        ("Regression", "REQ-REG-01", "Merge golden", "Sortie identique baseline", "Toolkit/merge",
         "2x nominal", "Bytes-identique a ref_T-101.pdf", "Majeur"),
        ("Regression", "REQ-REG-02", "Split golden", "Split 5p egal -> 5 PDFs", "Toolkit/split",
         "nominal 5p, pages_per_file=1", "5 PDFs identiques refs", "Majeur"),
        ("Regression", "REQ-REG-03", "Compress Moyen golden", "Taille deterministe", "Toolkit/compress",
         "nominal Moyen", "Taille a ±5% ref", "Majeur"),
        ("Regression", "REQ-REG-04", "Extract pages golden", "Pages 1-3 extraites", "Toolkit/extract_pages",
         "Pages 1-3", "PDF identique ref_T-104", "Majeur"),
        ("Regression", "REQ-REG-05", "Rotate 90 golden", "Rotation correcte", "Toolkit/rotate",
         "nominal 90deg", "PDF identique ref_T-105", "Majeur"),
        ("Regression", "REQ-REG-06", "Watermark texte golden", "Position+texte deterministe", "Toolkit/watermark",
         "nominal + 'TEST'", "Identique ref_T-106", "Majeur"),
        ("Regression", "REQ-REG-07", "Metadata golden", "Titre/Auteur ecrits", "Toolkit/metadata",
         "nominal + title='TEST'", "Identique ref_T-107", "Majeur"),
        ("Regression", "REQ-REG-08", "PDF -> Images golden", "Pixels deterministe DPI=150", "Toolkit/pdf_to_images",
         "DPI=150", "Pixmaps identiques refs", "Majeur"),
        ("Regression", "REQ-REG-09", "Extract text golden", "Texte page par page", "Toolkit/extract_text",
         "nominal", "txt identique ref", "Majeur"),
        ("Regression", "REQ-REG-10", "PDF info golden", "JSON deterministe", "Toolkit/pdf_info",
         "nominal", "JSON match ref (-timestamp)", "Majeur"),
        # Audit features (20)
        ("Regression", "REQ-REG-11", "Split bookmarks golden", "5 PDFs deterministes", "Toolkit/split_by_bookmarks",
         "input_with_toc", "5 PDFs identiques refs", "Majeur"),
        ("Regression", "REQ-REG-12", "Split size golden", "4 parts deterministes", "Toolkit/split_by_size",
         "volumineux 25Mo", "4 parts identiques refs", "Majeur"),
        ("Regression", "REQ-REG-13", "NUP 4 golden", "Imposition deterministe", "Toolkit/nup_imposition",
         "nominal n=4", "Identique ref_T-113", "Majeur"),
        ("Regression", "REQ-REG-14", "Booklet golden", "Ordre deterministe", "Toolkit/booklet",
         "nominal 8p", "Identique ref_T-114", "Majeur"),
        ("Regression", "REQ-REG-15", "PDF/A 2b golden", "XMP deterministe", "Toolkit/pdf_to_pdfa",
         "nominal level=2b", "XMP match ref", "Majeur"),
        ("Regression", "REQ-REG-16", "Watermark image golden", "Position deterministe", "Toolkit/watermark_image",
         "nominal + logo.png", "Identique ref_T-116", "Majeur"),
        ("Regression", "REQ-REG-17", "XMP golden", "DC + license deterministe", "Toolkit/xmp_metadata",
         "nominal + CC-BY", "XMP match ref", "Majeur"),
        ("Regression", "REQ-REG-18", "Extracteur xlsx golden", "26 colonnes deterministes", "Extracteur",
         "input_annotated", "xlsx match ref (-timestamp)", "Majeur"),
        ("Regression", "REQ-REG-19", "Extracteur markdown obsidian", "Frontmatter+blocs", "Extracteur",
         "format=markdown flavor=obsidian", "md match ref", "Majeur"),
        ("Regression", "REQ-REG-20", "Extracteur filtres", "Filtrage deterministe", "Extracteur",
         "filter authors=alice", "xlsx filtre match ref", "Majeur"),
        ("Regression", "REQ-REG-21", "Surligneur manual golden", "Highlight 5 mots", "Surligneur",
         "5 mots + nominal", "PDF identique ref", "Majeur"),
        ("Regression", "REQ-REG-22", "Surligneur profile juridique golden", "Profil deterministe", "Surligneur",
         "profile=juridique", "PDF match ref", "Majeur"),
        ("Regression", "REQ-REG-23", "Surligneur NER golden", "Regex pure deterministe", "Surligneur",
         "NER ON + nominal", "PDF match ref", "Majeur"),
        ("Regression", "REQ-REG-24", "Surligneur named groups", "Named regex deterministe", "Surligneur",
         "Pattern named", "PDF match ref", "Majeur"),
        ("Regression", "REQ-REG-25", "Annotateur manual golden", "Annotation deterministe", "Annotateur",
         "text+pos fixed", "PDF match ref", "Majeur"),
        ("Regression", "REQ-REG-26", "Annotateur ancrees golden", "A4 deterministe", "Annotateur/A4",
         "Query+template", "PDF match ref", "Majeur"),
        ("Regression", "REQ-REG-27", "Annotateur CSV golden", "A5 deterministe", "Annotateur/A5",
         "annotations_batch.csv", "PDF match ref", "Majeur"),
        ("Regression", "REQ-REG-28", "Renommeur preview golden", "Templates 3 valeurs", "Renommeur",
         "3 templates", "Json match ref renames", "Majeur"),
        ("Regression", "REQ-REG-29", "BibTeX golden", "Format deterministe", "Renommeur/R10",
         "Liste 3 PDFs", ".bib match ref", "Majeur"),
        ("Regression", "REQ-REG-30", "CSL-JSON golden", "Format deterministe", "Renommeur/R10",
         "Liste 3 PDFs", ".json match ref", "Majeur"),
    ]
    return tests


def main() -> int:
    wb = Workbook()
    ws = wb.active
    ws.title = "Tests"

    # Header
    bold = Font(bold=True, color="FFFFFF")
    fill_header = PatternFill("solid", fgColor="1F4E78")
    ws.append(HEADERS)
    for col_idx, _ in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = bold
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Generation des tests
    all_tests = (
        _ihm_tests()
        + _params_tests()
        + _entrees_tests()
        + _sorties_tests()
        + _limites_tests()
        + _perf_tests()
        + _robustesse_tests()
        + _regression_tests()
    )

    for idx, (categorie, exigence, fonctionnalite, description, prerequis,
              donnees, attendu, severite) in enumerate(all_tests, start=1):
        ws.append([
            f"T-{idx:03d}",  # ID_Test
            categorie,
            exigence,
            fonctionnalite,
            description,
            prerequis,
            donnees,
            attendu,
            "",  # Resultat obtenu
            "",  # Statut (OK / NOK / NA / EN COURS)
            severite,
            "",  # Testeur
            "",  # Date
            "",  # Commentaires
        ])

    # Largeurs des colonnes
    widths = [9, 12, 14, 22, 40, 22, 28, 40, 28, 10, 12, 14, 12, 30]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    # Wrap text + alignment top
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # Freeze header
    ws.freeze_panes = "A2"

    # ============================================================
    # Synthese sheet
    # ============================================================
    synth = wb.create_sheet("Synthese")
    synth["A1"] = "Synthese de qualification PDF Tools Pro v1.1.0-audit"
    synth["A1"].font = Font(bold=True, size=14)
    synth.merge_cells("A1:E1")

    synth["A3"] = "Categorie"
    synth["B3"] = "Total"
    synth["C3"] = "OK"
    synth["D3"] = "NOK"
    synth["E3"] = "NA"
    synth["F3"] = "Taux OK"
    for col in "ABCDEF":
        synth[f"{col}3"].font = bold
        synth[f"{col}3"].fill = fill_header

    last_row = len(all_tests) + 1  # +1 pour header
    for idx, cat in enumerate(CATEGORIES, start=4):
        synth[f"A{idx}"] = cat
        synth[f"B{idx}"] = f"=COUNTIF(Tests!B2:B{last_row},\"{cat}\")"
        synth[f"C{idx}"] = f'=COUNTIFS(Tests!B2:B{last_row},"{cat}",Tests!J2:J{last_row},"OK")'
        synth[f"D{idx}"] = f'=COUNTIFS(Tests!B2:B{last_row},"{cat}",Tests!J2:J{last_row},"NOK")'
        synth[f"E{idx}"] = f'=COUNTIFS(Tests!B2:B{last_row},"{cat}",Tests!J2:J{last_row},"NA")'
        synth[f"F{idx}"] = f'=IFERROR(C{idx}/(C{idx}+D{idx}),"-")'
        synth[f"F{idx}"].number_format = "0.0%"

    # Total
    total_row = 4 + len(CATEGORIES)
    synth[f"A{total_row}"] = "TOTAL"
    synth[f"A{total_row}"].font = Font(bold=True)
    synth[f"B{total_row}"] = f"=SUM(B4:B{total_row - 1})"
    synth[f"C{total_row}"] = f"=SUM(C4:C{total_row - 1})"
    synth[f"D{total_row}"] = f"=SUM(D4:D{total_row - 1})"
    synth[f"E{total_row}"] = f"=SUM(E4:E{total_row - 1})"
    synth[f"F{total_row}"] = f"=IFERROR(C{total_row}/(C{total_row}+D{total_row}),\"-\")"
    synth[f"F{total_row}"].number_format = "0.0%"
    synth[f"F{total_row}"].font = Font(bold=True)

    # Severite synthese
    synth[f"A{total_row + 2}"] = "Par severite"
    synth[f"A{total_row + 2}"].font = Font(bold=True)
    synth[f"A{total_row + 3}"] = "Severite"
    synth[f"B{total_row + 3}"] = "Total"
    synth[f"C{total_row + 3}"] = "OK"
    synth[f"D{total_row + 3}"] = "NOK"
    for col in "ABCD":
        synth[f"{col}{total_row + 3}"].font = bold
        synth[f"{col}{total_row + 3}"].fill = fill_header
    for idx, sev in enumerate(SEVERITES, start=total_row + 4):
        synth[f"A{idx}"] = sev
        synth[f"B{idx}"] = f"=COUNTIF(Tests!K2:K{last_row},\"{sev}\")"
        synth[f"C{idx}"] = f'=COUNTIFS(Tests!K2:K{last_row},"{sev}",Tests!J2:J{last_row},"OK")'
        synth[f"D{idx}"] = f'=COUNTIFS(Tests!K2:K{last_row},"{sev}",Tests!J2:J{last_row},"NOK")'

    # Conclusion go/no-go
    concl_row = total_row + 4 + len(SEVERITES) + 2
    synth[f"A{concl_row}"] = "Decision"
    synth[f"A{concl_row}"].font = Font(bold=True, size=12)
    synth[f"A{concl_row + 1}"] = (
        f'=IF(D{total_row + 4}>0,"NO-GO (bloquants NOK)",'
        f'IF(D{total_row + 5}>0,"GO conditionnel (majeurs NOK)","GO"))'
    )
    synth[f"A{concl_row + 1}"].font = Font(bold=True, size=12, color="C00000")

    for col, w in zip("ABCDEF", [22, 10, 8, 8, 8, 12]):
        synth.column_dimensions[col].width = w

    # Save xlsx
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_PATH)
    print(f"OK  {OUT_PATH}  ({len(all_tests)} tests, {len(CATEGORIES)} categories)")

    # ========== Also generate validation_ihm.html ==========
    html_path = OUT_PATH.parent / "validation_ihm.html"
    _generate_html(all_tests, html_path)
    print(f"OK  {html_path}")

    return 0


def _generate_html(all_tests: list[tuple], out_path: Path) -> None:
    """Genere validation_ihm.html avec les memes tests que le xlsx."""
    import json as _json

    # Convertit en JSON pour injection inline
    tests_data = []
    for idx, (categorie, exigence, fonctionnalite, description, _, _, attendu, severite) in enumerate(
        all_tests, start=1
    ):
        tests_data.append([
            f"T-{idx:03d}",
            categorie,
            exigence,
            fonctionnalite,
            description,
            attendu,
            severite,
        ])

    tests_json = _json.dumps(tests_data, ensure_ascii=False, indent=0)

    html = HTML_TEMPLATE.replace("/*__TESTS_JSON__*/[]", tests_json)
    out_path.write_text(html, encoding="utf-8")


# ============================================================
# Template HTML (un seul fichier autonome)
# ============================================================

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PDF Tools Pro v1.1.0 — Validation IHM (Company)</title>
<style>
  :root {
    --bg: #f7f8fa; --card: #fff; --border: #d8dde3;
    --fg: #1f2937; --muted: #6b7280;
    --accent: #1f4e78; --accent-soft: #e3eaf0;
    --ok: #047857; --nok: #b91c1c; --na: #6b7280; --warn: #d97706;
  }
  *, *::before, *::after { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,"Segoe UI",system-ui,sans-serif;
    background:var(--bg); color:var(--fg); line-height:1.5; }
  .wrap { max-width:1320px; margin:0 auto; padding:24px; }
  header.top { background:var(--card); border:1px solid var(--border);
    border-radius:12px; padding:20px 24px; margin-bottom:20px; }
  header.top h1 { margin:0 0 12px; font-size:22px; color:var(--accent); }
  .meta-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
    gap:12px; margin-bottom:8px; }
  .meta-grid label { display:block; font-size:11px; color:var(--muted);
    text-transform:uppercase; letter-spacing:.5px; margin-bottom:4px; }
  .meta-grid input, .meta-grid select { width:100%; padding:6px 8px;
    border:1px solid var(--border); border-radius:6px; font-size:14px; background:#fff; }
  .toolbar { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:20px; }
  .btn { padding:8px 14px; border:1px solid var(--border); background:var(--card);
    color:var(--fg); border-radius:6px; cursor:pointer; font-size:13px; }
  .btn:hover { background:var(--accent-soft); border-color:var(--accent); }
  .btn-primary { background:var(--accent); color:white; border-color:var(--accent); }
  .btn-primary:hover { background:#163d5e; }
  .btn-warn { color:var(--warn); border-color:var(--warn); }
  .filters { display:flex; flex-wrap:wrap; gap:12px; margin-bottom:20px;
    padding:12px 16px; background:var(--card); border:1px solid var(--border); border-radius:8px; }
  .filters select, .filters input { padding:5px 8px; border:1px solid var(--border);
    border-radius:5px; font-size:13px; }
  .filters label { font-size:12px; color:var(--muted); margin-right:4px; }
  .stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(120px,1fr));
    gap:12px; margin-bottom:20px; }
  .stat { background:var(--card); border:1px solid var(--border); border-radius:8px;
    padding:14px; text-align:center; }
  .stat-num { font-size:24px; font-weight:700; color:var(--accent); line-height:1; }
  .stat-label { font-size:11px; color:var(--muted); text-transform:uppercase;
    letter-spacing:.5px; margin-top:4px; }
  .stat.ok .stat-num { color:var(--ok); }
  .stat.nok .stat-num { color:var(--nok); }
  .stat.na .stat-num { color:var(--na); }
  .category { background:var(--card); border:1px solid var(--border);
    border-radius:10px; margin-bottom:16px; overflow:hidden; }
  .category-header { background:var(--accent-soft); padding:12px 18px;
    font-weight:600; cursor:pointer; user-select:none; display:flex;
    justify-content:space-between; align-items:center; border-bottom:1px solid var(--border); }
  .category-header:hover { background:#d6e0e9; }
  .category-toggle { font-size:13px; color:var(--muted); }
  .category.collapsed .category-body { display:none; }
  .category.collapsed .category-toggle::after { content:"▶"; }
  .category:not(.collapsed) .category-toggle::after { content:"▼"; }
  .cat-count { font-size:12px; color:var(--muted); margin-left:8px; font-weight:normal; }
  .test { display:grid; grid-template-columns:80px 180px 1fr 110px 220px;
    gap:12px; padding:12px 18px; align-items:start; border-bottom:1px solid #eee; }
  .test:last-child { border-bottom:none; }
  .test:hover { background:#fafbfc; }
  .test.ok { border-left:3px solid var(--ok); }
  .test.nok { border-left:3px solid var(--nok); }
  .test.na { border-left:3px solid var(--na); }
  .test-id { font-family:"SF Mono",Consolas,monospace; font-size:12px;
    color:var(--accent); font-weight:600; }
  .test-fn { font-weight:600; font-size:13px; }
  .test-fn small { display:block; color:var(--muted); font-weight:normal;
    font-size:11px; margin-top:2px; }
  .test-desc { font-size:12px; }
  .test-desc small { display:block; color:var(--muted); font-style:italic;
    margin-top:4px; font-size:11px; }
  .test-status { display:flex; gap:4px; }
  .test-status button { flex:1; padding:4px 0; border:1px solid var(--border);
    background:white; color:var(--muted); border-radius:4px; cursor:pointer;
    font-size:11px; font-weight:600; transition:all .1s ease; }
  .test-status button.active.ok { background:var(--ok); color:white; border-color:var(--ok); }
  .test-status button.active.nok { background:var(--nok); color:white; border-color:var(--nok); }
  .test-status button.active.na { background:var(--na); color:white; border-color:var(--na); }
  .test-actions { display:flex; flex-direction:column; gap:6px; }
  .test-comment { width:100%; min-height:40px; padding:4px 6px;
    border:1px solid var(--border); border-radius:4px; font-size:12px;
    font-family:inherit; resize:vertical; }
  .test-screenshot-btn { font-size:11px; padding:3px 6px; background:#f3f4f6;
    border:1px solid var(--border); border-radius:4px; cursor:pointer;
    text-align:center; }
  .test-screenshot-btn:hover { background:var(--accent-soft); }
  .test-screenshot-preview { max-width:100%; max-height:60px; border-radius:4px;
    cursor:zoom-in; display:block; margin-top:4px; }
  .test.hidden { display:none; }
  .sev { display:inline-block; padding:1px 6px; border-radius:99px;
    font-size:10px; font-weight:600; margin-top:4px; }
  .sev-Bloquant { background:#fee2e2; color:#991b1b; }
  .sev-Majeur { background:#fef3c7; color:#92400e; }
  .sev-Mineur { background:#e0f2fe; color:#0c4a6e; }
  .sev-Cosmetique { background:#f3e8ff; color:#6b21a8; }
  .modal { display:none; position:fixed; inset:0; background:rgba(0,0,0,.85);
    z-index:1000; align-items:center; justify-content:center; padding:24px; }
  .modal.open { display:flex; }
  .modal img { max-width:100%; max-height:100%; border-radius:6px; }
  .modal-close { position:absolute; top:16px; right:24px; color:white;
    font-size:28px; cursor:pointer; user-select:none; }
  @media print {
    body { background:white; }
    .toolbar, .filters, .test-screenshot-btn,
    .test-status button:not(.active) { display:none !important; }
    .category { break-inside:avoid; border:1px solid #999; }
    .test-status button.active { border:2px solid black; }
  }
  @media (max-width:1100px) {
    .test { grid-template-columns:80px 1fr; gap:8px; }
    .test-fn, .test-desc, .test-status, .test-actions { grid-column:2; }
  }
</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <h1>📋 Validation IHM — PDF Tools Pro v1.1.0-audit</h1>
  <div class="meta-grid">
    <div><label>Outil</label><input type="text" id="meta-tool" value="PDF Tools Pro" readonly></div>
    <div><label>Version</label><input type="text" id="meta-version" value="1.1.0-audit"></div>
    <div><label>Testeur</label><input type="text" id="meta-tester" placeholder="Prénom Nom"></div>
    <div><label>Date</label><input type="date" id="meta-date"></div>
    <div><label>Environnement</label>
      <select id="meta-env">
        <option>Windows 11 / Python 3.11</option>
        <option>Windows 10 / Python 3.11</option>
        <option>Windows 11 / EXE PyInstaller</option>
        <option>Windows 10 / EXE PyInstaller</option>
      </select>
    </div>
  </div>
</header>

<div class="stats">
  <div class="stat"><div class="stat-num" id="stat-total">0</div><div class="stat-label">Total</div></div>
  <div class="stat ok"><div class="stat-num" id="stat-ok">0</div><div class="stat-label">OK</div></div>
  <div class="stat nok"><div class="stat-num" id="stat-nok">0</div><div class="stat-label">NOK</div></div>
  <div class="stat na"><div class="stat-num" id="stat-na">0</div><div class="stat-label">NA</div></div>
  <div class="stat"><div class="stat-num" id="stat-pending">0</div><div class="stat-label">En attente</div></div>
  <div class="stat"><div class="stat-num" id="stat-rate">—</div><div class="stat-label">Taux OK</div></div>
</div>

<div class="toolbar">
  <button class="btn btn-primary" onclick="exportJSON()">📥 Exporter JSON</button>
  <button class="btn btn-primary" onclick="exportMarkdown()">📝 Exporter Markdown</button>
  <button class="btn" onclick="exportCSV()">📊 Exporter CSV</button>
  <button class="btn" onclick="importJSON()">📤 Importer JSON</button>
  <button class="btn" onclick="window.print()">🖨️ Imprimer</button>
  <button class="btn btn-warn" onclick="resetSession()">♻️ Reset session</button>
  <span style="flex:1"></span>
  <span style="font-size:12px; color:var(--muted); align-self:center;">💾 Auto-sauvegarde localStorage</span>
</div>

<div class="filters">
  <div><label>Catégorie</label><select id="filter-cat"><option value="">Toutes</option></select></div>
  <div><label>Sévérité</label><select id="filter-sev">
    <option value="">Toutes</option><option>Bloquant</option><option>Majeur</option>
    <option>Mineur</option><option>Cosmetique</option>
  </select></div>
  <div><label>Statut</label><select id="filter-status">
    <option value="">Tous</option><option value="pending">En attente</option>
    <option value="ok">OK</option><option value="nok">NOK</option><option value="na">NA</option>
  </select></div>
  <div style="flex:1;"><label>Recherche</label><input type="search" id="filter-search" placeholder="Texte libre..."></div>
</div>

<main id="categories"></main>

<div class="modal" id="modal" onclick="closeModal()">
  <span class="modal-close">×</span>
  <img id="modal-img" alt="Screenshot">
</div>

<input type="file" id="import-input" accept=".json" style="display:none">

</div>

<script>
'use strict';

// Tests injectes par _generate_matrice.py : [[id,cat,req,fn,desc,attendu,sev], ...]
const TESTS = /*__TESTS_JSON__*/[];

const STORAGE_KEY = "pdftoolspro_validation_ihm_v2";
let state = {
  meta: {tool:"PDF Tools Pro", version:"1.1.0-audit", tester:"",
         date:new Date().toISOString().slice(0,10), env:"Windows 11 / Python 3.11"},
  results: {},
};

function loadState(){ try{ const r=localStorage.getItem(STORAGE_KEY);
  if(r){ const l=JSON.parse(r); state={...state,...l}; } }catch(e){} }
function saveState(){ try{ localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }catch(e){} }

function render(){
  document.getElementById("meta-version").value=state.meta.version||"";
  document.getElementById("meta-tester").value=state.meta.tester||"";
  document.getElementById("meta-date").value=state.meta.date||new Date().toISOString().slice(0,10);
  document.getElementById("meta-env").value=state.meta.env||"Windows 11 / Python 3.11";

  const groups={};
  for(const t of TESTS){ if(!groups[t[1]]) groups[t[1]]=[]; groups[t[1]].push(t); }

  const filterCat=document.getElementById("filter-cat");
  if(filterCat.children.length===1){
    for(const c of Object.keys(groups)){
      const o=document.createElement("option"); o.value=c; o.textContent=c; filterCat.appendChild(o);
    }
  }

  const container=document.getElementById("categories");
  container.innerHTML="";
  for(const [cat,tests] of Object.entries(groups)){
    const div=document.createElement("div");
    div.className="category";
    div.dataset.cat=cat;
    div.innerHTML=`
      <div class="category-header" onclick="this.parentElement.classList.toggle('collapsed')">
        <span>${cat} <span class="cat-count">(${tests.length} tests)</span></span>
        <span class="category-toggle"></span>
      </div>
      <div class="category-body"></div>`;
    const body=div.querySelector(".category-body");
    for(const [id,,req,fn,desc,attendu,sev] of tests){
      const r=state.results[id]||{status:null,comment:"",screenshot:null};
      const row=document.createElement("div");
      row.className="test"+(r.status?" "+r.status:"");
      row.dataset.id=id; row.dataset.sev=sev; row.dataset.status=r.status||"pending";
      const screenshotHtml=r.screenshot
        ? `<img src="${r.screenshot}" class="test-screenshot-preview" onclick="openModal(state.results['${id}'].screenshot)">`
        : "";
      row.innerHTML=`
        <div>
          <div class="test-id">${id}</div>
          <span class="sev sev-${sev}">${sev}</span>
        </div>
        <div class="test-fn">${fn}<small>${req}</small></div>
        <div class="test-desc">${desc}<small>${attendu}</small></div>
        <div class="test-status">
          <button class="${r.status==='ok'?'active ok':''}" onclick="setStatus('${id}','ok')">OK</button>
          <button class="${r.status==='nok'?'active nok':''}" onclick="setStatus('${id}','nok')">NOK</button>
          <button class="${r.status==='na'?'active na':''}" onclick="setStatus('${id}','na')">NA</button>
        </div>
        <div class="test-actions">
          <textarea class="test-comment" placeholder="Commentaire..." onchange="setComment('${id}',this.value)">${r.comment||""}</textarea>
          <label class="test-screenshot-btn">
            📷 ${r.screenshot?"Remplacer capture":"Ajouter capture"}
            <input type="file" accept="image/*" style="display:none" onchange="setScreenshot('${id}',this)">
          </label>
          ${screenshotHtml}
        </div>`;
      body.appendChild(row);
    }
    container.appendChild(div);
  }
  updateStats();
  applyFilters();
}

function updateStats(){
  let ok=0,nok=0,na=0,pending=0;
  for(const t of TESTS){
    const r=state.results[t[0]];
    if(!r||!r.status) pending++;
    else if(r.status==="ok") ok++;
    else if(r.status==="nok") nok++;
    else if(r.status==="na") na++;
  }
  document.getElementById("stat-total").textContent=TESTS.length;
  document.getElementById("stat-ok").textContent=ok;
  document.getElementById("stat-nok").textContent=nok;
  document.getElementById("stat-na").textContent=na;
  document.getElementById("stat-pending").textContent=pending;
  const rate=(ok+nok)>0 ? (100*ok/(ok+nok)) : null;
  document.getElementById("stat-rate").textContent=rate!==null?`${rate.toFixed(1)}%`:"—";
}

function setStatus(id,status){
  state.results[id]=state.results[id]||{status:null,comment:"",screenshot:null};
  state.results[id].status=state.results[id].status===status?null:status;
  saveState(); render();
}
function setComment(id,v){
  state.results[id]=state.results[id]||{status:null,comment:"",screenshot:null};
  state.results[id].comment=v; saveState();
}
function setScreenshot(id,input){
  const f=input.files[0]; if(!f) return;
  const r=new FileReader();
  r.onload=(e)=>{
    state.results[id]=state.results[id]||{status:null,comment:"",screenshot:null};
    state.results[id].screenshot=e.target.result;
    saveState(); render();
  };
  r.readAsDataURL(f);
}
function openModal(d){ document.getElementById("modal-img").src=d;
  document.getElementById("modal").classList.add("open"); }
function closeModal(){ document.getElementById("modal").classList.remove("open"); }

function applyFilters(){
  const cat=document.getElementById("filter-cat").value;
  const sev=document.getElementById("filter-sev").value;
  const status=document.getElementById("filter-status").value;
  const search=document.getElementById("filter-search").value.toLowerCase();
  document.querySelectorAll(".test").forEach(row=>{
    const m=
      (!cat||row.closest(".category").dataset.cat===cat) &&
      (!sev||row.dataset.sev===sev) &&
      (!status||row.dataset.status===status) &&
      (!search||row.textContent.toLowerCase().includes(search));
    row.classList.toggle("hidden",!m);
  });
  document.querySelectorAll(".category").forEach(c=>{
    const v=c.querySelectorAll(".test:not(.hidden)").length;
    c.style.display=v?"":"none";
  });
}

function syncMeta(){
  state.meta.version=document.getElementById("meta-version").value;
  state.meta.tester=document.getElementById("meta-tester").value;
  state.meta.date=document.getElementById("meta-date").value;
  state.meta.env=document.getElementById("meta-env").value;
  saveState();
}

function downloadBlob(blob,filename){
  const u=URL.createObjectURL(blob);
  const a=document.createElement("a"); a.href=u; a.download=filename;
  document.body.appendChild(a); a.click();
  setTimeout(()=>{URL.revokeObjectURL(u); a.remove();},100);
}

function exportJSON(){
  syncMeta();
  const payload={schema_version:2, meta:state.meta, results:state.results,
    exported_at:new Date().toISOString(), tests_count:TESTS.length};
  downloadBlob(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}),
    `validation_ihm_${state.meta.version}_${state.meta.date}.json`);
}

function exportMarkdown(){
  syncMeta();
  let ok=0,nok=0,na=0;
  for(const t of TESTS){
    const r=state.results[t[0]];
    if(r){ if(r.status==="ok") ok++; else if(r.status==="nok") nok++; else if(r.status==="na") na++; }
  }
  const pending=TESTS.length-ok-nok-na;
  const taux=(ok+nok)>0 ? (100*ok/(ok+nok)).toFixed(1) : "—";
  const lines=[];
  lines.push(`# Validation IHM — ${state.meta.tool} ${state.meta.version}`);
  lines.push("");
  lines.push(`- **Testeur :** ${state.meta.tester||"?"}`);
  lines.push(`- **Date :** ${state.meta.date}`);
  lines.push(`- **Environnement :** ${state.meta.env}`);
  lines.push("");
  lines.push("## Synthese");
  lines.push("");
  lines.push("| Statut | Nombre | % |");
  lines.push("|--------|--------|---|");
  lines.push(`| ✅ OK | ${ok} | ${(100*ok/TESTS.length).toFixed(1)}% |`);
  lines.push(`| ❌ NOK | ${nok} | ${(100*nok/TESTS.length).toFixed(1)}% |`);
  lines.push(`| ➖ NA | ${na} | ${(100*na/TESTS.length).toFixed(1)}% |`);
  lines.push(`| ⏳ En attente | ${pending} | ${(100*pending/TESTS.length).toFixed(1)}% |`);
  lines.push(`| **Total** | **${TESTS.length}** | **100%** |`);
  lines.push("");
  lines.push(`**Taux OK / executes :** ${taux}%`);
  lines.push("");

  const noks=TESTS.filter(t=>state.results[t[0]]?.status==="nok");
  if(noks.length){
    lines.push("## Anomalies (NOK)");
    lines.push("");
    lines.push("| ID | Severite | Fonctionnalite | Commentaire |");
    lines.push("|----|----------|----------------|-------------|");
    for(const [id,,,fn,,,sev] of noks){
      const c=(state.results[id]?.comment||"").replace(/\|/g,"\\|").replace(/\n/g," ");
      lines.push(`| ${id} | ${sev} | ${fn} | ${c} |`);
    }
    lines.push("");
  }

  const blockingNok=noks.some(t=>t[6]==="Bloquant");
  const majorNok=noks.some(t=>t[6]==="Majeur");
  let decision="✅ **GO** — Aucun blocage";
  if(blockingNok) decision="🛑 **NO-GO** — Bloquants NOK";
  else if(majorNok) decision="⚠️ **GO conditionnel** — Majeurs NOK (a corriger)";
  lines.push(`## Décision : ${decision}`);

  downloadBlob(new Blob([lines.join("\n")],{type:"text/markdown"}),
    `validation_ihm_${state.meta.version}_${state.meta.date}.md`);
}

function exportCSV(){
  syncMeta();
  const lines=["ID;Categorie;Exigence;Fonctionnalite;Description;Attendu;Severite;Statut;Commentaire"];
  for(const [id,cat,exig,fn,desc,attendu,sev] of TESTS){
    const r=state.results[id]||{};
    const e=(s)=>`"${String(s||"").replace(/"/g,'""')}"`;
    lines.push([id,cat,exig,fn,desc,attendu,sev,r.status||"",r.comment||""].map(e).join(";"));
  }
  downloadBlob(new Blob(["﻿"+lines.join("\n")],{type:"text/csv"}),
    `validation_ihm_${state.meta.version}_${state.meta.date}.csv`);
}

function importJSON(){ document.getElementById("import-input").click(); }
document.getElementById("import-input").addEventListener("change",(e)=>{
  const f=e.target.files[0]; if(!f) return;
  const r=new FileReader();
  r.onload=(ev)=>{
    try{
      const d=JSON.parse(ev.target.result);
      if(d.meta) state.meta=d.meta;
      if(d.results) state.results=d.results;
      saveState(); render(); alert("Session importee.");
    }catch(err){ alert("Erreur import : "+err.message); }
  };
  r.readAsText(f);
});

function resetSession(){
  if(!confirm("Reinitialiser toute la session ? Statuts et commentaires perdus.")) return;
  state.results={}; saveState(); render();
}

document.getElementById("filter-cat").addEventListener("change",applyFilters);
document.getElementById("filter-sev").addEventListener("change",applyFilters);
document.getElementById("filter-status").addEventListener("change",applyFilters);
document.getElementById("filter-search").addEventListener("input",applyFilters);
document.getElementById("meta-version").addEventListener("change",syncMeta);
document.getElementById("meta-tester").addEventListener("change",syncMeta);
document.getElementById("meta-date").addEventListener("change",syncMeta);
document.getElementById("meta-env").addEventListener("change",syncMeta);

loadState();
render();
window.state=state;
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
