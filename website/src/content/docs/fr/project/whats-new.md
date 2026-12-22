---
title: Nouveautés
description: Les changements de la dernière version d'Islam Space Orchestrator.
---

Pour mettre à jour, fermez l'application et lancez `pip install --upgrade islam-space-orchestrator`.

## 0.7.1

22 décembre 2026

- Les agents IA reçoivent maintenant vos [règles du projet](/guides/project-rules/) à chaque analyse. Avant, ils ne les recevaient pas.
- Une analyse ne modifie pas les [fichiers protégés](/guides/project-rules/#protect-a-file), donc vous pouvez enregistrer les autres corrections.
- Les rapports commencent par le résultat en mots simples, et montrent quels problèmes sont corrigés et lesquels sont encore là.
- Quand les agents trouvent des problèmes, le résultat dit **Problems found** (problèmes trouvés). Avant, certaines vérifications disaient qu'il n'y avait rien à changer.
- Les problèmes qui étaient déjà dans votre code ne vous empêchent plus d'enregistrer une correction.
- Moins de fausses alertes : `pattern.exec(text)` en JavaScript n'est plus pris pour `eval`.
- Une page des règles du projet plus claire, un seul format de date, et plus de textes qui se chevauchent dans la vue des agents.

Tous les téléchargements, et les notes des versions précédentes, sont sur [GitHub](https://github.com/eng-Islam-Mohamed/islam-space-orchestrator/releases).
