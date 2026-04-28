# BUILD_REPORT — Phase G

> **Statut** : ✅ TERMINÉE.
> **Outputs** : `dist/PDFToolsPro.exe` (release) + `dist/PDFToolsPro-debug.exe` (debug).
> **Quality gates** : 5/5 GREEN, 124 tests + 9 QA scripts PASS, smoke EXE OK.

---

## G.1 Pré-scan packaging

| Variable | Valeur |
|---|---|
| Entry-point | `main.py` (à la racine, modifie `sys.path` puis lance `MainWindow`) |
| PyInstaller | 6.20.0 |
| Python | 3.11.9 |
| OS cible | Windows 10 / 11 (64 bits) |
| `ICON_PATH` | `assets/icons/icone.ico` |
| `EXTRA_DATA_FOLDERS` | `assets`, `src` |
| `APP_USER_MODEL_ID` | `pdftoolspro.1.0.0` (set in `main.py:setup_windows_taskbar_icon`) |
| Hook icône | `main.py:_get_icon_path` + `main.py:124 app.iconbitmap(APP_ICON)` |

### Hidden imports retenus

```
customtkinter, darkdetect
fitz, pymupdf, fitz.fitz
PyPDF2, PyPDF2.generic
reportlab, reportlab.lib.{colors,pagesizes,units}, reportlab.pdfgen.canvas, reportlab.platypus.*
pandas, pandas.io.formats.excel
openpyxl, openpyxl.styles, openpyxl.utils
PIL, PIL.Image, PIL.ImageDraw, PIL.ImageFont
unidecode
tkinter, tkinter.filedialog, tkinter.messagebox, _tkinter
packaging, packaging.version, packaging.requirements
```

### Excludes appliqués (réduction taille)

| Catégorie | Modules |
|---|---|
| Scientific / ML | `scipy`, `cv2`, `dlib`, `moviepy`, `whisper`, `matplotlib`, `seaborn`, `sklearn`, `tensorflow`, `torch` |
| Office / COM | `oletools`, `win32com`, `pythoncom`, `pywintypes` |
| Networking | `flask`, `aiohttp`, `openai`, `requests` |
| IDE / notebooks | `rich`, `IPython`, `notebook`, `jupyter` |
| Pandas optional | `pyarrow`, `numba`, `llvmlite`, `sqlalchemy`, `pydantic`, `fsspec`, `lxml`, `pygments` |
| Test infra | `unittest`, `pytest`, `pydoc`, `doctest`, `setuptools`, `pip`, `tkinter.test`, `idlelib` |
| Bundled tests | `matplotlib.tests`, `numpy.tests`, `pandas.tests`, `scipy.tests`, `PIL.tests` |

## G.2 `build.py` — CLI unifié

```bash
python build.py debug      # Debug : --console, --debug=imports, --noupx
python build.py release    # Release-light : --windowed, --noupx, optimized excludes
python build.py all        # Both profiles
python build.py clean      # Purge build/, dist/, *.spec
```

**Flags communs**
- `--onefile`
- `--icon=assets/icons/icone.ico`
- `--add-data assets;assets` + `--add-data src;src`
- 14 `--hidden-import`
- ~40 `--exclude-module`
- `--noupx` (UPX déclenche faux positifs antivirus)

**Profil debug additionnel**
- `--console` (console visible pour voir les prints / tracebacks)
- `--debug=imports` (tracer les imports manqués)

**Profil release additionnel**
- `--windowed` / `--noconsole`

Le script intègre un **smoke test post-build** (`smoke_test_exe`) qui :
1. lance l'EXE produit avec `subprocess.Popen`
2. attend `timeout=8s`
3. termine proprement (`terminate` puis `kill` si besoin)
4. distingue **timeout** (ok, mainloop atteint) vs **exit prématuré** (crash).

## G.3 Build debug — résultats

