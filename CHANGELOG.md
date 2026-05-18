# CHANGELOG

Toutes les évolutions notables du projet sont listées ici.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/)
et le projet adhère au [versionnage sémantique](https://semver.org/lang/fr/).

---

## [Unreleased] — branche `feat/audit-implementations`

### Audit Lot v2 — 33 features intégrées nativement dans l'UI

**Pivot stratégique v2 :** les 33 features ne sont plus accessibles via
une page séparée "Audit features" — elles sont **intégrées directement
dans les 5 pages métier** existantes (Toolkit, Extracteur, Surlignage,
Renommeur, Annotateur). L'utilisateur trouve donc l'OCR dans la
boîte à outils, le NER dans le surligneur, CrossRef dans le renommeur,
etc. — pas de console power-user séparée.

#### Intégrations UI natives

| Page | Features audit intégrées |
|------|---------------------------|
| **Toolkit** | T1 OCR · T2 PDF→Excel · T3 PDF→Markdown · T4 PDF/A · T8 Split signets · T9 Split taille · T10 Split regex · T11 N-up + Booklet · T22 Filigrane image · T23 Suppression filigrane · T24 XMP |
| **Extracteur** | E2 Markdown (flavors Obsidian/Notion/Standard) · E5 Filtres auteur+regex · E9 Register URI handler |
| **Surligneur** | H1 Profils builtin (académique/juridique/médical) · H2 Import Excel/CSV · H4 NER auto · H5 4 styles · H10 Regex named groups |
| **Renommeur** | R1 Toggle CrossRef · R4 Templates conditionnels (auto) · R7 Mode arborescence · R10 Exports BibTeX/RIS/CSL-JSON |
| **Annotateur** | A4 Notes ancrées · A5 Annotations depuis CSV · A7 Remplissage formulaires (batch) |

Implémentation complète de la roadmap d'évolutions issue de l'audit
stratégique (voir `audit_roadmap.html` et `audit_specs_detail.html`).

#### Phase 1 — Conversions Toolkit (T1–T4)

- **T1 OCR** (`src/modules/ocr.py`) — Rend cherchable un PDF scanné via
  Tesseract + Poppler. Détection automatique des pages images-only et
  réinjection d'un calque texte invisible. Localisation Tesseract via
  PATH, dossiers Windows usuels et registre. Échec gracieux avec
  `OcrUnavailableError` si dépendances absentes.

- **T2 PDF → Excel** (`src/modules/table_extractor.py`) — Extraction
  des tables vers un classeur multi-feuilles via `pdfplumber`. Trois
  stratégies : `lattice` (bordures), `stream` (alignement spatial),
  `auto` (lattice puis fallback stream). Coercion numérique
  automatique FR/US.

- **T3 PDF → Markdown** — Conversion structurée via `pymupdf4llm` avec
  détection auto des titres, listes, tables et liens. Modes : fichier
  unique ou un fichier par page (`page_chunks`), extraction images
  optionnelle dans `{base}_assets/`.

- **T4 PDF/A** (`src/modules/pdfa.py`) — Conversion vers PDF/A 1b/2b/2u/3b
  via `pikepdf`. Pré-vérification heuristique (encryption, JavaScript,
  fontes non embarquées). Injection métadonnées XMP `pdfaid:part` +
  `pdfaid:conformance`, linéarisation.

#### Phase 2 — Organisation des pages (T8–T11)

- **T8 Split par signets** — Découpe selon le TOC PyMuPDF au niveau
  configurable. 1 chapitre = 1 PDF. Nom de fichier dérivé du titre du
  signet (sanitization Windows).

- **T9 Split par taille** — Algorithme greedy : ajoute les pages jusqu'à
  dépassement de `max_mb`, ferme la part et redémarre. Estimation via
  sauvegarde mémoire. Détecte les pages individuelles dépassant la
  limite.

- **T10 Split par regex** — Découpe à chaque page où un pattern texte
  apparaît. Le premier groupe capturé sert au nom de fichier
  (template `"{1}"`, `"{n}"`, `"{page}"` supportés).

- **T11 N-up + Booklet** — Imposition 2/4/6/8/9/16 pages par feuille
  avec marges configurables et ordre LTR/RTL. Mode booklet :
  ré-imposition pour impression livret recto-verso.

#### Phase 3 — Filigrane / Métadonnées (T22–T24)

- **T22 Filigrane image** (`src/modules/watermark_advanced.py`) —
  9 ancrages (top-left … bottom-right), rotation, opacité, échelle
  relative, mode tile (mosaïque anti-copie). Sélection de pages
  spécifiques. Chaque filigrane est tagué `PDFToolsPro:Watermark`
  pour suppression ultérieure.

- **T23 Suppression filigrane** — Mode `safe` (uniquement nos tags) ou
  `heuristic` (images apparaissant sur ≥ threshold des pages).

- **T24 XMP metadata** — Édition Dublin Core (15 champs) + 7 licences
  Creative Commons (CC0, CC-BY, CC-BY-SA, CC-BY-NC, etc.) avec URL
  canonique. `read_xmp_metadata` pour lecture inverse.

#### Phase 4 — Extracteur (E2, E3, E5, E9)

- **E2 Export Markdown** — Flavors `obsidian`, `notion`, `standard`
  avec YAML frontmatter, sections par page, tags de catégorie générés
  d'après la couleur (E3), liens retour vers les pages source (E9).

- **E3 Couleur = catégorie** — Mapping `DEFAULT_COLOR_LABELS`
  (académique français : Important / Définition / Question / À vérifier
  / Citation / Méthode / Exemple / Résumé). `group_by_color()`
  retourne un dict `{label: [annotation, ...]}` exploitable par tous
  les exports.

- **E5 Filtres** — Nouvelle dataclass `AnnotationFilter` (authors,
  types, pages, colors, date_from, date_to, content_regex) avec
  méthode `ExtractionResult.filter()` qui retourne un nouveau résultat
  sans muter l'original.

- **E9 URI handler** — Helpers `build_pdftools_link()` et
  `build_file_link()` pour Markdown / Excel. Helper
  `register_uri_handler()` qui enregistre `pdftools://` dans le
  registre Windows pour ouvrir le PDF à la page exacte depuis un
  hyperlien Excel.

#### Phase 5 — Surligneur (H1–H10)

- **H1 Profils multi-listes** (`src/modules/highlight_profiles.py`) —
  Dataclasses `HighlightList` et `HighlightProfile` avec persistence
  JSON dans `%APPDATA%/PDFToolsPro/highlight_profiles/`. 3 profils
  livrés : académique, juridique, médical. Politique de collision
  configurable (priority / last / multi).

- **H2 Import Excel/CSV** — `load_words_from_xlsx()` accepte colonnes
  `word`, `color`, `category`, `case_sensitive`, `whole_word`,
  `style`, `match_mode`, `comment_template`. Fallback : première
  colonne = `word`.

- **H3 Fuzzy matching** (`src/modules/fuzzy_matching.py`) — 4 modes :
  `exact`, `accents` (unidecode), `stem` (stemmer FR léger pur Python),
  `levenshtein` (rapidfuzz optionnel avec fallback pure Python).

- **H4 NER** (`src/modules/ner.py`) — Détection regex pure de EMAIL,
  PHONE FR, IBAN, DATE (FR/ISO/texte), MONEY (€/$/£/CHF), PERCENT,
  URL. Mode spaCy optionnel pour PER/LOC/ORG. Couleurs par catégorie
  configurables.

- **H5 4 styles** — Champ `HighlightWord.style` accepte `"highlight"`,
  `"underline"`, `"strikeout"`, `"squiggly"`. Refactor `_apply_annotation()`
  dispatch sur le style. Rétrocompatibilité totale (défaut =
  highlight).

- **H6 Comments** — Champ `HighlightWord.comment_template` avec
  variables `{word}`, `{page}`, `{date}`, `{user}`. Attache un popup
  PDF à chaque match.

- **H9 Export occurrences** — Dataclass `HighlightOccurrence` capturée
  pendant le highlight loop. `export_occurrences()` produit un Excel
  avec colonnes Fichier / Page / Mot / Couleur / Catégorie / Contexte
  avant/après, cellule "Couleur" coloriée selon le hex.

- **H10 Named groups** — `highlight_named_groups()` : chaque groupe
  nommé d'une regex (`(?P<date>...)(?P<amount>...)`) prend sa propre
  couleur via dict `group_colors`.

#### Phase 6 — Renommeur (R1, R4, R7, R8, R10)

- **R1 CrossRef** (`src/modules/crossref.py`) — `fetch_crossref()` avec
  cache JSON local dans `%APPDATA%/PDFToolsPro/crossref_cache/`.
  Politeness pool via User-Agent `mailto:`. `enrich_metadata()` mute
  une `PDFMetadataExtended` avec les valeurs canoniques (titre,
  auteurs, journal, année).

- **R4 Templates conditionnels** — `render_template_conditional()`
  supporte `{var?sep}` (suffixe conditionnel), `{?sep var}` (préfixe),
  `{[var]}` (encadrant), `{var|"fallback"}` (valeur de repli).
  Intégré transparent dans `build_filename()`.

- **R7 Arborescence** — `rename_with_tree()` accepte un template avec
  `/` qui crée des sous-dossiers (`{YYYY}/{Jabbr}/{A3etal}_{Tshort}.pdf`).
  Modes `copy` (sûr) ou `move` (efficace). `use_crossref` enrichit
  avant placement.

- **R8 Détection doublons** (`src/modules/dedup.py`) — 4 niveaux :
  `hash` (SHA-256 streaming), `doi` (CrossRef regex), `title`
  (similarité fuzzy ≥95%), `text` (snippet 5000 chars).
  `recommend_keep()` (newest / largest / shortest_name).

- **R10 BibTeX / RIS / CSL-JSON** (`src/modules/biblio.py`) — Exports
  natifs sans dépendance externe. `make_citation_key()` style
  `SmithAuteurAnnée`. Import BibTeX optionnel via `bibtexparser`.

#### Phase 7 — Annotateur (A4–A8)

- **A4 Notes ancrées** — `add_anchored_notes()` crée une note popup à
  chaque occurrence d'un mot/regex. Variables `{word}`, `{page}`,
  `{date}`, `{user}` dans le template. Mode `all` ou `first_per_page`.

- **A5 Annotations depuis CSV** — `annotate_from_csv()` lit Excel/CSV
  (colonnes file/type/page/x/y/width/height/text/color/opacity/author).
  Support ancrage textuel via colonne `anchor_text` (alternative aux
  coordonnées x/y). Lignes invalides loggées sans bloquer le batch.

- **A6 Création formulaire AcroForm** — `add_form_field()` via API
  `fitz.Widget` : types `text`, `checkbox`, `combo`, `listbox`,
  `signature`. Options par défaut, choices, required.

- **A7 Remplissage formulaires en masse** — `fill_form_batch()` :
  1 template + 1 Excel → N PDFs personnalisés. Templating du nom de
  fichier avec variables = colonnes Excel + `{file_index}`. Mode
  `flatten` rend les PDFs non-éditables après remplissage.

- **A8 Stylet / Ink annotations** — `save_ink_strokes()` persiste des
  traces ink annotation PDF. `smooth_stroke_bezier()` lissage
  Catmull-Rom pour rendu naturel des traces stylet. La capture
  Surface/Wacom reste côté UI (bloquée par P1 viewer non implémenté).

### Tests

- **62 tests unitaires** (`tests/unit/test_audit_helpers.py`) couvrant
  les helpers purs des 7 phases. Tous passent en 1.73s.

### UI

- **Nouvelle page Audit features** (`src/ui/pages/audit_features_page.py`)
  accessible depuis le sidebar via l'icône ⚡. 7 tabs internes, une
  card par feature avec paramètres essentiels et bouton "Exécuter"
  asynchrone. Console interne pour les résultats. Les pages
  existantes (4 448 LoC) restent inchangées pour zéro régression.

### Documentation

- `audit_roadmap.html` — Vue d'ensemble 5 modules, top 10 game-changers,
  60+ propositions priorisées.
- `audit_specs_detail.html` — 33 fiches techniques complètes avec
  snippets Python, UX proposée, plan d'implémentation.

### Dépendances optionnelles documentées dans `requirements.txt`

| Feature | Package | Taille |
|---------|---------|--------|
| T1 OCR | `pytesseract` + `pdf2image` + Tesseract.exe externe | +50 MB OS |
| T2 PDF → Excel | `pdfplumber` | ~1 MB pip |
| T3 Markdown | `pymupdf4llm` | ~50 KB pip |
| T4 + T24 PDF/A + XMP | `pikepdf` | ~10 MB pip |
| H3 + R8 fuzzy/dedup | `rapidfuzz` | ~2 MB pip |
| R1 CrossRef | `requests` | ~250 KB pip |
| R10 BibTeX | `bibtexparser` + `rispy` | ~300 KB pip |

Toutes ces dépendances sont **gracieuses** : leur absence déclenche un
message d'erreur actionnel sans crash de l'application.

---

## [1.0.0] — 2026-05-10

Première release publique. Voir `RELEASE_1.0.0.md` pour le détail.
