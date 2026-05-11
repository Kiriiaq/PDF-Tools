# Rapport de qualification — PDF Tools Pro v1.0.0

> Document de qualification produit conformement au prompt
> « Qualification d'outil a IHM » (industriel). Traçabilite
> test -> fonctionnalite -> exigence assuree par les colonnes
> *Exigence liee* et *Fonctionnalite* de la matrice.

---

## 1. Identification

| Champ | Valeur |
|---|---|
| **Outil** | PDF Tools Pro |
| **Version** | 1.0.0 |
| **Type** | Outil interne Company (suite desktop de traitement PDF) |
| **Stack** | Python 3.9+ / CustomTkinter / PyMuPDF / PyPDF2 / Pillow / reportlab |
| **Testeur principal** | _(à compléter — voir `validation_ihm.html`)_ |
| **Date de campagne** | _(à compléter)_ |
| **Environnement** | _(à compléter — ex. `Windows 11 22H2 / Python 3.11.4 / CTk 5.2.0`)_ |
| **Reference de build** | _(à compléter — ex. `commit 9059e82 / dist v1.0.0`)_ |

---

## 2. Périmètre testé

### 2.1 Modules

- **MainWindow** (`src/ui/main_window.py`) : sidebar, header, raccourcis, navigation.
- **DestinationPanel** (`src/ui/components/destination_panel.py`) : run/cancel/progress partagés.
- **FileListPanel** (`src/ui/components/file_list.py`) : gestion fichiers + toggle select-all.
- **5 pages métier** : Toolkit, Annotateur, Extracteur, Surlignage, Renommeur.
- **Threading** (`src/utils/threading_utils.py`) : worker + annulation coopérative.
- **Modules métier** : `toolkit.py`, `highlighter.py`, `extractor.py`, `annotator.py`, `renamer.py`, `pdf_engine.py`.

### 2.2 Hors-périmètre

- Module Help (statique, sans logique métier).
- Splash screen (`src/utils/splash_screen.py`).
- Mode `light` (supprimé en v1.0.x ; `LIGHT_THEME` est un alias de `DARK_THEME`).
- Module DnD `tkinterdnd2` (optionnel, désactivé si non installé).
- Operations `pdf_to_word`, `pdf_to_pptx`, `web_to_pdf` (dépendances externes hors scope).

### 2.3 Exigences couvertes

51 exigences (`REQ-UI-XX`, `REQ-KBD-XX`, `REQ-FILE-XX`, `REQ-RUN-XX`,
`REQ-CANCEL-XX`, `REQ-ROBUST-XX`, `REQ-PARAM-XX`, `REQ-IN-XX`,
`REQ-LIM-XX`, `REQ-OUT-XX`, `REQ-PERF-XX`, `REQ-REG-XX`).
La matrice exhaustive figure dans `test/matrice_tests.xlsx`.

---

## 3. Synthèse chiffrée

> À remplir après exécution complète de la campagne — chiffres lus
> depuis la feuille `Synthese` de `matrice_tests.xlsx` ou exportés
> depuis `validation_ihm.html` (bouton « Résumé Markdown »).

### 3.1 Statut global

| Statut | Nombre |
|---|---|
| OK | _(N)_ |
| NOK | _(N)_ |
| NA | _(N)_ |
| En cours | _(N)_ |
| Non exécuté | _(N)_ |
| **Total planifié** | **66** |
| **Taux OK (OK / (OK + NOK))** | _(X %)_ |

### 3.2 Par catégorie

| Catégorie | Total | OK | NOK | NA | Taux OK |
|---|---|---|---|---|---|
| IHM (visibilité, navigation, raccourcis, fichiers, run/cancel/progress, annulation) | 39 | _N_ | _N_ | _N_ | _N %_ |
| Robustesse | 3 | _N_ | _N_ | _N_ | _N %_ |
| Paramètres | 5 | _N_ | _N_ | _N_ | _N %_ |
| Entrées | 8 | _N_ | _N_ | _N_ | _N %_ |
| Limites | 2 | _N_ | _N_ | _N_ | _N %_ |
| Sorties | 6 | _N_ | _N_ | _N_ | _N %_ |
| Performance | 3 | _N_ | _N_ | _N_ | _N %_ |
| Régression | 3 | _N_ | _N_ | _N_ | _N %_ |
| **Total** | **66** | _N_ | _N_ | _N_ | _N %_ |

### 3.3 NOK par sévérité

