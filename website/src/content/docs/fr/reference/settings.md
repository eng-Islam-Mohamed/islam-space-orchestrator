---
title: Réglages et variables d’environnement
description: Ce que vous pouvez changer dans l'application, et les variables pour un usage avancé.
---

## Les réglages dans l'application

Ouvrez **Settings** (réglages), ou appuyez sur <kbd>6</kbd> dans la console. La console et le navigateur partagent ces choix.

| Réglage | Choix |
|---|---|
| **AI agents** | Les agents IA : activés ou désactivés. Activés par défaut quand vous êtes connecté. |
| **Your project's tests** | Les tests de votre projet : **When Docker is ready** (quand Docker est prêt, par défaut), **Always** (toujours) ou **Never** (jamais) |
| **New versions** | Les nouvelles versions : activé (par défaut) ou désactivé. Une fois par jour, l'application cherche une version plus récente et vous le dit. Elle ne se met jamais à jour toute seule. Dans la console : **Tell me about new versions** (me prévenir des nouvelles versions). |

![La page Settings avec les choix pour les agents IA, les tests du projet et les nouvelles versions](../../../../assets/shots/settings.jpg)

La console a deux choix de plus au démarrage : `--no-motion` désactive les animations, et `--text-art` utilise du texte à la place des images. Le navigateur a une apparence claire et une apparence sombre.

## Variables d'environnement

Vous n'en avez pas besoin pour un usage normal.

| Variable | Ce qu'elle fait | Par défaut |
|---|---|---|
| `ISLAM_ORCHESTRATOR_HOME` | Le dossier où l'application garde ses données | [Voir le stockage](/how-it-works/storage/) |
| `ISLAM_REVIEW_BATCHES` | Combien de parties d'un grand projet chaque agent réviseur lit. `0` veut dire tout. | `12` |
| `ISLAM_DISABLE_DISK_WRITES` | Mettez `1` pour interdire l'enregistrement dans les dossiers | Non définie |
| `ISLAM_NO_MOTION` | Mettez `1` pour désactiver toutes les animations, aussi pendant l'installation | Non définie |
| `ISLAM_PYTHON_TEST_IMAGE` | Image Docker pour les tests Python | `python:3.12-slim` |
| `ISLAM_NODE_TEST_IMAGE` | Image Docker pour les tests JavaScript | `node:22-slim` |
| `ISLAM_JAVA_TEST_IMAGE` | Image Docker pour les tests Java | `maven:3-eclipse-temurin-21` |
| `ISLAM_C_TEST_IMAGE` | Image Docker pour les tests C | `gcc:14` |

### En définir une

Dans PowerShell, pour chaque nouvelle fenêtre :

```powershell
setx ISLAM_ORCHESTRATOR_HOME "D:\IslamSpace"
```

Sous Linux ou macOS, pour la fenêtre actuelle :

```sh
export ISLAM_ORCHESTRATOR_HOME="$HOME/islam-space"
```

:::caution
Une valeur plus grande de `ISLAM_REVIEW_BATCHES` rend les analyses avec IA plus longues et plus chères.
:::
