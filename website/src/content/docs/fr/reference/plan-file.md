---
title: Fichier de plan
description: Tous les champs du fichier JSON qui décide quels agents travaillent, dans quel ordre et quand.
---

Un plan est un fichier JSON. Utilisez-le avec `run --pipeline plan.json`, ou ouvrez-le dans **Agent plan** (plan des agents) dans le navigateur. [Comment en faire un](/guides/agent-plan/).

## Exemple

Ce plan vérifie la structure et la vitesse en même temps, et ne modifie rien :

```json
{
  "schema_version": 1,
  "name": "focused-review",
  "mode": "local",
  "max_parallel": 2,
  "nodes": [
    { "id": "scan", "stage": "intake", "needs": [] },
    { "id": "architecture", "stage": "architecture", "needs": ["scan"] },
    { "id": "performance", "stage": "performance", "needs": ["scan"] },
    { "id": "checks", "stage": "verify", "needs": ["architecture", "performance"] }
  ]
}
```

## Champs

| Champ | Valeur | Par défaut |
|---|---|---|
| `schema_version` | Toujours `1` | Obligatoire |
| `name` | 1 à 70 caractères | Obligatoire |
| `mode` | `local`, ou `hosted` pour l'IA. Avec `hosted`, ajoutez aussi `--model`. | `local` |
| `max_parallel` | Combien de réviseurs peuvent travailler en même temps, de 1 à 4 | `4` |
| `max_attempts` | Combien de fois FIXER peut essayer au total, de 1 à 3 | `3` |
| `nodes` | 2 à 9 étapes | Obligatoire |

## Chaque étape

| Champ | Valeur | Par défaut |
|---|---|---|
| `id` | Le nom que vous donnez à l'étape. Il commence par une lettre et a 40 caractères au maximum. | Obligatoire |
| `stage` | Ce que fait l'étape. Voir le tableau suivant. | Obligatoire |
| `needs` | L'`id` de chaque étape qui doit finir avant | Obligatoire |
| `when` | Quand l'étape s'exécute | `always` |
| `optional` | `true` laisse l'analyse continuer si ce réviseur échoue | `false` |

## Types d'étape

| Type | Ce qu'il fait |
|---|---|
| `intake` | Lit le projet. Obligatoire. |
| `review`, `security`, `performance`, `architecture` | Les quatre réviseurs |
| `repair` | Écrit les corrections |
| `tests` | Écrit des tests |
| `verify` | Vérifie le code avant et après. Obligatoire. |
| `judge` | Donne un dernier avis. Demande l'IA. |

## Conditions

| `when` | L'étape s'exécute | Permis pour |
|---|---|---|
| `always` | À chaque fois | Tous les types |
| `findings` | Si un réviseur a trouvé quelque chose | `repair`, `tests` |
| `clean` | Si aucun réviseur n'a rien trouvé | `repair`, `tests` |
| `tests_failed` | Si une vérification a échoué | `judge` |
| `quality_below` | Si la note est sous 80 | `judge` |

## Règles

- L'ordre est toujours `intake`, les réviseurs, `repair`, `tests`, `verify`, `judge`. Vous pouvez enlever des étapes, mais pas changer l'ordre.
- Une étape doit attendre toutes les étapes précédentes. Les réviseurs attendent seulement `intake`.
- Chaque type peut apparaître une seule fois.
- Seuls les réviseurs peuvent être `optional` (facultatifs).
- Un champ inconnu rend le plan invalide.

Vérifiez un plan sans le lancer :

```sh
islam space orchestrator run --pipeline plan.json --dry-run
```
