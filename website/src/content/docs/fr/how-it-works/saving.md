---
title: Comment l’enregistrement reste sûr
description: Ce que l'application vérifie avant, pendant et après l'écriture dans votre dossier.
---

Écrire dans vos vrais fichiers est la chose la plus délicate que fait l'application. Voici les règles qu'elle suit.

## Avant

- **C'est vous qui choisissez le dossier.** Les disques entiers, votre dossier personnel, les dossiers du système, les dossiers réseau et les raccourcis vers d'autres dossiers sont refusés.
- **Vous voyez le résultat exact.** L'aperçu montre le contenu final de chaque fichier, pas une supposition. Ses vérifications portent sur ces mêmes fichiers.
- **Rien ne doit empirer.** Une vérification ou un test que les modifications cassent, un nouveau problème grave, ou une note qui baisse et finit sous 80 arrête l'enregistrement. Les problèmes qui étaient déjà là ne l'arrêtent pas. Si quelque chose n'a pas pu être vérifié, l'aperçu le dit.
- **Vous confirmez encore une fois.** Un aperçu sert une seule fois et expire après 10 minutes.
- **Le navigateur a besoin d'un code.** Le code vient de votre propre terminal, donc un autre site ne peut pas appuyer sur le bouton à votre place.

## Pendant

- **Elle compare d'abord.** Si un fichier a changé depuis sa lecture, tout l'enregistrement s'arrête et rien n'est écrit.
- **Elle copie d'abord.** Chaque fichier qui va changer est copié dans un point de restauration, et la copie est vérifiée.
- **Elle remplace des fichiers entiers.** La nouvelle version est écrite à côté de l'ancienne, vérifiée, puis échangée. Vous n'avez jamais la moitié d'un fichier.
- **Elle garde le format.** Les fins de ligne et l'encodage restent comme avant, même dans un fichier qui mélange deux sortes de fins de ligne.

## Si quelque chose échoue

Si un fichier ne peut pas être écrit, les fichiers déjà écrits sont remis comme avant. Si l'ordinateur s'arrête au milieu, l'application le sait au démarrage suivant et vous demande de [récupérer](/guides/undo-save/#after-an-interruption). Jusque-là, elle refuse tout nouvel enregistrement dans ce dossier.

## Après

Vous recevez un numéro de référence et un bouton **Undo** (annuler). L'annulation vérifie d'abord que vous n'avez pas modifié ces fichiers depuis, pour ne jamais effacer un travail plus récent.

## Ce que l'application ne fait jamais

- Supprimer ou renommer vos fichiers. L'annulation retire seulement les fichiers que l'enregistrement a lui-même créés.
- Écrire des réglages, des dossiers cachés, des migrations de base de données ou des fichiers qui s'exécutent seuls, comme `setup.py`.
- Écrire un fichier que vous avez [protégé](/guides/project-rules/#protect-a-file).
- Utiliser Git à votre place. Elle ne fait ni commit ni push.

## Désactiver l'enregistrement

Pour l'interdire complètement, mettez `ISLAM_DISABLE_DISK_WRITES` à `1`. Voir les [variables d'environnement](/reference/settings/#environment-variables).

:::note
Sur un disque normal, plusieurs fichiers ne peuvent pas être remplacés en un seul instant. Pendant un court moment, certains fichiers sont nouveaux et d'autres sont anciens. Arrêtez un serveur en marche avant d'enregistrer dans son dossier.
:::

La description technique complète est dans le [dépôt](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/blob/main/docs/direct-workspace-editing.md) (en anglais).
