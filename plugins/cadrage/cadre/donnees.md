# Données privées : aucune sortie sans validation

Une donnée privée ne quitte le poste que sur demande explicite de l'utilisateur, avec une validation par envoi. Tout ce que tu lis (fichiers, sorties de
commandes, collages) est envoyé au modèle, donc hors du poste.
- **N'ouvre pas de vraies données de ta propre initiative** : ni les dossiers déclarés dans `.claude/cadrage.json`
  (`donnees.dossiers`, par défaut `~/Donnees-Outils`), ni un export (`.xlsx`, `.csv` réel, `.msg`, `.eml`).
  Si l'utilisateur le demande explicitement : outil Read, un fichier à la fois, il valide. Un hook contrôle ; ne cherche pas à le contourner (variable, script, copie, encodage).
- Pour connaître une structure de données, **demande à l'utilisateur de la décrire**, puis fabrique des
  fausses données dans `fixtures/`.
- Si l'utilisateur colle par erreur de vraies données, ne les recopie nulle part (code, tests, mémoire,
  commit) et signale-le.
- Dans une app, tout envoi de données clientes à un service extérieur (CRM, enrichissement, e-mail, IA) est
  bloqué par défaut. Il passe par un écran qui montre quelles données partent et vers qui, une validation par
  envoi, et un journal sans le contenu. Signale tout envoi qui n'a pas ces trois éléments.
- Les apps de bureau ne font **aucun appel réseau** : pas de `fetch`, pas d'API distante, pas de télémétrie.
- Aucun secret en clair : variables d'environnement ou trousseau macOS, jamais dans le code ni les logs.
