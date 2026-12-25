---
title: Nouveautés
description: Les changements de la dernière version d'Islam Space Orchestrator.
---

Pour mettre à jour, fermez l'application et relancez la [commande d'installation](/start/install/#install).

## 0.7.8

25 décembre 2026

- Les agents lisent environ 70 langages, par exemple SQL, Shell, PowerShell, Lua, R, Perl, Elixir, Sass et les notebooks Jupyter. Avant, ils en lisaient 19. Voir les [langages pris en charge](/reference/languages/).
- Vous pouvez enregistrer les corrections dans tous les langages. L'aperçu dit ce qui n'a pas pu être vérifié, et c'est vous qui décidez. Avant, l'application refusait d'enregistrer quand elle n'avait pas de vérification pour le langage, ou quand Docker était fermé. Les modifications qui cassent quelque chose sont toujours refusées. Voir [Enregistrer dans votre dossier](/guides/save-fixes/#if-the-save-is-refused).
- FIXER reçoit maintenant tous les problèmes trouvés par les relecteurs, même dans une longue liste. JUDGE lit le résultat, et ce qu'il trouve encore repart chez FIXER, jusqu'à deux fois. Quand beaucoup de fichiers ont des erreurs, FIXER les corrige par petits groupes.
- L'application compte les parenthèses et les accolades dans environ 40 langages pour lesquels elle n'a pas d'autre vérification. Une parenthèse ouverte est signalée à FIXER, et le résultat le dit si elle reste ouverte.
- Les nouveaux tests Python et JavaScript écrits par l'IA sont lancés aussitôt quand Docker est prêt. Un test qui échoue sur le code corrigé est laissé de côté. Voir [Lancer vos tests](/guides/run-tests/#tests-that-the-ai-writes).
- Les résultats disent pour chaque problème s'il est corrigé (**Fixed**) ou toujours là (**Still there**).
- Les fichiers dans d'anciens encodages, les fichiers qui mélangent les fins de ligne et les fichiers de réglages avec commentaires sont lus et enregistrés correctement. À l'ouverture d'un projet, l'application dit quels fichiers elle a laissés de côté et pourquoi.
- Si un projet est trop grand pour une seule analyse, l'application dit quelle partie les agents ont lue.
- Après la connexion depuis **Settings** (réglages), la console revient à la même fenêtre. Si vous désactivez l'IA dans le navigateur, la console ouverte suit.
- Un disque entier, un dossier très grand, un chemin entre guillemets ou un ZIP abîmé donnent tout de suite une réponse claire.
- `islam status` dit quand l'IA est désactivée.

Tous les téléchargements, et les notes des versions précédentes, sont sur [GitHub](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/releases).
