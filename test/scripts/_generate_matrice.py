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
        # Diviser par regex (T10) - regex = motif de recherche textuel
        (M, "Diviser par motif (regex)", "Découper des factures", "Charger un PDF qui contient 3 factures concaténées (factures_jan.pdf). Dans le champ motif, saisir : `^FACTURE N°(\\d+)`. Cela signifie : « commence par FACTURE N° suivi d'un ou plusieurs chiffres ». La partie entre parenthèses (le numéro) sera capturée.", "3 fichiers créés, nommés d'après le numéro capturé : par exemple « 001.pdf », « 002.pdf », « 003.pdf ». Idéal pour séparer un lot de factures, relevés bancaires, bulletins de paie.", "Paramètres", "Majeur"),
        (M, "Diviser par motif (regex)", "Champ vide", "Lancer sans saisir de motif.", "Erreur explicite : « Motif regex requis pour Diviser par regex ». Pas de plantage.", "Cas limites", "Majeur"),
        (M, "Diviser par motif (regex)", "Motif mal formé", "Saisir « [abc( » (parenthèse non fermée).", "Erreur : « Expression régulière invalide » avec position de l'erreur. Pas de plantage.", "Cas limites", "Majeur"),
        (M, "Diviser par motif (regex)", "Aucune correspondance", "Saisir un motif qui ne matche aucune page (ex : `^INEXISTANT_XYZ_999`).", "Message : « Aucune correspondance trouvée ». Aucun fichier produit.", "Cas limites", "Mineur"),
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
        (M, "Compresser", "Niveau Faible (légère)", "Charger un PDF avec des images (par exemple input_volumineux.pdf ~1 Mo), sélectionner « Compresser », choisir le niveau « Faible », cliquer Exécuter.", "Le PDF de sortie pèse environ 10 % de moins (ex : 1 Mo → ~900 Ko). Les images restent nettes.", "Paramètres", "Majeur"),
        (M, "Compresser", "Niveau Moyen (équilibré)", "Même PDF, choisir le niveau « Moyen ».", "Le PDF pèse environ 30 % de moins (ex : 1 Mo → ~700 Ko). Qualité d'image acceptable à l'œil.", "Paramètres", "Majeur"),
        (M, "Compresser", "Niveau Fort (max)", "Même PDF, choisir le niveau « Fort ».", "Le PDF pèse environ 50 % de moins (ex : 1 Mo → ~500 Ko). Les images sont visiblement plus floues mais le texte reste lisible.", "Paramètres", "Majeur"),
        (M, "Compresser", "Slider qualité images", "Régler le slider « Qualité des images » à 50, niveau Moyen. Cliquer Exécuter.", "La compression s'exécute sans erreur. La taille respecte le seuil.", "Paramètres", "Mineur"),
        (M, "Compresser", "PDF déjà compressé", "Compresser un PDF déjà passé par compression.", "Taille presque inchangée. Pas d'erreur, message « Compression marginale ».", "Cas limites", "Mineur"),
        (M, "Compresser", "Non-régression", "Compresser input_nominal.pdf en niveau Moyen.", "La taille du fichier de sortie est à ±5 % de la référence (ex : si ref = 320 Ko, attendu entre 304 et 336 Ko).", "Régression", "Majeur"),
        # OCR — Tesseract = logiciel externe gratuit qui « lit » le texte sur les images
        (M, "OCR", "Détection installation Tesseract", "Sélectionner OCR. Observer le label à côté du bouton « 🔍 Vérifier l'installation Tesseract ».", "Le label affiche « ✅ Installé (tesseract.exe) » en vert, ou « ❌ Non installé » en rouge avec instructions d'installation.", "IHM", "Bloquant"),
        (M, "OCR", "Bouton Vérifier", "Cliquer sur « 🔍 Vérifier l'installation Tesseract ».", "Un message apparaît dans les logs : soit le chemin de tesseract.exe (ex : C:\\Program Files\\Tesseract-OCR\\tesseract.exe), soit un message d'erreur avec le lien de téléchargement.", "IHM", "Majeur"),
        (M, "OCR", "Tesseract absent — message clair", "Désinstaller Tesseract ou renommer son dossier. Cliquer Exécuter.", "Logs : « Tesseract requis pour l'OCR — Tesseract.exe et pytesseract introuvables » + lien https://github.com/UB-Mannheim/tesseract/wiki. Pas de plantage.", "Robustesse", "Bloquant"),
        (M, "OCR", "PDF scanné (français)", "Charger input_scanned.pdf (PDF où le texte est une image, ex : un courrier scanné). Saisir « fra » dans le champ langues. DPI = 300. Cliquer Exécuter.", "Un nouveau fichier .pdf est créé avec une couche texte invisible. Ouvrir dans Acrobat : la sélection de texte fonctionne, le copier-coller donne le contenu reconnu.", "Paramètres", "Majeur"),
        (M, "OCR", "Multilingue", "Même PDF, saisir « fra+eng » (signifie : reconnaître à la fois français et anglais).", "OCR effectué, texte des deux langues correctement extrait.", "Paramètres", "Mineur"),
        (M, "OCR", "DPI 150 (rapide)", "Même PDF, sélectionner DPI = 150.", "OCR environ 2× plus rapide qu'à 300 DPI. Précision légèrement réduite (quelques erreurs sur caractères dégradés).", "Performance", "Mineur"),
        (M, "OCR", "Page déjà cherchable (ignorée)", "Charger input_nominal.pdf (déjà cherchable), lancer OCR.", "Logs : « 0 page traitée, X pages déjà cherchables — ignorées ».", "Cas limites", "Mineur"),
        # Réparer
        (M, "Réparer", "PDF corrompu (récupérable)", "Charger input_corrompu.pdf (PDF dont l'en-tête est tronquée), cliquer Réparer.", "Soit un fichier réparé est produit (lisible dans Acrobat), soit erreur explicite « Fichier irrécupérable ». Pas de plantage de l'app.", "Robustesse", "Majeur"),
        (M, "Réparer", "PDF sain (sans action)", "Lancer Réparer sur input_nominal.pdf (fichier sain).", "Logs : « Aucune réparation nécessaire » ou le fichier est copié tel quel.", "Cas limites", "Mineur"),
        # Info PDF
        (M, "Info PDF", "Analyse + export JSON", "Charger un PDF nominal, choisir le format « json », cliquer Exécuter.", "Un fichier .json est créé. L'ouvrir : il contient les champs page_count, file_size_human, pdf_version, metadata, font_count, image_count.", "Sorties", "Majeur"),
        (M, "Info PDF", "Export HTML lisible", "Même PDF, format = « html ».", "Un .html est créé avec mise en forme HTML lisible (titres, listes). Ouvrir dans un navigateur.", "Paramètres", "Mineur"),
        (M, "Info PDF", "PDF chiffré (protégé par mot de passe)", "Charger input_protege.pdf (PDF chiffré = protégé par mot de passe), lancer Info PDF.", "L'info indique « is_encrypted: true ». Certaines informations restent partielles (impossible de lire le contenu sans le mot de passe).", "Cas limites", "Mineur"),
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
    # « Chiffrement » = procédé qui rend le PDF illisible sans le bon mot
    # de passe (équivalent d'un cadenas numérique).
    # « XMP » = format standard de métadonnées (titre, auteur, droits…)
    # intégré dans le PDF, lisible par tous les logiciels de gestion documentaire.
    # « Dublin Core » = ensemble de 15 champs descriptifs standardisés
    # (titre, créateur, sujet, description, éditeur, etc.).
    M = "Boîte à outils → Sécuriser"
    return [
        # ---------- Protéger ----------
        (M, "Protéger par mot de passe", "Mot de passe à l'ouverture", "Charger un PDF nominal, saisir « test123 » dans le champ « Mot de passe utilisateur », cliquer Exécuter.", "Le PDF de sortie demande « test123 » à chaque ouverture dans Acrobat/Edge. Sans le mot de passe, impossible d'afficher le contenu.", "IHM", "Bloquant"),
        (M, "Protéger par mot de passe", "Mot de passe propriétaire (édition)", "Saisir 2 mots de passe différents : « view123 » (utilisateur, requis pour ouvrir) et « edit456 » (propriétaire, requis pour modifier).", "Le PDF s'ouvre avec « view123 » mais l'impression/copie sont bloquées sans « edit456 ».", "Paramètres", "Majeur"),
        (M, "Protéger par mot de passe", "Champ vide", "Laisser les 2 champs mots de passe vides, cliquer Exécuter.", "Erreur ou avertissement clair : « Au moins un mot de passe est requis ». Pas de PDF généré.", "Cas limites", "Majeur"),
        # ---------- Déverrouiller ----------
        (M, "Déverrouiller", "Bon mot de passe", "Charger un PDF protégé par mot de passe. Saisir le bon mot de passe.", "Un nouveau PDF (suffixe _unlocked) est créé. Il s'ouvre librement sans demander de mot de passe.", "IHM", "Bloquant"),
        (M, "Déverrouiller", "Mauvais mot de passe", "Charger un PDF protégé. Saisir un mot de passe incorrect.", "Erreur explicite : « Mot de passe incorrect ». Aucun fichier produit.", "Cas limites", "Majeur"),
        (M, "Déverrouiller", "PDF non protégé", "Charger un PDF nominal (sans protection). Saisir un mot de passe quelconque.", "Message informatif : « Ce PDF n'est pas protégé ». Le fichier est copié tel quel.", "Cas limites", "Mineur"),
        # ---------- Filigrane texte ----------
        (M, "Filigrane texte", "Texte simple en diagonale", "Charger un PDF, saisir « CONFIDENTIEL », régler opacité à 30 %, exécuter.", "Le texte « CONFIDENTIEL » apparaît en diagonale sur chaque page, semi-transparent (30 %), lisible mais discret.", "IHM", "Majeur"),
        (M, "Filigrane texte", "Opacité maximale (100 %)", "Mêmes paramètres, opacité = 100 %.", "Le texte est complètement opaque (100 %), masquant le contenu en dessous.", "Paramètres", "Mineur"),
        (M, "Filigrane texte", "Caractères spéciaux", "Saisir « © 2026 — Société Anonyme » (caractères copyright, tiret cadratin, accents).", "Tous les caractères spéciaux sont correctement rendus (pas de carrés blancs ou symboles incorrects).", "Entrées", "Mineur"),
        (M, "Filigrane texte", "Non-régression", "Filigrane « TEST » avec paramètres par défaut sur input_nominal.pdf.", "Le PDF produit est strictement identique (octet pour octet, à la date près) à la référence golden master.", "Régression", "Majeur"),
        # ---------- Filigrane image ----------
        (M, "Filigrane image (logo)", "Logo PNG transparent au centre", "Charger un PDF, cliquer sur « ... » du champ Image source, sélectionner logo.png (un PNG transparent). Ancrage = Centre, Échelle = 0.5. Exécuter.", "Le logo apparaît centré sur chaque page, prenant 50 % de la largeur. Le fond transparent du PNG laisse voir le contenu en dessous.", "IHM", "Majeur"),
        (M, "Filigrane image (logo)", "9 positions d'ancrage", "Tester successivement les 9 ancrages : Haut-Gauche, Haut-Centre, Haut-Droite, Milieu-Gauche, Centre, Milieu-Droite, Bas-Gauche, Bas-Centre, Bas-Droite.", "Le logo se positionne précisément à chaque coin/centre selon le choix. Utile pour placer un logo en en-tête (Haut-Droite) ou en pied de page (Bas-Centre).", "Paramètres", "Mineur"),
        (M, "Filigrane image (logo)", "Mode mosaïque (anti-copie)", "Cocher la case « Mode mosaïque ».", "Le logo est répété en grille sur toute la page (effet papier peint). Empêche la copie facile du contenu.", "Paramètres", "Mineur"),
        (M, "Filigrane image (logo)", "Image inexistante", "Saisir un chemin bidon comme « C:\\fake\\logo.png » qui n'existe pas.", "Erreur explicite dans les logs : « Image inexistante : C:\\fake\\logo.png ». Aucun fichier produit, pas de plantage.", "Cas limites", "Majeur"),
        (M, "Filigrane image (logo)", "JPG opaque", "Importer un logo.jpg (qui n'a pas de canal de transparence, contrairement au PNG).", "Le logo est appliqué malgré tout. Le fond blanc/noir du JPG est visible (utile pour des logos sur fond pré-établi).", "Entrées", "Mineur"),
        # ---------- Retirer filigrane ----------
        (M, "Retirer un filigrane", "Mode Sûr (filigranes PDF Tools)", "Charger un PDF dont le filigrane a été ajouté avec PDF Tools (donc tagué). Sélectionner mode « Sûr ».", "Seul le filigrane tagué PDF Tools est retiré. Tout le reste du contenu original est intact.", "IHM", "Majeur"),
        (M, "Retirer un filigrane", "Mode Heuristique (filigranes externes)", "PDF avec un filigrane ajouté par un autre logiciel (non tagué). Mode « Heuristique » : recherche les images qui se répètent sur ≥80 % des pages.", "Les images récurrentes (souvent des filigranes) sont supprimées. ⚠️ Vérifier visuellement le résultat car peut retirer aussi des logos d'en-tête légitimes.", "Paramètres", "Mineur"),
        (M, "Retirer un filigrane", "Aucun filigrane détecté", "Charger un PDF nominal sans filigrane.", "Message : « Aucun filigrane détecté ». Le PDF est copié tel quel ou aucun fichier produit.", "Cas limites", "Mineur"),
        # ---------- Métadonnées ----------
        (M, "Métadonnées (basiques)", "Édition Titre + Auteur", "Charger un PDF, saisir Titre = « Rapport annuel 2026 » et Auteur = « Jean Dupont ».", "Le PDF de sortie expose ces métadonnées (vérifier via clic droit > Propriétés dans Windows, ou via la fonction Info PDF).", "IHM", "Majeur"),
        (M, "Métadonnées (basiques)", "Caractères spéciaux UTF-8", "Saisir Titre = « Étude résistance 4.7 Ω, ± 0,5 °C » (symboles techniques).", "Métadonnées correctement encodées en UTF-8. Les symboles Ω, °, ± sont préservés à la lecture.", "Entrées", "Mineur"),
        (M, "Métadonnées (basiques)", "Champs tous vides", "Laisser tous les champs vides, cliquer Exécuter.", "Avertissement : « Aucune métadonnée à modifier ». Pas de fichier modifié.", "Cas limites", "Mineur"),
        # ---------- XMP ----------
        (M, "Métadonnées XMP (Dublin Core)", "Édition Dublin Core", "Remplir : Titre = « Étude solaire », Auteur = « Curie M. », Sujet = « Photovoltaïque ». Exécuter.", "Le PDF contient désormais un bloc XMP standard avec les balises `dc:title`, `dc:creator`, `dc:subject` (Dublin Core). Lisible par tous les outils de Digital Asset Management (DAM, archivage).", "Paramètres", "Majeur"),
        (M, "Métadonnées XMP (Dublin Core)", "Licence Creative Commons", "Dans le menu Licence, sélectionner « CC-BY » (réutilisation libre avec attribution).", "Le XMP contient `xmpRights:Marked=True` et l'URL canonique https://creativecommons.org/licenses/by/4.0/. Permet aux moteurs de recherche d'identifier la licence.", "Paramètres", "Mineur"),
        (M, "Métadonnées XMP (Dublin Core)", "Sans licence", "Laisser le menu Licence sur « (Aucune) ».", "Le XMP est écrit avec Dublin Core mais sans nœud de licence. Pas d'erreur.", "Cas limites", "Mineur"),
    ]


