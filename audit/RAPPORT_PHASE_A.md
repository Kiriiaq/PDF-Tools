# RAPPORT_PHASE_A — Pre-audit

> **Statut** : terminé. Validation utilisateur reçue (commit direct sur `main`).
> **Tag de retour** : `pre-audit-20260428` posé sur `7401ed8`.

---

## Variables YAML retenues

| Variable | Valeur |
|---|---|
| `PROJECT_NAME` | PDF Tools Pro |
| `PROJECT_VERSION` | 1.0.0 |
| `PROJECT_TAGLINE` | Professional PDF Processing Suite |
| `REPO_PATH` | `D:\#Bureau\PDF Tools` |
| `ENTRY_POINT` | `main.py` |
| `UI_FRAMEWORK` | customtkinter ≥ 5.2 |
| `DOMAIN` | PDF |
| `ICON_PATH` | `assets/icons/icone.ico` |
| `ICON_FOLDER` | `assets/icons` |
| `EXTRA_DATA_FOLDERS` | `assets` |
| `APP_USER_MODEL_ID` | `PDFToolsPro.v1.0` |
| `LANGUAGE_UI` | fr (tutoiement) |
| `SIZE_TARGET_MB` | 80 |
| `MAX_ITERATIONS` | 5 |
| `ALLOW_DELETE` | false |
| `ALLOW_RENAME` | false |
| `ALLOW_UI_REFACTOR` | false |
| `PERIMETER_OUT` | (aucun module legacy) |

## A.1 Sécurisation git

```
Branche       : main (l'utilisateur a choisi de travailler directement dessus)
Tag de retour : pre-audit-20260428 -> 7401ed8 chore(qa): consolidate v1.0 fixes...
État avant    : 80 fichiers modifiés non commités (consolidation v1.0)
Action        : git add -A + commit + tag
État final    : working tree clean
```

## A.2 Détection secrets

Scan regex (5 patterns : API_KEY, PASSWORD, TOKEN, AWS_ACCESS, PRIVATE_KEY)
sur tous les fichiers `*.py | *.toml | *.cfg | *.ini | *.json | *.md | *.bat | *.txt | *.yaml | *.yml`.

**Résultat : 0 finding.** Voir `SECRETS_FINDINGS.md`.

## A.3 Baseline mesurable

Voir `baseline/before.json` pour le détail JSON.

| Métrique | Valeur |
|---|---|
| Fichiers Python (`src/`) | 36 |
| LOC totales (`src/`) | 12 633 |
| Complexité moyenne | A (3.17) sur 558 blocs |
| Pic complexité | `ToolkitPage._execute_operation` cc=43 (F) |
| MI < 65 (modules) | `pdf_engine.py` (1.99), `toolkit.py` (4.06), `toolkit_page.py` (15.75) |
| Imports import-time | 0.06 s médian (3 runs) |
| Tag baseline | `pre-audit-20260428` |

## A.4 Périmètre

| Zone | Statut |
|---|---|
| `src/`, `main.py`, `build.py` | IN |
| `assets/` | IN (lecture seule) |
| `test/` (campagne QA) | IN (filet F) |
| `dist/`, `build/`, `__pycache__/`, `*.log` | OUT |
| `RELEASE_*.md`, `LICENSE`, `README.md` | OUT (livrés) |
| `build_packaging/*.spec` | IN (référence Phase G) |

## A.5 Plan de rollback

Voir `ROLLBACK.md`.

---

_Phase A close — 2026-04-28._