```
Building PDFToolsPro-debug.exe (debug)...
$ python -m PyInstaller --onefile --name PDFToolsPro-debug --distpath dist ...
OK  PDFToolsPro-debug.exe  size=66.9 MB  target<=80 MB
SMOKE OK  : PDFToolsPro-debug.exe ran 8.0s without crashing
```

| Métrique | Valeur |
|---|---|
| Taille | **66.95 MB** (target ≤ 80 MB ✅) |
| Durée build | ~75 s |
| Smoke test | ✅ démarre, mainloop atteint, kill propre |
| Console visible | ✅ (debug profile) |
| Itérations correctives | **0** (build clean au premier essai) |

## G.4 Build release — résultats

```
Building PDFToolsPro.exe (release)...
$ python -m PyInstaller --onefile --windowed --name PDFToolsPro --distpath dist ...
OK  PDFToolsPro.exe  size=66.9 MB  target<=80 MB
SMOKE OK  : PDFToolsPro.exe ran 8.0s without crashing
```

| Métrique | Valeur |
|---|---|
| Taille | **66.94 MB** (target ≤ 80 MB ✅) |
| Durée build | ~75 s |
| Smoke test | ✅ démarre, kill propre |
| Console visible | ❌ aucune fenêtre console (release profile) |
| Icône embarquée | ✅ visible dans l'Explorer |
| Titre fenêtre | ✅ `PDF Tools Pro v1.0.0 - Professional PDF Processing Suite` |
| Itérations correctives | **0** |

### Vérification PowerShell du titre (G.4)

```powershell
$proc = Start-Process 'dist\PDFToolsPro.exe' -PassThru
Start-Sleep -Seconds 15
$titles = Get-Process -Name PDFToolsPro |
    Where-Object { $_.MainWindowTitle -ne '' } |
    Select-Object -ExpandProperty MainWindowTitle
# -> "PDF Tools Pro v1.0.0 - Professional PDF Processing Suite"
Stop-Process -Id $proc.Id -Force
```

## G.5 Bug détecté + fix mis en commit (G.4 transverse)

Le `MainWindow.title()` était à `"PDF Tools Pro"` simple ; le critère G.4
demande `{NAME} v{VERSION} - {TAGLINE}`. Patch dans
`src/ui/main_window.py:55` :

```python
# Avant
self.title("PDF Tools Pro")
# Après
self.title("PDF Tools Pro v1.0.0 - Professional PDF Processing Suite")
```

Inclus dans le commit Phase G (cohérent avec la livraison release).

## ACCEPTANCE CHECK G

| Critère | Cible | Résultat | Verdict |
|---|---|---|:---:|
| `dist/PDFToolsPro-debug.exe` lance | timeout 8s sans crash | ✅ | ✅ |
| Console visible debug | oui | ✅ | ✅ |
| `dist/PDFToolsPro.exe` lance | timeout 8s sans crash | ✅ | ✅ |
| AUCUNE console release | aucune fenêtre cmd | ✅ | ✅ |
| Icône embarquée | présente sur EXE | ✅ | ✅ |
| Titre fenêtre conforme | `{NAME} v{VERSION} - {TAGLINE}` | ✅ vérifié via PowerShell | ✅ |
| Taille EXE release | ≤ 80 MB | **66.94 MB** | ✅ |
| Taille EXE debug | ≤ 80 MB | 66.95 MB | ✅ |
| Filet de sécurité | 124 PASS | 124 PASS | ✅ |
| Suite QA `test/scripts/run_tests.py` | 9 OK | **9 OK** | ✅ |
| Quality gates | 5/5 | 5/5 | ✅ |
| Itérations correctives par profil | ≤ 5 | **0** | ✅ |

## Livrables Phase G

- `dist/PDFToolsPro.exe` (66.94 MB, release-windowed)
- `dist/PDFToolsPro-debug.exe` (66.95 MB, debug-console)
- `build.py` (CLI unifié 4 sous-commandes + smoke runner intégré)
- `audit/BUILD_REPORT.md` (ce document)

---

_Phase G close — 2026-04-28._
