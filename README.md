# PDF Tools Pro

**Application professionnelle unifiee pour la manipulation de fichiers PDF sous Windows**

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](https://github.com/yourusername/pdf-tools-pro/releases)
[![Python](https://img.shields.io/badge/python-3.13+-green.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-lightgrey.svg)]()

---

## Telechargement rapide

**[Telecharger PDF Tools Pro v1.0.0](https://github.com/yourusername/pdf-tools-pro/releases/latest)**

| Version | Description | Taille |
|---------|-------------|--------|
| `PDFToolsPro.exe` | Version production (recommandee) | ~64 MB |
| `PDFToolsPro-debug.exe` | Version debug (avec console) | ~64 MB |

---

## Presentation

**PDF Tools Pro** est une application desktop moderne qui regroupe plus de 30 operations essentielles pour manipuler des fichiers PDF. Interface intuitive en francais, traitement par lot, et zero configuration requise.

### Fonctionnalites principales

- **Boite a outils PDF** : 30+ operations (fusion, division, compression, conversion, etc.)
- **Extracteur d'annotations** : Export vers Excel avec captures d'ecran des zones annotees
- **Surlignage automatique** : Surligner des mots/expressions dans plusieurs PDFs
- **Renommeur intelligent** : Renommer selon les metadonnees (titre, auteur, date)
- **Annotateur** : Ajouter des annotations et commentaires
- **Audit features (NEW)** : 33 nouvelles operations issues de l'audit
  strategique — OCR, PDF -> Excel/Markdown/PDFA, split par signets/regex,
  imposition livret, filigrane image, suppression filigrane, edition XMP
  Dublin Core, export Markdown vers Obsidian/Notion, filtres et URI
  handler dans l'extracteur, profils multi-listes avec NER auto,
  enrichissement CrossRef et rangement en arborescence pour le renommeur,
  notes ancrees, remplissage formulaires en masse, etc.
  Voir [CHANGELOG.md](CHANGELOG.md) pour la liste complete.

### Mots-cles

`PDF editor` `PDF merger` `PDF splitter` `PDF compressor` `PDF converter` `PDF annotation extractor` `PDF highlighter` `batch PDF processing` `Windows PDF tool` `free PDF toolkit`

---

## Installation et utilisation

### Option 1 : Executable (recommande)

1. Telecharger `PDFToolsPro.exe` depuis les [Releases](https://github.com/yourusername/pdf-tools-pro/releases)
2. Double-cliquer pour lancer - aucune installation requise
3. Windows SmartScreen peut afficher un avertissement la premiere fois - cliquer "Plus d'infos" puis "Executer quand meme"

### Option 2 : Depuis les sources

**Prerequis : Python 3.13+** (le projet est valide contre Python 3.13.3 / 3.13.13).

```bash
# Cloner le depot
git clone https://github.com/yourusername/pdf-tools-pro.git
cd pdf-tools-pro

# Creer un environnement virtuel (recommande)
python -m venv venv
venv\Scripts\activate

# Installer les dependances
pip install -e ".[dev]"     # avec les outils de dev (pytest, ruff, mypy)
# OU
pip install -r requirements.txt   # runtime seul

# Lancer l'application
python main.py
```

---

## Operations disponibles

### Organiser
| Operation | Description |
|-----------|-------------|
| Fusionner | Combiner plusieurs PDFs en un seul document |
| Diviser | Separer un PDF en plusieurs fichiers |
| Reorganiser | Modifier l'ordre des pages |
| Extraire pages | Creer un nouveau PDF avec des pages specifiques |
| Supprimer pages | Retirer des pages d'un document |
| Rotation | Pivoter des pages (90, 180, 270 degres) |

### Optimiser
| Operation | Description |
|-----------|-------------|
| Compresser | Reduire la taille du fichier (3 niveaux) |
| Reparer | Tenter de corriger un PDF corrompu |
| Info PDF | Analyser le contenu et les metadonnees |

### Convertir
| Operation | Description |
|-----------|-------------|
| PDF vers images | Convertir les pages en PNG/JPEG |
| Images vers PDF | Creer un PDF depuis des images |
| PDF vers Word | Convertir en document Word (DOCX) |
| PDF vers PowerPoint | Convertir en presentation (PPTX) |
| Excel vers PDF | Convertir des fichiers Excel |
| Web vers PDF | Capturer une page web |

### Extraire
| Operation | Description |
|-----------|-------------|
| Extraire images | Sauvegarder toutes les images du PDF |
| Extraire texte | Exporter le contenu textuel |
| Champs formulaire | Extraire les donnees des formulaires |

### Securiser
| Operation | Description |
|-----------|-------------|
| Proteger | Ajouter un mot de passe |
| Deverrouiller | Retirer la protection |
| Filigrane | Ajouter un texte ou image en filigrane |
| Metadonnees | Modifier titre, auteur, sujet, mots-cles |

---

## Version Debug vs Production

| Caracteristique | Production | Debug |
|-----------------|------------|-------|
| Console | Non | Oui |
| Logs detailles | Non | Oui |
| Taille | ~160 MB | ~750 MB |
| Usage | Utilisateurs finaux | Developpeurs/Debug |

**Quand utiliser la version Debug ?**
- Pour diagnostiquer des erreurs
- Pour voir les logs en temps reel
- Pour le developpement et les tests

---

## Construction des executables

Pour generer les executables depuis les sources :

```bash
# Installer PyInstaller
pip install pyinstaller

# Version production (sans console)
python -m PyInstaller build_production.spec --clean

# Version debug (avec console)
python -m PyInstaller build_debug.spec --clean

# Ou utiliser le script de build
python build.py --all
```

Les executables seront generes dans le dossier `dist/`.

---

## Architecture du projet

```
PDFToolsPro/
├── main.py                 # Point d'entree
├── requirements.txt        # Dependances Python
├── build.py               # Script de build
├── build_production.spec  # Config PyInstaller (production)
├── build_debug.spec       # Config PyInstaller (debug)
├── assets/
│   └── icons/
│       ├── icone.ico      # Icone application
│       └── icone.png      # Icone PNG
├── src/
│   ├── core/              # Moteur PDF et configuration
│   │   ├── pdf_engine.py  # Engine principal (PyMuPDF)
│   │   ├── config.py      # Gestion de configuration
│   │   └── logger.py      # Systeme de logs
│   ├── modules/           # Modules metier
│   │   ├── annotator.py   # Ajout d'annotations
│   │   ├── extractor.py   # Extraction d'annotations
│   │   ├── highlighter.py # Surlignage de mots
│   │   ├── renamer.py     # Renommage intelligent
│   │   └── toolkit.py     # Operations avancees
│   ├── ui/                # Interface utilisateur
│   │   ├── main_window.py # Fenetre principale
│   │   ├── theme.py       # Theme et couleurs
│   │   ├── components/    # Composants reutilisables
│   │   └── pages/         # Pages modulaires
│   └── utils/             # Utilitaires
└── dist/                  # Executables generes
```

---

## Dependances principales

| Bibliotheque | Version | Usage |
|--------------|---------|-------|
| CustomTkinter | >=5.2.0 | Interface graphique moderne |
| PyMuPDF | >=1.23.0 | Manipulation PDF principale |
| PyPDF2 | >=3.0.0 | Operations PDF secondaires |
| pandas | >=2.0.0 | Export Excel/CSV |
| openpyxl | >=3.1.0 | Formatage Excel |
| Pillow | >=10.0.0 | Traitement d'images |
| reportlab | >=4.0.0 | Generation PDF |

---

## Configuration

Les parametres sont sauvegardes automatiquement dans :
- Windows : `%USERPROFILE%\.PDFToolsPro\config.json`

```json
{
  "theme": "dark",
  "language": "fr",
  "continue_on_error": true,
  "max_workers": 4,
  "log_level": "INFO",
  "save_logs": true
}
```

---

## Raccourcis clavier

| Raccourci | Action |
|-----------|--------|
| `Ctrl+1` a `Ctrl+6` | Navigation entre modules |
| `Ctrl+O` | Ouvrir des fichiers |
| `Ctrl+Q` | Quitter |
| `F1` | Aide |
| `F5` | Rafraichir |
| `Escape` | Annuler l'operation en cours |

---

## Contribution

Les contributions sont les bienvenues !

1. Fork le projet
2. Creer une branche (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Commit (`git commit -m 'Ajout nouvelle fonctionnalite'`)
4. Push (`git push origin feature/nouvelle-fonctionnalite`)
5. Ouvrir une Pull Request

---

## Licence

Ce projet est sous licence **MIT** - voir le fichier [LICENSE](LICENSE) pour plus de details.

**Utilisation commerciale autorisee.**

---

## Support

- **Issues** : [Signaler un bug](https://github.com/yourusername/pdf-tools-pro/issues)
- **Discussions** : [Poser une question](https://github.com/yourusername/pdf-tools-pro/discussions)

---

*PDF Tools Pro - Simplifiez votre travail avec les PDFs*

---

## Build Executables

Build standalone Windows executables (requires PyInstaller):

```bash
pip install -e ".[dev]"

# Release (no console window)
pyinstaller --onefile --noconsole --name "pdftoolspro-1.0.0-windows-release" --icon "assets/icons/icone.ico" main.py

# Debug (with console + verbose logs)
set PDFTOOLS_DEBUG=1
pyinstaller --onefile --console --debug=all --name "pdftoolspro-1.0.0-windows-debug" --icon "assets/icons/icone.ico" main.py
```

Executables are automatically built and published via GitHub Releases on each tag .

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Lint
ruff check .
ruff format .

# Run tests
pytest
```

## Support

If you find this project useful, consider supporting its development:

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20me-ff5f5f?logo=ko-fi)](https://ko-fi.com/Kiriiaq)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
