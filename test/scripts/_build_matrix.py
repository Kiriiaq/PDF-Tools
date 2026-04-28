"""
Generator for matrice_tests.xlsx (52 tests, 14 columns, Synthese sheet).

Re-run this script any time the test catalog changes.  The xlsx is a
derived artefact -- its source of truth is the ``TESTS`` list below.
"""
from __future__ import annotations

from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "matrice_tests.xlsx"


# ---------------------------------------------------------------------------
# Test catalog - SOURCE OF TRUTH
# ---------------------------------------------------------------------------
# Columns: (id, category, req, feature, description, prereq, input, expected,
#           severity)
# The matrix has 14 columns but only 9 are pre-filled.  The 5 remaining
# ("Resultat obtenu", "Statut", "Testeur", "Date", "Commentaires") are left
# empty so the testeur fills them in during execution.
TESTS: list[tuple] = [
    # -------- IHM (10) ---------------------------------------------------
    ("T-001", "IHM", "REQ-PDFT-001", "MainWindow",
     "Navigation sidebar: cliquer chaque entree (toolkit, annotator, highlighter, extractor, renamer, settings, help) change la page active",
     "App lancee",
     "Clics souris sur les 7 entrees",
     "Chaque clic affiche la page correspondante; aucune erreur en log",
     "Majeure"),
    ("T-002", "IHM", "REQ-PDFT-001", "MainWindow",
     "Raccourcis clavier Ctrl+1..Ctrl+6 basculent entre les pages",
     "App lancee",
     "Sequence Ctrl+1, Ctrl+2, ..., Ctrl+6",
     "Chaque raccourci change la page active",
     "Majeure"),
    ("T-003", "IHM", "REQ-PDFT-001", "MainWindow",
     "F1 affiche la page Aide, F5 force un refresh",
     "App lancee",
     "Appui F1 puis F5",
     "F1 navigue vers help, F5 sans erreur",
     "Mineure"),
    ("T-004", "IHM", "REQ-PDFT-002", "MainWindow",
     "Taille minimale de fenetre 1200x700 respectee",
     "App lancee",
     "Tenter de reduire la fenetre sous 1200x700",
     "La fenetre se bloque a 1200x700",
     "Mineure"),
    ("T-005", "IHM", "REQ-PDFT-003", "Settings",
     "Commutation live du theme (Sombre <-> Clair) applique immediatement",
     "Page Settings ouverte",
     "Changer theme via ComboBox",
     "Les couleurs changent sans redemarrer",
     "Mineure"),
    ("T-006", "IHM", "REQ-PDFT-004", "LogPanel",
     "Les messages apparaissent avec couleurs par niveau (INFO/WARNING/ERROR)",
     "App lancee",
     "Declencher un log INFO, WARNING, ERROR via une operation",
     "Les 3 entrees sont visibles avec leurs couleurs",
     "Majeure"),
    ("T-007", "IHM", "REQ-PDFT-005", "FileListPanel",
     "Drag-drop d'un PDF dans la zone ajoute le fichier au batch",
     "Page avec FileListPanel ouverte",
     "Glisser input_nominal.pdf depuis l'Explorateur",
     "Le fichier apparait dans la liste",
     "Majeure"),
    ("T-008", "IHM", "REQ-PDFT-042", "PageReorderPanel",
     "Drag-drop d'une carte page la deplace; boutons </>fonctionnent aussi",
     "Toolkit REORDER selectionne, PDF charge",
     "Glisser la carte #3 vers la position 1",
     "L'ordre dans _order devient [2,0,1,3,...]; _repack visuellement correct",
     "Majeure"),
    ("T-009", "IHM", "REQ-PDFT-007", "ToolTip",
     "Le survol d'un bouton avec tooltip affiche la bulle d'aide",
     "App lancee, tooltip configure",
     "Survoler le bouton concerne > 1s",
     "La bulle apparait puis disparait apres leave",
     "Mineure"),
    ("T-010", "IHM", "REQ-PDFT-008", "WorkflowPanel",
     "ProgressBar et bouton Annuler sont visibles pendant un traitement",
     "Une operation longue lancee (ex. MERGE 5 fichiers)",
     "Observer le panneau pendant 2s",
     "Progress bar anime; bouton Annuler clickable",
     "Majeure"),

    # -------- Parametres (13) -------------------------------------------
    ("T-011", "Parametres", "REQ-PDFT-009", "Highlighter",
     "Pairwise P-H1: case_sensitive=F, whole_word=F, multi_word=F, export_xlsx=F",
     "input_nominal.pdf charge, mots ['test','page']",
     "Lancer surlignage",
     "PDF annote; pas d'export xlsx genere",
     "Majeure"),
    ("T-012", "Parametres", "REQ-PDFT-009", "Highlighter",
     "Pairwise P-H2: case_sensitive=F, whole_word=T, multi_word=T, export_xlsx=T",
     "input_nominal.pdf, mot-expression 'page test'",
     "Lancer surlignage",
     "Expression multi-mot surlignee + export xlsx genere",
     "Majeure"),
    ("T-013", "Parametres", "REQ-PDFT-009", "Highlighter",
     "Pairwise P-H3: case_sensitive=T, whole_word=F, multi_word=T, export_xlsx=F",
     "input_nominal.pdf, mot 'Test'",
     "Lancer surlignage",
     "Seules les occurrences exactes 'Test' surlignees (pas 'test')",
     "Majeure"),
    ("T-014", "Parametres", "REQ-PDFT-009", "Highlighter",
     "Pairwise P-H4: case_sensitive=T, whole_word=T, multi_word=F, export_xlsx=T",
     "input_nominal.pdf, mot 'Test'",
     "Lancer surlignage",
     "Seuls les mots complets 'Test' (pas Testing) surlignes + xlsx",
     "Majeure"),
    ("T-015", "Parametres", "REQ-PDFT-010", "Renamer",
     "Pairwise P-R1: auto_detect=T, handle_duplicates=T, lowercase=F, replace_spaces=F, max_length=0",
     "3 PDF dans inputs",
     "Lancer renommage sans dry_run",
     "Noms derives des metadonnees; doublons -> (2), (3)",
     "Majeure"),
    ("T-016", "Parametres", "REQ-PDFT-010", "Renamer",
     "Pairwise P-R2: auto_detect=T, handle_duplicates=F, lowercase=T, replace_spaces=T, max_length=50",
     "3 PDF dans inputs",
     "Lancer renommage",
     "Noms en minuscule, espaces->_, longueur<=50; collision ecrase",
     "Majeure"),
    ("T-017", "Parametres", "REQ-PDFT-010", "Renamer",
     "Pairwise P-R3: auto_detect=F, handle_duplicates=T, lowercase=T, replace_spaces=F, max_length=50",
     "3 PDF, pattern {title}-{year}",
     "Lancer renommage",
     "Pattern applique, minuscule, max 50 chars, doublons numerotes",
     "Majeure"),
    ("T-018", "Parametres", "REQ-PDFT-010", "Renamer",
     "Pairwise P-R4: auto_detect=F, handle_duplicates=F, lowercase=F, replace_spaces=T, max_length=0",
     "3 PDF, pattern {author}_{title}",
     "Lancer renommage",
     "Pattern applique, espaces->_, pas de limite de longueur",
     "Moyenne"),
    ("T-019", "Parametres", "REQ-PDFT-010", "Renamer",
     "Pairwise P-R5: auto_detect=T, handle_duplicates=T, lowercase=F, replace_spaces=T, max_length=50",
     "3 PDF dans inputs",
     "Lancer renommage",
     "Metadonnees detectees; espaces->_; max 50; doublons numerotes",
     "Moyenne"),
    ("T-020", "Parametres", "REQ-PDFT-041", "Renamer",
     "Pairwise P-R6: auto_detect=F, handle_duplicates=F, lowercase=T, replace_spaces=F, dry_run=T",
     "3 PDF, pattern {title}",
     "Preview (dry_run)",
     "Aucun renommage sur disque; preview affiche les noms cibles",
     "Mineure"),
    ("T-021", "Parametres", "REQ-PDFT-011", "Extractor",
     "Pairwise P-E1: format=xlsx, screenshots=T, context=100, all_fields=F",
     "input_annotations.pdf charge",
     "Lancer extraction",
     "Fichier xlsx + dossier screenshots avec miniatures 100px",
     "Majeure"),
    ("T-022", "Parametres", "REQ-PDFT-011", "Extractor",
     "Pairwise P-E2: format=csv, screenshots=F, context=0, all_fields=T",
     "input_annotations.pdf",
     "Lancer extraction",
     "Fichier csv; tous champs (DOI, Year, Authors, ...) presents",
     "Majeure"),
    ("T-023", "Parametres", "REQ-PDFT-011", "Extractor",
     "Pairwise P-E3: format=json, screenshots=T, context=500, all_fields=F",
     "input_annotations.pdf",
     "Lancer extraction",
     "Fichier json valide + screenshots 500px",
     "Moyenne"),

    # -------- Entrees (8) -----------------------------------------------
    ("T-024", "Entrees", "REQ-PDFT-012", "Highlighter",
     "Entree nominale: PDF standard 3 pages",
     "input_nominal.pdf",
     "Surligner 'page'",
     "Au moins 1 occurrence surlignee par page",
     "Majeure"),
    ("T-025", "Entrees", "REQ-PDFT-013", "All",
     "Entree vide: PDF valide mais 1 page blanche",
     "input_vide.pdf",
     "Surligner 'anything'",
     "0 occurrence mais pas de crash; log approprie",
     "Majeure"),
    ("T-026", "Entrees", "REQ-PDFT-014", "Highlighter",
     "Entree volumineuse: ~100 pages, 20 Mo",
     "input_volumineux.pdf",
     "Surligner 'page'",
     "Traitement termine; progress_bar progresse du 0 au 100%",
     "Majeure"),
    ("T-027", "Entrees", "REQ-PDFT-015", "All",
     "Entree mauvais format: .txt renomme .pdf",
     "input_mauvais_format.pdf",
     "Tenter une operation Toolkit",
     "Erreur loggee; pas de crash; ErrorResult propre",
     "Majeure"),
    ("T-028", "Entrees", "REQ-PDFT-016", "All",
     "Caracteres speciaux dans le nom de fichier",
     "input_eaieuo_special.pdf",
     "Charger dans FileListPanel",
     "Fichier accepte sans deformation du nom; sortie ok",
     "Moyenne"),
    ("T-029", "Entrees", "REQ-PDFT-017", "Toolkit",
     "IMAGES_TO_PDF: entree PNG+JPG mixte",
     "input_nominal.png + input_nominal.jpg",
     "Lancer IMAGES_TO_PDF",
     "PDF 2 pages genere, images preservees",
     "Majeure"),
    ("T-030", "Entrees", "REQ-PDFT-018", "Toolkit",
     "Entree protegee par mot de passe (user: Test123)",
     "input_protege.pdf",
     "Tenter MERGE sans mot de passe",
     "Erreur explicite 'document protected'; pas de crash",
     "Majeure"),
    ("T-031", "Entrees", "REQ-PDFT-019", "Extractor",
     "Entree sans annotation ni DOI",
     "input_nominal.pdf (aucune annotation)",
     "Lancer extraction",
     "Fichier xlsx vide ou avec 0 ligne; pas d'erreur",
     "Moyenne"),

    # -------- Sorties (6) -----------------------------------------------
    ("T-032", "Sorties", "REQ-PDFT-020", "Highlighter",
     "Sortie: PDF valide avec annotations de surlignage",
     "input_nominal.pdf + 1 mot",
     "Surligner puis ouvrir la sortie",
     "PDF s'ouvre; page.annots() contient >=1 highlight",
     "Majeure"),
    ("T-033", "Sorties", "REQ-PDFT-021", "Extractor",
     "Sortie xlsx/csv/json bien formees",
     "input_annotations.pdf",
     "Extraire vers chaque format",
     "xlsx ouvert par openpyxl, csv par pandas, json par json.loads",
     "Majeure"),
    ("T-034", "Sorties", "REQ-PDFT-022", "Renamer",
     "Sortie: fichier renomme selon pattern",
     "input_nominal.pdf, pattern {title}",
     "Lancer renommage",
     "Fichier renomme presente titre extrait en nom",
     "Majeure"),
    ("T-035", "Sorties", "REQ-PDFT-023", "Toolkit",
     "Sortie MERGE: nb pages = somme des pages d'entree",
     "input_nominal.pdf (3p) + input_annotations.pdf (1p)",
     "MERGE",
     "Sortie = 4 pages",
     "Majeure"),
    ("T-036", "Sorties", "REQ-PDFT-024", "Toolkit",
     "Sortie SPLIT: N fichiers individuels",
     "input_volumineux.pdf (100p)",
     "SPLIT page par page",
     "100 fichiers PDF de 1 page chacun",
     "Majeure"),
    ("T-037", "Sorties", "REQ-PDFT-025", "Toolkit",
     "Sortie COMPRESS: plus petite que l'entree",
     "input_volumineux.pdf",
     "COMPRESS qualite normale",
     "Sortie <= entree (meme si marginal); pages preservees",
     "Majeure"),

    # -------- Cas limites (7) -------------------------------------------
    ("T-038", "Cas_limites", "REQ-PDFT-026", "All",
     "Entree corrompue (octets nuls)",
     "input_corrompu.pdf",
     "Tenter une operation",
     "Erreur loggee; pas de crash; ErrorResult",
     "Majeure"),
    ("T-039", "Cas_limites", "REQ-PDFT-027", "Highlighter",
     "Liste de mots vide",
     "input_nominal.pdf + entry vide",
     "Lancer surlignage",
     "Validation UI refuse ou 0 annotation sans erreur",
     "Mineure"),
    ("T-040", "Cas_limites", "REQ-PDFT-028", "Renamer",
     "Pattern invalide {xxx_inexistant}",
     "input_nominal.pdf + pattern {zzz}",
     "Lancer renommage",
     "Fallback sur nom original ou erreur explicite",
     "Mineure"),
    ("T-041", "Cas_limites", "REQ-PDFT-029", "Toolkit",
     "SPLIT d'un PDF de 1 seule page (limite basse)",
     "input_vide.pdf (1 page)",
     "SPLIT page par page",
     "1 seul fichier produit; pas d'erreur",
     "Mineure"),
    ("T-042", "Cas_limites", "REQ-PDFT-030", "Toolkit",
     "MERGE avec 1 seul fichier",
     "input_nominal.pdf seul",
     "MERGE",
     "Fusion no-op: sortie = copie de l'entree",
     "Mineure"),
    ("T-043", "Cas_limites", "REQ-PDFT-031", "Annotator",
     "Coordonnees x,y hors-page",
     "input_nominal.pdf; text='x' x=9999 y=9999",
     "Ajouter annotation",
     "Annotation creee mais clippee ou erreur explicite",
     "Mineure"),
    ("T-044", "Cas_limites", "REQ-PDFT-032", "Extractor",
     "Screenshot context = 0 (limite basse)",
     "input_annotations.pdf; context=0",
     "Extraire avec screenshots",
     "Miniatures 0px ou valeur minimale forcee",
     "Mineure"),

    # -------- Performance (3) -------------------------------------------
    ("T-045", "Performance", "REQ-PDFT-033", "All",
     "PDF 100 pages traite en < 5 min (Highlighter)",
     "input_volumineux.pdf",
     "Chronometrer surlignage de 3 mots",
     "Duree < 300s",
     "Majeure"),
    ("T-046", "Performance", "REQ-PDFT-034", "MainWindow",
     "Memoire en pointe < 500 Mo",
     "Launch + 5 operations sequentielles",
     "Observer via Gestionnaire de taches",
     "RAM max < 500 Mo",
     "Moyenne"),
    ("T-047", "Performance", "REQ-PDFT-035", "Toolkit",
     "COMPRESS: ratio de reduction > 20% sur volumineux",
     "input_volumineux.pdf (~20 Mo)",
     "COMPRESS qualite normale",
     "Taille sortie < 80% taille entree",
     "Moyenne"),

    # -------- Robustesse (3) --------------------------------------------
    ("T-048", "Robustesse", "REQ-PDFT-036", "All",
     "Annulation pendant worker: le bouton Annuler interrompt",
     "Une operation longue en cours",
     "Cliquer Annuler apres 1s",
     "Worker s'arrete; log 'Operation cancelled'",
     "Majeure"),
    ("T-049", "Robustesse", "REQ-PDFT-037", "All",
     "Exception interne loggee mais pas de crash",
     "Declencher une erreur prevue (input manquant)",
     "Lancer operation",
     "Erreur dans logs; fenetre principale toujours vivante",
     "Majeure"),
    ("T-050", "Robustesse", "REQ-PDFT-038", "Toolkit",
     "continue_on_error=T: 1 fichier corrompu, 2 autres OK",
     "[nominal, corrompu, annotations] en batch",
     "Lancer MERGE avec continue_on_error=T",
     "2 fichiers traites; erreur loggee pour le 3eme",
     "Majeure"),

    # -------- Regression (2) --------------------------------------------
    ("T-051", "Regression", "REQ-PDFT-039", "Highlighter",
     "Whole_word utilise page.get_text('words') (pas wrapping par espaces)",
     "input_nominal.pdf, mot 'Test' avec punctuation voisine",
     "Whole_word=T + mot 'Test.'",
     "'Test' suivi de '.' est matche; 'Testing' ne l'est pas",
     "Majeure"),
    ("T-052", "Regression", "REQ-PDFT-040", "Annotator",
     "add_annotation_to_pages ouvre le PDF une seule fois",
     "input_nominal.pdf (3 pages); pages=all",
     "Ajouter annotation sur toutes les pages",
     "Un seul fitz.open(); 3 annotations dans la sortie",
     "Majeure"),
]