def _extracteur() -> list[tuple]:
    # Cette page extrait les annotations existantes dans un PDF
    # (surlignages, notes, commentaires) vers un fichier exploitable.
    # « Frontmatter YAML » = bloc de métadonnées en haut d'un fichier
    # Markdown, entouré par `---`, lu par Obsidian/Jekyll/Hugo.
    # « Wikilinks » = liens internes Obsidian de la forme `[[Page 5]]`.
    M = "Extracteur d'annotations"
    return [
        # ---------- Extraction de base ----------
        (M, "Extraction de base", "PDF avec annotations", "Charger input_annotations.pdf (un PDF qui contient déjà des surlignages, notes). Format = xlsx (Excel). Cliquer Exécuter.", "Un fichier .xlsx est créé. L'ouvrir : 1 ligne par annotation avec colonnes Page, Auteur, Type, Couleur, Contenu, Date.", "IHM", "Bloquant"),
        (M, "Extraction de base", "PDF sans annotations", "Charger input_nominal.pdf (PDF sans annotation).", "Message clair : « Aucune annotation trouvée dans ce PDF ». Aucun .xlsx créé.", "Cas limites", "Mineur"),
        (M, "Extraction de base", "Toggle désactivé", "Cliquer pour désactiver l'interrupteur « Extraire les annotations » (en haut du panneau). Cliquer Exécuter.", "Avertissement : « Activez l'interrupteur 'Extraire les annotations' pour lancer l'extraction ».", "IHM", "Majeur"),
        # ---------- Formats d'export ----------
        (M, "Format Excel (.xlsx)", "Mode 26 colonnes", "Cocher la case « Inclure tous les champs (26 colonnes) ». Exécuter.", "Le fichier .xlsx contient 26 colonnes au lieu des ~10 standards : ajout de Quadpoints, Subject, Border, Rect, ModifiedDate, etc. Utile pour analyse forensique des annotations.", "Sorties", "Majeur"),
        (M, "Format CSV (.csv)", "Encodage UTF-8 avec BOM", "Choisir format = csv. Exécuter. Ouvrir le fichier dans Excel.", "Les caractères accentués (é, à, ç) et symboles (€, Ω) s'affichent correctement (grâce au BOM UTF-8 en début de fichier).", "Sorties", "Majeur"),
        (M, "Format JSON (.json)", "Structure valide", "Choisir format = json. Exécuter. Ouvrir le .json dans un éditeur.", "Le JSON est valide (parsable). Structure : `{\"file\": \"...\", \"pages\": [{\"page\": 1, \"annotations\": [...]}]}`.", "Sorties", "Mineur"),
        # ---------- Markdown ----------
        (M, "Format Markdown — Obsidian", "Wikilinks + frontmatter", "Format = markdown, variante = Obsidian. Exécuter.", "Le .md commence par un bloc YAML (entre `---`) avec titre/date/tags. Les références aux pages sont des wikilinks `[[Page 5]]` cliquables dans Obsidian.", "Paramètres", "Majeur"),
        (M, "Format Markdown — Notion", "Tableau de blocs", "Variante = Notion.", "Le .md est structuré en blocs facilement copiables dans Notion (titres ##, listes, propriétés).", "Paramètres", "Mineur"),
        (M, "Format Markdown — Standard", "Markdown générique", "Variante = Standard.", "Markdown générique sans extensions spécifiques (compatible Pandoc, Hugo, Jekyll, GitHub).", "Paramètres", "Mineur"),
        (M, "Format Markdown — Standard", "Liens pdftools://", "Cocher « Liens pdftools:// vers les pages », exécuter.", "Le .md contient des liens du type `[Page 5](pdftools://open?file=...&page=5)`. Cliquer dans un éditeur compatible ouvre directement le PDF à la bonne page (nécessite d'avoir activé le gestionnaire URI plus bas).", "Paramètres", "Mineur"),
        # ---------- Captures d'écran ----------
        (M, "Captures d'écran", "Inclure les images", "Cocher « Inclure les captures d'écran ». Régler le slider de contexte sur 300 pixels.", "Un sous-dossier `screenshots/` est créé contenant une image PNG par annotation. Chaque image capture la zone surlignée + 300 px autour (contexte).", "IHM", "Mineur"),
        (M, "Captures d'écran", "Contexte étendu", "Régler le slider à 500 pixels.", "Captures plus larges (zone contextuelle de 500 px de chaque côté). Utile pour les annotations courtes nécessitant plus de contexte.", "Paramètres", "Mineur"),
        # ---------- Filtres ----------
        (M, "Filtres", "Filtrer par auteur", "Dans le champ « Auteurs », saisir « alice » (sans guillemets). Exécuter.", "Seules les annotations dont l'auteur est « alice » sont exportées. Les annotations d'autres auteurs sont ignorées.", "Paramètres", "Majeur"),
        (M, "Filtres", "Plusieurs auteurs", "Saisir « alice,bob » (séparés par virgule sans espace).", "Annotations d'alice OU de bob exportées. Pratique pour filtrer une équipe de relecteurs.", "Paramètres", "Mineur"),
        (M, "Filtres", "Filtrer par motif (regex)", "Dans « Regex sur contenu », saisir : `important|urgent` (= contient le mot « important » OU « urgent »).", "Seules les annotations dont le texte contient l'un de ces 2 mots sont exportées. Exemples concrets de motifs utiles : `^TODO` (commence par TODO), `\\?$` (se termine par ?), `\\d+\\s*€` (contient un montant en €).", "Paramètres", "Majeur"),
        (M, "Filtres", "Filtres combinés (ET)", "Saisir auteur = « alice » ET regex = `important`.", "Les 2 filtres sont appliqués en ET logique : on garde seulement les annotations d'alice qui contiennent « important ».", "Paramètres", "Majeur"),
        # ---------- URI handler ----------
        # « URI handler » = enregistrement Windows qui permet d'associer les
        # liens type pdftools://… à l'application PDF Tools.
        (M, "Gestionnaire de liens pdftools://", "Activation du gestionnaire", "Cliquer le bouton « Activer les liens pdftools:// ».", "Message succès : « Gestionnaire pdftools:// enregistré dans Windows ». Désormais, cliquer sur un lien `pdftools://open?file=...&page=5` (depuis Word, Outlook, navigateur, etc.) ouvre PDF Tools sur le bon fichier à la bonne page.", "IHM", "Mineur"),
        (M, "Gestionnaire de liens pdftools://", "Sans droits administrateur", "Sans droits admin Windows, cliquer Activer.", "Avertissement : « Échec de l'enregistrement (droits insuffisants ou non-Windows) ». Pas de plantage.", "Robustesse", "Mineur"),
    ]


