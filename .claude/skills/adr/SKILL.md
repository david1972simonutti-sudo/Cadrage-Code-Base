---
name: adr
description: Rédige un Architecture Decision Record (ADR) dans docs/decisions/ pour garder la trace d'une décision technique, des alternatives rejetées et de leurs conséquences. Utiliser quand une décision d'architecture ou de dépendance est prise, ou qu'une alternative est écartée.
---

# Rédiger un ADR

Format de Michael Nygard (« Documenting Architecture Decisions », 2011), en français.

1. Numérote à la suite : `docs/decisions/NNNN-titre-court.md` (`ls docs/decisions` d'abord).
2. Contenu, une page maximum :
   - **Date** : AAAA-MM-JJ.
   - **Statut** : proposé · accepté · remplacé par NNNN.
   - **Contexte** : le problème et les contraintes (faits vérifiés, pas d'hypothèses).
   - **Décision** : ce qu'on fait, en une ou deux phrases.
   - **Alternatives écartées** : chacune avec la raison du rejet.
   - **Conséquences** : ce qui devient plus facile, plus difficile, et ce qu'il faudra surveiller.
3. Un ADR accepté ne se réécrit pas : on en crée un nouveau qui le remplace.