HEADERS = [
    "ID_Test", "Categorie", "Exigence_liee", "Fonctionnalite",
    "Description", "Pre_requis", "Donnees_entree", "Resultat_attendu",
    "Resultat_obtenu", "Statut", "Severite", "Testeur", "Date",
    "Commentaires",
]


def _styled(cell, *, bold=False, bg=None, color=None, align=None, wrap=True):
    if bold or color:
        cell.font = Font(bold=bold, color=color or "000000",
                          name="Segoe UI", size=10)
    if bg:
        cell.fill = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(
        horizontal=align or "left",
        vertical="top",
        wrap_text=wrap,
    )
    thin = Side(style="thin", color="BBBBBB")
    cell.border = Border(top=thin, bottom=thin, left=thin, right=thin)


def build_tests_sheet(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "Tests"

    # Header row
    for col_idx, h in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        _styled(cell, bold=True, bg="1F4E78", color="FFFFFF",
                align="center", wrap=False)

    # Data rows
    for row_idx, t in enumerate(TESTS, start=2):
        (tid, cat, req, feat, desc, prereq, entry, expected, severity) = t
        values = [
            tid, cat, req, feat, desc, prereq, entry, expected,
            "", "", severity, "", "", "",
        ]
        for col_idx, v in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=v)
            align = "center" if col_idx in (1, 2, 3, 10, 11, 13) else "left"
            _styled(cell, align=align)

    # Column widths (by letter)
    widths = {
        "A": 9, "B": 13, "C": 16, "D": 14, "E": 42, "F": 26,
        "G": 32, "H": 40, "I": 26, "J": 10, "K": 10, "L": 14,
        "M": 12, "N": 24,
    }
    for letter, w in widths.items():
        ws.column_dimensions[letter].width = w

    # Row heights
    for row in range(2, 2 + len(TESTS)):
        ws.row_dimensions[row].height = 60

    # Freeze header + ID column
    ws.freeze_panes = "C2"

    # Data validation on Statut column (J) + Severite (K)
    from openpyxl.worksheet.datavalidation import DataValidation

    dv_statut = DataValidation(type="list",
                                formula1='"OK,NOK,NA,En cours,A faire"',
                                allow_blank=True)
    dv_statut.add(f"J2:J{1 + len(TESTS)}")
    ws.add_data_validation(dv_statut)

    dv_severity = DataValidation(type="list",
                                  formula1='"Bloquante,Majeure,Moyenne,Mineure"',
                                  allow_blank=True)
    dv_severity.add(f"K2:K{1 + len(TESTS)}")
    ws.add_data_validation(dv_severity)

    # Conditional formatting for Statut column
    green = PatternFill("solid", fgColor="C6EFCE")
    red = PatternFill("solid", fgColor="FFC7CE")
    grey = PatternFill("solid", fgColor="D9D9D9")
    yellow = PatternFill("solid", fgColor="FFEB9C")

    rng = f"J2:J{1 + len(TESTS)}"
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"OK"'], fill=green))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"NOK"'], fill=red))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"NA"'], fill=grey))
    ws.conditional_formatting.add(rng, CellIsRule(
        operator="equal", formula=['"En cours"'], fill=yellow))