| Sévérité | Nombre |
|---|---|
| Bloquant | _N_ |
| Majeur | _N_ |
| Mineur | _N_ |
| Cosmétique | _N_ |

---

## 4. Anomalies détectées

> Liste auto-générée à partir de la matrice et de `validation_ihm.html`
> (bouton *Résumé Markdown* → section "Anomalies (NOK)").

| ID | Sévérité | Description | Reproductibilité | Contournement |
|---|---|---|---|---|
| _T-XXX_ | _Bloquant/Majeur/Mineur_ | _Description courte_ | _Systématique / Aléatoire / 1 fois_ | _Workaround éventuel_ |

_(Si aucune anomalie, écrire : « Aucune anomalie remontée durant la campagne »)_

---

## 5. Couverture fonctionnelle

### 5.1 Matrice exigences × tests

| Catégorie d'exigence | Nb exigences | Tests associés (extrait) | Statut couverture |
|---|---|---|---|
| `REQ-UI-XX` (visibilité IHM) | 7 | T-001 à T-007 | 100 % |
| `REQ-KBD-XX` (raccourcis clavier) | 12 | T-010 à T-021 | 100 % |
| `REQ-FILE-XX` (gestion fichiers) | 6 | T-030 à T-035 | 100 % |
| `REQ-RUN-XX` (run / progress) | 6 | T-036 à T-041 | 100 % |
| `REQ-CANCEL-XX` (annulation) | 5 | T-042 à T-046 | 100 % |
| `REQ-ROBUST-XX` (robustesse) | 3 | T-050 à T-052 | 100 % |
| `REQ-PARAM-XX` (paramètres) | 5 | T-053 à T-057 | 100 % |
| `REQ-IN-XX` (entrées) | 8 | T-060 à T-067 | 100 % |
| `REQ-LIM-XX` (bornes) | 2 | T-068, T-069 | 100 % |
| `REQ-OUT-XX` (sorties) | 6 | T-070 à T-075 | 100 % |
| `REQ-PERF-XX` (performance) | 3 | T-080 à T-082 | 100 % |
| `REQ-REG-XX` (régression) | 3 | T-090 à T-092 | 100 % |

### 5.2 Tests automatisables

9 tests sont exécutables sans intervention humaine via
`python test/scripts/run_tests.py` :

| ID | Description | Format sortie |
|---|---|---|
| T-070 | Merge nominal | PDF |
| T-071 | Compression effective | PDF |
| T-072 | Extraction → xlsx | XLSX |
| T-073 | Extraction → csv | CSV |
| T-074 | Extraction → json | JSON |
| T-075 | Surlignage non destructif | PDF |
| T-090 | Non-régression highlight | PDF |
| T-091 | Non-régression merge | PDF |
| T-092 | Non-régression compress | PDF |

Validation des non-régressions : `python test/scripts/compare_outputs.py`.

### 5.3 Tests manuels (IHM)

57 tests restent **manuels** car ils dépendent du rendu visuel, du focus
clavier ou de la perception utilisateur. Ils sont à exécuter via
`test/validation_ihm.html` qui sauvegarde l'état en localStorage et
permet l'export JSON/MD du résultat.

---

## 6. Conclusion (à compléter après campagne)

### 6.1 Décision

- [ ] **GO** : tous tests OK ou NA ; aucun NOK Bloquant ni Majeur.
- [ ] **GO conditionnel** : NOK Mineurs/Cosmétiques uniquement, ou
      Majeurs avec contournement documenté. **Conditions :** _(à lister)_
- [ ] **NO-GO** : NOK Bloquant non corrigé.

### 6.2 Justification

_(Texte libre : justifier la décision, citer les NOK bloquants, lister
les contournements actifs, recommandations pour la prochaine itération.)_

### 6.3 Recommandations / Reste à faire

- _(ex. : automatiser les tests T-053..T-057 via PyAutoGui pour future itération)_
- _(ex. : ajouter test charge à 5000 PDFs en compression batch)_
- _(ex. : compléter la couverture pdf_to_word / pdf_to_pptx)_

---

## 7. Annexes

### 7.1 Liens vers livrables

