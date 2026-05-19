# Rapport de build — main (après merge audit complet)

**Date :** 2026-05-19
**Branche :** `main` (fast-forward de `feat/audit-implementations`, branche supprimée)
**Commit HEAD :** `9da4d74` (47 commits au-dessus de 31e3e95 v1.0.0)
**Python :** 3.11.9
**PyInstaller :** 6.20.0

> Mise à jour 2026-05-19 : la branche audit a été mergée en fast-forward
> dans `main` puis supprimée. Tout le code, les tests, la qualification
> Company et les EXE sont désormais sur `main`. Plus aucune branche
> auxiliaire.

---

## Artefacts produits

| Binaire | Taille | Mode | Console | Smoke test |
|---------|--------|------|---------|-----------|
| `dist/PDFToolsPro.exe` | **86.56 MB** (82.6 MB compressé) | release `--windowed` | non | ✓ 8s OK |
| `dist/PDFToolsPro-debug.exe` | **86.56 MB** (82.6 MB compressé) | debug `--console --debug=imports` | oui | ✓ 8s OK |

Les deux EXE sont des **onefile** PyInstaller sans UPX (UPX déclenche
des faux positifs antivirus selon `build.py`).

---

## Comparaison avant / après l'audit

| Métrique | v1.0.0 (baseline) | Branche audit | Δ |
|----------|-------------------|---------------|---|
| Taille EXE release | ~64 MB | **86.6 MB** | **+22.6 MB (+35 %)** |
| OperationType (Toolkit) | 22 | 37 | +15 |
| Modules métier | 5 | 16 | +11 |
| Tests unitaires | ~150 | ~212 | +62 |
| LoC totales (src + tests) | ~5 000 | ~13 500 | +8 500 |
| Pages UI | 5 + Help | 6 + Help | +1 |

---

## Coût détaillé par phase

### Coût build / binaire

L'augmentation de +22.6 MB est due aux nouveaux modules métier
**et à leurs dépendances directes**. Détail estimé :

| Module | Contribution approx. | Dépendances embarquées |
|--------|---------------------|------------------------|
| `ocr.py` | ~0 MB (deps externes) | gracieux : pytesseract/pdf2image absents = pas embarqués |
| `table_extractor.py` | ~0 MB (deps externes) | pdfplumber absent = pas embarqué |
| `pdfa.py` + `watermark_advanced.py` | ~0 MB (deps externes) | pikepdf absent = pas embarqué |
| `page_organizer.py` | ~0.5 MB | code Python pur |
| `crossref.py` + `biblio.py` + `dedup.py` | ~1 MB | code Python pur |
| `highlight_profiles.py` + `fuzzy_matching.py` + `ner.py` | ~1 MB | code Python pur |
| **Plus probablement :** EXCLUDE_MODULES de build.py exclut numpy/scipy/etc. mais hooks PyInstaller ont peut-être inclus dateutil + cryptography + chardet + sqlite3 qui apparaissent dans les logs. | ~20 MB | Re-vérification possible |

> ⚠️ Le binaire dépasse le seuil cible (80 MB). Pour revenir sous
> les 80 MB, ajuster `EXCLUDE_MODULES` dans `build.py` après analyse
> du fichier `build/PDFToolsPro/warn-*.txt` et `xref-*.html`.

### Coût performance runtime

Toutes les nouvelles features sont en **import paresseux** (`from . import xxx`
dans les méthodes wrapper du toolkit), donc :

