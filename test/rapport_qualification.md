# Rapport de qualification - PDF Tools Pro v1.0.0

> Squelette a completer apres execution des tests.  Les sections 3
> (synthese chiffree), 4 (anomalies) et 6 (conclusion) sont remplies a
> partir de `validation_ihm.html` (export JSON/MD) et du JSON emis par
> `scripts/run_tests.py`.

---

## 1. Identification

| Champ | Valeur |
|---|---|
| Outil qualifie | **PDF Tools Pro** |
| Version | **1.0.0** |
| Langage / framework | Python 3.11 / CustomTkinter |
| Back-end PDF | PyMuPDF (fitz), PyPDF2, reportlab, Pillow |
| Plateforme cible | Windows 10 / 11 (64 bits) |
| Date de qualification | ____/____/________ |
| Testeur | ___________________ |
| Responsable QA | ___________________ |
| Environnement | OS: ________ / Python: ________ / RAM: ________ |

---

## 2. Perimetre de la qualification

### 2.1 Exigences couvertes

42 exigences synthetiques REQ-PDFT-001..REQ-PDFT-042 sont tracees dans
la matrice des tests (colonne `Exigence_liee`).

### 2.2 Modules testes

| Module | Description |
|---|---|
| MainWindow | Shell applicatif, navigation sidebar, raccourcis clavier |
| Toolkit | 22 operations PDF dont MERGE, SPLIT, COMPRESS, REORDER, IMAGES_TO_PDF |
| Highlighter | Surlignage par mots / expressions / mode whole_word |
| Extractor | Extraction d'annotations vers xlsx / csv / json + screenshots |
| Annotator | Ajout d'annotations texte / highlight multi-pages |
| Renamer | Renommage intelligent via metadonnees + templates |
| Settings | Theme, langue, workers, compression, log level |
| PageReorderPanel | Composant drag-and-drop pour reordonner des pages |

### 2.3 Hors perimetre

- OCR (dependance optionnelle pytesseract)
- Conversion WEB_TO_PDF (weasyprint/pdfkit optionnel)
- Conversion Excel -> PDF (dependance systeme)
- Page `help` : contenu statique sans interaction

### 2.4 Methodologie

- **Categories**: IHM, Parametres, Entrees, Sorties, Cas limites,
  Performance, Robustesse, Regression.
- **Pairwise** (All-pairs) pour les jeux de parametres a N >= 3
  dimensions (Highlighter, Renamer, Extractor, Compress, Annotator,
  Settings).
- **Tracabilite** REQ <-> Test via la colonne `Exigence_liee` dans
  `matrice_tests.xlsx`.
- **Automatisation partielle** : 9 tests deterministes executes par
  `scripts/run_tests.py` ; les tests IHM et interactifs sont valides
  via `validation_ihm.html`.

### 2.5 Volume

| Categorie | Nombre |
|---|---:|
| IHM | 10 |
| Parametres | 13 |
| Entrees | 8 |
| Sorties | 6 |
| Cas limites | 7 |
| Performance | 3 |
| Robustesse | 3 |
| Regression | 2 |
| **Total** | **52** |

---

## 3. Environnement et pre-requis

### 3.1 Pre-requis logiciel

- Python >= 3.11
- `pip install -r requirements.txt` (customtkinter, PyMuPDF, PyPDF2,
  pandas, openpyxl, Pillow, reportlab, unidecode)
- Espace disque > 500 Mo libre

### 3.2 Fichiers d'entree

Les fixtures sont regenerables a l'identique via
`scripts/_build_inputs.py`.

