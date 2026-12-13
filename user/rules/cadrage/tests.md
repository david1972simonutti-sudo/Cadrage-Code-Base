---
paths:
  - "**/*.test.ts"
  - "**/*.test.tsx"
  - "**/*.spec.ts"
  - "**/*.spec.tsx"
  - "tests/**/*"
  - "src-tauri/tests/**/*.rs"
---

# Écriture des tests

- Imports explicites depuis `vitest` (`describe`, `test`, `expect`, `vi`).
- Un test par comportement, nommé par ce qu'il vérifie (« refuse un montant négatif »).
- Chaque branche du code testé a son cas, y compris les erreurs et les valeurs limites.
- Assertion sur un résultat observable ; jamais de test sans assertion ni de snapshot seul.
- Fausses données uniquement (`fixtures/` ou construites dans le test), jamais de vraies.
- Pas de réseau, pas d'horloge réelle, pas d'ordre d'exécution implicite entre tests.
- Interdits : `test.skip`/`it.only` laissés dans le code, `#[ignore]` sans raison écrite, exclusions de couverture.
