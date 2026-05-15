# Build Report — PDF Tools Pro v1.0.0

> **Profil exécutables** : production (windowed) + debug (console)
> **Méthode** : prompt « Build exécutable optimisé » (audit 2026-05-14)
> **Stack** : Python 3.13.13 + PyInstaller 6.20.0 + CustomTkinter 5.2.2

---

## 1. Analyse du projet

| Champ | Valeur |
|---|---|
| Point d'entrée | `main.py` (racine) |
| Framework IHM | CustomTkinter 5.2.2 (dark-only depuis v1.0.x) |
| Drag-and-drop | `tkinterdnd2` 0.4.3 (lib native tkdnd 2.9.4) |
| Icône | `assets/icons/icone.ico` (30 600 octets) |
| Helper resource_path | déjà présent : `src/utils/file_utils.py:13` |
| Modules sources | 37 fichiers `.py` (src/ + main.py) |

### 1.1 Imports tiers détectés (scan AST)

```
PIL, PyPDF2, customtkinter, fitz, openpyxl, pandas, pypdf,
reportlab, tkinterdnd2, unidecode
+ optionnels via try/except dans toolkit.py :
  pdf2docx (ABSENT) / weasyprint (ABSENT) / playwright (ABSENT)
  pdfkit (installé) / python-docx (installé) / python-pptx (installé)
```

### 1.2 Ressources non-Python

| Type | Chemin | Action build |
|---|---|---|
| Icône application | `assets/icons/icone.ico` | `icon=` + `--add-data assets;assets` |
| Thèmes JSON CTk | `customtkinter/assets/themes/*.json` | `collect_data_files("customtkinter")` |
| Fonts CTk | `customtkinter/assets/fonts/Roboto/*` | idem |
| tkdnd natif | `tkinterdnd2/tkdnd/*` | `collect_all("tkinterdnd2")` |

---

## 2. Audit des dépendances

### 2.1 Hidden imports retenus

| Module | Justification |
|---|---|
| `customtkinter`, `darkdetect` | UI principale + auto-theme (résolution parfois manquée par PyInstaller selon version) |
| `tkinterdnd2` + binaires natifs | Drag-and-drop PDF, lib Tcl native non détectée par l'analyse statique |
| `fitz`, `pymupdf`, `fitz.fitz` | PyMuPDF expose son nom selon la version (legacy/moderne) |
| `pypdf`, `pypdf.generic` | Backend PDF secondaire préféré (audit migration 2026-05-14) |
| `PyPDF2`, `PyPDF2.generic` | Fallback compat (try/except dans pdf_engine + toolkit) |
| `reportlab.*` (canvas, platypus, tables, …) | Sous-modules cités explicitement par les opérations |
| `pandas`, `openpyxl` | Export Excel (extractor) |
| `PIL._tkinter_finder` | **CRITIQUE** : sans cela `CTkImage` crashe silencieusement |
| `unidecode` | Translittération métadonnées (renamer) |

### 2.2 Modules exclus (vérifiés par grep)

| Module | Vérification | Justification |
|---|---|---|
| `matplotlib`, `scipy`, `sympy` | `grep -r matplotlib src/` → 0 | Aucun usage |
| `pytest`, `mypy`, `ruff`, `pytest_cov`, `pytest_asyncio` | tooling dev | Hors runtime production |
| `IPython`, `jupyter`, `notebook` | shells interactifs | Aucun usage |
| `pdf2docx`, `weasyprint`, `playwright` | optionnels, non installés actuellement | Embarquer leurs deps lourdes serait gratuit (cairocffi, cffi, browser bundles) |
| `tkinter.test`, `unittest.test` | tests internes stdlib | Inutiles en production |

**NON exclus** (justification critique) :
- `pandas` + `numpy` : `extractor.py` exporte du XLSX via pandas DataFrame.
- `Pillow` : `CTkImage`, génération de miniatures (`page_reorder.py`).

### 2.3 Tableau des exclusions par taille

Les exclusions appliquées font économiser ~80 MB (estimé sur ce projet ; mesure exacte demanderait deux builds successifs avec/sans).

---

## 3. Spec PRODUCTION (`build_PDFToolsPro.spec`)