| Fichier | Description | Taille |
|---|---|---:|
| `input_nominal.pdf` | 3 pages avec metadonnees et mots cibles | ~5 Ko |
| `input_vide.pdf` | 1 page blanche | ~1 Ko |
| `input_volumineux.pdf` | 100 pages, ~1.1 Mo | ~1.1 Mo |
| `input_mauvais_format.pdf` | CSV renomme en .pdf | ~50 o |
| `input_eaieuo_special.pdf` | Nom avec caracteres speciaux | ~2 Ko |
| `input_images.pdf` | PDF contenant 3 images | ~6 Ko |
| `input_annotations.pdf` | 2 pages + highlights + notes + DOI | ~5 Ko |
| `input_protege.pdf` | Protege par mdp (user=Test123) | ~2 Ko |
| `input_corrompu.pdf` | Partiellement corrompu (octets nuls) | ~1 Ko |
| `input_formulaire.pdf` | Formulaire AcroForm 3 champs | ~3 Ko |
| `input_nominal.png` | Image PNG 800x600 | ~6 Ko |
| `input_nominal.jpg` | Image JPEG 800x600 | ~15 Ko |
| `input_nominal.xlsx` | Excel 5 lignes | ~5 Ko |
| `input_images/` | Sous-dossier PNG + JPG + BMP + TIFF | - |

### 3.3 Fichiers de reference

Baseline gelee par `scripts/_build_references.py` (execute une fois le
back-end fige).  Liste des refs:

| Reference | Test couvert |
|---|---|
| `ref_T-032_highlight.pdf` | T-032 Highlighter nominale |
| `ref_T-033_extract.xlsx` / `.csv` / `.json` | T-033 Extractor multi-format |
| `ref_T-034_renamed.txt` | T-034 Renamer preview |
| `ref_T-035_merge.pdf` | T-035 MERGE |
| `ref_T-036_split/` | T-036 SPLIT |
| `ref_T-037_compress.pdf` | T-037 COMPRESS |
| `ref_T-051_whole_word.json` | T-051 regression whole_word |
| `ref_T-052_allpages.pdf` | T-052 regression single-open |

---

## 4. Execution

### 4.1 Tests automatises

```bash
python scripts/run_tests.py               # tous les tests automatises
python scripts/run_tests.py --ids T-045   # un test specifique
python scripts/run_tests.py --json out.json
```

Le runner couvre **9 tests** (T-032, T-033, T-035, T-036, T-037, T-045,
T-047, T-051, T-052).  Il produit les artefacts dans `outputs_reels/`
puis diffe contre `outputs_reference/` via `compare_outputs.py`.

### 4.2 Tests IHM

Ouvrir `validation_ihm.html` dans un navigateur et:

1. Renseigner les meta (testeur, date).
2. Pour chaque test, derouler l'etape manuelle decrite dans "Donnees
   d'entree", observer le "Resultat attendu", puis:
   - selectionner `OK` / `NOK` / `NA`,
   - completer `Resultat obtenu` et `Commentaires`.
3. L'etat est sauvegarde automatiquement (localStorage).
4. A la fin : `Exporter JSON` (sauvegarde machine) et `Exporter
   Markdown` (inserer dans la section 5 ci-dessous).

### 4.3 Tests semi-automatiques

Les tests suivants necessitent une action manuelle doublee d'une
observation automatisee :

| Test | Action manuelle | Verification auto |
|---|---|---|
| T-010 | Lancer MERGE 5 fichiers | Presence de ProgressBar visible |
| T-030 | Charger input_protege.pdf | Log "document protected" |
| T-048 | Cliquer Annuler pendant worker | Log "Operation cancelled" |

---

## 5. Resultats

### 5.1 Synthese globale

| Indicateur | Valeur |
|---|---:|
| Tests total | 52 |
| Tests OK | ______ |
| Tests NOK | ______ |
| Tests NA | ______ |
| Tests non executes | ______ |
| Taux de reussite (OK / (OK+NOK)) | ______% |

> Remplir depuis `validation_ihm.html` (KPI en haut de page).

### 5.2 Resultats par categorie

| Categorie | Total | OK | NOK | NA | Taux |
|---|:---:|:---:|:---:|:---:|:---:|
| IHM | 10 | | | | |
| Parametres | 13 | | | | |
| Entrees | 8 | | | | |
| Sorties | 6 | | | | |
| Cas_limites | 7 | | | | |
| Performance | 3 | | | | |
| Robustesse | 3 | | | | |
| Regression | 2 | | | | |
| **Total** | **52** | | | | |

### 5.3 Resultats tests automatises

Coller ici la sortie de `python scripts/run_tests.py` :

```
(pour memoire, sortie de la derniere execution ci-dessous)
Total: 9  OK=?  NOK=?  Erreur=?  NA=?
```

