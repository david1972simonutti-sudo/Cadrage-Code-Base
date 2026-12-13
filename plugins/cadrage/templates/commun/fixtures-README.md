# Fausses données

Ce dossier contient **uniquement des données inventées** qui reproduisent la structure des vraies données
(mêmes colonnes, mêmes types, cas limites inclus : valeurs vides, accents, montants à zéro, dates en bord
de mois).

- Les vraies données vivent hors du repo, dans le dossier déclaré dans `.claude/cadrage.json`
  (`donnees.dossiers`). Claude ne peut ni les lire ni y écrire.
- Pour une nouvelle structure, décris-la à Claude (colonnes, types, exemples inventés) : il génère le fichier
  factice ici. Ne lui montre jamais un extrait réel.
