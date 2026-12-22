---
title: Messages et erreurs
description: Ce que veut dire chaque message et comment le régler. Cherchez dans cette page les mots que vous voyez.
tableOfContents:
  maxHeadingLevel: 2
---

Utilisez <kbd>Ctrl</kbd> <kbd>F</kbd> pour trouver les mots que vous voyez à l'écran. Les messages sont en anglais, comme dans l'application.

## Connexion et jeton

| Message | Que faire |
|---|---|
| **Run Islam space orchestrator login first.** | Vous n'êtes pas connecté. Connectez-vous avec votre jeton : `islam space orchestrator login`. |
| **This token is not valid.** | Le jeton n'est pas valable. Copiez-le de nouveau en entier, sans espaces. Si cela échoue encore, demandez-en un nouveau. |
| **This token is already used on another computer.** | Un jeton fonctionne sur un seul ordinateur. Demandez à la personne qui vous l'a donné de déconnecter l'ancien. |
| **This account is waiting for the operator's approval.** | Le compte attend un accord. Attendez, puis reconnectez-vous. |
| **This token has expired.** | Le jeton a expiré. Demandez-en un nouveau. |
| **This is an operator token.** | Vous avez collé un jeton qui sert à gérer les comptes. Collez un jeton d'utilisateur. |
| **Sign in again on this computer.** | Votre session est terminée. Connectez-vous avec le même jeton. |
| **Enable an OS credential store to use hosted access.** | Le système n'a pas de coffre à mots de passe, ce qui est courant sur les serveurs Linux. Installez-en un, comme GNOME Keyring, ou utilisez la vérification gratuite. |
| **Wait for the current analysis to finish, then sign in.** | Vous ne pouvez pas changer de compte pendant une analyse. |

## Analyses avec IA

| Message | Que faire |
|---|---|
| **Daily AI budget reached** | Le budget du jour est épuisé. Attendez minuit UTC, ou demandez un budget plus grand. Les vérifications gratuites marchent toujours. |
| **Daily run quota reached**, **Monthly run quota reached** | Le nombre d'analyses du jour ou du mois est atteint. Attendez, ou demandez une limite plus haute. |
| **Hosted AI is paused by the operator** | Le service est arrêté pour tout le monde. Réessayez plus tard. |
| **Another AI request from this account is still running** | Une autre requête est en cours. Attendez environ deux minutes et réessayez. |
| **Hosted input contains a potential secret.** | Votre objectif semble contenir un mot de passe ou une clé. Retirez-le. |
| **No eligible source in the approved scope.** | Tous les fichiers ont été écartés, par exemple parce que chacun semble contenir un secret. Vérifiez que le projet a des fichiers source. |
| **AI provider temporarily unavailable** | Le service d'IA a eu un problème. Les autres résultats sont gardés. Relancez plus tard. |
| **Gateway unreachable or invalid response.** | Vérifiez votre connexion internet, puis réessayez. |
| **invalid JSON response**, **empty response** | L'IA a mal répondu deux fois pour une partie du projet. Le reste est gardé. Relancez si cette partie compte pour vous. |

## Ouvrir un projet

| Message | Que faire |
|---|---|
| **Choose a supported source file or project folder.** | Le dossier ne contient aucun fichier que l'application peut lire. Voir les [langages pris en charge](/reference/languages/). |
| **This file type cannot be imported.** | Même chose, pour un seul fichier. |
| **Choose a ZIP smaller than 8 MB.** | Le ZIP est trop grand. Laissez de côté les dossiers comme `node_modules`, ou ouvrez directement le dossier. |
| **Choose an unencrypted ZIP with UTF-8 source files.** | Le ZIP a un mot de passe, ou l'un de ses fichiers n'est pas enregistré en texte UTF-8. |
| **Git could not clone this repository.** | Vérifiez le lien et le nom de la branche. Pour un dépôt privé, clonez-le vous-même et ouvrez le dossier. |
| **Git is unavailable or the repository clone timed out.** | Installez Git, ou vérifiez votre connexion. |
| **Enter an HTTPS Git URL without credentials, query, or fragment.** | Utilisez un lien simple, comme `https://github.com/org/app.git`. |

## Tests et Docker

