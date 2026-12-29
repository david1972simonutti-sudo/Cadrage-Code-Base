---
name: check-env
description: Vérifie que les protections du socle sont actives dans ce projet, et la longueur de la conversation. Utiliser après une installation, à la demande, quand le compteur le rappelle, avant un audit, ou si les réponses deviennent vagues.
allowed-tools: Bash, Read
---

1. **Branchement réel.** Lance exactement `echo CADRAGE_PORTE=essai` avec l'outil Bash. La commande est sans effet.
   - Refusée avec un motif `[cadrage]` : Claude Code applique bien les contrôles du socle.
   - Affichée normalement : **les contrôles ne sont pas branchés**. Dis-le en premier, quels que soient les autres résultats.
2. **Cadre reçu.** Vérifie que « Cadre global (plugin cadrage) » figure dans ton contexte. Sinon, dis-le.
3. **Chaque protection.** Lance :

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/verifier.py" --session "${CLAUDE_SESSION_ID}" --etat "${CLAUDE_PLUGIN_DATA}"
```

   Ce script présente des actions interdites aux contrôles et lit leur réponse. Il n'exécute aucune de ces actions.
4. Rapporte le tableau tel quel, puis une phrase de conclusion. Moins de 15 échanges : session saine. De 15 à 24 :
   prépare une clôture. À partir de 25 : propose `/cadrage:session-close`, puis un nouveau chat.

Ce test montre que les protections répondent à des cas connus. Il ne prouve pas qu'aucun contournement n'existe.
