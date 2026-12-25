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
| **Sign in first. Run: islam login** | Connectez-vous avec le jeton que vous avez reçu : `islam login`. |
| **This account is blocked.** | La personne qui vous a donné le jeton a bloqué le compte. Demandez-lui de le débloquer, puis reconnectez-vous avec le même jeton. La vérification gratuite marche toujours. |
| **This token is not valid.** | Le jeton n'est pas valable. Copiez-le de nouveau en entier, sans espaces. Si cela échoue encore, demandez-en un nouveau. |
| **This token does not work any more.** | Le compte a été supprimé, ou il a un nouveau jeton. Demandez le nouveau jeton. La vérification gratuite marche toujours, et vos fichiers restent sur votre ordinateur. |
| **This token is already used on another computer.** | Un jeton fonctionne sur un seul ordinateur. Demandez à la personne qui vous l'a donné de déconnecter l'ancien. |
| **This account is waiting for the operator's approval.** | Le compte attend un accord. Attendez, puis reconnectez-vous. |
| **This token has expired.** | Le jeton a expiré. Demandez-en un nouveau. |
| **This is an operator token.** | Vous avez collé un jeton qui sert à gérer les comptes. Collez un jeton d'utilisateur. |
| **Sign in again on this computer.** | Votre session est terminée. Connectez-vous avec le même jeton. |
| **This computer has no password store, so it cannot keep a token.** | Le système n'a pas de coffre à mots de passe, ce qui est courant sur les serveurs Linux. Installez-en un, comme GNOME Keyring, ou utilisez la vérification gratuite. |
| **Wait for the current analysis to finish, then sign in.** | Vous ne pouvez pas changer de compte pendant une analyse. |
| **The account was changed in another window.** | Les autres fenêtres passent d'elles-mêmes au nouveau compte. Si le message demande d'attendre, laissez l'analyse se terminer. |

## Analyses avec IA

| Message | Que faire |
|---|---|
| **AI was not used.** | L'application a lancé la vérification locale gratuite à la place de l'IA. Les mots qui suivent disent pourquoi, et `islam status` montre votre compte. |
| **AI could not finish.** | Votre compte a perdu son accès pendant que l'IA travaillait. Les mots qui suivent disent pourquoi. La vérification locale gratuite a fait le travail. |
| **Today's AI budget is used up.** | Le budget du jour est épuisé. Attendez minuit UTC, ou demandez un budget plus grand. Les vérifications gratuites marchent toujours. |
| **You have used all your AI runs for today.** | Vous avez utilisé toutes les analyses du jour. Attendez, ou demandez une limite plus haute. |
| **You have used all your AI runs for this month.** | Vous avez utilisé toutes les analyses du mois. Attendez le mois prochain, ou demandez une limite plus haute. |
| **You have used all the AI runs of this account.** | Vous avez utilisé toutes les analyses de ce compte. Demandez une limite plus haute. |
| **This account has no AI runs.** | Ce compte n'a aucune analyse avec IA. Demandez à la personne qui vous a donné le jeton d'augmenter la limite. |
| **This account has no AI budget.** | Ce compte n'a aucun budget. Demandez à la personne qui vous a donné le jeton de l'augmenter. |
| **The operator has paused AI for everyone.** | Le service est arrêté pour tout le monde. Réessayez plus tard. |
| **Another AI request from this account is still running.** | Une autre requête est en cours. Attendez environ deux minutes et réessayez. |
| **The AI service did not answer.** | Le service n'a pas répondu. Vérifiez votre connexion internet, puis réessayez. |
| **The AI service has a problem.** | Le service a un problème. Réessayez dans quelques minutes. Si cela dure, demandez à la personne qui vous a donné le jeton. |
| **the AI service is not available for the moment** | Le service d'IA a eu un problème. Les autres résultats sont gardés. Relancez plus tard. |
| **the AI gave an answer that cannot be used**, **the AI answer was empty or cut short** | L'IA a mal répondu deux fois pour une partie du projet. Le reste est gardé. Relancez si cette partie compte pour vous. |
| **the AI suggested changes that do not fit your code** | L'IA a proposé des changements qui ne vont pas avec votre code. Ils ont été laissés de côté. Votre code est intact. Relancez si cette partie compte pour vous. |
| **Nothing was sent to the AI, because the text looks like it holds a password or a key.** | Rien n'a été envoyé, car le texte semble contenir un mot de passe ou une clé. Retirez-le de votre objectif ou de votre fichier. |
| **There is no code file here that can be sent to the AI.** | Tous les fichiers ont été écartés, par exemple parce que chacun semble contenir un secret. Vérifiez que le projet a des fichiers source. |

## Ouvrir un projet

