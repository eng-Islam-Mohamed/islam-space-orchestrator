---
title: Langages pris en charge
description: Ce que l'application peut faire dans chaque langage de programmation.
---

| Langage | Relecture et corrections par l'IA | Vérifie que le code est lisible | Lance vos tests |
|---|---|---|---|
| Python | Oui | Oui | Oui : `unittest`, `pytest` |
| JavaScript, JSX | Oui | Oui | Oui : `node --test` |
| TypeScript, TSX | Oui | Oui | Non |
| Java | Oui | Non | Oui : Maven |
| C | Oui | Non | Oui : `make test` |
| C++, C#, Dart, Go, Kotlin, PHP, Ruby, Rust, Scala, Swift | Oui | Non | Non |
| Vue, Svelte, HTML, CSS | Oui | Non | Non |

Les fichiers JSON sont aussi vérifiés, pour trouver les erreurs d'écriture.

Dans les langages marqués « Non » sous « Vérifie que le code est lisible », les agents IA relisent et corrigent le code, mais rien ne vérifie comment le résultat est écrit. L'application dit alors **No automatic check could read this code**. Lisez les changements avant de les enregistrer.

## Avec la vérification locale gratuite

Sans IA, les [motifs dangereux connus](/guides/check-security/#what-the-free-check-finds) sont cherchés dans tous les langages ci-dessus. La seule correction automatique est l'ajout d'un deux-points manquant en Python.

## Réglages et documents

Les fichiers comme `.json`, `.toml`, `.yml`, `.xml`, `.md` et `.txt` font partie de la copie de travail, car vos tests peuvent en avoir besoin. Ils ne sont pas envoyés à l'IA, et l'application n'y enregistre pas de modifications.
