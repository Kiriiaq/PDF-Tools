# RAPPORT_PHASE_B — Cartographie

> **Statut** : analyse terminée, livrables matérialisés.
> **Livrables** : `INVENTAIRE.xlsx`, `dependency_graph.md` (Mermaid), ce rapport.

---

## B.1 Cartographie statique

### Stack confirmée

- Python 3.11 (cible 3.10+)
- customtkinter ≥ 5.2 / PyMuPDF (fitz) / PyPDF2 / pandas / openpyxl / Pillow / reportlab / unidecode
- 36 modules Python, 12 633 LOC, encodage UTF-8
- Entry point : `main.py` (modifie `sys.path` puis instancie `MainWindow`)

### Hubs internes (in-degree)

| Module | Importé par |
|---|---:|
| `ui.components` (paquet) | 23 |
| `core.logger` | 15 |
| `ui.theme` | 10 |
| `ui.pages.base_page` | 8 |
| `ui.components.options_panel` | 8 |
| `utils.file_utils` | 6 |

Hubs sains. Détail visuel : `dependency_graph.md` (Mermaid).

### Volumétrie top-5

| LOC | Fichier |
|---:|---|
| 1 319 | `src/ui/pages/toolkit_page.py` |
| 1 228 | `src/modules/toolkit.py` |
| 964 | `src/core/pdf_engine.py` |
| 582 | `src/ui/pages/renamer_page.py` |
| 579 | `src/modules/extractor.py` |

### Pics de complexité (cc ≥ 11, à refacturer en Phase E)

| Fichier:fonction | cc | Rang |
|---|---:|:---:|
| `ui/pages/toolkit_page.py:_execute_operation` | **43** | F |
| `modules/extractor.py:extract_annotations` | **31** | E |
| `modules/highlighter.py:highlight_words` | **25** | D |
| `core/pdf_engine.py:get_metadata` | 20 | C |
| `modules/extractor.py:export_to_excel` | 19 | C |
| `ui/pages/renamer_page.py:_execute_renaming` | 18 | C |
| `modules/toolkit.py:extract_form_fields` | 18 | C |
| `modules/annotator.py:add_multiple_annotations` | 16 | C |
| `modules/annotator.py:add_annotation_to_pages` | 16 | C |
| `modules/highlighter.py:highlight_with_patterns` | 16 | C |
| (12 autres entre 11 et 16) | | |

## B.2 Cartographie dynamique

`import main` n'augmente `sys.modules` que de 1 entrée (le module lui-même).
Tous les imports projet sont lazy via `main()` → `check_dependencies()` →
`MainWindow()`. **Aucun coût d'import-time résiduel** (0.06 s médian).

Pas de drive UI scriptée ici (l'app est interactive). Le runtime trace
sera complété en Phase F par exécution réelle.

## B.3 Matrice UI → Backend

**79 widgets interactifs** scannés (7 pages + 7 composants), plus 27 widgets
pilotés par Vars uniquement (sliders, checkboxes, segmented).

### Synthèse

| Statut | Nombre | Diagnostic |
|---|---:|---|
| ✅ OK (méthode résolue dans la classe) | 35 | implémentation présente |
| ✅ OK (lambda paramétrée intentionnelle) | 16 | pattern `lambda x=x: …` correct |
| ✅ OK (héritée de `BasePage`) | inclus | `cancel_processing` confirmée `base_page.py:133` |
| ✅ OK (Var lue ailleurs) | 27 | sliders / checkboxes pilotant des Vars consommées par `_execute_*` ou `_setup_auto_save` (Settings) |
| ⚠️ Faux positif | 1 | `base_page.py:212` (signature de paramètre `command`) |
| ❌ CASSÉ | **0** | |
| 🔲 ABSENT | **0** | |

### Anomalies B-01 — résolue

`color_var` et `word_var` du `highlighter_page.py` n'apparaissaient pas dans
`_execute_highlighting` car elles sont **déclarées sur la sous-classe
`WordHighlightRow`** (lignes 50-66), pas sur `HighlighterPage`.

L'AST grouped les méthodes de toutes les classes du fichier, ce qui
était trop optimiste. Confirmation après lecture ciblée :
- `WordHighlightRow.get_data()` (ligne 107-111) lit `word_var.get()` et
  `color_var.get()`.
- `_execute_highlighting` (ligne 425+) consomme `self.word_rows[i].get_data()`
  et construit `HighlightWord(word, color, ...)`.

**Verdict : pas d'anomalie. Fermé.**

### Anomalies déclassées (faux positifs)

| ID | Diagnostic |
|---|---|
| B-01 | `color_var`/`word_var` Highlighter — résolu, intra-classe |
| Faux MISS x5 | `cancel_processing` héritée de `BasePage` |

### Accessibilité (extrait — détail dans `INVENTAIRE.xlsx`)

| Catégorie | Élément | Statut |
|---|---|---|
| Raccourcis globaux | `Ctrl+1..6`, `Ctrl+Q`, `F1`, `F5`, `Esc`, `Ctrl+O` | ✅ 13 bindings, tous résolus dans `MainWindow` |
| Drag-drop | `FileListPanel` (fichiers) | ⚠️ documenté hors-scope (`tkinterdnd2` requis) |
| Drag-drop | `PageReorderPanel` (cartes pages) | ✅ binds press/motion/release |
| Tooltips | `ToolTip` class | ✅ Enter/Leave bindings |
| Theme live | Settings → `set_appearance_mode` | ✅ |

## Hot-spots à refacturer (priorité Phase E)

| Cible | Action | Gain attendu |
|---|---|---|
| `ToolkitPage._execute_operation` (cc 43) | Table de dispatch `OperationType -> handler` | cc < 10 |
| `extract_annotations` (cc 31) | Découper en `_iter_annots`, `_format_row`, `_export_dispatch` | cc < 12 |
| `highlight_words` (cc 25) | Séparer mode whole_word / substring / case_sensitive | cc < 12 |
| 5 pages `_execute_*` | Factoriser le squelette `_execute → worker → _handle_complete` dans `BasePage` | -200 LOC env. |

## Livrables matérialisés

- `audit/INVENTAIRE.xlsx` — Matrice (79 lignes) + Messages utilisateur (37) + Accessibilité (17)
- `audit/dependency_graph.md` — Graphe Mermaid des imports internes
- `audit/_build_inventaire.py` — script reproductible
- `audit/_build_depgraph.py` — script reproductible

---

_Phase B close — 2026-04-28._
