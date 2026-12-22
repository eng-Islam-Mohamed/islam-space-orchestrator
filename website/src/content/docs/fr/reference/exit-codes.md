---
title: Codes de sortie
description: Le nombre que renvoie chaque commande quand elle se termine, pour les scripts et la CI.
---

Une commande renvoie un nombre quand elle se termine. `0` veut dire que tout va bien.

## La plupart des commandes

| Code | Signification |
|---|---|
| `0` | Réussite |
| `1` | Une erreur, ou une analyse qui ne s'est pas terminée proprement |
| `2` | Le résultat est **HOLD**, ou une option est fausse |
| `130` | Vous l'avez arrêtée avec <kbd>Ctrl</kbd> <kbd>C</kbd> |

## Les commandes `workspace`

Ces commandes travaillent sur votre dossier, donc elles disent plus précisément pourquoi quelque chose est refusé.

| Code | Signification |
|---|---|
| `0` | Réussite |
| `3` | Quelque chose que vous avez tapé n'est pas valable |
| `4` | Le dossier, le projet ou l'aperçu a changé |
| `5` | Une vérification ou un test a échoué |
| `6` | Ce n'est pas permis, ou vous n'avez pas confirmé |
| `7` | Un ancien enregistrement a été interrompu. [Récupérez-le d'abord](/guides/undo-save/#after-an-interruption). |

## Lire le code

Dans PowerShell :

```powershell
islam space orchestrator gate
$LASTEXITCODE
```

Sous Linux ou macOS :

```sh
islam space orchestrator gate
echo $?
```
