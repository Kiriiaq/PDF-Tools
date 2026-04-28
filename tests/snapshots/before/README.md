# UI Snapshots - Before refactor (Phase C.3)

> Captures de référence des 7 pages de PDF Tools Pro **avant** la Phase E.
> À comparer visuellement aux captures Phase F (`tests/snapshots/after/`).

## Procédure de capture

CustomTkinter n'a pas de mode headless reproductible. Les snapshots se font
**manuellement** depuis l'app lancée :

1. Lancer `python main.py`
2. Pour chaque page de la sidebar :
   - cliquer pour activer la page (ou `Ctrl+1..6`)
   - prendre une capture (Win+Shift+S → "Tout l'écran de la fenêtre" ou
     `Snipping Tool`)
   - sauvegarder sous `tests/snapshots/before/<page>.png` :

| Fichier | Page | Raccourci |
|---|---|---|
| `01_toolkit.png` | Toolkit | `Ctrl+1` |
| `02_extractor.png` | Extracteur | `Ctrl+2` |
| `03_highlighter.png` | Surlignage | `Ctrl+3` |
| `04_annotator.png` | Annotateur | `Ctrl+4` |
| `05_renamer.png` | Renommage | `Ctrl+5` |
| `06_settings.png` | Paramètres | `Ctrl+6` |
| `07_help.png` | Aide | `F1` |
| `08_main_with_files.png` | Toolkit avec 3 PDFs chargés | (chargement manuel) |
| `09_workflow_progress.png` | Workflow en cours d'exécution (MERGE 5 fichiers) | |
| `10_log_panel_levels.png` | Log panel après opérations (INFO + WARNING + ERROR visibles) | |

## Vérification après Phase E

Après les corrections de la Phase E :
1. Refaire les 10 captures dans `tests/snapshots/after/`
2. Diff visuel : changements de **layout** ⇒ documenter dans
   `RAPPORT_PHASE_F.md`. Changements de **couleur/police** sans intention
   ⇒ régression à corriger.
3. Mettre à jour `validation_ihm.html` (section 4 - évaluation globale).

## Note

`tkinter`/`CTk` ne supporte pas `pyautogui.screenshot` pendant `mainloop`
sans thread dédié. L'approche automatisée serait :
- **Windows** : `pywin32` + `win32gui.GetWindowRect` + `PIL.ImageGrab`
- **Cross-platform** : démarrer l'app dans `Xvfb` (Linux) ou via Playwright
  (impossible : pas un navigateur)

Cette automatisation est documentée comme **hors-scope** dans
`audit/RECOMMANDATIONS_HORS_SCOPE.md` (item 11).

---

_Créé en Phase C.3 - 2026-04-28._
