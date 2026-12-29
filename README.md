# Cadrage-Code-Base

Cadre global pour Claude Code : un seul plugin, branché sur tous les projets, qui passe avant les personae de
chaque projet. Il réunit l'ancien socle et le kit-session.

## Ce qui est garanti, et ce qui ne l'est pas

| Consigne | Bloqué par un script | Signalé | Seulement écrit |
|---|---|---|---|
| Vérifier la source | Fichier ou ligne cités qui n'existent pas (une fois) ; dépendance npm, PyPI ou crates.io inexistante | Citation maintenue, registre injoignable | Sens de la citation, « testé / lu / supposé » |
| Annoncer son rôle | | Persona (sous-agent) sans ligne « Rôle : » | Rester dans son métier |
| Mutualiser | Bloc de 8 lignes utiles copié à l'identique | | Duplication réécrite autrement |
| Twelve-Factor (applications déployées) | Secret dans le code, `.env` versionné, dépendances sans verrouillage | | Les autres facteurs |
| Sécurité (OWASP ASVS 5.0) | Secrets, commandes dangereuses, réglages du cadre | | Accès, validation des entrées, etc. |
| Données privées | Shell et recherche dans les dossiers de données, export versionné | Lecture d'un fichier, base ou serveur : **validation à chaque envoi**, puis journal | Fonctions d'envoi de l'application |
| Push | `--force` | Tout autre envoi vers GitHub : **accord demandé** | |
| Qualité | Test manquant, lint, types, couverture 100 % du code modifié et 80 % au total | | Le code répond-il au vrai besoin ? |

Dépendances, duplication, export versionné et qualité ne sont contrôlés que dans un projet cadré
(`.claude/cadrage.json`). Le reste s'applique partout.

## Organisation

| Dossier | Contenu |
|---|---|
| `plugins/cadrage/cadre/` | Les règles, un seul exemplaire. Données au démarrage de chaque session et de chaque persona |
| `plugins/cadrage/scripts/` et `hooks/` | Les contrôles |
| `plugins/cadrage/skills/` | `demarrer-projet`, `clarifier`, `ecrire-tests`, `revue`, `adr`, `mutation`, `session-start`, `session-close`, `check-env` |
| `plugins/cadrage/templates/` | Modèles : application web, application Mac, dépôt documentaire |
| `verrou/` | Réglages prioritaires, facultatifs, pour un poste |

Un projet ne garde que `.claude/cadrage.json`, `CLAUDE.md`, `.claude/memory/` et ses personae (`.claude/agents/`).

## Installer

