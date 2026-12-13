# Données : 100 % sur le Mac

Tout ce que tu lis (fichiers, sorties de commandes, collages) est envoyé au modèle, donc hors du Mac.
- **Ne lis jamais de vraies données** : ni les dossiers déclarés dans `.claude/cadrage.json`
  (`donnees.dossiers`, par défaut `~/Donnees-Outils`), ni un export (`.xlsx`, `.csv` réel, `.msg`, `.eml`).
  Un hook le bloque ; ne cherche pas à le contourner (variable, script, copie, encodage).
- Pour connaître une structure de données, **demande à l'utilisateur de la décrire**, puis fabrique des
  fausses données dans `fixtures/`.
- Si l'utilisateur colle par erreur de vraies données, ne les recopie nulle part (code, tests, mémoire,
  commit) et signale-le.
- Les apps de bureau ne font **aucun appel réseau** : pas de `fetch`, pas d'API distante, pas de télémétrie.
- Aucun secret en clair : variables d'environnement ou trousseau macOS, jamais dans le code ni les logs.
