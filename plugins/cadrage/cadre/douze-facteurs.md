# Application déployable (d'après The Twelve-Factor App, https://12factor.net)

- **Base de code** : un dépôt par application ; le code partagé devient une dépendance, pas une copie.
- **Dépendances** : toutes déclarées, avec un fichier de verrouillage versionné.
- **Configuration** : dans l'environnement, jamais dans le code. `.env.example` documente les noms, sans valeur.
- **Services externes** : base, file, mail sont remplaçables par configuration.
- **Construire, publier, exécuter** : étapes séparées ; on ne modifie pas le code en production.
- **Processus** : sans état ; ce qui doit durer va dans un service de stockage. C'est ce qui permet de monter en charge.
- **Port, concurrence, jetabilité** : service exposé par un port, plusieurs instances possibles, arrêt propre.
- **Parité** : développement et production aussi proches que possible.
- **Logs** : flux d'événements sur la sortie standard, sans donnée personnelle.
- **Administration** : migrations et tâches ponctuelles versionnées, lancées dans le même environnement.
- Appels externes : délai maximal, réessais espacés, jamais sur une erreur 4xx ; écritures rejouables sans doublon.
