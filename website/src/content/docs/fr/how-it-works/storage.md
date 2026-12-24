---
title: Où sont vos données
description: Le dossier qui contient vos projets, vos résultats et vos points de restauration, comment le déplacer et comment le supprimer.
---

Tout ce que l'application garde est dans un seul dossier de votre ordinateur.

| Système | Dossier |
|---|---|
| Windows | `%LOCALAPPDATA%\IslamSpaceOrchestrator` |
| Linux et macOS | `~/.local/state/IslamSpaceOrchestrator` |

## Ce qu'il contient

| Nom | Contenu |
|---|---|
| `workspace.sqlite3` | Les copies de travail de vos projets, les analyses, les problèmes et les modifications |
| `workspace-backups` | Les points de restauration : l'original de chaque fichier remplacé par un enregistrement |
| `choices.json` | Vos réglages |
| `updates.json` | Le numéro de la dernière version, et quand l'application l'a cherché |
| `profiles` | Un dossier séparé comme celui-ci pour chaque compte qui s'est connecté |

Votre jeton d'accès n'est pas ici. Il est dans le coffre à mots de passe de votre système.

:::caution
Ces fichiers ne sont pas chiffrés, et ils contiennent votre code source. Protégez votre compte d'ordinateur comme vous protégeriez le code lui-même.
:::

## Le déplacer sur un autre disque

Fermez l'application et déplacez le dossier vous-même. Dites ensuite à l'application où il se trouve. Dans PowerShell :

```powershell
setx ISLAM_ORCHESTRATOR_HOME "D:\IslamSpace"
```

Ouvrez un nouveau terminal, et l'application utilise le nouvel emplacement.

## Le supprimer

1. Déconnectez-vous : `islam logout`.
2. Fermez l'application.
3. Supprimez le dossier.

Cela supprime tous les projets, les anciennes analyses et les points de restauration. Après cela, vous ne pouvez plus annuler d'anciens enregistrements avec l'application. Vos vrais dossiers de projet ne sont pas touchés.
