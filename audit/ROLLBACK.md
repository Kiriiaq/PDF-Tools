# Plan de rollback — Audit PDF Tools Pro 20260428

## Tag de retour

```bash
git reset --hard pre-audit-20260428    # retour à 7401ed8 (working tree consolidé v1.0)
```

## Annulations granulaires

| Scénario | Commande |
|---|---|
| Annuler le dernier commit | `git reset --hard HEAD~1` |
| Annuler en gardant les modifs | `git reset --soft HEAD~1` |
| Reverter un commit en gardant l'historique | `git revert <hash>` |
| Annuler les modifs locales d'un fichier | `git checkout -- <path>` |
| Voir les tags disponibles | `git tag -l` |
| Lister la pile de stash | `git stash list` |

## Fichiers / dossiers à NE JAMAIS toucher

- `assets/icons/` — ressources livrées
- `pdftoolspro.log` — logs runtime utilisateur
- `test/outputs_reels/` — résultats de la dernière exécution
- `test/outputs_reference/` — baselines de qualification figées
- `dist/` (si produit existant)

## Processus externes dépendants

Aucun. PDF Tools Pro est une application desktop standalone sans
intégration tierce automatique.

## Reprise après échec critique

1. `git status` pour évaluer la divergence
2. Si nécessaire : `git stash push -u -m "rescue-$(date +%Y%m%d-%H%M)"`
3. `git reset --hard pre-audit-20260428`
4. Relancer la suite QA : `python test/scripts/run_tests.py` (doit afficher `9 OK / 0 NOK`)
5. Lancer l'app : `python main.py`
