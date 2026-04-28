# Recommandations hors-scope

> Items identifiés pendant l'audit mais explicitement **non corrigés** dans
> ce cycle. Conservés ici pour référence future.

## Hors-scope durable

| # | Item | Justification | Effort estimé |
|--:|---|---|---|
| 1 | OCR via `pytesseract` | Dépendance optionnelle non installée par défaut | 1-2 j |
| 2 | Conversion `WEB_TO_PDF` (weasyprint/pdfkit) | Dépendance optionnelle, déjà gérée par flag de config | 0.5 j |
| 3 | Conversion `XLSX_TO_PDF` natif | Nécessite Microsoft Excel via `win32com` ; alternative LibreOffice possible | 2 j |
| 4 | Drag-drop fichiers sur `FileListPanel` | Requiert `tkinterdnd2` non installé. Le code documente le manque (`file_list.py:171`). Boutons ➕/📂 couvrent le cas d'usage. | 0.5 j |
| 5 | Accessibilité lecteur d'écran (NVDA/Narrator) | Hors périmètre QA v1.0 ; `customtkinter` ne fournit pas l'accessibilité Windows native | 3-5 j |
| 6 | Tests multiplateformes (Linux/macOS) | Cible Windows uniquement | n/a |

## À traiter à un prochain cycle

| # | Item | Pourquoi pas maintenant | Priorité |
|--:|---|---|---|
| 7 | Refactor du switch `ToolkitPage._execute_operation` (cc 43 → table de dispatch) | Sera traité en Phase E (priorité 1) | haute |
| 8 | Découpe `extract_annotations` (cc 31) | Phase E (priorité 2) | haute |
| 9 | Découpe `highlight_words` (cc 25) en sous-fonctions par mode | Phase E (priorité 3) | moyenne |
| 10 | Factorisation `_execute_*/`_handle_complete*` dans `BasePage` | Phase E (priorité 4) | moyenne |
| 11 | Rendu pydeps en SVG (graphviz système requis) | Mermaid suffit ; SVG = bonus si graphviz installé | basse |
| 12 | Persistance UI : taille/position fenêtre, derniers chemins via `state.json` dans `%APPDATA%/PDFToolsPro/` | Phase E.4 si temps disponible | basse |

## Notes

- Aucun item ci-dessus ne bloque le verdict de qualification.
- Les items 7-10 sont des améliorations de **maintenabilité** et seront
  effectivement adressés en Phase E selon le périmètre validé.