| Message | Que faire |
|---|---|
| **There is no code here that the app can read. A code file has an ending such as .py, .js, .java or .html.** | Le dossier ne contient aucun fichier que l'application peut lire. Voir les [langages pris en charge](/reference/languages/). |
| **The app does not read this kind of file** | Même chose, pour un seul fichier. |
| **This is a whole drive.** | Choisissez le dossier d'un seul projet, pas `C:\` ou `D:\`. |
| **This folder holds too much to be one project.** | Choisissez à l'intérieur un dossier qui contient un seul projet. |
| **This file is not text, so there is no code to read in it.** | Le fichier a une extension de code, mais il contient autre chose. Ouvrez le bon fichier. |
| **left out** | L'application dit quels fichiers elle n'a pas lus et pourquoi, par exemple **larger than 4 MB** (plus de 4 Mo), **not text** (pas du texte) ou **unusual name** (nom inhabituel). Les autres fichiers sont ouverts. |
| **Choose a ZIP smaller than 8 MB.** | Le ZIP est trop grand. Laissez de côté les dossiers comme `node_modules`, ou ouvrez directement le dossier. |
| **This ZIP cannot be opened.** | Le ZIP est abîmé ou a un mot de passe. Refaites-le sans mot de passe. |
| **Git could not clone this repository.** | Vérifiez le lien et le nom de la branche. Pour un dépôt privé, clonez-le vous-même et ouvrez le dossier. |
| **Git is not installed, or the repository took too long to arrive.** | Installez Git, ou vérifiez votre connexion. |
| **Use a simple link that starts with https://** | Utilisez un lien simple, comme `https://github.com/org/app.git`. |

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
| **Only a finished analysis can be saved.** | L'analyse s'est arrêtée avant la fin. Lancez une nouvelle analyse. |
| **These changes break a check that passed before** | Les modifications rendraient votre code moins bon, donc l'application ne les enregistre pas. Lancez une nouvelle analyse. |
| **The app never writes this kind of file** | Ce fichier est laissé de côté et les autres sont enregistrés. Voir les [fichiers jamais écrits](/guides/save-fixes/#files-that-are-never-written). |
| **appeared on disk after the preview**, **no longer exists on disk** | Le dossier a changé. Relisez-le et relancez une analyse. |
| **is open in another program, or the app may not change it** | Fermez le fichier dans l'autre programme, puis enregistrez à nouveau. Votre fichier n'a pas été modifié. |
| **The app never writes in the folder of …**, **is stored in an unusual form** | Copiez la modification vous-même, ou exportez-la comme patch. Dans le second cas, renommez le fichier. |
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
| **Islam Space is not running** | La page est ouverte, mais l'application est fermée. Ouvrez-la de nouveau : `islam start`. |
| **No runs yet.** | Il n'y a pas encore d'analyse. Lancez-en une avec `islam space orchestrator run --repo ./my-project`. |
| **That run ID prefix matches multiple runs.** | Plusieurs analyses commencent ainsi. Tapez plus de caractères de l'identifiant. |
| **This run has no proposed changes.** | Il n'y a rien à exporter. Les agents n'ont rien modifié. |
| **A bracket may be missing in …** | L'application a compté les parenthèses et les accolades de ce fichier, et l'une d'elles est seule. Regardez la ligne. Le compte peut se tromper si le langage a des textes inhabituels. |
| **The AI corrected … after its final review** | JUDGE a trouvé un problème, FIXER l'a corrigé, et aucun agent n'a relu cette dernière correction. Lisez-la avant d'enregistrer. |
| **No automatic check could read this code** | L'application n'a pas de vérification pour ce langage, donc le résultat dit **HOLD** même quand l'IA a bien corrigé. Lisez les modifications. Vous pouvez les enregistrer si elles sont bonnes. Voir les [langages pris en charge](/reference/languages/). |
| **The dashboard could not start.** | Un autre programme utilise peut-être le port. Essayez `islam server start --port 9100`, ou lisez `islam server logs`. |
| **The saved data was damaged** | Un fichier de l'application était abîmé, par exemple par une coupure de courant. L'application repart avec une liste vide et garde l'ancien fichier. Le message dit où. Vos projets ne sont pas touchés. |
| **The disk is full.** | Le disque est plein. Libérez de la place, puis relancez l'analyse. |
| **The app may not write in the folder where it keeps its data.** | L'application ne peut pas écrire dans son dossier de données. Vérifiez les droits de ce dossier. Voir [où l'application garde ses données](/how-it-works/storage/). |
| **The project changed after this plan was made. Make a new plan.** | Vos fichiers ne risquent rien. L'ancien plan ne leur correspond plus. |
| **This project is large. The AI agents read** | Le projet contient plus de code que les agents n'en lisent en une fois. Ils lisent d'abord les fichiers les plus importants. Mettez [`ISLAM_REVIEW_BATCHES`](/reference/settings/#environment-variables) à `0` pour tout lire. |
| **not run yet** | L'IA a écrit un nouveau test, mais Docker n'était pas prêt à le lancer. Voir [Lancer vos tests](/guides/run-tests/). |

Votre message n'est pas ici ? [Demandez de l'aide](/project/help/).
