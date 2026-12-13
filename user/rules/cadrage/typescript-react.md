---
paths:
  - "src/**/*.ts"
  - "src/**/*.tsx"
---

# TypeScript et React

- `strict` activé ; pas de `any` (utilise `unknown` puis réduis le type), pas de `@ts-ignore`.
- Validation des données externes (fichier lu, retour d'une commande Tauri) à la frontière, avec un
  type explicite ou un schéma (par ex. Zod) ; le reste du code reçoit des données déjà validées.
- Composants : affichage seulement, données reçues en props ; logique dans `src/lib/`, état partagé dans
  des hooks `src/hooks/`. Un composant au-delà de ~80 lignes de JSX se découpe.
- `useEffect` avec dépendances explicites ; pas de calcul coûteux sans `useMemo`.
- Imports statiques avec alias `@/` ; pas de chemins `../../../`.
- Côté Tauri, le front n'accède au système que par `invoke("nom_commande")` avec un nom littéral.
- Tests avec Testing Library : interroger par rôle ou libellé visible, pas par classe CSS.
