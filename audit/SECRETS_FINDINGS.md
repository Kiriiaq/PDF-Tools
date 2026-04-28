# SECRETS_FINDINGS — Phase A.2

## Méthodologie

Scan regex sur 5 patterns sur les fichiers `.py | .toml | .cfg | .ini | .json | .md | .bat | .txt | .yaml | .yml` :

| Pattern | Détecte |
|---|---|
| `API_KEY` | `api_key = "…"`, `apikey: "…"` (valeurs ≥ 16 chars) |
| `PASSWORD` | `password = "…"`, `passwd = "…"`, `pwd = "…"` (≥ 6 chars) |
| `TOKEN` | `token = "…"`, `secret = "…"` (≥ 16 chars) |
| `AWS_ACCESS` | `AKIA[A-Z0-9]{16}` |
| `PRIVATE_KEY` | `-----BEGIN (RSA|EC|OPENSSH|PGP) PRIVATE KEY-----` |

Exclusions : `__pycache__`, `dist`, `build`, `.git`, `test/`, `*.log`, ce fichier lui-même.

## Résultat

**0 finding.**

## Notes

- Le projet ne fait pas d'appel réseau, n'a pas de configuration cloud, ni de
  client API tiers. Les "tokens" évoqués dans le code (par exemple les
  template tags du Renamer comme `{author}`, `{title}`) ne sont pas des
  secrets.
- L'utilisateur final peut configurer un fichier `state.json` dans
  `%APPDATA%\PDFToolsPro\` (à mettre en place en Phase E.4) qui ne doit
  jamais être committé. À ajouter au `.gitignore` au besoin.

---

_Phase A.2 close — 2026-04-28._
