# Qualité du code

- **Noms génériques et exacts.** Un nom décrit le domaine, pas un cas particulier (pas de date, de client,
  de saison dans un nom de fonction).
- **Logique séparée.** Calculs et règles métier dans des fonctions pures testables (`src/lib/`, `logique/`) ;
  l'interface affiche, elle ne calcule pas ; les accès fichiers/système sont isolés dans des adaptateurs.
- **Types explicites.** Signatures complètes ; pas de `any` (TS) ni d'`unwrap()` hors tests (Rust).
- **Pas de valeur en dur** pour ce qui peut changer (seuils, chemins, libellés métier) : configuration.
- **Erreurs explicites.** Une erreur est attrapée là où on sait quoi en faire, avec un message utile ;
  jamais avalée en silence.
- **Logs sans données.** On logge l'action et le résultat, jamais le contenu d'un fichier client.
- Fichier de plus de ~300 lignes ou fonction de plus de ~50 : découpe.
- **Appels externes bornés.** Délai maximal toujours, réessais espacés, jamais sur une erreur 4xx.
- **Écritures rejouables.** Un même appel reçu deux fois ne crée pas de doublon.
