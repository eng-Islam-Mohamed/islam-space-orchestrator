---
title: Ce qui est envoyé à l’IA
description: Ce qui quitte votre ordinateur avec l'IA, ce qui ne le quitte jamais, et comment garder le contrôle.
---

Sans l'IA, votre code ne quitte pas votre ordinateur. Le reste de cette page parle de l'utilisation avec l'IA.

## Ce qui est envoyé

Quand vous lancez une analyse avec IA, l'application envoie :

- **votre code source**, en parties d'environ 32 Ko au maximum. Sur un grand projet, seulement les fichiers relus.
- **votre objectif**, si vous en avez écrit un
- **vos règles du projet**, et les noms des fichiers que vous avez protégés
- **les avertissements et les remarques** des autres agents, et les erreurs des vérifications échouées
- **les noms** des fichiers

Cela va au service d'IA de la personne qui vous a donné le jeton, puis à un fournisseur d'IA extérieur.

## Ce qui n'est pas envoyé

- Les fichiers dont le nom dit qu'ils contiennent des secrets, comme `.env`. Ils n'entrent jamais dans l'application.
- Les fichiers dont le contenu semble contenir un mot de passe, une clé ou un jeton. Le fichier entier est laissé de côté.
- Les réglages et les documents, comme les fichiers `.json`, `.yml` et `.md`.
- L'adresse de votre dossier sur le disque.
- Tout ce qui vient d'un projet sur lequel vous n'avez pas lancé d'analyse.

:::caution[Ce filtre n'est pas parfait]
L'application trouve les secrets à leur forme habituelle. Un mot de passe inhabituel, le nom d'un client ou une adresse privée dans le code seront envoyés. Relisez votre code avant la première analyse.
:::

## Ce que le service garde

- Les réponses restent peu de temps sur le service, environ 40 minutes au maximum, pour qu'une connexion perdue ne fasse pas perdre votre travail.
- Le service note le nom de votre compte, le nombre d'analyses, leur coût et votre dernière activité. Il ne note ni votre code ni votre objectif dans cette liste.
- Le fournisseur d'IA extérieur a ses propres règles. Demandez à la personne qui vous a donné le jeton quel est ce fournisseur et ce qu'il garde.

## Ce que l'application envoie en plus du code

Tant que vous êtes connecté, l'application dit au service toutes les 45 secondes que vous êtes actif, avec un nombre aléatoire qui représente votre ordinateur. Elle n'envoie pour cela ni vos fichiers, ni les noms de vos projets, ni le nom de votre ordinateur.

Une fois par jour, l'application lit le numéro de la dernière version sur pypi.org, le site public d'où elle est installée. Elle n'envoie rien sur vous ni sur votre code. Comme tout site que vous ouvrez, pypi.org voit votre adresse internet. Pour arrêter cela, désactivez **New versions** (nouvelles versions) dans **Settings** (réglages).

Sans jeton, l'application n'envoie rien d'autre d'elle-même. En dehors du numéro de version, elle n'utilise internet que lorsque vous ouvrez un lien Git ou téléchargez quelque chose pour Docker.

## Garder le contrôle

- Le badge en haut indique **AI ON** (IA activée) ou **AI OFF** (IA désactivée), ou pourquoi votre compte ne peut pas utiliser l'IA.
- Avant votre première analyse avec IA, l'application explique tout cela et demande votre accord.
- La commande `run` n'utilise l'IA qu'avec `--model`.
- Désactivez l'IA dans **Settings** (réglages), ou déconnectez-vous avec `islam logout`.

Si le code appartient à votre employeur ou à un client, demandez-leur avant d'activer l'IA.
