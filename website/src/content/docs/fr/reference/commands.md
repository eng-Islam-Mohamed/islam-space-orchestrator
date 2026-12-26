---
title: Commandes
description: Toutes les commandes et options d'Islam Space Orchestrator.
tableOfContents:
  maxHeadingLevel: 3
---

Chaque commande commence par `islam`. À part les commandes courtes, toutes font partie de `islam space orchestrator`. Ajoutez `--help` à n'importe laquelle pour lire les mêmes informations dans le terminal, en anglais.

Les mots en majuscules, comme `PROJECT_ID`, sont à remplacer par vos propres valeurs. `projects` liste les identifiants des projets, et `history` ceux des analyses.

## Commandes courtes

Elles suffisent à la plupart des personnes.

### islam start

Ouvre l'application, comme islam space orchestrator.

```text
islam start [FOLDER] [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `FOLDER` | Projet à ouvrir : dossier, fichier, ZIP ou adresse Git HTTPS. |
| `--web` | Ouvre l'application dans le navigateur au lieu de cette fenêtre. |
| `--no-motion` | Saute l'introduction et les animations du terminal. |

```sh
islam start
islam start ./my-project
islam start --web
```

### islam status

Affiche votre compte, s'il peut utiliser l'IA maintenant, si le tableau de bord tourne en arrière-plan, et s'il existe une version plus récente.

```text
islam status
```

### islam login

Vous connecte pour utiliser l'IA. Demande le jeton que vous avez reçu et le garde dans le coffre à mots de passe de cet ordinateur.

```text
islam login
```

### islam logout

Vous déconnecte sur cet ordinateur. Le compte et ses projets restent.

```text
islam logout
```

### islam stop

Arrête le tableau de bord qui tourne en arrière-plan, s'il y en a un.

```text
islam stop
```

### islam intro

Rejoue la scène d'ouverture. Appuyez sur Entrée pour la fermer.

```text
islam intro
```

### islam

Islam Space trouve et corrige les problèmes de votre code. Tapez islam start pour l'ouvrir.

```text
islam [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--version` | Affiche la version installée. |

## Ouvrir l'application

### islam space orchestrator

Ouvre l'application, ou lance une commande sur un projet.

```text
islam space orchestrator [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--web` | Ouvre le tableau de bord dans le navigateur au lieu de la console. |
| `--no-browser` | Avec `--web`, affiche l'adresse du tableau de bord sans ouvrir de navigateur. |
| `--port` | Port du tableau de bord sur cet ordinateur, ou 0 pour en choisir un automatiquement. Par défaut : `0`. |
| `--import` | Ouvre au démarrage ce dossier, ce fichier, ce ZIP ou ce lien Git en HTTPS. |
| `--text-art` | Utilise du texte à la place des images dans la console. |
| `--result` | Ouvre une analyse enregistrée avec son identifiant, dans le terminal ou le tableau de bord. |
| `--no-motion` | Saute l'introduction et les animations du terminal. |

```sh
islam space orchestrator
islam space orchestrator --web
islam space orchestrator --import ./my-project
```

## Vérifier et corriger

### run

Lance une analyse depuis la ligne de commande.

```text
islam space orchestrator run [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--repo`, `-r` | Dossier local, fichier source, ZIP ou lien Git en HTTPS. |
| `--project` | Identifiant d'un projet déjà ouvert. |
| `--ref` | Branche ou étiquette (tag) pour un lien Git en HTTPS. |
| `--workflow` | Ce qu'il faut faire : `repair`, `review`, `security`, `performance`, `tests` ou `architecture`. Par défaut : `repair`. |
| `--all` | Lance tous les agents. C'est la réparation complète. L'IA demande toujours `--model`. |
| `--agents` | Seulement ces agents, séparés par des virgules : `review`, `security`, `performance`, `architecture`, `repair`, `tests`, `judge`. |
| `--pipeline` | Fichier de plan JSON qui fixe les agents et leur ordre. |
| `--dry-run` | Vérifie et affiche le plan sans rien lancer. |
| `--goal` | Ce à quoi les agents doivent faire attention, en une phrase. |
| `--full` | Lance aussi les tests du projet dans Docker. |
| `--model` | Utilise l'IA. Envoie votre code source au service d'IA et utilise votre budget. |
| `--gate` | Renvoie le code de sortie 2 quand le résultat n'est pas réussi. |
| `--min-score` | Note minimale pour réussir avec `--gate`. Par défaut : `80`. |
| `--json` | Affiche le résultat complet en JSON. |

```sh
islam space orchestrator run --repo ./my-project
islam space orchestrator run --project PROJECT_ID --model --goal "Fix the checkout total"
islam space orchestrator run --repo . --gate --min-score 80
```

### status

Affiche les vérifications et les résultats d'une analyse.

```text
islam space orchestrator status [RUN_ID]
```

| Option | Ce qu'elle fait |
|---|---|
| `RUN_ID` | Identifiant de l'analyse, ou son début s'il est unique. Par défaut : la dernière analyse. |

### history

Liste les anciennes analyses.

```text
islam space orchestrator history [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--limit`, `-n` | Nombre d'analyses à afficher. Par défaut : `10`. |

### projects

Liste les projets ouverts et leurs identifiants.

```text
islam space orchestrator projects
```

### patch

Exporte les modifications proposées sous forme de patch.

```text
islam space orchestrator patch [RUN_ID] [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `RUN_ID` | Identifiant de l'analyse, ou son début s'il est unique. Par défaut : la dernière analyse. |
| `--output`, `-o` | Écrit le patch dans un nouveau fichier. |

```sh
islam space orchestrator patch -o fix.patch
```

### report

Écrit un rapport HTML autonome, avec les modifications proposées.

```text
islam space orchestrator report [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--run-id` | Identifiant de l'analyse, ou son début s'il est unique. Par défaut : la dernière analyse. |
| `--html` | HTML est le seul format, donc cette option n'est pas nécessaire. |
| `--output`, `-o` | Nouveau fichier à écrire. Par défaut : `report-RUN_ID.html`. |

```sh
islam space orchestrator report --run-id RUN_ID -o review.html
```

### gate

Dit si une analyse enregistrée est réussie. Le code de sortie 2 veut dire HOLD.

```text
islam space orchestrator gate [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--run-id` | Identifiant de l'analyse, ou son début s'il est unique. Par défaut : la dernière analyse. |
| `--min-score` | Note minimale pour réussir. Par défaut : `80`. |

```sh
islam space orchestrator gate --run-id RUN_ID --min-score 90
```

## Enregistrer dans votre dossier

Ces commandes travaillent sur un dossier lié. Voir [Enregistrer les corrections dans votre dossier](/guides/save-fixes/).

### workspace link

Lie un dossier local et en fait une nouvelle copie, après confirmation.

```text
islam space orchestrator workspace link FOLDER
```

| Option | Ce qu'elle fait |
|---|---|
| `FOLDER` | Chemin complet d'un dossier de projet qui existe sur cet ordinateur. |

```sh
islam space orchestrator workspace link "D:\Projects\shop"
```

### workspace status

Dit si le projet est lié, et si sa copie correspond au dossier.

```text
islam space orchestrator workspace status PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--json` | Affiche du JSON au lieu du texte. |

### workspace preview

N'écrit rien. Vérifie l'analyse à part et affiche exactement ce qui serait écrit.

```text
islam space orchestrator workspace preview RUN_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `RUN_ID` | Identifiant de l'analyse, ou son début s'il est unique. |
| `--json` | Affiche du JSON au lieu du texte. |

### workspace apply

Écrit dans le dossier lié une analyse vérifiée dont vous avez vu l'aperçu, après une confirmation tapée.

```text
islam space orchestrator workspace apply RUN_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `RUN_ID` | Identifiant de l'analyse, ou son début s'il est unique. |
| `--preview` | Identifiant affiché par `workspace preview`. Obligatoire. |

### workspace history

Liste les enregistrements faits dans le dossier d'un projet lié.

```text
islam space orchestrator workspace history PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--json` | Affiche du JSON au lieu du texte. |

### workspace rollback

Annule le dernier enregistrement. Refusé si l'un des fichiers a changé depuis.

```text
islam space orchestrator workspace rollback TRANSACTION_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `TRANSACTION_ID` | Identifiant de l'enregistrement, affiché au moment de l'écriture ou par `history`. |
| `--dry-run` | Crée et affiche seulement un aperçu de l'annulation. |
| `--preview` | Identifiant affiché par `--dry-run`. |

```sh
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
```

### workspace refresh

Relit le dossier après des changements extérieurs. Les anciennes analyses et leurs preuves sont gardées.

```text
islam space orchestrator workspace refresh PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--replace-snapshot` | Abandonne les modifications de la copie qui ne sont pas dans le dossier. |

### workspace recover

Annule un enregistrement interrompu. Les fichiers modifiés par d'autres programmes sont gardés et signalés.

```text
islam space orchestrator workspace recover PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--resolve` | Accepte les fichiers modifiés par un autre programme, après que vous les avez regardés. |

### workspace unlink

Supprime le lien avec le dossier. Les fichiers, les copies et les points de restauration sont gardés.

```text
islam space orchestrator workspace unlink PROJECT_ID
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |

### workspace pair

Affiche un code à usage unique, valable 15 minutes, qui autorise l'enregistrement depuis le navigateur.

```text
islam space orchestrator workspace pair
```

### workspace deps

Affiche ou construit l'environnement de test Docker pour `requirements.txt`. Rien n'est installé sur cet ordinateur.

```text
islam space orchestrator workspace deps PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--build` | Approuve et construit l'image de test. |

## Créer et planifier

### create

Décrivez une modification. Vous approuvez le plan, puis vous confirmez l'écriture. Chaque décision est séparée.

```text
islam space orchestrator create GOAL [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `GOAL` | La modification que vous voulez, en une phrase. |
| `--folder` | Dossier de projet existant, à lier et dans lequel écrire. Obligatoire. |
| `--model` | Utilise l'IA. Envoie votre code source au service d'IA et utilise votre budget. |
| `--calls` | Nombre maximal de requêtes à l'IA. La plus petite valeur est 5. |
| `--seconds` | Limite facultative de temps de travail, en secondes. |

```sh
islam space orchestrator create "Add a tax function with tests" --folder "D:\Projects\shop" --model
```

### mission

Crée, liste, modifie, approuve, refuse, reprend, abandonne ou replanifie une mission. Avec `--recipe autonomous --model`, la création utilise votre budget IA pour le plan. Donnez l'identifiant de la mission avec `--key`.

```text
islam space orchestrator mission PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--action` | `create`, `list`, `edit`, `approve`, `reject`, `resume`, `discard` ou `replan`. Par défaut : `list`. |
| `--key` | Identifiant de la mission. Nécessaire pour toutes les actions sauf `create` et `list`. |
| `--goal` | Ce qu'il faut construire ou vérifier, jusqu'à 1 200 caractères. |
| `--recipe` | `analysis`, `autonomous`, `notifications` ou `inventory`. Par défaut : `analysis`. |
| `--model` | Utilise l'IA. Obligatoire avec `autonomous`, qui utilise votre budget dès la création du plan. |
| `--full` | Lance les tests du projet dans Docker. |
| `--pause` | S'arrête avant la vérification, pour que vous puissiez d'abord regarder. Missions locales seulement. |
| `--pipeline` | Plan JSON qui remplace le plan proposé, pour `edit`. |
| `--seconds` | Limite de temps de travail, en secondes. Aucune limite par défaut. |
| `--calls` | Nombre maximal de requêtes à l'IA. Aucune limite par défaut. |

```sh
islam space orchestrator mission PROJECT_ID --action create --recipe autonomous --model --goal "Add a tax function"
islam space orchestrator mission PROJECT_ID --action approve --key MISSION_ID
```

### plan

Fait seulement un plan. Peut l'écrire dans un fichier JSON modifiable.

```text
islam space orchestrator plan PROJECT_ID GOAL [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `GOAL` | Ce que vous voulez obtenir, en une phrase. |
| `--model` | Prépare le plan pour une analyse avec IA. |
| `--output` | Nouveau fichier pour le plan, à modifier et à réutiliser avec `run --pipeline`. |

```sh
islam space orchestrator plan PROJECT_ID "Make the search faster" --output plan.json
```

## Projet

### graph

Montre les fonctions, les liens entre fichiers et ce qu'une modification pourrait toucher. Accepte un fichier JSON de Graphify.

```text
islam space orchestrator graph PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--focus` | Fichier ou fonction à mettre au milieu. |
| `--query` | Cherche dans les fichiers, les fonctions et les langages. |
| `--depth` | Combien de liens suivre à partir du milieu. Par défaut : `2`. |
| `--offset` | Saute ce nombre de résultats, pour lire la page suivante. Par défaut : `0`. |
| `--graphify` | Fichier JSON de Graphify à combiner avec la carte. |

```sh
islam space orchestrator graph PROJECT_ID --focus shop/orders.py
```

### memory

Règles du projet : les lister, en ajouter, les modifier, utiliser une suggestion comme règle (`pin`), les supprimer (`forget`).

```text
islam space orchestrator memory PROJECT_ID [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `PROJECT_ID` | Identifiant du projet. Lancez `projects` pour le voir. |
| `--action` | `list`, `add`, `edit`, `pin` ou `forget`. Par défaut : `list`. |
| `--text` | La règle ou la note, jusqu'à 400 caractères. Pour `protect` : le chemin d'un fichier ou d'un dossier. |
| `--key` | Identifiant d'une entrée existante, pour `edit`, `pin` et `forget`. |
| `--kind` | `rule` (règle), `protect` (protéger), `note` ou `suggestion`. Par défaut : `rule`. |
| `--expires` | Dernier jour facultatif, par exemple `2030-12-31`. La règle prend fin à minuit (UTC). |

```sh
islam space orchestrator memory PROJECT_ID --action add --kind protect --text payments/
```

### apply

Applique toutes les modifications vérifiées, seulement à la copie dans l'application.

```text
islam space orchestrator apply RUN_ID
```

| Option | Ce qu'elle fait |
|---|---|
| `RUN_ID` | Identifiant de l'analyse, ou son début s'il est unique. |

### rollback

Annule la dernière modification appliquée à la copie.

```text
islam space orchestrator rollback RUN_ID
```

| Option | Ce qu'elle fait |
|---|---|
| `RUN_ID` | Identifiant de l'analyse, ou son début s'il est unique. |

## Compte

### login

Vous connecte pour utiliser l'IA. Demande le jeton que vous avez reçu et le garde dans le coffre à mots de passe de cet ordinateur.

```text
islam space orchestrator login
```

### logout

Vous déconnecte sur cet ordinateur. Le compte et ses projets restent.

```text
islam space orchestrator logout
```

### usage

Indique si votre compte est actif, et affiche les analyses avec IA et les dépenses du jour.

```text
islam space orchestrator usage
```

## Tableau de bord en arrière-plan

### islam server start

Démarre le tableau de bord en arrière-plan.

```text
islam server start [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--port` | Port sur cet ordinateur. Par défaut : `9000`. |

### islam server status

Dit si le tableau de bord est en marche, et affiche son adresse.

```text
islam server status
```

### islam server logs

Affiche les derniers messages du tableau de bord en arrière-plan.

```text
islam server logs [OPTIONS]
```

| Option | Ce qu'elle fait |
|---|---|
| `--lines` | Nombre de lignes à afficher. Par défaut : `30`. |

### islam server restart

Arrête, puis redémarre sur le même port.

```text
islam server restart
```

### islam server stop

Arrête le tableau de bord en arrière-plan.

```text
islam server stop
```

## Pour les éditeurs

### editor

Passerelle JSON locale pour un éditeur de code. Lit une copie du projet depuis l'entrée standard.

```text
islam space orchestrator editor
```
