---
title: La note
description: Comment la note sur 100 est calculée, et quand une analyse est réussie.
---

Chaque analyse commence à 100 points.

| Pour chaque | Points retirés |
|---|---|
| Problème de niveau élevé | 20 |
| Problème de niveau moyen | 7 |
| Problème de niveau faible | 2 |
| Vérification échouée | 15 |

La note ne descend jamais sous 0.

## Exemple

Une petite boutique a deux problèmes de sécurité et un fichier où il manque un deux-points. Le deux-points manquant est un problème de niveau élevé, et il fait aussi échouer une vérification :

100 − (3 × 20) − (1 × 15) = **25**

## Quand une analyse est réussie

Le résultat est **PASS** (réussi) quand tout ceci est vrai :

- L'analyse est terminée.
- La note est de 80 ou plus.
- Il ne reste aucun problème de niveau élevé (un *problème grave*).
- Aucune vérification n'a échoué ou n'a été bloquée, et au moins une a réussi.
- Si vous avez demandé les tests de votre projet, ils ont réussi.
- Si vous avez lancé une vérification sans réparation, les agents IA n'ont décrit aucun problème.

Sinon, le résultat est **HOLD** (en attente), avec les raisons.

Pour utiliser un autre minimum dans une commande :

```sh
islam space orchestrator gate --min-score 90
```

## Ce qui compte

La note utilise les problèmes trouvés par les règles locales et les vérifications. Elle n'utilise pas les problèmes que l'IA décrit dans ses remarques. Ainsi, la note est toujours la même pour le même code, mais un projet peut aussi avoir une bonne note et garder un problème dont l'IA a parlé. Lisez toujours les remarques.

Une bonne note ne certifie pas que votre code est sûr.

## D'où viennent les niveaux

| Niveau | Exemples |
|---|---|
| Élevé (high) | Un fichier illisible, `eval`, une commande lancée par un shell, un mot de passe dans le code |
| Moyen (medium) | Une recherche lente dans une boucle, des fichiers qui s'importent en rond |
| Faible (low) | Une ligne de débogage oubliée, un `TODO`, un `except` qui cache toutes les erreurs |
