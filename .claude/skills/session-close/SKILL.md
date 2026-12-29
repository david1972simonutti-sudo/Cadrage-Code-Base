---
name: session-close
description: Clôture une session en mettant la mémoire à jour, en proposant le push et en préparant la reprise. Utiliser en fin de cycle, avant de fermer le chat.
allowed-tools: Read, Write, Edit
---

1. **Mémoire.** Proposer une liste numérotée des ajouts à `todo.md`, `decisions.md`, `bugs.md` et `patterns.md`
   dans `.claude/memory/` (dates absolues). Attendre la validation, puis écrire.
2. **État réel.** Lister ce qui est testé, ce qui ne l'est pas et ce qui reste non commité.
3. **Push.** Demander l'accord, puis lancer `bash "$CLAUDE_PROJECT_DIR/.claude/hooks/cadrage/push_controle.sh"`. Hors
   terminal, relire la liste affichée avec l'utilisateur et ne relancer avec `PUSH_CONFIRM=oui` qu'après son
   accord explicite. Si l'étape est sautée, le dire.
4. **Reprise.** Donner un court bloc à coller dans le prochain chat : état, prochaine action, fichiers clés.
