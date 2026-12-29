---
name: session-start
description: Charge le contexte du projet (CLAUDE.md, mémoire, réglages) et le confirme avant de travailler. Utiliser au début d'un cycle de travail ou après une longue pause.
argument-hint: [domaine] [type]
allowed-tools: Read, Grep, Glob
---

1. Lire `CLAUDE.md`, `.claude/cadrage.json`, les fichiers de `.claude/rules/` utiles à la tâche, puis `todo.md`, `bugs.md` et `decisions.md` dans `.claude/memory/`.
   Reprendre les références de test déjà notées au lieu de les redemander.
2. Déterminer le domaine et le type (bug, évolution, audit, refactor) depuis `$ARGUMENTS` ou la demande.
   Demander seulement si c'est introuvable.
3. Confirmer :

```
Sources          : <fichiers lus>
Rôle             : <persona ou assistant du projet>
SESSION          : <domaine> / <type>
Bugs ouverts     : <liste ou aucun>
Prochaine action : <depuis todo.md>
```

Ne citer aucun fichier, fonction ou table non lu dans cette session.