- 📊 Matrice de tests : [`test/matrice_tests.xlsx`](matrice_tests.xlsx)
- ✅ Checklist IHM interactive : [`test/validation_ihm.html`](validation_ihm.html)
- 🗂 Inputs : [`test/inputs/`](inputs/)
- 📐 Outputs de référence : [`test/outputs_reference/`](outputs_reference/)
- 📁 Outputs réels (produits par run_tests.py) : [`test/outputs_reels/`](outputs_reels/)
- ⚙ Scripts : [`test/scripts/run_tests.py`](scripts/run_tests.py), [`test/scripts/compare_outputs.py`](scripts/compare_outputs.py)

### 7.2 Procédures d'exécution

#### A. Tests automatisables

```bash
# Lance tous les tests headless et produit les outputs_reels
python test/scripts/run_tests.py

# Compare avec les references (tolerance 5 % par defaut)
python test/scripts/compare_outputs.py

# Mode strict (tolerance 0 % sur la taille PDF)
python test/scripts/compare_outputs.py --strict
```

Rapport JSON automatique : `test/outputs_reels/_runner_report.json`
et `test/outputs_reels/_compare_report.json`.

#### B. Tests manuels IHM

1. Lancer l'application : `python main.py`
2. Ouvrir en parallèle `test/validation_ihm.html` (double-clic).
3. Renseigner Testeur / Date / Environnement.
4. Pour chaque ligne : exécuter le scénario, cocher OK / NOK / NA / En cours,
   saisir la valeur observée + commentaire si NOK.
5. À la fin : *Exporter JSON* (pour traçabilité) + *Résumé Markdown*
   (à coller en section 4 du présent rapport).

#### C. Régénération des références (en cas de changement intentionnel)

Si une modification métier rend la référence obsolète :

```bash
# Re-execute les tests headless
python test/scripts/run_tests.py

# Copie les outputs_reels vers outputs_reference (manuel — décision QA)
# Exemple Windows :
copy test\outputs_reels\T-070_merge.pdf test\outputs_reference\ref_T-070_merge.pdf
```

⚠ Toute mise à jour de référence doit être **justifiée et traçée**
dans le présent rapport (section 6.3 — Recommandations).

### 7.3 Inputs de référence

| Fichier | Rôle | Taille indicative |
|---|---|---|
| `input_nominal.pdf` | Cas standard | ~5 KB |
| `input_vide.pdf` | Fichier vide (T-061) | 0 KB |
| `input_corrompu.pdf` | Fichier tronqué (T-062) | < 1 KB |
| `input_mauvais_format.pdf` | XLSX renommé (T-063) | ~10 KB |
| `input_caracteres_speciaux.pdf` | Métadonnées UTF-8 + symboles I&C (T-064) | ~4 KB |
| `input_limite_basse.pdf` | 1 page (T-068) | < 1 KB |
| `input_limite_haute.pdf` | 200 pages (T-069) | ~120 KB |
| `input_volumineux.pdf` | Volume stressant (T-066) | _à compléter_ |
| `input_annotations.pdf` | PDF avec commentaires (T-072..T-074) | _à compléter_ |
| `input_formulaire.pdf` | PDF avec formulaire | _à compléter_ |
| `input_images.pdf` | PDF avec images intégrées | _à compléter_ |
| `input_protege.pdf` | PDF protégé par mot de passe (T-067) | _à compléter_ |
| `input_nominal.{jpg,png,xlsx}` | Pour `images_to_pdf` et tests format mixte | _à compléter_ |

### 7.4 Lots de corrections appliqués (référence audit avant qualification)

| Lot | Bugs résolus | Fichiers touchés |
|---|---|---|
| Lot A | T-016 (Ctrl+1 sur page active) + log debug keysym | `main_window.py` |
| Lot B | Architecture duale Run/Cancel/Progress | `base_page.py` |
| Lot C | text_disabled distinct + bouton/barre lisibles | `theme.py`, `destination_panel.py` |
| Lot D | Anti-double-clic + signal d'annulation + traceback worker | `base_page.py`, `threading_utils.py` |
| Lot E | Toggle select-all cohérent + log debug walker | `file_list.py` |
| D-5 | `is_cancelled` cooperatif dans `merge_pdfs`, `split_by_ranges`, `compress_batch` | `toolkit.py` |
| D-7 | `pass` silencieux remplacé par `logger.debug` | `file_list.py` |
| D-9 | `select_page(unknown)` log enrichi avec pages valides | `main_window.py` |

---

_Fin du rapport. Compléter les sections marquées « (à compléter) » après
exécution de la campagne. Joindre l'export JSON de `validation_ihm.html`
en annexe pour traçabilité auditable._
