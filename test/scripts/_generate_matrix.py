"""Generateur unique de la matrice Excel de qualification.

Usage:
    python test/scripts/_generate_matrix.py

Cree test/matrice_tests.xlsx avec deux feuilles :
- "Tests" : 60 cas pre-remplis (colonnes obligatoires + commentaires)
- "Synthese" : formules de comptage OK/NOK/NA par categorie

La feuille Tests est concue pour etre :
- Imprimable (largeurs de colonnes calibrees)
- Remplissable manuellement par le testeur (colonnes Statut, Resultat
  obtenu, Testeur, Date, Commentaires)
- Lisible par run_tests.py et compare_outputs.py (lecture readonly)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import (
    Alignment, Border, Font, PatternFill, Side,
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


# ---------------------------------------------------------------------------
# 60 cas de tests (validation utilisateur GO MATRICE)
# ---------------------------------------------------------------------------

TESTS: list[dict[str, Any]] = [
    # ---- IHM : lancement et visibilite ----
    dict(id="T-001", cat="IHM", req="REQ-UI-01", feature="Lancement app",
         desc="Demarrage propre, fenetre 90 % ecran, dark theme",
         prereq="Python 3.9+, deps installees", inp="-",
         expected="Window 90 % ecran, page Toolkit affichee, log 'Application demarree'",
         severity="Majeur"),
    dict(id="T-002", cat="IHM", req="REQ-UI-02", feature="Sidebar visible",
         desc="5 boutons modules + Aide visibles",
         prereq="App lancee", inp="-",
         expected="6 entrees sidebar lisibles", severity="Majeur"),
    dict(id="T-003", cat="IHM", req="REQ-UI-03", feature="DestinationPanel initial",
         desc="run_btn + cancel_btn + progress bar visibles a l'etat initial",
         prereq="App lancee", inp="-",
         expected="Boutons grises mais lisibles (text_disabled distinct) ; barre 14px + label 'Pret - 0%'",
         severity="Bloquant"),
    dict(id="T-004", cat="IHM", req="REQ-UI-04", feature="LogPanel visible",
         desc="Panneau de logs bas-gauche present",
         prereq="App lancee", inp="-",
         expected="LogPanel affiche, scrollable", severity="Majeur"),
    dict(id="T-005", cat="IHM", req="REQ-UI-05", feature="Header reflete page active",
         desc="Titre + description changent au switch de page",
         prereq="App lancee", inp="Clic 'Annotateur' sidebar",
         expected="Titre 'Annotateur PDF' affiche", severity="Mineur"),
    dict(id="T-006", cat="IHM", req="REQ-UI-06", feature="Lisibilite textes",
         desc="Aucun texte sous 11 pt visible (audit ergo)",
         prereq="App lancee", inp="-",
         expected="Inspection visuelle conforme", severity="Mineur"),
    dict(id="T-007", cat="IHM", req="REQ-UI-07", feature="Contraste disabled",
         desc="Boutons grises restent lisibles (palette text_disabled distincte)",
         prereq="App lancee", inp="-",
         expected="text_disabled = #737E91 visible sur les boutons", severity="Majeur"),

    # ---- IHM : raccourcis clavier ----
    dict(id="T-010", cat="IHM", req="REQ-KBD-01", feature="Ctrl+1 toolkit",
         desc="Raccourci Ctrl+1 -> Toolkit", prereq="App lancee, page Extracteur",
         inp="Frappe Ctrl+1", expected="Navigue vers Toolkit", severity="Bloquant"),
    dict(id="T-011", cat="IHM", req="REQ-KBD-02", feature="Ctrl+1 sur page active",
         desc="Flash sidebar quand deja sur Toolkit (audit T-016 origine)",
         prereq="App lancee, sur Toolkit", inp="Frappe Ctrl+1",
         expected="Bouton sidebar 'Boite a outils' flashe ~180ms + log debug 'page deja active'",
         severity="Majeur"),
    dict(id="T-012", cat="IHM", req="REQ-KBD-03", feature="Ctrl+2 extracteur",
         desc="Ctrl+2 -> Extracteur", prereq="App lancee", inp="Ctrl+2",
         expected="Page Extracteur affichee", severity="Bloquant"),
    dict(id="T-013", cat="IHM", req="REQ-KBD-04", feature="Ctrl+3 surlignage",
         desc="Ctrl+3 -> Surlignage", prereq="App lancee", inp="Ctrl+3",
         expected="Page Surlignage affichee", severity="Bloquant"),
    dict(id="T-014", cat="IHM", req="REQ-KBD-05", feature="Ctrl+4 annotateur",
         desc="Ctrl+4 -> Annotateur", prereq="App lancee", inp="Ctrl+4",
         expected="Page Annotateur affichee", severity="Bloquant"),
    dict(id="T-015", cat="IHM", req="REQ-KBD-06", feature="Ctrl+5 renommeur",
         desc="Ctrl+5 -> Renommeur", prereq="App lancee", inp="Ctrl+5",
         expected="Page Renommeur affichee", severity="Bloquant"),
    dict(id="T-016", cat="IHM", req="REQ-KBD-07", feature="Ctrl+6 aide",
         desc="Ctrl+6 -> Aide", prereq="App lancee", inp="Ctrl+6",
         expected="Page Aide affichee", severity="Majeur"),
    dict(id="T-017", cat="IHM", req="REQ-KBD-08", feature="F1 aide",
         desc="F1 -> Aide", prereq="App lancee", inp="F1",
         expected="Page Aide affichee", severity="Mineur"),
    dict(id="T-018", cat="IHM", req="REQ-KBD-09", feature="F5 refresh",
         desc="F5 rafraichit la page courante",
         prereq="App lancee", inp="F5",
         expected="Page rafraichie, log 'Page actualisee'", severity="Mineur"),
    dict(id="T-019", cat="IHM", req="REQ-KBD-10", feature="Ctrl+O ouverture fichiers",
         desc="Ctrl+O ouvre filedialog multi-PDF",
         prereq="App lancee, Toolkit", inp="Ctrl+O + 3 PDFs",
         expected="3 fichiers ajoutes au file_panel", severity="Majeur"),
    dict(id="T-020", cat="IHM", req="REQ-KBD-11", feature="Ctrl+Q quitter",
         desc="Ctrl+Q ferme l'app proprement",
         prereq="App lancee", inp="Ctrl+Q",
         expected="Fenetre fermee, log 'Fermeture de l'application'", severity="Mineur"),
    dict(id="T-021", cat="IHM", req="REQ-KBD-12", feature="AZERTY keysym ampersand",
         desc="Sur layout AZERTY, Ctrl + touche '1' (qui produit '&') doit naviguer",
         prereq="Layout AZERTY", inp="Ctrl + touche 1 AZERTY",
         expected="Navigue vers Toolkit ; log keysym='ampersand'",
         severity="Majeur"),

    # ---- IHM : gestion fichiers ----
    dict(id="T-030", cat="IHM", req="REQ-FILE-01", feature="Bouton +Fichiers",
         desc="Ouvre dialog multi-PDF, ajoute a la liste",
         prereq="Page Toolkit", inp="Selection de 3 PDFs",
         expected="3 items dans liste, compteur '3 fichiers', 'Executer' active",
         severity="Bloquant"),
    dict(id="T-031", cat="IHM", req="REQ-FILE-02", feature="Bouton Dossier",
         desc="Ouvre dialog dossier, ajoute tous PDFs recursivement",
         prereq="Page Toolkit", inp="Dossier de 5 PDFs",
         expected="5 items, compteur '5 fichiers'", severity="Bloquant"),
    dict(id="T-032", cat="IHM", req="REQ-FILE-03", feature="Suppression item",
         desc="Cocher des items + 'Retirer'",
         prereq="3 PDFs en liste", inp="Cocher 1 + clic 'Retirer'",
         expected="2 PDFs restent, compteur a jour", severity="Bloquant"),
    dict(id="T-033", cat="IHM", req="REQ-FILE-04", feature="Vidage liste",
         desc="Bouton 'Vider' vide entierement la liste",
         prereq="5 PDFs en liste", inp="Clic 'Vider'",
         expected="Liste vide, label 'Glissez-deposez', 'Executer' desactive",
         severity="Bloquant"),
    dict(id="T-034", cat="IHM", req="REQ-FILE-05", feature="Toggle Tout/Aucun coherent",
         desc="Le toggle suit l'etat reel des checkboxes",
         prereq="3 PDFs", inp="Cocher 1, puis 2, puis 3 manuellement",
         expected="Bouton passe a 'Aucun' quand tous coches ; revient a 'Tout' apres decoche",
         severity="Mineur"),
    dict(id="T-035", cat="IHM", req="REQ-FILE-06", feature="Affichage titre + taille",
         desc="Chaque item montre nom + taille",
         prereq="1 PDF ajoute", inp="-",
         expected="Item montre nom complet + taille (MB/KB)",
         severity="Majeur"),

    # ---- IHM : run/cancel/progress ----
    dict(id="T-036", cat="IHM", req="REQ-RUN-01", feature="Executer active sur fichier(s)",
         desc="run_btn (panel partage) s'active des le 1er fichier (toutes pages)",
         prereq="Page Toolkit", inp="Ajoute 1 PDF",
         expected="DestinationPanel.run_btn passe a 'normal'", severity="Bloquant"),
    dict(id="T-037", cat="IHM", req="REQ-RUN-02", feature="Annuler active en traitement",
         desc="cancel_btn passe a 'normal' pendant traitement",
         prereq="App lancee", inp="Lance fusion 30 PDFs",
         expected="cancel_btn active pendant l'operation", severity="Bloquant"),
    dict(id="T-038", cat="IHM", req="REQ-RUN-03", feature="Progress bar visible a 0%",
         desc="Bar + label visibles des le demarrage",
         prereq="App lancee", inp="-",
         expected="Bar h=14, track #2F3847 contraste avec panel, label 'Pret - 0%'",
         severity="Bloquant"),
    dict(id="T-039", cat="IHM", req="REQ-RUN-04", feature="Progression met a jour %",
         desc="Label suit le % en cours",
         prereq="Toolkit", inp="Compression 10 PDFs",
         expected="Label affiche 'Compressing X.pdf - 30%' puis 60% puis 100%",
         severity="Majeur"),
    dict(id="T-040", cat="IHM", req="REQ-RUN-05", feature="Reset apres succes",
         desc="Fin OK : run actif, cancel inactif, label 'Termine - 100%'",
         prereq="Toolkit", inp="Fin de fusion reussie",
         expected="Etats UI corrects", severity="Majeur"),
    dict(id="T-041", cat="IHM", req="REQ-RUN-06", feature="Reset apres echec",
         desc="Run reactif, cancel inactif, label 'Echec - 0%'",
         prereq="Toolkit", inp="Fusion incluant input_corrompu.pdf",
         expected="Reset propre, log d'erreur visible", severity="Majeur"),

    # ---- IHM : annulation ----
    dict(id="T-042", cat="IHM", req="REQ-CANCEL-01", feature="Escape pendant traitement",
         desc="Annulation visuelle immediate",
         prereq="Compression 30 PDFs en cours", inp="Frappe Escape",
         expected="cancel_btn grise, label 'Annulation en cours - X%', log warning 'Annulation demandee'",
         severity="Bloquant"),
    dict(id="T-043", cat="IHM", req="REQ-CANCEL-02", feature="Bouton Annuler = Escape",
         desc="Meme effet par clic", prereq="Idem T-042", inp="Clic 'Annuler'",
         expected="Comportement identique T-042", severity="Majeur"),
    dict(id="T-044", cat="IHM", req="REQ-CANCEL-03", feature="Worker honore is_cancelled (compress_batch)",
         desc="Compression batch s'arrete entre 2 fichiers",
         prereq="20 PDFs Toolkit compress", inp="Escape a 30%",
         expected="Log 'Compression batch annulee a 6/20' + results partiels",
         severity="Bloquant"),
    dict(id="T-045", cat="IHM", req="REQ-CANCEL-04", feature="Worker honore is_cancelled (split_by_ranges)",
         desc="Boucle ranges s'arrete entre 2 ranges",
         prereq="PDF 100p, 5 ranges", inp="Escape a 2/5",
         expected="Annulation propre + 2 sorties valides", severity="Majeur"),
    dict(id="T-046", cat="IHM", req="REQ-CANCEL-05", feature="Pre-check is_cancelled (merge)",
         desc="Si Escape avant lancement engine PyMuPDF",
         prereq="5 PDFs queue Merge", inp="Escape immediatement apres 'Executer'",
         expected="Log 'Merge annule avant lancement engine'", severity="Majeur"),

    # ---- Robustesse ----
    dict(id="T-050", cat="Robust", req="REQ-ROBUST-01", feature="Anti-double-clic Executer",
         desc="Pas de double lancement sur 2 clics rapides",
         prereq="5 PDFs Toolkit Merge", inp="2 clics consecutifs <50ms",
         expected="Log 'Traitement deja en cours' ; 1 seul output produit",
         severity="Bloquant"),
    dict(id="T-051", cat="Robust", req="REQ-ROBUST-02", feature="Page inconnue (log enrichi)",
         desc="select_page avec ID invalide : warning + liste pages valides",
         prereq="App lancee", inp="API select_page('inexistante')",
         expected="Log warning + liste pages valides", severity="Mineur"),
    dict(id="T-052", cat="Robust", req="REQ-ROBUST-03", feature="WorkerThread traceback",
         desc="Une exception du target produit traceback complete dans logs",
         prereq="Mock target qui raise", inp="Lancer",
         expected="Log 'WorkerThread target X raised' + stack trace dans LogPanel",
         severity="Mineur"),

    # ---- Parametres ----
    dict(id="T-053", cat="Param", req="REQ-PARAM-01", feature="save_in_origin ON",
         desc="Desactive entry + browse, get_output_dir() -> None",
         prereq="DestinationPanel", inp="Toggle 'Sauvegarder dans dossier d'origine' ON",
         expected="Entry + bouton '...' grises ; get_output_dir() = None",
         severity="Majeur"),
    dict(id="T-054", cat="Param", req="REQ-PARAM-02", feature="save_in_origin OFF",
         desc="Reactive entry + browse",
         prereq="save_in_origin ON", inp="Toggle OFF",
         expected="Entry + browse reactives", severity="Majeur"),
    dict(id="T-055", cat="Param", req="REQ-PARAM-03", feature="max_workers persistance",
         desc="Valeur stockee dans config et relue au demarrage suivant",
         prereq="Sidebar settings", inp="Regler 2 -> fermer -> rouvrir",
         expected="max_workers = 2 a la reouverture", severity="Mineur"),
    dict(id="T-056", cat="Param", req="REQ-PARAM-04", feature="continue_on_error = True",
         desc="Batch continue apres echec d'un fichier",
         prereq="5 PDFs dont 1 corrompu", inp="Compress batch",
         expected="4 OK, 1 KO, batch complet", severity="Majeur"),
    dict(id="T-057", cat="Param", req="REQ-PARAM-05", feature="continue_on_error = False",
         desc="Batch stoppe a la 1ere erreur",
         prereq="Idem T-056", inp="Compress batch",
         expected="Stop a 1er echec, fichiers suivants non traites",
         severity="Majeur"),

    # ---- Entrees ----
    dict(id="T-060", cat="Entree", req="REQ-IN-01", feature="Input nominal PDF",
         desc="Traitement PDF standard", prereq="-", inp="input_nominal.pdf (10 pages)",
         expected="Output coherent", severity="Majeur"),
    dict(id="T-061", cat="Entree", req="REQ-IN-02", feature="Input vide",
         desc="Fichier 0 KB / sans pages", prereq="-", inp="input_vide.pdf",
         expected="Erreur claire, pas de crash", severity="Majeur"),
    dict(id="T-062", cat="Entree", req="REQ-IN-03", feature="Input corrompu",
         desc="Fichier tronque/illisible", prereq="-", inp="input_corrompu.pdf",
         expected="Log erreur, fail propre", severity="Majeur"),
    dict(id="T-063", cat="Entree", req="REQ-IN-04", feature="Mauvais format",
         desc="Refus poli d'un non-PDF", prereq="-", inp="input_mauvais_format.pdf (xlsx renomme)",
         expected="Filedialog filtre OU log erreur", severity="Mineur"),
    dict(id="T-064", cat="Entree", req="REQ-IN-05", feature="Caracteres speciaux UTF-8",
         desc="Path ET contenu UTF-8/Unicode",
         prereq="-", inp="input_caracteres_speciaux.pdf (avec degres, +-, microns, ohms)",
         expected="Traitement OK, sans corruption metadata", severity="Majeur"),
    dict(id="T-065", cat="Entree", req="REQ-IN-06", feature="Chemin avec espaces",
         desc="Pas de quoting casse",
         prereq="-", inp="C:/Mes Docs/test.pdf",
         expected="OK", severity="Majeur"),
    dict(id="T-066", cat="Entree", req="REQ-IN-07", feature="Volume haut 1000 pages",
         desc="Traitement complet sans crash",
         prereq="-", inp="input_volumineux.pdf (>= 1000 pages)",
         expected="OK, duree mesuree (chronometre)", severity="Mineur"),
    dict(id="T-067", cat="Entree", req="REQ-IN-08", feature="PDF protege par mot de passe",
         desc="Detection + message clair", prereq="-", inp="input_protege.pdf",
         expected="Erreur lisible 'PDF protege' dans LogPanel",
         severity="Mineur"),

    # ---- Limites ----
    dict(id="T-068", cat="Limite", req="REQ-LIM-01", feature="Limite basse 1 PDF merge",
         desc="Merge avec 1 seul fichier (= copie)",
         prereq="Toolkit", inp="1 PDF",
         expected="OK ou warning explicite 'Au moins 2 PDFs requis'",
         severity="Mineur"),
    dict(id="T-069", cat="Limite", req="REQ-LIM-02", feature="Limite haute 50 PDFs merge",
         desc="Merge a 50 fichiers",
         prereq="Toolkit", inp="50 PDFs", expected="OK", severity="Mineur"),

    # ---- Sorties ----
    dict(id="T-070", cat="Sortie", req="REQ-OUT-01", feature="Sortie merge = reference",
         desc="Comparaison structurelle vs reference",
         prereq="T-060", inp="Fusion 3 PDFs",
         expected="Output coherent vs ref_T-070_merge.pdf (compare_outputs.py)",
         severity="Majeur"),
    dict(id="T-071", cat="Sortie", req="REQ-OUT-02", feature="Compression effective",
         desc="Output compress < input", prereq="T-060", inp="input_nominal.pdf 10 MB",
         expected="Output <= 7 MB (ratio 30% min)", severity="Mineur"),
    dict(id="T-072", cat="Sortie", req="REQ-OUT-03", feature="Sortie xlsx (extracteur)",
         desc="Structure xlsx coherente",
         prereq="T-060", inp="Extraction xlsx d'annotations",
         expected="Output ouvrable par openpyxl, >= 4 colonnes",
         severity="Majeur"),
    dict(id="T-073", cat="Sortie", req="REQ-OUT-04", feature="Sortie csv (extracteur)",
         desc="CSV UTF-8 parseable",
         prereq="T-060", inp="Extraction csv",
         expected="Output parseable par csv.reader (UTF-8)",
         severity="Mineur"),
    dict(id="T-074", cat="Sortie", req="REQ-OUT-05", feature="Sortie json (extracteur)",
         desc="JSON valide",
         prereq="T-060", inp="Extraction json",
         expected="json.load() succes", severity="Mineur"),
    dict(id="T-075", cat="Sortie", req="REQ-OUT-06", feature="Surlignage non destructif",
         desc="Texte du PDF intact apres surlignage",
         prereq="T-060", inp="Surlignage 5 mots",
         expected="Output ouvre + texte source identique (extract_text)",
         severity="Majeur"),

    # ---- Performance ----
    dict(id="T-080", cat="Perf", req="REQ-PERF-01", feature="Demarrage < 3 s",
         desc="Lancement rapide",
         prereq="Cold start", inp="-",
         expected="< 3 s jusqu'a fenetre prete", severity="Mineur"),
    dict(id="T-081", cat="Perf", req="REQ-PERF-02", feature="IHM reactive en batch",
         desc="UI pas bloquee pendant traitement",
         prereq="Batch 30 PDFs", inp="Clic 'Annuler' pendant traitement",
         expected="Click pris en compte <= 1 s", severity="Majeur"),
    dict(id="T-082", cat="Perf", req="REQ-PERF-03", feature="Compress batch 20 PDFs <= 60 s",
         desc="Performance acceptable",
         prereq="Toolkit", inp="20 PDFs ~5MB chacun",
         expected="Duree totale <= 60 s (hardware standard 2024)",
         severity="Cosmetique"),

    # ---- Regression ----
    dict(id="T-090", cat="Reg", req="REQ-REG-01", feature="Non-regression highlight",
         desc="Output highlight == reference (sample tests)",
         prereq="Inputs+refs presents", inp="Surlignage scenario standard",
         expected="compare_outputs.py highlight -> diff vide ou tolere",
         severity="Majeur"),
    dict(id="T-091", cat="Reg", req="REQ-REG-02", feature="Non-regression merge",
         desc="Output merge ~ reference",
         prereq="Inputs+refs", inp="Merge scenario standard",
         expected="compare_outputs.py merge -> OK", severity="Majeur"),
    dict(id="T-092", cat="Reg", req="REQ-REG-03", feature="Non-regression compress",
         desc="Output compress taille ~ reference (tolerance +-5%)",
         prereq="Inputs+refs", inp="Compress scenario standard",
         expected="Taille output dans +-5% du ref_T-092_compress.pdf",
         severity="Mineur"),
]


# ---------------------------------------------------------------------------
# Styles partages
# ---------------------------------------------------------------------------

HEADER_FILL = PatternFill("solid", fgColor="1B222C")
HEADER_FONT = Font(name="Segoe UI", bold=True, color="FFFFFF", size=11)
CELL_FONT = Font(name="Segoe UI", size=10)
BORDER_THIN = Border(
    left=Side(style="thin", color="C5CDD9"),
    right=Side(style="thin", color="C5CDD9"),
    top=Side(style="thin", color="C5CDD9"),
    bottom=Side(style="thin", color="C5CDD9"),
)
ALIGN_LEFT_WRAP = Alignment(horizontal="left", vertical="top", wrap_text=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")

# Couleurs de fond pour les severites
SEVERITY_FILLS = {
    "Bloquant": PatternFill("solid", fgColor="FDF2F2"),    # rouge tres pale
    "Majeur":   PatternFill("solid", fgColor="FFFBEB"),    # ambre tres pale
    "Mineur":   PatternFill("solid", fgColor="ECFEFF"),    # cyan tres pale
    "Cosmetique": PatternFill("solid", fgColor="F8FAFC"),  # gris tres pale
}

# Couleurs de fond pour les categories (entete de groupe visuel)
CATEGORY_FILLS = {
    "IHM":     PatternFill("solid", fgColor="EFF6FF"),
    "Robust":  PatternFill("solid", fgColor="FDF2F2"),
    "Param":   PatternFill("solid", fgColor="F5F3FF"),
    "Entree":  PatternFill("solid", fgColor="ECFDF5"),
    "Limite":  PatternFill("solid", fgColor="FFFBEB"),
    "Sortie":  PatternFill("solid", fgColor="ECFEFF"),
    "Perf":    PatternFill("solid", fgColor="F8FAFC"),
    "Reg":     PatternFill("solid", fgColor="FDF2F8"),
}

COLUMNS = [
    ("ID_Test",          10),
    ("Categorie",        10),
    ("Exigence liee",    14),
    ("Fonctionnalite",   28),
    ("Description",      48),
    ("Pre-requis",       28),
    ("Donnees entree",   32),
    ("Resultat attendu", 50),
    ("Resultat obtenu",  30),
    ("Statut",           10),
    ("Severite",         12),
    ("Testeur",          14),
    ("Date",             12),
    ("Commentaires",     30),
]


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

def build_tests_sheet(ws) -> None:
    ws.title = "Tests"
    ws.freeze_panes = "A2"

    # Header row
    for col_idx, (label, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=label)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER_THIN
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.row_dimensions[1].height = 28

    # Data rows
    for r, t in enumerate(TESTS, start=2):
        row_values = [
            t["id"], t["cat"], t["req"], t["feature"], t["desc"],
            t["prereq"], t["inp"], t["expected"],
            "",        # Resultat obtenu (a remplir)
            "",        # Statut (a remplir : OK / NOK / NA)
            t["severity"], "", "", "",  # Severite, Testeur, Date, Commentaires
        ]
        for c, value in enumerate(row_values, start=1):
            cell = ws.cell(row=r, column=c, value=value)
            cell.font = CELL_FONT
            cell.alignment = ALIGN_LEFT_WRAP
            cell.border = BORDER_THIN
        # Coloration severite sur la cellule Severite
        sev_cell = ws.cell(row=r, column=11)
        sev_cell.fill = SEVERITY_FILLS.get(t["severity"], PatternFill())
        sev_cell.alignment = ALIGN_CENTER
        # Coloration categorie (cellule Categorie)
        cat_cell = ws.cell(row=r, column=2)
        cat_cell.fill = CATEGORY_FILLS.get(t["cat"], PatternFill())
        cat_cell.alignment = ALIGN_CENTER
        # ID centre
        ws.cell(row=r, column=1).alignment = ALIGN_CENTER
        # Statut centre
        ws.cell(row=r, column=10).alignment = ALIGN_CENTER
        # Date centre
        ws.cell(row=r, column=13).alignment = ALIGN_CENTER

        ws.row_dimensions[r].height = 42

    # Data validation pour Statut : OK / NOK / NA / EN COURS
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(
        type="list",
        formula1='"OK,NOK,NA,EN COURS"',
        allow_blank=True,
    )
    dv.add(f"J2:J{len(TESTS) + 1}")
    ws.add_data_validation(dv)

    # Data validation pour Severite
    dv_sev = DataValidation(
        type="list",
        formula1='"Bloquant,Majeur,Mineur,Cosmetique"',
        allow_blank=True,
    )
    dv_sev.add(f"K2:K{len(TESTS) + 1}")
    ws.add_data_validation(dv_sev)


def build_synthese_sheet(ws, n_tests: int) -> None:
    ws.title = "Synthese"
    last_row = n_tests + 1

    # En-tete
    ws["A1"] = "Synthese de qualification PDF Tools Pro"
    ws["A1"].font = Font(name="Segoe UI", bold=True, size=16, color="1B222C")
    ws.merge_cells("A1:E1")

    ws["A2"] = f"Tests planifies : {n_tests}"
    ws["A2"].font = Font(name="Segoe UI", italic=True, size=11)
    ws.merge_cells("A2:E2")

    # Bloc Statut global
    ws["A4"] = "Statut global"
    ws["A4"].font = HEADER_FONT
    ws["A4"].fill = HEADER_FILL

    statuts = [("OK", "OK"), ("NOK", "NOK"), ("NA", "NA"), ("EN COURS", "EN COURS"), ("Non execute", "")]
    for i, (label, key) in enumerate(statuts):
        row = 5 + i
        ws.cell(row=row, column=1, value=label).font = CELL_FONT
        if key:
            ws.cell(row=row, column=2,
                    value=f'=COUNTIF(Tests!J2:J{last_row},"{key}")').font = CELL_FONT
        else:
            # Non execute = lignes ou Statut est vide
            ws.cell(row=row, column=2,
                    value=f'=COUNTBLANK(Tests!J2:J{last_row})').font = CELL_FONT

    ws.cell(row=10, column=1, value="Taux OK global (%)").font = Font(bold=True)
    ws.cell(row=10, column=2,
            value=f'=IFERROR(ROUND(COUNTIF(Tests!J2:J{last_row},"OK")'
                  f'/(COUNTA(Tests!J2:J{last_row}))*100,1),0)').font = Font(bold=True)

    # Bloc Par categorie
    ws["A12"] = "Par categorie"
    ws["A12"].font = HEADER_FONT
    ws["A12"].fill = HEADER_FILL

    headers = ["Categorie", "Total", "OK", "NOK", "NA", "Taux OK (%)"]
    for c, h in enumerate(headers, start=1):
        cell = ws.cell(row=13, column=c, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = ALIGN_CENTER

    categories = ["IHM", "Robust", "Param", "Entree", "Limite", "Sortie", "Perf", "Reg"]
    for i, cat in enumerate(categories):
        row = 14 + i
        rng_cat = f'Tests!B2:B{last_row}'
        rng_stat = f'Tests!J2:J{last_row}'
        ws.cell(row=row, column=1, value=cat).font = CELL_FONT
        ws.cell(row=row, column=2,
                value=f'=COUNTIF({rng_cat},"{cat}")').font = CELL_FONT
        ws.cell(row=row, column=3,
                value=f'=COUNTIFS({rng_cat},"{cat}",{rng_stat},"OK")').font = CELL_FONT
        ws.cell(row=row, column=4,
                value=f'=COUNTIFS({rng_cat},"{cat}",{rng_stat},"NOK")').font = CELL_FONT
        ws.cell(row=row, column=5,
                value=f'=COUNTIFS({rng_cat},"{cat}",{rng_stat},"NA")').font = CELL_FONT
        ws.cell(row=row, column=6,
                value=(f'=IFERROR(ROUND(COUNTIFS({rng_cat},"{cat}",{rng_stat},"OK")/'
                       f'(COUNTIFS({rng_cat},"{cat}",{rng_stat},"OK")+'
                       f'COUNTIFS({rng_cat},"{cat}",{rng_stat},"NOK"))*100,1),0)')
                ).font = CELL_FONT
        for c in range(1, 7):
            ws.cell(row=row, column=c).alignment = ALIGN_CENTER

    # Bloc Par severite des NOK
    ws["A24"] = "NOK par severite"
    ws["A24"].font = HEADER_FONT
    ws["A24"].fill = HEADER_FILL
    sev_headers = ["Severite", "Nombre NOK"]
    for c, h in enumerate(sev_headers, start=1):
        cell = ws.cell(row=25, column=c, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = ALIGN_CENTER

    for i, sev in enumerate(["Bloquant", "Majeur", "Mineur", "Cosmetique"]):
        row = 26 + i
        ws.cell(row=row, column=1, value=sev).font = CELL_FONT
        ws.cell(row=row, column=2,
                value=f'=COUNTIFS(Tests!K2:K{last_row},"{sev}",Tests!J2:J{last_row},"NOK")'
                ).font = CELL_FONT
        for c in range(1, 3):
            ws.cell(row=row, column=c).alignment = ALIGN_CENTER

    # Bloc Go/No-Go
    ws["A31"] = "Decision"
    ws["A31"].font = HEADER_FONT
    ws["A31"].fill = HEADER_FILL
    ws["A32"] = "NOK Bloquant"
    ws["B32"] = f'=COUNTIFS(Tests!K2:K{last_row},"Bloquant",Tests!J2:J{last_row},"NOK")'
    ws["A33"] = "Decision automatique"
    ws["B33"] = '=IF(B32>0,"NO-GO (Bloquant non corrige)",IF(B10<80,"GO conditionnel (< 80% OK)","GO"))'
    ws["B33"].font = Font(bold=True, size=12)

    # Largeurs
    for col, width in zip("ABCDEF", [22, 14, 12, 12, 12, 14]):
        ws.column_dimensions[col].width = width


def main() -> None:
    out_path = Path(__file__).resolve().parents[1] / "matrice_tests.xlsx"

    wb = Workbook()
    build_tests_sheet(wb.active)
    build_synthese_sheet(wb.create_sheet(), n_tests=len(TESTS))

    wb.save(out_path)
    print(f"OK : {out_path}  ({len(TESTS)} tests)")


if __name__ == "__main__":
    main()
