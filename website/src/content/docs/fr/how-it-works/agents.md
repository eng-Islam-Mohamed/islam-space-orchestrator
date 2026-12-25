---
title: Les agents
description: Ce que fait chaque agent, dans quel ordre ils travaillent et comment ils se contrôlent entre eux.
---

Un agent est un travailleur qui a une seule tâche. Plusieurs agents voient plus de choses qu'un seul, car chacun regarde votre code avec une question différente.

![Les agents après une analyse terminée, avec les derniers messages qu'ils se sont passés](../../../../assets/shots/mesh-web-done.jpg)

| Agent | Sa question |
|---|---|
| **AUDITOR** | Ce code fait-il ce qu'il doit faire ? Il cherche les erreurs de logique. |
| **SENTINEL** | Comment quelqu'un pourrait-il entrer ? Il cherche les failles de sécurité. |
| **PROFILER** | Qu'est-ce qui sera lent avec plus de données ? |
| **ARCHITECT** | Les fichiers dépendent-ils les uns des autres de façon saine ? |
| **FIXER** | Comment réparer ce que les autres ont trouvé, avec la plus petite modification ? |
| **TESTER** | Quels tests prouvent que cela fonctionne ? |
| **JUDGE** | Le résultat est-il vraiment meilleur ? Il donne un dernier avis. |

Chacun d'eux reçoit aussi vos [règles du projet](/guides/project-rules/).

## L'ordre du travail

1. **Lire.** L'application fait la copie de travail et liste les fichiers.
2. **Relire.** Les quatre réviseurs travaillent en même temps et ne modifient rien.
3. **Corriger.** FIXER reçoit leurs remarques et écrit des modifications précises.
4. **Écrire des tests.** TESTER ajoute des tests pour les fichiers modifiés.
5. **Vérifier.** L'application elle-même, pas une IA, vérifie le code avant et après. Avec Docker, elle lance aussi vos tests.
6. **Rectifier.** Si la correction a cassé quelque chose, elle revient à FIXER avec le message d'erreur, jusqu'à deux fois de plus.
7. **Juger.** JUDGE lit les modifications et les résultats des tests. Ce qu'il trouve encore repart chez FIXER, jusqu'à deux fois.

Le dernier mot est à vous. Aucun agent ne peut écrire dans votre dossier.

## Avec et sans IA

Avec l'IA, chaque agent interroge un modèle d'IA. Dans la vérification locale gratuite, les mêmes étapes suivent des règles fixes : elles sont rapides et donnent toujours la même réponse, mais elles ne comprennent pas le sens de votre code. JUDGE ne travaille qu'avec l'IA.

## Les grands projets

Le projet est découpé en parties d'environ 32 Ko, et chaque réviseur en lit jusqu'à 12. Les fichiers avec des avertissements passent en premier, puis ceux que beaucoup d'autres utilisent, puis les points de départ comme `main`. Le résultat dit combien de fichiers ont été relus, pour que vous sachiez ce qui n'a pas été lu.

## Quand un agent échoue

Un service d'IA peut être lent ou donner une réponse incomplète. L'application redemande une fois. Si cela échoue aussi, elle note quelle partie manque, garde tout le reste et marque l'analyse **Needs your review** (à vérifier par vous). Une analyse ne dit jamais « completed » (terminée) quand une partie manque.

## Peuvent-ils se tromper ?

Oui. Dans l'un de nos propres tests, une analyse a corrigé 12 bugs sur 13 placés exprès, pas tous. Un agent peut aussi modifier quelque chose qui était juste. C'est pour cela que vous voyez chaque ligne avant tout enregistrement, et que vos propres tests valent la peine d'être lancés.
