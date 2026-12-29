---
name: mutation
description: Mesure si les tests détectent vraiment les bugs (mutation testing) sur les fichiers critiques modifiés, avec Stryker pour TypeScript et cargo-mutants pour Rust, puis renforce les tests. Utiliser à la demande sur du code critique (calculs, règles métier), pas à chaque modification.
---

# Mutation testing

La couverture dit qu'une ligne a été exécutée ; la mutation dit si un test échoue quand on la casse. Un
« mutant survivant » est un bug que tes tests laisseraient passer.

1. Cible : les fichiers critiques modifiés (`git diff --name-only`), jamais tout le projet (trop long).
2. **TypeScript** (Stryker) : si absent, demande l'accord puis
   `npm install -D @stryker-mutator/core @stryker-mutator/vitest-runner`. Vérifie les options avec
   `npx stryker run --help`, puis lance sur les fichiers ciblés (option `--mutate`).
3. **Rust** (cargo-mutants) : si absent, demande l'accord puis `cargo install cargo-mutants --locked`.
   Vérifie `cargo mutants --help`, puis lance depuis `src-tauri/` en limitant aux fichiers ciblés.
4. Pour chaque survivant : montre la mutation (ligne, changement), écris le test qui la tue, relance.
   Un survivant « équivalent » (la mutation ne change pas le comportement) se signale, ne se force pas.
5. Rends compte : mutants tués / total, et la liste des survivants restants avec la raison.
