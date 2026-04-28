# BASELINE_TESTS — Filet de sécurité avant Phase D/E

> **Statut : VERT.** 18 tests passants en 1.4 s.
> Aucune régression ne peut s'introduire en Phase E sans alerter ces tests.

## Synthèse

| Suite | Fichier | Tests | PASS | FAIL | Durée |
|---|---|---:|---:|---:|---:|
| Smoke workflows | `tests/smoke/test_workflows.py` | 12 | 12 | 0 | 1.3 s |
| Golden master | `tests/unit/test_golden_master.py` | 6 | 6 | 0 | 1.2 s |
| **Total** | | **18** | **18** | **0** | **1.4 s** |

## C.1 Smoke tests (12)

10 workflows critiques + 2 paramétrés `[xlsx, csv, json]`.

| # | Test | REQ | Vérifie |
|--:|---|---|---|
| 1 | `test_smoke_highlight_nominal` | REQ-PDFT-020 | Highlight `page` sur 3p — sortie valide + ≥1 highlight |
| 2-4 | `test_smoke_extract_format[xlsx/csv/json]` | REQ-PDFT-021 | Extraction multi-format produit fichiers non vides |
| 5 | `test_smoke_renamer_preview` | REQ-PDFT-022 | `preview_rename` retourne un nom non vide |
| 6 | `test_smoke_merge` | REQ-PDFT-023 | MERGE → page count = somme entrées (3+2 = 5) |
| 7 | `test_smoke_split` | REQ-PDFT-024 | SPLIT 3p → 3 fichiers de 1 page |
| 8 | `test_smoke_compress` | REQ-PDFT-025 | COMPRESS volumineux → taille ≤ 90 % entrée |
| 9 | `test_smoke_annotator_all_pages` | REQ-PDFT-040 | `add_annotation_to_pages(pages=None)` → 3 annotations sur 3 pages |
| 10 | `test_smoke_highlight_whole_word` | REQ-PDFT-039 | `whole_word=True` ne crash pas, ≥1 match attendu |
| 11 | `test_smoke_images_to_pdf` | REQ-PDFT-017 | PNG+JPG → PDF 2 pages |
| 12 | `test_smoke_empty_pdf_does_not_crash` | REQ-PDFT-013 | PDF vide ne crash pas (success ou error explicite) |

## C.2 Golden master (6)

Captures caractérisation, écrites dans `tests/fixtures/golden/*.json`. Régénération possible :

```bash
GOLDEN_UPDATE=1 python -m pytest tests/unit/
```

| # | Test | Golden file | Cible |
|--:|---|---|---|
| 1 | `test_golden_renamer_extract_metadata` | `renamer_extract_metadata_nominal.json` | Renamer.extract_metadata stable |
| 2 | `test_golden_renamer_build_filename` | `renamer_build_filename_three_templates.json` | 3 templates : `{T}`, `{YYYY} - {T}`, `{YYYY} - {A3etal} - {T}` |
| 3 | `test_golden_pdf_engine_get_metadata` | `pdf_engine_get_metadata_three_inputs.json` | nominal + annotations + vide |
| 4 | `test_golden_validators` | `validators_suite.json` | 11 cas (PDF valide/invalide, color, email, page_range, hex<->rgb) |
| 5 | `test_golden_extractor_annotations` | `extractor_annotations_shape.json` | annotation_count=6, schéma stable |
| 6 | `test_golden_highlighter_four_modes` | `highlighter_four_modes_Test.json` | matrice 2×2 case × whole_word |

## C.3 UI snapshots

Approche **manuelle documentée** dans `tests/snapshots/before/README.md`.

10 captures à prendre via Snipping Tool (`Win+Shift+S`) :
- 7 pages principales (toolkit/extractor/highlighter/annotator/renamer/settings/help)
- 3 états composites (workflow en cours, log panel rempli, files chargés)

Automatisation `pyautogui` ou `pywin32` : reportée hors-scope (item 11 dans `RECOMMANDATIONS_HORS_SCOPE.md`).

## Anomalies caractérisées (non bugs — comportement actuel figé)

Ces points sont visibles dans les goldens. **Ne pas les "corriger"** sans
mettre à jour le golden correspondant et documenter le changement :

| Lieu | Comportement | À traiter ? |
|---|---|---|
| `Validators.rgb_to_hex(255, 255, 0)` retourne `"#fe01fe0100"` | Fonction prend des floats normalisés [0..1] et non des ints [0..255] | Phase E.2 (bug léger) — corriger + bumper golden + ajouter test pour la nouvelle convention |
| `Validators.validate_pdf_file` retourne un `tuple` `(bool, str)` plutôt que `ValidationResult` | Sortie hétérogène avec d'autres validators | Phase E.2 (cohérence API) — uniformiser en `ValidationResult` |

## Workflow Phase E (filet de sécurité)

Après chaque commit de la Phase E :

```bash
python -m pytest tests/ -q
```

Doit afficher **18 passed** (ou plus, jamais moins). Toute régression =
revert ou correction immédiate.

Pour intégrer la suite QA complète (9 tests run + diff vs ref) :

```bash
python test/scripts/run_tests.py    # bonus, pas obligatoire à chaque commit
```

---

_Phase C close — 2026-04-28._
