---
title: Coûts et budgets
description: Ce que coûte une analyse avec IA, comment fonctionne le budget du jour et comment dépenser moins.
---

L'application et la vérification locale gratuite ne coûtent rien. Les analyses avec IA utilisent un budget que la personne qui vous a donné le jeton a fixé pour votre compte.

## Comment c'est compté

1. Avant chaque requête, le service réserve une petite somme, environ un demi-centime de dollar.
2. Quand la réponse arrive, seul le vrai prix est compté, et le reste est rendu.
3. Quand votre budget du jour est épuisé, les requêtes à l'IA sont refusées. Vous ne pouvez pas le dépasser par accident.

Le jour recommence à minuit UTC.

## Un vrai exemple

L'analyse de la [page d'accueil](/) a vérifié 7 petits fichiers. Elle a utilisé 7 requêtes à l'IA et a coûté 0,0031 $, soit moins d'un tiers de centime. Les projets plus grands demandent plus de requêtes, donc ils coûtent plus.

## Voir vos dépenses

```sh
islam space orchestrator usage
```

Chaque résultat montre aussi combien de requêtes à l'IA il a utilisées et ce qu'elles ont coûté.

## Dépenser moins

- Lancez d'abord la vérification gratuite et corrigez ce qu'elle trouve.
- Choisissez seulement les agents dont vous avez besoin : `--agents security`.
- Utilisez une [vérification plus petite](/guides/fix-problems/#choose-something-smaller) au lieu de la réparation complète.
- Écrivez un objectif clair, pour ne pas devoir recommencer.
- Pour une fonctionnalité, fixez une limite avec `--calls`.