def _surligneur() -> list[tuple]:
    # Une regex (expression régulière) = motif de recherche textuel. Exemples :
    #   \d = un chiffre,  \d{4} = exactement 4 chiffres (ex : 2024)
    #   \w+ = un mot,  [a-z]+ = lettres minuscules,  ^Mot = en début de ligne
    # Groupe nommé : (?P<nom>motif) capture le motif sous l'étiquette « nom ».
    # NER (Named Entity Recognition) = détection automatique d'entités
    # nommées : noms, adresses email, numéros de téléphone, dates, montants…
    M = "Surligneur"
    return [
        # ---------- Liste manuelle ----------
        (M, "Liste manuelle de mots", "Ajouter un mot", "Cliquer sur le bouton « + », saisir le mot « confidentiel » dans le champ, choisir la couleur Jaune.", "Une nouvelle ligne apparaît dans la liste avec le mot et un carré jaune à côté.", "IHM", "Bloquant"),
        (M, "Liste manuelle de mots", "Retirer un mot", "Avec une liste de 3 mots, cliquer sur le « − » à côté du 2e mot.", "Le mot disparaît de la liste. Il reste 2 lignes.", "IHM", "Majeur"),
        (M, "Liste manuelle de mots", "Surligner plusieurs mots", "Ajouter 5 mots distincts : « urgent » (rouge), « important » (jaune), « définition » (vert), « note » (bleu), « TODO » (orange). Cliquer Exécuter.", "Le PDF de sortie a chacun de ces 5 mots surligné avec sa couleur respective.", "IHM", "Bloquant"),
        # ---------- 4 styles ----------
        (M, "Style d'annotation", "Surligner (fond coloré)", "Sélectionner le style « Surligner » (le défaut).", "Les mots trouvés ont un fond coloré semi-transparent par-dessus (effet feutre Stabilo).", "Paramètres", "Bloquant"),
        (M, "Style d'annotation", "Souligner (trait sous le texte)", "Sélectionner « Souligner ».", "Les mots ont un trait coloré juste en dessous (comme un soulignement de stylo).", "Paramètres", "Majeur"),
        (M, "Style d'annotation", "Barrer (trait au travers)", "Sélectionner « Barrer ».", "Les mots sont barrés d'un trait horizontal (effet « rayé »).", "Paramètres", "Majeur"),
        (M, "Style d'annotation", "Onduler (trait ondulé)", "Sélectionner « Onduler ».", "Trait ondulé sous les mots (style « erreur orthographique » de Word).", "Paramètres", "Mineur"),
        # ---------- Options recherche ----------
        (M, "Options de recherche", "Sensible à la casse", "Cocher la case « Sensible à la casse ». Mot = « Test ». PDF contient seulement « test » (en minuscule).", "Aucun mot surligné (la majuscule T ne matche pas le t minuscule).", "Paramètres", "Majeur"),
        (M, "Options de recherche", "Mots entiers seulement", "Cocher « Mots entiers ». Mot = « droit ». PDF contient « droite » et « droit ».", "Seul « droit » est surligné, pas « droite » (« droit » est un préfixe de « droite », donc ignoré en mode mots entiers).", "Paramètres", "Majeur"),
        (M, "Options de recherche", "1ʳᵉ occurrence par page seulement", "Cocher l'option. Mot = « le » sur un texte français normal.", "Sur chaque page, seul le 1er « le » est surligné (les autres sont ignorés). Utile pour éviter le bruit visuel sur les mots fréquents.", "Paramètres", "Mineur"),
        (M, "Options de recherche", "Limite max d'occurrences", "Régler le slider à 50. Mot très fréquent comme « le ».", "Le surlignage s'arrête après 50 trouvailles dans le fichier. Évite les très gros PDF saturés.", "Paramètres", "Mineur"),
        # ---------- Profils ----------
        (M, "Profils prédéfinis", "Profil Académique", "Sélectionner « Académique » dans le menu déroulant Profil, exécuter.", "Surlignage automatique de mots prédéfinis : « important » (jaune), « définition » (vert), « question » (orange). Pas besoin de saisir la liste manuelle.", "Paramètres", "Majeur"),
        (M, "Profils prédéfinis", "Profil Juridique", "Profil = « Juridique ».", "Surlignage de termes juridiques : « risque » (rouge), « obligation » (jaune), « définition » (vert).", "Paramètres", "Majeur"),
        (M, "Profils prédéfinis", "Profil Médical", "Profil = « Médical ».", "Surlignage de termes médicaux : « posologie », « contre-indication », « allergie ».", "Paramètres", "Mineur"),
        (M, "Profils prédéfinis", "Aucun profil (manuel)", "Laisser le menu Profil vide, utiliser la liste manuelle.", "Le profil est ignoré, la liste manuelle prend le relais.", "Paramètres", "Bloquant"),
        # ---------- Import Excel ----------
        (M, "Import Excel/CSV de mots", "Charger un glossaire", "Cliquer « Importer depuis Excel/CSV », charger words_glossary.xlsx. Ce fichier contient 8 mots avec leur couleur et style.", "La liste manuelle est vidée puis remplie avec les 8 mots et leur couleur d'origine. Utile pour réutiliser un même glossaire métier.", "IHM", "Majeur"),
        (M, "Import Excel/CSV de mots", "Format CSV", "Charger un CSV avec colonnes : word, color, style.", "Liste remplie en respectant la couleur (ex : #FF6B6B → rouge) et le style (highlight/underline/strikeout/squiggly).", "Paramètres", "Mineur"),
        (M, "Import Excel/CSV de mots", "Fichier non supporté", "Charger un fichier .txt à la place d'un .xlsx ou .csv.", "Erreur explicite : « Échec de l'import : format non supporté (utiliser .xlsx ou .csv) ». Pas de plantage.", "Cas limites", "Majeur"),
        # ---------- NER ----------
        (M, "Détection automatique d'entités (NER)", "Détection multi-types", "Cocher « Surligner les entités nommées ». PDF contenant : un email « contact@exemple.fr », un téléphone « 06 12 34 56 78 », une date « 15/03/2026 », un montant « 1 234,50 € ». Exécuter.", "Les 4 types sont automatiquement détectés et surlignés avec une couleur par type. Pas besoin de saisir manuellement de motif.", "Paramètres", "Majeur"),
        (M, "Détection automatique d'entités (NER)", "Détection d'IBAN", "PDF contenant un IBAN type « FR76 1234 5678 9012 3456 7890 123 ».", "L'IBAN est correctement détecté et surligné (utile pour caviardage financier).", "Paramètres", "Mineur"),
        # ---------- Groupes nommés (regex avancée) ----------
        (M, "Motifs regex avec groupes nommés", "Couleur par catégorie", "Dans le champ regex, saisir : `(?P<date>\\d{4}-\\d{2}-\\d{2})|(?P<email>[\\w.]+@[\\w.]+)`. Cela signifie : « date au format AAAA-MM-JJ OU adresse email ».", "Les dates sont surlignées d'une couleur (ex : jaune), les emails d'une autre (ex : bleu). 2 catégories visuellement distinctes en un seul passage.", "Paramètres", "Majeur"),
        (M, "Motifs regex avec groupes nommés", "Regex sans groupe nommé", "Saisir « \\d+ » (= un ou plusieurs chiffres, mais sans étiquette de groupe).", "Erreur explicite : « Le motif doit contenir au moins un groupe nommé `(?P<nom>...)` ». Pas de plantage.", "Cas limites", "Mineur"),
        (M, "Motifs regex avec groupes nommés", "Regex mal formée", "Saisir « [abc( » (parenthèse non fermée).", "Erreur explicite : « Expression régulière invalide : missing ) at position 5 ». Pas de plantage.", "Cas limites", "Majeur"),
        # ---------- Suffixe ----------
        (M, "Suffixe du fichier de sortie", "Personnalisation", "Dans le champ suffixe, remplacer « _highlighted » par « _v2026 ».", "Les fichiers de sortie sont nommés `{nom}_v2026.pdf` au lieu de `{nom}_highlighted.pdf`.", "Paramètres", "Mineur"),
    ]


