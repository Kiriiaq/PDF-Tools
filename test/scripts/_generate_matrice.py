"""Génère test/matrice_tests.xlsx + test/validation_ihm.html pour
la qualification PDF Tools Pro v1.1.0-audit.

Structure v2 : les tests sont groupés par **module > opération**
plutôt que par catégorie générique. Chaque test contient une
**micro-description étape par étape** (Étapes à effectuer +
Résultat attendu), ce qui rend la matrice directement exécutable
sans avoir à deviner ce qu'il faut tester.

Hiérarchie :
    Module  : Toolkit / Extracteur / Surligneur / Annotateur /
              Renommeur / Navigation / Performance
    Feature : nom court de l'opération (« Filigrane image »,
              « Protéger », « OCR », etc.)
    Tests   : 2 à 6 tests par feature couvrant UI, paramètres,
              entrées, sorties, cas limites et régression

Format de chaque test :
    (module, feature, sous_titre, etapes, attendu, sev, cat)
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
    "Module",
    "Fonctionnalité",
    "Sous-test",
    "Étapes à effectuer",
    "Résultat attendu",
    "Catégorie",
    "Sévérité",
    "Résultat obtenu",
    "Statut",
    "Testeur",
    "Date",
    "Commentaires",
]

CATEGORIES = ["IHM", "Paramètres", "Entrées", "Sorties", "Cas limites", "Performance", "Robustesse", "Régression"]
SEVERITES = ["Bloquant", "Majeur", "Mineur", "Cosmétique"]


# ============================================================
# Définition des tests par MODULE > FEATURE > SOUS-TEST
# ============================================================


def _navigation() -> list[tuple]:
    M = "Navigation"
    return [
        # Sidebar
        (M, "Sidebar", "Affichage initial", "Lancer l'application.", "La barre latérale gauche affiche 6 entrées : Boîte à outils, Extracteur, Surlignage, Annotateur, Renommeur, Aide.", "IHM", "Bloquant"),
        (M, "Sidebar", "Tooltips", "Survoler chacune des 6 entrées du sidebar.", "Une info-bulle apparaît après ~500 ms avec la description de la page.", "IHM", "Mineur"),
        (M, "Sidebar", "Clic navigation", "Cliquer sur chacune des 6 entrées dans l'ordre.", "Chaque clic affiche la page correspondante. La carte active est mise en surbrillance.", "IHM", "Bloquant"),
        # Raccourcis
        (M, "Raccourcis clavier", "Ctrl+1 Boîte à outils", "Depuis n'importe quelle page, appuyer sur Ctrl+1.", "La page Boîte à outils est affichée immédiatement.", "IHM", "Bloquant"),
        (M, "Raccourcis clavier", "Ctrl+2 Extracteur", "Appuyer sur Ctrl+2.", "La page Extracteur est affichée.", "IHM", "Bloquant"),
        (M, "Raccourcis clavier", "Ctrl+3 Surligneur", "Appuyer sur Ctrl+3.", "La page Surligneur est affichée.", "IHM", "Bloquant"),
        (M, "Raccourcis clavier", "Ctrl+4 Annotateur", "Appuyer sur Ctrl+4.", "La page Annotateur est affichée.", "IHM", "Bloquant"),
        (M, "Raccourcis clavier", "Ctrl+5 Renommeur", "Appuyer sur Ctrl+5.", "La page Renommeur est affichée.", "IHM", "Bloquant"),
        (M, "Raccourcis clavier", "Ctrl+6 Aide", "Appuyer sur Ctrl+6.", "La page Aide est affichée.", "IHM", "Majeur"),
        (M, "Raccourcis clavier", "F1 = Aide", "Appuyer sur F1.", "La page Aide est affichée.", "IHM", "Mineur"),
        (M, "Raccourcis clavier", "F5 actualiser", "Sur n'importe quelle page, appuyer sur F5.", "La page courante se recharge sans crash (les fichiers sélectionnés sont conservés).", "IHM", "Mineur"),
        (M, "Raccourcis clavier", "Ctrl+Q fermer", "Appuyer sur Ctrl+Q.", "L'application se ferme proprement (aucune fenêtre fantôme).", "IHM", "Mineur"),
        (M, "Raccourcis clavier", "Échap annuler", "Lancer une opération longue (compression 100 Mo), pendant l'exécution appuyer sur Échap.", "L'opération s'arrête en moins de 3 s. Un log d'avertissement « Opération annulée » apparaît.", "IHM", "Bloquant"),
        # Sélecteur de fichiers
        (M, "Sélecteur de fichiers", "Bouton Ajouter", "Sur la page Boîte à outils, cliquer sur le bouton « + Fichiers ».", "Une boîte de dialogue s'ouvre, filtrant les fichiers *.pdf.", "IHM", "Bloquant"),
        (M, "Sélecteur de fichiers", "Glisser-déposer", "Faire glisser un fichier PDF depuis l'explorateur Windows vers la zone fichiers.", "Le fichier est ajouté à la liste, le compteur incrémenté.", "IHM", "Majeur"),
        (M, "Sélecteur de fichiers", "Glisser-déposer multiple", "Glisser-déposer 3 PDF simultanément.", "Les 3 fichiers sont ajoutés. Compteur = 3.", "IHM", "Majeur"),
        (M, "Sélecteur de fichiers", "Bouton Retirer", "Charger 3 PDF, en sélectionner 1, cliquer « Retirer ».", "Le fichier sélectionné disparaît. Compteur = 2.", "IHM", "Majeur"),
        (M, "Sélecteur de fichiers", "Bouton Vider", "Charger 3 PDF, cliquer « Vider ».", "La liste devient vide. Compteur = 0. Le bouton Exécuter est grisé.", "IHM", "Majeur"),
        (M, "Sélecteur de fichiers", "Rejet non-PDF", "Essayer de glisser-déposer un fichier .txt.", "Soit le fichier est ignoré, soit un message d'avertissement apparaît dans les logs.", "IHM", "Majeur"),
        # Panneau destination
        (M, "Panneau destination", "Bouton Parcourir", "Cliquer sur le bouton « Parcourir » du panneau destination.", "Une boîte de dialogue de sélection de dossier s'ouvre.", "IHM", "Bloquant"),
        (M, "Panneau destination", "Exécuter grisé sans fichier", "Sans charger de fichier, vérifier l'état du bouton Exécuter.", "Le bouton est grisé (disabled), survol affiche pourquoi.", "IHM", "Bloquant"),
        (M, "Panneau destination", "Exécuter actif", "Charger 1 PDF et sélectionner une opération.", "Le bouton Exécuter devient actif (cliquable).", "IHM", "Bloquant"),
        (M, "Panneau destination", "Barre de progression", "Lancer une opération de compression sur un PDF de 50 Mo.", "La barre progresse de 0 % à 100 % de manière fluide, le pourcentage est affiché.", "IHM", "Majeur"),
        # Panneau logs
        (M, "Panneau logs", "Niveaux colorés", "Forcer une opération en échec (PDF corrompu).", "Le LogPanel affiche : info en blanc, warning en orange, error en rouge, success en vert.", "IHM", "Mineur"),
        (M, "Panneau logs", "Bouton Effacer", "Avec des logs présents, cliquer sur « Effacer ».", "Le panneau de logs devient vide.", "IHM", "Mineur"),
        (M, "Panneau logs", "Bouton Exporter", "Avec des logs présents, cliquer sur « Exporter ».", "Une boîte « Enregistrer sous » s'ouvre, génère un .txt valide.", "IHM", "Mineur"),
    ]


def _toolkit_organiser() -> list[tuple]:
    M = "Boîte à outils → Organiser"
    return [
        # Fusionner
        (M, "Fusionner", "Fusion nominale", "Charger 3 PDF, sélectionner « Fusionner », cliquer Exécuter.", "Un fichier merged.pdf est créé dans le dossier de sortie. Il contient les pages des 3 PDF dans l'ordre.", "IHM", "Bloquant"),
        (M, "Fusionner", "Fusion 1 fichier", "Charger 1 seul PDF, cliquer Fusionner.", "Soit un warning « au moins 2 fichiers requis », soit le fichier est copié tel quel.", "Cas limites", "Mineur"),
        (M, "Fusionner", "Ordre préservé", "Charger A.pdf (2p), B.pdf (3p), C.pdf (1p) dans cet ordre, fusionner.", "Le résultat a 6 pages : 2 de A + 3 de B + 1 de C.", "Sorties", "Majeur"),
        (M, "Fusionner", "Non-régression", "Fusionner toujours les mêmes 2 PDF nominaux.", "Le fichier résultant est strictement identique à la référence golden master.", "Régression", "Majeur"),
        # Diviser
        (M, "Diviser", "Une page par fichier", "Charger un PDF de 5 pages, choisir « Pages par fichier = 1 ».", "5 fichiers sont créés, chacun avec 1 page.", "IHM", "Bloquant"),
        (M, "Diviser", "Plusieurs pages par fichier", "PDF de 10 pages, « Pages par fichier = 3 ».", "4 fichiers : 3+3+3+1 pages.", "Paramètres", "Majeur"),
        (M, "Diviser", "PDF d'1 seule page", "Charger un PDF d'1 page, diviser.", "1 fichier identique à l'original.", "Cas limites", "Mineur"),
        # Diviser par signets (T8)
        (M, "Diviser par signets", "TOC niveau 1", "Charger un PDF avec table des matières (input_with_toc.pdf), niveau = 1, exécuter.", "Autant de PDF créés que de sections de niveau 1 dans le TOC. Chaque PDF est nommé d'après le titre du signet.", "Paramètres", "Majeur"),
        (M, "Diviser par signets", "TOC niveau 2", "Même PDF, niveau = 2.", "Plus de fichiers créés que niveau 1 (sous-sections).", "Paramètres", "Mineur"),
        (M, "Diviser par signets", "PDF sans TOC", "Charger un PDF sans signets, exécuter.", "Erreur explicite « Aucun signet au niveau demandé » dans les logs.", "Cas limites", "Majeur"),
        (M, "Diviser par signets", "Non-régression", "Exécuter sur input_with_toc.pdf en niveau 1.", "Les N PDF produits sont identiques aux références golden master.", "Régression", "Majeur"),
        # Diviser par taille (T9)
        (M, "Diviser par taille", "Préset 25 Mo", "Charger input_volumineux.pdf (~100 Mo), choisir « 25 Mo ».", "4 à 5 fichiers créés, chacun ≤ 25 Mo.", "Paramètres", "Majeur"),
        (M, "Diviser par taille", "Préset 10 Mo (Gmail)", "Même PDF, choisir « 10 Mo ».", "10 fichiers ou plus, chacun ≤ 10 Mo.", "Paramètres", "Mineur"),
        (M, "Diviser par taille", "Taille personnalisée", "PDF 50 Mo, saisir 7 Mo dans le champ.", "Environ 8 fichiers ≤ 7 Mo.", "Paramètres", "Mineur"),
        (M, "Diviser par taille", "Page seule > limite", "PDF avec 1 page très lourde > 25 Mo, choisir 25 Mo.", "L'application crée un fichier contenant cette page (dépassement accepté avec warning).", "Cas limites", "Mineur"),
        # Diviser par regex (T10)
        (M, "Diviser par regex", "Motif simple", "Charger un PDF concaténant 3 factures, saisir « ^FACTURE N°(\\d+) ».", "3 fichiers créés, nommés d'après le numéro capturé (ex. 001.pdf).", "Paramètres", "Majeur"),
        (M, "Diviser par regex", "Champ vide", "Lancer sans saisir de motif.", "Erreur « Motif regex requis » dans les logs, pas de crash.", "Cas limites", "Majeur"),
        (M, "Diviser par regex", "Motif invalide", "Saisir « [abc( » (regex mal formée), exécuter.", "Erreur explicite mentionnant « Expression régulière invalide ».", "Cas limites", "Majeur"),
        (M, "Diviser par regex", "Aucune correspondance", "Saisir un motif qui ne matche aucun texte.", "Erreur « Aucune correspondance trouvée », aucun fichier produit.", "Cas limites", "Mineur"),
        # Imposition N-up (T11)
        (M, "Imposition N-up", "4 pages par feuille", "PDF de 16 pages, n = 4, format A4.", "4 feuilles A4 contenant chacune 4 mini-pages disposées en grille.", "Paramètres", "Majeur"),
        (M, "Imposition N-up", "16 pages par feuille", "Même PDF, n = 16.", "1 feuille A4 contenant les 16 pages en grille 4×4.", "Paramètres", "Mineur"),
        (M, "Imposition N-up", "2 pages côte à côte", "PDF de 8 pages, n = 2.", "4 feuilles avec 2 pages côte à côte.", "Paramètres", "Mineur"),
        # Livret
        (M, "Livret", "Booklet A4 8 pages", "Charger un PDF de 8 pages, format A4, lancer Livret.", "Un PDF avec 4 feuilles A4 en imposition livret (ordre 8,1,2,7,6,3,4,5).", "Sorties", "Majeur"),
        (M, "Livret", "Format Letter", "Même PDF, format Letter.", "Imposition équivalente au format US Letter.", "Paramètres", "Mineur"),
        # Réorganiser
        (M, "Réorganiser", "Glisser-déposer", "PDF 5 pages, page Réorganiser, glisser page 1 à la fin.", "Le widget affiche 2,3,4,5,1. Exécuter produit un PDF dans ce nouvel ordre.", "IHM", "Majeur"),
        # Extraire pages
        (M, "Extraire pages", "Page unique", "PDF 10 pages, saisir « 5 », exécuter.", "Un PDF d'1 page contenant uniquement la page 5.", "IHM", "Majeur"),
        (M, "Extraire pages", "Plage", "Saisir « 1-3,5,7-9 ».", "Un PDF contenant les pages 1,2,3,5,7,8,9.", "Paramètres", "Majeur"),
        (M, "Extraire pages", "Hors limite", "PDF 5 pages, saisir « 99 ».", "Warning dans les logs, aucun fichier ou fichier vide.", "Cas limites", "Majeur"),
        # Supprimer pages
        (M, "Supprimer pages", "Suppression simple", "PDF 10 pages, saisir « 1,5,10 ».", "Un PDF de 7 pages (originale - les pages 1, 5, 10).", "IHM", "Majeur"),
        # Rotation
        (M, "Rotation", "90° toutes les pages", "PDF nominal, angle = 90°, plage = vide (toutes).", "Toutes les pages pivotent à 90°.", "Paramètres", "Majeur"),
        (M, "Rotation", "180° page 1 seulement", "Angle = 180°, plage = « 1 ».", "Seule la page 1 pivote.", "Paramètres", "Mineur"),
    ]


def _toolkit_optimiser() -> list[tuple]:
    M = "Boîte à outils → Optimiser"
    return [
        # Compresser
        (M, "Compresser", "Niveau Faible", "Charger un PDF avec images (50 Mo), niveau Faible, exécuter.", "Taille de sortie environ -10 %. Qualité visuelle inchangée.", "Paramètres", "Majeur"),
        (M, "Compresser", "Niveau Moyen", "Même PDF, niveau Moyen.", "Taille de sortie environ -30 %. Qualité acceptable.", "Paramètres", "Majeur"),
        (M, "Compresser", "Niveau Fort", "Même PDF, niveau Fort.", "Taille de sortie environ -50 %. Images visiblement dégradées mais lisibles.", "Paramètres", "Majeur"),
        (M, "Compresser", "Qualité d'images", "Régler le slider à 50, niveau Moyen.", "La compression respecte le seuil. Pas de crash.", "Paramètres", "Mineur"),
        (M, "Compresser", "PDF déjà compressé", "Compresser un PDF déjà optimisé.", "Taille presque inchangée, aucune erreur.", "Cas limites", "Mineur"),
        (M, "Compresser", "Non-régression", "Compresser input_nominal.pdf niveau Moyen.", "Taille de sortie à ±5 % de la référence.", "Régression", "Majeur"),
        # OCR
        (M, "OCR", "PDF scanné", "Charger input_scanned.pdf, langues = fra+eng, DPI = 300, exécuter.", "Le PDF de sortie est cherchable : `page.get_text()` retourne du texte non vide.", "Paramètres", "Majeur"),
        (M, "OCR", "Langue française seule", "Même PDF, langues = fra.", "OCR effectué, texte français correctement reconnu.", "Paramètres", "Mineur"),
        (M, "OCR", "DPI 150 rapide", "Même PDF, DPI = 150.", "OCR plus rapide mais précision réduite. Sortie cherchable.", "Performance", "Mineur"),
        (M, "OCR", "Page déjà cherchable", "PDF nominal déjà cherchable, lancer OCR.", "Pages ignorées, message « X page(s) sautée(s) ».", "Cas limites", "Mineur"),
        (M, "OCR", "Tesseract absent", "Sans Tesseract installé, lancer OCR.", "Erreur actionnable « OCR indisponible : Tesseract requis ».", "Robustesse", "Majeur"),
        # Réparer
        (M, "Réparer", "PDF corrompu léger", "Charger input_corrompu.pdf, lancer Réparer.", "Le PDF est réparé et lisible, ou erreur explicite si non récupérable.", "Robustesse", "Majeur"),
        (M, "Réparer", "PDF sain", "Lancer Réparer sur input_nominal.pdf.", "Pas de modification, message « Aucune réparation nécessaire ».", "Cas limites", "Mineur"),
        # Info PDF
        (M, "Info PDF", "Analyse standard", "Charger un PDF nominal, lancer Info PDF, format JSON.", "Un .json est créé contenant page_count, file_size, metadata, etc.", "Sorties", "Majeur"),
        (M, "Info PDF", "Export HTML", "Même PDF, format HTML.", "Un .html est créé avec mise en forme.", "Paramètres", "Mineur"),
        (M, "Info PDF", "PDF chiffré", "Charger input_protege.pdf, lancer Info PDF.", "Indication « PDF chiffré », info partielle.", "Cas limites", "Mineur"),
    ]


def _toolkit_convertir() -> list[tuple]:
    M = "Boîte à outils → Convertir"
    return [
        # PDF → Images
        (M, "PDF → Images", "Format PNG", "Charger un PDF 5 pages, format = PNG, DPI = 300.", "5 fichiers .png créés (un par page).", "IHM", "Majeur"),
        (M, "PDF → Images", "Format JPEG", "Même PDF, format = JPEG.", "5 fichiers .jpg, taille plus faible que PNG.", "Paramètres", "Mineur"),
        (M, "PDF → Images", "DPI personnalisé", "DPI = 150 vs 600.", "Taille des images 4x plus petite à 150 qu'à 600.", "Paramètres", "Mineur"),
        # Images → PDF
        (M, "Images → PDF", "Bundle PNG", "Charger 3 images PNG, lancer.", "Un PDF de 3 pages créé.", "IHM", "Majeur"),
        (M, "Images → PDF", "Mix formats", "Charger 1 PNG + 1 JPG + 1 BMP.", "PDF de 3 pages.", "Entrées", "Mineur"),
        # PDF → Excel (T2)
        (M, "PDF → Excel", "Stratégie Auto", "Charger input_tables.pdf, stratégie Auto.", "Un .xlsx créé avec autant d'onglets que de tableaux détectés.", "Paramètres", "Majeur"),
        (M, "PDF → Excel", "Stratégie Bordures", "Même PDF, stratégie Bordures.", "Tables avec lignes visibles correctement extraites.", "Paramètres", "Majeur"),
        (M, "PDF → Excel", "Stratégie Espacement", "Même PDF, stratégie Espacement.", "Tables sans bordures détectées par alignement spatial.", "Paramètres", "Mineur"),
        (M, "PDF → Excel", "PDF sans tables", "Charger input_nominal.pdf, exécuter.", "Un .xlsx créé avec onglet « Aucune_table » expliquant.", "Cas limites", "Mineur"),
        (M, "PDF → Excel", "pdfplumber absent", "Sans pdfplumber installé, exécuter.", "Erreur « Extraction de tables indisponible : pdfplumber requis ».", "Robustesse", "Majeur"),
        # PDF → Markdown (T3)
        (M, "PDF → Markdown", "Conversion standard", "Charger input_nominal.pdf, sans options.", "Un .md créé avec hiérarchie de titres, paragraphes et listes.", "Paramètres", "Majeur"),
        (M, "PDF → Markdown", "Avec images", "Cocher « Extraire les images », exécuter.", "Un dossier {nom}_assets/ créé avec les images, référencées dans le .md.", "Paramètres", "Mineur"),
        (M, "PDF → Markdown", "Un fichier par page", "Cocher « Un fichier .md par page », PDF 10 pages.", "10 fichiers .md créés.", "Paramètres", "Mineur"),
        # PDF/A (T4)
        (M, "PDF → PDF/A", "Niveau 2b (défaut)", "Charger input_nominal.pdf, niveau = 2b.", "Un PDF/A créé avec XMP `pdfaid:part=2`, `pdfaid:conformance=B`.", "Paramètres", "Majeur"),
        (M, "PDF → PDF/A", "Niveau 1b strict", "Même PDF, niveau = 1b.", "XMP `pdfaid:part=1`.", "Paramètres", "Majeur"),
        (M, "PDF → PDF/A", "Niveau 3b avec PJ", "Niveau = 3b.", "XMP `pdfaid:part=3` autorisant les pièces jointes.", "Paramètres", "Mineur"),
        (M, "PDF → PDF/A", "pikepdf absent", "Sans pikepdf, exécuter.", "Erreur « PDF/A indisponible : pikepdf requis ».", "Robustesse", "Majeur"),
        # Office
        (M, "PDF → Word", "Conversion .docx", "Charger un PDF, lancer.", "Un .docx créé, texte préservé.", "Sorties", "Mineur"),
        (M, "PDF → PowerPoint", "Conversion .pptx", "Charger un PDF, lancer.", "Un .pptx créé, chaque page = 1 diapositive.", "Sorties", "Mineur"),
        (M, "Excel → PDF", "Conversion nominale", "Charger un .xlsx, lancer.", "Un PDF créé avec le contenu Excel.", "Sorties", "Mineur"),
        (M, "Web → PDF", "URL valide", "Saisir https://exemple.fr, lancer.", "Un PDF créé à partir de la page web.", "Sorties", "Mineur"),
    ]


def _toolkit_extraire() -> list[tuple]:
    M = "Boîte à outils → Extraire"
    return [
        (M, "Extraire images", "Extraction standard", "PDF avec 5 images, lancer.", "5 fichiers .png créés dans un sous-dossier.", "IHM", "Majeur"),
        (M, "Extraire images", "PDF sans images", "input_nominal.pdf, lancer.", "Message « Aucune image trouvée », aucun fichier créé.", "Cas limites", "Mineur"),
        (M, "Extraire texte", "Format TXT", "PDF nominal, format = txt.", "Un .txt avec tout le contenu textuel.", "IHM", "Majeur"),
        (M, "Extraire texte", "Format JSON", "Même PDF, format = json.", "Un .json structuré par page.", "Paramètres", "Mineur"),
        (M, "Champs formulaire", "PDF avec formulaire", "Charger input_formulaire.pdf, lancer.", "Un .xlsx listant tous les champs (nom, type, valeur, requis).", "IHM", "Majeur"),
        (M, "Champs formulaire", "PDF sans formulaire", "input_nominal.pdf, lancer.", "Fichier vide ou message « Aucun champ ».", "Cas limites", "Mineur"),
    ]


def _toolkit_securiser() -> list[tuple]:
    M = "Boîte à outils → Sécuriser"
    return [
        # Protéger
        (M, "Protéger", "Mot de passe utilisateur", "Charger un PDF, saisir mot de passe = « test123 », lancer.", "Le PDF de sortie demande « test123 » à l'ouverture.", "IHM", "Bloquant"),
        (M, "Protéger", "Mot de passe propriétaire", "Saisir mots de passe utilisateur ET propriétaire différents.", "Les deux protections sont actives.", "Paramètres", "Majeur"),
        (M, "Protéger", "Sans mot de passe", "Laisser le champ vide, lancer.", "Erreur ou warning « Mot de passe requis ».", "Cas limites", "Majeur"),
        # Déverrouiller
        (M, "Déverrouiller", "Bon mot de passe", "Charger un PDF protégé, saisir le bon mot de passe.", "Un PDF déverrouillé est créé, ouvrable sans mot de passe.", "IHM", "Bloquant"),
        (M, "Déverrouiller", "Mauvais mot de passe", "Charger PDF protégé, saisir un faux mot de passe.", "Erreur « Mot de passe incorrect », aucun fichier créé.", "Cas limites", "Majeur"),
        (M, "Déverrouiller", "PDF non protégé", "Charger un PDF nominal, saisir un mot de passe quelconque.", "Message « PDF n'est pas protégé », fichier copié tel quel.", "Cas limites", "Mineur"),
        # Filigrane (texte)
        (M, "Filigrane texte", "Filigrane simple", "Charger un PDF, saisir « CONFIDENTIEL », opacité 30 %.", "Texte CONFIDENTIEL apparaît en diagonale sur chaque page.", "IHM", "Majeur"),
        (M, "Filigrane texte", "Opacité maximale", "Opacité 100 %.", "Texte parfaitement opaque, recouvrant le contenu.", "Paramètres", "Mineur"),
        (M, "Filigrane texte", "Texte avec accents", "Saisir « © 2026 — Société Anonyme ».", "Caractères spéciaux correctement rendus.", "Entrées", "Mineur"),
        (M, "Filigrane texte", "Non-régression", "Filigrane « TEST » sur input_nominal.pdf.", "PDF identique à la référence golden master.", "Régression", "Majeur"),
        # Filigrane image (T22)
        (M, "Filigrane image", "Logo PNG centré", "Charger un PDF, importer logo.png, ancrage = Centre, échelle 0.5.", "Le logo apparaît au centre de chaque page à 50 % de la largeur.", "IHM", "Majeur"),
        (M, "Filigrane image", "Ancrage Haut-Gauche", "Mêmes paramètres, ancrage = Haut-Gauche.", "Logo positionné en haut à gauche.", "Paramètres", "Mineur"),
        (M, "Filigrane image", "Mode mosaïque", "Cocher « Mode mosaïque ».", "Logo répété en motif sur toute la page (anti-copie).", "Paramètres", "Mineur"),
        (M, "Filigrane image", "Image inexistante", "Saisir un chemin invalide.", "Erreur explicite « Image inexistante », aucun fichier produit.", "Cas limites", "Majeur"),
        (M, "Filigrane image", "JPG opaque", "Importer un logo.jpg, exécuter.", "Logo appliqué même sans transparence.", "Entrées", "Mineur"),
        # Retirer filigrane (T23)
        (M, "Retirer filigrane", "Mode Sûr (PDF Tools)", "Charger un PDF avec filigrane PDF Tools tagué, mode Sûr.", "Le filigrane tagué disparaît, autres contenus préservés.", "IHM", "Majeur"),
        (M, "Retirer filigrane", "Mode Heuristique", "PDF avec un filigrane non tagué, mode Heuristique.", "Les images récurrentes (≥80 % des pages) sont retirées.", "Paramètres", "Mineur"),
        (M, "Retirer filigrane", "Aucun filigrane", "PDF nominal sans filigrane.", "Aucune modification, message « Aucun filigrane détecté ».", "Cas limites", "Mineur"),
        # Métadonnées
        (M, "Métadonnées", "Édition titre/auteur", "Charger un PDF, saisir Titre = « Mon doc » et Auteur = « Moi ».", "Le PDF de sortie a ces métadonnées (vérifier via Info PDF).", "IHM", "Majeur"),
        (M, "Métadonnées", "Caractères UTF-8", "Saisir Titre = « Étude ± μ Ω ».", "Métadonnées correctement encodées en UTF-8.", "Entrées", "Mineur"),
        (M, "Métadonnées", "Champs vides", "Laisser tous les champs vides.", "Warning « Aucune métadonnée à modifier ».", "Cas limites", "Mineur"),
        # XMP (T24)
        (M, "Métadonnées XMP", "Dublin Core", "Remplir Titre/Auteur/Sujet, lancer XMP.", "XMP contient `dc:title`, `dc:creator`, `dc:subject` lisibles.", "Paramètres", "Majeur"),
        (M, "Métadonnées XMP", "Licence CC-BY", "Choisir CC-BY dans le menu.", "XMP contient les nœuds `xmpRights:Marked=True` + URL CC-BY.", "Paramètres", "Mineur"),
        (M, "Métadonnées XMP", "Sans licence", "Laisser licence à « Aucune ».", "XMP DC écrit, pas de nœud licence.", "Cas limites", "Mineur"),
    ]


def _extracteur() -> list[tuple]:
    M = "Extracteur d'annotations"
    return [
        # Extraction de base
        (M, "Extraction", "PDF avec annotations", "Charger input_annotations.pdf, format = xlsx, lancer.", "Un .xlsx créé avec une ligne par annotation, colonnes standard.", "IHM", "Bloquant"),
        (M, "Extraction", "PDF sans annotations", "Charger input_nominal.pdf, lancer.", "Message « Aucune annotation trouvée », aucun .xlsx créé.", "Cas limites", "Mineur"),
        (M, "Extraction", "Toggle désactivé", "Désactiver le toggle « Extraire les annotations », lancer.", "Warning « Activez le toggle pour extraire ».", "IHM", "Majeur"),
        # Formats d'export
        (M, "Export Excel", "26 colonnes complètes", "Cocher « Inclure tous les champs ».", "Le .xlsx contient 26 colonnes au lieu de ~10.", "Sorties", "Majeur"),
        (M, "Export CSV", "Encodage UTF-8", "Format = csv, ouvrir dans Excel.", "Caractères accentués corrects (BOM UTF-8).", "Sorties", "Majeur"),
        (M, "Export JSON", "Schéma valide", "Format = json.", "JSON parsable, structuré par page.", "Sorties", "Mineur"),
        # Markdown (E2)
        (M, "Export Markdown", "Variante Obsidian", "Format = markdown, variante = Obsidian.", "Le .md contient des wikilinks `[[...]]` et un frontmatter YAML.", "Paramètres", "Majeur"),
        (M, "Export Markdown", "Variante Notion", "Variante = Notion.", "Format adapté à Notion (tableau de blocs avec propriétés).", "Paramètres", "Mineur"),
        (M, "Export Markdown", "Variante Standard", "Variante = Standard.", "Markdown générique sans extensions spécifiques.", "Paramètres", "Mineur"),
        (M, "Export Markdown", "Liens pdftools://", "Cocher « Liens pdftools:// », exécuter.", "Le .md contient des liens `[Page 5](pdftools://...)`.", "Paramètres", "Mineur"),
        # Captures d'écran
        (M, "Captures d'écran", "Inclure captures", "Cocher « Inclure les captures d'écran », contexte = 300px.", "Un dossier screenshots/ créé avec une image par annotation.", "IHM", "Mineur"),
        (M, "Captures d'écran", "Contexte étendu", "Régler le slider à 500px.", "Captures plus larges (zone contextuelle plus grande).", "Paramètres", "Mineur"),
        # Filtres (E5)
        (M, "Filtres", "Filtre par auteur", "Saisir « alice » dans Auteurs.", "Seules les annotations d'alice sont exportées.", "Paramètres", "Majeur"),
        (M, "Filtres", "Plusieurs auteurs", "Saisir « alice,bob ».", "Annotations d'alice OU bob exportées.", "Paramètres", "Mineur"),
        (M, "Filtres", "Filtre regex", "Saisir « important » dans le motif.", "Seules les annotations dont le contenu contient « important » sont exportées.", "Paramètres", "Majeur"),
        (M, "Filtres", "Filtres combinés", "Saisir auteur + regex.", "Application des deux filtres en ET logique.", "Paramètres", "Majeur"),
        # URI handler (E9)
        (M, "Gestionnaire URI", "Activation handler", "Cliquer sur « Activer les liens pdftools:// ».", "Message succès « Gestionnaire pdftools:// enregistré dans Windows ».", "IHM", "Mineur"),
        (M, "Gestionnaire URI", "Droits insuffisants", "Sans droits admin, cliquer Activer.", "Warning « Échec de l'enregistrement (droits insuffisants) ».", "Robustesse", "Mineur"),
    ]


def _surligneur() -> list[tuple]:
    M = "Surligneur"
    return [
        # Liste manuelle
        (M, "Liste manuelle", "Ajouter mot", "Cliquer sur « + », saisir « important » + couleur Jaune.", "Une nouvelle ligne apparaît dans la liste avec swatch jaune.", "IHM", "Bloquant"),
        (M, "Liste manuelle", "Retirer mot", "Sélectionner une ligne, cliquer « - ».", "La ligne disparaît.", "IHM", "Majeur"),
        (M, "Liste manuelle", "Surligner 5 mots", "Ajouter 5 mots distincts avec couleurs variées.", "Le PDF de sortie a les 5 mots surlignés avec leurs couleurs respectives.", "IHM", "Bloquant"),
        # 4 styles (H5)
        (M, "Style", "Surligner (highlight)", "Style = Surligner.", "Mots avec fond coloré.", "Paramètres", "Bloquant"),
        (M, "Style", "Souligner (underline)", "Style = Souligner.", "Mots avec trait sous le texte.", "Paramètres", "Majeur"),
        (M, "Style", "Barrer (strikeout)", "Style = Barrer.", "Mots avec trait au travers.", "Paramètres", "Majeur"),
        (M, "Style", "Onduler (squiggly)", "Style = Onduler.", "Mots avec trait ondulé (correction orthographique).", "Paramètres", "Mineur"),
        # Options recherche
        (M, "Options", "Sensible à la casse", "Cocher « Sensible à la casse », mot = « Test » sur un PDF contenant « test ».", "Aucun match (T majuscule ≠ t minuscule).", "Paramètres", "Majeur"),
        (M, "Options", "Mots entiers", "Cocher « Mots entiers », mot = « droit » sur un PDF contenant « droite ».", "Aucun match (mot doit être entier).", "Paramètres", "Majeur"),
        (M, "Options", "1ʳᵉ occurrence par page", "Cocher l'option, mot = « le » sur un PDF en français.", "Une seule occurrence surlignée par page.", "Paramètres", "Mineur"),
        (M, "Options", "Limite d'occurrences", "Régler le slider à 50, mot très fréquent.", "Maximum 50 surlignages par fichier.", "Paramètres", "Mineur"),
        # Profils builtin (H1)
        (M, "Profil multi-listes", "Profil Académique", "Profil = Académique, exécuter.", "Surlignage selon les listes prédéfinies (Important/Définition/Question).", "Paramètres", "Majeur"),
        (M, "Profil multi-listes", "Profil Juridique", "Profil = Juridique.", "Surlignage des risques (rouge), obligations (jaune), définitions (vert).", "Paramètres", "Majeur"),
        (M, "Profil multi-listes", "Profil Médical", "Profil = Médical.", "Surlignage des posologies, contre-indications.", "Paramètres", "Mineur"),
        (M, "Profil multi-listes", "Aucun (manuel)", "Profil = Aucun, utiliser liste manuelle.", "Liste manuelle utilisée, profils ignorés.", "Paramètres", "Bloquant"),
        # Import xlsx (H2)
        (M, "Import Excel/CSV", "Charger glossaire", "Cliquer « Importer depuis Excel/CSV », charger words_glossary.xlsx.", "La liste manuelle est remplie avec les ~8 mots du fichier.", "IHM", "Majeur"),
        (M, "Import Excel/CSV", "CSV avec colonnes", "Charger un CSV avec colonnes word, color, style.", "Liste remplie en respectant couleur et style.", "Paramètres", "Mineur"),
        (M, "Import Excel/CSV", "Fichier invalide", "Charger un .txt.", "Erreur « Échec de l'import : format non supporté ».", "Cas limites", "Majeur"),
        # NER (H4)
        (M, "Entités nommées", "Détection auto", "Cocher « Surligner les entités nommées », exécuter sur un PDF contenant emails/téléphones.", "Emails, téléphones, dates, montants automatiquement surlignés.", "Paramètres", "Majeur"),
        (M, "Entités nommées", "IBAN", "PDF contenant un IBAN.", "L'IBAN est correctement détecté et surligné.", "Paramètres", "Mineur"),
        # Groupes nommés (H10)
        (M, "Groupes nommés", "Regex avec groupes", "Saisir `(?P<date>\\d{4}-\\d{2}-\\d{2})|(?P<email>[\\w.]+@[\\w.]+)`.", "Dates et emails surlignés avec des couleurs distinctes.", "Paramètres", "Majeur"),
        (M, "Groupes nommés", "Regex sans groupe", "Saisir « \\d+ » (pas de groupe nommé).", "Erreur explicite « Le motif ne contient aucun groupe nommé ».", "Cas limites", "Mineur"),
        (M, "Groupes nommés", "Regex invalide", "Saisir « [abc( ».", "Erreur « Expression régulière invalide ».", "Cas limites", "Majeur"),
        # Suffixe
        (M, "Suffixe sortie", "Personnalisation", "Saisir « _highlighted_2026 ».", "Fichiers nommés `xxx_highlighted_2026.pdf`.", "Paramètres", "Mineur"),
    ]


def _annotateur() -> list[tuple]:
    M = "Annotateur"
    return [
        # Annotations manuelles
        (M, "Texte simple", "Annotation nominale", "Type = text, x = 100, y = 150, texte = « Note importante ».", "Une note jaune apparaît à la position indiquée.", "IHM", "Bloquant"),
        (M, "Texte simple", "Couleur personnalisée", "Choisir une couleur dans la palette, exécuter.", "Note dans la couleur sélectionnée.", "Paramètres", "Majeur"),
        (M, "Texte simple", "Plusieurs pages", "Pages = « 1,3,5 ».", "Annotation ajoutée sur ces 3 pages.", "Paramètres", "Majeur"),
        (M, "Texte simple", "Page hors limite", "Pages = « 99 » sur PDF 5 pages.", "Warning « Page 99 hors limites », aucune annotation.", "Cas limites", "Majeur"),
        # FreeText
        (M, "FreeText", "Boîte texte libre", "Type = freetext, dimensions 200x60, texte multilignes.", "Une boîte de texte libre apparaît avec le contenu.", "Paramètres", "Majeur"),
        (M, "FreeText", "Police personnalisée", "Police = Times, taille = 14.", "Texte rendu dans cette police.", "Paramètres", "Mineur"),
        # Surlignage manuel
        (M, "Surlignage", "Plage rectangulaire", "Type = highlight, dimensions 300x20.", "Un surlignage couvre cette zone.", "Paramètres", "Mineur"),
        # Tampon
        (M, "Tampon", "Stamp prédéfini", "Type = stamp, texte = « APPROVED ».", "Tampon apparaît à la position.", "Paramètres", "Mineur"),
        # Notes ancrées (A4)
        (M, "Notes ancrées", "Mot simple", "Mot = « confidentiel », modèle = « À valider {word} », exécuter.", "Chaque occurrence de « confidentiel » a une note popup.", "IHM", "Majeur"),
        (M, "Notes ancrées", "Regex", "Cocher « Motif (regex) », saisir « \\d{4}-\\d{2}-\\d{2} ».", "Chaque date au format ISO a une note.", "Paramètres", "Majeur"),
        (M, "Notes ancrées", "1ʳᵉ par page", "Cocher « 1ʳᵉ par page », mot = « le ».", "Une seule note par page.", "Paramètres", "Mineur"),
        (M, "Notes ancrées", "Variables template", "Modèle = « {word} p.{page} par {user} ».", "Notes contiennent le mot, la page, l'utilisateur Windows.", "Paramètres", "Mineur"),
        # CSV import (A5)
        (M, "Annotations CSV", "Batch CSV", "Cliquer « Importer un CSV », charger annotations_batch.csv.", "Toutes les annotations du CSV sont ajoutées au PDF.", "IHM", "Majeur"),
        (M, "Annotations CSV", "Ancrage textuel", "CSV avec colonne `anchor_text`.", "Annotation positionnée sur l'occurrence du texte ancré.", "Paramètres", "Majeur"),
        (M, "Annotations CSV", "Ligne invalide", "CSV avec page = 999 sur PDF 5 pages.", "Warning sur la ligne, les autres lignes sont appliquées.", "Cas limites", "Mineur"),
        # Form fill (A7)
        (M, "Remplissage formulaire", "Lot Excel", "Charger input_formulaire.pdf + form_data.xlsx, cliquer Lancer.", "N PDF générés (1 par ligne Excel), formulaire rempli.", "IHM", "Majeur"),
        (M, "Remplissage formulaire", "Aplatissement", "Vérifier les PDF générés.", "Champs non éditables (aplatis).", "Sorties", "Majeur"),
        (M, "Remplissage formulaire", "PDF sans formulaire", "Charger input_nominal.pdf comme template.", "Erreur « Aucun champ AcroForm trouvé ».", "Cas limites", "Majeur"),
    ]


def _renommeur() -> list[tuple]:
    M = "Renommeur"
    return [
        # Template basique
        (M, "Template basique", "Template par défaut", "Charger 3 PDF académiques, template = `{YYYY} - {A3etal} - {T}`.", "Aperçu affiche les noms proposés. Exécuter renomme les fichiers.", "IHM", "Bloquant"),
        (M, "Template basique", "Personnalisation", "Template = `{A1}_{YYYY}`.", "Noms simplifiés (1er auteur + année).", "Paramètres", "Majeur"),
        (M, "Template basique", "Conversion minuscules", "Cocher « Convertir en minuscules ».", "Tous les noms passent en minuscules.", "Paramètres", "Mineur"),
        (M, "Template basique", "Remplacer espaces", "Cocher « Remplacer espaces par underscore ».", "Espaces remplacés par _.", "Paramètres", "Mineur"),
        # Extraction métadonnées
        (M, "Extraction métadonnées", "PDF avec DOI", "Charger input_with_doi.pdf.", "L'aperçu affiche le titre/auteurs/DOI correctement extraits.", "Entrées", "Majeur"),
        (M, "Extraction métadonnées", "PDF sans métadonnées", "PDF nominal sans métadonnées explicites.", "Champs vides, nom proposé = template avec XXXX/Unknown.", "Cas limites", "Mineur"),
        # CrossRef (R1)
        (M, "CrossRef", "Enrichissement DOI", "Cocher « Enrichir via CrossRef », PDF avec DOI valide.", "Métadonnées enrichies (titre/auteurs canoniques) via api.crossref.org.", "Paramètres", "Majeur"),
        (M, "CrossRef", "Réseau coupé", "Couper le Wi-Fi, exécuter.", "Repli silencieux : métadonnées locales utilisées.", "Robustesse", "Majeur"),
        (M, "CrossRef", "DOI invalide", "PDF avec DOI invalide (10.xxx/inexistant).", "Erreur 404, fallback aux métadonnées locales.", "Cas limites", "Mineur"),
        (M, "CrossRef", "Cache local", "Réexécuter sur le même DOI.", "Réponse instantanée (< 50 ms) depuis le cache.", "Performance", "Mineur"),
        # Templates conditionnels (R4)
        (M, "Templates conditionnels", "Suffixe vide", "Template = `{YYYY?-}{A1}`, PDF sans année.", "Nom = juste l'auteur (pas de tiret).", "Paramètres", "Mineur"),
        (M, "Templates conditionnels", "Repli", "Template = `{YYYY|\"sans-date\"}`, PDF sans année.", "Nom = « sans-date ».", "Paramètres", "Mineur"),
        # Arborescence (R7)
        (M, "Arborescence", "Sous-dossiers", "Cocher « Mode arborescence », template = `{YYYY}/{Jabbr}/{Tshort}.pdf`.", "Sous-dossiers créés : 2024/Nature/MonTitre.pdf.", "Paramètres", "Majeur"),
        (M, "Arborescence", "Mode copy", "Vérifier que les fichiers d'origine sont préservés.", "Le fichier source est conservé, copie dans l'arborescence.", "Sorties", "Majeur"),
        (M, "Arborescence", "Caractères interdits", "Métadonnées avec « / » ou « : ».", "Caractères remplacés ou rejetés proprement, pas de crash.", "Cas limites", "Mineur"),
        # Exports biblio (R10)
        (M, "Export BibTeX", "Lot de 3 PDF", "Charger 3 PDF, cliquer « BibTeX ».", "Un .bib valide créé, chaque entrée a une clé SmithAnnée.", "Sorties", "Majeur"),
        (M, "Export BibTeX", "Caractères spéciaux", "PDF avec titre contenant « & » et « { }.", "Caractères correctement échappés dans le .bib.", "Sorties", "Mineur"),
        (M, "Export RIS", "Format EndNote", "Cliquer « RIS ».", "Un .ris parsable avec TY/TI/AU/PY/DO/ER.", "Sorties", "Mineur"),
        (M, "Export CSL-JSON", "Format Zotero", "Cliquer « CSL-JSON ».", "Un .json valide, parsable par Zotero, schéma CSL respecté.", "Sorties", "Mineur"),
        # Aperçu
        (M, "Aperçu", "Affichage tabulaire", "Saisir un template, vérifier l'aperçu.", "Tableau « Original | Proposé » affiché en temps réel.", "IHM", "Bloquant"),
        (M, "Aperçu", "Gestion doublons", "Cocher « Gérer les doublons », renommer 2 PDF vers le même nom.", "Le 2e fichier reçoit un suffixe (2).", "Paramètres", "Majeur"),
        # Longueur
        (M, "Longueur max", "Troncature 200", "Régler le slider à 200 chars.", "Noms tronqués si plus longs que 200.", "Paramètres", "Mineur"),
    ]


def _performance_robustesse() -> list[tuple]:
    M = "Performance & Robustesse"
    return [
        # Performance
        (M, "Démarrage", "Temps de lancement", "Lancer l'application à froid.", "Fenêtre principale affichée en moins de 3 secondes.", "Performance", "Majeur"),
        (M, "Démarrage", "Mémoire au repos", "App ouverte sans fichier, vérifier Gestionnaire des tâches.", "Empreinte mémoire ≤ 200 Mo RSS.", "Performance", "Mineur"),
        (M, "Navigation", "Switch sidebar", "Cliquer rapidement sur les 6 pages dans l'ordre.", "Aucun freeze, transitions fluides.", "Performance", "Mineur"),
        (M, "Batch lourd", "100 PDF compression", "Charger 100 PDF nominaux, lancer compression.", "Traitement total < 60 secondes, progression visible.", "Performance", "Majeur"),
        (M, "Batch lourd", "500 PDF chargés", "Glisser 500 PDF dans la liste, mémoire au repos.", "Mémoire ≤ 1 Go RSS, pas de OOM.", "Performance", "Mineur"),
        # Robustesse
        (M, "Annulation", "Annuler en cours", "Lancer compression de 50 PDF, attendre 5s, appuyer Échap.", "Arrêt propre en < 3s, log warning, fichiers déjà traités préservés.", "Robustesse", "Majeur"),
        (M, "Crash recovery", "Exception capturée", "Forcer une exception (PDF binaire invalide).", "Erreur loggée, app continue à fonctionner, autres ops OK.", "Robustesse", "Bloquant"),
        (M, "Antivirus", "Pas de faux positif", "Scanner dist/PDFToolsPro.exe avec Windows Defender.", "Aucune détection (UPX désactivé dans build).", "Robustesse", "Majeur"),
        (M, "Double-clic", "Lancement EXE", "Double-cliquer PDFToolsPro.exe depuis l'Explorateur.", "App s'ouvre sans console visible, pas de DOS box.", "Robustesse", "Bloquant"),
        # Dépendances optionnelles
        (M, "Deps manquantes", "Tesseract absent", "Sans Tesseract, lancer OCR (T1).", "Erreur actionnable mentionnant « pip install pytesseract + Tesseract OS ».", "Robustesse", "Majeur"),
        (M, "Deps manquantes", "pdfplumber absent", "Sans pdfplumber, lancer PDF → Excel (T2).", "Erreur actionnable.", "Robustesse", "Majeur"),
        (M, "Deps manquantes", "pikepdf absent", "Sans pikepdf, lancer PDF/A (T4) ou XMP (T24).", "Erreur actionnable.", "Robustesse", "Majeur"),
        (M, "Deps manquantes", "requests absent", "Sans requests, cocher CrossRef et exécuter.", "Pas de crash, repli sur métadonnées locales.", "Robustesse", "Majeur"),
        # Entrées difficiles
        (M, "Entrées", "Chemins avec espaces", "Charger un PDF depuis « D:\\Mon dossier\\test.pdf ».", "Aucun warning, opération OK.", "Entrées", "Majeur"),
        (M, "Entrées", "Chemins avec accents", "Charger « D:\\Études\\Théo\\fichier.pdf ».", "Opération OK.", "Entrées", "Majeur"),
        (M, "Entrées", "Nom emoji", "Fichier nommé « rapport 🚀.pdf ».", "Soit OK, soit rejet propre.", "Entrées", "Mineur"),
        (M, "Entrées", "PDF 10 000 pages", "Charger un PDF de 10 000 pages, lancer Info PDF.", "Pas de OOM, durée ≤ 60s.", "Cas limites", "Mineur"),
        (M, "Entrées", "PDF 0 page", "Charger input_vide.pdf, tester plusieurs opérations.", "Toutes les opérations retournent une erreur explicite.", "Cas limites", "Majeur"),
        (M, "Entrées", "PDF corrompu", "Charger input_corrompu.pdf.", "Erreur capturée, pas de crash de l'app.", "Cas limites", "Bloquant"),
        (M, "Entrées", "PDF chiffré", "Charger input_protege.pdf sans déverrouiller.", "Erreur « PDF chiffré » sur la plupart des ops.", "Cas limites", "Majeur"),
    ]


# ============================================================
# Génération xlsx + HTML
# ============================================================


def _all_tests() -> list[tuple]:
    return (
        _navigation()
        + _toolkit_organiser()
        + _toolkit_optimiser()
        + _toolkit_convertir()
        + _toolkit_extraire()
        + _toolkit_securiser()
        + _extracteur()
        + _surligneur()
        + _annotateur()
        + _renommeur()
        + _performance_robustesse()
    )


def main() -> int:
    tests = _all_tests()
    print(f"Génération de {len(tests)} tests...")

    # ============================================================
    # XLSX
    # ============================================================
    wb = Workbook()
    ws = wb.active
    ws.title = "Tests"

    bold = Font(bold=True, color="FFFFFF")
    fill_header = PatternFill("solid", fgColor="1F4E78")
    ws.append(HEADERS)
    for col_idx, _ in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = bold
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for idx, (module, feat, sub, etapes, attendu, cat, sev) in enumerate(tests, start=1):
        ws.append([
            f"T-{idx:03d}",
            module,
            feat,
            sub,
            etapes,
            attendu,
            cat,
            sev,
            "",  # Résultat obtenu
            "",  # Statut
            "",  # Testeur
            "",  # Date
            "",  # Commentaires
        ])

    widths = [8, 28, 22, 24, 50, 50, 14, 12, 24, 10, 12, 12, 28]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    # Alignment top + wrap
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    ws.freeze_panes = "A2"

    # Synthèse
    synth = wb.create_sheet("Synthèse")
    synth["A1"] = "Synthèse de qualification PDF Tools Pro v1.1.0-audit"
    synth["A1"].font = Font(bold=True, size=14)
    synth.merge_cells("A1:F1")

    synth["A3"] = "Module"
    synth["B3"] = "Total"
    synth["C3"] = "OK"
    synth["D3"] = "NOK"
    synth["E3"] = "NA"
    synth["F3"] = "Taux OK"
    for col in "ABCDEF":
        synth[f"{col}3"].font = bold
        synth[f"{col}3"].fill = fill_header

    last_row = len(tests) + 1
    modules = sorted({t[0] for t in tests})
    for idx, mod in enumerate(modules, start=4):
        synth[f"A{idx}"] = mod
        synth[f"B{idx}"] = f'=COUNTIF(Tests!B2:B{last_row},"{mod}")'
        synth[f"C{idx}"] = f'=COUNTIFS(Tests!B2:B{last_row},"{mod}",Tests!J2:J{last_row},"OK")'
        synth[f"D{idx}"] = f'=COUNTIFS(Tests!B2:B{last_row},"{mod}",Tests!J2:J{last_row},"NOK")'
        synth[f"E{idx}"] = f'=COUNTIFS(Tests!B2:B{last_row},"{mod}",Tests!J2:J{last_row},"NA")'
        synth[f"F{idx}"] = f'=IFERROR(C{idx}/(C{idx}+D{idx}),"-")'
        synth[f"F{idx}"].number_format = "0.0%"

    total_row = 4 + len(modules)
    synth[f"A{total_row}"] = "TOTAL"
    synth[f"A{total_row}"].font = Font(bold=True)
    synth[f"B{total_row}"] = f"=SUM(B4:B{total_row - 1})"
    synth[f"C{total_row}"] = f"=SUM(C4:C{total_row - 1})"
    synth[f"D{total_row}"] = f"=SUM(D4:D{total_row - 1})"
    synth[f"E{total_row}"] = f"=SUM(E4:E{total_row - 1})"
    synth[f"F{total_row}"] = f'=IFERROR(C{total_row}/(C{total_row}+D{total_row}),"-")'
    synth[f"F{total_row}"].number_format = "0.0%"
    synth[f"F{total_row}"].font = Font(bold=True)

    # Décision
    concl_row = total_row + 3
    synth[f"A{concl_row}"] = "Décision"
    synth[f"A{concl_row}"].font = Font(bold=True, size=12)
    synth[f"A{concl_row + 1}"] = (
        f'=IF(COUNTIFS(Tests!H2:H{last_row},"Bloquant",Tests!J2:J{last_row},"NOK")>0,'
        f'"NO-GO (bloquants NOK)",'
        f'IF(COUNTIFS(Tests!H2:H{last_row},"Majeur",Tests!J2:J{last_row},"NOK")>0,'
        f'"GO conditionnel (majeurs NOK)","GO"))'
    )
    synth[f"A{concl_row + 1}"].font = Font(bold=True, size=12, color="C00000")

    for col, w in zip("ABCDEF", [38, 10, 8, 8, 8, 12]):
        synth.column_dimensions[col].width = w

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_PATH)
    print(f"OK  {OUT_PATH}  ({len(tests)} tests)")

    # ============================================================
    # HTML
    # ============================================================
    html_path = OUT_PATH.parent / "validation_ihm.html"
    _generate_html(tests, html_path)
    print(f"OK  {html_path}")

    return 0


def _generate_html(tests: list[tuple], out_path: Path) -> None:
    import json as _json

    tests_data = []
    for idx, (module, feat, sub, etapes, attendu, cat, sev) in enumerate(tests, start=1):
        tests_data.append([f"T-{idx:03d}", module, feat, sub, etapes, attendu, cat, sev])

    tests_json = _json.dumps(tests_data, ensure_ascii=False, indent=0)
    html = HTML_TEMPLATE.replace("/*__TESTS_JSON__*/[]", tests_json)
    out_path.write_text(html, encoding="utf-8")


# ============================================================
# Template HTML (autonome, groupé par module > feature)
# ============================================================

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PDF Tools Pro — Validation IHM (Company)</title>
<style>
  :root {
    --bg: #f7f8fa; --card: #fff; --border: #d8dde3;
    --fg: #1f2937; --muted: #6b7280;
    --accent: #1f4e78; --accent-soft: #e3eaf0;
    --feature-bg: #f0f4f8;
    --ok: #047857; --nok: #b91c1c; --na: #6b7280; --warn: #d97706;
  }
  *, *::before, *::after { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,"Segoe UI",system-ui,sans-serif;
    background:var(--bg); color:var(--fg); line-height:1.5; }
  .wrap { max-width:1400px; margin:0 auto; padding:24px; }
  header.top { background:var(--card); border:1px solid var(--border);
    border-radius:12px; padding:20px 24px; margin-bottom:20px; }
  header.top h1 { margin:0 0 12px; font-size:22px; color:var(--accent); }
  .meta-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
    gap:12px; }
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
  /* Module = container */
  .module { background:var(--card); border:1px solid var(--border);
    border-radius:10px; margin-bottom:16px; overflow:hidden; }
  .module-header { background:var(--accent); color:white; padding:14px 18px;
    font-weight:700; cursor:pointer; user-select:none; display:flex;
    justify-content:space-between; align-items:center; font-size:15px; }
  .module-header:hover { background:#163d5e; }
  .module-toggle { font-size:13px; }
  .module.collapsed .module-body { display:none; }
  .module.collapsed .module-toggle::after { content:"▶"; }
  .module:not(.collapsed) .module-toggle::after { content:"▼"; }
  .mod-count { font-size:12px; opacity:0.85; margin-left:8px; font-weight:normal; }
  /* Feature = sub-section in a module */
  .feature { border-bottom:1px solid var(--border); }
  .feature:last-child { border-bottom:none; }
  .feature-header { background:var(--feature-bg); padding:8px 18px;
    font-weight:600; font-size:13px; color:var(--accent); display:flex;
    justify-content:space-between; align-items:center; cursor:pointer; user-select:none; }
  .feature-header:hover { background:#e0e7ec; }
  .feat-count { font-size:11px; color:var(--muted); font-weight:normal; }
  .feature.collapsed .feature-body { display:none; }
  /* Test row */
  .test { display:grid; grid-template-columns:80px 1fr 1.3fr 110px 200px;
    gap:12px; padding:12px 18px; align-items:start; border-bottom:1px solid #f1f2f4; }
  .test:last-child { border-bottom:none; }
  .test:hover { background:#fafbfc; }
  .test.ok { border-left:3px solid var(--ok); }
  .test.nok { border-left:3px solid var(--nok); }
  .test.na { border-left:3px solid var(--na); }
  .test-id { font-family:"SF Mono",Consolas,monospace; font-size:12px;
    color:var(--accent); font-weight:600; }
  .test-sub { font-weight:600; font-size:13px; margin-bottom:4px; }
  .test-etapes { font-size:12.5px; color:var(--fg); }
  .test-etapes strong { color:var(--accent); }
  .test-attendu { font-size:12.5px; color:var(--muted); font-style:italic; }
  .test-attendu strong { color:var(--ok); font-style:normal; }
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
    text-align:center; display:block; }
  .test-screenshot-btn:hover { background:var(--accent-soft); }
  .test-screenshot-preview { max-width:100%; max-height:60px; border-radius:4px;
    cursor:zoom-in; display:block; margin-top:4px; }
  .test.hidden { display:none; }
  .feature.empty { display:none; }
  .module.empty { display:none; }
  /* Badges */
  .badge-row { display:flex; gap:4px; flex-wrap:wrap; margin-top:4px; }
  .sev, .cat { display:inline-block; padding:1px 6px; border-radius:99px;
    font-size:10px; font-weight:600; }
  .sev-Bloquant { background:#fee2e2; color:#991b1b; }
  .sev-Majeur { background:#fef3c7; color:#92400e; }
  .sev-Mineur { background:#e0f2fe; color:#0c4a6e; }
  .sev-Cosmétique { background:#f3e8ff; color:#6b21a8; }
  .cat { background:#f3f4f6; color:#374151; font-weight:500; }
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
    .module { break-inside:avoid; border:1px solid #999; }
    .test-status button.active { border:2px solid black; }
    .module.collapsed .module-body { display:block !important; }
    .feature.collapsed .feature-body { display:block !important; }
  }
  @media (max-width:1100px) {
    .test { grid-template-columns:80px 1fr; gap:8px; }
    .test-sub, .test-etapes, .test-attendu, .test-status, .test-actions { grid-column:2; }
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
  <button class="btn" onclick="toggleAll(true)">▼ Tout déplier</button>
  <button class="btn" onclick="toggleAll(false)">▶ Tout replier</button>
  <button class="btn btn-warn" onclick="resetSession()">♻️ Réinitialiser</button>
  <span style="flex:1"></span>
  <span style="font-size:12px; color:var(--muted); align-self:center;">💾 Sauvegarde automatique</span>
</div>

<div class="filters">
  <div><label>Module</label><select id="filter-mod"><option value="">Tous</option></select></div>
  <div><label>Catégorie</label><select id="filter-cat">
    <option value="">Toutes</option><option>IHM</option><option>Paramètres</option>
    <option>Entrées</option><option>Sorties</option><option>Cas limites</option>
    <option>Performance</option><option>Robustesse</option><option>Régression</option>
  </select></div>
  <div><label>Sévérité</label><select id="filter-sev">
    <option value="">Toutes</option><option>Bloquant</option><option>Majeur</option>
    <option>Mineur</option><option>Cosmétique</option>
  </select></div>
  <div><label>Statut</label><select id="filter-status">
    <option value="">Tous</option><option value="pending">En attente</option>
    <option value="ok">OK</option><option value="nok">NOK</option><option value="na">NA</option>
  </select></div>
  <div style="flex:1;"><label>Recherche</label><input type="search" id="filter-search" placeholder="Texte libre..."></div>
</div>

<main id="modules"></main>

<div class="modal" id="modal" onclick="closeModal()">
  <span class="modal-close">×</span>
  <img id="modal-img" alt="Capture d'écran">
</div>

<input type="file" id="import-input" accept=".json" style="display:none">

</div>

<script>
'use strict';

// [id, module, feat, sub, etapes, attendu, cat, sev]
const TESTS = /*__TESTS_JSON__*/[];

const STORAGE_KEY = "pdftoolspro_validation_ihm_v3";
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

  // Groupage : Module > Feature > Tests
  const modules = {};
  for(const t of TESTS){
    const [, mod, feat] = t;
    if(!modules[mod]) modules[mod] = {};
    if(!modules[mod][feat]) modules[mod][feat] = [];
    modules[mod][feat].push(t);
  }

  // Populate filter
  const filterMod = document.getElementById("filter-mod");
  if(filterMod.children.length === 1){
    for(const m of Object.keys(modules)){
      const o = document.createElement("option"); o.value = m; o.textContent = m;
      filterMod.appendChild(o);
    }
  }

  const container = document.getElementById("modules");
  container.innerHTML = "";

  for(const [mod, features] of Object.entries(modules)){
    const totalInMod = Object.values(features).reduce((s, l) => s+l.length, 0);
    const modDiv = document.createElement("div");
    modDiv.className = "module";
    modDiv.dataset.mod = mod;
    modDiv.innerHTML = `
      <div class="module-header" onclick="this.parentElement.classList.toggle('collapsed')">
        <span>${mod} <span class="mod-count">— ${totalInMod} test(s)</span></span>
        <span class="module-toggle"></span>
      </div>
      <div class="module-body"></div>`;
    const modBody = modDiv.querySelector(".module-body");

    for(const [feat, tests] of Object.entries(features)){
      const featDiv = document.createElement("div");
      featDiv.className = "feature";
      featDiv.dataset.feat = feat;
      featDiv.innerHTML = `
        <div class="feature-header" onclick="this.parentElement.classList.toggle('collapsed')">
          <span>${feat}</span>
          <span class="feat-count">${tests.length} test(s)</span>
        </div>
        <div class="feature-body"></div>`;
      const featBody = featDiv.querySelector(".feature-body");

      for(const [id, , , sub, etapes, attendu, cat, sev] of tests){
        const r = state.results[id] || {status:null, comment:"", screenshot:null};
        const row = document.createElement("div");
        row.className = "test" + (r.status ? " " + r.status : "");
        row.dataset.id = id; row.dataset.sev = sev; row.dataset.cat = cat;
        row.dataset.status = r.status || "pending";
        const screenshotHtml = r.screenshot
          ? `<img src="${r.screenshot}" class="test-screenshot-preview" onclick="openModal(state.results['${id}'].screenshot)">`
          : "";
        row.innerHTML = `
          <div>
            <div class="test-id">${id}</div>
            <div class="badge-row">
              <span class="sev sev-${sev}">${sev}</span>
              <span class="cat">${cat}</span>
            </div>
          </div>
          <div>
            <div class="test-sub">${sub}</div>
            <div class="test-etapes"><strong>Étapes :</strong> ${etapes}</div>
          </div>
          <div class="test-attendu"><strong>Attendu :</strong> ${attendu}</div>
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
        featBody.appendChild(row);
      }
      modBody.appendChild(featDiv);
    }
    container.appendChild(modDiv);
  }

  updateStats();
  applyFilters();
}

function updateStats(){
  let ok=0, nok=0, na=0, pending=0;
  for(const t of TESTS){
    const r = state.results[t[0]];
    if(!r || !r.status) pending++;
    else if(r.status === "ok") ok++;
    else if(r.status === "nok") nok++;
    else if(r.status === "na") na++;
  }
  document.getElementById("stat-total").textContent = TESTS.length;
  document.getElementById("stat-ok").textContent = ok;
  document.getElementById("stat-nok").textContent = nok;
  document.getElementById("stat-na").textContent = na;
  document.getElementById("stat-pending").textContent = pending;
  const rate = (ok+nok) > 0 ? (100*ok/(ok+nok)) : null;
  document.getElementById("stat-rate").textContent = rate !== null ? `${rate.toFixed(1)}%` : "—";
}

function setStatus(id, status){
  state.results[id] = state.results[id] || {status:null, comment:"", screenshot:null};
  state.results[id].status = state.results[id].status === status ? null : status;
  saveState(); render();
}

function setComment(id, v){
  state.results[id] = state.results[id] || {status:null, comment:"", screenshot:null};
  state.results[id].comment = v; saveState();
}

function setScreenshot(id, input){
  const f = input.files[0]; if(!f) return;
  const r = new FileReader();
  r.onload = (e) => {
    state.results[id] = state.results[id] || {status:null, comment:"", screenshot:null};
    state.results[id].screenshot = e.target.result;
    saveState(); render();
  };
  r.readAsDataURL(f);
}

function openModal(d){ document.getElementById("modal-img").src = d;
  document.getElementById("modal").classList.add("open"); }
function closeModal(){ document.getElementById("modal").classList.remove("open"); }

function applyFilters(){
  const mod = document.getElementById("filter-mod").value;
  const cat = document.getElementById("filter-cat").value;
  const sev = document.getElementById("filter-sev").value;
  const status = document.getElementById("filter-status").value;
  const search = document.getElementById("filter-search").value.toLowerCase();
  document.querySelectorAll(".test").forEach(row => {
    const m =
      (!mod || row.closest(".module").dataset.mod === mod) &&
      (!sev || row.dataset.sev === sev) &&
      (!cat || row.dataset.cat === cat) &&
      (!status || row.dataset.status === status) &&
      (!search || row.textContent.toLowerCase().includes(search));
    row.classList.toggle("hidden", !m);
  });
  document.querySelectorAll(".feature").forEach(f => {
    const v = f.querySelectorAll(".test:not(.hidden)").length;
    f.classList.toggle("empty", v === 0);
  });
  document.querySelectorAll(".module").forEach(m => {
    const v = m.querySelectorAll(".test:not(.hidden)").length;
    m.classList.toggle("empty", v === 0);
  });
}

function toggleAll(expand){
  document.querySelectorAll(".module, .feature").forEach(el => {
    if(expand) el.classList.remove("collapsed");
    else el.classList.add("collapsed");
  });
}

function syncMeta(){
  state.meta.version = document.getElementById("meta-version").value;
  state.meta.tester = document.getElementById("meta-tester").value;
  state.meta.date = document.getElementById("meta-date").value;
  state.meta.env = document.getElementById("meta-env").value;
  saveState();
}

function downloadBlob(blob, filename){
  const u = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = u; a.download = filename;
  document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(u); a.remove(); }, 100);
}

function exportJSON(){
  syncMeta();
  const payload = {schema_version:3, meta:state.meta, results:state.results,
    exported_at:new Date().toISOString(), tests_count:TESTS.length};
  downloadBlob(new Blob([JSON.stringify(payload, null, 2)], {type:"application/json"}),
    `validation_ihm_${state.meta.version}_${state.meta.date}.json`);
}

function exportMarkdown(){
  syncMeta();
  let ok=0, nok=0, na=0;
  for(const t of TESTS){
    const r = state.results[t[0]];
    if(r){ if(r.status === "ok") ok++; else if(r.status === "nok") nok++; else if(r.status === "na") na++; }
  }
  const pending = TESTS.length - ok - nok - na;
  const taux = (ok+nok) > 0 ? (100*ok/(ok+nok)).toFixed(1) : "—";
  const lines = [];
  lines.push(`# Validation IHM — ${state.meta.tool} ${state.meta.version}`);
  lines.push("");
  lines.push(`- **Testeur :** ${state.meta.tester || "?"}`);
  lines.push(`- **Date :** ${state.meta.date}`);
  lines.push(`- **Environnement :** ${state.meta.env}`);
  lines.push("");
  lines.push("## Synthèse");
  lines.push("");
  lines.push("| Statut | Nombre | % |");
  lines.push("|--------|--------|---|");
  lines.push(`| ✅ OK | ${ok} | ${(100*ok/TESTS.length).toFixed(1)}% |`);
  lines.push(`| ❌ NOK | ${nok} | ${(100*nok/TESTS.length).toFixed(1)}% |`);
  lines.push(`| ➖ NA | ${na} | ${(100*na/TESTS.length).toFixed(1)}% |`);
  lines.push(`| ⏳ En attente | ${pending} | ${(100*pending/TESTS.length).toFixed(1)}% |`);
  lines.push(`| **Total** | **${TESTS.length}** | **100%** |`);
  lines.push("");
  lines.push(`**Taux OK / exécutés :** ${taux}%`);
  lines.push("");

  const noks = TESTS.filter(t => state.results[t[0]]?.status === "nok");
  if(noks.length){
    lines.push("## Anomalies (NOK)");
    lines.push("");
    lines.push("| ID | Sévérité | Module | Fonctionnalité | Commentaire |");
    lines.push("|----|----------|--------|----------------|-------------|");
    for(const [id, mod, feat, sub, , , , sev] of noks){
      const c = (state.results[id]?.comment || "").replace(/\|/g, "\\|").replace(/\n/g, " ");
      lines.push(`| ${id} | ${sev} | ${mod} | ${feat} / ${sub} | ${c} |`);
    }
    lines.push("");
  }

  const blockingNok = noks.some(t => t[7] === "Bloquant");
  const majorNok = noks.some(t => t[7] === "Majeur");
  let decision = "✅ **GO** — Aucun blocage";
  if(blockingNok) decision = "🛑 **NO-GO** — Bloquants NOK";
  else if(majorNok) decision = "⚠️ **GO conditionnel** — Majeurs NOK (à corriger)";
  lines.push(`## Décision : ${decision}`);

  downloadBlob(new Blob([lines.join("\n")], {type:"text/markdown"}),
    `validation_ihm_${state.meta.version}_${state.meta.date}.md`);
}

function exportCSV(){
  syncMeta();
  const lines = ["ID;Module;Fonctionnalité;Sous-test;Étapes;Attendu;Catégorie;Sévérité;Statut;Commentaire"];
  for(const [id, mod, feat, sub, etapes, attendu, cat, sev] of TESTS){
    const r = state.results[id] || {};
    const e = (s) => `"${String(s || "").replace(/"/g, '""')}"`;
    lines.push([id, mod, feat, sub, etapes, attendu, cat, sev, r.status || "", r.comment || ""].map(e).join(";"));
  }
  downloadBlob(new Blob(["﻿" + lines.join("\n")], {type:"text/csv"}),
    `validation_ihm_${state.meta.version}_${state.meta.date}.csv`);
}

function importJSON(){ document.getElementById("import-input").click(); }
document.getElementById("import-input").addEventListener("change", (e) => {
  const f = e.target.files[0]; if(!f) return;
  const r = new FileReader();
  r.onload = (ev) => {
    try {
      const d = JSON.parse(ev.target.result);
      if(d.meta) state.meta = d.meta;
      if(d.results) state.results = d.results;
      saveState(); render(); alert("Session importée.");
    } catch(err){ alert("Erreur d'import : " + err.message); }
  };
  r.readAsText(f);
});

function resetSession(){
  if(!confirm("Réinitialiser toute la session ? Statuts, commentaires et captures seront perdus.")) return;
  state.results = {}; saveState(); render();
}

document.getElementById("filter-mod").addEventListener("change", applyFilters);
document.getElementById("filter-cat").addEventListener("change", applyFilters);
document.getElementById("filter-sev").addEventListener("change", applyFilters);
document.getElementById("filter-status").addEventListener("change", applyFilters);
document.getElementById("filter-search").addEventListener("input", applyFilters);
document.getElementById("meta-version").addEventListener("change", syncMeta);
document.getElementById("meta-tester").addEventListener("change", syncMeta);
document.getElementById("meta-date").addEventListener("change", syncMeta);
document.getElementById("meta-env").addEventListener("change", syncMeta);

loadState();
render();
window.state = state;
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
