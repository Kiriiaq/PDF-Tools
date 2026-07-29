# Rapport de qualification — PDF Tools Pro v1.1.0-audit

> Document de qualification produit conformément au prompt
> « Qualification d'outil à IHM ». Traçabilité
> test → fonctionnalité → exigence assurée par les colonnes
> *Exigence liée* et *Fonctionnalité* de la matrice.

---

## 1. Identification

| Champ | Valeur |
|---|---|
| **Outil** | PDF Tools Pro |
| **Version** | 1.1.0-audit |
| **Type** | Outil interne (suite desktop de traitement PDF) |
| **Stack** | Python 3.11 + CustomTkinter 5.2 / PyMuPDF / pypdf / Pillow / reportlab / openpyxl / pandas |
| **Stack optionnel (audit)** | pytesseract · pdfplumber · pymupdf4llm · pikepdf · rapidfuzz · requests · bibtexparser |
| **Testeur principal** | *(à compléter — voir `validation_ihm.html`)* |
| **Date de campagne** | *(à compléter)* |
| **Environnement** | *(à compléter — ex. `Windows 11 23H2 / Python 3.11.9 / CTk 5.2.2 / PyInstaller 6.20`)* |
| **Reference de build** | *(à compléter — ex. `branch feat/audit-implementations @ ef5983a / dist v1.1.0`)* |
| **Méthode** | Tests manuels guidés via `validation_ihm.html` + tests headless via `scripts/run_tests.py` + non-régression via `scripts/compare_outputs.py` |

---

## 2. Périmètre testé

### 2.1 Modules testés

- **MainWindow** (`src/ui/main_window.py`) : sidebar, header, raccourcis Ctrl+1..Ctrl+6, navigation
- **Composants partagés** : DestinationPanel, FileListPanel, LogPanel, WorkflowPanel
- **5 pages métier** : Toolkit, Annotateur, Extracteur, Surlignage, Renommeur (+ Help read-only)
- **Threading** (`src/utils/threading_utils.py`) : worker + annulation coopérative
- **Modules métier v1.0** : `toolkit.py`, `highlighter.py`, `extractor.py`, `annotator.py`, `renamer.py`, `pdf_engine.py`
- **Modules métier v1.1 audit** : `ocr.py`, `table_extractor.py`, `pdfa.py`, `page_organizer.py`, `watermark_advanced.py`, `highlight_profiles.py`, `fuzzy_matching.py`, `ner.py`, `crossref.py`, `dedup.py`, `biblio.py`

### 2.2 Hors-périmètre

- Module Help (statique, sans logique métier)
- Splash screen (`src/utils/splash_screen.py`)
- Mode `light` (alias de `DARK_THEME` en v1.0.x)
- Operations `web_to_pdf` (dépendances externes hors scope qualification)
- Module DnD `tkinterdnd2` (optionnel)
- Features audit nécessitant un viewer intégré (A1 viewer, A8 stylus capture — limités à la persistance)

### 2.3 Exigences couvertes (220 tests / 12 familles d'exigences)

| Famille | Nombre | Tests | Couverture |
|---|---|---|---|
| `REQ-UI-XX` (visibilité IHM, sidebar, panels) | 50 | T-001 → T-050 | 100 % |
| `REQ-PRM-XX` (paramètres opérations + audit) | 40 | T-051 → T-090 | 100 % |
| `REQ-IN-XX` (entrées, fichiers, encodages) | 25 | T-091 → T-115 | 100 % |
| `REQ-OUT-XX` (sorties, formats, validité) | 30 | T-116 → T-145 | 100 % |
| `REQ-LIM-XX` (bornes, cas limites) | 20 | T-146 → T-165 | 100 % |
| `REQ-PERF-XX` (performance) | 10 | T-166 → T-175 | 100 % |
| `REQ-ROB-XX` (robustesse, deps manquantes, réseau) | 15 | T-176 → T-190 | 100 % |
| `REQ-REG-XX` (golden master non-régression) | 30 | T-191 → T-220 | 100 % |

La matrice exhaustive (8 catégories) figure dans `test/matrice_tests.xlsx`.

---

## 3. Synthèse chiffrée

> Section à mettre à jour après chaque campagne. Lecture automatique
> via la feuille `Synthese` du `matrice_tests.xlsx` (formules COUNTIF)
> ou via le bouton « Exporter Markdown » de `validation_ihm.html`.

### 3.1 Statut global

| Statut | Nombre | % |
|---|---|---|
| ✅ OK | *(N)* | *(%)* |
| ❌ NOK | *(N)* | *(%)* |
| ➖ NA | *(N)* | *(%)* |
| ⏳ En attente | *(N)* | *(%)* |
| **Total planifié** | **220** | **100 %** |
| **Taux OK / exécutés** | *(X %)* | — |

### 3.2 Par catégorie

| Catégorie | Total | OK | NOK | NA | Taux OK |
|---|---|---|---|---|---|
| IHM | 50 | *N* | *N* | *N* | *N %* |
| Paramètres | 40 | *N* | *N* | *N* | *N %* |
| Entrées | 25 | *N* | *N* | *N* | *N %* |
| Sorties | 30 | *N* | *N* | *N* | *N %* |
| Cas limites | 20 | *N* | *N* | *N* | *N %* |
| Performance | 10 | *N* | *N* | *N* | *N %* |
| Robustesse | 15 | *N* | *N* | *N* | *N %* |
| Régression | 30 | *N* | *N* | *N* | *N %* |
| **Total** | **220** | *N* | *N* | *N* | *N %* |

### 3.3 NOK par sévérité

| Sévérité | Total cible | NOK constaté |
|---|---|---|
| Bloquant | ~20 | *N* |
| Majeur | ~110 | *N* |
| Mineur | ~85 | *N* |
| Cosmétique | ~5 | *N* |

