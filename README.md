# Cadrage-Code-Base

Le kit de cadrage de mes projets avec Claude : règles, contrôles, skills. Il vit ici, dans `.claude/`, et se copie dans
chaque projet.

## Démarrer un projet, ou mettre le kit à jour

Dans le dossier du projet, vide ou non :

```bash
curl -fsSL https://raw.githubusercontent.com/david1972simonutti-sudo/Cadrage-Code-Base/main/cadrage.sh | bash
```

Puis `claude`, choisis « Yes, I trust this folder », et tape `/admin` : Claude pose quelques questions, puis complète le
dépôt et le `.claude/` (CLAUDE.md, réglages, personae). Relance `/admin` pour ajouter un persona ou changer un réglage.

La même commande met le kit à jour. Elle ne touche pas aux fichiers du projet, et garde un fichier du kit que le projet
a modifié en te le signalant.

## Ce qui arrive dans `.claude/`

| Dossier | Contenu | À qui |
|---|---|---|
| `rules/cadrage/` | Règles communes : source d'abord, rôle, mutualisation, données, qualité | kit |
| `hooks/cadrage/` | Contrôles automatiques | kit |
| `cadrage/` | Règles au choix (Twelve-Factor, sécurité, tests, documentaire…) et modèles | kit |
| `skills/` | `admin`, `clarifier`, `ecrire-tests`, `revue`, `adr`, `mutation`, `session-start`, `session-close`, `check-env` | kit, plus les tiens |
| `agents/` | `relecteur`, plus tes personae | kit, plus les tiens |
| `settings.json` | Branche les contrôles et les demandes d'accord | partagé |
| `cadrage.json`, `memory/`, `CLAUDE.md` | Réglages, mémoire et contexte | projet |

## Ce qui est contrôlé

| | Bloqué | Ton accord est demandé | Seulement écrit |
|---|---|---|---|
| Périmètre | | | Rien qui n'ait été demandé : ni menu, ni écran, ni fonction |
| Sources | Fichier ou ligne cités inexistants (une fois), dépendance inventée | | Le sens de la citation |
| Rôle | | | Persona sans rôle annoncé : signalé |
| Code | Copie de 8 lignes, test manquant, lint, types, couverture 100 % du modifié et 80 % du total | | Le code répond-il au besoin ? |
| Sécurité | Secrets, `.env`, commandes dangereuses, fichiers du kit | Réglages du projet | OWASP ASVS, Twelve-Factor |
| Données privées | Commandes et recherches dans le dossier de données | Lecture d'un fichier, base, serveur, puis tout envoi | |
| GitHub | `push --force` | Tout autre envoi | |

`/check-env` vérifie que les contrôles sont branchés. Réglages possibles : `CONFIG_PAR_DEFAUT` dans
`.claude/hooks/cadrage/cadrage_lib.py`, à surcharger dans `.claude/cadrage.json`.

## Limites

- Un projet sans le kit n'est pas contrôlé, et chaque projet se met à jour séparément.
- Dans un fil cloud d'un projet Claude, [les hooks et permissions du dépôt ne s'appliquent pas](https://code.claude.com/docs/en/settings#settings-in-cloud-sessions).
- Une commande détournée peut lire les données privées, sauf si `/admin` a activé le bac à sable. Un script que Claude
  écrit puis lance peut pousser sans être vu.
- Ce que tu colles dans la conversation part chez Anthropic.
- Contrôle qualité bloqué à tort : `CADRAGE_PORTE=off claude` le coupe pour une session. Il s'arrête aussi de lui-même
  après trois échecs identiques.

## Développer le kit

`python3 -m unittest discover tests` (Python 3.9, bibliothèque standard). Le numéro de version est dans
`.claude/cadrage/VERSION`. Sources : [règles](https://code.claude.com/docs/en/memory),
[hooks](https://code.claude.com/docs/en/hooks), [bac à sable](https://code.claude.com/docs/en/sandboxing),
[Twelve-Factor](https://12factor.net), [OWASP ASVS 5.0](https://github.com/OWASP/ASVS/tree/v5.0.0),
[dépendances inventées, USENIX Security 2025](https://arxiv.org/abs/2406.10279).