def build_synthese_sheet(wb: Workbook) -> None:
    ws = wb.create_sheet("Synthese")
    total = len(TESTS)

    # Title
    ws["A1"] = "Synthese des resultats de qualification"
    ws["A1"].font = Font(bold=True, size=14, name="Segoe UI")
    ws.merge_cells("A1:F1")
    ws["A1"].alignment = Alignment(horizontal="center")

    # Block 1: Synthese globale
    ws["A3"] = "Synthese globale"
    ws["A3"].font = Font(bold=True, size=12)

    labels = [
        ("Tests total", f"={total}"),
        ("Tests OK", f'=COUNTIF(Tests!J2:J{1+total},"OK")'),
        ("Tests NOK", f'=COUNTIF(Tests!J2:J{1+total},"NOK")'),
        ("Tests NA", f'=COUNTIF(Tests!J2:J{1+total},"NA")'),
        ("Tests A faire", f'=COUNTIF(Tests!J2:J{1+total},"A faire")+'
                          f'COUNTIF(Tests!J2:J{1+total},"En cours")+'
                          f'COUNTBLANK(Tests!J2:J{1+total})'),
        ("Taux reussite", f'=IFERROR(COUNTIF(Tests!J2:J{1+total},"OK")/'
                          f'MAX(1,COUNTIF(Tests!J2:J{1+total},"OK")+'
                          f'COUNTIF(Tests!J2:J{1+total},"NOK")),0)'),
    ]
    for i, (label, formula) in enumerate(labels, start=4):
        ws.cell(row=i, column=1, value=label).font = Font(bold=True)
        cell = ws.cell(row=i, column=2, value=formula)
        if "Taux" in label:
            cell.number_format = "0.00%"

    # Block 2: Par categorie
    ws["A11"] = "Par categorie"
    ws["A11"].font = Font(bold=True, size=12)

    headers = ["Categorie", "Total", "OK", "NOK", "NA", "Taux"]
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=12, column=col_idx, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(horizontal="center")

    categories = ["IHM", "Parametres", "Entrees", "Sorties",
                  "Cas_limites", "Performance", "Robustesse", "Regression"]
    for i, cat in enumerate(categories, start=13):
        ws.cell(row=i, column=1, value=cat)
        ws.cell(row=i, column=2,
                value=f'=COUNTIF(Tests!B2:B{1+total},"{cat}")')
        ws.cell(row=i, column=3,
                value=f'=COUNTIFS(Tests!B2:B{1+total},"{cat}",'
                      f'Tests!J2:J{1+total},"OK")')
        ws.cell(row=i, column=4,
                value=f'=COUNTIFS(Tests!B2:B{1+total},"{cat}",'
                      f'Tests!J2:J{1+total},"NOK")')
        ws.cell(row=i, column=5,
                value=f'=COUNTIFS(Tests!B2:B{1+total},"{cat}",'
                      f'Tests!J2:J{1+total},"NA")')
        taux = (f'=IFERROR(COUNTIFS(Tests!B2:B{1+total},"{cat}",'
                f'Tests!J2:J{1+total},"OK")/'
                f'MAX(1,COUNTIFS(Tests!B2:B{1+total},"{cat}",'
                f'Tests!J2:J{1+total},"OK")+'
                f'COUNTIFS(Tests!B2:B{1+total},"{cat}",'
                f'Tests!J2:J{1+total},"NOK")),0)')
        ws.cell(row=i, column=6, value=taux).number_format = "0.00%"

    # Block 3: Anomalies par severite
    ws["A23"] = "Anomalies (NOK) par severite"
    ws["A23"].font = Font(bold=True, size=12)

    severities = ["Bloquante", "Majeure", "Moyenne", "Mineure"]
    for col_idx, h in enumerate(["Severite", "Nombre"], start=1):
        c = ws.cell(row=24, column=col_idx, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(horizontal="center")
    for i, sev in enumerate(severities, start=25):
        ws.cell(row=i, column=1, value=sev)
        ws.cell(row=i, column=2,
                value=f'=COUNTIFS(Tests!K2:K{1+total},"{sev}",'
                      f'Tests!J2:J{1+total},"NOK")')

    # Column widths
    for letter, w in {"A": 22, "B": 14, "C": 10, "D": 10, "E": 10, "F": 12}.items():
        ws.column_dimensions[letter].width = w


def main() -> None:
    wb = Workbook()
    build_tests_sheet(wb)
    build_synthese_sheet(wb)
    wb.save(OUT)
    print(f"Wrote {OUT} ({len(TESTS)} tests)")


if __name__ == "__main__":
    main()