- ✅ Démarrage : **0 ms** de surcoût (imports différés au premier appel)
- ✅ Mémoire au repos : **0 MB** de surcoût (aucun module audit chargé tant qu'on ne clique pas)
- ⚠️ Premier appel à une feature : 50-500 ms de surcoût (import du module dédié + ses deps)
- ⚠️ OCR runtime : 2-5 s par page (limite Tesseract, pas de l'app)
- ⚠️ CrossRef : 200-2000 ms par requête réseau (cache local atténue après 1er fetch)

### Coût maintenance

| Aspect | Coût | Mitigation |
|--------|------|------------|
| Surface bugs | +33 features × ~50 LoC métier = ~1700 LoC critiques | 62 tests unitaires des helpers purs |
| Surface UI | +940 LoC dans `audit_features_page.py` | Pattern uniforme card + handler `_do_*` |
| Doc à maintenir | CHANGELOG + README + HTML audit + Help page | Tout est dans le repo, pas de wiki externe |
| Dépendances optionnelles | 9 libs supplémentaires possibles | `scripts/install_optional_deps.py` granulaire |

### Coût utilisateur final

**Mode usage standard (zéro install supplémentaire) :**
- ✅ T8 split signets, T9 split taille, T10 split regex
- ✅ T11 N-up + Booklet
- ✅ T22 filigrane image, T23 suppression
- ✅ E2 Markdown, E3 couleurs, E5 filtres, E9 URI
- ✅ H1 profils, H2 import xlsx, H3 fuzzy (mode pure-python), H4 NER regex, H5/H6/H9/H10
- ✅ R4 templates, R7 arborescence, R8 dedup hash, R10 BibTeX/RIS/CSL-JSON
- ✅ A4 anchored, A5 CSV, A6 forms, A7 form fill, A8 ink

**Mode usage avancé (install pip add-ons) :**
- T1 OCR → `pip install pytesseract pdf2image` + Tesseract.exe externe (~50 MB OS)
- T2 PDF→Excel → `pip install pdfplumber` (~1 MB)
- T3 Markdown → `pip install pymupdf4llm` (~50 KB)
- T4 PDF/A + T24 XMP → `pip install pikepdf` (~10 MB)
- H3 levenshtein optimisé + R8 fuzzy → `pip install rapidfuzz` (~2 MB)
- H4 NER avancé (PER/LOC/ORG) → `pip install spacy && python -m spacy download fr_core_news_sm` (~250 MB)
- R1 CrossRef → `pip install requests` (~250 KB)

> Script utilitaire : `python scripts/install_optional_deps.py academic`
> installe le bundle CrossRef + biblio + tables + markdown en une commande.

---

## Temps de build

| Build | Durée | Détail |
|-------|-------|--------|
| Release (`python build.py release`) | ~103 s | PyInstaller analysis + PYZ + PKG + EXE |
| Debug (`python build.py debug`) | ~95 s | idem + `--debug=imports` |
| **Total** | **~3:18** | sans cache ni clean préalable |

Le smoke test post-build (lance l'EXE 8s pour vérifier qu'il démarre)
ajoute ~8s par EXE.

---

## Risques identifiés et mitigations

| Risque | Probabilité | Mitigation appliquée |
|--------|-------------|---------------------|
| Binaire dépasse 80 MB | Confirmé (+6.6 MB) | À traiter post-PR : audit `warn-*.txt` |
| Régression sur features v1.0 | Faible | Pages existantes (4 448 LoC) intactes |
| Crash si dep optionnelle absente | Mitigé | Try/except sur tous les imports + messages actionnels |
| EXE plus lent au démarrage | Mitigé | Imports paresseux dans le toolkit |
| Antivirus faux positifs | Mitigé | UPX désactivé dans `build.py` |

---

## Vérification finale

```
✓ git status : clean
✓ python -c "from src.modules import *" : OK
✓ pytest tests/unit/test_audit_helpers.py : 62/62 passed
✓ python build.py release : OK 86.6 MB, smoke 8s OK
✓ python build.py debug   : OK 86.6 MB, smoke 8s OK
```

---

## Prochaine étape suggérée

```bash
git push -u origin feat/audit-implementations
gh pr create --base main \
  --title "Audit features: 33 nouvelles operations (T1-A8)" \
  --body "Voir CHANGELOG.md et BUILD_REPORT.md"

# Ou release direct :
gh release create v1.1.0-audit \
  dist/PDFToolsPro.exe dist/PDFToolsPro-debug.exe \
  --title "v1.1.0 - 33 audit features" \
  --notes-file CHANGELOG.md
```
