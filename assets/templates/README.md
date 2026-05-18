# Templates pour PDF Tools Pro

Ces fichiers servent de **point de depart** pour les operations qui
prennent un Excel/CSV en entree. Ouvrir, modifier les exemples,
sauvegarder, puis charger dans PDF Tools Pro.

## highlight_words_template.csv

Utilise par la page **Surligneur** (feature H2) et par l'API
``load_words_from_xlsx()``.

Colonnes :
| Colonne | Type | Obligatoire | Description |
|---------|------|-------------|-------------|
| `word` | string | OUI | Le mot/expression a surligner |
| `color` | hex (#RRGGBB) | non | Couleur du surlignage (defaut `#FFFF00`) |
| `category` | string | non | Label pour profil multi-listes (H1) |
| `case_sensitive` | bool | non | Sensible a la casse (`true`/`false`) |
| `whole_word` | bool | non | Mot complet uniquement (defaut `true`) |
| `style` | enum | non | `highlight` / `underline` / `strikeout` / `squiggly` |
| `match_mode` | enum | non | `exact` / `accents` / `stem` / `levenshtein` |
| `comment_template` | string | non | Note popup avec `{word}`, `{page}`, `{date}`, `{user}` |

## annotations_template.csv

Utilise par **Annotateur** (feature A5).

Colonnes :
| Colonne | Type | Description |
|---------|------|-------------|
| `file` | path | PDF cible (vide = PDF en cours) |
| `type` | enum | `text` / `freetext` / `highlight` / `stamp` |
| `page` | int (1-based) | Numero de page |
| `x`, `y`, `width`, `height` | float | Coordonnees en points PDF |
| `text` | string | Contenu du commentaire |
| `color` | hex | Couleur |
| `opacity` | float (0-1) | Transparence |
| `author` | string | Auteur affiche |
| `anchor_text` | string | Si non vide : ignore x/y et ancre au 1er match texte |

## form_data_template.csv

Utilise par **Annotateur > Remplissage formulaires** (feature A7).

Chaque ligne = un PDF a generer. Les noms de colonnes doivent
correspondre aux **noms des champs AcroForm** du PDF template.

Le nom de fichier de sortie utilise le template `name_template`
ou les variables sont les noms de colonnes + `{file_index}`.

Exemples de noms : `{name}_{date}.pdf`, `facture_{file_index}.pdf`.