def _annotateur() -> list[tuple]:
    # Types d'annotations PDF :
    # - « note » (text)     : petite icône bulle qui ouvre un popup au clic
    # - « texte libre » (freetext) : boîte de texte visible en permanence
    # - « surlignage » (highlight) : fond coloré semi-transparent
    # - « tampon » (stamp)  : image type APPROUVÉ / VALIDÉ
    # AcroForm = format de formulaire PDF (champs remplissables).
    M = "Annotateur"
    return [
        # ---------- Note simple ----------
        (M, "Note (icône popup)", "Annotation à coordonnées fixes", "Type = note. Saisir x=100, y=150 (= 100 points depuis bord gauche, 150 depuis bord supérieur). Texte = « À valider par le service juridique ». Exécuter.", "Une petite icône jaune apparaît à la position indiquée. Clic sur l'icône dans Acrobat ouvre un popup avec le texte saisi.", "IHM", "Bloquant"),
        (M, "Note (icône popup)", "Couleur personnalisée", "Choisir une couleur dans la palette (ex : rouge), exécuter.", "Note avec icône rouge (au lieu du jaune par défaut). Visuellement plus alarmante.", "Paramètres", "Majeur"),
        (M, "Note (icône popup)", "Sur plusieurs pages", "Champ Pages = « 1,3,5 » (= pages 1, 3 et 5 uniquement).", "L'annotation est dupliquée à la même position sur les 3 pages indiquées.", "Paramètres", "Majeur"),
        (M, "Note (icône popup)", "Page hors limite", "Champ Pages = « 99 » sur un PDF de 5 pages.", "Avertissement : « Page 99 hors limites (PDF a 5 pages) ». Aucune annotation ajoutée.", "Cas limites", "Majeur"),
        # ---------- Texte libre ----------
        (M, "Texte libre (boîte visible)", "Boîte de texte multilignes", "Type = texte libre. Dimensions = 200×60 (= boîte 200 points de large, 60 de haut). Texte sur 2 lignes : « Note importante\\nVoir page 5 ».", "Une boîte rectangulaire visible en permanence (pas besoin de cliquer) contient le texte sur 2 lignes.", "Paramètres", "Majeur"),
        (M, "Texte libre (boîte visible)", "Police et taille", "Choisir police = Times, taille = 14.", "Le texte est rendu en Times Roman 14 pt (au lieu de Helvetica 11 par défaut).", "Paramètres", "Mineur"),
        # ---------- Surlignage manuel ----------
        (M, "Surlignage rectangulaire", "Zone fixe", "Type = surlignage. Dimensions 300×20 à x=72, y=200.", "Un rectangle jaune semi-transparent couvre la zone spécifiée (utile pour souligner un paragraphe précis).", "Paramètres", "Mineur"),
        # ---------- Tampon ----------
        (M, "Tampon (stamp)", "Tampon « APPROUVÉ »", "Type = tampon, texte = « APPROUVÉ ».", "Un tampon de type approbation apparaît à la position (effet officiel).", "Paramètres", "Mineur"),
        # ---------- Notes ancrées (A4) ----------
        # Ancrer = attacher l'annotation à un mot du texte (au lieu de coordonnées
        # fixes), pour que la note suive le mot même si la mise en page change.
        (M, "Notes ancrées à un mot", "Ancrage sur un mot", "Champ Mot = « confidentiel ». Modèle de commentaire = « À valider : {word} ». {word} sera remplacé par le mot trouvé. Cliquer « Exécuter A4 ».", "Chaque occurrence de « confidentiel » dans le PDF reçoit une note popup automatiquement attachée. Le texte du popup contient « À valider : confidentiel ».", "IHM", "Majeur"),
        (M, "Notes ancrées à un mot", "Motif regex pour dates", "Cocher la case « Motif (regex) ». Saisir : `\\d{4}-\\d{2}-\\d{2}` qui signifie « 4 chiffres - 2 chiffres - 2 chiffres » (= une date au format AAAA-MM-JJ, ex : 2026-03-15).", "Chaque date trouvée au format ISO reçoit une note. Permet d'annoter toutes les dates en un seul passage.", "Paramètres", "Majeur"),
        (M, "Notes ancrées à un mot", "1 seule par page", "Cocher « 1ʳᵉ par page ». Mot = « le » (très fréquent en français).", "Une seule note par page (sur le 1er « le » trouvé). Évite de saturer les pages quand le mot est très fréquent.", "Paramètres", "Mineur"),
        (M, "Notes ancrées à un mot", "Variables dans le modèle", "Modèle = « Trouvé : {word} en page {page} par {user} le {date} ». Variables disponibles : {word}, {page}, {user} (= identifiant Windows), {date} (= date du jour).", "Chaque note affiche par exemple : « Trouvé : confidentiel en page 3 par Emmanuel le 2026-03-15 ». Utile pour tracer qui a annoté et quand.", "Paramètres", "Mineur"),
        # ---------- CSV import (A5) ----------
        (M, "Annotations en lot (CSV)", "Import depuis un CSV", "Charger d'abord le PDF à annoter. Cliquer « Importer un CSV ». Sélectionner annotations_batch.csv (qui contient 5 lignes : 1 par annotation à créer).", "Les 5 annotations du CSV sont créées d'un coup sur le PDF. Permet de scripter en masse depuis Excel.", "IHM", "Majeur"),
        (M, "Annotations en lot (CSV)", "Position via texte ancré", "Le CSV peut contenir une colonne « anchor_text ». Au lieu de saisir x/y, on indique un texte (ex : « Signature : ») et l'annotation se place automatiquement sur la 1re occurrence trouvée.", "L'annotation se positionne à l'emplacement exact du texte indiqué. Plus robuste que les coordonnées fixes en cas de modification du PDF.", "Paramètres", "Majeur"),
        (M, "Annotations en lot (CSV)", "Ligne invalide ignorée", "CSV avec une ligne ayant page=999 sur un PDF de 5 pages.", "La ligne fautive est ignorée avec un avertissement. Les 4 autres lignes valides sont appliquées normalement.", "Cas limites", "Mineur"),
        # ---------- Form fill (A7) ----------
        # AcroForm = format de formulaire PDF avec champs remplissables
        # (similaire à un Word Form). Permet de pré-remplir N PDF d'un coup.
        (M, "Remplissage formulaire (lot)", "Génération de PDF en masse", "Charger d'abord input_formulaire.pdf (= modèle avec champs : nom, prénom, date, service, matricule). Cliquer « Lancer le remplissage en masse ». Sélectionner form_data.xlsx (4 lignes de données). Choisir un dossier de sortie.", "4 PDF sont générés (1 par ligne Excel), chacun avec ses champs remplis (ex : « Dupond_Jean.pdf », « Martin_Marie.pdf »). Idéal pour générer des attestations, contrats, bulletins.", "IHM", "Majeur"),
        (M, "Remplissage formulaire (lot)", "Aplatissement (champs verrouillés)", "Ouvrir un PDF généré dans Acrobat.", "Les champs sont « aplatis » (non éditables). Aucun risque de modification ultérieure. Comportement par défaut pour signer/archiver.", "Sorties", "Majeur"),
        (M, "Remplissage formulaire (lot)", "PDF sans champs", "Utiliser input_nominal.pdf (PDF sans aucun champ AcroForm) comme modèle.", "Erreur claire : « Aucun champ AcroForm trouvé dans le modèle ». Pas de plantage.", "Cas limites", "Majeur"),
    ]