**Partout, sessions cloud comprises** : ajoute ce dépôt sur [claude.ai/customize/plugins](https://claude.ai/customize/plugins)
(*Add marketplace*), puis active `cadrage`.

**Sur un Mac** :

```bash
git clone https://github.com/david1972simonutti-sudo/Cadrage-Code-Base.git ~/Projets/Cadrage-Code-Base
cd ~/Projets/Cadrage-Code-Base && ./install.sh
```

Le script teste les hooks, crée `~/Donnees-Outils`, règle son accès et installe le plugin en lecture directe
depuis ce dossier. Autre dossier de données : `CADRAGE_DONNEES_DIR=~/MonDossier ./install.sh`.

**Avec le verrou** : `./install.sh --verrou`. Un projet ne peut plus désactiver le plugin, et les commandes de
Claude tournent dans le bac à sable du système, sans accès au dossier de données. Le plugin est alors lu depuis
la branche `main` de GitHub. Effet de bord : une commande incompatible avec le bac à sable échoue. Le verrou ne
s'applique pas aux sessions cloud. Pour l'enlever, supprime le fichier affiché à l'installation.

Dans chaque projet, `/cadrage:check-env` vérifie que les protections sont branchées et répondent.

Mise à jour : `git pull && ./install.sh`. À chaque publication, augmente `version` dans
`plugins/cadrage/.claude-plugin/plugin.json`, sinon les postes gardent l'ancienne copie.

## Démarrer un projet

Dans Claude Code, depuis le dossier parent du futur projet : `/cadrage:demarrer-projet`.
Un questionnaire fixe le type (app Mac Tauri 2, web React/TS ou dépôt documentaire), le dossier de vraies données et la
structure des données. Le skill crée ensuite le squelette, l'outillage de test, les fausses données, la CI
et, **en dernier**, `.claude/cadrage.json`, qui active les verrous.

Pour un projet existant : même commande, choix « cadrer un projet existant ».

## Réglages d'un projet : `.claude/cadrage.json`

| Clé | Rôle | Défaut |
|---|---|---|
| `donnees.dossiers` | Dossiers de vraies données interdits | `["~/Donnees-Outils"]` |
| `sources` / `tests` | Globs des fichiers de code et de test | `src/**/*.ts(x)`, `src-tauri/src/**/*.rs` |
| `sans_test_requis` | Fichiers dispensés de test (points d'entrée) | `src/main.tsx`, `main.rs`… |
| `commandes_porte` | Commandes lancées par la porte, dans l'ordre | lint, types, tests + couverture |
| `couverture.*` | Rapports lcov et seuils | 100 % modifié, 80 % global |
| `regles` | Règles de `cadre/` ajoutées aux règles communes | `[]` |
| `role` | Rôle par défaut de Claude dans ce projet | vide |
| `douze_facteurs` | Exige un fichier de verrouillage | `false` ; `true` pour le web |
| `duplication_lignes` | Taille d'un bloc copié bloquant ; 0 = désactivé | `8` |
| `dependances.privees` | Paquets internes à ne pas chercher en ligne | `[]` |
| `donnees.acces_base` | `ask` : validation à chaque requête ; `deny` : jamais | `ask` |
| `agents_sans_porte` | Personae en lecture seule, non retenus par la porte qualité | relecteur, Explore, Plan |
| `chemins_autorises` | Si rempli, seuls chemins modifiables | `[]` |
| `rappels` | Rappels ajoutés selon les mots de la demande ; une liste de projet remplace celle par défaut | « Avant de créer », « Base de données » |
| `compteur`, `memoire`, `push.branche` | Réglages repris du kit-session | voir `cadrage_lib.py` |
| `interdire_reseau` | Bloque `fetch`, `reqwest`, plugins réseau… | `true` pour Tauri |
| `chemins_proteges` | Fichiers que Claude ne modifie jamais | `[]` |

Ce fichier, `.claude/settings.json`, `vitest.config.*` et `.github/workflows/*` sont verrouillés pour Claude
une fois le projet cadré : il propose, tu appliques.

## Limites connues (à garder en tête)

- Un script que Claude écrit puis lance peut pousser sans être vu : le garde-fou lit la commande, pas le script.
- Une dépendance qui existe n'est pas forcément sûre.
- **Les garde-fous réduisent le risque, ils ne l'annulent pas.** Une commande qui fabrique un chemin à la
  volée peut échapper au filtre. Vérifié : `cd ~ && cat Donnees*/x.csv` passe sans le verrou, pas avec. Et tout
  ce que tu colles dans la conversation part chez Anthropic, sans validation possible.
- **Couverture des branches Rust** : `cargo llvm-cov` ne mesure les branches qu'avec la toolchain nightly ;
  en stable, la porte contrôle les lignes et les fonctions Rust, et les branches côté TypeScript.
- **CI** : elle applique les seuils globaux (80 %). Le 100 % sur le code modifié est imposé en local par la
  porte, pas en CI.
- **Échappatoire** (toi seul) : `CADRAGE_PORTE=off claude` désactive la porte pour une session.
- Si Claude échoue trois fois de suite sur le même point, la porte le laisse terminer, et il doit te lister
  ce qui reste.

## Développer le socle

```bash
python3 -m unittest discover tests -v     # tests des hooks (bibliothèque standard, Python 3.7+)
claude plugin validate .                  # validation de la marketplace et du plugin
```

## Sources

- Claude Code — [Plugins](https://code.claude.com/docs/en/plugins), [Composants d'un plugin](https://code.claude.com/docs/en/plugins/components.md), [Créer une marketplace](https://code.claude.com/docs/en/plugins/create-marketplace)
- Claude Code — [Hooks](https://code.claude.com/docs/en/hooks), [Mémoire, CLAUDE.md et `.claude/rules/`](https://code.claude.com/docs/en/memory), [Permissions](https://code.claude.com/docs/en/permissions), [Settings](https://code.claude.com/docs/en/settings)
- Tauri 2 — [Content Security Policy](https://v2.tauri.app/security/csp/)
- [The Twelve-Factor App](https://12factor.net) · [OWASP ASVS 5.0](https://github.com/OWASP/ASVS/tree/v5.0.0)
- Spracklen et al., [Package Hallucinations by Code Generating LLMs](https://arxiv.org/abs/2406.10279), USENIX Security 2025
- ADR : Michael Nygard, *Documenting Architecture Decisions* (2011)
