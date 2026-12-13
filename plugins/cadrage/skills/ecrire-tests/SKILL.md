---
name: ecrire-tests
description: Écrit des tests qui couvrent chaque ligne et chaque branche du code modifié, en TDD, pour TypeScript (Vitest) et Rust. Utiliser avant d'implémenter une fonctionnalité, quand la porte qualité signale une couverture insuffisante ou un test manquant, ou quand l'utilisateur demande des tests.
---

# Écrire les tests

## Méthode (TDD)
1. Pars des oracles (skill `clarifier`) : un test par comportement, nommé en français par ce qu'il vérifie.
2. Écris le test, lance-le, **vérifie qu'il échoue pour la bonne raison**, puis écris le code minimal.
3. Relance : vert. Refactorise sans changer les tests.

## Ce qu'un test doit couvrir
- Chaque **branche** : `if/else`, `?:`, `??`, `||`, `&&`, `switch`, `match`, retours anticipés, `catch`.
- Les **valeurs limites** : vide, un seul élément, maximum, négatif, zéro, `null`/`undefined`, chaîne avec
  accents ou espaces, date en bord de mois ou d'année, fuseau Europe/Paris.
- Les **erreurs** : l'exception attendue et son message, pas seulement « ça plante ».
- Pour une fonction de calcul, ajoute un test par propriété (`fast-check` en TS, `proptest` en Rust) si
  l'espace d'entrée est grand.

## Règles
- Un test vérifie un **résultat observable**, jamais l'implémentation (pas de test qui ne fait qu'appeler).
- Pas de test sans assertion, pas de `expect(true)`, pas de snapshot comme seule vérification.
- Données : uniquement des **fausses données** (`fixtures/` ou construites dans le test). Jamais de vraie donnée.
- Pas d'appel réseau ni d'horloge réelle : simule (`vi.useFakeTimers`, faux client).
- N'utilise jamais de marqueur d'exclusion de couverture : couvre le code ou supprime-le s'il est mort.
- Imports explicites : `import { describe, expect, test } from "vitest"` (pas de globales).
- Où ranger : `src/x.ts` → `src/x.test.ts` ; Rust : `#[cfg(test)] mod tests` dans le fichier, ou `src-tauri/tests/`.

## Quand la porte qualité bloque
Elle donne `fichier : lignes non couvertes … ; branches jamais prises aux lignes …`. Ouvre chaque ligne
citée, trouve l'entrée qui y mène, écris le test correspondant. Si une ligne est inatteignable, c'est du code
mort : propose de la supprimer plutôt que de forcer un test.
