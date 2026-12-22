---
title: Limites
description: Les tailles, les durées et les autres limites de l'application.
---

## Projets

| Quoi | Limite |
|---|---|
| Dossier ou dépôt Git | Pas de nombre fixe de fichiers. Les très grands projets prennent plus de mémoire et de temps. |
| Fichier ZIP | 8 Mo, et 128 Mo une fois ouvert |
| Longueur du chemin d'un fichier dans un projet | 260 caractères |

## IA

| Quoi | Limite |
|---|---|
| Objectif ou description d'une fonctionnalité | 1 200 caractères pour un plan |
| Parties du projet que lit chaque agent réviseur | 12 par défaut, environ 32 Ko chacune. [Changer cela](/reference/settings/#environment-variables). |
| Ordinateurs pour un nouveau jeton | 1 |
| Analyses et dépenses | Fixées pour votre compte. Voyez-les avec `islam space orchestrator usage`. |

Quand un projet dépasse la limite de relecture, les fichiers les plus importants sont lus en premier, et le résultat dit combien de fichiers ont été relus.

## Tests dans Docker

| Quoi | Limite |
|---|---|
| Durée | 90 secondes pour chaque commande de test |
| Mémoire | 512 Mo |
| Processeur | 1 cœur |
| Internet | Aucun |
| Paquets Python de `requirements.txt` | 60 |

## Enregistrer dans votre dossier

| Quoi | Limite |
|---|---|
| Un aperçu | Valable 10 minutes, utilisé une fois |
| Un code d'autorisation | Valable 15 minutes, utilisé une fois |
| Codes d'autorisation faux | Après 5, attendez 5 minutes |
| Supprimer et renommer des fichiers | Impossible |

## Autres

| Quoi | Limite |
|---|---|
| Une règle, un chemin protégé ou une note | 400 caractères |
| Toutes les règles d'un projet ensemble | 3 000 caractères |
| Analyses en même temps | 2 |