| Message | Que faire |
|---|---|
| **Install Docker Desktop to run this project's tests.** | Facultatif. Tout le reste fonctionne sans Docker. Voir [Lancer vos tests](/guides/run-tests/). |
| **Docker is not running.** | Ouvrez Docker Desktop et attendez qu'il soit prêt. |
| **Tests need one download first.** | Copiez la commande `docker pull` du message et lancez-la une fois. |
| **No supported test runner detected.** | Le projet n'a pas de tests que l'application sait lancer. |
| **Unsupported requirement** | `requirements.txt` contient une ligne qui n'est pas un simple nom de paquet avec une version, par exemple un lien ou un chemin. |
| **Approve at most 60 packages per environment.** | La liste est trop longue pour l'application. Préparez votre propre image et définissez `ISLAM_PYTHON_TEST_IMAGE`. |

## Lier un dossier

| Message | Que faire |
|---|---|
| **Use an absolute folder path** | Donnez le chemin complet, par exemple `D:\Projects\shop`. |
| **Folder not found** | Le dossier est introuvable. Vérifiez l'orthographe. |
| **A drive or filesystem root cannot be linked.** | Choisissez le dossier du projet, pas un disque entier. |
| **Choose a project folder, not your home folder** | Même chose, pour votre dossier personnel. |
| **Network shares cannot be linked.** | Copiez le projet dans un dossier de cet ordinateur. |
| **Link the real folder, not a junction or symbolic link.** | Utilisez le chemin indiqué par le message. |
| **This folder overlaps linked project** | Un dossier à l'intérieur ou autour de celui-ci est déjà lié. Supprimez d'abord ce lien. |

## Enregistrer et annuler

| Message | Que faire |
|---|---|
| **This project is a snapshot only.** | Le projet a été ouvert comme copie. [Ouvrez le dossier avec enregistrement](/guides/save-fixes/). |
| **The linked folder was moved or replaced. Link it again.** | Le dossier a été déplacé ou remplacé. Ouvrez-le de nouveau depuis son nouvel emplacement. |
| **Only a completed, verified run can be written to disk.** | L'analyse ne s'est pas terminée, ou une vérification a échoué. Ouvrez **Checks** (vérifications) pour voir pourquoi. |
| **appeared on disk after the preview**, **no longer exists on disk** | Le dossier a changé. Relisez-le et relancez une analyse. |
| **is not an eligible source or test file.** | L'application [n'écrit pas ce type de fichier](/guides/save-fixes/#files-that-are-never-written). Exportez un patch et appliquez-le vous-même. |
| **Protected path: …** | Vous avez protégé ce fichier. Voir [Règles du projet](/guides/project-rules/#protect-a-file). |
| **The rules of one project can hold 3,000 characters together.** | Supprimez ou raccourcissez une règle, puis ajoutez la nouvelle. |
| **Project decisions or the link changed. Create a new preview.** | Les règles ou le lien ont changé. Appuyez de nouveau sur **Preview changes** (aperçu des modifications). |
| **An earlier disk change was interrupted.** | Un ancien enregistrement a été interrompu. Utilisez la [récupération](/guides/undo-save/#after-an-interruption). |
| **Pair this dashboard for disk actions.** | Obtenez un code avec `islam space orchestrator workspace pair` et tapez-le dans la page. |
| **That pairing code is invalid, used or expired.** | Le code est faux, déjà utilisé ou expiré. Demandez-en un nouveau avec la même commande. |
| **Too many attempts.** | Trop d'essais. Attendez cinq minutes, puis demandez un nouveau code. |

## Analyses et autres commandes

| Message | Que faire |
|---|---|
| **No runs yet.** | Il n'y a pas encore d'analyse. Lancez-en une avec `islam space orchestrator run --repo ./my-project`. |
| **That run ID prefix matches multiple runs.** | Plusieurs analyses commencent ainsi. Tapez plus de caractères de l'identifiant. |
| **This run has no proposed changes.** | Il n'y a rien à exporter. Les agents n'ont rien modifié. |
| **Could not start dashboard.** | Un autre programme utilise peut-être le port. Essayez `islam server start --port 9100`, ou lisez `islam server logs`. |
| **Snapshot changed. Create a new mission.** | Le projet a changé après la création du plan. Faites un nouveau plan. |

Votre message n'est pas ici ? [Demandez de l'aide](/project/help/).