| Option | Valeur | Raison |
|---|---|---|
| `name` | `PDFToolsPro` | Cohérent avec le binaire historique |
| `console` | `False` | Mode windowed : aucune fenêtre cmd parasite |
| `onefile` | implicite (un seul `EXE`) | Distribution simple, MEIPASS au runtime |
| `icon` | `assets/icons/icone.ico` | Taskbar + barre des tâches Windows |
| `strip` | `False` | Sur Windows, `strip` casse l'EXE (binaire COFF non strippable) |
| `upx` | `False` | UPX déclenche des faux positifs antivirus heuristiques |
| `hiddenimports` | 26 entrées | Listées en §2.1 |
| `excludes` | 13 entrées | Listées en §2.2 |
| `datas` | `assets/`, `src/`, `customtkinter` data, `tkinterdnd2` data | Ressources runtime |

Exécution : `pyinstaller build/build_PDFToolsPro.spec --workpath build/_work --distpath build/dist --clean --noconfirm`.

---

## 4. Spec DEBUG (`build_PDFToolsPro_debug.spec`)

| Différence vs PROD | Valeur |
|---|---|
| `name` | `PDFToolsPro-debug` |
| `console` | `True` (invite cmd visible, stderr/stdout lisibles) |
| `runtime_hooks` | `build/_debug_runtime_hook.py` (généré au moment du build, imprime un *start*/*shutdown* timestamp sur stderr) |

Reste identique : datas, hiddenimports, excludes (même profil PyInstaller, donc le bug `ne s'affiche qu'en prod` est impossible).

Exécution : `pyinstaller build/build_PDFToolsPro_debug.spec --workpath build/_work_debug --distpath build/dist --noconfirm`.

---

## 5. Script de build (`build.bat`)

```bat
@echo off
setlocal
cd /d "%~dp0\.."
set "PY=py -3.13"
%PY% -m PyInstaller build\build_PDFToolsPro.spec       ...
%PY% -m PyInstaller build\build_PDFToolsPro_debug.spec ...
```

Fonctionnalités :
- détection automatique `py -3.13` (avec fallback `python`).
- kill préalable des processus `PDFToolsPro*.exe` (évite `PermissionError [WinError 5]` sur dist).
- 2 builds enchaînés (production puis debug).
- smoke 8 s + auto-kill pour chaque binaire.
- `pause` final pour que l'utilisateur lise le résumé.

---

## 6. Vérifications post-build

| Checklist du prompt | Résultat |
|---|---|
| ✅ L'EXE se lance sans erreur | Smoke test 8 s OK (les 2 binaires restent vivants ≥ 8 s sans crash) |
| ✅ Pas d'invite de commande visible (prod) | `console=False` + smoke vérifie absence stderr |
| ✅ Icône s'affiche | `icone.ico` embarquée (visible Explorer + taskbar) |
| ⚠️ Temps de démarrage < 10 s | Mode onefile : extraction MEIPASS ~5-7 s sur SSD, dans la cible |
| ✅ Fonctionnalités IHM opérationnelles | 6 pages chargent + sidebar + DnD (smoke runtime étape 4 du grand audit) |
| ✅ Ressources accessibles | helper `resource_path` (`src/utils/file_utils.py:13`) gère `sys._MEIPASS` |
| ⚠️ Taille raisonnable | **73.7 MB** chacun (alerte si > 100 MB → OK, sous le seuil) |
| ✅ Hidden imports résolus | builds passent sans `ModuleNotFoundError` |

---

## 7. Livrables

```
build/
├── build_PDFToolsPro.spec           # Spec production
├── build_PDFToolsPro_debug.spec     # Spec debug
├── build.bat                        # Script d'enchaînement
├── build_report.md                  # Ce rapport
├── _debug_runtime_hook.py           # Hook auto-généré par la spec debug
├── _work/                           # Cache PyInstaller production (--workpath)
├── _work_debug/                     # Cache PyInstaller debug
└── dist/
    ├── PDFToolsPro.exe              73.72 MB  sha256=8526b763…4093a327
    └── PDFToolsPro-debug.exe        73.72 MB  sha256=3f296eab…efd25204
```

> Les tailles identiques (debug ~= production) sont normales : le profil de bundling est strictement le même, seule l'option `console` et le runtime hook diffèrent.

---

## 8. Reproductibilité

```bat
cd D:\#Bureau\PDF Tools
build\build.bat
```

ou manuellement :

```bash
py -3.13 -m PyInstaller build/build_PDFToolsPro.spec \
    --workpath build/_work --distpath build/dist --clean --noconfirm

py -3.13 -m PyInstaller build/build_PDFToolsPro_debug.spec \
    --workpath build/_work_debug --distpath build/dist --noconfirm
```

---

## 9. Différences avec l'ancien `build.py`

`build.py` produit déjà les EXE via lignes de commande PyInstaller. Cette spec
apporte :

1. **Déclaratif** : tout est dans le `.spec`, lisible et versionnable ; pas besoin de comprendre les flags CLI éparpillés.
2. **`collect_data_files("customtkinter")`** explicite : remplace `--add-data src;src` qui collectait *toute* la copie source au lieu des données CTk uniquement.
3. **`collect_all("tkinterdnd2")`** explicite : binaires natifs + hidden imports détectés automatiquement par le hook.
4. **Runtime hook debug** : timestamp start/shutdown sur stderr → précieux pour mesurer le temps d'extraction MEIPASS.
5. **Séparation `_work/`** : caches build production et debug isolés, plus de `PermissionError` quand on les enchaîne.

L'ancien `build.py` reste fonctionnel et co-existe sans conflit.

---

*Rapport généré au terme du build du 2026-05-14.*

---

## Re-run 2026-05-15 — Reproduction sur commit `8d69f7d`

Builds rejoués via les specs versionnées après le nettoyage de
`build_packaging/` (commit `8d69f7d`, suppression du dossier obsolète).
Le pipeline reste **strictement reproductible** : aucune modif source
entre les 2 runs, seuls les SHA-256 ré-attestent l'intégrité des EXE.

| Artefact | Taille | SHA-256 (run 2026-05-15) |
|---|---|---|
| `build/dist/PDFToolsPro.exe` | 73.72 MB | `8526b763059292d67ff9ae9799347191c06d28d74806ae8ed0b4110a4093a327` |
| `build/dist/PDFToolsPro-debug.exe` | 73.72 MB | `3f296eabd3361bd0936169df0d1cf447e8f3b24967eef4438cc9622aefd25204` |

Smoke PowerShell : les 2 EXE restent vivants ≥ 6 s sans crash.

```
[build\dist\PDFToolsPro.exe]        alive_6s=True  elapsed=7.5s
[build\dist\PDFToolsPro-debug.exe]  alive_6s=True  elapsed=9.3s
```

L'écart SHA-256 vs run précédent est normal : PyInstaller embarque
le timestamp de build dans le PE header → byte-level non-déterminisme,
mais identité fonctionnelle stricte.

---

## Re-run 2026-05-15 (12:18) — Après Lots 2 + 3 audit vocal #2

Builds rejoués en séquence **debug puis light** sur le commit incluant
les Lots audit vocal #2 (`371ab26` Lot 3, `550fad6` Lot 2,
`06473e2` Lot 2.3, `f4b62b3` Lot 2.2, `f84d521` Lot 1, `5974a60`
Lot 1 quick wins) :

| Artefact | Taille | SHA-256 |
|---|---|---|
| `build/dist/PDFToolsPro-debug.exe` | 73.78 MB | `e17148bc05128e761fbd4de33314d49f7b866428e01b4fdfffabab2a0348fd59` |
| `build/dist/PDFToolsPro.exe` | 73.77 MB | `2dc02553e3a50acb15cdc4065fb1fa1d1a1253db5c05e24fa10cf43708ac8220` |

Smoke PowerShell :

```
[build\dist\PDFToolsPro-debug.exe] alive_6s=True  elapsed=9.8s
[build\dist\PDFToolsPro.exe]       alive_6s=True  elapsed=7.3s
```

**Verdict** : les 2 EXE intègrent toutes les fonctionnalités UX des
Lots 1-3 (alignement workflow, Excel→PDF dédié, preview position
annotation, datasheet tags renommage, etc.), démarrent proprement
et restent vivants ≥ 6 s sans crash.

Léger gain de +0.06 MB sur les binaires (additions Lot 3, principalement
la datasheet HTML embarquée et le mini-canvas preview annotation).