def _renommeur() -> list[tuple]:
    # Le Renommeur utilise des « modèles » (templates) avec des balises type {YYYY}
    # qui sont remplacées par les métadonnées extraites du PDF.
    # Variables : {YYYY}=année, {A1}=1er auteur, {A3etal}=jusqu'à 3 auteurs,
    # {T}=titre complet, {Tshort}=titre court, {J}=journal, {Jabbr}=abréviation,
    # {DOI}=identifiant DOI (de la forme 10.1103/PhysRevLett.99.012345).
    M = "Renommeur"
    return [
        # ---------- Modèle de nom ----------
        (M, "Modèle de nom (template)", "Modèle par défaut", "Charger 3 PDF d'articles scientifiques. Le modèle pré-rempli est `{YYYY} - {A3etal} - {T}` (= Année - Auteurs - Titre).", "Le tableau d'aperçu affiche par exemple : « article1.pdf → 2024 - Curie & al - Effet photoélectrique.pdf ». Cliquer Exécuter renomme effectivement les fichiers sur le disque.", "IHM", "Bloquant"),
        (M, "Modèle de nom (template)", "Modèle personnalisé court", "Effacer le modèle, saisir `{A1}_{YYYY}` (= 1er auteur underscore année).", "Aperçu affiche par exemple : « Curie_2024.pdf ».", "Paramètres", "Majeur"),
        (M, "Modèle de nom (template)", "Convertir en minuscules", "Cocher la case « Convertir en minuscules ».", "Tous les noms proposés deviennent en minuscules : « 2024 - curie - effet.pdf ».", "Paramètres", "Mineur"),
        (M, "Modèle de nom (template)", "Remplacer espaces par underscore", "Cocher « Remplacer espaces par _ ».", "Tous les espaces dans les noms sont remplacés : « 2024_-_Curie_-_Effet.pdf ».", "Paramètres", "Mineur"),
        # ---------- Extraction métadonnées ----------
        (M, "Extraction métadonnées", "PDF avec DOI", "Charger input_with_doi.pdf. Un DOI est un identifiant unique d'article scientifique de la forme « 10.xxxx/yyyy » imprimé en bas de la 1re page.", "L'aperçu affiche correctement : Titre, Auteurs (séparés par virgules), Année, DOI extrait du texte.", "Entrées", "Majeur"),
        (M, "Extraction métadonnées", "PDF sans métadonnées", "Charger un PDF nominal sans métadonnées explicites.", "Les champs sont vides, le nom proposé contient XXXX (année inconnue) ou Unknown (auteur inconnu).", "Cas limites", "Mineur"),
        # ---------- CrossRef ----------
        # CrossRef est un service web gratuit qui, à partir d'un DOI, retourne
        # les métadonnées canoniques (titre exact, liste complète des auteurs,
        # journal, année). Permet de fiabiliser les noms.
        (M, "Enrichissement CrossRef", "Récupération via DOI", "Cocher la case « Enrichir via CrossRef si DOI détecté », charger input_with_doi.pdf, cliquer Aperçu.", "L'aperçu affiche les métadonnées récupérées depuis api.crossref.org : auteurs complets (ex : « Curie, Marie » au lieu de « M. Curie »), titre canonique, journal.", "Paramètres", "Majeur"),
        (M, "Enrichissement CrossRef", "Réseau coupé", "Couper le Wi-Fi / Ethernet, cocher CrossRef, exécuter.", "Aucune erreur bloquante. Logs : « CrossRef échec réseau, repli sur métadonnées locales ». Le PDF est tout de même renommé avec les métadonnées extraites localement.", "Robustesse", "Majeur"),
        (M, "Enrichissement CrossRef", "DOI inexistant", "PDF avec un DOI bidon (ex : « 10.9999/inexistant_xyz »).", "Logs : « CrossRef 404 — DOI introuvable ». Le renommage utilise les métadonnées locales.", "Cas limites", "Mineur"),
        (M, "Enrichissement CrossRef", "Cache local (rapidité)", "Lancer une 1re fois sur un DOI puis une 2e fois.", "1er appel = ~1-2 secondes. 2e appel = instantané (< 50 ms) car la réponse est mise en cache dans %APPDATA%\\PDFToolsPro\\crossref_cache.", "Performance", "Mineur"),
        # ---------- Modèles conditionnels ----------
        (M, "Modèles conditionnels", "Suffixe optionnel (?)", "Saisir le modèle `{YYYY?-}{A1}` qui signifie : « afficher l'année suivie d'un tiret, mais seulement si l'année existe ». Charger un PDF sans année.", "Le nom proposé est juste « Curie.pdf » (pas de tiret orphelin devant). Sur un PDF avec année : « 2024-Curie.pdf ».", "Paramètres", "Mineur"),
        (M, "Modèles conditionnels", "Valeur de repli (|)", "Modèle `{YYYY|\"sans-date\"}` (= si l'année est vide, écrire « sans-date »). PDF sans année.", "Le nom est « sans-date.pdf ».", "Paramètres", "Mineur"),
        # ---------- Arborescence ----------
        (M, "Arborescence (sous-dossiers)", "Création automatique de dossiers", "Cocher « Mode arborescence ». Modèle = `{YYYY}/{Jabbr}/{Tshort}.pdf` (les `/` créent des sous-dossiers : Année → Journal → Fichier).", "Le PDF est rangé dans la structure : par exemple `2024/Nature/EffetPhotoelect.pdf`. Les sous-dossiers `2024/` et `2024/Nature/` sont créés automatiquement.", "Paramètres", "Majeur"),
        (M, "Arborescence (sous-dossiers)", "Préservation des originaux", "Mode arborescence activé, vérifier que les PDF d'origine restent intacts.", "Le fichier source dans son dossier d'origine est conservé. Un duplicata est placé dans la nouvelle arborescence (mode copie).", "Sorties", "Majeur"),
        (M, "Arborescence (sous-dossiers)", "Caractères interdits Windows", "Métadonnées dont le titre contient des « / », « : », « * » (interdits dans les noms Windows).", "Caractères automatiquement remplacés par _ ou supprimés. Aucun plantage.", "Cas limites", "Mineur"),
        # ---------- Exports bibliographiques ----------
        # BibTeX = format texte (.bib) utilisé en LaTeX et bibliothèques scientifiques.
        # RIS = format texte (.ris) compatible EndNote, Mendeley, Zotero.
        # CSL-JSON = format JSON moderne natif de Zotero.
        (M, "Export bibliographique BibTeX", "Lot de 3 PDF", "Charger 3 PDF, cliquer sur le bouton « BibTeX ». Choisir où enregistrer le fichier biblio.bib.", "Un fichier .bib est créé contenant 3 entrées du type `@article{Curie2024Effet, title={...}, author={Curie, Marie and ...}, year={2024}, doi={10.xxx/yyy}}`. Importable dans LaTeX, Zotero, Mendeley.", "Sorties", "Majeur"),
        (M, "Export bibliographique BibTeX", "Échappement caractères spéciaux", "PDF dont le titre contient « & » et « { } » (caractères réservés BibTeX).", "Le fichier .bib échappe correctement : « \\& », « \\{ », « \\} ». Pas d'erreur de parsing au chargement dans LaTeX.", "Sorties", "Mineur"),
        (M, "Export bibliographique RIS", "Compatibilité EndNote/Mendeley", "Cliquer sur « RIS ».", "Un fichier .ris créé avec la structure standard : `TY  - JOUR` (type = journal), `TI  - Titre`, `AU  - Auteur`, `PY  - 2024`, `DO  - DOI`, `ER  -` (fin d'entrée). Importable dans EndNote ou Mendeley.", "Sorties", "Mineur"),
        (M, "Export bibliographique CSL-JSON", "Compatibilité Zotero", "Cliquer sur « CSL-JSON ».", "Un fichier .json créé avec un tableau d'objets respectant le schéma CSL (Citation Style Language) : `{id, type:\"article-journal\", title, author:[{family, given}], issued:{date-parts:[[2024]]}, DOI}`. Importable directement dans Zotero.", "Sorties", "Mineur"),
        # ---------- Aperçu ----------
        (M, "Aperçu avant exécution", "Tableau Original → Proposé", "Saisir n'importe quel modèle, observer le tableau en haut.", "Tableau à 2 colonnes : « Nom actuel » | « Nom proposé ». Se met à jour en temps réel à chaque modification du modèle. Permet de valider avant de renommer.", "IHM", "Bloquant"),
        (M, "Aperçu avant exécution", "Gestion doublons", "Cocher « Gérer les doublons », renommer 2 PDF différents avec un modèle produisant le même nom (ex : `{YYYY}` sur 2 PDF de 2024).", "Le 1er reçoit son nom (« 2024.pdf »), le 2e reçoit un suffixe : « 2024 (2).pdf ». Aucun fichier n'est écrasé.", "Paramètres", "Majeur"),
        # ---------- Longueur ----------
        (M, "Longueur maximale", "Troncature à 200 caractères", "Régler le slider à 200, modèle = `{T}` sur un PDF avec un titre très long (>200 chars).", "Le nom proposé est tronqué à 200 caractères. L'extension .pdf est préservée. Pas d'erreur Windows MAX_PATH.", "Paramètres", "Mineur"),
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
  /* Badges discrets (sévérité visible, catégorie en texte gris au survol) */
  .badge-row { display:flex; gap:4px; flex-wrap:wrap; margin-top:4px;
    align-items:center; }
  .sev { display:inline-block; padding:1px 6px; border-radius:99px;
    font-size:10px; font-weight:600; }
  .sev-Bloquant { background:#fee2e2; color:#991b1b; }
  .sev-Majeur { background:#fef3c7; color:#92400e; }
  .sev-Mineur { background:#e0f2fe; color:#0c4a6e; }
  .sev-Cosmétique { background:#f3e8ff; color:#6b21a8; }
  /* Catégorie : volontairement minimaliste, juste un texte gris */
  .cat { font-size:10px; color:var(--muted); font-style:italic; }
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