---

## 4. Anomalies détectées

> Liste auto-générée à partir de `validation_ihm.html` (bouton
> « Exporter Markdown » → section "Anomalies (NOK)") ou de la
> matrice (colonne `Statut == NOK`).

| ID | Sévérité | Fonctionnalité | Description | Reproductibilité | Contournement |
|---|---|---|---|---|---|
| *T-XXX* | *Bloquant/Majeur/Mineur* | *Fonctionnalité* | *Description courte* | *Systématique / Aléatoire / 1 fois* | *Workaround éventuel* |

*(Si aucune anomalie, écrire : « Aucune anomalie remontée durant la campagne »)*

---

## 5. Couverture fonctionnelle

### 5.1 Matrice exigences × tests

Voir section 2.3 ci-dessus pour la table complète.

### 5.2 Tests automatisables (15 / 220)

Les tests Régression et Sorties critiques sont automatisables via
`scripts/run_tests.py`. Les autres restent **manuels** (IHM, navigation,
visuel) ou semi-automatisés via `validation_ihm.html`.

| ID | Catégorie | Description | Script |
|---|---|---|---|
| T-116 | Sorties | REQ-OUT-01 xlsx Excel ouvrable | `run_tests.py T-116` |
| T-117 | Sorties | REQ-OUT-02 csv UTF-8 BOM | `run_tests.py T-117` |
| T-118 | Sorties | REQ-OUT-03 json schema valide | `run_tests.py T-118` |
| T-191 | Régression | REQ-REG-01 Merge golden | `run_tests.py T-191` |
| T-193 | Régression | REQ-REG-03 Compress Moyen golden | `run_tests.py T-193` |
| T-211 | Régression | REQ-REG-21 Surligneur manual golden | `run_tests.py T-211` |
| T-070..T-092 (alias) | — | Compatibilité avec v1.0 | idem |

Les autres tests Régression (T-191 → T-220) sont à compléter au
fil des releases.

### 5.3 Procédure d'exécution

```bash
# Tests manuels (IHM, navigation, paramètres)
# Ouvrir test/validation_ihm.html dans un navigateur
# Cocher OK/NOK/NA pour chaque test, ajouter commentaires + captures
# Cliquer "Exporter JSON" pour archiver la session

# Tests headless (régression + sorties critiques)
cd test
python scripts/run_tests.py              # tous les tests automatisables
python scripts/run_tests.py T-191        # un test précis
python scripts/run_tests.py --list       # liste

# Comparaison avec golden master
python scripts/compare_outputs.py         # tous les outputs vs refs
python scripts/compare_outputs.py T-191   # un seul
python scripts/compare_outputs.py --strict  # tolérance 0 sur taille
```

---

## 6. Conclusion

### 6.1 Décision

> À compléter à l'issue de la campagne par le testeur responsable.

| Décision | Critère |
|---|---|
| ✅ **GO** | 0 NOK Bloquant et 0 NOK Majeur |
| ⚠️ **GO conditionnel** | NOK Majeur(s) avec correctifs planifiés avant mise en production |
| 🛑 **NO-GO** | ≥ 1 NOK Bloquant ouvert |

**Décision de la campagne :** *(à remplir)*

### 6.2 Conditions et réserves

*(à remplir)*

### 6.3 Recommandations

1. **Tests automatisables** : étendre `run_tests.py` pour couvrir les 30 tests Régression complets (T-191 → T-220) au lieu de 6 actuellement
2. **Performance** : ajouter des mesures chronométrées dans `run_tests.py` pour matérialiser les tests T-166 → T-175 (Performance)
3. **Robustesse réseau** : simuler la déconnexion via mock pour automatiser T-179, T-180 (CrossRef offline)
4. **Dépendances optionnelles** : matrice de combinaisons (env sans Tesseract / sans pdfplumber / sans pikepdf) pour T-176 → T-178

---

## 7. Annexes

### 7.1 Fichiers livrés

| Fichier | Description |
|---|---|
| `matrice_tests.xlsx` | Matrice 220 tests × 14 colonnes, feuille Synthèse avec formules |
| `validation_ihm.html` | Checklist interactive standalone (localStorage, export JSON/MD/CSV, captures) |
| `inputs/` | 21 fichiers d'entrée (PDFs nominaux/limites/corrompus, Excel/CSV, image) |
| `outputs_reference/` | 9 golden master pour non-régression |
| `outputs_reels/` | Vide à l'origine, peuplé par `run_tests.py` |
| `scripts/run_tests.py` | Runner headless (15 tests automatisables) |
| `scripts/compare_outputs.py` | Diff outputs_reels ↔ outputs_reference |
| `scripts/_generate_matrice.py` | Régénère matrice_tests.xlsx + validation_ihm.html |
| `scripts/_generate_inputs.py` | (Re)génère les 11 inputs programmatiques |

### 7.2 Liens utiles

<!-- TODO: documentation — les fichiers audit_roadmap.html et
     audit_specs_detail.html ne sont plus livrés avec le projet. -->
<!-- TODO: documentation — le fichier BUILD_REPORT.md n'est plus livré
     avec le projet (métriques de build à régénérer si besoin). -->
- Code : branche `feat/audit-implementations` (29 commits + ce lot qualification)
- Tests pytest internes : 264 passants en 3min53s (`pytest tests/unit/`)

### 7.3 Historique

| Date | Version | Évolution |
|---|---|---|
| 2026-04-02 | 1.0.0 | Version baseline qualifiée (66 tests) |
| 2026-05-19 | 1.1.0-audit | Audit Lot intégré (33 features), matrice étendue à 220 tests |
