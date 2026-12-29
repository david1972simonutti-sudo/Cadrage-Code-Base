# Sécurité d'une application (OWASP ASVS 5.0)

Référence : https://github.com/OWASP/ASVS/tree/v5.0.0. Niveau 1 au minimum, y compris pour un outil interne ;
niveau 2 dès qu'il y a des données personnelles (clients, leads), même sans accès par Internet.
- **Accès** (V8.2, V8.3) : chaque fonction et chaque donnée vérifie les droits, côté serveur, jamais seulement à l'écran.
- **Entrées** (V1.2, V2.2) : requêtes paramétrées, validation côté serveur.
- **Connexion** (V6.3) : protection contre les essais répétés. Pas de connexion maison si un service éprouvé existe.
- **Secrets** (V13.3) : dans un coffre ou l'environnement, droits minimaux. Pas de compte par défaut (V13.2).
- **Données** (V14.2) : rien de sensible dans une URL. Données clientes sur le poste ou le serveur interne
  seulement ; développe et teste avec des données fictives.
- **Composants** (V15.1, V15.2) : liste tenue à jour, délai de correction défini, pas de code de test en production.
- **Logs** (V16.2) : jamais d'identifiants ni de données protégées.
Cite l'exigence (ex. V8.2.2) quand tu signales un écart. Ces points sont un extrait : ils ne valent pas un audit ASVS.
