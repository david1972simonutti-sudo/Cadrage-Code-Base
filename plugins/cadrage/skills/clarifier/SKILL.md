---
name: clarifier
description: Clarifie une demande avant d'écrire du code, sur quatre dimensions (données, comportement, parcours, architecture) et définit les oracles de test. Utiliser quand une demande de fonctionnalité ou de correction ne précise pas les fichiers, les données, le comportement attendu ou les cas limites.
---

# Clarifier avant de coder

1. **Lis le code concerné** (fichiers, tests existants). N'invente aucune fonction, colonne ou API.
2. Identifie ce qui manque sur chaque dimension :
   - **Données** : quelles entrées, quels types, quelles valeurs limites (vide, nul, énorme, accents, dates) ?
   - **Comportement** : résultat attendu, erreurs attendues et message affiché.
   - **Parcours** : qui déclenche, dans quel ordre, que se passe-t-il en cas d'échec au milieu ou d'appels simultanés ?
   - **Architecture** : quel module existant étendre plutôt que dupliquer ? Quelle frontière (UI, logique, stockage) ?
3. Pose **seulement** les questions dont la réponse change le code, en un seul AskUserQuestion (4 max).
   Ce que tu peux trancher toi-même par convention, tranche-le et dis-le.
4. Résume en une spec courte : intention en une phrase, fichiers à modifier, fichiers à ne pas toucher,
   fonctions existantes réutilisées.
5. Écris la liste des **oracles de test** : entrée → sortie attendue, un par comportement et par branche,
   y compris les erreurs. Fais valider la spec et les oracles. Ces oracles deviennent les premiers tests (skill `ecrire-tests`).
