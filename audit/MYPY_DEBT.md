# Mypy strict debt — Phase E backlog

> **État baseline** : 71 erreurs strictes dans `src/modules/*` et `src/core/*`
> au tag `pre-audit-20260428` (mypy 1.20.2, Python 3.11).
>
> **Objectif Phase E** : 0 erreur. Critère d'acceptation §3 : annotations
> complètes API publique.

## Politique

- La configuration mypy strict est posée **maintenant** (pyproject.toml,
  section `[tool.mypy]` + 2 overrides `src.modules.*` et `src.core.*`).
- Toute **nouvelle fonction** ajoutée dans `modules/` ou `core/` à partir
  de ce point doit passer mypy strict. CI/pre-commit l'imposera.
- Les 71 erreurs résiduelles sont autorisées **temporairement**, avec
  burndown pendant la Phase E. Voir tableau ci-dessous.
- `# type: ignore[code]` toléré uniquement avec un commentaire
  `# TODO(audit): <raison>` à côté.

## Répartition par fichier

| Fichier | Erreurs | Catégorie dominante |
|---|---:|---|
| `src/core/logger.py` | 23 | `no-untyped-def` (Helper class non typed) |
| `src/core/config.py` | 18 | `no-untyped-def` + Optional implicit |
| `src/modules/highlighter.py` | 7 | `Tuple[float, float, float, float]` partiels |
| `src/modules/extractor.py` | 7 | `Union[float, int, str]` non discriminé |
| `src/core/pdf_engine.py` | 7 | conditional import `PyPDF2` typing |
| `src/modules/renamer.py` | 4 | `Optional` paramètres |
| `src/modules/toolkit.py` | 3 | `Image` vs `ImageFile`, ratio float/int |
| `src/modules/annotator.py` | 2 | annotations partielles |
| **Total** | **71** | |

## Catégories d'erreurs (après normalisation)

| Code | Quantité | Action |
|---|---:|---|
| `no-untyped-def` (return type) | ~35 | annotations `-> None` sur side-effect helpers |
| `no-untyped-def` (params) | ~20 | annotations sur paramètres internes |
| `no-implicit-optional` | ~6 | `Optional[T]` explicite quand default = None |
| `assignment` / `union-attr` | ~5 | tighten type of `Union` cells |
| `assign-to-type` | 3 | `pdf_engine.py:28` PyPDF2 conditional import |
| `type-arg` | 2 | `tuple` -> `tuple[...]` |

## Plan de burndown Phase E

Itération 1 (modules simples) — 16 erreurs annoncées :
- `src/modules/annotator.py` (2)
- `src/modules/toolkit.py` (3) — incl. ratio float/int
- `src/modules/renamer.py` (4)
- `src/modules/extractor.py` (7) — Union typing

Itération 2 (core) — 48 erreurs :
- `src/core/logger.py` (23) — annotations `LogLevel`, `_log`, etc.
- `src/core/config.py` (18) — annotations `Config`, dataclass fields
- `src/core/pdf_engine.py` (7) — gérer le conditional import

Itération 3 (highlighter) — 7 erreurs :
- `src/modules/highlighter.py` (7) — découpage en sous-fonctions par mode (cf. `RAPPORT_PHASE_B.md` hot-spot #3)

## Suivi

```bash
python -m mypy src/modules src/core 2>&1 | grep -c 'error:'
```

À chaque commit Phase E qui touche `modules/` ou `core/`, ce compteur doit
**diminuer ou rester stable**. Une augmentation = revert.

Snapshot brut : `audit/_mypy_baseline.txt`.