---

## 6. Anomalies detectees

### 6.1 Severite Bloquante (0 tolere)

| ID anomalie | Test | Description | Impact | Statut |
|---|---|---|---|---|
| | | | | |

### 6.2 Severite Majeure

| ID anomalie | Test | Description | Impact | Statut |
|---|---|---|---|---|
| | | | | |

### 6.3 Severite Moyenne

| ID anomalie | Test | Description | Impact | Statut |
|---|---|---|---|---|
| | | | | |

### 6.4 Severite Mineure

| ID anomalie | Test | Description | Impact | Statut |
|---|---|---|---|---|
| | | | | |

---

## 7. Couverture

### 7.1 Tracabilite REQ <-> Tests

Voir `matrice_tests.xlsx` feuille `Tests`, colonne `Exigence_liee`.

- 42 exigences identifiees (REQ-PDFT-001..042)
- 52 tests repartis, chaque test lie a une exigence
- Couverture: **1 exigence = au moins 1 test**

### 7.2 Couverture par module

| Module | Tests | Tests regression | Couverture estimee |
|---|:---:|:---:|---|
| MainWindow | 5 | 0 | navigation + raccourcis + taille |
| Highlighter | 9 | 1 | 3 modes x 4 parametres + perf + regression |
| Renamer | 7 | 0 | 6 pairwise + dry_run |
| Extractor | 5 | 0 | 3 formats x 3 parametres |
| Toolkit | 14 | 0 | 22 operations, focus MERGE/SPLIT/COMPRESS/REORDER |
| Annotator | 2 | 1 | ajout nominal + multi-pages |
| Settings | 1 | 0 | theme live (UI seulement) |
| PageReorderPanel | 1 | 0 | drag-drop |

### 7.3 Hors couverture

- OCR, WEB_TO_PDF, XLSX_TO_PDF (dependances optionnelles)
- Accessibilite clavier/lecteur ecran (hors perimetre)
- Tests multiplateformes (plateforme cible = Windows uniquement)

---

## 8. Criteres d'acceptation

| Critere | Seuil | Mesure | Verdict |
|---|:---:|:---:|:---:|
| Taux de reussite global | >= 90% | _____ % | _____ |
| Anomalies bloquantes | 0 | _____ | _____ |
| Anomalies majeures | resolvables avant release | _____ | _____ |
| Duree 100p highlight | < 300s | _____ s | _____ |
| RAM pointe | < 500 Mo | _____ Mo | _____ |
| Ratio COMPRESS volumineux | > 20% | _____ % | _____ |

---

## 9. Conclusion

### 9.1 Verdict

- [ ] **QUALIFIE** - L'outil repond a toutes les exigences
- [ ] **QUALIFIE AVEC RESERVES** - Des anomalies mineures sont
  documentees mais non bloquantes
- [ ] **NON QUALIFIE** - Anomalies bloquantes ou majeures non
  resolues

### 9.2 Commentaires du testeur

_______________________________________________________________

_______________________________________________________________

_______________________________________________________________

### 9.3 Recommandations

- [ ] _________________________________________________
- [ ] _________________________________________________
- [ ] _________________________________________________

---

## 10. Signatures

| Role | Nom | Date | Signature |
|---|---|---|---|
| Testeur | | | |
| Responsable QA | | | |
| Chef de projet | | | |

---

## Annexes

- **Annexe A** - Matrice de tests : `matrice_tests.xlsx`
- **Annexe B** - Validation IHM (interactive) : `validation_ihm.html`
- **Annexe C** - Fichiers d'entree : `inputs/`
- **Annexe D** - Sorties de reference : `outputs_reference/`
- **Annexe E** - Sorties reelles : `outputs_reels/`
- **Annexe F** - Scripts :
  - `scripts/_build_inputs.py` (regeneration fixtures)
  - `scripts/_build_references.py` (regeneration references)
  - `scripts/_build_matrix.py` (regeneration de la matrice xlsx)
  - `scripts/run_tests.py` (executor automatise)
  - `scripts/compare_outputs.py` (diff reels vs refs)

---

_Document genere par la methodologie "QA Qualification" PDF Tools Pro._
