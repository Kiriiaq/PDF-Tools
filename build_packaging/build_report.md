# Build Report - PDF Tools Pro v1.0.0

---

## 1. Informations du build

| Champ | Valeur |
|-------|--------|
| **Application** | PDF Tools Pro |
| **Version** | 1.0.0 |
| **Point d'entree** | `main.py` |
| **Framework IHM** | CustomTkinter (theme sombre) |
| **Python requis** | >= 3.10 |
| **PyInstaller** | >= 6.0.0 |
| **Icone** | `assets/icons/icone.ico` |
| **Date du build** | ____/____/________ |

---

## 2. Analyse des dependances

### 2.1 Dependances tierce partie (UTILISEES)

| Bibliotheque | Version | Usage | Taille estimee |
|-------------|---------|-------|:--------------:|
| customtkinter | >= 5.2.0 | Framework IHM principal | ~15 Mo |
| darkdetect | (dep. CTk) | Detection theme OS | < 1 Mo |
| PyMuPDF (fitz) | >= 1.23.0 | Manipulation PDF primaire | ~25 Mo |
| PyPDF2 | >= 3.0.0 | Manipulation PDF secondaire | ~2 Mo |
| pandas | >= 2.0.0 | Export Excel/CSV, data processing | ~30 Mo |
| openpyxl | >= 3.1.0 | Formatage Excel | ~5 Mo |
| Pillow (PIL) | >= 10.0.0 | Traitement d'images | ~10 Mo |
| reportlab | >= 4.0.0 | Generation PDF | ~8 Mo |
| unidecode | >= 1.3.0 | Conversion Unicode | ~1 Mo |
| packaging | (dep. CTk) | Version parsing | < 1 Mo |

### 2.2 Bibliotheque standard (selection)

`sys, os, re, json, csv, shutil, tempfile, datetime, pathlib, dataclasses, enum, threading, queue, logging, ctypes, time, traceback`

### 2.3 Modules EXCLUS (justification)

| Module | Raison d'exclusion |
|--------|-------------------|
| `scipy` | Non importe dans le code source |
| `cv2` (OpenCV) | Non importe, traitement image via Pillow |
| `dlib` | Non importe |
| `moviepy` | Non importe, aucun traitement video |
| `whisper` | Non importe, aucun traitement audio |
| `matplotlib` | Non importe, pas de graphiques |
| `seaborn` | Non importe |
| `sklearn` | Non importe |
| `tensorflow` | Non importe |
| `torch` | Non importe |
| `oletools` | Non importe |
| `win32com` | Non importe (conversions Office non implementees nativement) |
| `flask` | Non importe |
| `aiohttp` | Non importe |
| `openai` | Non importe |
| `requests` | Non importe |
| `unittest/pytest` | Framework de test, pas en production |
| `setuptools/pip` | Outils d'installation, pas en production |
| `idlelib` | IDE Python, pas necessaire |
| `lib2to3` | Outil de migration Python 2->3 |

---

## 3. Hidden Imports

Ces modules sont charges dynamiquement et doivent etre declares explicitement :

| Module | Raison |
|--------|--------|
| `customtkinter` | Import dynamique des widgets |
| `darkdetect` | Charge par customtkinter pour detection du theme |
| `fitz`, `pymupdf`, `fitz.fitz` | PyMuPDF utilise des sous-modules natifs |
| `PyPDF2.generic` | Sous-module charge dynamiquement |
| `reportlab.lib.*`, `reportlab.pdfgen.*`, `reportlab.platypus.*` | Imports dynamiques des composants reportlab |
| `pandas.io.formats.excel` | Utilise lors de l'export Excel |
| `openpyxl.styles`, `openpyxl.utils` | Sous-modules charges dynamiquement |
| `PIL.Image`, `PIL.ImageDraw`, `PIL.ImageFont` | Imports via `from PIL import` |
| `unidecode` | Import dans renamer.py |
| `tkinter.filedialog`, `tkinter.messagebox` | Imports conditionnels dans les pages |
| `packaging.version`, `packaging.requirements` | Utilise par customtkinter |

---

## 4. Ressources embarquees (datas)

| Source | Destination | Contenu |
|--------|-------------|---------|
| `assets/` | `assets/` | `icons/icone.ico` |
| `src/` | `src/` | Tous les modules Python (.py) |

---

## 5. Configuration des builds

### 5.1 Build Production (`build_PDFToolsPro.spec`)

| Parametre | Valeur | Justification |
|-----------|--------|---------------|
| `console` | `False` | Pas de fenetre console pour l'utilisateur final |
| `onefile` | `True` | Distribution en un seul fichier |
| `strip` | `True` | Reduction de taille en supprimant les symboles de debug |
| `upx` | `True` | Compression UPX pour reduire la taille |
| `debug` | `False` | Pas de sortie debug |
| `icon` | `icone.ico` | Icone de l'application |

### 5.2 Build Debug (`build_PDFToolsPro_debug.spec`)

| Parametre | Valeur | Justification |
|-----------|--------|---------------|
| `console` | `True` | Console visible pour voir les erreurs/logs |
| `onefile` | `True` | Distribution en un seul fichier |
| `strip` | `False` | Conservation des symboles pour le diagnostic |
| `upx` | `False` | Pas de compression pour demarrage plus rapide |
| `debug` | `True` | Sortie debug activee |
| `icon` | `icone.ico` | Meme icone |

---

## 6. Checklist post-build

| Verification | Production | Debug |
|-------------|:----------:|:-----:|
| L'exe se lance sans erreur | [ ] | [ ] |
| Pas de console visible (prod) | [ ] | N/A |
| Console visible (debug) | N/A | [ ] |
| Icone affichee correctement | [ ] | [ ] |
| Temps de demarrage < 10s | [ ] | [ ] |
| Splash screen fonctionne | [ ] | [ ] |
| Navigation sidebar OK | [ ] | [ ] |
| Ajout de fichiers OK | [ ] | [ ] |
| Operation fusionner OK | [ ] | [ ] |
| Operation compresser OK | [ ] | [ ] |
| Extracteur d'annotations OK | [ ] | [ ] |
| Surlignage de mots OK | [ ] | [ ] |
| Annotateur OK | [ ] | [ ] |
| Renommeur OK | [ ] | [ ] |
| Parametres sauvegardables | [ ] | [ ] |
| Taille raisonnable (< 100 Mo) | [ ] ____Mo | [ ] ____Mo |

---

## 7. Gestion du chemin des ressources

La fonction `resource_path()` est CRITIQUE pour que l'application trouve ses ressources
en mode .exe (PyInstaller decompresse dans `sys._MEIPASS`) comme en mode script.

```python
import sys, os

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and PyInstaller."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)
```

**Status dans le code actuel** : Le `main.py` utilise `os.path.dirname(__file__)` pour localiser
l'icone, ce qui fonctionne en mode script. Pour le mode .exe, les `--add-data` dans le .spec
embarquent `assets/` et `src/` dans l'archive, et `sys._MEIPASS` les rend accessibles.

---

## 8. Commandes de build

```bash
# Build complet (production + debug)
build_packaging\build.bat

# Build production seul
pyinstaller build_packaging\build_PDFToolsPro.spec --clean --noconfirm

# Build debug seul
pyinstaller build_packaging\build_PDFToolsPro_debug.spec --clean --noconfirm

# Build via build.py existant (mode complet)
python build.py

# Build via build.py (mode leger)
python build.py --light
```

---

## 9. Arborescence des livrables

```
build_packaging/
  build_PDFToolsPro.spec          <- Spec production
  build_PDFToolsPro_debug.spec    <- Spec debug
  build.bat                       <- Script de build automatise
  build_report.md                 <- Ce document

dist/
  PDFToolsPro.exe                 <- Executable production
  PDFToolsPro_DEBUG.exe           <- Executable debug
```

---

## 10. Problemes connus et solutions

| Probleme | Solution |
|----------|----------|
| `ModuleNotFoundError: fitz` | Ajouter `fitz`, `pymupdf`, `fitz.fitz` dans hiddenimports |
| `ImportError: darkdetect` | Ajouter `darkdetect` dans hiddenimports |
| Icone non affichee | Verifier que `assets/icons/icone.ico` est dans datas |
| `FileNotFoundError` sur ressources | Utiliser `resource_path()` au lieu de chemins relatifs |
| Taille > 150 Mo | Verifier les excludes, ajouter `numpy.tests`, `pandas.tests` |
| Demarrage lent (> 15s) | Verifier si antivirus bloque, essayer `--noupx` |
| Crash silencieux (prod) | Lancer la version DEBUG et analyser la console |
